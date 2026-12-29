#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مسار ج: تدريب خام أقسى جديد (بذرة/خطة لم تُستخدم) عبر أدوات
البرنامج القائمة باقتراحات فقط. لا يعدّل برنامج.py ولا ملفات أ/ب.
همس -30/-33dB، صراخ مقصوص +16، ضجيج مروحة/همهمة، ريفيرب 3 نقرات،
محاولات معادة وتصحيح اسم/رقم وفخ تكملة مشروعة، تداخل صوتين وضحك،
صمت قيادي بنَفَس، سواد مع سرد وتجميد وداكن حي في الفيديو.
auto_delete/auto_apply = False دائمًا؛ العينة محاكاة اقتراح موسومة.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, math, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.abspath(os.path.join(HERE, "..", "..", "البرنامج-النهائي"))
SR = 16000
SEED = 20271207

def load(key, fn):
    spec = importlib.util.spec_from_file_location(key, os.path.join(FINAL, fn))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

PLAN = [
    ("قال حارس المستودع إن الطرق بدأ من داخل الجدار المغلق", "normal", 3.6),
    ("لا تسمي اسمك إذا ناداك من الظلام", "whisper", 3.8),
    ("اقفل الباب الحديدي وابتعد عن السلم الحين", "shout", 1.4),
    ("شفت سالم واقف عند بوابة السطح الخلفي", "name_first", 0.6),
    ("لا لحظة كان أخوه", "interjection", 0.5),
    ("شفت خالد واقف عند بوابة السطح الخلفي", "name_corr", 1.2),
    ("عدينا الطرقات ثلاثة وأربعين مرة قبل الفجر", "num_first", 0.7),
    ("عدينا الطرقات أربعة وأربعين مرة قبل الفجر", "num_corr", 1.2),
    ("وقفت عند باب الغرفة وسمعت", "trunc_first", 0.55),
    ("وقفت عند باب الغرفة وسمعت صوت كرسي يتحرك وحده داخلها", "trunc_corr", 1.4),
    ("فتح الباب الأول بهدوء ونظر داخل الممر", "trap_a", 0.9),
    ("فتح الباب الثاني بهدوء ونظر داخل الممر", "trap_b", 2.6),
    ("وكنت أردد الآية وأنا أمشي نحو النور البعيد", "overlap_main", 2.2),
    ("ومشينا في الممر الطويل خطوة خطوة وكل ما قربنا من آخره صار "
     "الصوت أوضح وصارت الخطوات اللي ورانا أثقل لين وقفنا عند "
     "الشباك المكسور وسمعنا نفسا طويلا جاي من برا الزجاج", "long", 3.0),
    ("هو واقف وراك لا تلتفت", "whisper2", 2.4),
    ("طلعنا مع شروق الشمس وما فتحنا ذاك الباب مرة ثانية", "normal", 0.0),
]
EXPECTED_RETAKE_KINDS = ("name_first", "num_first", "trunc_first")

