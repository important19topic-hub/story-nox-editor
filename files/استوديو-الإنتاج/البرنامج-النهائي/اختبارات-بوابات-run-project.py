#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات سد فجوتي «run وحده بلا بوابات» و«run بلا proof كاملة».

run_project_file (متسلسل وتراكب مباشر) يشغّل proof الكاملة نفسها
التي يشغّلها export_project_file (تقرير بجانب الناتج، مرة واحدة
بلا ازدواج في export) ثم بوابات ما بعد التصدير القانونية نفسها:
08/14/15 وQ3 وQ1 banding وQ2 وQ7 تكامل، بتقارير بجانب الناتج.
فشل proof أو تعذرها يحجب sign_off ولا يحذف الناتج؛ ok في run
يبقى نتيجة الخط صريحة (ok_meaning/publish_approval) لا اعتماد
نشر، وفي export يقلبه الحجب كما كان حرفيًا (مضيء ok ومظلم لا).
التشغيل: python3 اختبارات-بوابات-run-project.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "final_program_run_gates", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_run_gates"] = prog
spec.loader.exec_module(prog)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def project(tracks, house=None, export=None):
    return {"schema": "story-nox-unified/2", "name": "اختبار-run-بوابات",
            "timeline": {"width": 320, "height": 240, "fps": 24,
                         "tracks": tracks},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": export or {"targets": ["draft"]}, "notes": [],
            "broll": [], "house_spec": house or {}, "edit_requests": [],
            "approvals": {}, "provenance": {}}


def clip(cid, kind, source="", start=0.0, dur=3.0, text="", gain=0.0):
    return {"id": cid, "kind": kind, "source": source,
            "timeline_start": start, "source_in": 0.0,
            "source_out": dur if kind in ("video", "audio") else None,
            "duration": dur, "text": text, "opacity": 1.0,
            "gain_db": gain, "scale": 1.0}


def track(tid, kind, clips, z=0):
    return {"id": tid, "kind": kind, "z_order": z, "muted": False,
            "hidden": False, "clips": clips}


def gate_reports_beside(summary, out):
    """كل تقارير البوابات موجودة فعليًا بجانب الناتج في out."""
    g = summary.get("export_gates_08_14_15") or {}
    q3 = summary.get("q3_loudness_gate") or {}
    q1b = summary.get("q1_banding_gate") or {}
    q7 = summary.get("q_integration") or {}
    paths = [g.get("report_path"), q1b.get("report_path"),
             q7.get("report_path")] + list(q3.get("report_paths") or [])
    return (len(paths) >= 5
            and all(p and os.path.isfile(p)
                    and os.path.dirname(os.path.abspath(p)) == out
                    for p in paths))


def proof_report_beside(summary, out):
    """تقرير proof الكاملة موجود فعليًا بجانب الناتج وحكمه مطابق."""
    p = summary.get("proof") or {}
    rp = p.get("تقرير")
    if not (rp and os.path.isfile(rp)
            and os.path.dirname(os.path.abspath(rp)) == out):
        return False
    with open(rp, encoding="utf-8") as f:
        return json.load(f).get("verdict") == p.get("verdict")


