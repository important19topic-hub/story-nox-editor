#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مزامنة كاميرات 05 — أمر جاهز للربط بسطر واحد (Story Nox)
================================================================
المصدر: مكتبة البرومبتات Prompt 05 + تدقيق Q و01–16 (بند 05 جزئي):
«غير مدمجة في برنامج.py كأمر/زر، ولا اختبار خام كاميرتين حقيقيتين؛
الثقة موجودة والواجهة اليدوية API فقط.»

ما تضيفه هذه الوحدة فوق القائم (تحسين-مكتبة/ب/مزامنة-صوتية.py:
GCC-PHAT + ثقة مركبة + manual_offset لكاميرتين) دون لمسه:
 1) N كاميرات (>=2): كل كاميرا تُزامَن ضد المرجع، ولكل نتيجة ثقتها
    وحكمها وباقي محاذاة الفريم — لا تخمين صامت أبدًا.
 2) خطة وضع على خط زمني مشترك (قص بداية كل كاميرا + مدة مشتركة
    للكل) كاقتراح pending_review: applied=False دائمًا، لا إدراج
    آلي في مشروع ولا حذف ولا نشر.
 3) ثقة منخفضة لأي كاميرا = وضعها التلقائي محجوب صراحة، مع مسار
    تجاوز يدوي معلن لكل كاميرا (ثوانٍ أو فريمات) يُوسم manual.
 4) واجهتا ربط بسطر واحد للمنسق: CLI (أمر «مزامنة-كاميرات-05»)
    وhandle_request(payload) لطريق HTTP واحد؛ مفاتيح نشر/حذف/
    مدفوع/اعتماد ذاتي مرفوضة صراحة.
 5) تعويض drift قدرة opt-in صريحة فقط (drift_compensation=True
    أو --drift-compensation): تقدير ppm من نوافذ عبر الزمن وخطة
    pending في تعويض-drift-مزامنة-05.py. عند غياب opt-in السلوك
    والتقرير حرفيًا كما قبلها — لا مفتاح drift أصلًا.

حد صادق معلن: لا خام كاميرتين حقيقيتين موسوم في هذا المسار؛
البرهان على صوت مركب مولّد بإزاحات معروفة وضجيج وكسب مختلف
وتداخل جزئي. القبول الحقيقي يحتاج خامًا حقيقيًا ومراجعة بشرية.

الربط بسطر واحد (منسق، في برنامج.py):
  CLI:   "مزامنة-كاميرات-05": lambda a: _load("final_sync05",
         os.path.join(HERE,"مزامنة-كاميرات-05.py")).main(a)
  HTTP:  POST /api/prompt05/sync -> handle_request(body)
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
CORE_PATH = os.path.join(STUDIO, "تحسين-مكتبة", "ب", "مزامنة-صوتية.py")

# ثوابت مسماة بمصدرها
FRAME_TOLERANCE_FRAMES = 1        # مكتبة 05: ±1 فريم من الإزاحة الحقيقية
MIN_CAMERAS = 2                   # مكتبة 05: كاميرتان أو أكثر
DEFAULT_FPS = 25.0                # افتراضي الوحدة القائمة؛ يُعلن في التقرير
DEFAULT_MIN_OVERLAP_S = 1.0       # افتراضي الوحدة القائمة
FORBIDDEN_KEYS = ("publish", "نشر", "delete", "حذف", "paid", "مدفوع",
                  "auto_apply", "auto_delete", "self_approve", "اعتماد_ذاتي")


