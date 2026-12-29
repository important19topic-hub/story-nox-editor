#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ذاتية لمسح-سواد-طويل.py: وحدة + تكامل على العينة الطويلة."""
import hashlib
import importlib.util
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(HERE, "..", "..", "البرنامج-النهائي")
SAMPLE = os.path.join(HERE, "عينة-طويلة-15-دقيقة.mp4")
FAIL = []


def check(name, cond, detail=""):
    print(("✓" if cond else "✗"), name, detail)
    if not cond:
        FAIL.append(name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


m = load("long_scan", os.path.join(FINAL, "مسح-سواد-طويل.py"))
bench = load("bench", os.path.join(HERE, "قياس-قبل-بعد.py"))

# 1) كثافة مضمونة تكيفية
d = m.required_sample_fps(0.3, 30)
check("ضمان 0.3ث: فجوة 0.15", abs(d["sample_gap_s"] - 0.15) < 1e-9
      and abs(d["guarantee_min_short_s"] - 0.3) < 1e-9, str(d))
d = m.required_sample_fps(1.0, 30)
check("ضمان 1ث: فجوة 0.5", abs(d["sample_gap_s"] - 0.5) < 1e-9)
d = m.required_sample_fps(0.3, 4)
check("سقف fps مصدر منخفض يُعلَن", d["capped_by_source_fps"]
      and abs(d["guarantee_min_short_s"] - 0.5) < 1e-9, str(d))
# أي فترة >= الضمان تحتوي عيّنة: فحص أطوار شامل
gap = m.required_sample_fps(0.3, 30)["sample_gap_s"]
ok = all(any(a <= k * gap < a + 0.3 for k in range(int(a / gap) - 1,
                                                   int(a / gap) + 3))
         for a in np.arange(0, 50, 0.01))
check("كل طور لفترة 0.3ث يحتوي عيّنة", ok)

# 2) تخطيط مقاطع بلا فجوة/تداخل
for dur in (10, 900, 1470, 7200):
    ch = m.plan_chunks(dur, 6.6667)
    cov = ch[0][0] == 0 and abs(ch[-1][1] - dur) < 1e-6 and all(
        abs(ch[i][1] - ch[i + 1][0]) < 1e-6 for i in range(len(ch) - 1))
    check(f"مقاطع تغطي {dur}ث", cov, f"{len(ch)} مقطعًا")

# 3) دمج مرشحين
mg = m.merge_candidates([(10, 11, "short"), (11.4, 12, "coarse-long"),
                         (30, 30.3, "short")])
check("دمج متقارب وفصل بعيد", len(mg) == 2 and mg[0][1] == 12
      and mg[0][2] == ["coarse-long", "short"], str(mg))

# 4) فئات داكنة بعتبات القائمة
cat = m._dark_category(
    np.array([1.0, 0.1, 0.7, 0.0]), np.array([2.0, 25.0, 45.0, 120.0]),
    np.array([5.0, 40.0, 90.0, 200.0]))
check("فئات صرف/شبه/جزئي/حي",
      list(cat) == ["pure", "near", "partial", "live"], str(list(cat)))

# 5) فترات من عيّنات
runs = m._runs_from_samples([(10.0, "pure"), (10.15, "pure"),
                             (20.0, "pure")], 0.375, 0.15)
check("فترات عيّنات", len(runs) == 2 and runs[0][0] < 10 < runs[0][1],
      str(runs))

# 6) سلامة: لا تطبيق/حذف في الوحدة
check("لا دالة تطبيق/حذف",
      not any(hasattr(m, n) for n in
              ("apply_approved", "delete", "apply", "cut_period")))

# 7) تكامل على العينة الطويلة 15 دقيقة
if not os.path.isfile(SAMPLE):
    bench.generate()
h_before = hashlib.sha256(open(SAMPLE, "rb").read()).hexdigest()
doc = m.scan_long_black(SAMPLE, min_short_s=0.3)
h_after = hashlib.sha256(open(SAMPLE, "rb").read()).hexdigest()
rows = bench.match(doc["periods"])
found = [r for r in rows if r["found"]]
check("وجد كل الحقيقة 12/12", len(found) == 12,
      f"{len(found)}/12 فات {[r['label'] for r in rows if not r['found']]}")
check("قصير 0.3 كله 4/4",
      sum(1 for r in rows if r["found"] and "0.3" in r["label"]) == 4)
exact = [r for r in found if "فيد" not in r["label"]]
check("حدود دقيقة بلا فيد (خطأ 0)",
      all(r["start_err_s"] == 0 and r["end_err_s"] == 0 for r in exact),
      str([(r["label"], r["start_err_s"], r["end_err_s"]) for r in exact
           if r["start_err_s"] or r["end_err_s"]]))
check("قابلية اقتراح صحيحة (درامي/داكن حي لا، طويل/شبه مجمّد نعم)",
      all(r["actionable_ok"] for r in found))
check("اقتراحات كلها بانتظار اعتماد",
      doc["proposals"] and all(p["status"] == "بانتظار-اعتماد"
                               for p in doc["proposals"])
      and doc["auto_delete"] is False,
      f"{len(doc['proposals'])} اقتراحًا")
check("فجوة عيّنة <= 0.15 مهما طال", doc["sample_gap_s"] <= 0.15,
      str(doc["sample_gap_s"]))
check("بلا أخطاء مقاطع", doc["errors"] == [], str(doc["errors"]))
check("المصدر لم يتغير", h_before == h_after == doc["source_sha256"])
check("زمن مسح موثق وأسرع من الزمن الحقيقي بكثير",
      doc["stages"]["scan_speed_x_realtime"] > 20,
      f"{doc['stages']['total_seconds']}ث "
      f"({doc['stages']['scan_speed_x_realtime']}x)")

# 8) CLI يعمل (مساعدة)
r = subprocess.run([sys.executable,
                    os.path.join(FINAL, "مسح-سواد-طويل.py"), "--help"],
                   capture_output=True, text=True)
check("CLI --help", r.returncode == 0 and "مسح" in r.stdout)

print(f"\nالنتيجة: {'كلها ناجحة' if not FAIL else 'فشل ' + str(FAIL)}")
sys.exit(1 if FAIL else 0)
