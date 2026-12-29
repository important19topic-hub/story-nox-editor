#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Q1 banding + Q2 SVG/supersample + Q7 بوابة دمج (مسار ج)."""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"✓ {name} {detail}")
    else:
        failed += 1
        print(f"✗ {name} {detail}")


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


q7 = load("q7gate", "بوابة-دمج-جودة-Q7.py")
q1 = load("q1band", "فحص-باندينج-Q1.py")
q2 = load("q2gfx", "رندر-جرافيك-Q2.py")

# ---------- Q7 ----------
good = {
    "change": "فحص banding Q1",
    "own_test": {"passed": 10, "total": 10},
    "full_regression": {"passed": 19, "total": 19},
    "changelog": {"date": "2026-12-20", "what": "وحدة فحص", "why": "فجوة تدقيق",
                  "before": 0, "after": 1},
    "proof": {"ref": "اختبارات-باندينج-وجرافيك-ودمج-Q1-Q2-Q7.py",
              "sha256": hashlib.sha256(open(
                  os.path.join(HERE, "اختبارات-باندينج-وجرافيك-ودمج-Q1-Q2-Q7.py"),
                  "rb").read()).hexdigest()},
    "benchmark_before": {"clip_id": "clip-A", "metrics": {
        "psnr": {"value": 38.0, "direction": "higher"},
        "lufs_err": {"value": 1.2, "direction": "lower", "tolerance": 0.1}}},
    "benchmark_after": {"clip_id": "clip-A", "metrics": {
        "psnr": {"value": 41.0, "direction": "higher"},
        "lufs_err": {"value": 1.25, "direction": "lower", "tolerance": 0.1}}},
    "integration_plan": {"export": {"width": 1280, "height": 720},
                         "graphics": [{"name": "caption", "x": 0.1, "y": 0.8,
                                       "w": 0.8, "h": 0.12,
                                       "source_width": 3840}],
                         "zoom": [{"scale": 1.0, "reason": "تثبيت"}],
                         "require_loudness_report": True,
                         "loudness_report": {"lufs": -16.0}},
}
r = q7.merge_gate(good)
check("Q7 حزمة كاملة تُسمح", r["ok"] and r["merge_allowed"] and not r["applied"], str(r["blockers"]))
check("Q7 benchmark تحسّن+محايد ضمن تسامح",
      [x["verdict"] for x in r["benchmark"]["rows"]] == ["neutral", "improved"]
      or set(x["verdict"] for x in r["benchmark"]["rows"]) == {"neutral", "improved"})

bad = json.loads(json.dumps(good)); bad["benchmark_after"]["clip_id"] = "clip-B"
check("Q7 كليب مختلف محجوب", not q7.merge_gate(bad)["ok"])
bad = json.loads(json.dumps(good)); bad["benchmark_after"]["metrics"]["psnr"]["value"] = 30
r = q7.merge_gate(bad)
check("Q7 تراجع PSNR محجوب", not r["ok"] and any("تراجع" in b for b in r["blockers"]))
bad = json.loads(json.dumps(good)); del bad["proof"]
check("Q7 بلا برهان محجوب", not q7.merge_gate(bad)["ok"])
bad = json.loads(json.dumps(good)); bad["full_regression"] = {"passed": 18, "total": 19}
check("Q7 regression ناقص محجوب", not q7.merge_gate(bad)["ok"])
bad = json.loads(json.dumps(good)); bad["changelog"]["before"] = "تحسّن"
check("Q7 changelog بلا رقم محجوب", not q7.merge_gate(bad)["ok"])
bad = json.loads(json.dumps(good)); bad["publish"] = True
check("Q7 مفتاح نشر محظور", not q7.merge_gate(bad)["ok"])

conf = q7.integration_conflicts({
    "export": {"width": 1920},
    "graphics": [{"name": "title", "x": 0.01, "y": 0.4, "w": 0.5, "h": 0.1,
                  "source_width": 640}],
    "zoom": [{"scale": 2.0, "center_x": 0.5, "center_y": 0.5}],
    "motion": [{"name": "in", "easing": "linear"}],
    "transitions": [{"name": "dissolve", "duration_s": 3, "clip_duration_s": 2}],
    "require_loudness_report": True})
rules = {c["rule"] for c in conf}
check("Q7 تعارضات Q1-Q6 مكشوفة", {"Q2-safe-area", "Q6-zoom×Q2-safe-area",
      "Q1-export×Q2-graphic-upscale", "Q6-zoom-reason", "Q4-linear",
      "Q5-transition", "Q3-loudness-report"} <= rules, str(sorted(rules)))
check("Q7 handle_request حالة", q7.handle_request(good)["status"] == 200
      and q7.handle_request({})["status"] == 400)
# عيوب أُصلحت: برهان محلي ببصمة مزيفة/تاريخ مستحيل/كسور/اتجاه متعارض
bad = json.loads(json.dumps(good)); bad["proof"]["sha256"] = "a" * 64
check("Q7 بصمة برهان محلي مزيفة محجوبة", not q7.merge_gate(bad)["ok"])
bad = json.loads(json.dumps(good)); bad["changelog"]["date"] = "2026-99-99"
check("Q7 تاريخ مستحيل محجوب", not q7.merge_gate(bad)["ok"])
bad = json.loads(json.dumps(good)); bad["own_test"] = {"passed": 10.5, "total": 10.5}
check("Q7 عدّادات كسرية محجوبة", not q7.merge_gate(bad)["ok"])
bad = json.loads(json.dumps(good))
bad["benchmark_before"]["metrics"]["psnr"]["direction"] = "lower"
check("Q7 direction متعارض محجوب", not q7.merge_gate(bad)["ok"])
bad = json.loads(json.dumps(good))
bad["benchmark_before"] = {"clip_sha256": "b" * 64,
                           "metrics": bad["benchmark_before"]["metrics"]}
