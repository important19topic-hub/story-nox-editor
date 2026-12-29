#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات رندر-غراف-وسرعة: قياس بكسلات/مدة فعلي لا ادعاء.

عينة مركبة: إطار أبيض كامل + نغمة (للتحويلات)، وأربعة ألوان
ثانية-لكل-لون + نغمة (للسرعة: لون الفريم يكشف زمن المصدر).
المخرجات في عينة/رندر-غراف-وسرعة/ مع نتائج JSON."""
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "عينة", "رندر-غراف-وسرعة")
os.makedirs(OUT, exist_ok=True)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


GR = load("graph_render", os.path.join(HERE, "رندر-غراف-وسرعة.py"))
GM = load("graph_model_t", os.path.join(HERE, "سحب-قص-وغراف.py"))
RESULTS = []


def check(name, ok, detail):
    RESULTS.append({"name": name, "ok": bool(ok), "detail": detail})
    print(("PASS" if ok else "FAIL"), name, "|", detail)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} فشل: {p.stderr[-800:]}")
    return p


def frame_stats(path, t):
    png = os.path.join(OUT, "_frame.png")
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", path,
         "-frames:v", "1", png])
    from PIL import Image
    import numpy as np
    a = np.asarray(Image.open(png).convert("RGB")).astype(float)
    gray = a.mean(axis=2)
    ys, xs = np.where(gray > 12)
    if len(xs) == 0:
        return {"empty": True, "mean_rgb": a.reshape(-1, 3).mean(0).tolist()}
    inner = gray[ys.min() + 4:ys.max() - 3, xs.min() + 4:xs.max() - 3]
    return {
        "bbox_w": int(xs.max() - xs.min() + 1),
        "bbox_h": int(ys.max() - ys.min() + 1),
        "center_x": float((xs.min() + xs.max()) / 2),
        "center_y": float((ys.min() + ys.max()) / 2),
        "inner_mean": float(inner.mean()) if inner.size else 0.0,
        "mean_rgb": a.reshape(-1, 3).mean(0).tolist(),
    }


def curve(prop, pts):
    return {"property": prop,
            "points": [{"t": t, "value": v, "interp": "linear"}
                       for t, v in pts]}


# ------------------------------------------------------------ العينات
white = os.path.join(OUT, "مصدر-أبيض.mp4")
run(["ffmpeg", "-v", "error", "-y",
     "-f", "lavfi", "-i", "color=c=white:s=320x240:r=24:d=3",
     "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:d=3",
     "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
     "-c:a", "aac", white])

colors = os.path.join(OUT, "مصدر-ألوان.mp4")
parts = []
for i, c in enumerate(["red", "lime", "blue", "yellow"]):
    parts.append(f"color=c={c}:s=320x240:r=24:d=1[v{i}]")
run(["ffmpeg", "-v", "error", "-y",
     "-f", "lavfi", "-i", "sine=frequency=330:sample_rate=48000:d=4",
     "-filter_complex",
     ";".join(parts) + ";[v0][v1][v2][v3]concat=n=4:v=1:a=0[v]",
     "-map", "[v]", "-map", "0:a", "-c:v", "libx264",
     "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", colors])

# ------------------------------------------- أ) scale/opacity/x/y مقاسة
curves_a = {
    "scale": curve("scale", [(0, 0.5), (3, 0.9)]),
    "opacity": curve("opacity", [(0, 0.3), (3, 0.9)]),
    "x": curve("x", [(0, -25), (3, 25)]),
    "y": curve("y", [(0, 15), (3, -15)]),
}
out_a = os.path.join(OUT, "ناتج-تحويلات.mp4")
rep_a = GR.render_clip_graph(white, out_a, curves_a)
check("أ1 مدة التحويلات 3ث", abs(rep_a["output"]["duration"] - 3) < 0.12,
      f"duration={rep_a['output']['duration']:.3f} "
      f"knots={rep_a['knots']} approx_err={rep_a['approx_max_error']}")
for t in (0.25, 1.5, 2.75):
    s = GM.evaluate_curve(curves_a["scale"], t)
    op = GM.evaluate_curve(curves_a["opacity"], t)
    dx = GM.evaluate_curve(curves_a["x"], t)
    dy = GM.evaluate_curve(curves_a["y"], t)
    st = frame_stats(out_a, t)
    exp_w, exp_cx, exp_cy = 320 * s, 160 + dx, 120 + dy
    exp_inner = 255 * op
    ok = (abs(st["bbox_w"] - exp_w) <= 7
          and abs(st["center_x"] - exp_cx) <= 7
          and abs(st["center_y"] - exp_cy) <= 7
          and abs(st["inner_mean"] - exp_inner) <= 16)
    check(f"أ2 بكسلات t={t}", ok,
          f"w {st['bbox_w']}≈{exp_w:.0f} cx {st['center_x']:.0f}≈"
          f"{exp_cx:.0f} cy {st['center_y']:.0f}≈{exp_cy:.0f} "
          f"inner {st['inner_mean']:.0f}≈{exp_inner:.0f} "
          f"(scale={s:.3f} opacity={op:.3f} x={dx:.0f} y={dy:.0f})")

# بيزير (لا خطي فقط): scale ease_in_out من نموذج الغراف
curves_bez = {"scale": GM.ease_curve("scale", 0, 3, 0.6, 1.0,
                                     "ease_in_out")}
out_bez = os.path.join(OUT, "ناتج-بيزير.mp4")
GR.render_clip_graph(white, out_bez, curves_bez)
for t in (0.75, 2.25):
    s = GM.evaluate_curve(curves_bez["scale"], t)
    st = frame_stats(out_bez, t)
    check(f"أ3 بيزير scale t={t}", abs(st["bbox_w"] - 320 * s) <= 7,
          f"w {st['bbox_w']}≈{320 * s:.0f} (scale={s:.3f})")

# ------------------------------------------------------- ب) speed فعلي
# speed خطي 1@0 -> 3@2: F(t)=t+t²/2، F(2)=4=مدة المصدر => ناتج 2ث
curves_b = {"speed": curve("speed", [(0, 1.0), (2, 3.0)])}
plan_b = GR.plan_graph_render(curves_b, 4.0)
check("ب1 خطة سرعة: تكامل/مدة",
      abs(plan_b["output_duration"] - 2.0) < 0.01
      and abs(plan_b["speed_integral"] - 4.0) < 0.01,
      f"out={plan_b['output_duration']} integral="
      f"{plan_b['speed_integral']} consumed={plan_b['source_consumed']}")
out_b = os.path.join(OUT, "ناتج-سرعة.mp4")
rep_b = GR.render_clip_graph(colors, out_b, curves_b)
check("ب2 مدة ناتج السرعة = حل التكامل 2ث",
      abs(rep_b["output"]["duration"] - 2.0) <= 0.12,
      f"duration={rep_b['output']['duration']:.3f} "
      f"video={rep_b['output']['video_duration']:.3f} "
      f"audio={rep_b['output']['audio_duration']:.3f} "
      f"inv_err={rep_b['speed_inverse_max_error_seconds']}ث "
      f"sync_dev={rep_b['audio']['max_sync_deviation_ms']}ms "
      f"chunks={rep_b['audio']['chunks']}")
check("ب3 تزامن صوت/فيديو الناتج",
      abs(rep_b["output"]["video_duration"]
          - rep_b["output"]["audio_duration"]) <= 0.15,
      f"فرق={abs(rep_b['output']['video_duration'] - rep_b['output']['audio_duration']):.3f}ث")
# لون الفريم يكشف زمن المصدر F(t)=t+t²/2
expect_color = [(0.5, "red", 0), (1.0, "lime", 1),
                (1.5, "blue", 2), (1.9, "yellow", None)]
for t, name, ch in expect_color:
    st = frame_stats(out_b, t)
    r, gg, b = st["mean_rgb"]
    if name == "red":
        ok = r > 150 and gg < 90 and b < 90
    elif name == "lime":
        ok = gg > 150 and r < 90 and b < 90
    elif name == "blue":
        ok = b > 150 and r < 90 and gg < 90
    else:
        ok = r > 150 and gg > 150 and b < 90
    src_t = t + t * t / 2
    check(f"ب4 لون مصدر عند t={t} (مصدر {src_t:.2f}ث={name})", ok,
          f"mean_rgb={[round(v) for v in st['mean_rgb']]}")

# سرعة ثابتة 2x بمدة صريحة + مصدر لا يكفي (خطأ/تجميد)
try:
    GR.plan_graph_render({"speed": curve("speed", [(0, 2), (3, 2)])},
                         4.0, duration=3.0)
    check("ب5 مصدر لا يكفي = خطأ صريح", False, "لم يُرفع خطأ")
except ValueError as e:
    check("ب5 مصدر لا يكفي = خطأ صريح", True, str(e)[:110])
plan_frz = GR.plan_graph_render(
    {"speed": curve("speed", [(0, 2), (3, 2)])}, 4.0, duration=3.0,
    on_short="freeze")
check("ب6 freeze معلن", abs(plan_frz["freeze_seconds"] - 2.0) < 0.01,
      f"freeze={plan_frz['freeze_seconds']} warnings="
      f"{plan_frz['warnings']}")

# --------------------------------------------- ج) تطبيق على نهائي + no-op
project = {
    "house_spec": {"graph_curves": {
        "clip1": {"scale": curve("scale", [(0, 0.5), (2, 0.5)]),
                  "opacity": curve("opacity", [(0, 0.5), (2, 0.5)])}}},
    "timeline": {"tracks": [{"id": "v1", "clips": [
        {"id": "clip1", "timeline_start": 1.0, "length": 2.0}]}]},
}
final_in = os.path.join(OUT, "نهائي-قبل.mp4")
run(["ffmpeg", "-v", "error", "-y",
     "-f", "lavfi", "-i", "color=c=white:s=320x240:r=24:d=4",
     "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:d=4",
     "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
     "-c:a", "aac", final_in])
final_out = os.path.join(OUT, "نهائي-بعد-غراف.mp4")
rep_c = GR.apply_graph_curves_to_final(final_in, project, final_out)
st_before = frame_stats(final_out, 0.5)
st_in = frame_stats(final_out, 2.0)
st_after = frame_stats(final_out, 3.5)
check("ج1 نافذة النهائي: خارجها كامل وداخلها نصف حجم/شفافية",
      rep_c["applied"] and st_before["bbox_w"] >= 315
      and abs(st_in["bbox_w"] - 160) <= 7
      and abs(st_in["inner_mean"] - 127.5) <= 16
      and st_after["bbox_w"] >= 315,
      f"before_w={st_before['bbox_w']} in_w={st_in['bbox_w']} "
      f"in_inner={st_in['inner_mean']:.0f} after_w={st_after['bbox_w']} "
      f"shift={rep_c['duration_shift_seconds']} "
      f"dur={rep_c['output']['duration']:.3f}")

noop_out = os.path.join(OUT, "نهائي-بلا-منحنيات.mp4")
if os.path.exists(noop_out):
    os.remove(noop_out)
rep_noop = GR.apply_graph_curves_to_final(
    final_in, {"house_spec": {}, "timeline": {"tracks": []}}, noop_out)
check("ج2 بلا منحنيات no-op بلا ملف",
      not rep_noop["applied"] and not os.path.exists(noop_out),
      f"applied={rep_noop['applied']} reason={rep_noop['reason']}")

# ------------------------------------------------------------ د) CLI
curves_json = os.path.join(OUT, "منحنيات.json")
with open(curves_json, "w", encoding="utf-8") as f:
    json.dump(curves_b, f, ensure_ascii=False)
p = run([sys.executable, os.path.join(HERE, "رندر-غراف-وسرعة.py"),
         "plan", "--curves", curves_json, "--source-duration", "4"])
cli_plan = json.loads(p.stdout)
check("د1 CLI plan", abs(cli_plan["output_duration"] - 2.0) < 0.01,
      f"out={cli_plan['output_duration']} "
      f"integral={cli_plan['speed_integral']}")
cli_out = os.path.join(OUT, "ناتج-cli.mp4")
p = run([sys.executable, os.path.join(HERE, "رندر-غراف-وسرعة.py"),
         "render", colors, cli_out, "--curves", curves_json])
cli_rep = json.loads(p.stdout)
check("د2 CLI render", cli_rep["ok"]
      and abs(cli_rep["output"]["duration"] - 2.0) <= 0.12,
      f"duration={cli_rep['output']['duration']:.3f}")

# أخطاء صريحة
for name, fn in [
        ("هـ1 خاصية مجهولة", lambda: GR.normalize_curves(
            {"zoom": curve("scale", [(0, 1), (1, 1)])})),
        ("هـ2 opacity خارج النطاق", lambda: GR.normalize_curves(
            {"opacity": curve("opacity", [(0, 1.5), (1, 1)])}))]:
    try:
        fn()
        check(name, False, "لم يُرفع خطأ")
    except ValueError as e:
        check(name, True, str(e)[:90])

passed = sum(1 for r in RESULTS if r["ok"])
summary = {"passed": passed, "total": len(RESULTS), "results": RESULTS,
           "reports": {"transform": {k: rep_a[k] for k in (
               "knots", "approx_max_error", "pad", "duration_error_seconds")},
               "speed": {k: rep_b[k] for k in (
                   "output_duration", "speed_integral",
                   "speed_inverse_knots",
                   "speed_inverse_max_error_seconds", "audio")}}}
with open(os.path.join(OUT, "نتائج-الاختبارات.json"), "w",
          encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)
print(f"\n{passed}/{len(RESULTS)} ناجح — التفاصيل في "
      f"عينة/رندر-غراف-وسرعة/نتائج-الاختبارات.json")
sys.exit(0 if passed == len(RESULTS) else 1)
