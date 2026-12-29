#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Q6 من البكسل: مقدّر نسبة معروف، زوم ملتزم يمر، زوم سريع
يُحجب، خطة معلنة كاذبة تُكشف بالبكسل (بوابة الخطة تقبلها)، ثبات
وبان لا يُحجبان كذبًا، ابتعاد سريع يُحجب، فارغ = unverifiable فشل
مغلق، وCLI برموز خروج، وربط آلي بعد export/run القانونيين:
ملتزم يمر وسريع يُحجب من البكسل وفارغ unverifiable، وغياب زوم
معلن يُقاس فعليًا (ملتزم pass مقاس وسريع غير معلن blocked)،
ومنحنى كليب/سرعة معلنة، وفيديو طويل >3600 فريم بخطوة تكيفية،
وتصدير منصات، كلها بتقرير بجانب الناتج وحجب بلا حذف.
تشغيل: python3 اختبارات-فحص-زوم-بكسل-Q6.py"""
import importlib.util
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "q6px", os.path.join(HERE, "فحص-زوم-بكسل-Q6.py"))
q6px = importlib.util.module_from_spec(spec)
sys.modules["q6px"] = q6px
spec.loader.exec_module(q6px)

results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'✓' if cond else '✗'} {name} {detail}")


# ---------------------------------------------------------- نسيج مركب حتمي
def make_texture(path, size=1000):
    rng = np.random.default_rng(11)
    img = Image.new("L", (size, size), 40)
    d = ImageDraw.Draw(img)
    for i in range(500):
        x, y = rng.integers(0, size - 20, 2)
        w, h = rng.integers(8, 90, 2)
        v = int(rng.integers(60, 255))
        (d.rectangle if i % 3 else d.ellipse)([x, y, x + w, y + h], fill=v)
    for _ in range(80):
        x, y = rng.integers(0, size - 50, 2)
        d.line([x, y, x + rng.integers(-120, 120),
                y + rng.integers(-120, 120)],
               fill=int(rng.integers(150, 255)), width=3)
    img.convert("RGB").save(path)
    return np.array(img)


def render_zoompan(texture, out, z_expr, x_expr=None, frames=72, fps=24):
    x = x_expr or "iw/2-(iw/zoom/2)"
    vf = (f"zoompan=z='{z_expr}':x='{x}':y='ih/2-(ih/zoom/2)'"
          f":d={frames}:s=640x360:fps={fps}")
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", texture, "-vf", vf,
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", out], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:400])


with tempfile.TemporaryDirectory(prefix="q6px-") as tmp:
    tex_path = os.path.join(tmp, "نسيج.png")
    src = make_texture(tex_path)

    # 1) مقدّر النسبة على قصّات معروفة النسبة (بكسل فقط)
    def frame(zoom, w=320, h=180):
        cw, ch = w / zoom, h / zoom
        x, y = (1000 - cw) / 2, (1000 - ch) / 2
        return np.array(Image.fromarray(src).crop((x, y, x + cw, y + ch))
                        .resize((w, h), Image.BILINEAR), dtype=float)
    base = frame(1.0)
    for true_ratio in (1.025, 1.05, 1.10, 0.95):
        est = q6px.estimate_scale_ratio(base, frame(true_ratio))
        check(f"نسبة معروفة {true_ratio} مقاسة بدقة",
              abs(est["ratio"] - true_ratio) <= 0.004
              and est["confidence"] >= q6px.DEFAULT_MIN_CONFIDENCE,
              f"measured={est['ratio']:.4f} conf={est['confidence']}")
    blank = q6px.estimate_scale_ratio(np.full((180, 320), 128.0),
                                      np.full((180, 320), 128.0))
    check("فريم فارغ ثقة صفر", blank["confidence"] == 0.0, str(blank))
    pan_a = np.array(Image.fromarray(src[410:590, 340:660]), dtype=float)
    pan_b = np.array(Image.fromarray(src[410:590, 360:680]), dtype=float)
    pan_est = q6px.estimate_scale_ratio(pan_a, pan_b)
    check("بان صافٍ لا يُقرأ زومًا", abs(pan_est["ratio"] - 1.0) <= 0.004,
          f"ratio={pan_est['ratio']:.4f}")

    # 2) فيديوهات مرندرة فعليًا
    smoother = "(on/71)*(on/71)*(on/71)*((on/71)*((on/71)*6-15)+10)"
    videos = {}
    render_zoompan(tex_path, os.path.join(tmp, "ملتزم.mp4"),
                   f"1+0.12*{smoother}")          # ذروة نظرية ≈7.1%/ث
    render_zoompan(tex_path, os.path.join(tmp, "سريع.mp4"),
                   "1+0.45*on/71")                # متوسط ≈12.4%/ث
    render_zoompan(tex_path, os.path.join(tmp, "ثابت.mp4"), "1.1")
    render_zoompan(tex_path, os.path.join(tmp, "بان.mp4"), "1.25",
                   x_expr="(iw-iw/zoom)*on/71")
    render_zoompan(tex_path, os.path.join(tmp, "ابتعاد.mp4"),
                   "1.45-0.45*on/71")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
         "-i", "color=c=gray:s=640x360:r=24:d=3", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", os.path.join(tmp, "فارغ.mp4")],
        check=True, capture_output=True)
    for name in ("ملتزم", "سريع", "ثابت", "بان", "ابتعاد", "فارغ"):
        videos[name] = os.path.join(tmp, f"{name}.mp4")

    r = q6px.check_video_zoom(videos["ملتزم"])
    check("زوم ملتزم مرندر يمر بالبكسل",
          r["verdict"] == "pass" and 4.0 <= r["peak_rate_pct_s"] <= 10.0,
          f"peak={r['peak_rate_pct_s']}%/ث usable="
          f"{r['usable_samples']}/{r['samples']}")

    r = q6px.check_video_zoom(videos["سريع"])
    check("زوم سريع مرندر يُحجب بالبكسل",
          r["verdict"] == "blocked" and r["peak_rate_pct_s"] > 10.0,
          f"peak={r['peak_rate_pct_s']}%/ث عند {r['peak_sample']}")
    try:
        q6px.assert_video_zoom(videos["سريع"])
        check("assert_video_zoom يرفع عند التجاوز", False)
    except q6px.Q6PixelRejected as e:
        check("assert_video_zoom يرفع عند التجاوز",
              e.report["verdict"] == "blocked")

    # 3) خطة معلنة كاذبة: معلنة 1→1.05/3ث ميسّرة (ذروة ≈3.1%/ث تقبلها
    # بوابة الخطة القائمة) والمنفذ فعليًا هو فيديو «سريع» 1→1.45
    declared_lie = [{
        "id": "lie", "kind": "zoom", "start": 0, "duration": 3,
        "scale_from": 1.0, "scale_to": 1.05, "easing": "ease_in_out",
        "reason_code": "emphasize_face",
        "reason_detail": "اقتراب بطيء معلن على وجه الراوي"}]
    cmp_r = q6px.compare_declared_vs_pixel(declared_lie, videos["سريع"])
    check("بوابة الخطة تقبل المعلن الكاذب",
          cmp_r["declared_plan_ok"]
          and cmp_r["declared_peak_rate_pct_s"] < 4.0,
          f"declared_peak={cmp_r['declared_peak_rate_pct_s']}%/ث")
    check("البكسل يكشف الخطة الكاذبة ويحجب",
          cmp_r["declared_lie"] and not cmp_r["ok"]
          and cmp_r["pixel_peak_rate_pct_s"] > 10.0,
          f"pixel_peak={cmp_r['pixel_peak_rate_pct_s']}%/ث")

    declared_true = [{**declared_lie[0], "scale_to": 1.12}]
    cmp_ok = q6px.compare_declared_vs_pixel(declared_true, videos["ملتزم"])
    check("خطة صادقة ملتزمة تمر خطّةً وبكسلًا",
          cmp_ok["ok"] and not cmp_ok["declared_lie"],
          f"declared={cmp_ok['declared_peak_rate_pct_s']} "
          f"pixel={cmp_ok['pixel_peak_rate_pct_s']}")

    r = q6px.check_video_zoom(videos["ثابت"])
    check("ثبات لا حجب كاذب", r["verdict"] == "pass"
          and r["peak_rate_pct_s"] < 2.0, f"peak={r['peak_rate_pct_s']}")
    r = q6px.check_video_zoom(videos["بان"])
    check("بان مرندر لا يُحجب كزوم", r["verdict"] == "pass"
          and r["peak_rate_pct_s"] < 3.0, f"peak={r['peak_rate_pct_s']}")
    r = q6px.check_video_zoom(videos["ابتعاد"])
    check("ابتعاد سريع يُحجب أيضًا", r["verdict"] == "blocked"
          and r["peak_rate_pct_s"] > 10.0, f"peak={r['peak_rate_pct_s']}")
    r = q6px.check_video_zoom(videos["فارغ"])
    check("فارغ بلا ملمس = unverifiable لا قبول صامت",
          r["verdict"] == "unverifiable" and not r["ok"],
          f"usable={r['usable_samples']}/{r['samples']}")
    try:
        q6px.assert_video_zoom(videos["فارغ"])
        check("assert يرفع عند تعذر التحقق (فشل مغلق)", False)
    except q6px.Q6PixelRejected:
        check("assert يرفع عند تعذر التحقق (فشل مغلق)", True)

    # 4) CLI رموز خروج
    cli = [sys.executable, os.path.join(HERE, "فحص-زوم-بكسل-Q6.py")]
    ok_run = subprocess.run(cli + [videos["ملتزم"]],
                            capture_output=True, text=True)
    bad_run = subprocess.run(cli + [videos["سريع"]],
                             capture_output=True, text=True)
    check("CLI ملتزم خروج 0 وسريع خروج 2",
          ok_run.returncode == 0 and bad_run.returncode == 2
          and "blocked" in bad_run.stdout,
          f"ok={ok_run.returncode} bad={bad_run.returncode}")

    # 5) ربط آلي بعد كل تصدير قانوني: export_project_file و
    # run_project_file معًا عبر _apply_post_export_gates المشتركة.
    # زوم معلن ملتزم في المشروع (منحنى scale ‏1→1.03/3ث bezier بسبب
    # صريح) والمصدر نفسه: ملتزم يمر، سريع يُحجب من البكسل رغم خطة
    # معلنة ملتزمة، فارغ unverifiable معلن يحجب الاعتماد الكامل،
    # وغياب زوم معلن = not_declared بلا نتيجة مخترعة.
    import json as _json
    pspec = importlib.util.spec_from_file_location(
        "final_program_q6_pixel", os.path.join(HERE, "برنامج.py"))
    prog = importlib.util.module_from_spec(pspec)
    sys.modules["final_program_q6_pixel"] = prog
    pspec.loader.exec_module(prog)

    def tagged(src, dst):
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", src, "-vf",
             "format=yuv420p,setparams=range=limited:"
             "color_primaries=bt709:color_trc=bt709:colorspace=bt709",
             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
             "-color_primaries", "bt709", "-color_trc", "bt709",
             "-colorspace", "bt709", "-color_range", "tv", "-an", dst],
            check=True, capture_output=True)
        return dst

    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "sine=frequency=440:sample_rate=48000:d=3", "-af",
         "volume=-19dB", "-c:a", "pcm_s16le",
         os.path.join(tmp, "dialogue.wav")],
        check=True, capture_output=True)

    def write_project(name, video, declared=True, clip_curves=None,
                      speed_curve=False):
        house = {}
        if speed_curve:
            house = {"graph_curves": {"v1": {"speed": {
                "property": "speed", "points": [
                    {"t": 0, "value": 1.0, "interp": "bezier"},
                    {"t": 3, "value": 2.0, "interp": "bezier"}]}}}}
        if declared:
            house = {
                "graph_curves": {"v1": {"scale": {
                    "property": "scale", "points": [
                        {"t": 0, "value": 1.0, "interp": "bezier"},
                        {"t": 3, "value": 1.03, "interp": "bezier"}]}}},
                "q6": {"reasons": {"v1": {
                    "reason_code": "emphasize_subject",
                    "reason_detail": "اقتراب بطيء معلن على الموضوع"}}}}
        proj = {"schema": "story-nox-unified/2", "name": name,
                "timeline": {"width": 640, "height": 360, "fps": 24,
                             "tracks": [
                                 {"id": "رئيسي", "kind": "video",
                                  "z_order": 0, "muted": False,
                                  "hidden": False, "clips": [
                                      {"id": "v1", "kind": "video",
                                       "source": video,
                                       "timeline_start": 0.0,
                                       "source_in": 0.0,
                                       "source_out": 3.0,
                                       "duration": 3.0, "text": "",
                                       "opacity": 1.0, "gain_db": 0.0,
                                       "scale": 1.0}]},
                                 {"id": "حوار", "kind": "audio",
                                  "z_order": 0, "muted": False,
                                  "hidden": False, "clips": [
                                      {"id": "d1", "kind": "audio",
                                       "source": "dialogue.wav",
                                       "timeline_start": 0.0,
                                       "source_in": 0.0,
                                       "source_out": 3.0,
                                       "duration": 3.0, "text": "",
                                       "opacity": 1.0, "gain_db": 24.0,
                                       "scale": 1.0}]}]},
                "style": "horror_cold", "captions": {}, "audio": {},
                "export": {"targets": ["draft"]}, "notes": [],
                "broll": [], "house_spec": house, "edit_requests": [],
                "approvals": {}, "provenance": {}}
        if clip_curves:
            proj["timeline"]["tracks"][0]["clips"][0][
                "graph_curves"] = clip_curves
            proj["house_spec"] = {"q6": {"reasons": {"v1": {
                "reason_code": "emphasize_subject",
                "reason_detail": "اقتراب بطيء معلن على الموضوع"}}}}
        pp = os.path.join(tmp, name + ".json")
        with open(pp, "w", encoding="utf-8") as f:
            _json.dump(proj, f, ensure_ascii=False)
        return pp

    def gate_of(summary):
        return summary.get("q6_pixel_gate") or {}

    def report_beside(gate, out):
        paths = gate.get("report_paths") or []
        return (len(paths) == 2
                and all(os.path.isfile(p)
                        and os.path.dirname(os.path.abspath(p)) == out
                        for p in paths))

    # export فعلي بزوم ملتزم يمر
    pp = write_project("exp-ok", os.path.basename(
        tagged(videos["ملتزم"], os.path.join(tmp, "ok709.mp4"))))
    out = os.path.join(tmp, "exp-ok-out")
    s = prog.export_project_file(pp, out, tmp)
    g = gate_of(s)
    check("export فعلي زوم ملتزم: Q6 بكسل pass وتقرير بجانب الناتج",
          g.get("verdict") == "pass" and g.get("applied") is True
          and not g.get("sign_off_blocked")
          and g.get("peak_rate_pct_s") is not None
          and g["peak_rate_pct_s"] <= g["max_rate_pct_s"]
          and report_beside(g, out)
          and (s.get("q_integration") or {}).get(
              "dimensions", {}).get("Q6_zoom", {}).get(
              "pixel_verdict") == "pass",
          f"verdict={g.get('verdict')} peak={g.get('peak_rate_pct_s')}")

    # run فعلي: خطة معلنة ملتزمة ومصدر سريع = يُحجب من البكسل
    pp = write_project("run-fast", os.path.basename(
        tagged(videos["سريع"], os.path.join(tmp, "fast709.mp4"))))
    out = os.path.join(tmp, "run-fast-out")
    s = prog.run_project_file(pp, out, tmp)
    g = gate_of(s)
    check("run فعلي زوم سريع: البكسل يحجب sign_off والناتج باقٍ",
          g.get("verdict") == "blocked"
          and g.get("peak_rate_pct_s", 0) > g.get("max_rate_pct_s", 0)
          and g.get("sign_off_blocked") is True
          and s.get("sign_off_blocked") is True
          and os.path.isfile(s["final"]) and report_beside(g, out)
          and any("Q6 بكسل" in x
                  for x in s.get("delivery_blocked") or []),
          f"verdict={g.get('verdict')} peak={g.get('peak_rate_pct_s')}")

    # export فارغ بزوم معلن: unverifiable معلن يحجب الاعتماد الكامل
    # (سواد كامل: زوم الغراف أسود على أسود فلا ملمس يُقاس أصلًا؛
    # الرمادي تظهر حوافه على خلفية الغراف السوداء فيُقاس)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "color=c=black:s=640x360:r=24:d=3", "-vf",
         "format=yuv420p,setparams=range=limited:"
         "color_primaries=bt709:color_trc=bt709:colorspace=bt709",
         "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
         "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-color_range", "tv", "-an",
         os.path.join(tmp, "blank709.mp4")],
        check=True, capture_output=True)
    pp = write_project("exp-blank", "blank709.mp4")
    out = os.path.join(tmp, "exp-blank-out")
    s = prog.export_project_file(pp, out, tmp)
    g = gate_of(s)
    check("export فارغ: unverifiable معلن يحجب الاعتماد لا قبول صامت",
          g.get("verdict") == "unverifiable"
          and g.get("sign_off_blocked") is True
          and s.get("sign_off_blocked") is True
          and os.path.isfile(s["final"]) and report_beside(g, out),
          f"verdict={g.get('verdict')} usable="
          f"{g.get('usable_samples')}/{g.get('samples')}")

    # غياب زوم معلن: يُقاس البكسل فعليًا — مصدر ملتزم pass بذروة
    # مقاسة (لا not_declared ولا peak=None ولا نجاح بلا قياس)
    pp = write_project("exp-none", "ok709.mp4", declared=False)
    out = os.path.join(tmp, "exp-none-out")
    s = prog.export_project_file(pp, out, tmp)
    g = gate_of(s)
    _rep_txt = ""
    if g.get("report_paths"):
        with open(g["report_paths"][0], encoding="utf-8") as _f:
            _rep_txt = _f.read()
    check("غياب خطة زوم: قياس بكسل فعلي pass بذروة مقاسة وتقرير "
          "بجانب الناتج",
          g.get("verdict") == "pass" and g.get("applied") is True
          and g.get("peak_rate_pct_s") is not None
          and g["peak_rate_pct_s"] <= g["max_rate_pct_s"]
          and g.get("declared_zoom_moves") == []
          and not g.get("sign_off_blocked")
          and "pass" in _rep_txt and report_beside(g, out),
          f"verdict={g.get('verdict')} peak={g.get('peak_rate_pct_s')}")

    # غياب زوم معلن ومصدر سريع: زوم غير معلن يُحجب من البكسل
    pp = write_project("exp-none-fast", "fast709.mp4", declared=False)
    out = os.path.join(tmp, "exp-none-fast-out")
    s = prog.export_project_file(pp, out, tmp)
    g = gate_of(s)
    check("زوم سريع غير معلن: blocked يحجب الاعتماد ويقلب ok "
          "والناتج باقٍ بلا حذف",
          g.get("verdict") == "blocked"
          and g.get("peak_rate_pct_s", 0) > g.get("max_rate_pct_s", 0)
          and g.get("sign_off_blocked") is True
          and s.get("sign_off_blocked") is True
          and s.get("ok") is False
          and os.path.isfile(s["final"]) and report_beside(g, out)
          and any("غير معلن" in x for x in g.get("reasons") or []),
          f"verdict={g.get('verdict')} peak={g.get('peak_rate_pct_s')}")

    # منحنى scale على الكليب نفسه (لا house_spec): مخطط المشروع
    # القانوني يرفض حقل graph_curves على الكليب عند التحميل أصلًا،
    # لكن graph_curves_from_project يدمجه من dict — فبوابة Q6
    # تجمعه دفاعيًا إن وصلها مشروع/كائن بهذا الشكل فلا يفلت معلنًا
    class _StubTimeline:
        width, height = 640, 360

    class _StubProject:
        house_spec = {"q6": {"reasons": {"v1": {
            "reason_code": "emphasize_subject",
            "reason_detail": "اقتراب بطيء معلن على الموضوع"}}}}
        timeline = _StubTimeline()

        def to_dict(self):
            return {"timeline": {"tracks": [{"clips": [
                {"id": "v1", "graph_curves": {"scale": {
                    "property": "scale", "points": [
                        {"t": 0, "value": 1.0, "interp": "bezier"},
                        {"t": 3, "value": 1.03,
                         "interp": "bezier"}]}}}]}]}}

    _q6r = prog.q6_gate_for_project(
        _StubProject(), os.path.join(tmp, "clip-curve-gate"))
    check("منحنى كليب scale: يُجمع معلنًا في بوابة Q6 لا يفلت",
          len(_q6r.get("declared_zoom_moves") or []) >= 1
          and os.path.isfile(_q6r["log"]),
          f"declared={len(_q6r.get('declared_zoom_moves') or [])}")

    # speed معلنة وحدها على فارغ: unverifiable صارم يحجب (السرعة
    # تضخّم زوم مصدر لا يمكن التحقق منه بلا ملمس)
    pp = write_project("exp-speed-blank", "blank709.mp4",
                       declared=False, speed_curve=True)
    out = os.path.join(tmp, "exp-speed-blank-out")
    s = prog.export_project_file(pp, out, tmp)
    g = gate_of(s)
    check("سرعة معلنة وفارغ: unverifiable يحجب الاعتماد والناتج باقٍ",
          len((s.get("q6_zoom") or {}).get(
              "declared_speed_curves") or []) == 1
          and g.get("verdict") == "unverifiable"
          and g.get("sign_off_blocked") is True
          and os.path.isfile(s["final"]) and report_beside(g, out),
          f"verdict={g.get('verdict')} speed="
          f"{(s.get('q6_zoom') or {}).get('declared_speed_curves')}")

    # export فعلي: خطة زوم معلنة ملتزمة ومصدر سريع = خطة كاذبة
    # يحجبها البكسل: sign_off محجوب وok مقلوب والناتج باقٍ مسودة
    pp = write_project("exp-fast", "fast709.mp4")
    out = os.path.join(tmp, "exp-fast-out")
    s = prog.export_project_file(pp, out, tmp)
    g = gate_of(s)
    check("export خطة زوم كاذبة: blocked يحجب الاعتماد ويقلب ok "
          "والناتج باقٍ بلا حذف",
          g.get("verdict") == "blocked"
          and g.get("peak_rate_pct_s", 0) > g.get("max_rate_pct_s", 0)
          and g.get("sign_off_blocked") is True
          and s.get("sign_off_blocked") is True
          and s.get("ok") is False
          and os.path.isfile(s["final"]) and report_beside(g, out),
          f"verdict={g.get('verdict')} peak={g.get('peak_rate_pct_s')} "
          f"ok={s.get('ok')}")

    # فشل القياس نفسه (نهائي فاسد مع زوم معلن): error صريح يحجب
    # الاعتماد بتقرير بجانب الناتج، لا نجاح صامت ولا نتيجة مخترعة
    _bad = os.path.join(tmp, "corrupt.mp4")
    with open(_bad, "wb") as _f:
        _f.write(b"not a video at all" * 64)
    _decl = {"declared_moves": [{"scale_from": 1.0, "scale_to": 1.03}],
             "declared_zoom_moves": [{"scale_from": 1.0,
                                      "scale_to": 1.03}],
             "config": {}}
    g = prog.run_q6_pixel_export_gate(
        _bad, [os.path.join(tmp, "corrupt-out")], _decl)
    check("فشل قياس البكسل: error صريح يحجب الاعتماد وتقرير بجانب "
          "الناتج بلا ذروة مخترعة",
          g.get("verdict") == "error" and g.get("sign_off_blocked")
          and g.get("peak_rate_pct_s") is None and g.get("errors")
          and report_beside(g, os.path.join(tmp, "corrupt-out")),
          f"verdict={g.get('verdict')} errors={g.get('errors')}")

    # غياب سجل Q6 نفسه ليس «لا زوم»: error معلن فشل مغلق
    g = prog.run_q6_pixel_export_gate(
        videos["ملتزم"], [os.path.join(tmp, "no-record-out")], None)
    check("غياب سجل Q6: error معلن يحجب الاعتماد والبكسل مقاس فعليًا",
          g.get("verdict") == "error" and g.get("sign_off_blocked")
          and g.get("applied") is True
          and g.get("peak_rate_pct_s") is not None and g.get("errors"),
          f"verdict={g.get('verdict')} peak={g.get('peak_rate_pct_s')}")

    # فيديو طويل >3600 فريم: قياس متدفق بخطوة تكيفية معلنة،
    # لا error سقف فريمات يحجب نهائيًا طويلًا ملتزمًا
    _long = os.path.join(tmp, "long-static.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", tex_path,
         "-vf", "scale=320:180,crop=320:180,fps=30,format=yuv420p",
         "-t", "125", "-c:v", "libx264", "-preset", "ultrafast",
         "-crf", "28", _long], check=True, capture_output=True)
    r = q6px.check_video_zoom(_long)
    check("طويل >3600 فريم: pass مقاس بخطوة تكيفية معلنة بلا error",
          r["verdict"] == "pass" and r["decoded_frames"] > 3600
          and r["adaptive_step"] is True and r["step_s"] > 0.125
          and r["peak_rate_pct_s"] <= 10.0,
          f"frames={r['decoded_frames']} step={r['step_s']} "
          f"peak={r['peak_rate_pct_s']} usable="
          f"{r['usable_samples']}/{r['samples']}")

    # تصدير منصات CLI: كل نسخة تُقاس بتقرير مميز، والسريع يحجب
    _plat_out = os.path.join(tmp, "platforms-out")
    _pr = subprocess.run(
        [sys.executable, os.path.join(HERE, "برنامج.py"), "منصات",
         videos["سريع"], "--out", _plat_out, "--mode", "pad"],
        capture_output=True, text=True)
    _plat_reports = [f for f in os.listdir(_plat_out)
                     if f.startswith("تقرير-زوم-بكسل-Q6-")
                     and f.endswith(".json")] \
        if os.path.isdir(_plat_out) else []
    check("منصات: زوم سريع يحجب الاعتماد بتقارير مميزة لكل نسخة "
          "والنسخ باقية بلا حذف",
          _pr.returncode == 1 and len(_plat_reports) == 4
          and "q6_pixel_sign_off_blocked" in _pr.stdout
          and len([f for f in os.listdir(_plat_out)
                   if f.endswith(".mp4")]) == 4,
          f"rc={_pr.returncode} reports={sorted(_plat_reports)}")

# تحقق warp للبان: اختفاء كابشن على مسطح لا يُقرأ بانًا،
# وبان حقيقي ملموس يتحقق، وثبات ملموس يتحقق بإزاحة صفرية
_rng = np.random.default_rng(7)
_big = _rng.integers(0, 255, (300, 400)).astype(float)
_pan_a = _big[30:270, 40:360]
_pan_b = _big[36:276, 50:370]
_e = q6px.estimate_pan_shift(_pan_a, _pan_b)
check("بان حقيقي ملموس warp_verified وبقايا ~0",
      _e["warp_verified"] is True and _e["warp_residual"] < 0.01
      and abs(_e["dx_px"] - 10) < 0.5, str(_e))
_cap_a = np.full((240, 320), 192.0)
_cap_a[180:205, 90:230] = 30
_cap_a[188:197, 110:210] = 230
_cap_b = np.full((240, 320), 192.04)
_cap_b[::37, ::53] = 191.0  # ضجيج ضغط خفيف كما في مرندر فعلي
_e2 = q6px.estimate_pan_shift(_cap_a, _cap_b)
check("اختفاء كابشن على مسطح: إزاحة زائفة غير warp_verified",
      _e2["warp_verified"] is False
      or _e2["pan_pct_frame"] <= q6px.PAN_WARP_EXEMPT_PCT, str(_e2))
_e3 = q6px.estimate_pan_shift(_pan_a, _pan_a.copy())
check("ثبات ملموس warp_verified بإزاحة صفرية",
      _e3["warp_verified"] is True
      and _e3["pan_pct_frame"] < 0.01, str(_e3))

print(f"\n{sum(results)}/{len(results)} ناجح")
sys.exit(0 if all(results) else 1)
