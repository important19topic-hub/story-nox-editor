#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات بوابات تصدير 08/14/15 + ربطها بالمسار القانوني.

وحدة: حدود LUFS/جرافيك ثابت/اقتراح مؤثرات بسقف/look-pass لا ينقسم/
بيانات ناقصة صريحة. تكامل: تصديران فعليان صغيران عبر
prog.export_project_file (مضيء باقتراح 14 غير مطبق، ومظلم تحجبه 15)
والتقرير بجانب الناتج في الحالتين.
التشغيل: python3 اختبارات-بوابات-تصدير-08-14-15.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gates = load("export_gates_081415", "بوابات-تصدير-08-14-15.py")
prog = load("final_program_gates", "برنامج.py")

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def project(tracks, house=None, audio=None):
    return {"schema": "story-nox-unified/2", "name": "اختبار-بوابات",
            "timeline": {"width": 320, "height": 240, "fps": 24,
                         "tracks": tracks},
            "style": "horror_cold", "captions": {}, "audio": audio or {},
            "export": {"targets": ["draft"]}, "notes": [], "broll": [],
            "house_spec": house or {}, "edit_requests": [],
            "approvals": {}, "provenance": {}}


def clip(cid, kind, source="", start=0.0, dur=3.0, text="", gain=0.0):
    return {"id": cid, "kind": kind, "source": source,
            "timeline_start": start, "source_in": 0.0,
            "source_out": dur if kind in ("video", "audio") else None,
            "duration": dur, "text": text, "opacity": 1.0,
            "gain_db": gain, "scale": 1.0}


def track(tid, kind, clips, z=0, hidden=False, muted=False):
    return {"id": tid, "kind": kind, "z_order": z, "muted": muted,
            "hidden": hidden, "clips": clips}


