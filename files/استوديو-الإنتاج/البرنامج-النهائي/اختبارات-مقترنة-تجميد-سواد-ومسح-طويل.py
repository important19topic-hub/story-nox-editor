#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: معالجة-تجميد-سواد.py + مسح-سواد-طويل.py.

فيديو مولّد: أبيض 1ث + سواد مجمد 4ث + أبيض 1ث. كشف واقتراح
بانتظار اعتماد فقط، تطبيق معتمد واحد فعليًا مع بقاء المصدر كما هو،
ورفض: بلا اعتماد/مخرج=مصدر/بصمة مختلفة/رقم مجهول/اعتمادان لفترة.
مسح طويل: ضمان عيّنة، تقطيع يغطي المدة، دمج مرشحين، كشف فعلي.
"""
import hashlib
import importlib.util
import os
import subprocess
import sys
import tempfile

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


bf = load("paired_blackfreeze", "معالجة-تجميد-سواد.py")
sc = load("paired_longscan", "مسح-سواد-طويل.py")
check("استيراد الوحدتين وواجهتهما",
      all(hasattr(bf, f) for f in ("detect_black_freeze", "apply_approved",
                                   "classify_period"))
      and all(hasattr(sc, f) for f in ("scan_long_black", "plan_chunks",
                                       "merge_candidates",
                                       "required_sample_fps")))

# تصنيف نقي
check("تجميد: 5ث مجمد يُفشل Q4 وقابل للمعالجة",
      bf.classify_period(5, 0.99, False)["actionable"] is True)
check("تجميد: سواد قصير درامي لا يُقترح قصّه",
      bf.classify_period(0.5, 0.99, False)["actionable"] is False)
check("تجميد: سواد متحرك ليس تجميدًا",
      bf.classify_period(5, 0.1, False)["actionable"] is False)

# مسح طويل: حسابات نقية
fps = sc.required_sample_fps(0.3, 30)
check("مسح: فجوة عيّنة تضمن التقاط 0.3ث",
      fps["sample_gap_s"] <= 0.15 and fps["sample_fps"] >= 6.6, str(fps))
check("مسح: min_short غير موجب مرفوض",
      raises(lambda: sc.required_sample_fps(0, 30), ValueError))
chunks = sc.plan_chunks(200, 4)
check("مسح: تقطيع يغطي المدة بلا فجوات",
      chunks[0][0] == 0 and chunks[-1][1] == 200
      and all(chunks[i][1] == chunks[i + 1][0]
              for i in range(len(chunks) - 1)), str(chunks))
check("مسح: مدة صفر بلا قطع", sc.plan_chunks(0, 4) == [])
merged = sc.merge_candidates([(0.0, 2.0, "a"), (2.3, 4.0, "b"),
                              (10.0, 11.0, "a")])
check("مسح: دمج المتقارب وإبقاء البعيد مع المصادر",
      len(merged) == 2 and merged[0][0] == 0.0 and merged[0][1] == 4.0
      and merged[0][2] == ["a", "b"], str(merged))
check("مسح: ملف مفقود خطأ صريح",
      raises(lambda: sc.scan_long_black("/tmp/nope-xyz-123.mp4"), ValueError))

with tempfile.TemporaryDirectory() as td:
    src = os.path.join(td, "src.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "color=c=white:s=64x64:r=10:d=1",
         "-f", "lavfi", "-i", "color=c=black:s=64x64:r=10:d=4",
         "-f", "lavfi", "-i", "color=c=white:s=64x64:r=10:d=1",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=6",
         "-filter_complex", "[0][1][2]concat=n=3:v=1:a=0[v]",
         "-map", "[v]", "-map", "3:a", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", src],
        check=True)
    with open(src, "rb") as f:
        src_hash_before = hashlib.sha256(f.read()).hexdigest()

    doc = bf.propose_black_freeze_fixes(src, title="قصة اختبار")
    periods = doc["periods"]
    check("تجميد: كشف فترة السواد 1-5ث تقريبًا",
          len(periods) == 1 and abs(periods[0]["start_s"] - 1.0) <= 0.2
          and abs(periods[0]["end_s"] - 5.0) <= 0.2,
          str([(p["start_s"], p["end_s"]) for p in periods]))
    props = doc["proposals"]
    check("تجميد: كل الاقتراحات بانتظار اعتماد (لا تطبيق آلي)",
          bool(props) and all(p["status"] == "بانتظار-اعتماد" for p in props),
          f"proposals={len(props)}")
    check("تجميد: بصمة المصدر في الوثيقة تطابق الملف",
          doc["source_sha256"] == src_hash_before)

    out = os.path.join(td, "out.mp4")
    check("تجميد: بلا اعتماد رفض ولا ملف مخرج",
          raises(lambda: bf.apply_approved(src, out, doc, []),
                 bf.ApprovalRefused) and not os.path.exists(out))
    check("تجميد: مخرج = مصدر مرفوض (لا كتابة فوق الأصل)",
          raises(lambda: bf.apply_approved(src, src, doc, [props[0]["id"]]),
                 bf.ApprovalRefused))
    tampered = dict(doc, source_sha256="0" * 64)
    check("تجميد: بصمة لا تطابق الاقتراحات مرفوضة",
          raises(lambda: bf.apply_approved(src, out, tampered,
                                           [props[0]["id"]]),
                 bf.ApprovalRefused) and not os.path.exists(out))
    check("تجميد: رقم اعتماد مجهول مرفوض",
          raises(lambda: bf.apply_approved(src, out, doc, [99999]),
                 bf.ApprovalRefused))
    if len(props) >= 2:
        check("تجميد: اعتمادان للفترة نفسها مرفوضان",
              raises(lambda: bf.apply_approved(
                  src, out, doc, [props[0]["id"], props[1]["id"]]),
                  bf.ApprovalRefused))

    cut = next((p for p in props if p["type"] == "cut"), props[0])
    rep = bf.apply_approved(src, out, doc, [cut["id"]])
    check("تجميد: تطبيق المعتمد وحده ينتج مخرجًا أقصر (قص 4ث)",
          os.path.isfile(out) and rep["duration_after_s"] < 3.0
          and len(rep["applied"]) == 1,
          f"{rep['duration_before_s']}->{rep['duration_after_s']}")
    with open(src, "rb") as f:
        check("تجميد: المصدر لم يُمس بعد التطبيق",
              hashlib.sha256(f.read()).hexdigest() == src_hash_before)

    scan = sc.scan_long_black(src)
    check("مسح: كشف فترة السواد نفسها في المسح الطويل",
          len(scan["periods"]) == 1
          and abs(scan["periods"][0]["start_s"] - 1.0) <= 0.2,
          str([(p["start_s"], p["end_s"]) for p in scan["periods"]]))
    check("مسح: اقتراحات المسح بانتظار اعتماد أيضًا",
          all(p["status"] == "بانتظار-اعتماد"
              for p in scan.get("proposals", []))
          and bool(scan.get("proposals")),
          f"proposals={len(scan.get('proposals', []))}")

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