def _load_core():
    if not os.path.isfile(CORE_PATH):
        raise FileNotFoundError(f"وحدة المزامنة القائمة مفقودة: {CORE_PATH}")
    spec = importlib.util.spec_from_file_location("sync05_core", CORE_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["sync05_core"] = mod
    spec.loader.exec_module(mod)
    return mod


def _check_forbidden(payload):
    if isinstance(payload, dict):
        for k in payload:
            if str(k).strip().lower() in FORBIDDEN_KEYS:
                raise ValueError(f"مفتاح مرفوض صراحة في طلب مزامنة 05: {k!r} "
                                 "— لا نشر/حذف/مدفوع/اعتماد ذاتي من هذه الوحدة")


def _load_drift():
    path = os.path.join(HERE, "تعويض-drift-مزامنة-05.py")
    spec = importlib.util.spec_from_file_location("sync05_drift", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["sync05_drift"] = mod
    spec.loader.exec_module(mod)
    return mod


def sync_cameras(reference, others, fps=DEFAULT_FPS,
                 min_overlap=DEFAULT_MIN_OVERLAP_S, manual_offsets=None,
                 drift_compensation=False):
    """زامن كل كاميرا في others ضد reference.

    manual_offsets: {مسار_أو_فهرس: ثوانٍ} أو {..: {"frames": n}}.
    يعيد تقريرًا واحدًا: نتائج لكل كاميرا بثقتها، خطة وضع مشتركة
    اقتراحية، وحكم عام. لا يرفع لثقة منخفضة (تُحجب في التقرير)؛
    يرفع ValueError لمدخلات فاسدة/ملف بلا صوت.
    """
    if not reference or not isinstance(reference, str):
        raise ValueError("مرجع المزامنة مطلوب (مسار كاميرا مرجعية)")
    others = list(others or [])
    if 1 + len(others) < MIN_CAMERAS:
        raise ValueError(f"مزامنة 05 تحتاج {MIN_CAMERAS} كاميرات على الأقل؛ "
                         f"المعطى {1 + len(others)}")
    if isinstance(fps, bool) or not isinstance(fps, (int, float)) \
            or not math.isfinite(fps) or not 1 <= fps <= 240:
        raise ValueError(f"fps خارج النطاق الآمن [1,240]: {fps!r}")
    if not os.path.isfile(reference):
        raise ValueError(f"ملف المرجع غير موجود: {reference}")
    for o in others:
        if not isinstance(o, str) or not os.path.isfile(o):
            raise ValueError(f"ملف كاميرا غير موجود: {o!r}")
    if len(set([reference] + others)) != 1 + len(others):
        raise ValueError("كاميرات مكررة في طلب المزامنة — مرفوض بلا دمج صامت")
    manual_offsets = dict(manual_offsets or {})
    core = _load_core()

    results = []
    for i, other in enumerate(others):
        manual = None
        for key in (other, str(i), i):
            if key in manual_offsets:
                v = manual_offsets[key]
                manual = (float(v["frames"]) / fps
                          if isinstance(v, dict) and "frames" in v
                          else float(v))
                break
        r = core.sync(reference, other, fps=float(fps),
                      min_overlap=float(min_overlap), manual_offset=manual)
        r["فهرس"] = i + 1
        r["يدوي"] = manual is not None
        r["داخل_تسامح_فريم"] = bool(
            r["باقي_بعد_المحاذاة_ms"] <= FRAME_TOLERANCE_FRAMES * 1000.0 / fps)
        if drift_compensation is True:
            # opt-in صريح فقط؛ الخطة pending وapplied=False دائمًا،
            # والمحجوب معلن السبب ولا يغيّر خطة الوضع القائمة
            r["تعويض_drift"] = _load_drift().estimate_drift(
                reference, other, opt_in=True, fps=float(fps))
        results.append(r)

    # خطة وضع مشتركة: قص بداية كل كاميرا بحيث تصطف كلها، والمدة
    # المشتركة = أضيق تداخل بين الكل. كاميرا محجوبة الثقة تُستبعد
    # من الخطة وتُسمى، ولا تُسقط الباقي صامتًا.
    allowed = [r for r in results if r["وضع_تلقائي_مسموح"]]
    blocked = [r["أخرى"] for r in results if not r["وضع_تلقائي_مسموح"]]
    offsets = [0.0] + [r["إزاحة_محاذاة_فريم_ثانية"] for r in allowed]
    durations = ([results[0]["مدة_المرجع_ثانية"]]
                 + [r["مدة_الأخرى_ثانية"] for r in allowed])
    start = max(offsets)          # أحدث بداية محتوى على خط المرجع
    trims = [round(start - o, 4) for o in offsets]
    common = round(min(d - t for d, t in zip(durations, trims)), 4) \
        if durations else 0.0
    plan_clips = [{"كاميرا": reference, "دور": "مرجع",
                   "قص_بداية_ثانية": trims[0], "مدة_ثانية": common,
                   "موضع_خط_زمني_ثانية": 0.0}]
    for r, trim in zip(allowed, trims[1:]):
        plan_clips.append({
            "كاميرا": r["أخرى"], "دور": "يدوي" if r["يدوي"] else "تلقائي",
            "قص_بداية_ثانية": trim, "مدة_ثانية": common,
            "موضع_خط_زمني_ثانية": 0.0,
            "ثقة": r["ثقة"], "حكم_الثقة": r["حكم_الثقة"]})
    ok = not blocked and common > 0
    return {
        "prompt": "05",
        "ok": ok,
        "مرجع": reference,
        "fps": float(fps),
        "عدد_الكاميرات": 1 + len(others),
        "نتائج": results,
        "محجوبة_ثقة_منخفضة": blocked,
        "خطة_وضع": {
            "حالة": "pending_review",
            "applied": False,
            "requires_human_approval": True,
            "مدة_مشتركة_ثانية": common,
            "كليبات": plan_clips if common > 0 else [],
            "ملاحظة": ("اقتراح وضع فقط؛ لا إدراج آلي في مشروع. "
                       "المحجوبة تحتاج تجاوزًا يدويًا معلنًا أو خامًا أوضح."
                       if blocked else
                       "اقتراح وضع فقط؛ الاعتماد البشري قبل أي إدراج."),
        },
        "حدود": ["لا خام كاميرات حقيقية موسوم في هذا البرهان",
                 "الثقة المنخفضة تحجب الوضع ولا تُستبدل بتخمين"],
    }


def handle_request(payload):
    """واجهة HTTP بسطر ربط واحد: POST /api/prompt05/sync."""
    try:
        if not isinstance(payload, dict):
            raise ValueError("طلب مزامنة 05 يجب أن يكون كائن JSON")
        _check_forbidden(payload)
        rep = sync_cameras(payload.get("reference"), payload.get("others"),
                           fps=payload.get("fps", DEFAULT_FPS),
                           min_overlap=payload.get("min_overlap",
                                                   DEFAULT_MIN_OVERLAP_S),
                           manual_offsets=payload.get("manual_offsets"),
                           drift_compensation=(
                               payload.get("drift_compensation") is True))
        return {"ok": rep["ok"], "status": 200 if rep["ok"] else 422,
                "report": rep}
    except (ValueError, FileNotFoundError) as e:
        return {"ok": False, "status": 400, "error": str(e)}


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="مزامنة كاميرات 05 بالصوت (GCC-PHAT + ثقة + تجاوز يدوي)")
    ap.add_argument("reference")
    ap.add_argument("others", nargs="+")
    ap.add_argument("--fps", type=float, default=DEFAULT_FPS)
    ap.add_argument("--min-overlap", type=float, default=DEFAULT_MIN_OVERLAP_S)
    ap.add_argument("--manual-offset", action="append", default=[],
                    metavar="INDEX=SECONDS",
                    help="تجاوز يدوي لكاميرا بفهرسها في others (0-أساس)")
    ap.add_argument("--manual-frames", action="append", default=[],
                    metavar="INDEX=FRAMES")
    ap.add_argument("--drift-compensation", action="store_true",
                    help="opt-in صريح لتعويض drift (خطة pending فقط)")
    ap.add_argument("--out", default=None, help="اكتب التقرير JSON في هذا المسار")
    a = ap.parse_args(argv)
    manual = {}
    try:
        for item in a.manual_offset:
            k, v = item.split("=", 1)
            manual[k.strip()] = float(v)
        for item in a.manual_frames:
            k, v = item.split("=", 1)
            manual[k.strip()] = {"frames": int(v)}
        rep = sync_cameras(a.reference, a.others, fps=a.fps,
                           min_overlap=a.min_overlap, manual_offsets=manual,
                           drift_compensation=a.drift_compensation)
    except (ValueError, FileNotFoundError) as e:
        print(json.dumps({"ok": False, "خطأ": str(e)}, ensure_ascii=False))
        return 2
    text = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
