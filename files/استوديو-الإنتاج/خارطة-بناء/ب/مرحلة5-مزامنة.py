#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرحلة 5 — مزامنة كاميرات بارتباط صوتي، إزاحة تلقائية، ثقة دائمًا،
ضمن فريم واحد. يبني على تحسين-مكتبة/ب/مزامنة-صوتية.py (GCC-PHAT)
دون تعديله، ويضيف ما كان ناقصًا لتعريف الإنجاز:
 - ثقة رقمية دائمًا حتى في التجاوز اليدوي (تُقاس بالارتباط المطبّع عند
   الإزاحة اليدوية نفسها، فلا يمر يدوي خاطئ بصمت).
 - وضع مطبَّق فقط عند ثقة كافية؛ المنخفضة تعيد وضعًا مقترحًا موسومًا
   غير مطبَّق (لا وضع تلقائي صامت).
 - ضمان فريم: الباقي بعد محاذاة الفريم ≤ نصف فريم بالتقريب، ويُفحص.
 - مزامنة كاميرات متعددة ضد مرجع واحد دفعة واحدة.
تعريف الإزاحة: موجبة = الأخرى بدأت التسجيل بعد المرجع.
"""
import importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_sync = None
def sync_mod():
    global _sync
    if _sync is None:
        _sync = _load("مزامنة_ب", os.path.join(
            STUDIO, "تحسين-مكتبة", "ب", "مزامنة-صوتية.py"))
    return _sync


def _measured_confidence(ref, other, offset_s, fps=25.0):
    """ثقة مقاسة حول إزاحة يدوية: أفضل ارتباط مطبّع ضمن ±فريم واحد
    منها (إزاحة يدوية بالفريمات تختلف عن الحقيقية حتى نصف فريم،
    والارتباط عند العينة بالضبط ينهار مع محتوى عالي التردد).
    يعيد أيضًا انحراف أفضل نقطة عن اليدوية بالملي ثانية."""
    m = sync_mod()
    a, b = m.decode_mono(ref), m.decode_mono(other)
    center = int(round(offset_s * m.SR))
    span = int(round(m.SR / fps))
    best_nc, best_lag, overlap = -1.0, center, 0.0
    for lag in range(center - span, center + span + 1, 8):
        nc, ov = m._norm_corr_at(a, b, lag)
        if nc > best_nc:
            best_nc, best_lag, overlap = nc, lag, ov
    conf = round(min(1.0, max(0.0, best_nc)), 3)
    dev_ms = round(abs(best_lag - center) / m.SR * 1000, 2)
    return conf, round(best_nc, 4), round(overlap, 3), dev_ms


def sync_cameras(ref, other, fps=25.0, min_overlap=1.0,
                 manual_offset=None, manual_frames=None):
    """مزامنة كاميرتين. الثقة موجودة في كل الحالات (تلقائي/يدوي/منخفضة)."""
    if manual_frames is not None:
        manual_offset = manual_frames / fps
    m = sync_mod()
    rep = m.sync(ref, other, fps=fps, min_overlap=min_overlap,
                 manual_offset=manual_offset)
    if manual_offset is not None:
        conf, nc, overlap, dev = _measured_confidence(
            ref, other, manual_offset, fps=fps)
        rep["ثقة"] = conf
        rep["ارتباط_مطبّع"] = nc
        rep["تداخل_ثانية"] = overlap
        rep["انحراف_أفضل_ارتباط_عن_اليدوي_ms"] = dev
        rep["حكم_الثقة"] = ("يدوي_مؤكد_بالارتباط" if conf >= 0.4
                            else "يدوي_مشكوك_فيه_ارتباط_منخفض")
        # يدوي مشكوك فيه لا يُطبَّق تلقائيًا أيضًا: يبقى قرارًا معلنًا
        rep["وضع_تلقائي_مسموح"] = bool(
            conf >= 0.4 and rep["وضع"]["مدة_مشتركة_ثانية"] > 0)
    assert rep["ثقة"] is not None, "ثقة مفقودة — مخالفة تعريف مرحلة 5"
    frame_ms = 1000.0 / fps
    rep["ضمن_فريم"] = rep["باقي_بعد_المحاذاة_ms"] <= frame_ms
    rep["ضمن_نصف_فريم"] = rep["باقي_بعد_المحاذاة_ms"] <= frame_ms / 2 + 0.01
    rep["وضع_مطبَّق"] = rep["وضع"] if rep["وضع_تلقائي_مسموح"] else None
    rep["سبب_عدم_التطبيق"] = (None if rep["وضع_تلقائي_مسموح"] else
                               f"ثقة {rep['ثقة']} ({rep['حكم_الثقة']}) — "
                               "لا وضع تلقائي، يلزم تجاوز يدوي واعٍ")
    return rep


def sync_many(ref, others, fps=25.0, min_overlap=1.0):
    """كاميرات متعددة ضد مرجع: كل واحدة بإزاحة وثقة ووضع مستقل."""
    results = []
    for o in others:
        try:
            results.append(sync_cameras(ref, o, fps=fps,
                                        min_overlap=min_overlap))
        except (ValueError, FileNotFoundError) as e:
            results.append({"أخرى": o, "خطأ": str(e), "ثقة": 0.0,
                            "حكم_الثقة": "فشل_كشف",
                            "وضع_تلقائي_مسموح": False, "وضع_مطبَّق": None})
    return {"مرجع": ref, "fps": fps, "كاميرات": results,
            "كلها_قابلة_للوضع": all(r["وضع_تلقائي_مسموح"] for r in results)}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="مرحلة 5: مزامنة كاميرات")
    ap.add_argument("ref"); ap.add_argument("others", nargs="+")
    ap.add_argument("--fps", type=float, default=25.0)
    ap.add_argument("--manual-offset", type=float, default=None)
    ap.add_argument("--manual-frames", type=int, default=None)
    a = ap.parse_args()
    if len(a.others) == 1:
        rep = sync_cameras(a.ref, a.others[0], fps=a.fps,
                           manual_offset=a.manual_offset,
                           manual_frames=a.manual_frames)
    else:
        rep = sync_many(a.ref, a.others, fps=a.fps)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    ok = rep.get("وضع_تلقائي_مسموح", rep.get("كلها_قابلة_للوضع"))
    sys.exit(0 if ok else 1)
