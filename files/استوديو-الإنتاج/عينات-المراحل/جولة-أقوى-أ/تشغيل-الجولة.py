#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عينة جولة أقوى أ عبر الأساس: نواة (مشروع/إعدادات) ← محرك (مراحل/بوابات/
استئناف) ← صوت مرحلي نحو -16/-1.5 + كابشن كلمة بكلمة مقروء ← proof.
نفس خام/تفريغ الجولة السابقة للمقارنة العادلة (بلا إعادة تفريغ/مدفوع).
تشغيل: python3 تشغيل-الجولة.py  (داخليًا مرتان: الثانية تثبت الاستئناف)"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
FILES = os.path.dirname(STUDIO)
sys.path.insert(0, STUDIO)


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(STUDIO, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


core = load("core_strong_a", "نواة-البرنامج.py")
engine = load("engine_strong_a", "محرك-داخلي.py")
taf = load("taf_strong_a", "تفريغ-وقص.py")
audio = load("audio_strong_a", "audio.py")
proofmod = load("proof_strong_a", "proof.py")

RAW = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3")
TRANSCRIPT = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "تفريغ.json")
OLD = os.path.join(STUDIO, "عينات-المراحل", "جولة-تالية-أ")
BROLL = os.path.join(STUDIO, "عينة-المحرر", "broll-باب.jpg")
SFX = os.path.join(FILES, "مكتبة-ملحقات-Story-Nox", "01-الصوت",
                   "doors", "door-knock-03.wav")
FONTS = os.path.join(FILES, "مكتبة-ملحقات-Story-Nox",
                     "04-النصوص-والفونتات", "Cairo")
