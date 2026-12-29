#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مسار أ: غراف لكل كليب قبل التركيب + دفع Q2 مقسّم على النهائي الكامل.
تشغيل: python3 اختبارات-غراف-كليب-Q2.py
يكتب العينات والتقرير بجانبه. بلا نشر/مدفوع/B-roll/حذف آلي."""
import importlib.util
import json
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")
MASTER = os.path.join(STUDIO, "جولة-غراف-وتمديد-وجلد", "ناتج",
                      "ماستر-بلا-كابشن.mp4")
ASS = os.path.join(STUDIO, "جولة-غراف-وتمديد-وجلد", "ناتج",
                   "كابشن-هرمي.ass")
BEFORE_FULL = os.path.join(STUDIO, "جولة-غراف-وتمديد-وجلد",
                           "نهائي-التدريب.mp4")
DEAD = os.path.join(STUDIO, "جولة-لا-تتوقف", "ب",
                    "فاشل-مقصود-جرافيك-ميت.mp4")
BLACK = os.path.join(STUDIO, "جولة-لا-تتوقف", "ب",
                     "فاشل-مقصود-سواد-حقيقي.mp4")

PASS = FAIL = 0
LINES, DATA = [], {}


def check(name, cond, detail=""):
    global PASS, FAIL
    ok = bool(cond)
    PASS, FAIL = PASS + ok, FAIL + (not ok)
    LINES.append(f"[{'ناجح' if ok else 'فاشل'}] {name}"
                 + (f" — {detail}" if detail else ""))
    print(LINES[-1], flush=True)
    return ok


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


pc = load("per_clip", os.path.join(FINAL, "غراف-لكل-كليب.py"))


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} فشل: {(r.stderr or '')[-500:]}")
    return r


def curve(prop, pts):
    return {"property": prop, "points": [
        {"t": t, "value": v, "interp": "linear"} for t, v in pts]}


# ------------------------------------------------- مصادر تركيبية صغيرة
def synth_source(path, kind, secs=3.5, w=360, h=640, fps=24):
    frames = []
    for i in range(int(secs * fps)):
        im = Image.new("RGB", (w, h), (16, 14, 22))
        d = ImageDraw.Draw(im)
        for y in range(h):  # تدرج داكن
            d.line([(0, y), (w, y)], fill=(10 + y // 32, 9, 16 + y // 40))
        if kind == "a":
            d.rectangle([50, 130, 130, 230], fill=(235, 230, 220))
            d.rectangle([220, 300, 320, 340], fill=(120, 40, 40))
        elif kind == "b":
            for gx in range(0, w, 60):
                for gy in range(0, 480, 60):
                    if (gx // 60 + gy // 60) % 2:
                        d.rectangle([gx, gy, gx + 58, gy + 58],
                                    fill=(70, 85, 110))
            d.ellipse([130, 180, 230, 280], fill=(200, 60, 50))
        else:
            d.polygon([(180, 90), (300, 330), (60, 330)],
                      fill=(95, 80, 55))
            d.rectangle([150, 360, 210, 470], fill=(230, 225, 210))
        frames.append(np.asarray(im))
    raw = np.stack(frames).tobytes()
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt",
         "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
         "-f", "lavfi", "-i", f"sine=frequency=220:duration={secs}",
         "-shortest", "-c:v", "libx264", "-crf", "10",
         "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-af", "volume=0.15", path],
        input=raw, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode()[-400:])


def caption_png(path, w=360, h=640):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 500, w, 585], fill=(5, 5, 8, 255))  # شريط معتم
    x = 40
    for wd in (52, 34, 66, 44, 58):  # كتل بيضاء كحروف كابشن ثابتة
        d.rectangle([x, 528, x + wd, 558], fill=(245, 245, 245, 255))
        x += wd + 14
    im.save(path)


def synthetic_tests():
    src = {k: os.path.join(HERE, f"مصدر-{k}.mp4") for k in "abc"}
    for k, p in src.items():
        synth_source(p, k)
    cap = os.path.join(HERE, "كابشن-ثابت.png")
    caption_png(cap)
    clips_curved = [
        {"id": "a", "source": src["a"], "source_start": 0,
         "source_end": 3.0, "curves": {
             "scale": curve("scale", [(0, 1.0), (2.33, 1.30)]),
             "x": curve("x", [(0, 0), (2.33, 40)]),
             "opacity": curve("opacity", [(0, 1.0), (2.33, 0.65)]),
             "speed": curve("speed", [(0, 1.0), (2, 1.5)])}},
        {"id": "b", "source": src["b"], "source_start": 0.5,
         "source_end": 3.5},  # بلا منحنى إطلاقًا
        {"id": "c", "source": src["c"], "source_start": 0,
         "source_end": 3.0, "curves": {
             "scale": curve("scale", [(0, 1.2), (3, 1.2)]),
             "y": curve("y", [(0, 0), (3, -60)])}},
    ]
    plan = pc.plan_per_clip(clips_curved, 360, 640, 24)
    DATA["plan"] = [{k: c[k] for k in ("id", "output_duration",
                                       "timeline_start", "timeline_end",
                                       "has_curve")}
                    for c in plan["clips"]]
    # speed: تكامل حتى 2 = 2.5، الباقي 0.5 بسرعة 1.5 => 2.333ث
    check("خطة: مدة كليب speed من التكامل 2.333ث",
          abs(plan["clips"][0]["output_duration"] - 2.3333) < 0.01,
          str(DATA["plan"]))
    check("خطة: كليب بلا منحنى has_curve=False والمنحنية True",
          [c["has_curve"] for c in plan["clips"]] == [True, False, True])
    try:
        pc.plan_per_clip([clips_curved[1],
                          {**clips_curved[2], "timeline_start": 1.0}],
                         360, 640, 24)
        check("خطة: تداخل مواضع يُرفض", False)
    except ValueError:
        check("خطة: تداخل مواضع يُرفض", True)
    push = pc.segmented_push_clips(src["a"], 30.0, segments=3,
                                   scale_from=1.0, scale_to=1.10)
    ends = [(c["curves"]["scale"]["points"][0]["value"],
             c["curves"]["scale"]["points"][1]["value"]) for c in push]
    check("دفع مقسّم: استمرارية قيمة عند الحدود وتغطية كاملة",
          ends == [(1.0, 1.033333), (1.033333, 1.066667),
                   (1.066667, 1.1)]
          and push[-1]["source_end"] == 30.0, str(ends))

    out_curved = os.path.join(HERE, "عينة-غراف-لكل-كليب.mp4")
    rep = pc.render_per_clip(
        clips_curved, out_curved, os.path.join(HERE, "وسائط-منحنية"),
        width=360, height=640, fps=24, caption={"png": cap},
        intermediate_crf=0, crf=12, final_preset="veryfast")
    clips_plain = [{**c, "curves": {}} for c in clips_curved]
    out_plain = os.path.join(HERE, "عينة-تحكم-بلا-منحنيات.mp4")
    pc.render_per_clip(
        clips_plain, out_plain, os.path.join(HERE, "وسائط-تحكم"),
        width=360, height=640, fps=24, caption={"png": cap},
        intermediate_crf=0, crf=12, final_preset="veryfast")
    DATA["synthetic_duration"] = rep["output_probe"]["duration"]
    check("رندر: مدة نهائية = مجموع مدد الكليبات (speed قصّر a)",
          abs(rep["output_probe"]["duration"]
              - plan["total_duration"]) < 0.15,
          f"{rep['output_probe']['duration']:.3f} مقابل "
          f"{plan['total_duration']}")

    seg_b = rep["clips"][1]["segment"]
    d = pc.compare_region(seg_b, 1.0, src["b"], 1.5)  # source_start=0.5
    DATA["clip_b_intermediate_vs_source"] = d
    check("بكسل: وسيط كليب بلا منحنى مطابق للمصدر تمامًا (crf0)",
          d["identical"], str(d))
    seg_a = rep["clips"][0]["segment"]
    d = pc.compare_region(seg_a, 2.0, src["a"], 2.6,
                          region=(0, 0, 360, 500))
    DATA["clip_a_curved_vs_source"] = d
    check("بكسل: كليب منحنى تغيّر فعليًا (scale/x/opacity/speed)",
          d["mean_abs_diff"] > 3, str(d))
    # كليب b داخل النهائي المنحني مقابل التحكم: موضعه اختلف بسبب
    # speed a، لكن محتواه عند منتصفه يجب ألا يتغير إلا ترميزًا
    t_b_curved = plan["clips"][1]["timeline_start"] + 1.5
    t_b_plain = 3.0 + 1.5
    d = pc.compare_region(out_curved, t_b_curved, out_plain, t_b_plain,
                          region=(0, 0, 360, 500))
    DATA["clip_b_final_curved_vs_control"] = d
    check("بكسل: كليب آخر لم يتغير بمنحنيات جيرانه (فرق ترميز فقط)",
          d["mean_abs_diff"] < 2.0, str(d))
    # منطقة الكابشن الثابتة أثناء كليب منحنى a وأثناء c
    for label, t_c, t_p in [("a", 1.8, 1.8),
                            ("c", plan["clips"][2]["timeline_start"] + 2.0,
                             6.0 + 2.0)]:
        region = (0, 500, 360, 585)
        d = pc.compare_region(out_curved, t_c, out_plain, t_p,
                              region=region)
        s_c = pc.bright_mask_stats(out_curved, t_c, region)
        s_p = pc.bright_mask_stats(out_plain, t_p, region)
        shift = [abs(s_c["centroid"][i] - s_p["centroid"][i])
                 for i in (0, 1)]
        DATA[f"caption_region_{label}"] = {
            "diff": d, "centroid_shift_px": shift,
            "bbox_curved": s_c["bbox"], "bbox_control": s_p["bbox"]}
        check(f"بكسل: منطقة كابشن ثابتة لم تتحرك أثناء كليب {label}",
              d["mean_abs_diff"] < 1.0 and max(shift) <= 0.5
              and s_c["bbox"] == s_p["bbox"],
              f"mean={d['mean_abs_diff']} shift={shift} "
              f"bbox={s_c['bbox']} مقابل {s_p['bbox']}")
    # CLI plan/render smoke
    spec = {"clips": clips_curved, "width": 360, "height": 640,
            "fps": 24, "caption": {"png": cap}, "intermediate_crf": 12}
    spec_path = os.path.join(HERE, "مواصفة-مثال.json")
    with open(spec_path, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
    r = run([sys.executable, os.path.join(FINAL, "غراف-لكل-كليب.py"),
             "plan", spec_path])
    check("CLI: plan يعمل ويطبع خطة JSON",
          json.loads(r.stdout)["total_duration"] == plan["total_duration"])


# ------------------------------------------------- Q2 على الكامل
def quality(path):
    r = subprocess.run(
        [sys.executable, os.path.join(FINAL, "برنامج.py"), "جودة", path,
         "--dark-horror", "--caption-mode", "sparse",
         "--expected-caption-ratio", "0.16"],
        capture_output=True, text=True)
    rep = json.loads(r.stdout)
    g = next(x for x in rep["gates"] if x["id"] == "Q2")
    dark = rep["improvements"]["dark_analysis"]
    return {"exit": r.returncode, "q2_pass": g["pass"],
            "q2_score": g["score"],
            "scene_edge_change": dark["scene_edge_change_adaptive"],
            "scene_dist": dark["scene_edge_change_dist"],
            "verdict": dark["verdict"], "passed": rep["passed"],
            "failed": rep["failed"]}


def q2_full_tests():
    info = pc._render_mod().probe(MASTER)
    dur = info["video_duration"]
    clips = pc.segmented_push_clips(MASTER, dur, segments=8,
                                    scale_from=1.0, scale_to=1.10)
    out = os.path.join(HERE, "نهائي-Q2-كامل-دفع-مقسّم.mp4")
    t0 = time.time()
    rep = pc.render_per_clip(
        clips, out, os.path.join(HERE, "وسائط-Q2"),
        width=720, height=1280, fps=24, caption={"ass": ASS},
        intermediate_crf=12, crf=18, preset="veryfast",
        final_preset="fast")
    DATA["q2_render_seconds"] = round(time.time() - t0, 1)
    DATA["q2_output_probe"] = rep["output_probe"]
    check("Q2 كامل: دفع مقسّم 8 كليبات 1.00←1.10 على كامل المدة "
          "ثم كابشن ASS ثابت فوقه",
          abs(rep["output_probe"]["duration"] - dur) < 0.2,
          f"مدة {rep['output_probe']['duration']:.3f} مقابل {dur:.3f}، "
          f"رندر {DATA['q2_render_seconds']}ث")

    # تحكم كابشن: نفس ASS على قاعدة بلا دفع (أول 6ث) — موضع الكابشن
    excerpt = os.path.join(HERE, "تحكم-قاعدة-بلا-دفع-6ث.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", MASTER, "-t", "6",
         "-c:v", "libx264", "-crf", "12", "-preset", "veryfast",
         "-c:a", "copy", excerpt])
    control = os.path.join(HERE, "تحكم-كابشن-بلا-دفع-6ث.mp4")
    pc.compose_caption(excerpt, {"ass": ASS}, control,
                       workdir=os.path.join(HERE, "وسائط-Q2"),
                       crf=12, preset="veryfast")
    region = (0, 880, 720, 1150)  # منطقة كابشن ASS (MarginV=205)
    s_after = pc.bright_mask_stats(out, 4.2, region)
    s_ctrl = pc.bright_mask_stats(control, 4.2, region)
    s_before = pc.bright_mask_stats(BEFORE_FULL, 4.2, region)
    shift = [abs(s_after["centroid"][i] - s_ctrl["centroid"][i])
             for i in (0, 1)]
    # IoU قناع ساطع كابشن بعد/تحكم
    def mask(path, t):
        fr = pc.extract_frame_rgb(path, t).astype(np.float32)
        return fr[region[1]:region[3], region[0]:region[2]].max(axis=2) >= 180
    ma, mc = mask(out, 4.2), mask(control, 4.2)
    iou = float((ma & mc).sum() / max(1, (ma | mc).sum()))
    DATA["q2_caption"] = {"after": s_after, "control_no_push": s_ctrl,
                          "before_full_burned": s_before,
                          "centroid_shift_px": shift,
                          "mask_iou": round(iou, 4)}
    check("Q2 كامل: كابشن لم يتحرك بالدفع (مركز/صندوق/IoU مقابل تحكم)",
          max(shift) <= 1.0 and iou >= 0.85
          and s_after["bbox"] == s_ctrl["bbox"],
          f"shift={shift} IoU={iou:.3f} bbox={s_after['bbox']} "
          f"مقابل {s_ctrl['bbox']} (قبل محروق {s_before['bbox']})")
    # المشهد نفسه تغيّر بالدفع عند زمن متأخر بلا كابشن
    d = pc.compare_region(out, 75.0, BEFORE_FULL, 75.0,
                          region=(0, 0, 720, 800))
    DATA["q2_scene_late_diff"] = d
    check("Q2 كامل: مشهد متأخر (75ث) تغيّر بالدفع فعلًا",
          d["mean_abs_diff"] > 0.5, str(d))

    for label, path, want in [
            ("قبل كامل (نهائي-التدريب)", BEFORE_FULL, False),
            ("بعد دفع مقسّم كامل", out, True),
            ("جرافيك ميت مقصود", DEAD, False),
            ("سواد حقيقي مقصود", BLACK, False)]:
        q = quality(path)
        DATA[f"quality_{label}"] = q
        check(f"جودة: Q2 {'تنجح' if want else 'تفشل'} — {label}",
              q["q2_pass"] == want,
              f"score={q['q2_score']} scene_edge="
              f"{q['scene_edge_change']} verdict={q['verdict']} "
              f"failed={q['failed']}")
    after = DATA["quality_بعد دفع مقسّم كامل"]
    before = DATA["quality_قبل كامل (نهائي-التدريب)"]
    check("جودة: تغيّر حواف المشهد ارتفع >=5x على الكامل",
          after["scene_edge_change"] >= 5 * before["scene_edge_change"],
          f"{before['scene_edge_change']} -> "
          f"{after['scene_edge_change']}")


def main():
    synthetic_tests()
    q2_full_tests()
    summary = f"المجموع: {PASS} ناجح، {FAIL} فاشل"
    print(summary)
    with open(os.path.join(HERE, "تقرير-غراف-كليب-Q2.txt"), "w",
              encoding="utf-8") as f:
        f.write("مسار أ — غراف لكل كليب + Q2 كامل\n" + "=" * 50 + "\n"
                + "\n".join(LINES) + "\n" + summary + "\n\n"
                + json.dumps(DATA, ensure_ascii=False, indent=1))
    with open(os.path.join(HERE, "تقرير-غراف-كليب-Q2.json"), "w",
              encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "lines": LINES,
                   "data": DATA}, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
