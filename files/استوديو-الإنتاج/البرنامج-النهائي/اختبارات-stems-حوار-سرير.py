#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات استخراج stems حوار/سرير من مسارات المشروع (Q3/14).

مشروع مركب بمسارات حوار ومؤثرات وموسيقى فعلية: stems مرندرة
ومقاسة بأرقام حرفية، Q3 بلا not_applicable حيث توجد مسارات،
غياب جانب = not_applicable معلن، غير المصنف/المضمّن لا نجاح
صامت، اقتراح 14 applied=False، وتكامل تصدير قانوني كامل.
التشغيل: python3 اختبارات-stems-حوار-سرير.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


stems_mod = load("dialogue_bed_stems", "stems-حوار-سرير.py")
q3 = load("q3_for_stems", "تقرير-علو-Q3.py")
gates = load("gates_for_stems", "بوابات-تصدير-08-14-15.py")
prog = load("final_program_stems", "برنامج.py")

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def project(tracks, house=None):
    return {"schema": "story-nox-unified/2", "name": "اختبار-stems",
            "timeline": {"width": 320, "height": 240, "fps": 24,
                         "tracks": tracks},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": {"targets": ["draft"]}, "notes": [], "broll": [],
            "house_spec": house or {}, "edit_requests": [],
            "approvals": {}, "provenance": {}}


def clip(cid, kind, source="", start=0.0, dur=3.0, text="", gain=0.0):
    return {"id": cid, "kind": kind, "source": source,
            "timeline_start": start, "source_in": 0.0,
            "source_out": dur if kind in ("video", "audio") else None,
            "duration": dur, "text": text, "opacity": 1.0,
            "gain_db": gain, "scale": 1.0}


def track(tid, kind, clips, z=0, muted=False):
    return {"id": tid, "kind": kind, "z_order": z, "muted": muted,
            "hidden": False, "clips": clips}


def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def sine_stereo(path, freq, amp, dur=3):
    expr = f"{amp}*sin(2*PI*{freq}*t)|{amp}*sin(2*PI*{freq}*t)"
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
         "-i", f"aevalsrc={expr}:s=48000:d={dur}",
         "-c:a", "pcm_s16le", path])


def sine_mono(path, freq, vol_db, dur=3):
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
         "-i", f"sine=frequency={freq}:sample_rate=48000:d={dur}",
         "-af", f"volume={vol_db}dB", "-c:a", "pcm_s16le", path])


def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def mix2(path, a, b):
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", a, "-i", b,
         "-filter_complex", "amix=inputs=2:normalize=0",
         "-c:a", "pcm_s16le", path])


