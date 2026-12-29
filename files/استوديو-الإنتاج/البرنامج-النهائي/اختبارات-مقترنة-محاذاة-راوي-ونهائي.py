#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: محاذاة-راوي-واقعي.py + محاذاة-نهائي-ملتصق.py
+ محاولات-وغراف-معزول.py (كانت مقترنة بألوان غراف فقط؛ هنا كشف
محاولات معادة فعلي: تكرار قريب/نفي/لازمة بعيدة/تقييم موسوم/منحنى).

تغطية: استيراد، سلوك أساسي (اقتراحات صمت باعتماد فقط، مقاييس توقيت،
إصلاح توقيت ملتصق، محاذاة على نغمة مركبة)، وحالات فشل (صمت كامل،
نص فارغ، بلا صوت). لا حذف آلي ولا قص فعلي في أي اختبار.
"""
import importlib.util
import os
import sys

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


# ================= محاذاة-راوي-واقعي.py =================
r = load("paired_realistic", "محاذاة-راوي-واقعي.py")
check("راوي: استيراد وواجهة معلنة",
      all(hasattr(r, f) for f in ("align_samples", "propose_silence_cuts",
                                  "timing_metrics", "enhance_for_alignment")))

sr = 16000
sig = np.zeros(sr * 3)
sig[sr:2 * sr] = 0.5 * np.sin(2 * np.pi * 200 * np.arange(sr) / sr)
cuts, info = r.propose_silence_cuts(sig)
check("راوي: اقتراحا قص لصمت الطرفين", len(cuts) == 2, str(len(cuts)))
check("راوي: كل اقتراح باعتماد بشري وبلا حذف آلي",
      all(c["auto_delete"] is False and c["needs_human_approval"] is True
          for c in cuts))
check("راوي: القص المقترح يبقي هامشًا من كل جهة",
      all(c["proposed_cut"]["start"] > c["start"]
          and c["proposed_cut"]["end"] < c["end"] for c in cuts))
check("راوي: لا اقتراح داخل الكلام نفسه",
      all(c["proposed_cut"]["end"] <= 1.0 or c["proposed_cut"]["start"] >= 2.0
          for c in cuts))

cuts_sil, _ = r.propose_silence_cuts(np.zeros(sr))
check("راوي: صمت كامل بلا اقتراحات قص (لا اختراع كلام)", cuts_sil == [])

tm = r.timing_metrics([{"start": 0.0, "end": 1.0}, {"start": 1.0, "end": 2.0}],
                      [{"start": 0.1, "end": 1.1}, {"start": 0.9, "end": 2.0}])
check("راوي: مقاييس توقيت دقيقة", abs(tm["mae_start_s"] - 0.1) < 1e-9
      and tm["within_100ms"] == 1.0 and tm["overlap"] == 0, str(tm))

words, meta = r.align_samples("", sig)
check("راوي: نص فارغ يرجع فارغًا مع سبب معلن لا توقيت مخترع",
      words == [] and "fallback_reason" in meta, str(meta.get("method")))

enh = r.enhance_for_alignment(sig)
arr = enh[0] if isinstance(enh, tuple) else enh
check("راوي: تحسين المحاذاة يبقي الطول وقيمًا منتهية",
      len(arr) == len(sig) and np.isfinite(np.asarray(arr, dtype=float)).all())

# محاذاة فعلية على كلام مركّب قصير من مولّد الوحدة نفسه
try:
    made = r.make_realistic(seed=424242, sentences=["فتح الباب ببطء", "ثم سمع صوتا"])
    aligned, ameta = r.align_samples(made["script"],
                                     np.asarray(made["realistic"], dtype=float))
    starts = [w["start"] for w in aligned]
    check("راوي: محاذاة مركبة ترجع كلمات مرتبة زمنيًا",
          len(aligned) == len(made["words_ref"]) and starts == sorted(starts)
          and all(w["end"] >= w["start"] for w in aligned),
          f"words={len(aligned)} method={ameta.get('method')}")
    mae = r.timing_metrics(aligned, made["words_ref"])["mae_start_s"]
    check("راوي: خطأ بداية المحاذاة المركبة ضمن 0.35ث",
          mae <= 0.35, f"mae_start={mae:.3f}s")
except Exception as e:  # فشل صريح لا تخطي صامت
    check("راوي: محاذاة مركبة ترجع كلمات مرتبة زمنيًا", False,
          f"{type(e).__name__}: {e}")

# ================= محاذاة-نهائي-ملتصق.py =================
s = load("paired_spliced", "محاذاة-نهائي-ملتصق.py")
check("ملتصق: استيراد وواجهة معلنة",
      all(hasattr(s, f) for f in ("repair_word_timing", "timing_stats",
                                  "align_words_islands",
                                  "align_caption_words_spliced")))

stats = s.timing_stats([{"start": 0.0, "end": 0.5}, {"start": 0.4, "end": 1.0}])
check("ملتصق: كشف التداخل في الإحصاء", stats["overlaps"] == 1
      and stats["min_gap_s"] < 0, str(stats))

orig = [{"word": "أ", "start": 0.0, "end": 0.5},
        {"word": "ب", "start": 0.4, "end": 0.45}]
fixed, rep = s.repair_word_timing([dict(w) for w in orig], duration=2.0)
check("ملتصق: الإصلاح يزيل التداخل ويحقق حدًا أدنى للمدة",
      rep["after"]["overlaps"] == 0 and rep["after"]["min_dur_s"] >= 0.08
      and fixed[0]["end"] <= fixed[1]["start"], str(fixed))
check("ملتصق: الإصلاح لا يتجاوز مدة النهائي",
      all(w["end"] <= 2.0 for w in fixed))

fixed_empty, rep_empty = s.repair_word_timing([])
check("ملتصق: قائمة فارغة ترجع فارغة بلا انهيار",
      fixed_empty == [] and rep_empty["after"]["count"] == 0)

isl, imeta = s.align_words_islands(["مرحبا"], np.zeros(sr))
check("ملتصق: صمت كامل يُرفض صراحة (None + سبب) لا توقيت مخترع",
      isl is None and bool(imeta.get("rejected")), str(imeta.get("rejected")))

check("ملتصق: بلا صوت خطأ صريح",
      raises(lambda: s.align_caption_words_spliced(script_text="مرحبا"),
             ValueError))
check("ملتصق: مراسٍ من مشروع فارغ ترجع None لا مراسٍ مخترعة",
      s.sentence_anchors_from_project({"clips": []}, "مرحبا بالعالم") is None)

# ============================================================ محاولات معادة وغراف معزول
ret = load("paired_retakes", "محاولات-وغراف-معزول.py")
check("محاولات: استيراد وواجهة معلنة",
      all(hasattr(ret, n) for n in ("detect_retakes", "pair_similarity",
                                    "evaluate_labeled", "normalize_curves",
                                    "curve_value", "normalize")))
same = ret.detect_retakes([
    {"start": 0, "end": 2, "text": "فتحت باب الغرفة ببطء وسمعت صوت خطوات"},
    {"start": 2.8, "end": 4.8,
     "text": "فتحت باب الغرفة ببطء وسمعت صوت خطوات"}])
check("محاولات: تكرار قريب اقتراح قص الأولى فقط باعتماد بشري",
      len(same["proposals"]) == 1
      and same["proposals"][0]["cut"] == {"start": 0.0, "end": 2.0}
      and same["proposals"][0]["keep"] == "الأخيرة"
      and same["auto_delete"] is False
      and same["proposals"][0]["needs_human_approval"] is True)
neg = ret.pair_similarity("فتحت باب الغرفة ببطء", "ما فتحت باب الغرفة ببطء")
check("محاولات: اختلاف النفي يعاقَب رغم تطابق الكلمات فلا قص",
      neg["score"] < 0.6 and any("نفي" in x for x in neg["penalties"])
      and ret.detect_retakes([
          {"start": 0, "end": 2, "text": "فتحت باب الغرفة ببطء"},
          {"start": 2.8, "end": 4.8,
           "text": "ما فتحت باب الغرفة ببطء"}])["proposals"] == [])
far = ret.detect_retakes([
    {"start": 0, "end": 2, "text": "سمعت صوت يناديني من الغرفة"},
    {"start": 62, "end": 64, "text": "سمعت صوت يناديني من الغرفة"}])
check("محاولات: تكرار بعيد لازمة محتملة علم مراجعة لا اقتراح قص",
      far["proposals"] == [] and len(far["review_flags"]) == 1
      and far["review_flags"][0]["action"] == "review")
prefix = ret.detect_retakes([
    {"start": 0, "end": 1.5, "text": "فتحت الباب وشفت"},
    {"start": 2.1, "end": 5, "text": "فتحت الباب وشفت ظل واقف عند السلم"}])
check("محاولات: بداية ناقصة تكتمل في التالية تُقترح قصّها",
      len(prefix["proposals"]) == 1
      and prefix["proposals"][0]["type"] == "محاولة ناقصة")
check("محاولات: جمل تالفة/فارغة تُنقّى بلا اقتراح مخترع",
      ret.detect_retakes([])["proposals"] == []
      and ret.detect_retakes([{"start": 5, "end": 1, "text": "مقلوب"},
                              {"text": "بلا توقيت"}, "ليس dict",
                              {"start": 0, "end": 1, "text": ""}]
                             )["sentences"] == 0)
ev = ret.evaluate_labeled()
check("محاولات: المجموعة الموسومة الداخلية بلا إنذار كاذب ولا فوات",
      ev["pairs"] == 32 and ev["fp"] == 0 and ev["fn"] == 0
      and ev["precision"] == 1.0 and ev["recall"] == 1.0,
      f"tp={ev['tp']} tn={ev['tn']}")
check("محاولات: تطبيع يوحّد الهمزة والتاء والأرقام العربية",
      ret.normalize("إلى الغرفةِ ٣") == "الي الغرفه 3")
curves = ret.normalize_curves({"x": {"property": "x", "points": [
    {"t": 4, "value": 80}, {"t": 0, "value": 0}]}})
check("غراف معزول: منحنى يُرتّب زمنيًا وقيمته الوسطى محسوبة",
      [pt["t"] for pt in curves["x"]["points"]] == [0.0, 4.0]
      and ret.curve_value(curves, "x", 2.0) == 40.0)

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