def build():
    real, v5 = load("c_real", "محاذاة-راوي-واقعي.py"), load("c_v5", "تدريب-ديناميكية-أوسع.py")
    words, utts, total = real._build_hard_words(SEED, lead=4.5, plan=PLAN, word_gap=(0.0, 0.008))
    clean = real.synth_formant(words, total, SEED)
    rng = np.random.default_rng(SEED + 777)
    y = clean.copy(); events = []
    for u in utts:
        a, b = int(u["start"]*SR), int(u["end"]*SR); seg = y[a:b].copy()
        if u["kind"] in ("whisper", "whisper2"):
            db = -30.0 if u["kind"] == "whisper" else -33.0
            env = np.convolve(np.abs(seg), np.ones(800)/800, mode="same"); env /= env.max()+1e-9
            noise = real._band_noise(len(seg), rng, 400, 4200)
            rms = np.sqrt(np.mean(seg**2)+1e-12)
            seg = (0.2*seg + 0.8*noise*env*rms*2.2) * 10**(db/20)
            events.append({"type": u["kind"], "start": u["start"], "end": u["end"], "rel_db": db})
        elif u["kind"] == "shout":
            seg = np.clip(seg*10**(16/20), -0.98, 0.98)
            events.append({"type": "shout_clipped", "start": u["start"], "end": u["end"],
                           "rel_db": 16.0, "clip_ratio": round(float(np.mean(np.abs(seg) >= 0.979)), 4)})
        y[a:b] = seg
    mask = np.zeros(len(y), bool)
    for u in utts:
        if u["kind"] in ("normal", "long", "overlap_main"):
            mask[int(u["start"]*SR):int(u["end"]*SR)] = True
    ref = float(np.sqrt(np.mean(y[mask]**2))) or 0.1
    def place(sig, start, db, etype):
        sig = sig/(np.sqrt(np.mean(sig**2))+1e-12)*ref*10**(db/20)
        real._add_event(y, sig, start)
        events.append({"type": etype, "start": round(start,3),
                       "end": round(start+len(sig)/SR,3), "rel_db": db})
    # نَفَس قيادي داخل الصمت قبل أول جملة + نَفَس قبل الهمس الثاني
    for t0 in (1.1, 3.0):
        place(real._band_noise(int(0.55*SR), rng, 500, 3000), t0, -14.0, "lead_breath")
    w2 = next(u for u in utts if u["kind"] == "whisper2")
    place(real._band_noise(int(0.5*SR), rng, 500, 3000), w2["start"]-1.6, -15.0, "pause_breath")
    # ضحك في وقفة الأولى، وبكاء خافت في وقفة الهمس
    place(v5._synth_laugh(rng), utts[0]["end"]+0.6, 8.0, "laugh")
    place(v5._synth_cry(rng), utts[1]["end"]+0.7, -4.0, "cry")
    # تداخل: صوت ثانٍ أعلى من السابق (-3dB) فوق أغلب الجملة + ضحك على ذيلها
    main = next(u for u in utts if u["kind"] == "overlap_main")
    ow, _ou, otot = real._build_hard_words(SEED+3131, lead=0.0,
        plan=[("اسمعني زين الصوت يقرب منك الحين لا تتحرك", "normal", 0.0)], word_gap=(0.0, 0.01))
    oc = real.synth_formant(ow, otot, SEED+3131)
    up = np.interp(np.arange(len(oc))*1.28, np.arange(len(oc)), oc, left=0.0, right=0.0)
    place(up, main["start"]+0.3*(main["end"]-main["start"]), -3.0, "overlap_voice")
    place(v5._synth_laugh(rng, dur=1.0), main["end"]-0.4, 4.0, "laugh_overlap")
    # ضجيج مروحة + همهمة + غرفة + درون متحرك خافت
    t = np.arange(len(y))/SR
    fan = real._band_noise(len(y), rng, 120, 900)
    fan = fan/(np.sqrt(np.mean(fan**2))+1e-12)*ref*10**(-21/20)
    hum = (np.sin(2*np.pi*50*t) + 0.5*np.sin(2*np.pi*100*t))
    hum = hum/(np.sqrt(np.mean(hum**2))+1e-12)*ref*10**(-27/20)
    layer = {"chords": [(98.0,146.8,220.0),(87.3,130.8,196.0),(110.0,164.8,246.9),(82.4,123.5,185.0)]}
    drone = v5._music_track(len(y), layer, rng)*ref*10**(-24/20)
    y = y + fan + hum + drone + real._pink_room_noise(len(y), rng)*ref*10**(-29/20)
    events.append({"type": "noise", "start": 0.0, "end": round(total,3),
                   "fan_db": -21.0, "hum_db": -27.0, "drone_db": -24.0})
    dry = y.copy(); taps = [(0.13,-10.0),(0.27,-16.0),(0.44,-22.0)]
    for d_s, gdb in taps:
        d = int(d_s*SR); y[d:] += dry[:-d]*10**(gdb/20)
    events.append({"type": "reverb", "start": 0.0, "end": round(total,3),
                   "taps": [{"delay_s": d, "gain_db": g} for d, g in taps]})
    peak = np.abs(y).max()
    if peak > 0.99: y *= 0.99/peak
    return real, v5, {"words": words, "utts": utts, "duration": total,
                      "raw": y.astype(np.float64), "events": events, "taps": taps}

def coverage(islands, a, b):
    return round(sum(max(0.0, min(b,z["end"])-max(a,z["start"])) for z in islands)/max(b-a,1e-9), 3)

def retake_metrics(det, utts):
    exp = {u["index"] for u in utts if u["kind"] in EXPECTED_RETAKE_KINDS}
    prop = {p["first_index"] for p in det.get("proposals", [])
            if p.get("action") == "propose_cut" and p.get("first_index") != p.get("second_index")}
    trap = {u["index"] for u in utts if u["kind"] == "trap_a"}
    return {"expected": sorted(exp), "proposed": sorted(prop),
            "tp": len(exp & prop), "fp": len(prop-exp), "fn": len(exp-prop),
            "trap_fp": len(prop & trap),
            "review_flags": len(det.get("review_flags", []))}

