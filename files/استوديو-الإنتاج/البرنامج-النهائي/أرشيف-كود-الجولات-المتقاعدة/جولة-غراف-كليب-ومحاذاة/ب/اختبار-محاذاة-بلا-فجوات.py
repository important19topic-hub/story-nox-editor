#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار محاذاة بلا فجوات: قبل (جزر حالية + v2) / بعد (بوابة فجوات:
جزر مُصلحة أو أنوية مقاطع) على مركّب متصل وبفجوات بثلاث بذور
(تطوير/محتجزة/ثالثة لم تُمس أثناء الضبط) + عينة الملتصق السابقة.
تشغيل: python3 اختبار-محاذاة-بلا-فجوات.py  (يكتب نتائج-الاختبار.json)"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import os
import sys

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
    print(("PASS " if ok else "FAIL ") + name
          + (f" — {detail}" if detail else ""))


cont = load("t_cont", os.path.join(FINAL, "محاذاة-بلا-فجوات.py"))
sp = load("t_sp", os.path.join(FINAL, "محاذاة-نهائي-ملتصق.py"))
v2 = load("t_v2", os.path.join(FINAL, "تحسين-كابشن-محاذاة.py"))
fix = load("t_fix", os.path.join(FINAL, "إصلاح-صوت-وكابشن.py"))

script = open(os.path.join(HERE, "سكربت.txt"), encoding="utf-8").read()
words = script.split()
summary = {}

for suffix, label in (("", "تطوير"), ("-محتجزة", "محتجزة"),
                      ("-ثالثة", "ثالثة")):
    for kind in ("بلا-فجوات", "بفجوات"):
        ref = read_json(os.path.join(
            HERE, f"مرجع-{kind}{suffix}.json"))["words"]
        audio = os.path.join(HERE, f"عينة-{kind}{suffix}.wav")
        samples = fix.decode_audio_mono_16k(audio)
        old_isl, old_meta = sp.align_caption_words_spliced(
            audio_path=audio, script_text=script)
        old_v2 = v2.align_words_spectral_dp(words, samples)
        new, meta = cont.align_caption_words_continuous(
            audio_path=audio, script_text=script)
        e_old = v2.alignment_errors(old_isl, ref)
        e_v2 = v2.alignment_errors(old_v2, ref)
        e_new = v2.alignment_errors(new, ref)
        stats = sp.timing_stats(new)
        key = f"{kind}-{label}"
        summary[key] = {"before_islands": e_old, "before_v2": e_v2,
                        "after": e_new, "method": meta["method"],
                        "gate": meta.get("gate"), "stats": stats}
        print(key, "method", meta["method"],
              "gate_depth", (meta.get("gate") or {}).get("gap_depth_db"),
              "MAE islands/v2/new", e_old["start_mae"],
              e_v2["start_mae"], e_new["start_mae"])
        if kind == "بلا-فجوات":
            check(f"{key}: بوابة اختارت أنوية مقاطع",
                  meta["method"] == "syllable_nuclei_dp", meta["method"])
            check(f"{key}: MAE بعد أفضل من الجزر وv2 معًا",
                  e_new["start_mae"] < min(e_old["start_mae"],
                                           e_v2["start_mae"]),
                  f"أفضل قبل {min(e_old['start_mae'], e_v2['start_mae'])}"
                  f" ← {e_new['start_mae']}")
            check(f"{key}: MAE بعد <0.25ث وp90 <0.55ث",
                  e_new["start_mae"] < 0.25 and e_new["start_p90"] < 0.55,
                  f"MAE={e_new['start_mae']} p90={e_new['start_p90']}")
        else:
            check(f"{key}: بوابة اختارت جزر مُصلحة",
                  meta["method"] == "word_islands_dp_fixed",
                  meta["method"])
            check(f"{key}: MAE بعد <0.05ث (لا تراجع بفجوات)",
                  e_new["start_mae"] < 0.05, f"MAE={e_new['start_mae']}")
        check(f"{key}: صفر تداخل/التصاق بعد الإصلاح",
              stats["overlaps"] == 0 and stats["glued_lt_20ms"] == 0,
              str(stats))

# ---- عينة الملتصق السابقة (نهائي تدريب 81.96ث/129 كلمة): لا تراجع
script2 = open(os.path.join(TRAIN, "سكربت-المحفوظ.txt"),
               encoding="utf-8").read()
manifest = read_json(os.path.join(TRAIN, "بيان-مرجعي.json"))
truth = [{"word": w["word"], "start": w["timeline_start"],
          "end": w["timeline_end"]}
         for km in manifest["kept_map"] for w in km["words"]]
new, meta = cont.align_caption_words_continuous(
    audio_path=os.path.join(TRAIN, "نهائي-التدريب.mp4"),
    script_text=script2)
e_prev = v2.alignment_errors(new, truth)
summary["previous_spliced"] = {"after": e_prev, "method": meta["method"],
                               "gate": meta.get("gate")}
print("previous", meta["method"], e_prev)
check("سابقة: بوابة اختارت جزر (عمق فجوة كبير)",
      meta["method"] == "word_islands_dp_fixed", meta["method"])
check("سابقة: MAE <=0.025ث (كان 0.0196 بالجزر، لا تراجع)",
      e_prev["start_mae"] <= 0.025, f"MAE={e_prev['start_mae']}")

# ---- مراسٍ جمل على المتصل: نافذة كل جملة من المرجع (حدود معلومة)
ref = read_json(os.path.join(HERE, "مرجع-بلا-فجوات.json"))["words"]
lines = [ln for ln in script.splitlines() if ln.strip()]
anchors, idx = [], 0
for ln in lines:
    k = len(ln.split())
    anchors.append({"start": ref[idx]["start"],
                    "end": ref[idx + k - 1]["end"], "text": ln})
    idx += k
anch, ameta = cont.align_caption_words_continuous(
    audio_path=os.path.join(HERE, "عينة-بلا-فجوات.wav"),
    script_text=script, anchors=anchors)
e_anch = v2.alignment_errors(anch, ref)
summary["anchored_continuous"] = {"errors": e_anch,
                                  "method": ameta["method"]}
check("مراسٍ جمل على متصل: MAE <0.15ث",
      e_anch["start_mae"] < 0.15, f"MAE={e_anch['start_mae']}")

# ---- رفض صريح: صمت/ضجيج بلا كلام لا يخترع أنوية
silence = np.zeros(16000 * 3, dtype=np.float32)
out, meta_s = cont.align_words_nuclei(words[:10], silence)
check("صمت: أنوية مرفوضة صراحة (None + سبب)",
      out is None and "rejected" in meta_s, str(meta_s.get("rejected")))

passed = sum(1 for r in results if r["pass"])
print(f"\n{passed}/{len(results)} ناجح")
with open(os.path.join(HERE, "نتائج-الاختبار.json"), "w",
          encoding="utf-8") as f:
    json.dump({"checks": results, "summary": summary}, f,
              ensure_ascii=False, indent=1)
sys.exit(0 if passed == len(results) else 1)
