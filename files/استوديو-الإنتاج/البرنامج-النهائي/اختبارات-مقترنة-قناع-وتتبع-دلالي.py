#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: قناع-وتتبع-وبيرول.py + تتبع-وبيرول-دلالي.py.

قناع/كروما على فريمات مركبة، تتبع قالب متحرك، مكتبة B-roll مؤقتة
بفهرس تراخيص (موثق/غير موثق/ملف مفقود)، واعتماد صريح وحده طريق
الإدراج. دلالي: تطبيع/تجذير/توسيع مفاهيم واقتراح من المكتبة نفسها.
لا إدراج آلي في أي اختبار.
"""
import importlib.util
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def raises(fn, exc=Exception):
    try:
        fn()
    except exc:
        return True
    except Exception:
        return False
    return False


mk = load("paired_mask", "قناع-وتتبع-وبيرول.py")
sm = load("paired_semantic", "تتبع-وبيرول-دلالي.py")
check("استيراد الوحدتين وواجهتهما",
      all(hasattr(mk, f) for f in ("render_mask", "chroma_key",
                                   "suggest_broll", "approve_broll_proposal"))
      and all(hasattr(sm, f) for f in ("track_robust_frames",
                                       "suggest_broll_semantic",
                                       "expand_sentence")))

# قناع وكروما
spec = mk.MaskSpec(shape="rect",
                   keyframes=[mk.MaskKeyframe(t=0, cx=0.5, cy=0.5,
                                              w=0.4, h=0.4, feather=0.0)])
alpha = mk.render_mask(100, 80, spec, t=0.0)
check("قناع: ألفا مركزية عالية وحافة صفرية",
      alpha.shape == (80, 100) and alpha[40, 50] > 0.9
      and alpha[0, 0] < 0.05, f"center={alpha[40, 50]:.2f}")
frame = np.full((80, 100, 3), 200, np.uint8)
applied = mk.apply_mask(frame, alpha, background=(0, 0, 0))
check("قناع: التطبيق يبقي المركز ويعتم الحافة",
      applied[40, 50].mean() > 180 and applied[0, 0].mean() < 20)

green = np.zeros((40, 40, 3), np.uint8)
green[:] = (0, 255, 0)
green[10:30, 10:30] = (200, 30, 30)
ck = mk.chroma_key(green)
check("كروما: الأخضر شفاف والموضوع معتم",
      ck["alpha"][0, 0] < 0.1 and ck["alpha"][20, 20] > 0.9,
      str(ck["stats"]["transparent_frac"]))
check("كروما: فلتر ffmpeg يحمل اللون والتسامح",
      "chromakey" in mk.chroma_ffmpeg_filter()
      and "0x00ff00" in mk.chroma_ffmpeg_filter())

check("IoU: متداخل جزئيًا ثلث ومنفصل صفر",
      abs(mk.iou((0, 0, 1, 1), (0.5, 0, 1.5, 1)) - 1 / 3) < 1e-6
      and mk.iou((0, 0, 1, 1), (2, 2, 3, 3)) == 0.0)
check("تطبيع عربي يزيل التشكيل ويوحد الهمزة/التاء",
      mk.normalize_ar("الإضاءةُ") == "الاضاءه")

# تتبع قالب متحرك (الوحدتان)
rng = np.random.default_rng(3)
bg = rng.integers(20, 70, (90, 120, 3), dtype=np.uint8)
patch = rng.integers(140, 255, (20, 24, 3), dtype=np.uint8)
frames = []
for i in range(10):
    f = bg.copy()
    x = 10 + 5 * i
    f[30:50, x:x + 24] = patch
    frames.append(f)
init = (10 / 120, 30 / 90, 24 / 120, 20 / 90)
tr = mk.track_template_frames(frames, init, fps=10)
last = tr["samples"][-1]["box_rel"]
check("تتبع قالب: الصندوق الأخير تحرك يمينًا مع الرقعة",
      last[0] > init[0] + 0.2, f"x {init[0]:.2f}->{last[0]:.2f}")
tr2 = sm.track_robust_frames(frames, init, fps=10)
last2 = tr2["samples"][-1]["box_rel"]
check("تتبع دلالي قوي: يلحق الرقعة أيضًا",
      last2[0] > init[0] + 0.15, f"x {init[0]:.2f}->{last2[0]:.2f}")
check("تتبع: بلا إطارات خطأ صريح",
      raises(lambda: sm.track_robust_frames(
          np.zeros((0, 90, 120, 3), np.uint8), init), ValueError))

# دلالي نقي
check("دلالي: تجذير يزيل أداة التعريف",
      sm.stem_ar("البيت") == "بيت" and sm.stem_ar("الكتاب") == "كتاب")
exp = sm.expand_sentence("دخل البيت ليلا")
check("دلالي: توسيع مفاهيم بأدلة معلنة",
      "بيت" in exp and exp["بيت"]["weight"] == 1.0
      and bool(exp["بيت"]["evidence"]), str(sorted(exp)[:5]))

# مكتبة مؤقتة بفهرس تراخيص
with tempfile.TemporaryDirectory() as td:
    lib = os.path.join(td, "lib")
    os.makedirs(os.path.join(lib, "05-التراخيص-والمصادر"))
    os.makedirs(os.path.join(lib, "فيديو"))
    with open(os.path.join(lib, "فيديو", "باب-مظلم.mp4"), "wb") as f:
        f.write(b"fake")
    with open(os.path.join(lib, "فيديو", "مجهول.mp4"), "wb") as f:
        f.write(b"fake")
    index = (
        "الاسم: باب-مظلم.mp4\nالمكان: فيديو\nالوظيفة: باب بيت مظلم ليلا\n"
        "المصدر: Pexels\nالرابط: https://example.invalid/1\n"
        "الترخيص: رخصة Pexels استخدام مجاني شخصي وتجاري\n"
        "المواصفات: 720×1280، 5.0 ثانية\n\n"
        "الاسم: مجهول.mp4\nالمكان: فيديو\nالوظيفة: باب مظلم\n"
        "المصدر: مجهول\nالرابط: https://example.invalid/2\n"
        "الترخيص: غير مذكور\nالمواصفات: 720×1280، 4.0 ثانية\n\n"
        "الاسم: غائب.mp4\nالمكان: فيديو\nالوظيفة: باب مظلم\n"
        "المصدر: Pexels\nالرابط: https://example.invalid/3\n"
        "الترخيص: رخصة Pexels استخدام مجاني شخصي وتجاري\n"
        "المواصفات: 720×1280، 4.0 ثانية\n")
    with open(os.path.join(lib, "05-التراخيص-والمصادر",
                           "فهرس-البيرول-والموشن.txt"),
              "w", encoding="utf-8") as f:
        f.write(index)

    assets = mk.parse_broll_index(lib)
    by_name = {a["name"]: a for a in assets}
    check("بيرول: فهرس يُقرأ والموثق الموجود وحده license_verified",
          len(assets) == 3
          and by_name["باب-مظلم.mp4"]["license_verified"] is True
          and by_name["مجهول.mp4"]["license_verified"] is False
          and by_name["غائب.mp4"]["license_verified"] is False)
    check("بيرول: فهرس مفقود خطأ صريح",
          raises(lambda: mk.parse_broll_index(td), FileNotFoundError))

    sug = mk.suggest_broll("فتح باب البيت المظلم ليلا", library_root=lib)
    check("بيرول: اقتراحات موثقة الترخيص فقط افتراضيًا",
          bool(sug) and all(s.get("license_verified") for s in sug),
          f"suggestions={len(sug)}")
    if sug:
        check("بيرول: بلا اعتماد صريح إدراج مرفوض",
              raises(lambda: mk.approve_broll_proposal(sug[0]),
                     PermissionError))
        plan = mk.approve_broll_proposal(sug[0], explicit=True, start=2.0)
        check("بيرول: اعتماد صريح يرجع خطة إدراج فقط لا تعديل مشروع",
              plan["approved"] is True
              and plan["clip"]["start"] == 2.0
              and "خطة فقط" in plan["note"])
    check("بيرول: اعتماد أصل غير موثق مرفوض حتى صراحة",
          raises(lambda: mk.approve_broll_proposal(
              {"license_verified": False, "asset_path": "x.mp4",
               "asset_name": "x.mp4"}, explicit=True), ValueError))

    sug2 = sm.suggest_broll_semantic("باب بيت مظلم", library_root=lib)
    check("دلالي: اقتراح من المكتبة المؤقتة نفسها",
          isinstance(sug2, list), f"suggestions={len(sug2)}")

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