check("Q7 خلط هوية sha/id محجوب", not q7.merge_gate(bad)["ok"])
conf = q7.integration_conflicts({
    "graphics": [{"name": "g"}], "zoom": [{"scale": -2, "reason": "x"}],
    "motion": [{"easing": "Linear"}],
    "transitions": [{"duration_s": -1, "clip_duration_s": 2}]})
rules = {c["rule"] for c in conf}
check("Q7 خطة مشوّهة مكشوفة لا صامتة",
      {"Q2-geometry", "Q6-zoom-geometry", "Q4-linear", "Q5-transition"} <= rules,
      str(sorted(rules)))

# ---------- Q1 banding ----------
w, h = 512, 128
smooth = np.tile(np.linspace(20, 220, w), (h, 1))
smooth_rgb = np.stack([smooth] * 3, axis=-1)
banded = np.round(smooth / 16) * 16
banded_rgb = np.stack([banded] * 3, axis=-1)
rng = np.random.default_rng(7)
dithered = np.clip(banded + rng.normal(0, 6, banded.shape), 0, 255)
dithered_rgb = np.stack([dithered] * 3, axis=-1)
flat_rgb = np.full((h, w, 3), 90.0)

a_smooth, a_banded = q1.analyze_array(smooth_rgb), q1.analyze_array(banded_rgb)
check("Q1 تدرج أملس نظيف", a_smooth["verdict"] == "clean", str(a_smooth["axes"]["columns"]))
check("Q1 تدرج مكمّم banding", a_banded["banded"], str(a_banded["axes"]["columns"]))
check("Q1 dither يكسر الهضاب", not q1.analyze_array(dithered_rgb)["banded"])
check("Q1 سطح مستوٍ not_applicable",
      q1.analyze_array(flat_rgb)["verdict"] == "not_applicable")
cmp_same = q1.compare_arrays(smooth_rgb, smooth_rgb.copy())
check("Q1 مقارنة مطابقة PSNR inf", cmp_same["ok"] and cmp_same["psnr_db"] == "inf")
cmp_deg = q1.compare_arrays(smooth_rgb, banded_rgb)
check("Q1 banding ظهر بالتصدير + إصلاح مقترح غير مطبق",
      not cmp_deg["ok"] and cmp_deg["proposed_fixes"]
      and all(not f["applied"] for f in cmp_deg["proposed_fixes"]),
      f"psnr={cmp_deg['psnr_db']}")
up = np.zeros((256, 1024, 3))
check("Q1 upscale محجوب بالنتائج",
      any("upscale" in f for f in q1.compare_arrays(smooth_rgb, up)["findings"]))
with tempfile.TemporaryDirectory() as td:
    sp, ep = os.path.join(td, "s.png"), os.path.join(td, "e.png")
    Image.fromarray(smooth_rgb.astype("uint8")).save(sp)
    Image.fromarray(banded_rgb.astype("uint8")).save(ep)
    check("Q1 handle_request ملفات", q1.handle_request(
        {"export_path": ep, "source_path": sp})["status"] == 400)
    check("Q1 handle_request مفقود منظم", q1.handle_request(
        {"export_path": os.path.join(td, "no.png")})["status"] == 400)
    check("Q1 مفتاح محظور", q1.handle_request(
        {"export_path": ep, "publish": True})["status"] == 400)
    cli = subprocess.run([sys.executable, os.path.join(HERE, "فحص-باندينج-Q1.py"),
                          ep, "--source", sp], capture_output=True, text=True)
    check("Q1 CLI يخرج 1 عند banding", cli.returncode == 1
          and json.loads(cli.stdout)["export_banding"]["banded"])
    _cal = q1.calibrate_thresholds()
    check("Q1 معايرة تدرجات معلومة: عتبات حالية F1=1 بلا FP/FN",
          _cal["ok"] and _cal["current_thresholds"]["f1"] == 1.0
          and _cal["current_thresholds"]["fp"] == 0
          and _cal["current_thresholds"]["fn"] == 0
          and _cal["grey_zone_levels"] == [64]
          and _cal["applied"] is False, str(_cal)[:300])
    check("Q1 معايرة: المقترح يساوي الحالي ولا يُفرض",
          _cal["proposed_thresholds"]["plateau_mean_min_px"] == 8
          and _cal["proposed_thresholds"]["step_mean_min"] == 4
          and "لا تُفرض" in _cal["limit"])
    _calc = subprocess.run([sys.executable,
                            os.path.join(HERE, "فحص-باندينج-Q1.py"),
                            "--calibrate"], capture_output=True, text=True)
    check("Q1 CLI --calibrate يخرج 0 بتقرير معايرة",
          _calc.returncode == 0
          and json.loads(_calc.stdout)["ok"] is True)

try:
    q1.analyze_array(np.full((128, 512, 3), np.nan)); nan_ok = False
except ValueError:
    nan_ok = True
check("Q1 NaN مرفوض لا clean", nan_ok)
check("Q1 قناة واحدة تُقاس",
      q1.analyze_array(banded[:, :, None])["banded"])

