#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات حدود كشف السواد (فريق ب): وحدة تصنيف ودرجة سرد صافية، تكامل على
عينات مزروعة معلومة الحدود من قياس-قبل-بعد.py، وبوابة اعتماد (رفض بلا
--approve ببصمة ثابتة، وتطبيق دفع معتمد). تشغيل: python3 اختبارات-حدود-سواد.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, "..", "..", "البرنامج-النهائي",
                      "معالجة-تجميد-سواد.py")
spec = importlib.util.spec_from_file_location("bench_b",
                                              os.path.join(HERE, "قياس-قبل-بعد.py"))
bench = importlib.util.module_from_spec(spec)
sys.modules["bench_b"] = bench
spec.loader.exec_module(bench)
bench.generate()
mod = bench.load_module(MODULE, "tests")

RESULTS = []


def check(name, ok, **info):
    RESULTS.append({"name": name, "pass": bool(ok), **info})
    print(f"{'✓' if ok else '✗'} {name}" + (f" — {info}" if info else ""))
    return bool(ok)


def main() -> int:
    # --- وحدة تصنيف ---
    c = mod.classify_period(0.9, 1.0, False)
    check("درامي 0.9ث: لا اقتراح", not c["actionable"], **c)
    c = mod.classify_period(5.0, 1.0, True)
    check("سواد مجمّد 5ث: قابل بثقة عالية", c["actionable"]
          and c["confidence"] >= 0.85, **c)
    c = mod.classify_period(5.0, 0.1, False, live_evidence=0.9,
                            category="partial")
    check("جزئي حي 5ث: لا يُقترح قصّه مهما طال", not c["actionable"]
          and "جزئي" in c["kind"], **c)
    c = mod.classify_period(5.0, 0.2, False, live_evidence=0.8,
                            category="pure")
    check("سواد به عنصر حي (شمعة): لا اقتراح", not c["actionable"], **c)
    c = mod.classify_period(5.0, 1.0, False, category="near")
    check("شبه سواد مجمّد 5ث: قابل بثقة أخفض من الصرف",
          c["actionable"] and c["confidence"] < 0.85, **c)
    c = mod.classify_period(2.0, 1.0, False, category="near")
    check("شبه سواد مجمّد 2ث ضمن السماح: لا اقتراح", not c["actionable"], **c)
    c = mod.classify_period(1.1, 1.0, False, fade_context=True)
    check("قاع فيد 1.1ث: لا اقتراح", not c["actionable"]
          and c["kind"] == "سواد-قاع-فيد", **c)
    c = mod.classify_period(5.0, 1.0, False, fade_context=True)
    check("سواد ممسوك بعد فيد 5ث: قابل بثقة مخفّضة",
          c["actionable"] and c["confidence"] < 0.9, **c)

    # --- درجة سرد صافية ---
    speech = {"voice_band_ratio": 0.75, "spectral_flatness": 0.02,
              "spectral_flux": 0.3, "modulation_share": 0.85,
              "zero_crossing_rate": 0.09, "pause_fraction": 0.3,
              "harmonicity": 0.7}
    tone = {"voice_band_ratio": 0.0, "spectral_flatness": 0.001,
            "spectral_flux": 0.01, "modulation_share": 0.9,
            "zero_crossing_rate": 0.03, "pause_fraction": 0.0,
            "harmonicity": 0.9}
    noise = {"voice_band_ratio": 0.41, "spectral_flatness": 0.56,
             "spectral_flux": 0.45, "modulation_share": 0.6,
             "zero_crossing_rate": 0.48, "pause_fraction": 0.0,
             "harmonicity": 0.1}
    check("درجة سرد: كلامي عالٍ، نغمة مسقّفة، ضجيج منخفض",
          mod.narration_score_from_features(speech) >= 0.8
          and mod.narration_score_from_features(tone) <= 0.39
          and mod.narration_score_from_features(noise) < 0.5,
          speech=mod.narration_score_from_features(speech),
          tone=mod.narration_score_from_features(tone),
          noise=mod.narration_score_from_features(noise))

    # --- تكامل حدود ---
    clip = bench.CLIPS["حدود"]["path"]
    doc = mod.detect_black_freeze(clip, title="قياس")
    gt = bench.CLIPS["حدود"]["black"]
    errs = []
    for s, e, _ in gt:
        p = bench._match(doc["periods"], s, e)
        errs.append((abs(p["start_s"] - s), abs(p["end_s"] - e)))
    check("حدود بفريم المصدر: أقصى خطأ <= فريم واحد (0.033ث)",
          max(max(a, b) for a, b in errs) <= 1 / 30 + 0.001,
          errs=errs, precision=doc["boundary_precision_s"])
    dramatic = bench._match(doc["periods"], gt[1][0], gt[1][1])
    check("درامي مزروع: بلا أي اقتراح",
          not dramatic["actionable"] and not [
              q for q in doc["proposals"]
              if q["period_id"] == dramatic["id"]], kind=dramatic["kind"])
    planted = bench._match(doc["periods"], gt[0][0], gt[0][1])
    by_type = {q["type"]: q for q in doc["proposals"]
               if q["period_id"] == planted["id"]}
    check("سرد كلامي فوق سواد طويل: مرجح، دفع موصى، قص محذَّر وأقل ثقة",
          planted["narration_likely"] and by_type["push_last"]["recommended"]
          and by_type["cut"]["warnings"]
          and by_type["cut"]["confidence"] < by_type["push_last"]["confidence"],
          score=planted["narration_score"])
    check("كل الاقتراحات بانتظار اعتماد ومخطط /2",
          doc["schema"].endswith("/2") and all(
              q["status"] == mod.STATUS_PENDING for q in doc["proposals"]))

    # --- داكن حي: صفر إنذار ---
    doc_dark = mod.detect_black_freeze(bench.CLIPS["داكن-حي"]["path"])
    check("داكن حي (جزئي/شمعة/شبه/تنفس/ليتربوكس/فيد/نقطة): 0 اقتراح",
          len(doc_dark["proposals"]) == 0
          and not any(p["actionable"] for p in doc_dark["periods"]),
          periods=len(doc_dark["periods"]),
          kinds=[p["kind"] for p in doc_dark["periods"]])

    # --- صوت: نغمة لا تُقرأ سردًا لكن تُحفظ من القص ---
    doc_tone = mod.detect_black_freeze(bench.CLIPS["صوت-نغمة-220"]["path"])
    p = bench._match(doc_tone["periods"], 1.0, 5.0)
    check("نغمة 220: ليست سردًا، لكن صوت حاضر يُحذَّر من قصّه",
          not p["narration_likely"] and p["audio_preserve_likely"],
          score=p["narration_score"], state=p["audio_state"])

    # --- بوابة اعتماد ---
    out = os.path.join(HERE, "عينة-بعد-دفع-معتمد.mp4")
    if os.path.isfile(out):
        os.remove(out)
    h_before = mod.sha256_file(clip)
    try:
        mod.apply_approved(clip, out, doc, [])
        refused = False
    except mod.ApprovalRefused:
        refused = True
    check("بلا اعتماد: رفض، لا مخرج، مصدر ثابت",
          refused and not os.path.isfile(out)
          and mod.sha256_file(clip) == h_before)
    props_json = os.path.join(HERE, "اقتراحات-عينة.json")
    with open(props_json, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    r = subprocess.run([sys.executable, MODULE, "تطبيق", clip,
                        "--proposals", props_json, "-o", out],
                       capture_output=True, text=True)
    refusal = json.loads(r.stdout) if r.stdout.strip() else {}
    check("CLI بلا --approve: خروج 2 وبصمة ثابتة ولا مخرج",
          r.returncode == 2 and refusal.get("source_unchanged") is True
          and not os.path.isfile(out), exit_code=r.returncode)
    r = subprocess.run([sys.executable, MODULE, "تطبيق", clip,
                        "--proposals", props_json, "-o", out,
                        "--approve", str(by_type["push_last"]["id"])],
                       capture_output=True, text=True)
    check("CLI دفع معتمد برقمه: خروج 0 ومخرج موجود ومصدر ثابت",
          r.returncode == 0 and os.path.isfile(out)
          and mod.sha256_file(clip) == h_before,
          exit_code=r.returncode, tail=r.stdout.strip().splitlines()[-3:])
    r = subprocess.run([sys.executable, MODULE, "اقتراح", clip,
                        "--title", "قياس"], capture_output=True, text=True)
    check("CLI اقتراح يعرض بانتظار اعتماد ودرجة سرد",
          r.returncode == 0 and mod.STATUS_PENDING in r.stdout
          and "درجة-سرد" in r.stdout)

    passed = sum(1 for x in RESULTS if x["pass"])
    with open(os.path.join(HERE, "نتائج-الاختبارات.json"), "w",
              encoding="utf-8") as f:
        json.dump({"passed": passed, "total": len(RESULTS),
                   "results": RESULTS}, f, ensure_ascii=False, indent=2)
    print(f"\nالاختبارات: {passed}/{len(RESULTS)} ناجحة")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
