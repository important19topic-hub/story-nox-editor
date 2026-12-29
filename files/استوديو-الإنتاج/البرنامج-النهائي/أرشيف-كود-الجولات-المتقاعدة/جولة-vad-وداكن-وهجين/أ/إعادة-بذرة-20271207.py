#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إعادة تدريب أقسى بذرة 20271207 بنفس المولّد/البيانات قبل/بعد VAD متكيف.

المولّد الأصلي: جولة-hybrid-تالٍ/ج/تدريب-خام-أقسى.py build()
بنفس البذرة والخطة — يُتحقق أن أرقام «قبل» تطابق الموثقة
(زائفة 23.188ث، MAE ‏5.834ث، صمت v5 صفر) قبل اعتماد المقارنة.
بعد = البرنامج-النهائي/vad-متكيف-ضجيج.py. اقتراحات فقط،
auto_delete/auto_apply=False، لا تعديل برنامج.py ولا حالة البناء.
فحص تعميم إضافي: نفس مولّد الأقسى ببذور أخرى + خطتا v5
الأوسع dev/heldout (موسيقى) قبل/بعد بنفس التعريفات.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import hashlib
import importlib.util
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")
GEN_DIR = os.path.join(STUDIO, "جولة-hybrid-تالٍ", "ج")


def load(key, path):
    spec = importlib.util.spec_from_file_location(key, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def silence_metrics(spans, utts, events, lead):
    def eaten(spans, targets):
        return round(sum(
            max(0.0, min(p["proposed_cut"]["end"], b)
                - max(p["proposed_cut"]["start"], a))
            for p in spans for a, b in targets), 3)
    long_pauses = [(0.0, lead)] + [
        (u["end"], u["end"] + u["pause_after"]) for u in utts
        if u["pause_after"] >= 2.4]
    hit = sum(1 for a, b in long_pauses
              if any(p["start"] < b and p["end"] > a for p in spans))
    breaths = [(e["start"], e["end"]) for e in events
               if "breath" in e["type"]]
    return {"proposals": len(spans), "long_pauses": len(long_pauses),
            "hit": hit,
            "speech_eaten_s": eaten(
                spans, [(u["start"], u["end"]) for u in utts]),
            "breath_eaten_s": eaten(spans, breaths)}


def evaluate(gen, real, v5, vad, data, lead):
    utts, raw, events = data["utts"], data["raw"], data["events"]
    script = "\n".join(u["text"] for u in utts)
    ev = {}
    for e in events:
        ev.setdefault(e["type"], []).append(e)

    # قبل: v5 كما هو
    isl_b, bur_b, meta_b = v5.speech_islands_v5(raw)
    sil_b, _ = v5.propose_silence_cuts_v5(raw)
    words_b, _ = v5.align_wider(script, raw)
    # بعد: متكيف
    isl_a, bur_a, meta_a = vad.speech_islands_adaptive(raw)
    denoised = meta_a.pop("_denoised", None)
    sil_a, _ = vad.propose_silence_cuts_adaptive(raw)
    words_a, ameta_a = vad.align_adaptive(script, raw)

    def cov(isl, kind):
        e = ev[kind][0]
        return gen.coverage(isl, e["start"], e["end"])

    flags_a = isl_a + bur_a + meta_a.get("review_flags", [])
    kinds_a = {}
    for e_type in ("whisper", "whisper2", "shout_clipped", "laugh",
                   "cry", "overlap_voice"):
        if e_type in ev:
            e = ev[e_type][0]
            kinds_a[e_type] = sorted({
                z.get("kind") for z in isl_a
                if z["start"] < e["end"] and z["end"] > e["start"]
                and z.get("kind")})
    res = {
        "duration_s": round(len(raw) / 16000, 2),
        "before_v5": {
            "islands": len(isl_b),
            "false_island_s": v5._false_island_seconds(
                isl_b, utts, events),
            "whisper_cov": cov(isl_b, "whisper")
            if "whisper" in ev else None,
            "whisper2_cov": cov(isl_b, "whisper2")
            if "whisper2" in ev else None,
            "silence": silence_metrics(sil_b, utts, events, lead),
            "alignment": real.timing_metrics(words_b, data["words"]),
        },
        "after_adaptive": {
            "islands": len(isl_a), "bursts": len(bur_a),
            "kinds": meta_a["kinds"],
            "false_island_s": v5._false_island_seconds(
                isl_a, utts, events),
            "whisper_cov": cov(isl_a, "whisper")
            if "whisper" in ev else None,
            "whisper2_cov": cov(isl_a, "whisper2")
            if "whisper2" in ev else None,
            "shout_cov": cov(isl_a, "shout_clipped")
            if "shout_clipped" in ev else None,
            "overlap_cov": cov(isl_a, "overlap_voice")
            if "overlap_voice" in ev else None,
            "kinds_at_events": kinds_a,
            "review_flags": meta_a.get("review_flags", []),
            "breath_bursts": [
                {"start": z["start"], "end": z["end"]}
                for z in bur_a if z["type"] == "breath_or_burst_review"],
            "silence": silence_metrics(sil_a, utts, events, lead),
            "alignment": real.timing_metrics(words_a, data["words"]),
            "floor": meta_a["floor"],
            "islands_list": isl_a, "bursts_list": bur_a,
            "silence_proposals": sil_a,
        },
        "selection": vad.select_vad_mode(raw),
        "auto_delete_any": any(
            p.get("auto_delete") for p in sil_a + bur_a
            + meta_a.get("review_flags", [])),
        "auto_apply_any": any(p.get("auto_apply") for p in sil_a),
        "proposals_only": True,
    }
    return res, denoised, words_a


def main():
    gen = load("rerun_gen", os.path.join(GEN_DIR, "تدريب-خام-أقسى.py"))
    vad = load("rerun_vad", os.path.join(FINAL, "vad-متكيف-ضجيج.py"))
    real, v5, data = gen.build()
    assert gen.SEED == 20271207
    # تحقق البيانات نفسها: بيان الجولة السابقة + بصمة الخام
    manifest = read_json(os.path.join(GEN_DIR, "بيان-خام-أقسى.json"))
    same_utts = manifest["utterances"] == data["utts"]
    raw_hash = hashlib.sha256(
        np.asarray(data["raw"], dtype=np.float64).tobytes()).hexdigest()
    res, denoised, words_a = evaluate(gen, real, v5, vad, data, lead=4.5)
    res = {"seed": gen.SEED, "generator": "جولة-hybrid-تالٍ/ج/"
           "تدريب-خام-أقسى.py build()",
           "same_utterances_as_manifest": same_utts,
           "raw_sha256_float64": raw_hash, **res}
    b, a = res["before_v5"], res["after_adaptive"]
    res["baseline_reproduced"] = {
        "false_23.188": abs(b["false_island_s"] - 23.188) < 0.01,
        "mae_5.834": abs(b["alignment"]["mae_start_s"] - 5.834) < 0.01,
        "silence_0": b["silence"]["proposals"] == 0,
    }
    # بوابة هذه البذرة (مكشوفة الآن — لا تكفي للفرض افتراضيًا)
    res["gate_this_seed"] = {
        "false_island_s<2": a["false_island_s"] < 2.0,
        "mae_start_s<0.2": a["alignment"]["mae_start_s"] < 0.2,
        "silence_hit_all": a["silence"]["hit"]
        == a["silence"]["long_pauses"],
        "speech_eaten_0": a["silence"]["speech_eaten_s"] == 0,
        "breath_eaten_0": a["silence"]["breath_eaten_s"] == 0,
        "whisper_cov>=0.9": (a["whisper_cov"] or 0) >= 0.9,
        "whisper2_cov>=0.9": (a["whisper2_cov"] or 0) >= 0.9,
        "shout_classified": "shout" in a["kinds_at_events"].get(
            "shout_clipped", []),
        "overlap_flagged": any(
            f["type"] == "overlap_review" for f in a["review_flags"]),
        "laugh_cry_classified": (
            "laugh" in a["kinds_at_events"].get("laugh", [])
            and "cry" in a["kinds_at_events"].get("cry", [])),
    }
    res["gate_this_seed"]["all"] = all(res["gate_this_seed"].values())

    # تعميم: نفس مولّد الأقسى ببذور أخرى (خطة نفسها، توقيت/ضجيج آخر)
    gen_checks = []
    for seed in (20271208, 20280115, 20280202):
        gen.SEED = seed
        _r, _v, d2 = gen.build()
        r2, _den, _w = evaluate(gen, real, v5, vad, d2, lead=4.5)
        gen_checks.append({
            "seed": seed,
            "false_before": r2["before_v5"]["false_island_s"],
            "false_after": r2["after_adaptive"]["false_island_s"],
            "mae_before": r2["before_v5"]["alignment"].get("mae_start_s"),
            "mae_after": r2["after_adaptive"]["alignment"].get("mae_start_s"),
            "silence_after": r2["after_adaptive"]["silence"],
            "whisper_cov_after": r2["after_adaptive"]["whisper_cov"],
            "whisper2_cov_after": r2["after_adaptive"]["whisper2_cov"],
            "selected_mode": r2["selection"]["mode"],
            "suspect_bursts": [
                z for z in r2["after_adaptive"]["bursts_list"]
                if z["type"] == "suspect_quiet_review"],
        })
    gen.SEED = 20271207
    res["generalization_harder_other_seeds"] = gen_checks

    # تعميم: خطتا v5 الأوسع (موسيقى أعلى، همس -27) — تراجع؟
    wider_checks = []
    for plan in ("dev", "heldout"):
        d3 = v5.build_wider(plan)
        data3 = {"utts": d3["utterances"], "raw": d3["raw"],
                 "events": d3["events"], "words": d3["words_ref"]}
        r3, _den, _w = evaluate(gen, real, v5, vad, data3, lead=1.4)
        wider_checks.append({
            "plan": plan, "seed": d3["seed"],
            "false_before": r3["before_v5"]["false_island_s"],
            "false_after": r3["after_adaptive"]["false_island_s"],
            "mae_before": r3["before_v5"]["alignment"].get("mae_start_s"),
            "mae_after": r3["after_adaptive"]["alignment"].get("mae_start_s"),
            "within100_before": r3["before_v5"]["alignment"]
            .get("within_100ms"),
            "within100_after": r3["after_adaptive"]["alignment"]
            .get("within_100ms"),
            "silence_before": r3["before_v5"]["silence"],
            "silence_after": r3["after_adaptive"]["silence"],
            "whisper_cov_before": r3["before_v5"]["whisper_cov"],
            "whisper_cov_after": r3["after_adaptive"]["whisper_cov"],
            "selected_mode": r3["selection"]["mode"],
        })
    res["generalization_wider_v5_plans"] = wider_checks

    # عينة: منظّفة تحليل فقط (لا صوت نشر) + كلمات محاذاة
    if denoised is not None:
        vad.write_wav(os.path.join(HERE, "عينة-منظفة-تحليل-فقط.wav"),
                      denoised)
    res["aligned_words_after"] = words_a
    out_json = os.path.join(HERE, "نتائج-إعادة-بذرة-20271207.json")
    json.dump(res, open(out_json, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    lines = [
        "إعادة بذرة التدريب الأقسى 20271207 — VAD متكيف (مسار أ)",
        "=" * 60,
        "نفس المولّد/البيانات: جولة-hybrid-تالٍ/ج/تدريب-خام-أقسى.py",
        "build()، جمل مطابقة للبيان: %s، مدة %.2fث" % (
            same_utts, res["duration_s"]),
        "بصمة الخام float64 sha256: %s" % raw_hash,
        "",
        "قبل v5 (يُتحقق إعادة إنتاجه): زائفة %.3fث، MAE بداية %.3fث"
        " (داخل100ms %.3f)، صمت %d اقتراح (إصابة %d/%d، أكل كلام"
        " %.3fث)، جزر %d" % (
            b["false_island_s"], b["alignment"]["mae_start_s"],
            b["alignment"]["within_100ms"], b["silence"]["proposals"],
            b["silence"]["hit"], b["silence"]["long_pauses"],
            b["silence"]["speech_eaten_s"], b["islands"]),
        "بعد متكيف: زائفة %.3fث، MAE بداية %.3fث (وسيط %.3f،"
        " p90 %.3f، داخل100ms %.3f)، صمت %d اقتراح (إصابة %d/%d،"
        " أكل كلام %.3fث، أكل نَفَس %.3fث)، جزر %d %s + دفقات %d" % (
            a["false_island_s"], a["alignment"]["mae_start_s"],
            a["alignment"]["median_start_s"],
            a["alignment"]["p90_start_s"],
            a["alignment"]["within_100ms"], a["silence"]["proposals"],
            a["silence"]["hit"], a["silence"]["long_pauses"],
            a["silence"]["speech_eaten_s"],
            a["silence"]["breath_eaten_s"], a["islands"], a["kinds"],
            a["bursts"]),
        "همس -30 تغطية %.3f، همس -33 تغطية %.3f، صراخ تغطية %.3f"
        " مصنف %s، تداخل تغطية %.3f أعلام %s" % (
            a["whisper_cov"], a["whisper2_cov"], a["shout_cov"],
            a["kinds_at_events"].get("shout_clipped"), a["overlap_cov"],
            [(f["type"], f["start"], f["end"])
             for f in a["review_flags"]]),
        "أرضية: مدى ديناميكي %.2fdB، نوافذ %d، تحذيرات %s" % (
            a["floor"]["dynamic_range_db"], a["floor"]["windows"],
            a["floor"]["warnings"]),
        "بوابة هذه البذرة: %s" % res["gate_this_seed"],
        "منتقي الوضع: %s (v5 تغطية %.3f، متكيف %.3f)" % (
            res["selection"]["mode"], res["selection"]["v5_coverage"],
            res["selection"]["adaptive_coverage"]),
        "auto_delete=%s auto_apply=%s (اقتراحات فقط)" % (
            res["auto_delete_any"], res["auto_apply_any"]),
        "",
        "تعميم مولّد أقسى بذور أخرى (زائفة قبل←بعد، MAE قبل←بعد):",
    ]
    for g in gen_checks:
        lines.append(
            " بذرة %d: %.3f←%.3fث، %.3f←%.3fث، صمت إصابة %d/%d"
            " أكل %.3f، همس %.3f/%.3f" % (
                g["seed"], g["false_before"], g["false_after"],
                g["mae_before"] or -1, g["mae_after"] or -1,
                g["silence_after"]["hit"],
                g["silence_after"]["long_pauses"],
                g["silence_after"]["speech_eaten_s"],
                g["whisper_cov_after"], g["whisper2_cov_after"])
            + " منتقي=%s دفقات-همس-مشتبه=%d" % (
                g["selected_mode"], len(g["suspect_bursts"])))
    lines.append("تعميم خطتا v5 الأوسع/موسيقى (زائفة، MAE، صمت، همس):")
    for g in wider_checks:
        lines.append(
            " %s بذرة %d: زائفة %.3f←%.3fث، MAE %.3f←%.3fث"
            " (داخل100 %.3f←%.3f)، صمت %d/%d أكل %.3f ← %d/%d"
            " أكل %.3f، همس %.3f←%.3f" % (
                g["plan"], g["seed"], g["false_before"],
                g["false_after"], g["mae_before"] or -1,
                g["mae_after"] or -1,
                g["within100_before"] or -1,
                g["within100_after"] or -1,
                g["silence_before"]["hit"],
                g["silence_before"]["long_pauses"],
                g["silence_before"]["speech_eaten_s"],
                g["silence_after"]["hit"],
                g["silence_after"]["long_pauses"],
                g["silence_after"]["speech_eaten_s"],
                g["whisper_cov_before"], g["whisper_cov_after"])
            + " منتقي=%s" % g["selected_mode"])
    lines += [
        "",
        "حدود وتوصية: هذه البذرة صارت مكشوفة/مضبوطًا عليها، فنجاح",
        "بوابتها لا يبرر الفرض افتراضيًا. المتكيف وحده أسوأ من v5",
        "على موسيقى خطتي الأوسع وهمس -33 ببذور أخرى قد يفوت جزئيًا/",
        "كليًا (حماية مشتبه تقلل أكل الصمت لا تصنع جزيرة). التوصية:",
        "دمج كإنقاذ منتقًى فقط عند انهيار v5 (select_vad_mode) خلف",
        "علم/أمر صريح، ثم بوابة محتجزة جديدة تمامًا قبل أي افتراضي.",
        "مركّب فورمانت لا راوٍ بشري، لا",
        "سماع/مشاهدة بشرية ولا فحص هاتف، غير جاهز لاعتماد نشر.",
        "المنظّفة عينة تحليل فقط لا صوت نهائي.",
    ]
    report = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "تقرير-إعادة-بذرة-20271207.txt"), "w",
         encoding="utf-8").write(report)
    print(report)
    return 0 if res["baseline_reproduced"] and all(
        res["baseline_reproduced"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
