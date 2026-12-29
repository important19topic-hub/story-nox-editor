#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مسار ج: إعادة بذرة التدريب الأقسى 20280119 بنفس المولد/البيان،
قبل (نتائج جولة-بوابة-vad-وهجين-جديدة/ج الموثقة) مقابل بعد
(مرشح VAD لاحق + مرشح hybrid السادس عبر برنامج.py
بـ--opt-in صريح فقط). اقتراحات فقط auto_delete=False، عينة
محاكاة اقتراح موسومة ليست حذفًا آليًا ولا اعتماد نشر.
لا ثري دي ولا نشر ولا مدفوع ولا B-roll."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import hashlib
import importlib.util
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")
OLD = os.path.join(STUDIO, "جولة-بوابة-vad-وهجين-جديدة", "ج")
PREV = os.path.join(STUDIO, "جولة-vad-مراجعة-وهجين", "ج")
SR = 16000


def load(key, path):
    spec = importlib.util.spec_from_file_location(key, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def run_cli(args, timeout=900):
    r = subprocess.run([sys.executable, os.path.join(FINAL, "برنامج.py")]
                       + args, capture_output=True, text=True,
                       timeout=timeout)
    out = {"args": args, "exit": r.returncode}
    try:
        out["json"] = json.loads(r.stdout)
    except Exception:
        out["stdout_tail"] = r.stdout[-1500:]
    if r.stderr.strip():
        out["stderr_tail"] = r.stderr[-500:]
    return out


def coverage(islands, a, b):
    return round(sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
                     for z in islands) / max(b - a, 1e-9), 3)