with tempfile.TemporaryDirectory(prefix="stems-") as td:
    sine_stereo(os.path.join(td, "dialogue.wav"), 220, 0.16)
    sine_mono(os.path.join(td, "sfx.wav"), 880, -45)
    sine_mono(os.path.join(td, "music.wav"), 110, -50)
    sine_stereo(os.path.join(td, "loud-bed.wav"), 110, 0.14)

    def composite(bed_source="music.wav", house=None, extra=()):
        tracks = [
            track("رئيسي", "video", [clip("v1", "video", "bright.mp4")]),
            track("حوار", "audio", [clip("d1", "audio", "dialogue.wav")]),
            track("مؤثرات", "audio",
                  [clip("s1", "audio", "sfx.wav", start=0.5, dur=2.0,
                        gain=24.0)], z=1),
            track("موسيقى", "audio",
                  [clip("m1", "audio", bed_source, gain=24.0)], z=2),
        ] + list(extra)
        return project(tracks, house=house)

    # ---- 1) مركب كامل: حوار+مؤثرات+موسيقى، قياس حرفي بلا N/A
    out1 = os.path.join(td, "stems1")
    r = stems_mod.extract_stems(composite(), td, out1)
    print("STEMS-COMPOSITE:", json.dumps(
        {"sides": {s: {"status": r["sides"][s]["status"],
                       "measured": r["sides"][s]["measured"]}
                   for s in r["sides"]},
         "gaps_db": r["gaps_db"], "complete": r["complete"],
         "classification": r["classification"]}, ensure_ascii=False))
    check("مركب: stems الثلاثة مرندرة وملفاتها موجودة",
          all(r["sides"][s]["status"] == "rendered"
              and os.path.isfile(r["sides"][s]["path"])
              for s in ("dialogue", "bed", "sfx")), str(r["sides"]))
    check("مركب: مدة كل stem = مدة التايملاين 3ث (صمت التوقيت داخل القياس)",
          all(abs(probe_duration(r["sides"][s]["path"]) - 3.0) < 0.05
              for s in ("dialogue", "bed", "sfx")))
    dlg = r["sides"]["dialogue"]["measured"]["integrated_lufs"]
    bed = r["sides"]["bed"]["measured"]["integrated_lufs"]
    sfx = r["sides"]["sfx"]["measured"]["integrated_lufs"]
    check("مركب: أرقام LUFS حرفية وفجواتها حسابها exact",
          -19.0 < dlg < -14.0 and bed < dlg - 12.0 and sfx < dlg - 12.0
          and r["gaps_db"]["dialogue_to_bed_db"] == round(dlg - bed, 2)
          and r["gaps_db"]["dialogue_to_sfx_db"] == round(dlg - sfx, 2),
          f"dlg={dlg} bed={bed} sfx={sfx} gaps={r['gaps_db']}")
    check("مركب: اكتمال بلا غياب معلن وبلا غير مصنف وتقرير مكتوب",
          r["complete"] is True
          and r["absent_declared"] == {"dialogue": False, "bed": False}
          and r["classification"]["unclassified_audio_tracks"] == []
          and len(r["report_paths"]) == 2
          and all(os.path.isfile(p) for p in r["report_paths"]),
          str(r["classification"]))

    final1 = os.path.join(td, "final1.wav")
    mix2(final1, r["sides"]["dialogue"]["path"], r["sides"]["bed"]["path"])
    qin = stems_mod.q3_inputs(r)
    qr = q3.run_q3_export_gate(final1, qin["dialogue_path"],
                               qin["bed_path"],
                               bed_absent=qin["bed_absent"],
                               dialogue_absent=qin["dialogue_absent"])
    print("Q3-FROM-STEMS:", json.dumps(
        {"verdict": qr["verdict"], "measured": qr["measured"],
         "not_applicable": qr["not_applicable"]},
        ensure_ascii=False, default=str))
    check("Q3 من stems: pass كامل بلا not_applicable ونسبة = فجوة الـstem",
          qr["verdict"] == "pass" and qr["not_applicable"] == []
          and qr["fully_verified"] is True
          and abs(qr["measured"]["dialogue_to_bed_ratio_db"]
                  - r["gaps_db"]["dialogue_to_bed_db"]) < 0.01
          and qin["source"] == {"dialogue": "extracted_stem",
                                 "bed": "extracted_stem"},
          f"{qr['verdict']} {qr['reasons']}")

    ev = gates.evaluate_sfx(composite(), td, {}, stems=r)
    print("GATE14-STEMS:", json.dumps(
        {"verdict": ev["verdict"], "gap_db": ev.get("gap_db"),
         "stems": ev.get("stems"),
         "combined_applied": (ev.get("combined") or {}).get("applied")},
        ensure_ascii=False, default=str))
    check("14 مغذاة بـstems: فجوة مسارين مقاسة واقتراحان applied=False",
          ev["stems"]["dialogue_to_sfx_db"]
          == r["gaps_db"]["dialogue_to_sfx_db"]
          and ev["stems"]["stem_suggestion"]["applied"] is False
          and ev["combined"]["applied"] is False
          and ev["applied"] is False, str(ev.get("stems")))

    # ---- 2) كسب الكليب يدخل الـstem فعليًا + غياب سرير معلن
    dlg_only = lambda gain: project([
        track("رئيسي", "video", [clip("v1", "video", "bright.mp4")]),
        track("سرد", "audio",
              [clip("d1", "audio", "dialogue.wav", gain=gain)])])
    r0 = stems_mod.extract_stems(dlg_only(0.0), td, os.path.join(td, "s0"))
    r6 = stems_mod.extract_stems(dlg_only(6.0), td, os.path.join(td, "s6"))
    l0 = r0["sides"]["dialogue"]["measured"]["integrated_lufs"]
    l6 = r6["sides"]["dialogue"]["measured"]["integrated_lufs"]
    print(f"STEMS-GAIN: gain0={l0} LUFS gain+6={l6} LUFS diff={l6-l0:.2f}")
    check("كسب +6dB يرفع stem الحوار 6dB مقاسة",
          abs((l6 - l0) - 6.0) < 0.35, f"{l0} -> {l6}")
    check("حوار وحده: سرير not_applicable معلن وغيابه مؤكد بالمسح",
          r0["sides"]["bed"]["status"] == "not_applicable"
          and "not_applicable" in r0["sides"]["bed"]["reason"]
          and r0["absent_declared"]["bed"] is True
          and r0["complete"] is True, str(r0["sides"]["bed"]))
    qin0 = stems_mod.q3_inputs(r0)
    qr0 = q3.run_q3_export_gate(r0["sides"]["dialogue"]["path"],
                                qin0["dialogue_path"], qin0["bed_path"],
                                bed_absent=qin0["bed_absent"])
    check("Q3 حوار وحده: نسبة N/A declared_absent وتمركز مقاس لا صامت",
          qr0["not_applicable"][0]["kind"] == "declared_absent"
          and qr0["measured"]["dialogue_centering"] is not None
          and qr0["fully_verified"] is True, str(qr0["not_applicable"]))

    # ---- 3) سرير طاغٍ: نسبة مقاسة صغيرة تحجب Q3 (لا نجاح صامت)
    loud = project([
        track("حوار", "audio", [clip("d1", "audio", "dialogue.wav")]),
        track("سرير", "audio", [clip("m1", "audio", "loud-bed.wav")])])
    rl = stems_mod.extract_stems(loud, td, os.path.join(td, "sloud"))
    final_l = os.path.join(td, "final-loud.wav")
    mix2(final_l, rl["sides"]["dialogue"]["path"],
         rl["sides"]["bed"]["path"])
    qinl = stems_mod.q3_inputs(rl)
    qrl = q3.run_q3_export_gate(final_l, qinl["dialogue_path"],
                                qinl["bed_path"])
    print(f"STEMS-LOUD-BED: gap={rl['gaps_db']} q3={qrl['verdict']}")
    check("سرير طاغٍ: فجوة مقاسة <12 وQ3 محجوب بفحص نسبة فاشل بلا N/A",
          rl["gaps_db"]["dialogue_to_bed_db"] < 12.0
          and qrl["verdict"] == "blocked" and qrl["not_applicable"] == []
          and any(c["check"] == "dialogue_to_bed_ratio_db"
                  and c["status"] == "fail" for c in qrl["checks"]),
          str(qrl["reasons"]))

    # ---- 4) مؤثرات وحدها: غياب حوار معلن، فجوة N/A صريحة
    sfx_only = project([track("مؤثرات", "audio",
                              [clip("s1", "audio", "sfx.wav", gain=24.0)])])
    rs = stems_mod.extract_stems(sfx_only, td, os.path.join(td, "ssfx"))
    check("مؤثرات وحدها: حوار not_applicable معلن وفجوة None لا مخترعة",
          rs["sides"]["dialogue"]["status"] == "not_applicable"
          and rs["absent_declared"]["dialogue"] is True
          and rs["gaps_db"]["dialogue_to_sfx_db"] is None
          and rs["complete"] is True, str(rs["sides"]["dialogue"]))

    # ---- 5) غير مصنف: لا اكتمال ولا غياب مؤكد
    uncl = project([
        track("حوار", "audio", [clip("d1", "audio", "dialogue.wav")]),
        track("صوت-عام", "audio", [clip("u1", "audio", "music.wav")])])
    ru = stems_mod.extract_stems(uncl, td, os.path.join(td, "suncl"))
    qinu = stems_mod.q3_inputs(ru)
    check("غير مصنف: incomplete معلن وغياب السرير غير مؤكد",
          ru["complete"] is False
          and ru["classification"]["unclassified_audio_tracks"]
          == ["صوت-عام"]
          and ru["absent_declared"]["bed"] is False
          and qinu["bed_path"] is None and qinu["bed_absent"] is False
          and qinu["source"]["bed"] == "missing_unverified",
          str(ru["classification"]))

    # ---- 6) موسيقى وحدها سريرًا: 14 not_applicable نظيف مع stems
    music_only = project([
        track("حوار", "audio", [clip("d1", "audio", "dialogue.wav")]),
        track("موسيقى", "audio",
              [clip("m1", "audio", "music.wav", gain=24.0)])])
    rm = stems_mod.extract_stems(music_only, td, os.path.join(td, "smus"))
    evm = gates.evaluate_sfx(music_only, td, {}, stems=rm)
    check("موسيقى سريرًا: bed مرندر و14 not_applicable بلا غير مصنف",
          rm["sides"]["bed"]["status"] == "rendered"
          and rm["sides"]["sfx"]["status"] == "not_applicable"
          and evm["verdict"] == "not_applicable"
          and evm["unclassified_audio_tracks"] == []
          and evm["bed_music_tracks"] == ["موسيقى"], str(evm))

    # ---- 7) مكتوم مستبعد معلن + بلا مسارات صوت: مضمّن مجهول
    muted = project([
        track("حوار", "audio", [clip("d1", "audio", "dialogue.wav")]),
        track("مؤثرات", "audio", [clip("s1", "audio", "sfx.wav")],
              muted=True)])
    rmut = stems_mod.extract_stems(muted, td, os.path.join(td, "smut"))
    check("مؤثرات مكتومة: مستبعدة معلنة وغياب السرير مؤكد",
          rmut["classification"]["muted_excluded_tracks"] == ["مؤثرات"]
          and rmut["absent_declared"]["bed"] is True
          and rmut["complete"] is True, str(rmut["classification"]))
    no_audio = project([track("رئيسي", "video",
                              [clip("v1", "video", "bright.mp4")])])
    rna = stems_mod.extract_stems(no_audio, td, os.path.join(td, "sna"))
    check("بلا مسارات صوت: مضمّن ممكن، لا غياب مؤكد ولا اكتمال صامت",
          rna["embedded_audio_possible"] is True
          and rna["absent_declared"] == {"dialogue": False, "bed": False}
          and rna["complete"] is False
          and all("not_applicable" in rna["sides"][s]["reason"]
                  for s in ("dialogue", "bed")), str(rna["warns"]))

    # ---- 8) مصدر مفقود + أدوار معلنة/مجهولة
    missing = project([
        track("حوار", "audio", [clip("d1", "audio", "غير-موجود.wav")]),
        track("مؤثرات", "audio", [clip("s1", "audio", "sfx.wav")])])
    rmiss = stems_mod.extract_stems(missing, td, os.path.join(td, "smiss"))
    check("مصدر حوار مفقود: جانب error صريح بلا stem جزئي كامل",
          rmiss["sides"]["dialogue"]["status"] == "error"
          and rmiss["sides"]["dialogue"]["path"] is None
          and any("مفقود" in e for e in rmiss["errors"])
          and rmiss["complete"] is False, str(rmiss["errors"]))
    declared = project(
        [track("مسار-أ", "audio", [clip("d1", "audio", "dialogue.wav")]),
         track("مسار-ب", "audio",
               [clip("m1", "audio", "music.wav", gain=24.0)]),
         track("مسار-ج", "audio", [clip("u1", "audio", "sfx.wav")])],
        house={"audio_roles": {"مسار-أ": "dialogue", "مسار-ب": "music",
                               "مسار-ج": "شيء-مجهول"}})
    rdec = stems_mod.extract_stems(declared, td, os.path.join(td, "sdec"))
    check("أدوار معلنة تتقدم على الاسم والمجهول غير مصنف معلن",
          rdec["classification"]["dialogue_tracks"] == ["مسار-أ"]
          and rdec["classification"]["bed_music_tracks"] == ["مسار-ب"]
          and rdec["classification"]["unclassified_audio_tracks"]
          == ["مسار-ج"]
          and rdec["classification"]["declared_unknown_role"]
          == [{"track_id": "مسار-ج", "declared_role": "شيء-مجهول"}],
          str(rdec["classification"]))

    # ---- 9) تناقض تصريح غياب + أسبقية مسار معلن يدويًا
    qinc = stems_mod.q3_inputs(r, bed_absent_declared=True)
    qinp = stems_mod.q3_inputs(r, declared_dialogue_path="/يدوي.wav")
    check("تناقض bed_absent مع مسارات فعلية معلن ولا تجاوز صامت",
          bool(qinc["contradictions"]) and qinc["bed_path"] is None
          and qinc["bed_absent"] is True, str(qinc))
    check("مسار معلن يدويًا يتقدم على المستخرج كما كان",
          qinp["dialogue_path"] == "/يدوي.wav"
          and qinp["source"]["dialogue"] == "declared_path", str(qinp))
    qinpa = stems_mod.q3_inputs(r, declared_bed_path="/سرير-يدوي.wav",
                                bed_absent_declared=True)
    check("مسار معلن + غياب معلن معًا: تناقض مسجل لا تجاوز صامت",
          bool(qinpa["contradictions"])
          and qinpa["bed_path"] == "/سرير-يدوي.wav"
          and qinpa["bed_absent"] is True, str(qinpa))

    # ---- 9ب) اسم ملتبس الجانبين: غير مصنف معلن لا تخمين أسبقية
    amb = project([
        track("حوار", "audio", [clip("d1", "audio", "dialogue.wav")]),
        track("حوار-مؤثرات", "audio", [clip("a1", "audio", "sfx.wav")])])
    ramb = stems_mod.extract_stems(amb, td, os.path.join(td, "samb"))
    check("اسم حوار-مؤثرات ملتبس: غير مصنف معلن ويحجب الاكتمال",
          ramb["classification"]["unclassified_audio_tracks"]
          == ["حوار-مؤثرات"]
          and ramb["classification"]["ambiguous_name_tracks"]
          == [{"track_id": "حوار-مؤثرات",
               "matched_sides": ["sfx", "dialogue"]}]
          and ramb["complete"] is False
          and ramb["absent_declared"]["bed"] is False
          and any("ملتبس" in w for w in ramb["warns"]),
          str(ramb["classification"]))
    amb_declared = project(
        [track("حوار-مؤثرات", "audio", [clip("a1", "audio", "sfx.wav")])],
        house={"audio_roles": {"حوار-مؤثرات": "sfx"}})
    check("تصريح الدور يحسم الاسم الملتبس صراحة",
          stems_mod.classify_audio_tracks(amb_declared)["sfx"]
          and not stems_mod.classify_audio_tracks(
              amb_declared)["unclassified"])

    # ---- 9ج) سقف 14 ملزم فعلًا: أرضية مقصوصة بالسقف + مؤثر طاغٍ
    quiet_dlg = project([
        track("حوار", "audio",
              [clip("d1", "audio", "dialogue.wav", gain=-14.0)]),
        track("مؤثرات", "audio", [clip("s1", "audio", "sfx.wav")])])
    rq = stems_mod.extract_stems(quiet_dlg, td, os.path.join(td, "sq"))
    evq = gates.evaluate_sfx(quiet_dlg, td, {}, stems=rq)
    sugq = evq["stems"]["stem_suggestion"]
    print("GATE14-CAP:", json.dumps(sugq, ensure_ascii=False))
    check("14 سقف ملزم: أرضية مقصوصة بسقف الحوار ورفع ≤6 applied=False",
          sugq["floor_capped_by_ceiling"] is True
          and sugq["effective_floor_lufs"] == sugq["ceiling_lufs"]
          and sugq["suggested_gain_db"] <= 6.0
          and sugq["resulting_lufs_if_applied"] <= sugq["ceiling_lufs"]
          and sugq["applied"] is False
          and sugq["pending_review"] is True, str(sugq))
    loud_sfx = project([
        track("حوار", "audio", [clip("d1", "audio", "dialogue.wav")]),
        track("مؤثرات", "audio", [clip("s1", "audio", "loud-bed.wav")])])
    rls = stems_mod.extract_stems(loud_sfx, td, os.path.join(td, "sls"))
    evls = gates.evaluate_sfx(loud_sfx, td, {}, stems=rls)
    sugls = evls["stems"]["stem_suggestion"]
    print("GATE14-TOO-LOUD:", json.dumps(sugls, ensure_ascii=False))
    check("14 مؤثر فوق السقف: اقتراح خفض للسقف حرفيًا applied=False",
          sugls["status"] == "too_loud_masks_dialogue_risk"
          and sugls["suggested_gain_db"] < 0
          and abs(sugls["resulting_lufs_if_applied"]
                  - sugls["ceiling_lufs"]) < 0.01
          and sugls["applied"] is False, str(sugls))

    # ---- 9د) stem صامت تمامًا: error معلن لا صفر ولا غياب مؤكد
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
         "-i", "anullsrc=r=48000:cl=stereo", "-t", "3",
         "-c:a", "pcm_s16le", os.path.join(td, "silent.wav")])
    silent = project([
        track("حوار", "audio", [clip("d1", "audio", "silent.wav")]),
        track("مؤثرات", "audio",
              [clip("s1", "audio", "sfx.wav", gain=24.0)])])
    rsil = stems_mod.extract_stems(silent, td, os.path.join(td, "ssil"))
    qinsil = stems_mod.q3_inputs(rsil)
    check("حوار صامت: جانب error وفجوة None ومدخل Q3 غير مؤكد الغياب",
          rsil["sides"]["dialogue"]["status"] == "error"
          and rsil["gaps_db"]["dialogue_to_sfx_db"] is None
          and rsil["complete"] is False
          and qinsil["dialogue_path"] is None
          and qinsil["dialogue_absent"] is False
          and qinsil["source"]["dialogue"] == "missing_unverified",
          str(rsil["sides"]["dialogue"]))

    # ---- 10) تكامل تصدير قانوني كامل بمسارات فعلية
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "color=c=0xC0C0C0:s=320x240:r=24:d=3", "-vf",
         "format=yuv420p,setparams=range=limited:color_primaries=bt709"
         ":color_trc=bt709:colorspace=bt709",
         "-c:v", "libx264", "-an",
         "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-color_range", "tv",
         os.path.join(td, "bright.mp4")])
    sine_mono(os.path.join(td, "dlg-export.wav"), 440, -19)
    tracks = [
        track("رئيسي", "video", [clip("v1", "video", "bright.mp4")]),
        track("كابشن", "caption",
              [clip("c1", "text", start=0.2, dur=1.5, text="لا تفتح")],
              z=20),
        track("حوار", "audio",
              [clip("d1", "audio", "dlg-export.wav", gain=24.0)]),
        track("مؤثرات", "audio",
              [clip("s1", "audio", "sfx.wav", start=0.5, dur=2.0,
                    gain=24.0)], z=1),
        track("موسيقى", "audio",
              [clip("m1", "audio", "music.wav", gain=24.0)], z=2)]
    pp = os.path.join(td, "export.json")
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(project(tracks), f, ensure_ascii=False)
    out = os.path.join(td, "export-out")
    s = prog.export_project_file(pp, out, td)
    q3s = s.get("q3_loudness_gate") or {}
    gstems = (s.get("export_gates_08_14_15") or {}).get(
        "prompt14_sfx", {}).get("stems") or {}
    print("EXPORT-STEMS:", json.dumps(
        {"ok": s.get("ok"), "sign_off_blocked": s.get("sign_off_blocked"),
         "q3_verdict": q3s.get("verdict"),
         "q3_measured": q3s.get("measured"),
         "q3_not_applicable": q3s.get("not_applicable"),
         "stems_gaps": (s.get("dialogue_bed_stems") or {}).get("gaps_db"),
         "gate14_stem_gap": gstems.get("dialogue_to_sfx_db")},
        ensure_ascii=False, default=str))
    check("تصدير قانوني: ok وQ3 pass كامل بلا not_applicable من المسارات",
          s.get("ok") is True and q3s.get("verdict") == "pass"
          and q3s.get("not_applicable") == []
          and q3s.get("fully_verified") is True
          and s.get("sign_off_blocked") is False,
          f"ok={s.get('ok')} q3={q3s.get('verdict')} "
          f"reasons={q3s.get('reasons')}")
    check("تصدير قانوني: stems بجانب الناتج و14 مغذاة باقتراح غير مطبق",
          s["dialogue_bed_stems"]["complete"] is True
          and os.path.isfile(os.path.join(
              out, "stems-حوار-سرير", "stem-حوار.wav"))
          and os.path.isfile(os.path.join(
              out, "stems-حوار-سرير", "stem-سرير.wav"))
          and gstems.get("dialogue_to_sfx_db") is not None
          and gstems["stem_suggestion"]["applied"] is False,
          str(gstems))

    # ---- 11) تصدير بمسار غير مصنف إضافي: Q3 مقاس لكن الاعتماد محجوب
    tracks_u = tracks + [track(
        "صوت-عام", "audio",
        [clip("u1", "audio", "music.wav", gain=24.0)], z=3)]
    pp_u = os.path.join(td, "export-unclassified.json")
    with open(pp_u, "w", encoding="utf-8") as f:
        json.dump(project(tracks_u), f, ensure_ascii=False)
    su = prog.export_project_file(
        pp_u, os.path.join(td, "export-unclassified-out"), td)
    print("EXPORT-UNCLASSIFIED:", json.dumps(
        {"ok": su.get("ok"), "sign_off_blocked": su.get("sign_off_blocked"),
         "stems_complete": (su.get("dialogue_bed_stems") or {}).get(
             "complete"),
         "unclassified": ((su.get("dialogue_bed_stems") or {}).get(
             "classification") or {}).get("unclassified_audio_tracks"),
         "block_reasons": su.get("stems_sign_off_block_reasons")},
        ensure_ascii=False, default=str))
    check("تصدير غير مصنف: معلن ويحجب الاعتماد لا نجاح صامت",
          su.get("sign_off_blocked") is True
          and su["dialogue_bed_stems"]["complete"] is False
          and su["dialogue_bed_stems"]["classification"][
              "unclassified_audio_tracks"] == ["صوت-عام"]
          and bool(su.get("stems_sign_off_block_reasons")),
          str(su.get("stems_sign_off_block_reasons")))

    # ---- 12) مضمّن الراوي: تصريح دور أو حجب معلن (لا مرور صامت)
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "color=c=0x202830:s=320x240:r=24:d=3", "-f", "lavfi", "-i",
         "aevalsrc=0.22*sin(2*PI*220*t)|0.22*sin(2*PI*220*t)"
         ":s=48000:d=3", "-vf",
         "format=yuv420p,setparams=range=limited:color_primaries=bt709"
         ":color_trc=bt709:colorspace=bt709",
         "-c:v", "libx264", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-colorspace", "bt709",
         "-c:a", "aac", "-ar", "48000",
         "-shortest", os.path.join(td, "narrator.mp4")])

    def narrator_project(house=None, extra=()):
        return project(
            [track("رئيسي", "video",
                   [clip("v1", "video", "narrator.mp4")]),
             track("مؤثرات", "audio",
                   [clip("s1", "audio", "sfx.wav")], z=1)] + list(extra),
            house=house)

    rdec_emb = stems_mod.extract_stems(
        narrator_project(house={"audio_roles": {"رئيسي": "dialogue"}}),
        td, os.path.join(td, "semb-declared"))
    qin_emb = stems_mod.q3_inputs(rdec_emb)
    print("EMBEDDED-DECLARED:", json.dumps(
        {"complete": rdec_emb["complete"],
         "gaps": rdec_emb["gaps_db"],
         "embedded": rdec_emb["classification"]
         ["embedded_declared_clips"],
         "q3_source": qin_emb["source"]},
        ensure_ascii=False, default=str))
    check("مضمّن مصرّح حوارًا بمسار الفيديو: stem مرندر ومكتمل بلا N/A",
          rdec_emb["complete"] is True
          and rdec_emb["sides"]["dialogue"]["status"] == "rendered"
          and rdec_emb["sides"]["dialogue"]["embedded_clips"]
          == ["مضمّن-v1"]
          and rdec_emb["gaps_db"]["dialogue_to_bed_db"] is not None
          and qin_emb["dialogue_path"] is not None
          and qin_emb["source"]["dialogue"] == "extracted_stem"
          and rdec_emb["absent_declared"]
          == {"dialogue": False, "bed": False},
          str(rdec_emb["classification"]))

    rund_emb = stems_mod.extract_stems(
        narrator_project(), td, os.path.join(td, "semb-undeclared"))
    check("مضمّن مسموع بلا تصريح + مسار مؤثرات: غير محسوب يحجب الاكتمال",
          rund_emb["complete"] is False
          and rund_emb["embedded_audio_possible"] is True
          and [u["clip_id"] for u in rund_emb["classification"]
               ["embedded_unaccounted"]] == ["v1"]
          and rund_emb["absent_declared"]["dialogue"] is False
          and "غير مؤكد" in rund_emb["sides"]["dialogue"]["reason"],
          str(rund_emb["classification"]))

    rclip_emb = stems_mod.extract_stems(
        narrator_project(house={"audio_roles": {"رئيسي": "bed",
                                                "v1": "dialogue"}}),
        td, os.path.join(td, "semb-clip-role"))
    check("تصريح الكليب يتقدم على تصريح مسار الفيديو",
          rclip_emb["classification"]["embedded_declared_clips"]
          ["dialogue"] == ["مضمّن-v1"]
          and rclip_emb["complete"] is True,
          str(rclip_emb["classification"]))

    rcov_emb = stems_mod.extract_stems(
        narrator_project(extra=[track(
            "حوار", "audio",
            [clip("a1", "audio", "narrator.mp4")], z=2)]),
        td, os.path.join(td, "semb-covered"))
    check("مضمّن مغطى كليًا بكليب صريح نفس المصدر/الإزاحة: لا مضاعفة",
          rcov_emb["classification"]["embedded_unaccounted"] == []
          and rcov_emb["complete"] is True
          and rcov_emb["sides"]["dialogue"]["embedded_clips"] == [],
          str(rcov_emb["classification"]))

    rpart_emb = stems_mod.extract_stems(
        narrator_project(
            house={"audio_roles": {"رئيسي": "dialogue"}},
            extra=[track("حوار", "audio",
                         [clip("a1", "audio", "narrator.mp4",
                               dur=1.0)], z=2)]),
        td, os.path.join(td, "semb-partial"))
    _emb_clips = [c for c in rpart_emb["sides"]["dialogue"]["clips"]
                  if c.get("embedded")]
    check("تغطية جزئية: فجوة المضمّن وحدها تدخل stem الحوار",
          len(_emb_clips) == 1
          and _emb_clips[0]["timeline_start"] == 1.0
          and _emb_clips[0]["length_s"] == 2.0
          and rpart_emb["complete"] is True,
          str(_emb_clips))

    runl_emb = stems_mod.extract_stems(
        narrator_project(house={"audio_unlinked": {"v1": ["a1"]}},
                         extra=[track(
                             "حوار", "audio",
                             [clip("a1", "audio", "dialogue.wav")],
                             z=2)]),
        td, os.path.join(td, "semb-unlinked"))
    check("مفصول audio_unlinked: مضمّنه لا يُعكس ولا يحجب",
          runl_emb["classification"]["embedded_unaccounted"] == []
          and runl_emb["complete"] is True,
          str(runl_emb["classification"]))

    rsil_emb = stems_mod.extract_stems(
        project([track("رئيسي", "video",
                       [clip("v1", "video", "bright.mp4")]),
                 track("مؤثرات", "audio",
                       [clip("s1", "audio", "sfx.wav")], z=1)],
                house={"audio_roles": {"رئيسي": "dialogue"}}),
        td, os.path.join(td, "semb-silent"))
    check("مصرّح مضمّنًا ومصدره صامت: خطأ صريح لا غياب صامت",
          rsil_emb["complete"] is False
          and any("بلا مسار صوت" in e for e in rsil_emb["errors"]),
          str(rsil_emb["errors"]))

    runk_emb = stems_mod.extract_stems(
        narrator_project(house={"audio_roles": {"رئيسي": "شيء-مجهول"}}),
        td, os.path.join(td, "semb-unknown"))
    check("دور مضمّن مجهول القيمة: غير محسوب معلن يحجب الاكتمال",
          runk_emb["complete"] is False
          and len(runk_emb["classification"]
                  ["embedded_unknown_role"]) == 1,
          str(runk_emb["classification"]))

    # تصدير قانوني بمضمّن مصرّح: Q3 مقاس كاملًا من المضمّن نفسه
    pp_emb = os.path.join(td, "export-embedded.json")
    with open(pp_emb, "w", encoding="utf-8") as f:
        json.dump(narrator_project(
            house={"audio_roles": {"رئيسي": "dialogue"}}),
            f, ensure_ascii=False)
    semb = prog.export_project_file(
        pp_emb, os.path.join(td, "export-embedded-out"), td)
    q3emb = semb.get("q3_loudness_gate") or {}
    print("EXPORT-EMBEDDED:", json.dumps(
        {"ok": semb.get("ok"),
         "sign_off_blocked": semb.get("sign_off_blocked"),
         "q3_verdict": q3emb.get("verdict"),
         "q3_fully_verified": q3emb.get("fully_verified"),
         "q3_not_applicable": q3emb.get("not_applicable"),
         "stems_complete": (semb.get("dialogue_bed_stems") or {})
         .get("complete"),
         "stems_gaps": (semb.get("dialogue_bed_stems") or {})
         .get("gaps_db")}, ensure_ascii=False, default=str))
    check("تصدير مضمّن مصرّح: Q3 بلا not_applicable وstems مكتملة",
          q3emb.get("not_applicable") == []
          and semb["dialogue_bed_stems"]["complete"] is True
          and os.path.isfile(os.path.join(
              td, "export-embedded-out", "stems-حوار-سرير",
              "stem-حوار.wav")),
          f"q3={q3emb.get('verdict')} na={q3emb.get('not_applicable')}")


print(f"\nالنتيجة: {passed}/{passed + failed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