def main():
    # ------------------------------------------------ 08 LUFS (حدود proof عند -16)
    ev = gates.evaluate_loudness
    check("08 LUFS عند الهدف pass", ev({"lufs": -16.0, "true_peak_dbtp": -2.0}, -16.0)["verdict"] == "pass")
    check("08 LUFS حد التحذير -19 pass", ev({"lufs": -19.0, "true_peak_dbtp": -2.0}, -16.0)["verdict"] == "pass")
    check("08 LUFS أخفت من النطاق warn صريح", ev({"lufs": -25.0, "true_peak_dbtp": -9.0}, -16.0)["verdict"] == "warn")
    check("08 LUFS فوق -9 fail رفض", ev({"lufs": -8.0, "true_peak_dbtp": -2.0}, -16.0)["verdict"] == "fail")
    check("08 صمت تحت -50 fail", ev({"lufs": -60.0, "true_peak_dbtp": -40.0}, -16.0)["verdict"] == "fail")
    check("08 ذروة فوق -1 fail", ev({"lufs": -16.0, "true_peak_dbtp": -0.5}, -16.0)["verdict"] == "fail")
    r = ev(None, -16.0)
    check("08 غير قابل للقياس blocked بخطأ صريح",
          r["verdict"] == "blocked" and bool(r["errors"]), str(r))
    check("08 هدف فاسد blocked لا افتراض", ev({"lufs": -16.0}, "عالي")["verdict"] == "blocked")
    check("08 هدف مشروع -14 ينقل النطاق",
          ev({"lufs": -14.0, "true_peak_dbtp": -2.0}, -14.0)["warn_range_lufs"] == [-17.0, -11.0])

    # ------------------------------------------------ 08 جرافيك ثابت
    img = track("تراكب", "video", [clip("بطاقة", "image", "x.png", dur=3.4)], z=10)
    cap = track("كابشن", "caption", [clip("ك1", "text", dur=3.4, text="نص")], z=20)
    g = gates.evaluate_graphics(project([img, cap]))
    check("08 صورة 3.4ث بلا keyframes ثابت قوي وكابشن لا يُحسب",
          g["static_strong_count"] == 1 and len(g["items"]) == 1
          and g["verdict"] == "warn", str(g))
    house_anim = {"graph_curves": {"بطاقة": {"scale": {"keyframes": [
        {"t": 0.0, "value": 0.5}, {"t": 3.4, "value": 0.62}]}}}}
    g2 = gates.evaluate_graphics(project([img, cap], house=house_anim))
    check("08 منحنى متحرك قيمتين مختلفتين animated pass",
          g2["items"][0]["verdict"] == "animated" and g2["verdict"] == "pass", str(g2))
    house_flat = {"graph_curves": {"بطاقة": {"scale": {"keyframes": [
        {"t": 0.0, "value": 0.5}, {"t": 3.4, "value": 0.5}]}}}}
    g3 = gates.evaluate_graphics(project([img], house=house_flat))
    check("08 نقطتان بقيمة واحدة ثابت لا حركة", g3["static_strong_count"] == 1, str(g3))
    short = track("تراكب", "video", [clip("ومضة", "image", "x.png", dur=1.0)], z=10)
    check("08 ثابت قصير <=1.5ث مقبول",
          gates.evaluate_graphics(project([short]))["verdict"] == "pass")
    hidden = track("تراكب", "video", [clip("مخفي", "image", "x.png", dur=9.0)],
                   z=10, hidden=True)
    gh = gates.evaluate_graphics(project([hidden]))
    check("08 مخفي مستبعد معلن لا صامت",
          gh["excluded_hidden"] == 1 and gh["items"] == [], str(gh))
    declared = gates.evaluate_graphics(project(
        [img], house={"static_graphics_intentional": ["بطاقة"]}))
    check("08 ثبات مقصود مصرح تحذير مسجل لا قوي",
          declared["static_strong_count"] == 0
          and declared["items"][0]["verdict"] == "static_intentional_declared",
          str(declared))

    # ------------------------------------------------ 14 اقتراح بسقف
    consts, errs = gates.sfx_constants({})
    check("14 ثوابت مسماة مقترحة بلا أخطاء وموسومة للتأكيد",
          not errs and consts["sfx_audible_floor_lufs"]["value"] == -38.0
          and "بانتظار تأكيد" in consts["sfx_audible_floor_lufs"]["source"],
          str(consts))
    s = gates.sfx_suggestion(-16.0, -42.0, consts)
    check("14 خافت: رفع مقترح +4 للأرضية -38 دون سقف -28 وغير مطبق",
          s["status"] == "too_quiet" and s["suggested_gain_db"] == 4.0
          and s["resulting_lufs_if_applied"] == -38.0
          and s["ceiling_lufs"] == -28.0 and s["applied"] is False
          and s["pending_review"] is True, str(s))
    s2 = gates.sfx_suggestion(-16.0, -50.0, consts)
    check("14 خافت جدًا: حد رفع +6 ونقص معلن لا بلوغ كاذب",
          s2["suggested_gain_db"] == 6.0 and s2["reaches_floor"] is False
          and s2["shortfall_db"] == 6.0, str(s2))
    s3 = gates.sfx_suggestion(-16.0, -20.0, consts)
    check("14 فوق سقف الحجب: اقتراح خفض فقط",
          s3["status"] == "too_loud_masks_dialogue_risk"
          and s3["suggested_gain_db"] == -8.0, str(s3))
    s4 = gates.sfx_suggestion(-16.0, -30.0, consts)
    check("14 مسموع تحت السقف: لا اقتراح",
          s4["status"] == "audible_within_ceiling"
          and s4["suggested_gain_db"] == 0.0, str(s4))
    s5 = gates.sfx_suggestion(-40.0, -66.0, consts)
    check("14 حوار خافت: الأرضية تُسقف بسقف الحجب لا تتجاوزه",
          s5["effective_floor_lufs"] == s5["ceiling_lufs"] == -52.0
          and s5["floor_capped_by_ceiling"] is True, str(s5))
    bad_consts, bad_errs = gates.sfx_constants({"sfx_floor_lufs": "عالي"})
    check("14 ثابت مشروع فاسد خطأ صريح", bool(bad_errs), str(bad_errs))
    no_sfx = gates.evaluate_sfx(project([track(
        "حوار", "audio", [clip("d", "audio", "d.wav")])]), "/tmp", {})
    check("14 بلا مسار مؤثرات not_applicable صريح",
          no_sfx["verdict"] == "not_applicable" and no_sfx["applied"] is False,
          str(no_sfx))
    orphan = gates.evaluate_sfx(project([track(
        "مؤثرات", "audio", [clip("s", "audio", "s.wav")])]), "/tmp", {})
    check("14 مؤثرات بلا حوار blocked صريح",
          orphan["verdict"] == "blocked" and bool(orphan["errors"]), str(orphan))
    # أدوار معلنة يقبلها stems (fx/narration) باسم محايد: لا NA نظيف
    _d, _s, _u = gates.classify_audio_tracks(project(
        [track("مسار-أ", "audio", []), track("مسار-ب", "audio", [])],
        house={"audio_roles": {"مسار-أ": "narration", "مسار-ب": "fx"}}))
    check("14 أدوار معلنة fx/narration مصنفة كstems لا NA",
          [t["id"] for t in _d] == ["مسار-أ"]
          and [t["id"] for t in _s] == ["مسار-ب"] and _u == [],
          f"d={_d} s={_s} u={_u}")

    # ------------------------------------------------ 15 look-pass لا ينقسم
    gfx_ok = {"static_strong_count": 0}
    check("15 مضيء pass بلا look-pass",
          gates.evaluate_look_pass(0.5, project([]), gfx_ok)["verdict"] == "pass")
    dark_none = gates.evaluate_look_pass(0.05, project([]), gfx_ok)
    check("15 مظلم بلا إصلاحين blocked يحجب الاعتماد",
          dark_none["verdict"] == "blocked" and dark_none["sign_off_blocked"],
          str(dark_none))
    half = gates.evaluate_look_pass(0.05, project([], house={
        "look_pass_15": {"lighting_fix_done": True}}), gfx_ok)
    check("15 إصلاح إضاءة وحده لا يكفي (لا ينقسم)",
          half["verdict"] == "blocked" and half["graphics_fix_done"] is False,
          str(half))
    half2 = gates.evaluate_look_pass(0.05, project([], house={
        "look_pass_15": {"graphics_fix_done": True}}), gfx_ok)
    check("15 إصلاح جرافيك وحده لا يكفي", half2["verdict"] == "blocked")
    both = gates.evaluate_look_pass(0.05, project([], house={
        "look_pass_15": {"lighting_fix_done": True,
                         "graphics_fix_done": True, "note": "تم"}}), gfx_ok)
    check("15 الإصلاحان معًا pass_declared بلا حجب",
          both["verdict"] == "pass_declared" and not both["sign_off_blocked"],
          str(both))
    contra = gates.evaluate_look_pass(0.05, project([], house={
        "look_pass_15": {"lighting_fix_done": True,
                         "graphics_fix_done": True}}),
        {"static_strong_count": 2})
    check("15 تصريح منجز مع ثابت قوي باقٍ تناقض محجوب",
          contra["verdict"] == "blocked" and bool(contra["fails"]), str(contra))
    check("15 luma غير قابل للقياس blocked صريح",
          gates.evaluate_look_pass(None, project([]), gfx_ok)["verdict"] == "blocked")

    # ------------------------------------------------ بيانات ناقصة عبر run_gates
    with tempfile.TemporaryDirectory(prefix="gates-unit-") as td:
        rep = gates.run_gates(os.path.join(td, "غير-موجود.mp4"), {},
                              base_dir=td, audio_cfg={},
                              report_dirs=[td])
        check("ناتج/مشروع ناقصان blocked بأخطاء صريحة وتقرير مكتوب",
              rep["verdict"] == "blocked" and rep["blocks_ok"]
              and len(rep["errors"]) >= 2
              and os.path.isfile(rep["report_path"]), str(rep["errors"]))

    # ------------------------------------------------ تكامل تصدير فعلي
    td = tempfile.mkdtemp(prefix="gates-export-")

    def run(cmd):
        subprocess.run(cmd, check=True, capture_output=True, text=True)

    def make_video(name, color):
        path = os.path.join(td, name)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             f"color=c={color}:s=320x240:r=24:d=3", "-f", "lavfi", "-i",
             "sine=frequency=440:sample_rate=48000:d=3", "-vf",
             "format=yuv420p,setparams=range=limited:color_primaries=bt709"
             ":color_trc=bt709:colorspace=bt709", "-af", "volume=-19dB",
             "-c:v", "libx264", "-c:a", "aac", "-ar", "48000",
             "-color_primaries", "bt709", "-color_trc", "bt709",
             "-colorspace", "bt709", "-color_range", "tv", "-shortest", path])
        return name

    make_video("bright.mp4", "0xC0C0C0")
    make_video("dark.mp4", "0x101010")
    for name, vol, freq in (("dialogue.wav", "-19dB", 440),
                            ("sfx.wav", "-45dB", 880)):
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             f"sine=frequency={freq}:sample_rate=48000:d=3", "-af",
             f"volume={vol}", "-c:a", "pcm_s16le", os.path.join(td, name)])

    def export(name, video, house=None):
        tracks = [
            track("رئيسي", "video", [clip("v1", "video", video)]),
            track("كابشن", "caption",
                  [clip("c1", "text", start=0.2, dur=1.5, text="لا تفتح")], z=20),
            track("حوار", "audio",
                  [clip("d1", "audio", "dialogue.wav", gain=24.0)]),
            track("مؤثرات", "audio",
                  [clip("s1", "audio", "sfx.wav", start=0.5, dur=2.0,
                        gain=24.0)], z=1)]
        pp = os.path.join(td, name + ".json")
        with open(pp, "w", encoding="utf-8") as f:
            json.dump(project(tracks, house=house), f, ensure_ascii=False)
        out = os.path.join(td, name + "-out")
        return prog.export_project_file(pp, out, td), out

    s, out = export("bright", "bright.mp4")
    g = s.get("export_gates_08_14_15") or {}
    check("تكامل مضيء: تصدير ok والبوابات تعمل تلقائيًا",
          s.get("ok") is True and g.get("verdict") == "warn"
          and g.get("blocks_ok") is False, str(g.get("verdict")))
    check("تكامل مضيء: LUFS مقاس pass ضد -16",
          g["prompt08_loudness"]["verdict"] == "pass"
          and abs(g["prompt08_loudness"]["measured_lufs"] + 16.25) < 1.5,
          str(g["prompt08_loudness"]))
    comb = g["prompt14_sfx"].get("combined") or {}
    check("تكامل مضيء: فجوة حوار/مؤثر مقاسة واقتراح رفع غير مطبق",
          g["prompt14_sfx"]["gap_db"] > 18 and comb.get("status") == "too_quiet"
          and comb.get("suggested_gain_db", 0) > 0
          and comb.get("applied") is False
          and g["applied_changes"] == [], str(comb))
    check("تكامل مضيء: تقرير بجانب الناتج فيه 08/14/15",
          os.path.isfile(g["report_path"])
          and os.path.dirname(g["report_path"]) == out
          and all(x in open(g["report_path"], encoding="utf-8").read()
                  for x in ("[08]", "[14]", "[15]")), str(g.get("report_path")))

    s2, out2 = export("dark", "dark.mp4")
    g2 = s2.get("export_gates_08_14_15") or {}
    check("تكامل مظلم: 15 تحجب ok والاعتماد والناتج باقٍ مسودة",
          s2.get("ok") is False and s2.get("sign_off_blocked") is True
          and g2["prompt15_look_pass"]["verdict"] == "blocked"
          and os.path.isfile(s2["final"])
          and any("بوابة 15" in x for x in s2.get("delivery_blocked") or []),
          str(g2.get("prompt15_look_pass")))
    check("تكامل مظلم: تقرير الحجب بجانب الناتج",
          os.path.isfile(g2["report_path"])
          and "look-pass" in open(g2["report_path"], encoding="utf-8").read())

    print(f"\nالنتيجة: {passed}/{passed + failed} ناجح، {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
