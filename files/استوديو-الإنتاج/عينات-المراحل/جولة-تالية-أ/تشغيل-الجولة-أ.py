#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عينة فعلية جولة البناء التالية أ: نواة+محرك استئناف+كشف قص+كابشن آمن+صوت بسقف.
المدخل: خام كلام حقيقي وتفريغه الموجودان في عينات-المراحل/تفريغ-وقص (بلا إعادة تفريغ).
تشغيل: python3 تشغيل-الجولة-أ.py   (التشغيل الثاني يجب أن يتخطى كل المراحل)"""
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
FILES = os.path.dirname(STUDIO)
sys.path.insert(0, STUDIO)


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STUDIO, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


core = load("core_a", "نواة-البرنامج.py")
engine = load("engine_a", "محرك-داخلي.py")
taf = load("taf_a", "تفريغ-وقص.py")
audio = load("audio_a", "audio.py")
proofmod = load("proof_a", "proof.py")

RAW = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3")
TRANSCRIPT = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "تفريغ.json")
BROLL = os.path.join(STUDIO, "عينة-المحرر", "broll-باب.jpg")
SFX = os.path.join(FILES, "مكتبة-ملحقات-Story-Nox", "01-الصوت",
                   "doors", "door-knock-03.wav")
FONTS = os.path.join(FILES, "مكتبة-ملحقات-Story-Nox",
                     "04-النصوص-والفونتات", "Cairo")

P_PROJECT = os.path.join(HERE, "مشروع-العينة.json")
P_PROPOSALS = os.path.join(HERE, "اقتراحات-القص.json")
P_ASS = os.path.join(HERE, "كابشن-آمن.ass")
P_CUT = os.path.join(HERE, "صوت-مقصوص.wav")
P_CLEAN = os.path.join(HERE, "صوت-منظف.wav")
P_FINAL_AUDIO = os.path.join(HERE, "صوت-نهائي.wav")
P_VIDEO = os.path.join(HERE, "عينة-جولة-تالية-أ.mp4")
P_PROOF = os.path.join(HERE, "عينة-جولة-تالية-أ-proof.json")
P_REPORT = os.path.join(HERE, "تقرير-الجولة-أ.json")


def dump(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def main():
    total = taf.duration(RAW)
    with open(TRANSCRIPT, encoding="utf-8") as f:
        result = taf.apply_glossary(json.load(f))
    sentences = result["sentences"]
    pipe = engine.Pipeline(HERE)

    def stage_project():
        errors = core.validate_pipeline()
        if errors:
            raise RuntimeError(f"بنية الخط تالفة: {errors}")
        project = core.Project.from_dict({
            "name": "عينة جولة تالية أ", "clips": [{"path": RAW, "end": total}],
            "style": "horror_cold",
            "captions": {"font_size": 59},
            "audio": {"target_lufs": -16, "true_peak": -1.5,
                      "sfx_ceiling_lufs": -28},
            "export": {"targets": ["draft"]}})
        errs = project.validate()
        if errs:
            raise RuntimeError(f"مشروع غير صالح: {errs}")
        project.save(P_PROJECT)
        return {"next_stage_after_ingest": core.next_stage(["ingest"]),
                "pipeline_errors": errors}

    pipe.stage("مشروع", stage_project, inputs=[RAW, TRANSCRIPT],
               outputs=[P_PROJECT], extra="core-v2")

    def stage_detect():
        proposals = taf.detect(sentences, total)
        keeps = taf.keep_ranges(total, proposals)
        dump(P_PROPOSALS, {"proposals": proposals, "keeps": keeps,
                           "raw_duration": round(total, 2),
                           "kept_duration": round(sum(b - a for a, b in keeps), 2)})
        return {"proposals": proposals, "keeps": keeps}

    det = pipe.stage("كشف-قص", stage_detect, inputs=[TRANSCRIPT],
                     outputs=[P_PROPOSALS], extra="detect-v2-breath")
    keeps = [tuple(k) for k in det["keeps"]]

    def stage_caption():
        events = taf.build_ass(sentences, keeps, P_ASS, width=720, height=1280)
        return {"caption_events": events, "size": "720x1280",
                "margin_v_px": round(1280 * 0.22)}

    cap = pipe.stage("كابشن", stage_caption, inputs=[TRANSCRIPT, P_PROPOSALS],
                     outputs=[P_ASS], extra="ass-safe-v2")

    def stage_audio():
        expr = "+".join(f"between(t,{a},{b})" for a, b in keeps)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", RAW,
                        "-af", f"aselect='{expr}',asetpts=N/SR/TB,aresample=48000",
                        "-c:a", "pcm_s16le", P_CUT], check=True)
        clean = audio.clean_voice(P_CUT, P_CLEAN)
        # موضع طرقة الباب: أول كلمة «طرقة» بعد إعادة التوقيت على القص
        knock_at = 0.5
        for s in sentences:
            for w in s["words"]:
                if w["word"] in ("طرقة", "طرق"):
                    mapped = taf.remap_time(w["start"], keeps)
                    if mapped is not None:  # تجاوز المحاولة المحذوفة
                        knock_at = round(mapped, 2)
                        break
            else:
                continue
            break
        mix = audio.mix_sfx_under_voice(P_CLEAN, SFX, P_FINAL_AUDIO,
                                        sfx_at=knock_at)
        return {"clean_voice": clean, "sfx_source": SFX, "mix": mix}

    aud = pipe.stage("صوت", stage_audio, inputs=[RAW, P_PROPOSALS, SFX],
                     outputs=[P_CUT, P_CLEAN, P_FINAL_AUDIO],
                     extra="clean+sfx-ceiling-v3-limiter")

    def stage_render():
        new_total = sum(b - a for a, b in keeps)
        vf = (f"scale=800:1422:force_original_aspect_ratio=increase,"
              f"crop=720:1280:x='40+30*sin(t*0.5)':y=70,"
              f"eq=brightness=-0.04:saturation=0.85,vignette=PI/5,"
              f"ass='{P_ASS}':fontsdir='{FONTS}'")
        subprocess.run(["ffmpeg", "-y", "-v", "error",
                        "-loop", "1", "-t", str(round(new_total, 3)), "-i", BROLL,
                        "-i", P_FINAL_AUDIO,
                        "-vf", vf, "-map", "0:v", "-map", "1:a",
                        "-t", str(round(new_total, 3)), "-r", "24",
                        "-c:v", "libx264", "-preset", "veryfast",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000",
                        P_VIDEO], check=True)
        return {"duration": round(taf.duration(P_VIDEO), 2)}

    vid = pipe.stage("رندر", stage_render, inputs=[P_ASS, P_FINAL_AUDIO, BROLL],
                     outputs=[P_VIDEO], extra="720x1280-v2")

    def stage_proof():
        rep = proofmod.proof(P_VIDEO, outdir=HERE)
        return {"verdict": rep["verdict"], "حكم": rep["حكم"],
                "مدة": rep.get("مدة_ثانية"), "علو": rep.get("علو"),
                "أسباب_الفشل": rep.get("أسباب_الفشل"),
                "تحذيرات": rep.get("تحذيرات")}

    prf = pipe.stage("proof", stage_proof, inputs=[P_VIDEO],
                     outputs=[P_PROOF], extra="proof-v2")
    state = pipe.finish()

    # إثبات الاستئناف: خط جديد على نفس المجلد يجب أن يتخطى مرحلة الكشف
    pipe2 = engine.Pipeline(HERE)
    before = {s["name"]: s.get("attempts") for s in pipe2.state["stages"]}
    pipe2.stage("كشف-قص", lambda: (_ for _ in ()).throw(
        RuntimeError("يجب ألا تُنفَّذ عند الاستئناف")),
        inputs=[TRANSCRIPT], outputs=[P_PROPOSALS], extra="detect-v2-breath")
    after = {s["name"]: s.get("attempts") for s in pipe2.state["stages"]}
    resume_ok = before == after

    report = {"raw_duration": round(total, 2),
              "keeps": keeps, "proposals": det["proposals"],
              "caption": cap, "audio": aud, "video": vid, "proof": prf,
              "pipeline_ok": state["ok"], "resume_skip_verified": resume_ok,
              "stages": [{"name": s["name"], "ok": s["ok"],
                          "attempts": s.get("attempts"),
                          "skipped_resume": s.get("skipped_resume")}
                         for s in pipe2.state["stages"]]}
    dump(P_REPORT, report)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    if not state["ok"] or prf["verdict"] != "pass" or not resume_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
