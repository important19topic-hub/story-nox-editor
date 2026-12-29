#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات ذاتية لوحدة معالجة-تجميد-سواد.py.
مقطع صغير مستقل (testsrc2 + سواد درامي 0.7ث + سواد مزروع 5ث بسرد فوقه)
+ وحدة تصنيف + بوابة اعتماد + Q4 قبل/بعد بنفس عتبة وحدة الجودة القائمة.
تشغيل: python3 اختبارات-معالجة-تجميد-سواد.py  (يخرج 1 عند أي فشل)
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

spec = importlib.util.spec_from_file_location("معالجة_تجميد_سواد", MODULE)
mod = importlib.util.module_from_spec(spec)
sys.modules["معالجة_تجميد_سواد"] = mod
spec.loader.exec_module(mod)

RESULTS = []


def check(name, ok, **info):
    RESULTS.append({"name": name, "pass": bool(ok), **info})
    print(f"{'✓' if ok else '✗'} {name}" + (f" — {info}" if info else ""))
    return bool(ok)


def make_clip(path):
    """18ث: حي 0-6، سواد درامي 6-6.7 بصمت، حي 6.7-10، سواد 10-15
    بسرد (نغمة) فوقه، حي 15-18."""
    if os.path.isfile(path):
        os.remove(path)
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=24:duration=18",
         "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=22050:duration=18",
         "-vf", "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:"
                "enable='between(t,6,6.7)+between(t,10,15)'",
         "-af", "volume=0.25,volume=0:enable='between(t,6,6.7)'",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path],
        capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:300])


