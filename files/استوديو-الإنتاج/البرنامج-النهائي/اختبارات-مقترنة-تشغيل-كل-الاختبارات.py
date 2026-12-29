#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: تشغيل-كل-الاختبارات.py.

تشغيل فعلي لمجموعات مؤقتة (ناجحة/فاشلة/مفقودة/مهلة) مع عزل
HERE/STUDIO/SUITES في مجلد مؤقت فلا تُمس نتائج regression الحقيقية.
حارس: مرشح لا يطابق شيئًا يجب أن يفشل صراحة وألا يمسح النتائج
السابقة بادعاء 0/0 ناجحة.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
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


runner = load("paired_runner", "تشغيل-كل-الاختبارات.py")
gate = load("paired_gate02", "بوابة-Q7-وتم-02-مفروضة.py")
check("قائمة المصادر القانونية تطابق بوابة 02 حرفيًا",
      tuple(runner.CANONICAL_SOURCES) == tuple(gate.CANONICAL_SOURCES),
      str(runner.CANONICAL_SOURCES))
check("استيراد وقائمة مجموعات قائمة",
      hasattr(runner, "main") and len(runner.SUITES) == 19,
      f"suites={len(runner.SUITES)}")
check("كل مجموعة معلنة ملفها موجود في الشجرة",
      all(os.path.isfile(os.path.join(runner.STUDIO, s))
          for s in runner.SUITES),
      str([s for s in runner.SUITES
           if not os.path.isfile(os.path.join(runner.STUDIO, s))]))

with tempfile.TemporaryDirectory() as td:
    studio = os.path.join(td, "studio")
    here = os.path.join(studio, "final")
    os.makedirs(here)
    scripts = {
        "ok.py": "print('ok suite')\n",
        "bad.py": "import sys; print('boom'); sys.exit(3)\n",
        "slow.py": "import time; time.sleep(30)\n",
    }
    for name, body in scripts.items():
        with open(os.path.join(studio, name), "w", encoding="utf-8") as f:
            f.write(body)

    orig = (runner.HERE, runner.STUDIO, runner.SUITES, runner.TIMEOUT,
            sys.argv)
    try:
        runner.HERE, runner.STUDIO = here, studio
        runner.SUITES = ["ok.py"]
        sys.argv = ["تشغيل-كل-الاختبارات.py"]
        with contextlib.redirect_stdout(io.StringIO()):
            code = runner.main()
        with open(os.path.join(here, "نتائج-كل-الاختبارات.json"),
                  encoding="utf-8") as f:
            results = json.load(f)
        check("مجموعة ناجحة: خروج 0 ونتيجة مسجلة",
              code == 0 and results[0]["exit"] == 0
              and "ok suite" in results[0]["tail"])
        import hashlib
        man = read_json(os.path.join(
            here, "نتائج-كل-الاختبارات.manifest.json"))
        check("manifest بصمات مكتوب وبصمتا النتائج تطابقان الملفين",
              man["suites_total"] == 1 and man["suites_passed"] == 1
              and man["results_json_sha256"] == hashlib.sha256(
                  open(os.path.join(here, "نتائج-كل-الاختبارات.json"),
                       "rb").read()).hexdigest()
              and man["results_txt_sha256"] == hashlib.sha256(
                  open(os.path.join(here, "نتائج-كل-الاختبارات.txt"),
                       "rb").read()).hexdigest()
              and set(man["sources_before"])
              == set(runner.CANONICAL_SOURCES)
              and man["sources_changed_during_run"] == [],
              str(man.get("generated_at")))

        runner.SUITES = ["ok.py", "bad.py"]
        with contextlib.redirect_stdout(io.StringIO()):
            code = runner.main()
        check("مجموعة فاشلة: خروج غير صفري لا يُخفى", code == 1)

        runner.SUITES = ["missing-xyz.py"]
        with contextlib.redirect_stdout(io.StringIO()):
            code = runner.main()
        check("مجموعة مفقودة: فشل مسجل لا تخطي صامت", code == 1)

        runner.SUITES = ["slow.py"]
        runner.TIMEOUT = 1
        with contextlib.redirect_stdout(io.StringIO()):
            code = runner.main()
        with open(os.path.join(here, "نتائج-كل-الاختبارات.json"),
                  encoding="utf-8") as f:
            results = json.load(f)
        check("مهلة مجموعة: خروج -1 وTIMEOUT معلن في الذيل",
              code == 1 and results[0]["exit"] == -1
              and "TIMEOUT" in results[0]["tail"])
        runner.TIMEOUT = orig[3]

        # مرشح جزئي يطابق مجموعة واحدة فقط
        runner.SUITES = ["ok.py", "bad.py"]
        sys.argv = ["تشغيل-كل-الاختبارات.py", "ok.py"]
        with contextlib.redirect_stdout(io.StringIO()):
            code = runner.main()
        with open(os.path.join(here, "نتائج-كل-الاختبارات.json"),
                  encoding="utf-8") as f:
            results = json.load(f)
        check("مرشح مطابق: يشغّل المطابق وحده",
              code == 0 and len(results) == 1
              and results[0]["suite"] == "ok.py")

        # حارس العيب: مرشح لا يطابق شيئًا (خطأ إملائي مثلًا)
        before = open(os.path.join(here, "نتائج-كل-الاختبارات.json"),
                      encoding="utf-8").read()
        before_txt = open(os.path.join(here, "نتائج-كل-الاختبارات.txt"),
                          encoding="utf-8").read()
        sys.argv = ["تشغيل-كل-الاختبارات.py", "لا-يطابق-شيئا-xyz"]
        with contextlib.redirect_stdout(io.StringIO()):
            code = runner.main()
        after = open(os.path.join(here, "نتائج-كل-الاختبارات.json"),
                     encoding="utf-8").read()
        check("مرشح بلا مطابق: فشل صريح لا نجاح 0/0",
              code != 0, f"code={code}")
        after_txt = open(os.path.join(here, "نتائج-كل-الاختبارات.txt"),
                         encoding="utf-8").read()
        check("مرشح بلا مطابق: النتائج السابقة لا تُمسح (json وtxt)",
              after == before and after_txt == before_txt)
    finally:
        (runner.HERE, runner.STUDIO, runner.SUITES, runner.TIMEOUT,
         sys.argv) = orig

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
