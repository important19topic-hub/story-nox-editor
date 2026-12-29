#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار إصلاح محاذاة الكلمات على النهائي الملتصق (قبل/بعد رقمي).

قبل: align_caption_words_v2 على نهائي تدريب مقصوص الصمت (جمل ملتصقة،
مقطع كلام واحد) مقابل بيان مرجعي معلوم التوقيت.
بعد: محاذاة-نهائي-ملتصق (جزر كلمات / مراسٍ جمل / فك التصاق) مدمجة
في البرنامج النهائي نفسه. تشغيل: python3 اختبار-محاذاة-نهائي-ملتصق.py
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import math
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")
TRAIN = os.path.join(STUDIO, "جولة-غراف-وتمديد-وجلد")

results = []


def load(key, path):
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def check(name, ok, detail=""):
    results.append({"check": name, "pass": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))


sp = load("t_spliced", os.path.join(FINAL, "محاذاة-نهائي-ملتصق.py"))
v2 = load("t_v2", os.path.join(FINAL, "تحسين-كابشن-محاذاة.py"))
prog = load("t_prog", os.path.join(FINAL, "برنامج.py"))

script = open(os.path.join(TRAIN, "سكربت-المحفوظ.txt"), encoding="utf-8").read()
manifest = read_json(os.path.join(TRAIN, "بيان-مرجعي.json"))
truth = [{"word": w["word"], "start": w["timeline_start"],
          "end": w["timeline_end"]}
         for km in manifest["kept_map"] for w in km["words"]]
final_video = os.path.join(TRAIN, "نهائي-التدريب.mp4")
summary = {"truth_words": len(truth)}

# ---- قبل: المحاذاة العالمية على النهائي الملتصق
old_words, old_meta = v2.align_caption_words_v2(audio_path=final_video,
                                                script_text=script)
old_err = v2.alignment_errors(old_words, truth)
old_stats = sp.timing_stats(old_words)
summary["before_v2"] = {"errors": old_err, "stats": old_stats,
                        "speech_segments": old_meta["speech_segments"]}
check("قبل: المشكلة موجودة (MAE بداية >0.5ث على الملتصق)",
      old_err["start_mae"] > 0.5, f"MAE={old_err['start_mae']}ث")
check("قبل: كلمات ملتصقة موجودة (فجوة <20ms)",
      old_stats["glued_lt_20ms"] > 0, f"ملتصق={old_stats['glued_lt_20ms']}")

# ---- بعد: جزر كلمات
new_words, meta = sp.align_caption_words_spliced(audio_path=final_video,
                                                 script_text=script)
new_err = v2.alignment_errors(new_words, truth)
new_stats = sp.timing_stats(new_words)
summary["after_islands"] = {"method": meta["method"], "errors": new_err,
                            "stats": new_stats,
                            "islands": meta.get("islands"),
                            "threshold_db": meta.get("threshold_db"),
                            "timing_repair": meta["timing_repair"]}
check("بعد: MAE بداية <0.08ث (كان >1ث)",
      new_err["start_mae"] < 0.08,
      f"{old_err['start_mae']} ← {new_err['start_mae']}ث")
check("بعد: p90 خطأ البداية <0.15ث", new_err["start_p90"] < 0.15,
      f"p90={new_err['start_p90']}ث أقصى={new_err['start_max']}ث")
check("بعد: صفر تداخل وصفر التصاق وفجوة دنيا >=20ms",
      new_stats["overlaps"] == 0 and new_stats["glued_lt_20ms"] == 0
      and new_stats["min_gap_s"] >= 0.02, json.dumps(new_stats, ensure_ascii=False))

# ---- بعد: مراسٍ جمل من المشروع نفسه (حدود كليبات فعلية لا مفترضة:
# كليب 12 مدته 4.35 لا 4.85، وافتراض مدة ثابتة يزيح كل ما بعده)
keeps = [s for s in manifest["segments"] if s["decision"] == "keep"]
project, _kind, _warn = prog.load_project(
    os.path.join(TRAIN, "مشروع-التدريب.json"))