def main():
    td = tempfile.mkdtemp(prefix="run-gates-")

    def run(cmd):
        subprocess.run(cmd, check=True, capture_output=True, text=True)

    def make_video(name, color):
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             f"color=c={color}:s=320x240:r=24:d=3", "-f", "lavfi", "-i",
             "sine=frequency=440:sample_rate=48000:d=3", "-vf",
             "format=yuv420p,setparams=range=limited:color_primaries=bt709"
             ":color_trc=bt709:colorspace=bt709", "-af", "volume=-19dB",
             "-c:v", "libx264", "-c:a", "aac", "-ar", "48000",
             "-color_primaries", "bt709", "-color_trc", "bt709",
             "-colorspace", "bt709", "-color_range", "tv", "-shortest",
             os.path.join(td, name)])

    make_video("bright.mp4", "0xC0C0C0")
    make_video("dark.mp4", "0x101010")
    for name, vol, freq in (("dialogue.wav", "-19dB", 440),
                            ("sfx.wav", "-45dB", 880)):
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             f"sine=frequency={freq}:sample_rate=48000:d=3", "-af",
             f"volume={vol}", "-c:a", "pcm_s16le", os.path.join(td, name)])
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "color=c=red:s=80x80", "-frames:v", "1",
         os.path.join(td, "card.png")])

    def write_project(name, video, overlay=False, export=None):
        main_clips = [clip("v1", "video", video)]
        if overlay:
            main_clips.append(clip("img", "image", "card.png",
                                   start=0.2, dur=0.6))
        tracks = [
            track("رئيسي", "video", main_clips),
            track("كابشن", "caption",
                  [clip("c1", "text", start=0.2, dur=1.5, text="لا تفتح")],
                  z=20),
            track("حوار", "audio",
                  [clip("d1", "audio", "dialogue.wav", gain=24.0)]),
            track("مؤثرات", "audio",
                  [clip("s1", "audio", "sfx.wav", start=0.5, dur=2.0,
                        gain=24.0)], z=1)]
        pp = os.path.join(td, name + ".json")
        with open(pp, "w", encoding="utf-8") as f:
            json.dump(project(tracks, export=export), f, ensure_ascii=False)
        return pp

    # ------------------------------------------------ run مضيء متسلسل
    pp = write_project(
        "run-bright", "bright.mp4",
        export={"targets": ["draft"],
                "graphics_q2": {"text": "عنوان القصة", "scale": 2}})
    out = os.path.join(td, "run-bright-out")
    proof_calls = []
    _orig_proof = prog.proof_mod().proof
    prog.proof_mod().proof = lambda *a, **k: (
        proof_calls.append((a, k)) or _orig_proof(*a, **k))
    try:
        s = prog.run_project_file(pp, out, td)
    finally:
        prog.proof_mod().proof = _orig_proof
    g = s.get("export_gates_08_14_15") or {}
    check("run مضيء: proof الكاملة نفسها مرة واحدة pass بتقرير بجانب الناتج",
          len(proof_calls) == 1
          and proof_calls[0][1] == {"outdir": out, "contact": True,
                                    "write": True}
          and (s.get("proof") or {}).get("verdict") == "pass"
          and proof_report_beside(s, out)
          and bool((s.get("proof") or {}).get("كونتاكت")),
          str(s.get("proof")))
    check("run مضيء: ok نتيجة خط صريحة لا اعتماد نشر",
          s.get("ok") is True
          and s.get("ok_meaning")
          == "pipeline_result_not_publish_approval"
          and s.get("publish_approval") is False,
          str({k: s.get(k) for k in ("ok", "ok_meaning",
                                     "publish_approval")}))
    check("run مضيء: بوابات ما بعد التصدير مطبقة (لا مسار بلا بوابات)",
          (s.get("post_export_gates") or {}).get("applied") is True
          and (s.get("post_export_gates") or {}).get("flip_ok") is False
          and s.get("ok") is True, str(s.get("post_export_gates")))
    check("run مضيء: 08/14/15 تعمل وLUFS مقاس pass واقتراح 14 غير مطبق",
          g.get("verdict") == "warn" and g.get("blocks_ok") is False
          and g["prompt08_loudness"]["verdict"] == "pass"
          and g.get("applied_changes") == [], str(g.get("verdict")))
    check("run مضيء: Q3 وQ1 banding وQ2 معلن وQ7 كلها في الملخص",
          bool(s.get("q3_loudness_gate"))
          and (s.get("q1_banding_gate") or {}).get("verdict")
          in ("clean", "not_applicable", "banding")
          and (s.get("q2_graphics_export") or {}).get("verdict")
          == "rendered"
          and os.path.isfile(s["q2_graphics_export"]["png"])
          and bool((s.get("q_integration") or {}).get("dimensions")),
          str({k: (s.get(k) or {}).get("verdict") for k in (
              "q3_loudness_gate", "q1_banding_gate",
              "q2_graphics_export")}))
    check("run مضيء: تقارير 08/14/15 وQ3 وbanding وQ7 بجانب الناتج",
          gate_reports_beside(s, out)
          and os.path.dirname(os.path.abspath(s["final"])) == out
          and all(x in open(g["report_path"], encoding="utf-8").read()
                  for x in ("[08]", "[14]", "[15]")),
          str(g.get("report_path")))

    # ------------------------------------------------ run مظلم متسلسل
    pp = write_project("run-dark", "dark.mp4")
    out = os.path.join(td, "run-dark-out")
    s = prog.run_project_file(pp, out, td)
    g = s.get("export_gates_08_14_15") or {}
    check("run مظلم: 15 تحجب sign_off بأسباب صريحة",
          s.get("sign_off_blocked") is True
          and g.get("blocks_ok") is True
          and g["prompt15_look_pass"]["verdict"] == "blocked"
          and any("بوابة 15" in x for x in s.get("delivery_blocked") or []),
          str(g.get("prompt15_look_pass")))
    check("run مظلم: الناتج باقٍ مسودة لا حذف آلي وok نتيجة الخط",
          os.path.isfile(s["final"]) and s.get("ok") is True
          and gate_reports_beside(s, out), str(s.get("final")))
    check("run مظلم: proof الكاملة فاشلة بتقرير بجانب الناتج وتحجب sign_off",
          (s.get("proof") or {}).get("verdict") == "fail"
          and proof_report_beside(s, out)
          and s.get("sign_off_blocked") is True
          and any(x.startswith("proof الكاملة:")
                  for x in s.get("delivery_blocked") or [])
          and s.get("ok") is True
          and s.get("ok_meaning")
          == "pipeline_result_not_publish_approval"
          and s.get("publish_approval") is False
          and os.path.isfile(s["final"]), str(s.get("proof")))

    # ------------------------------------------------ run تراكب مباشر
    pp = write_project("run-overlay", "bright.mp4", overlay=True)
    out = os.path.join(td, "run-overlay-out")
    s = prog.run_project_file(pp, out, td)
    check("run تراكب مباشر: بوابات ما بعد التصدير مطبقة أيضًا",
          (s.get("overlay_graph") or {}).get("applied") is True
          and (s.get("post_export_gates") or {}).get("applied") is True
          and bool(s.get("export_gates_08_14_15"))
          and bool(s.get("q_integration"))
          and gate_reports_beside(s, out),
          str(s.get("post_export_gates")))
    check("run تراكب مباشر: proof الكاملة pass بتقرير بجانب الناتج",
          (s.get("proof") or {}).get("verdict") == "pass"
          and proof_report_beside(s, out)
          and s.get("ok_meaning")
          == "pipeline_result_not_publish_approval"
          and s.get("publish_approval") is False,
          str(s.get("proof")))

    # ------------------------------------------------ export بلا تغيّر
    pp = write_project("exp-bright", "bright.mp4")
    out = os.path.join(td, "exp-bright-out")
    proof_calls = []
    _orig_proof = prog.proof_mod().proof
    prog.proof_mod().proof = lambda *a, **k: (
        proof_calls.append((a, k)) or _orig_proof(*a, **k))
    try:
        s = prog.export_project_file(pp, out, td)
    finally:
        prog.proof_mod().proof = _orig_proof
    g = s.get("export_gates_08_14_15") or {}
    check("export مضيء كما كان: ok وproof وبوابات warn بقلب ok مفعّل",
          s.get("ok") is True
          and (s.get("proof") or {}).get("verdict") == "pass"
          and g.get("verdict") == "warn" and g.get("blocks_ok") is False
          and (s.get("post_export_gates") or {}).get("flip_ok") is True
          and gate_reports_beside(s, out), str(g.get("verdict")))
    check("export مضيء: proof مرة واحدة فقط (run المؤجل لا يكررها) وok ليس اعتماد نشر",
          len(proof_calls) == 1 and proof_report_beside(s, out)
          and s.get("ok_meaning")
          == "export_result_not_publish_approval"
          and s.get("publish_approval") is False,
          str(proof_calls))

    pp = write_project("exp-dark", "dark.mp4")
    out = os.path.join(td, "exp-dark-out")
    s = prog.export_project_file(pp, out, td)
    check("export مظلم كما كان: الحجب يقلب ok ويحجب الاعتماد والناتج باقٍ",
          s.get("ok") is False and s.get("sign_off_blocked") is True
          and os.path.isfile(s["final"])
          and any("بوابة 15" in x for x in s.get("delivery_blocked") or [])
          and gate_reports_beside(s, out), str(s.get("ok")))

    # ------------------------------------------------ وحدة: نهائي غائب
    summary = {"ok": True}
    prog._apply_post_export_gates(
        summary, pp, out, td, os.path.join(td, "غير-موجود.mp4"),
        flip_ok=False)
    check("نهائي غائب: حجب اعتماد صريح بلا ادعاء بوابات عملت",
          summary["sign_off_blocked"] is True
          and summary["post_export_gates"]["applied"] is False
          and bool(summary["delivery_blocked"]), str(summary))

    # -------------------------------- وحدة: proof وحدها بلا بوابات
    # عزل حجب proof عن حجب 15: ملخص نظيف ok=True بلا أي بوابة أخرى
    unit_out = os.path.join(td, "proof-unit-out")
    os.makedirs(unit_out)
    summary = {"ok": True}
    prog._apply_full_proof(
        summary, os.path.join(td, "bright.mp4"), unit_out, flip_ok=False)
    check("وحدة proof ناجحة: pass وتقرير بجانب الناتج وبلا حجب وok كما هو",
          summary["proof"]["verdict"] == "pass"
          and proof_report_beside(summary, unit_out)
          and not summary.get("sign_off_blocked")
          and summary["ok"] is True
          and summary["publish_approval"] is False, str(summary))
    summary = {"ok": True}
    dark_src = os.path.join(td, "dark.mp4")
    prog._apply_full_proof(summary, dark_src, unit_out, flip_ok=False)
    check("وحدة proof فاشلة وحدها: تحجب sign_off ولا تقلب ok ولا تحذف الناتج",
          summary["proof"]["verdict"] == "fail"
          and proof_report_beside(summary, unit_out)
          and summary["sign_off_blocked"] is True
          and any(x.startswith("proof الكاملة:")
                  for x in summary["delivery_blocked"])
          and summary["ok"] is True and os.path.isfile(dark_src),
          str(summary))
    summary = {"ok": True}
    _orig_proof_mod = prog.proof_mod

    def _boom():
        raise RuntimeError("proof معطلة للاختبار")

    prog.proof_mod = _boom
    try:
        prog._apply_full_proof(
            summary, os.path.join(td, "bright.mp4"), unit_out,
            flip_ok=False)
    finally:
        prog.proof_mod = _orig_proof_mod
    check("وحدة proof متعذرة: error صريح يحجب sign_off بلا تقنيع ok أو حذف",
          summary["proof"]["verdict"] == "error"
          and summary["sign_off_blocked"] is True
          and any("تعذر تشغيل proof الكاملة" in x
                  for x in summary["delivery_blocked"])
          and summary["ok"] is True
          and os.path.isfile(os.path.join(td, "bright.mp4")),
          str(summary))
    summary = {"ok": True}
    prog._apply_full_proof(
        summary, os.path.join(td, "غير-موجود.mp4"), unit_out,
        flip_ok=False)
    check("وحدة proof بلا نهائي: حجب اعتماد صريح لا ادعاء pass",
          summary["proof"]["verdict"] == "error"
          and summary["sign_off_blocked"] is True
          and summary["ok"] is True, str(summary))

    print(f"\nالنتيجة: {passed}/{passed + failed} ناجح، {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
