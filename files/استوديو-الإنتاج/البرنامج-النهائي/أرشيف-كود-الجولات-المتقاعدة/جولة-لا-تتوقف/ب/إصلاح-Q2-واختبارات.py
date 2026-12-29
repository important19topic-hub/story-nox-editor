#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
إصلاح Q2 (جرافيك) — عامل ب، جولة لا تتوقف.
التشخيص: Q2 فاشلة 7.5 على نهائي-التدريب (82ث) ببند واحد:
edge_map_change_adaptive وسيط إطار كامل 0.0002 < 0.0005.
الفحص أثبت أنه عيب جرافيك حقيقي لا عتبة: المشهد أشكال ثابتة،
وسيط تغيّر حواف المشهد 0.00006 وحصة الأزواج النشطة 9%، بينما
0022 الحقيقي 0.123. المتوسط الأصلي (0.002) نجح فقط من ظهور/
اختفاء كابشن متفرق + فترة سواد؛ تخفيفه يخفي جرافيك ميتًا.
الإصلاحان:
1) قياس (تحسين-جودة.py): بند Q2 على وسيط تغيّر حواف المشهد فوق
   منطقة الكابشن، العتبة نفسها 0.0005، + توزيع في dark_analysis.
2) جرافيكس نفسه: دفع كاميرا وثائقي بطيء 1.00->1.10 على أول 20ث
   من نهائي-التدريب نفسه (قبل/بعد نفس المقطع والصوت والكابشن).
