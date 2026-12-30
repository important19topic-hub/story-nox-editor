#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: بوابة-دمج.py + تحقق-verify.py (أساس-R).

بوابة دمج: regression محفوظة (20/20، ناقصة، فاشلة، غائبة) وحارس
أن الخروج الصفري يعني merge_allowed فعلًا — بلا --full لا دمج ولو
كانت النتائج المحفوظة سليمة. تحقق: --quick يصرّح بالتخطي ولا
يدّعي 20/20، وفشل أي فحص يقلب الحكم. كل الكتابة في مجلد مؤقت.
"""
import contextlib
import importlib.util
import io
import json
import os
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


gate = load("paired_merge_gate", "بوابة-دمج.py")
ver = load("paired_verify", "تحقق-verify.py")
check("استيراد الوحدتين وواجهتهما",
      all(hasattr(gate, f) for f in ("optin_samples", "regression", "main"))
      and all(hasattr(ver, f) for f in ("run", "main", "CORE_FILES",
                                        "R_FILES")))
check("بوابة دمج: عينات opt-in كلها بلا --opt-in في الأمر",
      all("--opt-in" not in cmd for cmd in gate.SAMPLES)
      and len(gate.SAMPLES) == 4)

with tempfile.TemporaryDirectory() as td:
    base = os.path.join(td, "base")
    here = os.path.join(base, "أساس-R")
    os.makedirs(here)

    # regression(False) على نتائج محفوظة مصنوعة
    orig_base = gate.BASE
    try:
        gate.BASE = base
        reg = gate.regression(False)
        check("دمج: بلا نتائج سابقة ok=False صراحة",
              reg["ok"] is False, reg["mode"])
        results_path = os.path.join(base, "نتائج-كل-الاختبارات.json")
        with open(results_path, "w", encoding="utf-8") as f:
            json.dump([{"suite": f"s{i}", "exit": 0} for i in range(20)], f)
        reg = gate.regression(False)
        check("دمج: نتائج محفوظة 20/20 ok مع تصريح أنها ليست تشغيلًا جديدًا",
              reg["ok"] is True and "ليست تشغيلًا جديدًا" in reg["mode"])
        with open(results_path, "w", encoding="utf-8") as f:
            json.dump([{"suite": f"s{i}", "exit": 0} for i in range(18)], f)
        check("دمج: 18 مجموعة فقط لا تكفي",
              gate.regression(False)["ok"] is False)
        with open(results_path, "w", encoding="utf-8") as f:
            json.dump([{"suite": f"s{i}", "exit": 1 if i == 0 else 0}
                       for i in range(20)], f)
        check("دمج: مجموعة فاشلة واحدة تقلب ok",
              gate.regression(False)["ok"] is False)
    finally:
        gate.BASE = orig_base

    # main: خروج صفري يجب أن يعني merge_allowed
    orig = (gate.HERE, gate.optin_samples, gate.regression, sys.argv)
    try:
        gate.HERE = here
        gate.optin_samples = lambda: [{"command": "x", "ok": True,
                                       "candidate_ran": False,
                                       "opt_in": False}]
        gate.regression = lambda full: {"mode": "محفوظة", "ok": True}
        sys.argv = ["بوابة-دمج.py"]
        with contextlib.redirect_stdout(io.StringIO()):
            code = gate.main()
        with open(os.path.join(here, "براهين", "R8-دمج.json"),
                  encoding="utf-8") as f:
            report = json.load(f)
        check("دمج: بلا --full merge_allowed=False",
              report["merge_allowed"] is False)
        check("دمج: بلا --full الخروج غير صفري (صفري = دمج مسموح فقط)",
              code != 0, f"code={code}")

        gate.regression = lambda full: {"mode": "جديد", "ok": True}
        sys.argv = ["بوابة-دمج.py", "--full"]
        with contextlib.redirect_stdout(io.StringIO()):
            code = gate.main()
        with open(os.path.join(here, "براهين", "R8-دمج.json"),
                  encoding="utf-8") as f:
            report = json.load(f)
        check("دمج: --full ناجح وعينات سليمة خروج 0 وmerge_allowed",
              code == 0 and report["merge_allowed"] is True)

        gate.optin_samples = lambda: [{"command": "x", "ok": False,
                                       "candidate_ran": True,
                                       "opt_in": False}]
        with contextlib.redirect_stdout(io.StringIO()):
            code = gate.main()
        check("دمج: مرشح اشتغل بلا opt-in يمنع الدمج والخروج",
              code != 0, f"code={code}")
    finally:
        gate.HERE, gate.optin_samples, gate.regression, sys.argv = orig

    # تحقق-verify بتشغيلات مستبدلة وملفات مؤقتة
    for name in ver.CORE_FILES:
        open(os.path.join(base, name), "w").close()
    for name in ver.R_FILES:
        open(os.path.join(here, name), "w").close()

    class FakeRun:
        def __init__(self, code, out=""):
            self.returncode, self.stdout, self.stderr = code, out, ""

    orig_v = (ver.HERE, ver.BASE, ver.run, sys.argv)
    try:
        ver.HERE, ver.BASE = here, base
        ver.run = lambda cmd, timeout=3600: (FakeRun(0, "ok"), 0.1)
        sys.argv = ["تحقق-verify.py", "--quick"]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = ver.main()
        with open(os.path.join(here, "براهين", "R2-verify.json"),
                  encoding="utf-8") as f:
            vrep = json.load(f)
        check("تحقق: --quick ناجح بلا ادعاء 20/20",
              code == 0 and vrep["quick"] is True
              and "تخطي" in vrep["suites"]
              and "20/20" not in vrep["suites"].replace("لا ادعاء 20/20", ""))
        check("تحقق: --quick يطبع التخطي صراحة",
              "تخطي" in buf.getvalue())

        ver.run = lambda cmd, timeout=3600: (FakeRun(1, "fail"), 0.1)
        with contextlib.redirect_stdout(io.StringIO()):
            code = ver.main()
        check("تحقق: فشل اختبارات الأساس/STATE يقلب الحكم والخروج",
              code == 1)

        os.remove(os.path.join(base, ver.CORE_FILES[0]))
        ver.run = lambda cmd, timeout=3600: (FakeRun(0, "ok"), 0.1)
        with contextlib.redirect_stdout(io.StringIO()):
            code = ver.main()
        check("تحقق: ملف أساسي غائب يفشل الحكم",
              code == 1)
    finally:
        ver.HERE, ver.BASE, ver.run, sys.argv = orig_v

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
