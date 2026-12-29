#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات GRAPHICS124: انتقال دلالي + عزل راوٍ + معاينة + قياس باقي الإيجنتس."""
import importlib.util, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("graphics124", os.path.join(HERE, "جرافيك-حي-124.py"))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
CLEAN = {"title": {"text": "تسعة طلاب ولا واحد رجع", "shock_word": "رجع",
                   "fg": "#FFFFFF", "bg": "#0B0B10"},
         "styles": ["story-nox-vertical-horror-9x16-v1"], "hierarchy_ratio": 2.0,
         "safe_margin_ratio": 0.06, "focal_elements_per_card": 1,
         "easings": ["expo-out"], "transitions": [{"type": "whip", "duration_s": 0.45}],
         "duration_s": 60, "cards": [{}]*4, "audio": {}, "broll": {}, "effects": {}}
def main():
    checks = []
    def ck(n, c):
        checks.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n)
    z = M.render_transition("zoom-into-card")
    ck("زوم دلالي بلا وميض/مشاكل", z["problems"] == [] and z["max_luma_jump"] <= 0.18)
    ck("زوم أحادي ومحدود", z["scales"] == sorted(z["scales"]) and z["scales"][-1] <= 1.20)
    w = M.render_transition("whip")
    ck("ويب بلا وميض", w["problems"] == [] and w["max_luma_jump"] <= 0.18)
    bad = M.render_transition("spin-flash")
    ck("انتقال وميضي مرفوض", bad["problems"] != [] and not bad["applied"])
    with tempfile.TemporaryDirectory() as td:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (720, 1280), (90, 70, 50)); d = ImageDraw.Draw(img)
        for x in range(0, 720, 24): d.line([(x, 0), (x, 1280)], fill=(200, 180, 140), width=6)
        d.ellipse([180, 180, 540, 700], fill=(40, 60, 90))
        src = os.path.join(td, "f.png"); img.save(src)
        iso = M.isolate_narrator(src, out_png=os.path.join(td, "o.png"))
        ck("عزل: Blur خلفية قوي مقاس", iso["bg_sharpness_drop"] >= 0.55)
        ck("عزل: نسبة قناع ضمن النطاق", 0.35 <= iso["mask_area_ratio"] <= 0.85)
        ck("عزل: بلا مشاكل وملف فعلي", iso["problems"] == [] and os.path.getsize(os.path.join(td, "o.png")) > 1000)
        weak = M.isolate_narrator(src, blur=2, darken=1.0)
        ck("Blur ضعيف يُرفض", weak["problems"] != [])
    pv = M.live_preview_spec(CLEAN)
    ck("معاينة حية: قواعد 12/12 وبلا شريط/وميض", pv["rules_passed"] == 12 and not pv["progress_bar"] and not pv["flash"])
    ck("معاينة باعتماد بشري", pv["status"] == "pending_human_approval" and not pv["applied"])
    m = M.measure_rest()
    ck("قياس باقي الإيجنتس الستة تحسّن", len(m["agents"]) == 6 and m["all_improved"])
    ck("لا رفع درجة رسمية", m["official_grades_unchanged"] and m["level"] == "L1" and m["real_reviewed_tasks"] == 0)
    h = M.heldout()
    ck("بوابة محتجزة بذور N كشف كامل", h["detected"] == h["planted"] == 4)
    r = subprocess.run([sys.executable, os.path.join(HERE, "برنامج.py"),
                        "جرافيك-حي", "heldout", "{}"], capture_output=True, text=True)
    ck("أمر برنامج.py جرافيك-حي يعمل", r.returncode == 0 and json.loads(r.stdout)["ok"])
    aud = M.engine_skills_audit()
    ck("Remotion/HyperFrames: عدّ 3+1 ومرتبط1 ومستبعد1",
       aud["counts"] == {"remotion_named": 3, "hyperframes_named": 1,
                         "core_total": 4, "related": 1, "excluded_stub": 1})
    ck("بصمات المهارات كلها مطابقة على القرص",
       aud["problems"] == [] and all(s["sha256_match"] for s in aud["skills"]))
    ck("لا تنزيل ولا تشغيل خارجي ولا beacon",
       not aud["downloaded"] and not aud["external_code_executed"]
       and not aud["usage_beacon_sent"] and not aud["external_runtime_installed"])
    plan = {"fps": 30, "scenes": [{"word": "سكين", "icon": "شق خيمة",
                                   "start_s": 1.0, "duration_s": 2.0}]}
    rp = M.remotion_plan(plan)
    ck("خطة Remotion: فريمات من الكلمة وبلا تنفيذ",
       rp["problems"] == [] and rp["components"][0]["from_frame"] == 30
       and not rp["external_code_executed"] and not rp["applied"])
    hp = M.hyperframes_plan(plan)
    ck("خطة HyperFrames: clip موقوت وbeacon محظور",
       hp["problems"] == [] and hp["clips"][0]["class"] == "clip"
       and "محظور" in hp["usage_beacon"] and not hp["downloaded"])
    bad_plan = dict(plan, music=True, progress_bar=True, easing="linear",
                    download_runtime=True, usage_beacon=True)
    ck("قواعد Story Nox ترفض موسيقى/تقدم/خطي/تنزيل/beacon",
       len(M.remotion_plan(bad_plan)["problems"]) >= 5
       and len(M.hyperframes_plan(bad_plan)["problems"]) >= 5)
    r2 = subprocess.run([sys.executable, os.path.join(HERE, "برنامج.py"),
                         "جرافيك-حي", "skills", "{}"], capture_output=True, text=True)
    ck("أمر برنامج.py جرافيك-حي skills يعمل",
       r2.returncode == 0 and json.loads(r2.stdout)["result"]["counts"]["core_total"] == 4)
    ck("GitHub رسمي: Remotion ‏14 وHyperFrames ‏10 بلا نسخ/تشغيل",
       aud["official_skill_counts"] == {"remotion": 14, "hyperframes": 10}
       and not aud["github_content_copied_or_executed"])
    ck("تراخيص GitHub: HyperFrames Apache-2.0 وRemotion unverified",
       "Apache-2.0" in aud["official_sources"][1]["license"]
       and "unverified" in aud["official_sources"][0]["license"])
    ck("بصمة خطة حتمية وفحوص قبل الرندر",
       rp["plan_fingerprint"] == M.remotion_plan(plan)["plan_fingerprint"]
       and len(rp["plan_fingerprint"]) == 64
       and "contact sheet" in rp["pre_render_checks"]
       and "contact sheet" in hp["pre_render_checks"])
    ck("HyperFrames data-track صريح وtimeline حتمي",
       hp["clips"][0]["data_track_index"] == 1
       and "seek" in hp["composition"]["timeline"])
    unsafe = dict(plan, cdn=True, cloud_render=True, auth=True,
                  telemetry=True, cli=True, network=True, external_asset=True)
    ck("رفض CDN/سحابة/auth/telemetry/CLI/شبكة/أصل خارجي",
       len(M.remotion_plan(unsafe)["problems"]) >= 7
       and len(M.hyperframes_plan(unsafe)["problems"]) >= 7)
    overlap = {"fps": "30", "width": 0, "scenes": [
        {"word": "أ", "start_s": 2, "duration_s": 2},
        {"word": "ب", "start_s": 3, "duration_s": 1}]}
    ck("رفض fps/أبعاد غير صالحة ومشاهد متداخلة",
       len(M.remotion_plan(overlap)["problems"]) >= 3)
    qplan = {"fps": 30, "scenes": [
        {"word": "سكين", "icon": "شق خيمة", "icon_purpose": "يؤدي فعل القطع",
         "start_s": 1.0, "word_start_s": 1.0, "caption_start_s": 1.0,
         "duration_s": 2.0, "face_full": True,
         "caption_word_by_word": True,
         "face_box_norm": {"x": 0.32, "y": 0.06, "w": 0.36, "h": 0.24},
         "icon_box_norm": {"x": 0.30, "y": 0.52, "w": 0.40, "h": 0.24},
         "caption_box_norm": {"x": 0.15, "y": 0.84, "w": 0.70, "h": 0.07},
         "start_state": {"x": 360, "y": 900, "scale": 1.0, "opacity": 1.0,
                         "rotation_deg": 0, "vx": -40, "vy": 0},
         "end_state": {"x": 340, "y": 900, "scale": 1.08, "opacity": 1.0,
                       "rotation_deg": -1, "vx": -55, "vy": 0}},
        {"word": "عاصفة", "icon": "ثلج دوّار", "icon_purpose": "يؤدي الثلج",
         "start_s": 3.0, "word_start_s": 3.0, "caption_start_s": 3.0,
         "duration_s": 2.0, "face_full": True,
         "caption_word_by_word": True, "continues_from_previous": True,
         "face_box_norm": {"x": 0.32, "y": 0.06, "w": 0.36, "h": 0.24},
         "icon_box_norm": {"x": 0.25, "y": 0.50, "w": 0.50, "h": 0.26},
         "caption_box_norm": {"x": 0.15, "y": 0.84, "w": 0.70, "h": 0.07},
         "enter_from": "يمين معنى الريح",
         "start_state": {"x": 341, "y": 900, "scale": 1.09, "opacity": 1.0,
                         "rotation_deg": -1, "vx": -60, "vy": 0},
         "end_state": {"x": 300, "y": 890, "scale": 1.12, "opacity": 1.0,
                       "rotation_deg": -2, "vx": -70, "vy": -5}}],
        "blur": {"purpose": "فصل", "place": "خلفية", "reason": "عمق كاميرا",
                 "sigma": 2.5, "mask_per_frame": True},
        "sound_cues": [
            {"kind": "riser", "word": "سكين", "context": "قطع الخيمة ليلًا",
             "source": "user_library", "tail_complete": True, "at_s": 0.2,
             "riser_ends_at_s": 1.0, "shock_word_at_s": 1.0,
             "hit_decision": "هت صدمة"},
            {"kind": "hit", "word": "سكين", "context": "وقفة بعد القطع",
             "source": "user_library", "tail_complete": True, "at_s": 1.6,
             "pause_start_s": 1.5, "pause_end_s": 1.9}]}
    qp = M.quality_plan(qplan)
    ck("بوابة جودة مشهد نظيفة بلا مشاكل وباعتماد بشري",
       qp["problems"] == [] and qp["status"] == "pending_human_approval"
       and not qp["applied"] and len(qp["plan_fingerprint"]) == 64)
    ck("بوابة جودة: ملّاك جرافيك/صوت/فصل/كابشن/QC مسمون",
       "محرّك" in qp["owners"]["graphics"] and "صدى" in qp["owners"]["sound"]
       and "خطّاط" in qp["owners"]["caption"] and "فاحص" in qp["owners"]["qc"])
    qbad = {"fps": 30, "music": True, "continuous_bed": True, "scenes": [
        {"word": "أ", "icon": "باب", "start_s": 0, "duration_s": 4.0},
        {"word": "ب", "icon": "باب", "start_s": 4.0, "duration_s": 1.0}],
        "blur": {"sigma": 30, "on_subject": True, "vignette": True},
        "sound_cues": [{"kind": "hit", "source": "invented",
                        "over_speech": True}]*4}
    qb = M.quality_plan(qbad)
    ck("بوابة جودة ترفض موسيقى/طبقة/Blur بلا وظيفة/وجه/تكرار/هت فوق كلام",
       qb["problem_count"] >= 10
       and any("صدى" in x["owner"] for x in qb["problems"])
       and any("محرّك" in x["owner"] for x in qb["problems"]))
    r3 = subprocess.run([sys.executable, os.path.join(HERE, "برنامج.py"),
                         "جرافيك-حي", "quality-plan", json.dumps(qplan, ensure_ascii=False)],
                        capture_output=True, text=True)
    ck("أمر برنامج.py جرافيك-حي quality-plan يعمل",
       r3.returncode == 0 and json.loads(r3.stdout)["result"]["problem_count"] == 0)
    ea = M.ecc_audit()
    ck("ECC: 8 مهارات مناسبة بصماتها مطابقة وMIT و72/329/99",
       ea["problems"] == [] and len(ea["skills"]) == 8
       and all(s["sha256_match"] for s in ea["skills"])
       and "MIT" in ea["source"]["license"]
       and ea["source"]["counts"] == {"agents": 72, "skills": 329, "commands": 99})
    ck("ECC: لا مثبّت ولا hooks ولا شبكة/auth/telemetry/حذف/نشر",
       not ea["installer_executed"] and not ea["hooks_installed"]
       and not ea["network_used"] and not ea["auth_used"]
       and not ea["telemetry_sent"] and not ea["deleted"] and not ea["published"])
    ep = M.ecc_plan({"fps": 30, "motion_token": "normal", "spring": "gentle",
                     "animate_props": ["transform", "opacity"],
                     "scenes": [{"word": "سكين", "icon": "شق خيمة",
                                 "start_s": 1.0, "duration_s": 2.0}],
                     "distribution": {"manual_upload_sheet": True,
                                      "privacy": "unlisted"}})
    ck("ECC plan: خط أنابيب فيديو وتوكن/سبرينغ وورقة رفع بلا نشر",
       ep["problems"] == [] and len(ep["pipeline"]) == 6
       and ep["motion"]["duration_s"] == 0.35
       and ep["motion"]["spring_config"]["stiffness"] == 120
       and not ep["distribution"]["publish_executed"] and not ep["applied"])
    ebad = M.ecc_plan({"scenes": [{"word": "أ", "start_s": 0, "duration_s": 1}],
                       "motion_token": "warp", "spring": "bouncy",
                       "animate_props": ["width", "top"], "elevenlabs": True,
                       "fal_ai": True, "api_key": True, "install_ecc": True,
                       "hooks": True, "publish": True, "delete_source": True,
                       "distribution": {}})
    ck("ECC plan يرفض توكن/سبرينغ/layout/API/مثبّت/hooks/نشر/حذف",
       len(ebad["problems"]) >= 10)
    import copy as _copy
    drift = _copy.deepcopy(qplan); drift["scenes"][0]["start_s"] = 1.4
    drift["scenes"][0]["caption_start_s"] = 0.6
    dp = M.quality_plan(drift)
    ck("بوابة جودة ترفض انحراف حركة/كابشن عن بداية الكلمة بالفريم",
       any("تنحرف +400ms" in x["problem"] and "محرّك" in x["owner"] for x in dp["problems"])
       and any("الكابشن ينحرف -400ms" in x["problem"] and "خطّاط" in x["owner"] for x in dp["problems"]))
    gap = _copy.deepcopy(qplan); gap["scenes"][1]["start_s"] = 4.0
    gap["scenes"][1]["word_start_s"] = 4.0; gap["scenes"][1]["caption_start_s"] = 4.0
    gp = M.quality_plan(gap)
    ck("بوابة جودة ترفض فراغًا ميتًا بين المشاهد بلا hold_plan",
       any("فراغ ميت 1.00ث" in x["problem"] for x in gp["problems"]))
    jump = _copy.deepcopy(qplan)
    jump["scenes"][1]["start_state"] = {"x": 520, "y": 900, "scale": 1.35,
        "opacity": 0.4, "rotation_deg": 6, "vx": 0, "vy": 0}
    jp = M.quality_plan(jump)
    ck("بوابة جودة ترفض قفز/موت موجة الحركة بين المشاهد عدديًا",
       any("قفز/موت حركة" in x["problem"] and "x 340→520" in x["problem"]
           and "محرّك" in x["owner"] for x in jp["problems"]))
    nostate = _copy.deepcopy(qplan); del nostate["scenes"][1]["start_state"]
    ck("بوابة جودة ترفض استمرارية بلا حالة حركة عددية",
       any("حالة حركة عددية ناقصة" in x["problem"]
           for x in M.quality_plan(nostate)["problems"]))
    hitbad = _copy.deepcopy(qplan)
    hitbad["sound_cues"][1]["at_s"] = 1.2
    hitbad["sound_cues"][1]["over_speech"] = False
    ck("بوابة جودة ترفض ضربة خارج وقفة الراوي عدديًا ولو نُفي لفظيًا",
       any("خارج وقفة الراوي 1.5–1.9ث" in x["problem"]
           and "صدى" in x["owner"]
           for x in M.quality_plan(hitbad)["problems"]))
    nopause = _copy.deepcopy(qplan)
    del nopause["sound_cues"][1]["pause_start_s"]
    del nopause["sound_cues"][1]["pause_end_s"]
    ck("بوابة جودة ترفض ضربة بلا وقفة راوٍ عددية",
       any("وقفة الراوي pause_start_s/pause_end_s" in x["problem"]
           for x in M.quality_plan(nopause)["problems"]))
    realbad = _copy.deepcopy(qplan)
    realbad["sound_cues"].append(
        {"kind": "realistic", "word": "عاصفة", "context": "ريح حول الخيمة",
         "source": "pixabay_context", "tail_complete": True,
         "at_s": 3.4, "word_at_s": 3.0})
    ck("بوابة جودة ترفض صوتًا واقعيًا منحرفًا عن بداية كلمته",
       any("الصوت ينحرف +400ms" in x["problem"] and "صدى" in x["owner"]
           for x in M.quality_plan(realbad)["problems"]))
    spam = _copy.deepcopy(qplan)
    for _i, _w in enumerate(["باب", "ظل", "صوت", "خطوة", "نافذة", "مفتاح"]):
        spam["sound_cues"].append(
            {"kind": "whoosh", "word": _w, "context": f"انتقال عند {_w} في القصة",
             "source": "code_transition", "tail_complete": True,
             "at_s": 3.0 + _i * 0.1, "word_at_s": 3.0 + _i * 0.1})
    ck("بوابة جودة ترفض ووش عند كل لقطة: لحظات كبرى فوق ثلاث عدديًا",
       any("لحظات صوت كبرى 7" in x["problem"] and "صدى" in x["owner"]
           for x in M.quality_plan(spam)["problems"])
       and M.quality_plan(spam)["big_moments"] == 7)
    stack = _copy.deepcopy(qplan)
    for _i in range(2):
        stack["sound_cues"].append(
            {"kind": "whoosh", "word": "سكين", "context": "قطع الخيمة ليلًا",
             "source": "code_transition", "tail_complete": True,
             "at_s": 1.0 + _i * 0.1, "word_at_s": 1.0 + _i * 0.1})
    ck("بوابة جودة ترفض تكديس مؤثرات كبرى على لحظة واحدة",
       any("لحظة «سكين» عليها 4 مؤثرات كبرى" in x["problem"]
           and "صدى" in x["owner"]
           for x in M.quality_plan(stack)["problems"]))
    three = _copy.deepcopy(qplan)
    for _w, _at in (("عاصفة", 3.0), ("باب", 4.5)):
        three["sound_cues"].append(
            {"kind": "whoosh", "word": _w, "context": f"انتقال عند {_w} في القصة",
             "source": "code_transition", "tail_complete": True,
             "at_s": _at, "word_at_s": _at})
    ck("بوابة جودة تمرر ثلاث لحظات كبرى بمعنى الكلمة بلا مشاكل",
       M.quality_plan(three)["problems"] == []
       and M.quality_plan(three)["big_moments"] == 3)
    cover = _copy.deepcopy(qplan)
    cover["scenes"][0]["icon_box_norm"] = {"x": 0.30, "y": 0.08, "w": 0.40, "h": 0.24}
    ck("بوابة جودة ترفض أيقونة تحجب الوجه ولو face_full=true",
       any("الأيقونة تحجب" in x["problem"] and "من صندوق الوجه" in x["problem"]
           and "محرّك" in x["owner"]
           for x in M.quality_plan(cover)["problems"]))
    cropped = _copy.deepcopy(qplan)
    cropped["scenes"][0]["face_box_norm"] = {"x": 0.0, "y": 0.06, "w": 0.36, "h": 0.24}
    ck("بوابة جودة ترفض وجهًا مقصوصًا/لاصقًا بالحافة عدديًا",
       any("الوجه مقصوص/لاصق بالحافة" in x["problem"]
           for x in M.quality_plan(cropped)["problems"]))
    capcover = _copy.deepcopy(qplan)
    capcover["scenes"][0]["caption_box_norm"] = {"x": 0.01, "y": 0.20, "w": 0.70, "h": 0.07}
    ck("بوابة جودة ترفض كابشن يحجب الوجه وخارج هامش الأمان",
       any("الكابشن تحجب" in x["problem"] and "خطّاط" in x["owner"]
           for x in M.quality_plan(capcover)["problems"])
       and any("الكابشن خارج هامش الأمان" in x["problem"]
               for x in M.quality_plan(capcover)["problems"]))
    nobox = _copy.deepcopy(qplan); del nobox["scenes"][0]["face_box_norm"]
    del nobox["scenes"][0]["icon_box_norm"]; del nobox["scenes"][0]["caption_box_norm"]
    ck("بوابة جودة ترفض هندسة وجه/أيقونة/كابشن بلا صناديق عددية",
       sum("صندوق" in x["problem"] for x in M.quality_plan(nobox)["problems"]) >= 3)
    fakepause = _copy.deepcopy(qplan)
    fakepause["sound_cues"][1].update(at_s=30.0, pause_start_s=0.0,
                                      pause_end_s=60.0)
    ck("بوابة جودة ترفض وقفة راوٍ مزعومة بطول الفيديو تخفي ضربة فوق الكلام",
       any("ليست فاصلًا قصيرًا" in x["problem"] and "صدى" in x["owner"]
           for x in M.quality_plan(fakepause)["problems"]))
    capicon = _copy.deepcopy(qplan)
    capicon["scenes"][0]["caption_box_norm"] = dict(
        qplan["scenes"][0]["icon_box_norm"])
    ck("بوابة جودة ترفض كابشن يركب فوق الأيقونة ولو سلم من حجب الوجه",
       any("الكابشن يركب فوق الأيقونة" in x["problem"]
           and "خطّاط" in x["owner"]
           for x in M.quality_plan(capicon)["problems"]))
    ck("quality-plan ترفض ECC غير آمن",
       M.quality_plan(dict(qplan, motion_token="warp", spring="bouncy",
                           animate_props=["width"], publish=True))["problem_count"] >= 4)
    r4 = subprocess.run([sys.executable, os.path.join(HERE, "برنامج.py"),
                         "جرافيك-حي", "ecc-plan",
                         json.dumps({"scenes": [{"word": "سكين", "start_s": 1,
                                                 "duration_s": 2}]},
                                    ensure_ascii=False)],
                        capture_output=True, text=True)
    ck("أمر برنامج.py جرافيك-حي ecc-plan يعمل",
       r4.returncode == 0
       and json.loads(r4.stdout)["result"]["kind"] == "ecc_video_motion_plan")
    ok = sum(1 for _, c in checks if c)
    print(f"GRAPHICS124: {ok}/{len(checks)}")
    return 0 if ok == len(checks) else 1
if __name__ == "__main__":
    sys.exit(main())