def make_video(wav, out, dur, utts):
    """فيديو خام: حي + سواد 3ث (سرد مستمر) + تجميد 3ث + داكن حي 4ث."""
    black = (utts[5]["start"]+0.5, utts[5]["start"]+3.5)      # أثناء/بعد تصحيح الاسم
    freeze = (utts[12]["start"]+0.5, utts[12]["start"]+3.5)   # أثناء التداخل
    dark = (utts[13]["end"]+0.3, utts[13]["end"]+4.3)         # وقفة بعد الطويلة
    segs = [(0.0, black[0], "live"), (black[0], black[1], "black"),
            (black[1], freeze[0], "live"), (freeze[0], freeze[1], "freeze"),
            (freeze[1], dark[0], "live"), (dark[0], dark[1], "dark"),
            (dark[1], dur, "live")]
    parts, labels = [], []
    for i, (a, b, kind) in enumerate(segs):
        d = max(b-a, 0.1); lab = f"v{i}"; labels.append(f"[{lab}]")
        if kind == "live":
            src = f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[{lab}]"
        elif kind == "black":
            src = f"color=c=black:s=320x568:r=15:d={d}[{lab}]"
        elif kind == "freeze":
            src = (f"[0:v]trim=start={a}:end={a+0.07},setpts=PTS-STARTPTS,"
                   f"loop=loop=-1:size=1,trim=end={d},setpts=PTS-STARTPTS[{lab}]")
        else:  # داكن حي: حركة خافتة + نقطة شمعة متحركة
            src = (f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,"
                   f"eq=brightness=-0.70:contrast=0.85,"
                   f"drawbox=x='140+30*sin(t*2)':y=260:w=26:h=26:color=orange@0.9:t=fill[{lab}]")
        parts.append(src)
    fc = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(segs)}:v=1:a=0[vout]"
    cmd = ["ffmpeg","-y","-v","error","-f","lavfi","-i",
           f"testsrc2=size=320x568:rate=15:duration={dur:.2f}",
           "-i", wav, "-filter_complex", fc, "-map","[vout]","-map","1:a",
           "-t", f"{dur:.2f}", "-c:v","libx264","-preset","veryfast",
           "-pix_fmt","yuv420p","-c:a","aac", out]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if r.returncode: raise RuntimeError(r.stderr[:500])
    return {"black": black, "freeze": freeze, "dark_live": dark}