# ---------- Q2 graphics ----------
spec = {"width": 1280, "height": 720, "scale": 3, "text": "لا تفتح الباب"}
res = q2.render_supersampled(spec)
check("Q2 رندر بمقاس الهدف من 3x", res["ok"] and res["image"].size == (1280, 720)
      and res["rendered_at"] == [3840, 2160])
check("Q2 حواف supersample أنعم من 1x",
      res["edge_supersampled"]["soft_fraction"] > res["edge_1x"]["soft_fraction"],
      f"{res['edge_supersampled']} vs {res['edge_1x']}")
check("Q2 SVG من التوكنات", "<svg" in res["svg"] and 'direction="rtl"' in res["svg"]
      and q2.load_tokens()["colors"]["caption_text"] in res["svg"])
check("Q2 scale خارج 2-4 مرفوض",
      not q2.render_supersampled({**spec, "scale": 1})["ok"]
      and not q2.render_supersampled({**spec, "scale": 8})["ok"])
check("Q2 upscale مصدر صغير مرفوض",
      not q2.render_supersampled({**spec, "source_width": 640})["ok"])
check("Q2 لون خارج التوكنات مرفوض",
      not q2.render_supersampled({**spec, "text_color": "#123456"})["ok"])
lay = res["layout"]
check("Q2 صندوق داخل المنطقة الآمنة",
      lay["box"][0] >= lay["safe"][0] and lay["box"][2] <= lay["safe"][2]
      and lay["box"][3] <= lay["safe"][3], str(lay))
check("Q2 handle_request بلا صورة خام", q2.handle_request(spec)["status"] == 200
      and "image" not in q2.handle_request(spec))
check("Q2 مفتاح محظور", q2.handle_request({**spec, "paid": True})["status"] == 400)
with tempfile.TemporaryDirectory() as td:
    png, svg = os.path.join(td, "g.png"), os.path.join(td, "g.svg")
    cli = subprocess.run([sys.executable, os.path.join(HERE, "رندر-جرافيك-Q2.py"),
                          json.dumps(spec, ensure_ascii=False),
                          "--out-png", png, "--out-svg", svg],
                         capture_output=True, text=True)
    ok = cli.returncode == 0 and os.path.isfile(png) and os.path.isfile(svg)
    if ok:
        with Image.open(png) as im:
            ok = im.size == (1280, 720)
    check("Q2 CLI يكتب PNG/SVG صريحين", ok, cli.stderr[-200:])

check("Q2 scale عشري/font نصي مرفوضان بلا انهيار",
      q2.handle_request({**spec, "scale": 3.0})["status"] == 400
      and q2.handle_request({**spec, "font_size": "abc"})["status"] == 400
      and q2.handle_request({**spec, "font_size": -5})["status"] == 400)
check("Q2 upscale بنوع غير صحيح لا يتجاوز",
      not q2.render_supersampled({**spec, "source_width": 640.0})["ok"]
      and not q2.render_supersampled({**spec, "source_width": "640"})["ok"])
long_spec = {**spec, "text":
             "عنوان طويل جدًا يصف حدثًا مرعبًا في منتصف الليل داخل البيت المهجور"}
r_long = q2.render_supersampled(long_spec)
check("Q2 نص طويل يُصغّر ليتسع آمنًا",
      r_long["ok"] and r_long["spec"]["font_size"] < 44
      and r_long["spec"]["font_size_requested"] == 44,
      str(r_long["spec"]["font_size"]))
check("Q2 نص مستحيل الاتساع مرفوض لا مقصوص",
      not q2.render_supersampled({**spec, "text": "طويل " * 200})["ok"])

# ---------- Q2 burn-in: خطة ترميز واحد + برهان بكسل فعلي ----------
burn_spec = {"text": "عنوان القصة", "width": 320, "height": 180,
             "scale": 2, "font_size": 24, "start_s": 0.5, "end_s": 1.5}
plan = q2.burn_in_plan(burn_spec, 320, 180)
print("Q2-BURNIN-PLAN:", json.dumps(
    {k: plan.get(k) for k in ("ok", "filter", "single_pass", "burn_in")},
    ensure_ascii=False))
check("Q2 burn-in خطة filtergraph بتوقيت معلن لترميز واحد",
      plan["ok"] and plan["single_pass"] and plan["burn_in"] is False
      and "overlay=0:0" in plan["filter"]
      and "enable='between(t,0.500,1.500)'" in plan["filter"]
      and plan["overlay_input_args"] == ["-loop", "1"])
check("Q2 burn-in بلا توقيت أو مقاس مخالف مرفوض بلا scale صامت",
      not q2.burn_in_plan({k: v for k, v in burn_spec.items()
                           if k not in ("start_s", "end_s")}, 320, 180)["ok"]
      and not q2.burn_in_plan({**burn_spec, "width": 640}, 320, 180)["ok"])
check("Q2 burn-in توقيت نصف/NaN/bool/معكوس مرفوض",
      not q2.burn_in_plan({**burn_spec, "end_s": None}, 320, 180)["ok"]
      and not q2.burn_in_plan({**burn_spec, "start_s": float("nan")},
                              320, 180)["ok"]
      and not q2.burn_in_plan({**burn_spec, "start_s": True}, 320, 180)["ok"]
      and not q2.burn_in_plan({**burn_spec, "start_s": 1.5, "end_s": 0.5},
                              320, 180)["ok"])