lines_script = "\n".join(s["text"] for s in keeps)
anchors = sp.sentence_anchors_from_project(project, lines_script)
anch_words, anch_meta = sp.align_caption_words_spliced(
    audio_path=final_video, script_text=script, anchors=anchors)
anch_err = v2.alignment_errors(anch_words, truth)
anch_stats = sp.timing_stats(anch_words)
summary["after_anchored"] = {"method": anch_meta["method"],
                             "errors": anch_err, "stats": anch_stats}
check("مراسٍ جمل: MAE بداية <0.08ث وصفر تداخل/التصاق",
      anch_meta["method"] == "sentence_anchored_islands"
      and anch_err["start_mae"] < 0.08 and anch_stats["overlaps"] == 0
      and anch_stats["glued_lt_20ms"] == 0,
      f"MAE={anch_err['start_mae']}ث مراسٍ={anch_meta.get('anchors')}")

check("مراسٍ من مشروع التدريب (17 كليبًا = 17 سطرًا)",
      anchors is not None and len(anchors) == 17,
      f"مراسٍ={len(anchors) if anchors else None}")
check("لا مراسٍ مخمّنة لسكربت سطر واحد بلا تغطية كابشن",
      sp.sentence_anchors_from_project(project, script) is None)

# ---- فك تداخل ملف كلمات عبر البرنامج النهائي نفسه (_load_words)
with tempfile.TemporaryDirectory() as td:
    wp = os.path.join(td, "كلمات-متداخلة.json")
    json.dump({"words": [
        {"word": "الباب", "start": 0.0, "end": 0.9},
        {"word": "يتحرك", "start": 0.5, "end": 1.4},
        {"word": "وحده", "start": 1.4, "end": 2.0}]},
        open(wp, "w", encoding="utf-8"), ensure_ascii=False)
    fixed, info = prog._load_words(wp, project)
    st = sp.timing_stats(fixed)
    summary["file_repair"] = {"words": fixed, "repair": info["timing_repair"]}
    check("ملف كلمات متداخل/ملتصق يُفكّ بلا تحريك البدايات",
          st["overlaps"] == 0 and st["glued_lt_20ms"] == 0
          and [w["start"] for w in fixed] == [0.0, 0.5, 1.4],
          json.dumps(st, ensure_ascii=False))

# ---- تناسبي ملتصق بالبناء يُفكّ أيضًا
small, _k, _w = prog.load_project(os.path.join(FINAL, "عينة", "مشروع-صغير.json"))
prop_words, prop_info = prog._load_words(None, small)
pst = sp.timing_stats(prop_words)
check("كابشن تناسبي: صفر التصاق بعد الفك",
      pst["glued_lt_20ms"] == 0 and pst["overlaps"] == 0,
      json.dumps(pst, ensure_ascii=False))

# ---- رجوع آمن: صوت بلا جزر معقولة لا يُخترع له توقيت جزري
silence = np.zeros(16000 * 3, dtype=np.float32)
out, smeta = sp.align_words_islands(["كلمة"] * 6, silence)
check("صمت: الجزر مرفوضة معلنة (رجوع v2 لا اختراع)",
      out is None and "rejected" in smeta, smeta.get("rejected", ""))
tone = (0.3 * np.sin(2 * np.pi * 200 * np.arange(16000 * 4) / 16000)
        ).astype(np.float32)
out2, tmeta = sp.align_words_islands(["كلمة"] * 8, tone)
check("نغمة متصلة بلا فجوات: الجزر مرفوضة معلنة",
      out2 is None and "rejected" in tmeta,
      f"جزر={tmeta.get('islands')} نسبة={tmeta.get('island_ratio')}")

passed = sum(1 for r in results if r["pass"])
summary["checks"] = results
summary["passed"] = f"{passed}/{len(results)}"
with open(os.path.join(HERE, "نتائج-اختبار-محاذاة-ملتصق.json"), "w",
          encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
print(f"\n{passed}/{len(results)} ناجحة")
sys.exit(0 if passed == len(results) else 1)