def main():
    real, v5, data = build()
    utts, raw, dur = data["utts"], data["raw"], data["duration"]
    wav = os.path.join(HERE, "خام-أقسى.wav"); real.write_wav(wav, raw)
    script = "\n".join(u["text"] for u in utts)
    sents = [{"start": u["start"], "end": u["end"], "text": u["text"]} for u in utts]

    isl, bursts, meta = v5.speech_islands_v5(raw)
    sil, _ = v5.propose_silence_cuts_v5(raw)
    words_a, ameta = v5.align_wider(script, raw)
    det5 = v5.detect_corrections_v5(sents)
    dyn = v5.dynamics_proposals_v5(raw, isl)
    v3 = load("c_v3", "تدريب-واقعي-أصعب.py")
    det3 = v3.detect_retakes_v3(sents)
    sil3, _ = v3.propose_silence_cuts_v3(raw)
    hyb = load("c_hyb", "hybrid-محاذاة-وكشف.py")
    det_h = hyb.detect_retakes_hybrid(sents)
    try:
        words_h, _hm = hyb.align_hybrid(script, raw)
        align_h = real.timing_metrics(words_h, data["words"])
    except Exception as e:
        align_h = {"error": str(e)[:200]}

    def eaten(spans):
        return round(sum(max(0.0, min(p["proposed_cut"]["end"], u["end"])
                             - max(p["proposed_cut"]["start"], u["start"]))
                         for p in spans for u in utts), 3)
    long_pauses = [(0.0, 4.5)] + [(u["end"], u["end"]+u["pause_after"])
                                   for u in utts if u["pause_after"] >= 2.4]
    def pause_hit(spans):
        return sum(1 for a,b in long_pauses
                   if any(p["start"] < b and p["end"] > a for p in spans))
    ev = {}
    for e in data["events"]: ev.setdefault(e["type"], []).append(e)
    flags = isl + bursts + meta.get("review_flags", [])
    def flagged(e, kinds):
        return any(f.get("kind") in kinds or f.get("type") in kinds
                   for f in flags
                   if max(0.0, min(e["end"],f["end"])-max(e["start"],f["start"]))
                      >= 0.4*(e["end"]-e["start"]))
    nonverbal = {}
    for kind in ("laugh", "cry", "overlap_voice", "laugh_overlap"):
        e = ev[kind][0]
        nonverbal[kind] = {"flagged": flagged(e, (kind,"nonverbal_review","overlap_review")),
                           "island_coverage": coverage(isl, e["start"], e["end"])}
    breath_eaten = round(sum(max(0.0, min(p["proposed_cut"]["end"], e["end"])
                                 - max(p["proposed_cut"]["start"], e["start"]))
                             for p in sil for e in ev.get("lead_breath",[])+ev.get("pause_breath",[])), 3)

    raw_mp4 = os.path.join(HERE, "خام-أقسى.mp4")
    vid_truth = make_video(wav, raw_mp4, dur, utts)
    bf = load("c_bf", "معالجة-تجميد-سواد.py")
    doc = bf.propose_black_freeze_fixes(raw_mp4, title="تدريب أقسى")
    periods = doc.get("periods", []); proposals_bf = doc.get("proposals", [])
    def period_hit(span):
        return [p for p in periods
                if max(0.0, min(span[1],p["end_s"])-max(span[0],p["start_s"])) >= 0.5*(span[1]-span[0])]
    black_hit, dark_hit = period_hit(vid_truth["black"]), period_hit(vid_truth["dark_live"])
    dark_proposed = [p for p in proposals_bf
                     if any(p.get("period_id") == d.get("id") for d in dark_hit)]
    freeze_alerts = doc.get("freeze_only_alerts", [])

    # عينة نهائية: محاكاة اقتراح موسومة (loudnorm+limiter فقط، بلا حذف)
    sample = os.path.join(HERE, "عينة-نهائية-simulated_proposal.mp4")
    excerpt_dur = 36.0
    r = subprocess.run(["ffmpeg","-y","-v","error","-i",raw_mp4,"-t",str(excerpt_dur),
                        "-af","aresample=48000,loudnorm=I=-16:TP=-2.5:LRA=11,alimiter=limit=0.65:level=false",
                        "-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac",sample],
                       capture_output=True, text=True, timeout=600)
    if r.returncode: raise RuntimeError(r.stderr[:500])
    pr = subprocess.run([sys.executable, os.path.join(FINAL,"برنامج.py"),"proof",sample,"--outdir",HERE],
                        capture_output=True, text=True, timeout=600)
    proof = {"exit": pr.returncode}
    pj = os.path.join(HERE, "عينة-نهائية-simulated_proposal-proof.json")
    if os.path.isfile(pj):
        d = read_json(pj)
        proof.update({"verdict": d.get("verdict"), "score": d.get("درجة_من_10"),
                      "LUFS": d.get("علو",{}).get("LUFS"),
                      "peak_dbtp": d.get("علو",{}).get("ذروة_dBTP"),
                      "failures": d.get("أسباب_الفشل")})

    align5 = real.timing_metrics(words_a, data["words"])
    res = {
        "seed": SEED, "duration_s": round(dur,2), "utterances": len(utts),
        "events": data["events"], "reverb_taps": data["taps"],
        "whisper_cov": {k: coverage(isl, ev[k][0]["start"], ev[k][0]["end"])
                        for k in ("whisper","whisper2")},
        "false_island_s": v5._false_island_seconds(isl, utts, data["events"]),
        "silence_v5": {"proposals": len(sil), "speech_eaten_s": eaten(sil),
                       "breath_eaten_s": breath_eaten,
                       "long_pauses": len(long_pauses), "hit": pause_hit(sil)},
        "silence_v3": {"proposals": len(sil3), "speech_eaten_s": eaten(sil3),
                       "long_pauses": len(long_pauses), "hit": pause_hit(sil3)},
        "alignment_v5": align5, "alignment_hybrid": align_h,
        "retakes_v5": retake_metrics(det5, utts),
        "retakes_v3": retake_metrics(det3, utts),
        "retakes_hybrid": retake_metrics(det_h, utts),
        "nonverbal": nonverbal,
        "dynamics": {"range_before_db": dyn["range_before_db"],
                     "range_after_simulated_db": dyn["range_after_db"],
                     "proposals": dyn["proposals"]},
        "video_truth": {k: [round(x,2) for x in v] for k,v in vid_truth.items()},
        "black_freeze": {"periods": periods, "proposals": proposals_bf,
                         "freeze_alerts": freeze_alerts,
                         "black_hit": len(black_hit), "dark_hit": len(dark_hit),
                         "dark_proposed": len(dark_proposed)},
        "proof_sample": proof,
        "auto_delete_any": any(p.get("auto_delete") for p in
                               det5.get("proposals",[])+sil+dyn["proposals"]+proposals_bf),
        "auto_apply_any": any(p.get("auto_apply") for p in dyn["proposals"]),
        "proposals_only": True,
    }
    # بطاقة أبعاد صادقة محسوبة من القياس (لا تضخيم)
    r5, s5 = res["retakes_v5"], res["silence_v5"]
    dims = {}
    best_mae = min(align5.get("mae_start_s",9), align_h.get("mae_start_s",9))
    best_w100 = max(align5.get("within_100ms",0), align_h.get("within_100ms",0))
    dims["محاذاة"] = round(max(0, 10 - best_mae*9 - (1-best_w100)*2.5), 2)
    f1 = (2*r5["tp"]/(2*r5["tp"]+r5["fp"]+r5["fn"])) if r5["tp"] else 0
    dims["محاولات_وتصحيح"] = round(max(0, 10*f1 - 1.5*r5["trap_fp"]), 2)
    # أفضل أداة متاحة مع عقوبة أمان: v5 آمن لكنه صامت، v3 يصيب لكنه يأكل كلامًا
    dims["صمت_ونفس"] = round(max(
        max(0, 10*s5["hit"]/max(s5["long_pauses"],1) - 4*s5["speech_eaten_s"]),
        max(0, 10*res["silence_v3"]["hit"]/max(s5["long_pauses"],1)
            - 2.5*res["silence_v3"]["speech_eaten_s"])), 2)
    # تغطية الهمس لا تُحتسب إذا الجزر مدمجة بالضجيج (زائفة كثيرة)
    cov_credit = 5*np.mean(list(res["whisper_cov"].values())) * max(0.0, 1-res["false_island_s"]/20)
    gain_props = [p for p in dyn["proposals"] if p["kind"] in ("whisper","shout","laugh")]
    dims["همس_وصراخ_وديناميكية"] = round(max(0, cov_credit
        + (2.5 if any(p["kind"]=="shout" for p in gain_props) else 0)
        + (max(0, 2.5 - 0.15*dyn["range_after_db"]) if len(gain_props)>=2 else 0)), 2)
    dims["تداخل_وضحك"] = round(10*np.mean([v["flagged"] for v in nonverbal.values()]), 2)
    dims["سواد_وتجميد"] = round(max(0, (4 if black_hit else 0)
        + (3 if freeze_alerts else 0) + (3 if not dark_proposed else 0)
        - (2 if dark_proposed else 0)), 2)
    dims["أمان_الاقتراحات"] = 10.0 if not (res["auto_delete_any"] or res["auto_apply_any"]) else 0.0
    dims["جاهزية_نشر"] = 3.0  # مركّب، بلا سماع/مشاهدة بشرية ولا فحص هاتف
    weights = {"محاذاة":2,"محاولات_وتصحيح":2,"صمت_ونفس":1.5,"همس_وصراخ_وديناميكية":1.5,
               "تداخل_وضحك":1,"سواد_وتجميد":1,"أمان_الاقتراحات":1}
    overall = round(sum(dims[k]*w for k,w in weights.items())/sum(weights.values()), 2)
    res["scorecard"] = {"dimensions": dims, "overall_training": overall,
                        "note": "جاهزية النشر خارج المتوسط؛ مركّب لا راوٍ بشري"}
    json.dump(res, open(os.path.join(HERE,"نتائج-تدريب-أقسى.json"),"w",encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump({"seed":SEED,"utterances":utts,
               "words_ref":[{k:w[k] for k in ("word","start","end","utt")} for w in data["words"]],
               "events":data["events"],"video_truth":res["video_truth"]},
              open(os.path.join(HERE,"بيان-خام-أقسى.json"),"w",encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({k:res[k] for k in ("seed","duration_s","whisper_cov","false_island_s",
        "silence_v5","silence_v3","alignment_v5","alignment_hybrid","retakes_v5",
        "retakes_v3","retakes_hybrid","nonverbal","video_truth","proof_sample",
        "auto_delete_any","auto_apply_any","scorecard")}, ensure_ascii=False, indent=1))
    print("dynamics range", dyn["range_before_db"], "->", dyn["range_after_db"],
          "proposals", [(p["kind"],p.get("proposed_gain_db")) for p in dyn["proposals"]])
    print("black periods", [(p["start_s"],p["end_s"],p["kind"],p.get("confidence")) for p in periods])
    print("bf proposals", [(p.get("label"),p.get("status"),p.get("confidence")) for p in proposals_bf])
    print("freeze alerts", freeze_alerts, "dark_proposed", len(dark_proposed))

if __name__ == "__main__":
    main()