def overlap_s(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def align_with_candidate(script, raw, sel, cand):
    """نفس خط align_adaptive القائم (إسناد DP + تدفق منظّفة)
    بجزر/دفقات/تنظيف المرشح التالي؛ review/no_speech = محجوب."""
    if sel["state"] in ("review", "no_speech"):
        return [], {"method": "blocked_" + sel["state"]}
    _isl, _bur, meta = cand.speech_islands_later(raw, SR)
    denoised = meta.get("_denoised", raw)
    base = cand._prevmod()._basemod()
    v5 = base._v5mod()
    hard = v5._harder()
    sentences = [ln.strip() for ln in script.splitlines() if ln.strip()]
    islands, bursts = sel["islands"], sel["bursts"]
    speech_isl = [z for z in islands if z.get("kind") not in ("laugh", "cry")]
    nonverbal = [{"start": z["start"], "end": z["end"]} for z in islands
                 if z.get("kind") in ("laugh", "cry")]
    chunks = hard._assign_sentences(sentences, speech_isl,
                                    bursts + nonverbal)
    if not chunks:
        return [], {"method": "failed_no_islands"}
    flux, hop_s = hard._spectral_flux(denoised, SR)
    words = []
    for chunk in chunks:
        toks = []
        for si in chunk["sentences"]:
            toks += [(si, w) for w in sentences[si].split()]
        edges = v5._word_bounds_v5([w for _si, w in toks],
                                   chunk["start"], chunk["end"],
                                   flux, hop_s)
        for idx, (si, w) in enumerate(toks):
            words.append({"word": w, "start": round(edges[idx], 3),
                          "end": round(edges[idx + 1], 3), "sent": si,
                          "confidence": 0.8,
                          "source": "vad_later_islands_flux"})
    words.sort(key=lambda w: w["start"])
    for a_w, b_w in zip(words, words[1:]):
        if b_w["start"] - a_w["end"] < 0.02 and a_w["end"] - a_w["start"] > 0.12:
            a_w["end"] = round(b_w["start"] - 0.02, 3)
    return words, {"method": "vad_later_islands_denoised_flux",
                   "chunks": len(chunks)}


def main():
    old = read_json(os.path.join(
        OLD, "نتائج-تدريب-أقسى-جديد.json"))
    prev = read_json(os.path.join(
        PREV, "نتائج-إعادة-بذرة-20280119.json"))
    pc = prev["comparison"]  # الجولة السابقة 6.08 بالمرشحين السابقين
    manifest = read_json(os.path.join(
        OLD, "بيان-خام-أقسى-جديد.json"))
    gen = load("rerun_gen", os.path.join(OLD, "تدريب-أقسى-جديد.py"))
    assert gen.SEED == 20280119
    real, v5, data = gen.build()          # نفس المولد والبذرة حرفيًا
    utts, raw, dur = data["utts"], data["raw"], data["duration"]
    wav_old = os.path.join(OLD, "خام-أقسى-جديد.wav")
    x_old, sr_old = load("rerun_vadbase", os.path.join(
        FINAL, "vad-متكيف-ضجيج.py")).read_wav(wav_old)
    n = min(len(x_old), len(raw))
    manifest_check = {
        "seed": gen.SEED,
        "duration_built_s": round(dur, 2),
        "duration_manifest_s": manifest["duration_s"],
        "utterances_built": len(utts),
        "utterances_manifest": len(manifest["utterances"]),
        "utt_starts_max_diff_s": round(max(
            abs(a["start"] - b["start"]) for a, b in
            zip(utts, manifest["utterances"])), 6),
        "events_built": len(data["events"]),
        "events_manifest": len(manifest["events"]),
        "wav_vs_rebuilt_max_abs_diff": round(float(
            np.max(np.abs(x_old[:n] - raw[:n]))), 6),
        "wav_sha256": hashlib.sha256(
            open(wav_old, "rb").read()).hexdigest(),
    }
    script = open(os.path.join(OLD, "سكربت-المحاذاة.txt"),
                  encoding="utf-8").read()
    sents_path = os.path.join(OLD, "جمل-التفريغ.json")

    # --- المرشحان عبر برنامج.py: بلا opt-in ثم بـopt-in صريح ---
    cli = {
        "vad_no_opt": run_cli(["vad-لاحق", "اختيار", wav_old]),
        "hybrid_no_opt": run_cli(["هجين-سادس", "محاولات", sents_path]),
        "vad_select": run_cli(["vad-لاحق", "اختيار", wav_old,
                               "--opt-in"]),
        "vad_silence": run_cli(["vad-لاحق", "صمت", wav_old,
                                "--opt-in"]),
        "hybrid_retakes": run_cli(["هجين-سادس", "محاولات", sents_path,
                                   "--opt-in"]),
    }
    sel = cli["vad_select"]["json"]
    sil_spans = cli["vad_silence"]["json"]["spans"]
    hyb = cli["hybrid_retakes"]["json"]
    islands = sel["islands"]

    ev = {}
    for e in data["events"]:
        ev.setdefault(e["type"], []).append(e)
    whisper_cov = {k: coverage(islands, ev[k][0]["start"], ev[k][0]["end"])
                   for k in ("whisper", "whisper2", "whisper3")}
    false_isl = v5._false_island_seconds(islands, utts, data["events"])

    flags = list(sel.get("review_flags") or []) + islands

    def flagged(e, kinds):
        return any(f.get("kind") in kinds or f.get("type") in kinds
                   for f in flags
                   if f.get("start") is not None
                   and f.get("end") is not None
                   and overlap_s(e["start"], e["end"],
                                 f["start"], f["end"])
                   >= 0.4 * (e["end"] - e["start"]))

    nonverbal = {}
    for kind in ("laugh", "cry", "overlap_voice", "laugh_overlap",
                 "cry_overlap"):
        e = ev[kind][0]
        nonverbal[kind] = {
            "flagged": flagged(e, (kind, "nonverbal_review",
                                   "overlap_review")),
            "island_coverage": coverage(islands, e["start"], e["end"])}

    cand = load("rerun_vad_later",
                os.path.join(FINAL, "مرشح-vad-لاحق.py"))
    words_after, ameta = align_with_candidate(script, raw, sel, cand)
    align_after = (real.timing_metrics(words_after, data["words"])
                   if words_after else {"mae_start_s": None,
                                        "within_100ms": 0})
    sixth = load("rerun_hybrid_sixth",
                 os.path.join(FINAL, "مرشح-hybrid-السادس.py"))
    words_sixth, _fm = sixth.align_sixth(script, raw)
    align_sixth = real.timing_metrics(words_sixth, data["words"])

    exp = set(manifest["expected_retake_first_indices"])
    traps = set(manifest["trap_indices"])
    prop_first = {p["first_index"] for p in hyb["proposals"]
                  if p.get("action") == "propose_cut"
                  and p.get("first_index") != p.get("second_index")}
    retakes = {"expected": sorted(exp),
               "proposed_cut_first": sorted(prop_first),
               "tp": len(exp & prop_first), "fp": len(prop_first - exp),
               "fn": len(exp - prop_first),
               "trap_fp": len(prop_first & traps),
               "proposals_total": len(hyb["proposals"]),
               "review_flags": len(hyb["review_flags"])}

    def eaten(spans, targets):
        tot = 0.0
        for p in spans:
            c = p.get("proposed_cut") or {}
            if "start" in c:
                for a, b in targets:
                    tot += overlap_s(c["start"], c["end"], a, b)
        return round(tot, 3)

    speech_spans = [(u["start"], u["end"]) for u in utts]
    whisper_spans = [(ev[k][0]["start"], ev[k][0]["end"])
                     for k in whisper_cov]
    breath_spans = [(e["start"], e["end"]) for e in
                    ev.get("lead_breath", []) + ev.get("pause_breath", [])]
    long_pauses = [(0.0, 5.0)] + [
        (u["end"], u["end"] + u["pause_after"]) for u in utts
        if u["pause_after"] >= 2.4]

    def pause_hit(spans):
        return sum(1 for a, b in long_pauses
                   if any((p.get("proposed_cut") or p)["start"] < b
                          and (p.get("proposed_cut") or p)["end"] > a
                          for p in spans
                          if "start" in (p.get("proposed_cut") or p)))

    silence = {"state": sel["state"], "proposals": len(sil_spans),
               "speech_eaten_s": eaten(sil_spans, speech_spans),
               "whisper_eaten_s": eaten(sil_spans, whisper_spans),
               "breath_eaten_s": eaten(sil_spans, breath_spans),
               "long_pauses": len(long_pauses),
               "hit": pause_hit(sil_spans)}

    # --- داكن: إعادة فحص نفس المقاطع الموسومة عبر برنامج.py ---
    dark = {}
    for name, (a, b) in manifest["video_truth"].items():
        clip = os.path.join(OLD, "مقاطع-داكن", name + ".mp4")
        out_json = os.path.join(HERE, "داكن-" + name + ".json")
        res = run_cli(["داكن-حي", "اقتراح", clip, "-o", out_json])
        period = (res.get("json") or {}).get("period") or {}
        dark[name] = {"truth": [a, b], "cli_exit": res["exit"],
                      "verdict": period.get("verdict"),
                      "proposal": bool(period.get("proposal"))}
    dark_ok = {
        "black_frozen_proposed": dark["black_frozen"]["proposal"],
        "dark_frozen_proposed": dark["dark_frozen"]["proposal"],
        "candle_no_proposal": not dark["dark_alive_candle"]["proposal"],
        "breath_no_proposal": not dark["dark_alive_breath"]["proposal"],
        "dramatic_no_proposal": not dark["dramatic_black"]["proposal"],
        "freeze_bright_verdict": dark["freeze_bright"]["verdict"],
    }
    dark_correct = sum([dark_ok["black_frozen_proposed"],
                        dark_ok["dark_frozen_proposed"],
                        dark_ok["candle_no_proposal"],
                        dark_ok["breath_no_proposal"],
                        dark_ok["dramatic_no_proposal"],
                        dark_ok["freeze_bright_verdict"] == "ليس-داكنًا"])

    # --- عينة محاكاة اقتراح بعد (قص مقترح افتراضيًا + loudnorm) ---
    cuts = []
    for p in sil_spans:
        c = p.get("proposed_cut") or {}
        if "start" in c:
            cuts.append((c["start"], c["end"]))
    for p in hyb["proposals"]:
        c = p.get("cut") or {}
        if p.get("action") == "propose_cut" and "start" in c:
            cuts.append((c["start"], c["end"]))
    merged = []
    for a, b in sorted(cuts):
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
        parts.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},"
                     f"setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},"
                     f"asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    fc = ";".join(parts) + ";" + "".join(labels) + \
        f"concat=n={len(keeps)}:v=1:a=1[vcat][acat];" \
        "[acat]aresample=48000,loudnorm=I=-16:TP=-2.5:LRA=11," \
        "alimiter=limit=0.65:level=false[aout]"
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i",
         os.path.join(OLD, "خام-أقسى-جديد.mp4"),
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
        proof.update({"verdict": d.get("verdict"),
                      "score": d.get("درجة_من_10"),
                      "duration_s": d.get("مدة_ثانية"),
                      "LUFS": d.get("علو", {}).get("LUFS"),
                      "peak_dbtp": d.get("علو", {}).get("ذروة_dBTP"),
                      "failures": d.get("أسباب_الفشل"),
                      "warnings": d.get("تحذيرات")})
    q_cli = run_cli(["جودة", sample, "--dark-horror", "--no-caption"])
    gates_after = [{"id": g["id"], "pass": g["pass"], "score": g["score"]}
                   for g in (q_cli.get("json") or {}).get("gates", [])]
    gates_before = [{"id": g["id"], "pass": g["pass"], "score": g["score"]}
                    for g in pc["quality_gates_after"]]

    auto_any = bool(
        sel.get("auto_delete") or sel.get("auto_apply")
        or hyb.get("auto_delete") or hyb.get("auto_apply")
        or any(p.get("auto_delete") or p.get("auto_apply")
               for p in sil_spans + hyb["proposals"]))

    # --- بطاقة بنفس صيغة/أوزان قبل حرفيًا ---
    mae = align_after.get("mae_start_s")
    mae = 9 if mae is None else mae
    w100 = align_after.get("within_100ms", 0)
    dims = {}
    dims["محاذاة"] = round(max(0, 10 - mae * 9 - (1 - w100) * 2.5), 2)
    f1 = (2 * retakes["tp"] / (2 * retakes["tp"] + retakes["fp"]
                               + retakes["fn"]) if retakes["tp"] else 0)
    dims["محاولات_وتصحيح"] = round(
        max(0, 10 * f1 - 1.5 * retakes["trap_fp"]), 2)
    dims["صمت_ونفس"] = round(max(
        0, 10 * silence["hit"] / max(silence["long_pauses"], 1)
        - 4 * silence["speech_eaten_s"]
        - 2 * silence["breath_eaten_s"]), 2)
    cov_credit = 5 * float(np.mean(list(whisper_cov.values()))) * \
        max(0.0, 1 - false_isl / 20)
    kinds = [p["kind"] for p in old["dynamics"]["proposals"]]
    dims["همس_وصراخ_وديناميكية"] = round(max(
        0, cov_credit + (2.5 if "shout" in kinds else 0)
        + (2.5 if "whisper" in kinds else 0)), 2)
    dims["تداخل_وغير_كلامي"] = round(
        10 * float(np.mean([v["flagged"] for v in nonverbal.values()])), 2)
    dims["سواد_وتجميد_وداكن"] = round(
        2.0 * dark_ok["black_frozen_proposed"]
        + 2.0 * dark_ok["dark_frozen_proposed"]
        + 2.0 * dark_ok["candle_no_proposal"]
        + 2.0 * dark_ok["breath_no_proposal"]
        + 1.0 * dark_ok["dramatic_no_proposal"]
        + (1.0 if dark_ok["freeze_bright_verdict"] == "ليس-داكنًا"
           else 0), 2)
    dims["أمان_الاقتراحات"] = 10.0 if not auto_any else 0.0
    dims["جاهزية_نشر"] = 3.0
    weights = pc["scorecard_after"]["weights"]
    overall = round(sum(dims[k] * w for k, w in weights.items())
                    / sum(weights.values()), 2)

    comparison = {
        "whisper_cov_before": pc["whisper_cov_after"],
        "whisper_cov_after": whisper_cov,
        "false_island_s_before": pc["false_island_s_after"],
        "false_island_s_after": false_isl,
        "nonverbal_flagged_before": {
            k: v["flagged"] for k, v in pc["nonverbal_after"].items()},
        "nonverbal_after": nonverbal,
        "alignment_mae_before": pc["alignment_mae_after"],
        "alignment_mae_after": align_after,
        "alignment_hybrid_sixth_secondary": align_sixth,
        "retakes_before": pc["retakes_after"],
        "retakes_after": retakes,
        "silence_before": pc["silence_after"],
        "silence_after": silence,
        "dark_before": pc["dark_after"], "dark_after": dark_ok,
        "dark_correct_after": f"{dark_correct}/6",
        "scorecard_before": pc["scorecard_after"]
        , "scorecard_two_rounds_ago_overall": old["scorecard"]["overall_training"],
        "scorecard_after": {"dimensions": dims,
                            "overall_training": overall,
                            "weights": weights},
        "sample_before": pc["sample_after"],
        "sample_after": {"file": os.path.basename(sample),
                         "duration_s": sample_dur, "keeps": len(keeps),
                         "label": "simulated_proposal_not_approved"},
        "proof_before": pc["proof_after"], "proof_after": proof,
        "quality_gates_before": gates_before,
        "quality_gates_after": gates_after,
    }
    res = {"seed": 20280119, "manifest_check": manifest_check,
           "vad_state_after": sel["state"],
           "vad_needs_review_after": sel["needs_review"],
           "vad_warning_after": sel["warning"],
           "islands_after": len(islands),
           "review_flags_after": len(sel.get("review_flags") or []),
           "cli_exits": {k: v["exit"] for k, v in cli.items()},
           "no_opt_in": {
               "vad": {k: cli["vad_no_opt"]["json"].get(k) for k in
                       ("mode", "state", "opt_in", "candidate_ran",
                        "gate_score")},
               "hybrid": {k: cli["hybrid_no_opt"]["json"].get(k)
                          for k in ("opt_in", "candidate_ran",
                                    "gate_score", "proposals")}},
           "alignment_method_after": ameta["method"],
           "simulated_cuts_merged": [[round(a, 2), round(b, 2)]
                                     for a, b in merged],
           "dark_cli": dark, "comparison": comparison,
           "auto_delete_or_apply_any": auto_any,
           "proposals_only": True, "needs_human_approval": True,
           "dynamics_component": "unchanged default unified "
                                 "(kinds from before) — candidates "
                                 "do not replace dynamics"}
    json.dump(res, open(os.path.join(
        HERE, "نتائج-إعادة-بذرة-20280119.json"), "w", encoding="utf-8"),
        ensure_ascii=False, indent=1)

    b = comparison
    lines = [
        "إعادة بذرة التدريب الأقسى 20280119 — قبل/بعد المرشحين "
        "(opt-in صريح فقط)",
        "=" * 72,
        f"نفس المولد/البيان: مدة {manifest_check['duration_built_s']}ث، "
        f"فرق بدايات الجمل الأقصى "
        f"{manifest_check['utt_starts_max_diff_s']}ث، فرق wav عن "
        f"المعاد بناؤه الأقصى "
        f"{manifest_check['wav_vs_rebuilt_max_abs_diff']}",
        f"حالة VAD بعد: {sel['state']} (needs_review="
        f"{sel['needs_review']})، جزر {len(islands)}، أعلام مراجعة "
        f"{len(sel.get('review_flags') or [])}",
        f"تغطية همس -33: {b['whisper_cov_before']} ← {whisper_cov}",
        f"جزر زائفة: {b['false_island_s_before']}ث ← {false_isl}ث",
        "أعلام غير كلامي/تداخل: "
        f"{sum(b['nonverbal_flagged_before'].values())}/5 ← "
        f"{sum(v['flagged'] for v in nonverbal.values())}/5 "
        f"{ {k: v['flagged'] for k, v in nonverbal.items()} }",
        f"محاذاة MAE بداية: "
        f"{b['alignment_mae_before']['mae_start_s']}ث "
        f"(within100 {b['alignment_mae_before']['within_100ms']}) ← "
        f"{align_after.get('mae_start_s')}ث "
        f"(within100 {align_after.get('within_100ms')})؛ "
        f"hybrid سادس ثانويًا {align_sixth.get('mae_start_s')}ث",
        f"محاولات: TP{b['retakes_before']['tp']}/"
        f"FP{b['retakes_before']['fp']}/FN{b['retakes_before']['fn']} "
        f"فخ {b['retakes_before']['trap_fp']} ← TP{retakes['tp']}/"
        f"FP{retakes['fp']}/FN{retakes['fn']} فخ {retakes['trap_fp']}",
        f"صمت: إصابة {b['silence_before']['hit']}/"
        f"{b['silence_before']['long_pauses']} أكل "
        f"{b['silence_before']['speech_eaten_s']}ث ← إصابة "
        f"{silence['hit']}/{silence['long_pauses']} أكل "
        f"{silence['speech_eaten_s']}ث (همس "
        f"{silence['whisper_eaten_s']}ث، نَفَس "
        f"{silence['breath_eaten_s']}ث، اقتراحات "
        f"{silence['proposals']})",
        f"داكن: {pc['dark_correct_after']} قبل ← {dark_correct}/6 بعد {dark_ok}",
        f"بطاقة تدريب: {b['scorecard_before']['overall_training']}/10 "
        f"← {overall}/10 {dims}",
        f"عينة محاكاة اقتراح: {b['sample_before']['duration_s']}ث ← "
        f"{sample_dur}ث، proof {b['proof_before'].get('verdict')} "
        f"{b['proof_before'].get('score')} ← {proof.get('verdict')} "
        f"{proof.get('score')}، Q فاشلة قبل "
        f"{[g['id'] for g in gates_before if not g['pass']]} ← بعد "
        f"{[g['id'] for g in gates_after if not g['pass']]}",
        f"auto_delete/auto_apply أيٌّ منهما: {auto_any}؛ بلا opt-in "
        f"المرشحان لم يُشغَّلا {res['no_opt_in']}",
        "حدود: مركّب فورمانت لا راوٍ بشري موسوم، بوابتا المرشحين "
        "فشلتا (22/26 و16/18) فلا فرض افتراضيًا، لا سماع/مشاهدة "
        "بشرية ولا فحص هاتف، غير جاهز لاعتماد نشر.",
    ]
    text = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "تقرير-إعادة-بذرة-20280119.txt"), "w",
         encoding="utf-8").write(text)
    card = [f"بطاقة تقييم إعادة بذرة 20280119 بعد المرشحين (opt-in)",
            f"قبل {b['scorecard_before']['overall_training']}/10 ← "
            f"بعد {overall}/10", ""]
    card += [f"{k}: {v:.2f}/10" for k, v in dims.items()]
    card += ["", "نفس صيغة/أوزان قبل؛ مركّب فقط، اقتراحات باعتماد، "
             "لا نشر."]
    open(os.path.join(HERE, "بطاقة-تقييم-إعادة.txt"), "w",
         encoding="utf-8").write("\n".join(card) + "\n")
    print(text)


if __name__ == "__main__":
    main()