يولّد العينات والفاشلين المقصودين، يختبر، ويكتب تقرير-Q2.json/.txt.
تشغيل: python3 إصلاح-Q2-واختبارات.py
"""
import importlib.util
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")
SRC = os.path.join(STUDIO, "جولة-غراف-وتمديد-وجلد", "نهائي-التدريب.mp4")

PASS = FAIL = 0
LINES = []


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


qi = load("qi_q2", os.path.join(FINAL, "تحسين-جودة.py"))


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} فشل: {r.stderr[-500:]}")
    return r


def quality(path):
    r = subprocess.run(
        [sys.executable, os.path.join(FINAL, "برنامج.py"), "جودة", path,
         "--dark-horror", "--caption-mode", "sparse",
         "--expected-caption-ratio", "0.16"],
        capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


def q2(rep):
    g = next(g for g in rep["gates"] if g["id"] == "Q2")
    d = rep["improvements"]["dark_analysis"]
    return {"pass": g["pass"], "score": g["score"],
            "failed_checks": [(a["metric"], a["value"])
                              for a in g["acceptance"] if not a["pass"]],
            "scene_edge_change": d["scene_edge_change_adaptive"],
            "full_edge_change": d["edge_map_change_adaptive"],
            "scene_dist": d["scene_edge_change_dist"],
            "full_dist": d["full_edge_change_dist"],
            "verdict": d["verdict"], "all_passed": rep["passed"],
            "all_failed": rep["failed"]}


# ------------------------------------------------ توليد العينات
def make_samples():
    before = os.path.join(HERE, "قبل-Q2-20ث.mp4")
    after = os.path.join(HERE, "عينة-Q2-بعد-الإصلاح.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-t", "20",
         "-c", "copy", before])
    # دفع بطيء: zoompan من نسخة مكبرة 2x حتى لا يهتز، 1.00->1.10/20ث
    run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-t", "20", "-vf",
         "scale=1440:2560,zoompan=z='1+0.10*on/479'"
         ":x='iw/2-(iw/zoom/2)':y='ih*0.35-(ih/zoom*0.35)'"
         ":d=1:s=720x1280:fps=24,format=yuv420p",
         "-c:v", "libx264", "-crf", "18", "-preset", "medium",
         "-c:a", "copy", after])
    return before, after


def synth_video(path, kind, secs=8, fps=24, w=720, h=1280):
    """فاشل مقصود: جرافيك ميت (مشهد ثابت + كابشن يتغير = فخ متوسط
    الإطار الكامل) أو سواد حقيقي. صوت نغمة خافتة حتى لا يشتت Q3."""
    rng = np.random.default_rng(3)
    frames = []
    for i in range(secs * fps):
        if kind == "black":
            fr = np.clip(4 + rng.normal(0, 1, (h, w, 3)), 0, 255)
        else:
            g = np.tile(np.linspace(18, 34, h, dtype=np.float32)[:, None],
                        (1, w))
            fr = np.stack([g, g * 0.8, g * 1.1], axis=2)
            fr[300:800, 300:420] = (8, 8, 10)        # شكل ثابت
            fr[200:280, 480:560] = (90, 75, 55)      # مربع ثابت
            if (i // fps) % 2 == 0:                  # كابشن يظهر/يختفي
                fr[1000:1070, 80:640] = (25, 25, 28)
                n = 5 + (i // fps) % 4
                for b in range(n):
                    x = 120 + b * 60
                    fr[1020:1050, x:x + 34] = (235, 235, 235)
        frames.append(fr.astype(np.uint8))
    raw = np.stack(frames).tobytes()
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt",
         "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
         "-f", "lavfi", "-i", f"sine=frequency=180:duration={secs}",
         "-shortest", "-c:v", "libx264", "-crf", "18", "-preset",
         "veryfast", "-c:a", "aac", "-af", "volume=0.2", path],
        input=raw, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode()[-500:])


# ------------------------------------------------ وحدات على مصفوفات
def gate_q2():
    return [{"id": "Q1", "name": "تصدير", "pass": False, "score": 0,
             "acceptance": [{"metric": "black_frame_ratio", "value": 0.9,
                             "threshold": "<=0.35", "pass": False},
                            {"metric": "sharpness_lap_var_median",
                             "value": 1, "threshold": ">=80",
                             "pass": False}],
             "measured": {}, "proof": {}},
            {"id": "Q2", "name": "جرافيك", "pass": False, "score": 0,
             "acceptance": [
                 {"metric": "saturation_median", "value": 1,
                  "threshold": ">=2.5", "pass": False},
                 {"metric": "edge_density", "value": 0.001,
                  "threshold": "0.008..0.30", "pass": False},
                 {"metric": "edge_map_change", "value": 0.0004,
                  "threshold": ">=0.002", "pass": False},
                 {"metric": "contrast_std_median", "value": 5,
                  "threshold": ">=18", "pass": False}],
             "measured": {}, "proof": {}}]


def unit_frames(kind, n=24, h=384, w=216):
    frames = []
    for i in range(n):
        g = np.tile(np.linspace(10, 20, h, dtype=np.float32)[:, None],
                    (1, w))
        rgb = np.stack([g, g + 1, g + 3], axis=2)
        if kind == "alive":       # قمر يتحرك + جسد يتمايل (مشهد حي)
            cx = 40 + i * 4
            yy, xx = np.mgrid[0:h, 0:w]
            rgb[(xx - cx) ** 2 + (yy - 70) ** 2 < 20 ** 2] = (140, 145, 150)
            sway = int(5 * math.sin(i / 3))
            rgb[130:260, 80 + sway:140 + sway] = (12, 12, 14)
            rgb[130:260, 80 + sway:85 + sway] = (90, 35, 35)
        elif kind == "trap":      # مشهد ثابت + كابشن يتغير فقط
            rgb[90:220, 90:130] = (8, 8, 10)
            rgb[60:95, 150:185] = (95, 80, 58)
            if i % 2 == 0:
                for b in range(6):
                    rgb[305:325, 30 + b * 28:30 + b * 28 + 16] = 235
        elif kind == "dead":
            rgb[90:220, 90:130] = (8, 8, 10)
            rgb[60:95, 150:185] = (95, 80, 58)
        elif kind == "black":
            rgb[:] = 4
        frames.append(np.clip(rgb, 0, 255).astype(np.uint8))
    return np.stack(frames)


def unit_tests():
    for kind, want_pass, want_verdict in [
            ("alive", True, None), ("trap", False, None),
            ("dead", False, "dead_graphic"),
            ("black", False, "true_black")]:
        gates, dark = qi.correct_q1_q2(
            gate_q2(), rgb_frames=unit_frames(kind), dark_horror=True)
        g = gates[1]
        check(f"وحدة {kind}: Q2 {'تنجح' if want_pass else 'تفشل'} "
              f"رغم إعلان dark_horror",
              g["pass"] == want_pass,
              f"score={g['score']} verdict={dark['verdict']} "
              f"scene_edge={dark['scene_edge_change_adaptive']} "
              f"full_edge={dark['edge_map_change_adaptive']} "
              f"scene_dist={dark['scene_edge_change_dist']}")
        if want_verdict:
            check(f"وحدة {kind}: تصنيف {want_verdict}",
                  dark["verdict"] == want_verdict, dark["verdict"])
    # الفخ تحديدًا: متوسط الإطار الكامل فوق العتبة والمشهد صفر
    _, dark = qi.correct_q1_q2(gate_q2(), rgb_frames=unit_frames("trap"),
                               dark_horror=True)
    check("فخ الكابشن: متوسط كامل يخدع ووسيط مشهد يكشف",
          dark["full_edge_change_dist"]["mean"]
          >= qi.EDGE_CHANGE_DARK_MIN
          and dark["scene_edge_change_adaptive"]
          < qi.EDGE_CHANGE_DARK_MIN,
          f"full_mean={dark['full_edge_change_dist']['mean']} "
          f"scene_median={dark['scene_edge_change_adaptive']}")


def main():
    unit_tests()
    before, after = make_samples()
    dead = os.path.join(HERE, "فاشل-مقصود-جرافيك-ميت.mp4")
    black = os.path.join(HERE, "فاشل-مقصود-سواد-حقيقي.mp4")
    synth_video(dead, "dead")
    synth_video(black, "black")
    results = {}
    for label, path in [("قبل (نفس 20ث)", before), ("بعد الدفع", after),
                        ("ميت مقصود", dead), ("سواد مقصود", black)]:
        code, rep = quality(path)
        results[label] = {"file": os.path.basename(path), "exit": code,
                          "q2": q2(rep)}
        print(label, json.dumps(results[label]["q2"], ensure_ascii=False))
    b, a = results["قبل (نفس 20ث)"]["q2"], results["بعد الدفع"]["q2"]
    check("ملف قبل: Q2 فاشلة ببند تغيّر حواف المشهد",
          not b["pass"] and any(m == "edge_map_change_scene_adaptive"
                                for m, _ in b["failed_checks"]),
          f"score={b['score']} scene={b['scene_edge_change']}")
    check("ملف بعد: Q2 ناجحة 10 وكل Q1-Q7 ناجحة",
          a["pass"] and a["score"] == 10 and not a["all_failed"],
          f"scene={a['scene_edge_change']} passed={a['all_passed']}")
    check("تغيّر حواف المشهد ارتفع >=10x بالدفع",
          a["scene_edge_change"] >= 10 * max(b["scene_edge_change"], 1e-5),
          f"{b['scene_edge_change']} -> {a['scene_edge_change']}")
    for label in ("ميت مقصود", "سواد مقصود"):
        r = results[label]["q2"]
        check(f"ملف {label}: Q2 فاشلة رغم إعلان dark_horror",
              not r["pass"], f"score={r['score']} verdict={r['verdict']} "
              f"scene={r['scene_edge_change']}")
    # كونتاكت للعينة بعد
    run(["ffmpeg", "-v", "error", "-y", "-i", after, "-vf",
         "fps=1/5,scale=180:320,tile=4x1", "-frames:v", "1",
         os.path.join(HERE, "كونتاكت-عينة-Q2.jpg")])
    report = {"diagnosis": "Q2 fail real static graphics; mean/full-frame "
              "masked by sparse captions",
              "results": results,
              "tests": {"pass": PASS, "fail": FAIL}}
    with open(os.path.join(HERE, "تقرير-Q2.json"), "w",
              encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, "تقرير-Q2.txt"), "w",
              encoding="utf-8") as f:
        f.write("إصلاح Q2 — قبل/بعد واختبارات\n" + "=" * 50 + "\n"
                + "\n".join(LINES)
                + f"\n\nالمجموع: {PASS} ناجح، {FAIL} فاشل\n"
                + json.dumps(results, ensure_ascii=False, indent=1) + "\n")
    print(f"\nالمجموع: {PASS} ناجح، {FAIL} فاشل")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