with tempfile.TemporaryDirectory() as td:
    src_v = os.path.join(td, "مصدر.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-f", "lavfi", "-i",
                    "color=c=0x204060:s=320x180:r=10:d=2",
                    "-f", "lavfi", "-i", "sine=frequency=440:d=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "10",
                    "-c:a", "aac", "-shortest", src_v], check=True)
    out_v = os.path.join(td, "محروق.mp4")
    r = q2.burn_in_video(src_v, burn_spec, out_v)
    print("Q2-BURNIN:", json.dumps(
        {k: r.get(k) for k in ("ok", "burn_in", "standalone_reencode",
                               "measured")}, ensure_ascii=False))

    def _frame_mean(video, t, box):
        png = os.path.join(td, f"f{t}.png")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y",
                        "-ss", str(t), "-i", video, "-frames:v", "1", png],
                       check=True)
        with Image.open(png) as im:
            a = np.asarray(im.convert("RGB"), dtype=float)
        x0, y0, x1, y1 = box
        return a[y0:y1, x0:x1].mean(axis=(0, 1))

    inside = (30, 130, 70, 160)   # داخل صندوق الجرافيك بعيدًا عن النص
    src_mean = _frame_mean(src_v, 1.0, inside)
    before = _frame_mean(out_v, 0.25, inside)
    during = _frame_mean(out_v, 1.0, inside)
    after = _frame_mean(out_v, 1.75, inside)
    print("Q2-BURNIN-PIXELS:", json.dumps(
        {"src": [round(float(v), 2) for v in src_mean],
         "before": [round(float(v), 2) for v in before],
         "during": [round(float(v), 2) for v in during],
         "after": [round(float(v), 2) for v in after]}))
    check("Q2 burn-in فعلي: مقاس/مدة/صوت محفوظة وإعلان إعادة ترميز مستقلة",
          r["ok"] and r["burn_in"] and r["standalone_reencode"]
          and (r["measured"]["width"], r["measured"]["height"]) == (320, 180)
          and r["measured"]["has_audio"]
          and abs(r["measured"]["duration_s"] - 2.0) < 0.35)
    check("Q2 burn-in بكسل: الجرافيك ظاهر داخل النافذة فقط لا قبلها/بعدها",
          float(np.abs(during - src_mean).mean()) > 20
          and float(np.abs(before - src_mean).mean()) < 5
          and float(np.abs(after - src_mean).mean()) < 5)

