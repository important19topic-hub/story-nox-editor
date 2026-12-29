#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة تحسين-موشن-وكاش: كي فريم/سلاسة/رندر/كاش/واجهة DOM.
تشغيل: python3 اختبارات-موشن-وكاش-وواجهة.py  (بلا متصفح، بلا شبكة)"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.abspath(os.path.join(HERE, "..", "..", "البرنامج-النهائي"))
SAMPLE = os.path.join(FINAL, "عينة")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


M = load("motion_cache", os.path.join(FINAL, "تحسين-موشن-وكاش.py"))

PASS = FAIL = 0
FAILURES = []


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ✓ {name}")
    else:
        FAIL += 1
        FAILURES.append(name)
        print(f"  ✗ {name} {detail}")


def main():
    tmp = tempfile.mkdtemp(prefix="motion-cache-test-")
    print(f"مجلد مؤقت: {tmp}")

    print("== كي فريمات وeasing وسلاسة ==")
    kfs_eased = M.documentary_preset(3.0, push=0.10, drift_x=48, drift_y=-16)
    kfs_linear = [dict(k, ease="linear") for k in kfs_eased]
    s0, s_mid, s_end = (M.sample_keyframes(kfs_eased, t) for t in (0, 1.5, 3.0))
    check("sample_endpoints", s0["x"] == -24 and s_end["x"] == 24
          and abs(s_end["scale"] - 1.10) < 1e-9, f"{s0} {s_end}")
    check("sample_mid_asymmetric", abs(s_mid["x"] - (-7.2)) < 1e-9, str(s_mid))
    v0 = M.velocity_at(kfs_eased, 0.001)["x"]
    v_mid = M.velocity_at(kfs_eased, 0.75)["x"]
    check("eased_velocity_zero_at_ends", abs(v0) < 0.05 and v_mid > 10,
          f"v0={v0} v_mid={v_mid}")
    sm_e = M.smoothness(kfs_eased, fps=24)
    sm_l = M.smoothness(kfs_linear, fps=24)
    check("velocity_jump_linear_positive",
          sm_l["props"]["x"]["velocity_jump_at_joins"] > 1,
          str(sm_l["props"]["x"]))
    check("velocity_jump_eased_zero",
          sm_e["props"]["x"]["velocity_jump_at_joins"] == 0,
          str(sm_e["props"]["x"]))
    check("rms_jerk_eased_lower",
          sm_e["props"]["x"]["rms_jerk"] < sm_l["props"]["x"]["rms_jerk"],
          f"eased={sm_e['props']['x']['rms_jerk']} linear={sm_l['props']['x']['rms_jerk']}")
    check("max_accel_eased_lower",
          sm_e["props"]["scale"]["max_abs_accel"]
          < sm_l["props"]["scale"]["max_abs_accel"],
          f"{sm_e['props']['scale']} vs {sm_l['props']['scale']}")
    g = M.graph_series(kfs_eased, fps=24)
    check("graph_series_shape", len(g["t"]) == 73 and len(g["x_vel"]) == 73)
    for bad, name in [([], "empty"), ([{"x": 1}], "no_t"),
                      ([{"t": 0, "ease": "bounce"}], "bad_ease"),
                      ([{"t": 0, "scale": 0}], "bad_scale"),
                      ([{"t": 0, "opacity": 2}], "bad_opacity"),
                      ([{"t": 1}, {"t": 1}], "same_t")]:
        try:
            M.validate_keyframes(bad)
            check(f"validate_rejects_{name}", False)
        except ValueError:
            check(f"validate_rejects_{name}", True)
    expr = M.ffmpeg_expr(kfs_eased, "x")
    check("ffmpeg_expr_piecewise", expr.count("if(lt(") >= 3, expr[:80])
    cont = M.transition_continuity(
        M.documentary_preset(3.2, drift_x=48, drift_y=-16), 2.0, 0.8)
    check("transition_continuity", cont["matched_position_jump_px"] == 0
          and cont["hard_cut_position_jump_px"] > 40, str(cont))

    print("== رندر فعلي صغير ==")
    img = os.path.join(SAMPLE, "بطاقة-باب.png")
    check("sample_image_exists", os.path.isfile(img), img)
    out1 = os.path.join(tmp, "motion.mp4")
    kfs_fade = M.documentary_preset(2.0, fade_in=0.5, fade_out=0.5)
    r = M.render_motion(img, out1, kfs_fade, width=360, height=640, fps=24)
    check("render_motion_opacity", abs(r["duration"] - 2.0) < 0.15
          and r["bytes"] > 5000, str(r["duration"]))
    out2 = os.path.join(tmp, "parallax.mp4")
    r = M.render_parallax(
        [{"src": img, "depth": 0.15}, {"src": img, "depth": 1.0,
                                        "opacity": 0.35}],
        out2, M.documentary_preset(2.0), width=360, height=640, fps=24)
    check("render_parallax", abs(r["duration"] - 2.0) < 0.15
          and r["layers"] == 2, str(r))
    # انحدار: طبقة PNG شفافة + fade شفافية يجب ألا تسوّد الخلفية
    # (alphamerge كان يستبدل ألفا الطبقة فيمحو شفافيتها)
    from PIL import Image, ImageDraw
    bright = os.path.join(tmp, "bright.png")
    Image.new("RGB", (360, 640), (200, 160, 100)).save(bright)
    transp = os.path.join(tmp, "transp.png")
    layer_img = Image.new("RGBA", (360, 640), (0, 0, 0, 0))
    ImageDraw.Draw(layer_img).rectangle([150, 280, 210, 360],
                                        fill=(0, 0, 0, 255))
    layer_img.save(transp)
    out2b = os.path.join(tmp, "parallax-alpha.mp4")
    M.render_parallax(
        [{"src": bright, "depth": 0.15}, {"src": transp, "depth": 1.0}],
        out2b, M.documentary_preset(2.0, fade_in=0.4),
        width=360, height=640, fps=24)
    frame = os.path.join(tmp, "parallax-alpha-frame.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.5",
                    "-i", out2b, "-frames:v", "1", frame], check=True)
    px = list(Image.open(frame).convert("L").resize((36, 64)).getdata())
    mean_lum = sum(px) / len(px)
    check("parallax_transparent_layer_keeps_bg", mean_lum > 100,
          f"mean_lum={mean_lum:.1f}")
    out3 = os.path.join(tmp, "transition.mp4")
    r = M.render_motion_transition(img, img, out3, width=360, height=640,
                                   fps=24, clip_dur=1.6, trans_dur=0.6)
    check("render_transition", abs(r["duration"] - 2.6) < 0.15, str(r))
    vid = os.path.join(SAMPLE, "خام-صغير.mp4")
    out4 = os.path.join(tmp, "motion-video.mp4")
    r = M.render_motion(vid, out4, M.documentary_preset(2.0),
                        width=360, height=640, fps=24)
    check("render_motion_video_audio", r["has_audio"] is True
          and abs(r["duration"] - 2.0) < 0.15, str(r))

    print("== كاش ببصمة مدخلات ==")
    cache = M.SegmentCache(os.path.join(tmp, "cache"))
    dest = os.path.join(tmp, "cached.mp4")
    kfs = M.documentary_preset(2.0)
    cold = M.render_cached_motion(cache, img, dest, kfs, 360, 640, 24)
    warm = M.render_cached_motion(cache, img, dest, kfs, 360, 640, 24)
    check("cache_cold_miss_warm_hit", cold["hit"] is False
          and warm["hit"] is True and cold["key"] == warm["key"],
          f"{cold['hit']} {warm['hit']}")
    check("cache_warm_faster", warm["seconds"] < cold["seconds"],
          f"cold={cold['seconds']} warm={warm['seconds']}")
    changed = M.render_cached_motion(
        cache, img, dest, M.documentary_preset(2.0, push=0.2), 360, 640, 24)
    check("cache_param_change_miss", changed["hit"] is False
          and changed["key"] != cold["key"])
    # تغيير محتوى الإدخال بنفس الاسم = بصمة جديدة
    img2 = os.path.join(tmp, "بطاقة-باب.png")
    shutil.copyfile(img, img2)
    with open(img2, "ab") as f:
        f.write(b"\x00")
    mat_a = M.motion_material(img, kfs, 360, 640, 24, 2.0, 2, "veryfast", 18)
    mat_b = M.motion_material(img2, kfs, 360, 640, 24, 2.0, 2, "veryfast", 18)
    check("cache_input_content_fingerprint",
          M.cache_key(mat_a) != M.cache_key(mat_b))
    # ملف كاش تالف يُكتشف ويُعاد رندره
    cached_file = os.path.join(cache.dir, cold["key"] + ".mp4")
    with open(cached_file, "wb") as f:
        f.write(b"not a video")
    healed = M.render_cached_motion(cache, img, dest, kfs, 360, 640, 24)
    check("cache_corrupt_rerenders", healed["hit"] is False
          and cache._valid(dest))
    # إخلاء LRU بسقف صغير
    tiny_src = os.path.join(tmp, "tiny.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "color=c=red:size=64x64:rate=10:duration=0.5",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", tiny_src],
                   check=True)
    small = M.SegmentCache(os.path.join(tmp, "cache-small"),
                           max_bytes=os.path.getsize(tiny_src))
    for i in range(3):
        small.get_or_render({"kind": "test", "i": i},
                            os.path.join(tmp, f"tiny-{i}.mp4"),
                            lambda tmp_p: shutil.copyfile(tiny_src, tmp_p))
    st = small.stats()
    check("cache_lru_eviction", st["entries"] == 1, str(st))
    check("cache_stats", cache.stats()["hits"] >= 1
          and cache.stats()["misses"] >= 3, str(cache.stats()))

    print("== واجهة: تدقيق ثابت + node --check + محاكاة DOM ==")
    prog = load("final_program_ui", os.path.join(FINAL, "برنامج.py"))
    html = prog.HTML
    audit = M.audit_ui(html)
    check("ui_node_check_current", audit["node_check"]["ok"] is True,
          str(audit["node_check"]))
    check("ui_defects_found", set(audit["defects"]) == {
        "ctrl_z_in_text_input", "split_outside_clip_guard",
        "caption_text_kind_guard", "add_clip_track_guard"},
        str(audit["defects"]))
    patched, report = M.patch_ui_html(html)
    check("ui_patch_applied_4", report["applied"] == 4
          and not report["missing"], str(report))
    audit_p = M.audit_ui(patched)
    check("ui_patched_no_defects", audit_p["defects"] == []
          and audit_p["node_check"]["ok"] is True, str(audit_p["defects"]))
    again, report2 = M.patch_ui_html(patched)
    check("ui_patch_idempotent", again == patched
          and report2["already_patched"] is True)

    ids = {m.group(2): m.group(1) for m in
           re.finditer(r'<(\w+)[^>]*\bid="([^"]+)"', html)}
    ids_path = os.path.join(HERE, "معرّفات-الواجهة.json")
    with open(ids_path, "w", encoding="utf-8") as f:
        json.dump(ids, f, ensure_ascii=False, indent=1)
    harness = os.path.join(HERE, "محاكاة-DOM.js")
    dom_results = {}
    for label, page in [("الحالية", html), ("المصلحة", patched)]:
        script_path = os.path.join(tmp, f"ui-{label}.js")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(M.extract_scripts(page)[0])
        p = subprocess.run(["node", harness, script_path, ids_path],
                           capture_output=True, text=True, timeout=120)
        try:
            dom_results[label] = json.loads(p.stdout)
        except ValueError:
            dom_results[label] = {"error": p.stdout[-500:] + p.stderr[-500:]}
    cur, pat = dom_results["الحالية"], dom_results["المصلحة"]
    check("dom_current_only_defects_fail",
          set(cur.get("failed", [])) == {
              "split_outside_blocked", "ctrl_z_in_input_ignored",
              "caption_text_on_video_blocked",
              "add_clip_not_on_caption_track"},
          str(cur.get("failed")) + str(cur.get("error", "")))
    check("dom_patched_all_pass",
          pat.get("failed") == [] and pat.get("passed") == pat.get("total"),
          str(pat.get("failed")) + str(pat.get("error", "")))
    with open(os.path.join(HERE, "نتائج-محاكاة-DOM.json"), "w",
              encoding="utf-8") as f:
        json.dump(dom_results, f, ensure_ascii=False, indent=1)

    print(f"\nالنتيجة: {PASS} ناجح، {FAIL} فاشل"
          + (f" — {FAILURES}" if FAILURES else ""))
    with open(os.path.join(HERE, "نتائج-اختبارات.json"), "w",
              encoding="utf-8") as f:
        json.dump({"passed": PASS, "failed": FAIL, "failures": FAILURES,
                   "smoothness_eased_x": sm_e["props"]["x"],
                   "smoothness_linear_x": sm_l["props"]["x"],
                   "cache_cold_s": cold["seconds"],
                   "cache_warm_s": warm["seconds"]},
                  f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