def main() -> int:
    # --- وحدة تصنيف صافية ---
    c = mod.classify_period(0.7, 1.0, False)
    check("تصنيف: سواد 0.7ث درامي غير قابل للمعالجة بثقة منخفضة",
          not c["actionable"] and c["confidence"] <= 0.3, **c)
    c = mod.classify_period(5.0, 1.0, True)
    check("تصنيف: تجميد سواد 5ث يُفشل Q4 بثقة عالية",
          c["actionable"] and c["confidence"] >= 0.85, **c)
    c = mod.classify_period(2.0, 1.0, False)
    check("تصنيف: 2ث ضمن سماح Q4 ثقة منخفضة",
          c["actionable"] and c["confidence"] < 0.5, **c)
    c = mod.classify_period(5.0, 0.2, False)
    check("تصنيف: سواد متحرك (fade) لا اقتراح",
          not c["actionable"], **c)

    clip = os.path.join(HERE, "مقطع-اختبار-صغير.mp4")
    make_clip(clip)
    doc = mod.detect_black_freeze(clip, title="عنوان اختبار")
    periods, props = doc["periods"], doc["proposals"]
    dramatic = [p for p in periods if abs(p["start_s"] - 6.0) < 0.6]
    planted = [p for p in periods if abs(p["start_s"] - 10.0) < 0.6]
    check("كشف: فترتان بحدود صحيحة ±0.5ث",
          len(periods) == 2 and dramatic and planted
          and abs(planted[0]["end_s"] - 15.0) <= 0.5,
          periods=[(p["start_s"], p["end_s"]) for p in periods])
    check("درامي: لا اقتراح قص ولا أي اقتراح له، ثقة منخفضة",
          dramatic and not dramatic[0]["actionable"]
          and dramatic[0]["confidence"] <= 0.3
          and not [p for p in props
                   if p["period_id"] == dramatic[0]["id"]])
    types = {p["type"] for p in props}
    check("اقتراحات المزروع: أربعة أنواع كلها بانتظار اعتماد",
          types == {"cut", "title_card", "freeze_last", "push_last"}
          and all(p["status"] == mod.STATUS_PENDING for p in props),
          types=sorted(types))
    by_type = {p["type"]: p for p in props}
    check("سرد فوق السواد: الدفع موصى به والقص محذَّر منه وأقل ثقة",
          planted[0]["narration_likely"] and by_type["push_last"]["recommended"]
          and by_type["cut"]["warnings"]
          and by_type["cut"]["confidence"] < by_type["push_last"]["confidence"],
          audio_rms_db=planted[0]["audio_rms_db"])
    check("تجميد آخر فريم: تحذير صريح أنه لا يصلح Q4 فوق 3ث",
          any("Q4" in w for w in by_type["freeze_last"]["warnings"]))

    # --- بوابة الاعتماد ---
    out = os.path.join(HERE, "مقطع-اختبار-ناتج.mp4")
    if os.path.isfile(out):
        os.remove(out)
    h_before = mod.sha256_file(clip)
    try:
        mod.apply_approved(clip, out, doc, [])
        refused = False
    except mod.ApprovalRefused:
        refused = True
    check("بلا اعتماد: رفض، لا مخرج، المصدر لم يتغير",
          refused and not os.path.isfile(out)
          and mod.sha256_file(clip) == h_before)
    try:
        mod.apply_approved(clip, out, doc, [999])
        refused = False
    except mod.ApprovalRefused:
        refused = True
    check("رقم اعتماد غير موجود: رفض بلا مخرج",
          refused and not os.path.isfile(out))
    stale = dict(doc, source_sha256="0" * 64)
    try:
        mod.apply_approved(clip, out, stale, [by_type["push_last"]["id"]])
        refused = False
    except mod.ApprovalRefused:
        refused = True
    check("بصمة مصدر لا تطابق الاقتراحات: رفض بلا مخرج",
          refused and not os.path.isfile(out))
    try:
        mod.apply_approved(clip, clip, doc, [by_type["push_last"]["id"]])
        refused = False
    except mod.ApprovalRefused:
        refused = True
    check("مخرج = مصدر: رفض والمصدر سليم",
          refused and mod.sha256_file(clip) == h_before)
    try:
        mod.apply_approved(clip, out, doc,
                           [by_type["cut"]["id"], by_type["push_last"]["id"]])
        refused = False
    except mod.ApprovalRefused:
        refused = True
    check("اعتمادان للفترة نفسها: رفض", refused and not os.path.isfile(out))

    # CLI بلا اعتماد: رمز 2 وإثبات عدم التغير في الخرج
    props_json = os.path.join(HERE, "اقتراحات-اختبار.json")
    with open(props_json, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    r = subprocess.run([sys.executable, MODULE, "تطبيق", clip,
                        "--proposals", props_json, "-o", out],
                       capture_output=True, text=True)
    cli_refusal = json.loads(r.stdout) if r.stdout.strip() else {}
    check("CLI بلا --approve: خروج 2 وبصمة مصدر ثابتة",
          r.returncode == 2 and cli_refusal.get("source_unchanged") is True
          and not os.path.isfile(out), exit_code=r.returncode)

    # --- تطبيق معتمد وQ4 قبل/بعد بنفس العتبة ---
    q4_before = mod.measure_q4(clip)
    check("Q4 قبل: فاشل بأطول تجميد > 3ث",
          not q4_before["pass"]
          and q4_before["measured"]["longest_freeze_s"] > 3.0,
          measured=q4_before["measured"], method=q4_before["method"])

    rep = mod.apply_approved(clip, out, doc, [by_type["push_last"]["id"]])
    check("دفع معتمد: مدة محفوظة وQ4 ناجح بعده",
          abs(rep["duration_after_s"] - rep["duration_before_s"]) <= 0.25
          and rep["q4_after"]["pass"]
          and rep["q4_after"]["measured"]["longest_freeze_s"] <= 3.0,
          duration=[rep["duration_before_s"], rep["duration_after_s"]],
          q4_after=rep["q4_after"]["measured"])
    check("دفع معتمد: فريم حي حقيقي لا أسود",
          rep["render_details"]
          and rep["render_details"][0]["frame_black_ratio"] <= 0.92,
          **(rep["render_details"][0] if rep["render_details"] else {}))

    out_cut = os.path.join(HERE, "مقطع-اختبار-قص.mp4")
    rep = mod.apply_approved(clip, out_cut, doc, [by_type["cut"]["id"]])
    check("قص معتمد: مدة تنقص ~5ث وQ4 ناجح",
          abs((rep["duration_before_s"] - rep["duration_after_s"]) - 5.0) <= 0.35
          and rep["q4_after"]["pass"],
          duration=[rep["duration_before_s"], rep["duration_after_s"]])

    out_title = os.path.join(HERE, "مقطع-اختبار-بطاقة.mp4")
    rep = mod.apply_approved(clip, out_title, doc,
                             [by_type["title_card"]["id"]])
    check("بطاقة عنوان معتمدة: مدة محفوظة وQ4 ناجح (بطاقة متحركة)",
          abs(rep["duration_after_s"] - rep["duration_before_s"]) <= 0.25
          and rep["q4_after"]["pass"],
          q4_after=rep["q4_after"]["measured"])

    out_freeze = os.path.join(HERE, "مقطع-اختبار-تجميد.mp4")
    rep = mod.apply_approved(clip, out_freeze, doc,
                             [by_type["freeze_last"]["id"]])
    check("تجميد آخر فريم معتمد: يخفي السواد لكن Q4 يبقى فاشلًا كما حُذّر",
          not rep["q4_after"]["pass"]
          and rep["q4_after"]["measured"]["longest_freeze_s"] > 3.0,
          q4_after=rep["q4_after"]["measured"])

    # CLI اقتراح + قياس
    r = subprocess.run([sys.executable, MODULE, "اقتراح", clip,
                        "--title", "عنوان"], capture_output=True, text=True)
    check("CLI اقتراح يعمل ويعرض بانتظار اعتماد",
          r.returncode == 0 and mod.STATUS_PENDING in r.stdout)
    r = subprocess.run([sys.executable, MODULE, "قياس", out],
                       capture_output=True, text=True)
    check("CLI قياس Q4 على الناتج المعتمد: خروج 0",
          r.returncode == 0, exit_code=r.returncode)

    passed = sum(1 for x in RESULTS if x["pass"])
    summary = {"passed": passed, "total": len(RESULTS), "results": RESULTS}
    with open(os.path.join(HERE, "نتائج-الاختبارات.json"), "w",
              encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"\nالاختبارات: {passed}/{len(RESULTS)} ناجحة")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