# ---------- ربط قانوني برنامج.py HTTP/CLI ----------
prog = load("final_program_q127", "برنامج.py")
import threading
import urllib.error
import urllib.request
with tempfile.TemporaryDirectory() as td:
    with open(os.path.join(HERE, "عينة", "مشروع-صغير.json"), encoding="utf-8") as f:
        sample = json.load(f)
    proj = os.path.join(td, "مشروع.json")
    with open(proj, "w", encoding="utf-8") as f:
        json.dump(sample, f, ensure_ascii=False)
    server = prog.make_server(prog.UiState(proj, os.path.join(td, "ناتج")), 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def http(path, body):
        req = urllib.request.Request(
            base + path, data=json.dumps(body, ensure_ascii=False).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    try:
        code, r = http("/api/q7/merge-gate", good)
        check("ربط HTTP Q7 قبول 200", code == 200 and r["merge_allowed"])
        code, r = http("/api/q7/merge-gate", {})
        check("ربط HTTP Q7 حجب 400 منظم", code == 400 and r["blockers"])
        code, r = http("/api/q2/graphics", spec)
        check("ربط HTTP Q2 قبول 200 SVG", code == 200 and "<svg" in r["svg"])
        code, r = http("/api/q1/banding", {"export_path": "/nonexistent.png"})
        check("ربط HTTP Q1 مفقود 400 وخادم حي بعده",
              code == 400 and http("/api/q2/graphics", spec)[0] == 200)
    finally:
        server.shutdown()
cli = subprocess.run([sys.executable, os.path.join(HERE, "برنامج.py"),
                      "merge-gate-q7", json.dumps(good, ensure_ascii=False)],
                     capture_output=True, text=True)
check("ربط CLI Q7 عبر برنامج.py خروج 0", cli.returncode == 0
      and json.loads(cli.stdout)["merge_allowed"])
cli = subprocess.run([sys.executable, os.path.join(HERE, "برنامج.py"),
                      "graphics-q2", json.dumps(spec, ensure_ascii=False)],
                     capture_output=True, text=True)
check("ربط CLI Q2 عبر برنامج.py خروج 0", cli.returncode == 0
      and json.loads(cli.stdout)["rendered_at"] == [3840, 2160])

# ---------- ربط Q1 banding + Q2 supersample بمسار التصدير ----------
def _gradient_video(path, quantized):
    w, h = 320, 180
    x = np.linspace(20, 235, w)
    if quantized:
        x = np.round(x / 24.0) * 24.0
    frame = np.repeat(np.tile(x, (h, 1))[:, :, None], 3, axis=2)
    png = path + ".png"
    Image.fromarray(frame.astype(np.uint8)).save(png)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-loop", "1", "-i", png, "-t", "2", "-r", "10",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "10", path], check=True)


with tempfile.TemporaryDirectory() as td:
    banded_v = os.path.join(td, "مكمم.mp4")
    clean_v = os.path.join(td, "نظيف.mp4")
    _gradient_video(banded_v, True)
    _gradient_video(clean_v, False)
    out_b = os.path.join(td, "ناتج-مكمم"); os.makedirs(out_b)
    r = prog.run_q1_banding_export_gate(banded_v, out_b, duration_s=2.0)
    print("Q1-EXPORT-BANDED:", json.dumps(
        {k: r[k] for k in ("verdict", "banded_at_s", "sign_off_blocked")},
        ensure_ascii=False))
    check("Q1 تصدير: مكمم banding يحجب الاعتماد وتقرير بجانب الناتج",
          r["verdict"] == "banding" and r["sign_off_blocked"]
          and os.path.isfile(r["report_path"]) and len(r["frames"]) == 3)
    out_c = os.path.join(td, "ناتج-نظيف"); os.makedirs(out_c)
    r = prog.run_q1_banding_export_gate(clean_v, out_c, duration_s=2.0,
                                        source_video=clean_v)
    print("Q1-EXPORT-CLEAN:", json.dumps(
        {k: r[k] for k in ("verdict", "banded_at_s", "sign_off_blocked")},
        ensure_ascii=False))
    check("Q1 تصدير: نظيف لا يحجب ومقارنة مرجع مسجلة",
          r["verdict"] in ("clean", "not_applicable")
          and not r["sign_off_blocked"]
          and all("comparison" in f for f in r["frames"]))
    r = prog.run_q1_banding_export_gate(
        os.path.join(td, "مفقود.mp4"), out_c, duration_s=2.0)
    check("Q1 تصدير: نهائي مفقود خطأ صريح يحجب لا تخطي صامت",
          r["verdict"] == "error" and r["sign_off_blocked"] and r["errors"])

    proj = {"export": {"graphics_q2": {"text": "عنوان القصة",
                                       "scale": 3}}}
    r = prog.run_q2_graphics_export(proj, clean_v, out_c)
    print("Q2-EXPORT:", json.dumps(
        {k: r.get(k) for k in ("verdict", "width", "height", "scale",
                               "rendered_at", "burn_in")},
        ensure_ascii=False))
    check("Q2 تصدير: معلن يُرندر supersample بمقاس النهائي أصلًا بجانبه",
          r["verdict"] == "rendered" and r["applied"]
          and (r["width"], r["height"]) == (320, 180)
          and r["rendered_at"] == [960, 540]
          and os.path.isfile(r["png"]) and os.path.isfile(r["svg"])
          and r["burn_in"] is False)
    r = prog.run_q2_graphics_export({}, clean_v, out_c)
    check("Q2 تصدير: غير معلن not_declared بلا حجب",
          r["verdict"] == "not_declared" and not r["sign_off_blocked"])
    r = prog.run_q2_graphics_export(
        {"house_spec": {"graphics_q2": {"text": "x", "scale": 9}}},
        clean_v, out_c)
    check("Q2 تصدير: إعلان فاسد خطأ صريح يحجب الاعتماد",
          r["verdict"] == "error" and r["sign_off_blocked"] and r["errors"])

with tempfile.TemporaryDirectory() as td:
    summary = {
        "q1_finalize": {"applied": False},
        "q1_color": {"target": "youtube"},
        "q1_banding_gate": {"verdict": "banding", "banded_at_s": [1.0]},
        "q2_graphics_export": {"verdict": "rendered", "burn_in": False},
        "q3_loudness_gate": {"verdict": "pass_with_not_applicable",
                             "fully_verified": False},
        "q5_transitions": {"verdict": "pass"},
        "q6_zoom": {"ok": True, "moves": 0},
        "sign_off_blocked": True}
    r = prog.build_q_integration_report(summary, td)
    print("Q-INTEGRATION:", json.dumps(
        {"dims": sorted(r["dimensions"]), "conflicts": len(r["conflicts"]),
         "sign_off_blocked": r["sign_off_blocked"]}, ensure_ascii=False))
    check("Q7 تكامل: أبعاد Q1-Q6 كلها وتعارضات مسماة وتقرير مكتوب",
          set(r["dimensions"]) == {"Q1_color", "Q1_banding", "Q2_graphics",
                                   "Q3_loudness", "Q4_motion",
                                   "Q5_transitions", "Q6_zoom"}
          and r["dimensions"]["Q4_motion"]["verdict"] == "validated"
          and len(r["conflicts"]) == 3 and r["sign_off_blocked"]
          and os.path.isfile(r["report_path"]))

# ---------- ربط Q2 burn-in بالقانوني: بوابة + تصدير فعلي ببكسل ----------
def _gate_raises(spec):
    try:
        prog.q2_burn_in_gate({"house_spec": {"graphics_q2": spec}},
                             320, 240, duration_s=3.0)
        return False
    except ValueError:
        return True


_burn = {"text": "عنوان القصة", "scale": 2, "font_size": 24,
         "burn_in": True, "start_s": 0.5, "end_s": 1.5}
check("Q2 burn-in بوابة: غير معلن not_declared وبلا burn_in أصل فقط",
      prog.q2_burn_in_gate({}, 320, 240)["verdict"] == "not_declared"
      and prog.q2_burn_in_gate(
          {"export": {"graphics_q2": {**_burn, "burn_in": False}}},
          320, 240)["verdict"] == "declared_no_burn_in")
check("Q2 burn-in بوابة: غياب/نصف/NaN/bool/معكوس/ملتبس/مقاس مخالف رفض",
      all(_gate_raises(s) for s in (
          {k: v for k, v in _burn.items()
           if k not in ("start_s", "end_s")},
          {k: v for k, v in _burn.items() if k != "end_s"},
          {**_burn, "start_s": float("nan")},
          {**_burn, "start_s": True},
          {**_burn, "start_s": 1.5, "end_s": 0.5},
          {**_burn, "burn_in": "yes"},
          {**_burn, "width": 640},
          {**_burn, "start_s": 3.5, "end_s": 4.0})))
with tempfile.TemporaryDirectory() as td:
    clean_v = os.path.join(td, "نظيف.mp4")
    _gradient_video(clean_v, False)
    r = prog.run_q2_graphics_export(
        {"export": {"graphics_q2": _burn}}, clean_v, td)
    check("Q2 burn-in: طلب حرق بلا تطبيق خطأ يحجب لا أصل مدّعى",
          r["verdict"] == "error" and r["sign_off_blocked"]
          and r["burn_in"] is False)
    r = prog.run_q2_graphics_export(
        {"export": {"graphics_q2": {**_burn, "burn_in": False}}},
        clean_v, td)
    check("Q2 burn-in: معلن بلا burn_in يبقى أصلًا بجانب الناتج",
          r["verdict"] == "rendered" and r["burn_in"] is False
          and os.path.isfile(r["png"]))


def _clip(cid, kind, source="", start=0.0, dur=3.0, gain=0.0):
    return {"id": cid, "kind": kind, "source": source,
            "timeline_start": start, "source_in": 0.0,
            "source_out": dur if kind in ("video", "audio") else None,
            "duration": dur, "text": "", "opacity": 1.0,
            "gain_db": gain, "scale": 1.0}


def _track(tid, kind, clips, z=0):
    return {"id": tid, "kind": kind, "z_order": z, "muted": False,
            "hidden": False, "clips": clips}


with tempfile.TemporaryDirectory() as td:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "color=c=0xC0C0C0:s=320x240:r=24:d=3", "-f", "lavfi", "-i",
         "sine=frequency=440:sample_rate=48000:d=3", "-vf",
         "format=yuv420p,setparams=range=limited:color_primaries=bt709"
         ":color_trc=bt709:colorspace=bt709", "-af", "volume=-19dB",
         "-c:v", "libx264", "-c:a", "aac", "-ar", "48000",
         "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-color_range", "tv", "-shortest",
         os.path.join(td, "bright.mp4")], check=True)
    for name, vol, freq in (("dialogue.wav", "-19dB", 440),
                            ("sfx.wav", "-45dB", 880)):
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             f"sine=frequency={freq}:sample_rate=48000:d=3", "-af",
             f"volume={vol}", "-c:a", "pcm_s16le",
             os.path.join(td, name)], check=True)

    def write_proj(name, graphics):
        proj = {"schema": "story-nox-unified/2", "name": name,
                "timeline": {"width": 320, "height": 240, "fps": 24,
                             "tracks": [
                                 _track("رئيسي", "video",
                                        [_clip("v1", "video",
                                               "bright.mp4")]),
                                 _track("حوار", "audio",
                                        [_clip("d1", "audio",
                                               "dialogue.wav",
                                               gain=24.0)]),
                                 _track("مؤثرات", "audio",
                                        [_clip("s1", "audio", "sfx.wav",
                                               start=0.5, dur=2.0,
                                               gain=24.0)], z=1)]},
                "style": "horror_cold", "captions": {}, "audio": {},
                "export": {"targets": ["draft"],
                           "graphics_q2": graphics},
                "notes": [], "broll": [], "house_spec": {},
                "edit_requests": [], "approvals": {}, "provenance": {}}
        pp = os.path.join(td, name + ".json")
        with open(pp, "w", encoding="utf-8") as f:
            json.dump(proj, f, ensure_ascii=False)
        return pp

    # رفض ناقص التوقيت وNaN قبل أي رندر: لا ناتج يُنتج أصلًا
    for name, graphics in (
            ("burn-missing-end",
             {k: v for k, v in _burn.items() if k != "end_s"}),
            ("burn-nan", {**_burn, "start_s": float("nan")})):
        out = os.path.join(td, name + "-out")
        try:
            prog.run_project_file(write_proj(name, graphics), out, td)
            raised = False
        except ValueError as e:
            raised = "قبل الرندر" in str(e)
        produced = [f for _r, _d, fs in os.walk(out) for f in fs
                    if f.endswith(".mp4")] if os.path.isdir(out) else []
        check(f"Q2 burn-in تصدير: {name} رفض صريح قبل الرندر بلا ناتج",
              raised and not produced, str(produced))

    out = os.path.join(td, "burn-out")
    s = prog.export_project_file(
        write_proj("burn-ok", _burn), out, td)
    q2b = s.get("q2_burn_in") or {}
    q2g = s.get("q2_graphics_export") or {}
    print("Q2-BURNIN-EXPORT:", json.dumps(
        {"verdict": q2b.get("verdict"), "burn_in": q2b.get("burn_in"),
         "standalone_reencode": q2b.get("standalone_reencode"),
         "single_pass": q2b.get("single_pass"), "mode": q2b.get("mode"),
         "conflicts": q2b.get("conflicts"),
         "audio": q2b.get("audio"), "window": q2b.get("window"),
         "gate_verdict": q2g.get("verdict")}, ensure_ascii=False))

    def _mean_at(video, t):
        png = os.path.join(td, f"burn-{t}.png")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y",
                        "-ss", str(t), "-i", video,
                        "-frames:v", "1", png], check=True)
        with Image.open(png) as im:
            a = np.asarray(im.convert("RGB"), dtype=float)
        return a[190:215, 30:70].mean(axis=(0, 1))  # داخل صندوق Q2

    before = _mean_at(s["final"], 0.25)
    during = _mean_at(s["final"], 1.0)
    after = _mean_at(s["final"], 1.75)
    print("Q2-BURNIN-EXPORT-PIXELS:", json.dumps(
        {"before": [round(float(v), 2) for v in before],
         "during": [round(float(v), 2) for v in during],
         "after": [round(float(v), 2) for v in after]}))
    check("Q2 burn-in تصدير فعلي: burned_in مدمج بترميز واحد بلا تعارض",
          q2b.get("verdict") == "burned_in" and q2b.get("burn_in") is True
          and q2b.get("standalone_reencode") is False
          and q2b.get("single_pass") is True
          and q2b.get("mode") in ("merged_into_q1_finalize",
                                  "sole_final_encode_q1_noop")
          and q2b.get("conflicts") == []
          and q2g.get("verdict") == "burned_in"
          and q2g.get("burn_in") is True
          and q2g.get("single_pass") is True
          and os.path.isfile(q2g["png"]) and os.path.isfile(q2g["svg"]),
          str({k: q2b.get(k) for k in ("mode", "q1_conditional",
                                       "q1_reasons")}))
    check("Q2 burn-in تصدير فعلي بكسل: ظاهر داخل النافذة فقط",
          float(np.abs(during - before).mean()) > 20
          and float(np.abs(after - before).mean()) < 5)
    check("Q2 burn-in تكامل Q7: لا تعارض أصل غير محروق بعد الحرق",
          not any("غير محروق" in c for c in
                  (s.get("q_integration") or {}).get("conflicts", []))
          and (s["q_integration"]["dimensions"]["Q2_graphics"]
               ["burn_in"] is True))

    # مسار التراكب المباشر في run وحده يحرق أيضًا قبل بواباته
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "color=c=red:s=80x80", "-frames:v", "1",
                    os.path.join(td, "card.png")], check=True)
    pp = write_proj("burn-direct",
                    {**_burn, "start_s": 1.8, "end_s": 2.6})
    with open(pp, encoding="utf-8") as f:
        proj = json.load(f)
    proj["timeline"]["tracks"][0]["clips"].append(
        _clip("img", "image", "card.png", start=0.2, dur=0.6))
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(proj, f, ensure_ascii=False)
    s = prog.run_project_file(pp, os.path.join(td, "burn-direct-out"), td)
    before = _mean_at(s["final"], 1.0)
    during = _mean_at(s["final"], 2.2)
    after = _mean_at(s["final"], 2.85)
    print("Q2-BURNIN-DIRECT-PIXELS:", json.dumps(
        {"before": [round(float(v), 2) for v in before],
         "during": [round(float(v), 2) for v in during],
         "after": [round(float(v), 2) for v in after],
         "verdict": (s.get("q2_burn_in") or {}).get("verdict")}))
    check("Q2 burn-in تراكب مباشر run: مدمج في التركيب وبكسل داخل النافذة فقط",
          (s.get("overlay_graph") or {}).get("applied") is True
          and (s.get("q2_burn_in") or {}).get("burn_in") is True
          and (s.get("q2_burn_in") or {}).get("single_pass") is True
          and (s.get("q2_burn_in") or {}).get("standalone_reencode") is False
          and (s.get("q2_burn_in") or {}).get("mode")
          == "merged_into_overlay_compose"
          and float(np.abs(during - before).mean()) > 20
          and float(np.abs(after - before).mean()) < 5,
          str((s.get("q2_burn_in") or {}).get("mode")))

    # تعارضات الدمج وحدةً: سرعة دائمًا، غراف غير سرعة عند اللاحق فقط
    _sp = {"house_spec": {"graph_curves": {"v1": {"speed": {
        "property": "speed", "points": [
            {"t": 0, "value": 1.5, "interp": "linear"},
            {"t": 3, "value": 1.5, "interp": "linear"}]}}}},
        "timeline": {"tracks": []}}
    _sc = {"house_spec": {"graph_curves": {"v1": {"scale": {
        "property": "scale", "points": [
            {"t": 0, "value": 0.5, "interp": "linear"}]}}}},
        "timeline": {"tracks": []}}
    check("Q2 تعارضات: سرعة تمنع الدمج وscale يمنعه عند غراف لاحق فقط",
          [c["code"] for c in prog._q2_graph_conflicts(_sp)]
          == ["speed_graph"]
          and prog._q2_graph_conflicts(_sc) == []
          and [c["code"] for c in prog._q2_graph_conflicts(
              _sc, sequential_graph_after=True)]
          == ["sequential_graph_after"])

    def _px(video, t):
        m = _mean_at(video, t)
        return [round(float(v), 2) for v in m], m

    # كابشن ثابت متسلسل: الدمج في حرق الكابشن نفسه + إعادة تشغيل
    # بنافذة منزاحة على نفس المخرج لا تُبقي overlay قديمًا (استئناف)
    pp = write_proj("burn-caption", _burn)
    with open(pp, encoding="utf-8") as f:
        proj = json.load(f)
    cap = _clip("c1", "text", "", start=0.2, dur=2.6)
    cap["text"] = "لا تفتح الباب"
    proj["timeline"]["tracks"].append(_track("كابشن", "caption", [cap], z=20))
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(proj, f, ensure_ascii=False)
    out_cap = os.path.join(td, "burn-caption-out")
    s = prog.export_project_file(pp, out_cap, td)
    q2b = s.get("q2_burn_in") or {}
    b_px, b_m = _px(s["final"], 0.25)
    d_px, d_m = _px(s["final"], 1.0)
    a_px, a_m = _px(s["final"], 1.75)
    print("Q2-SINGLEPASS-CAPTION:", json.dumps(
        {"mode": q2b.get("mode"), "single_pass": q2b.get("single_pass"),
         "before": b_px, "during": d_px, "after": a_px},
        ensure_ascii=False))
    check("Q2 دمج حرق كابشن: single-pass وبكسل داخل النافذة فقط",
          q2b.get("mode") == "merged_into_caption_burn"
          and q2b.get("single_pass") is True
          and q2b.get("standalone_reencode") is False
          and float(np.abs(d_m - b_m).mean()) > 20
          and float(np.abs(a_m - b_m).mean()) < 5)
    proj["export"]["graphics_q2"] = {**_burn, "start_s": 1.8, "end_s": 2.6}
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(proj, f, ensure_ascii=False)
    s = prog.export_project_file(pp, out_cap, td)
    q2b = s.get("q2_burn_in") or {}
    old_px, old_m = _px(s["final"], 1.0)
    new_px, new_m = _px(s["final"], 2.2)
    base_px, base_m = _px(s["final"], 0.25)
    print("Q2-SINGLEPASS-CAPTION-RERUN:", json.dumps(
        {"mode": q2b.get("mode"),
         "resume_busted": q2b.get("resume_busted_for_q2"),
         "base": base_px, "old_window": old_px, "new_window": new_px},
        ensure_ascii=False))
    check("Q2 إعادة تشغيل بنافذة جديدة: لا overlay قديم من الاستئناف",
          q2b.get("single_pass") is True
          and float(np.abs(old_m - base_m).mean()) < 5
          and float(np.abs(new_m - base_m).mean()) > 20)

    # كابشن كلمة: تعارض مسمى وتمريرة مستقلة معلنة وبكسل صحيح
    words_path = os.path.join(td, "words.json")
    with open(words_path, "w", encoding="utf-8") as f:
        json.dump([{"word": "اسمع", "start": 0.1, "end": 0.4, "sent": 0},
                   {"word": "الطرقة", "start": 2.2, "end": 2.6,
                    "sent": 1}], f, ensure_ascii=False)
    s = prog.export_project_file(
        write_proj("burn-word", _burn), os.path.join(td, "burn-word-out"),
        td, word_captions=True, words_path=words_path)
    q2b = s.get("q2_burn_in") or {}
    b_px, b_m = _px(s["final"], 0.25)
    d_px, d_m = _px(s["final"], 1.0)
    a_px, a_m = _px(s["final"], 1.75)
    print("Q2-CONFLICT-WORD:", json.dumps(
        {"mode": q2b.get("mode"), "single_pass": q2b.get("single_pass"),
         "standalone": q2b.get("standalone_reencode"),
         "conflicts": [c["code"] for c in q2b.get("conflicts") or []],
         "before": b_px, "during": d_px, "after": a_px},
        ensure_ascii=False))
    check("Q2 تعارض كلمة: تمريرة معلنة مسماة وبكسل داخل النافذة فقط",
          q2b.get("mode") == "standalone_declared_pass"
          and q2b.get("single_pass") is False
          and q2b.get("standalone_reencode") is True
          and "word_caption" in [c["code"]
                                 for c in q2b.get("conflicts") or []]
          and float(np.abs(d_m - b_m).mean()) > 20
          and float(np.abs(a_m - b_m).mean()) < 5)

    # غراف سرعة متسلسل: تعارض مسمى وتمريرة بعد إعادة التوقيت
    pp = write_proj("burn-speed", {**_burn, "start_s": 0.4, "end_s": 1.0})
    with open(pp, encoding="utf-8") as f:
        proj = json.load(f)
    proj["house_spec"] = {"graph_curves": {"v1": {"speed": {
        "property": "speed", "points": [
            {"t": 0, "value": 1.5, "interp": "linear"},
            {"t": 3, "value": 1.5, "interp": "linear"}]}}}}
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(proj, f, ensure_ascii=False)
    s = prog.export_project_file(pp, os.path.join(td, "burn-speed-out"), td)
    q2b = s.get("q2_burn_in") or {}
    b_px, b_m = _px(s["final"], 0.15)
    d_px, d_m = _px(s["final"], 0.7)
    a_px, a_m = _px(s["final"], 1.4)
    print("Q2-CONFLICT-SPEED:", json.dumps(
        {"mode": q2b.get("mode"), "single_pass": q2b.get("single_pass"),
         "conflicts": [c["code"] for c in q2b.get("conflicts") or []],
         "graph_applied": (s.get("graph_curves") or {}).get("applied"),
         "before": b_px, "during": d_px, "after": a_px},
        ensure_ascii=False))
    check("Q2 تعارض سرعة: تمريرة معلنة مسماة وبكسل داخل النافذة فقط",
          q2b.get("mode") == "standalone_declared_pass"
          and q2b.get("single_pass") is False
          and q2b.get("standalone_reencode") is True
          and "speed_graph" in [c["code"]
                                for c in q2b.get("conflicts") or []]
          and float(np.abs(d_m - b_m).mean()) > 20
          and float(np.abs(a_m - b_m).mean()) < 5)

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