P = lambda n: os.path.join(HERE, n)
dump = lambda path, data: json.dump(
    data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def run_pipeline():
    total = taf.duration(RAW)
    sentences = taf.apply_glossary(
        read_json(TRANSCRIPT))["sentences"]
    project = core.Project.from_dict({
        "name": "عينة جولة أقوى أ", "clips": [{"path": RAW, "end": total}],
        "style": "horror_cold",
        "captions": {"width": 720, "height": 1280, "max_words": 3},
        "audio": {"target_lufs": -16.0, "true_peak": -1.5,
                  "sfx_ceiling_lufs": -28.0, "below_voice_db": 12.0,
                  "duck": True},
        "export": {"targets": ["draft"]}})
    acfg, ccfg = project.audio_config(), project.caption_config()
    pipe = engine.Pipeline(HERE)

    def stage_project():
        errs = project.validate() + core.validate_pipeline()
        if errs:
            raise RuntimeError(f"مشروع/خط غير صالح: {errs}")
        project.save(P("مشروع-العينة.json"))
        return {"audio_config": acfg, "caption_config": ccfg}

    pipe.stage("مشروع", stage_project, inputs=[RAW, TRANSCRIPT],
               outputs=[P("مشروع-العينة.json")],
               extra=json.dumps([acfg, ccfg], sort_keys=True))

    def stage_detect():
        proposals = taf.detect(sentences, total)
        keeps = taf.keep_ranges(total, proposals)
        dump(P("اقتراحات-القص.json"),
             {"proposals": proposals, "keeps": keeps})
        return {"proposals": proposals, "keeps": [list(k) for k in keeps]}

    det = pipe.stage("كشف-قص", stage_detect, inputs=[TRANSCRIPT],
                     outputs=[P("اقتراحات-القص.json")], extra="detect-v2")
    keeps = [tuple(k) for k in det["keeps"]]
    kept = sum(b - a for a, b in keeps)

    def stage_caption():
        events, rep = taf.build_ass(
            sentences, keeps, P("كابشن-مقروء.ass"),
            width=ccfg["width"], height=ccfg["height"],
            max_words=ccfg["max_words"], max_chars=ccfg["max_chars"],
            max_group_s=ccfg["max_group_s"], font_scale=ccfg["font_scale"],
            return_report=True, total_s=kept)
        dump(P("رقائق-كابشن.json"), taf.caption_chips(sentences, keeps))
        return {"events": events, "report": rep,
                "qc": taf.caption_qc(P("كابشن-مقروء.ass"),
                                     ccfg["width"], ccfg["height"])}

    cap = pipe.stage(
        "كابشن", stage_caption,
        inputs=[TRANSCRIPT, P("اقتراحات-القص.json")],
        outputs=[P("كابشن-مقروء.ass"), P("رقائق-كابشن.json")],
        extra="ass-word-v3:" + json.dumps(ccfg, sort_keys=True),
        gate=lambda r: engine.caption_gate(P("كابشن-مقروء.ass"),
                                           ccfg["width"], ccfg["height"]))

    def stage_audio():
        expr = "+".join(f"between(t,{a},{b})" for a, b in keeps)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", RAW, "-af",
                        f"aselect='{expr}',asetpts=N/SR/TB,aresample=48000",
                        "-c:a", "pcm_s16le", P("صوت-مقصوص.wav")], check=True)
        clean = audio.clean_voice(P("صوت-مقصوص.wav"), P("صوت-منظف.wav"))
        knock_at = 0.5
        for s in sentences:
            for w in s["words"]:
                if w["word"] in ("طرقة", "طرق"):
                    m = taf.remap_time(w["start"], keeps)
                    if m is not None:
                        knock_at = round(m, 2)
                        break
            else:
                continue
            break
        mix = audio.mix_sfx_under_voice(
            P("صوت-منظف.wav"), SFX, P("صوت-نهائي.wav"), sfx_at=knock_at,
            ceiling_lufs=acfg["sfx_ceiling_lufs"],
            below_voice_db=acfg["below_voice_db"], duck=acfg["duck"])
        dump(P("موجة-صوتية.json"),
             audio.waveform_peaks(P("صوت-نهائي.wav"), 240))
        return {"تنظيف": clean, "مكس": mix,
                "مفتش": audio.audio_inspector(P("صوت-نهائي.wav"))}

    aud = pipe.stage(
        "صوت", stage_audio,
        inputs=[RAW, P("اقتراحات-القص.json"), SFX],
        outputs=[P("صوت-مقصوص.wav"), P("صوت-منظف.wav"),
                 P("صوت-نهائي.wav"), P("موجة-صوتية.json")],
        extra="staged-v4:" + json.dumps(acfg, sort_keys=True),
        gate=lambda r: engine.audio_gate(P("صوت-نهائي.wav"),
                                         acfg["target_lufs"],
                                         acfg["true_peak"], tol_lufs=1.0))

    def stage_render():
        vf = (f"scale=800:1422:force_original_aspect_ratio=increase,"
              f"crop=720:1280:x='40+30*sin(t*0.5)':y=70,"
              f"eq=brightness=-0.04:saturation=0.85,vignette=PI/5,"
              f"ass='{P('كابشن-مقروء.ass')}':fontsdir='{FONTS}'")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1",
                        "-t", str(round(kept, 3)), "-i", BROLL,
                        "-i", P("صوت-نهائي.wav"), "-vf", vf,
                        "-map", "0:v", "-map", "1:a",
                        "-t", str(round(kept, 3)), "-r", "24",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                        "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                        P("عينة-جولة-أقوى-أ.mp4")], check=True)
        return {"duration": round(kept, 2)}

    pipe.stage("رندر", stage_render,
               inputs=[BROLL, P("صوت-نهائي.wav"), P("كابشن-مقروء.ass")],
               outputs=[P("عينة-جولة-أقوى-أ.mp4")], extra="render-v3")

    def stage_proof():
        rep = proofmod.proof(P("عينة-جولة-أقوى-أ.mp4"), outdir=HERE,
                             expect={"width": 720, "height": 1280, "fps": 24})
        return {k: rep.get(k) for k in
                ("verdict", "حكم", "درجة_من_10", "مدة_ثانية", "علو",
                 "أسباب_الفشل", "تحذيرات", "كونتاكت")}

    prf = pipe.stage(
        "proof", stage_proof, inputs=[P("عينة-جولة-أقوى-أ.mp4")],
        outputs=[P("عينة-جولة-أقوى-أ-proof.json"),
                 P("عينة-جولة-أقوى-أ-كونتاكت.jpg")], extra="proof-v3",
        gate=lambda r: (r["verdict"] == "pass", r["أسباب_الفشل"]))
    state = pipe.finish()
    return {"det": det, "cap": cap, "aud": aud, "proof": prf,
            "sentences": sentences, "state": state}


def main():
    first = run_pipeline()
    second = run_pipeline()  # استئناف: كل المراحل يجب أن تُتخطى
    skipped = [s["name"] for s in second["state"]["stages"]
               if s.get("skipped_resume")]
    report = {
        "keeps": first["det"]["keeps"],
        "قياس_قبل_الجولة_السابقة": {
            "صوت_نهائي_قديم": audio.audio_inspector(
                os.path.join(OLD, "صوت-نهائي.wav"))["علو"],
            "فيديو_قديم_AAC": audio._summary(audio.measure_loudness(
                os.path.join(OLD, "عينة-جولة-تالية-أ.mp4")))},
        "صوت": first["aud"], "كابشن": first["cap"],
        "بحث_كابشن_الباب": taf.search_captions(first["sentences"], "الباب",
                            [tuple(k) for k in first["det"]["keeps"]]),
        "proof": first["proof"],
        "استئناف_المرور_الثاني_تخطى": skipped,
        "مراحل": [{"name": s["name"], "ok": s["ok"],
                   "attempts": s["attempts"],
                   "skipped_resume": s.get("skipped_resume")}
                  for s in second["state"]["stages"]],
        "خط_ناجح": second["state"]["ok"],
    }
    dump(P("تقرير-الجولة.json"), report)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
