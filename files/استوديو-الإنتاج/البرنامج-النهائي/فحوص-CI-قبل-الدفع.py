#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""نفس فحوص CI محليًا قبل كل دفع: الحارس + كل الاختبارات + verify.
يشغَّل من أي مجلد: python3 فحوص-CI-قبل-الدفع.py
يخرج 0 فقط إذا: لا نمط قديم، وكل مجموعات الاختبار ناجحة (>=20)، وverify 5/5."""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))  # جذر الريبو
FILES = os.path.join(ROOT, "files")
PATTERN = "json" + ".load(open("  # لا نكتب النمط حرفيًا حتى لا يلتقطه الحارس

def run(cmd):
    print("+", " ".join(cmd), flush=True)
    p = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True)
    print(p.stdout, end="")
    return p.returncode, p.stdout

def main():
    fails = []
    # 1) الحارس: grep -rn النمط --include='*.py' files
    hits = []
    for dp, dns, fns in os.walk(FILES):
        dns[:] = [d for d in dns if d != "__pycache__"]
        for fn in fns:
            if fn.endswith(".py"):
                path = os.path.join(dp, fn)
                try:
                    with open(path, encoding="utf-8", errors="ignore") as f:
                        for i, line in enumerate(f, 1):
                            if PATTERN in line:
                                hits.append(f"{os.path.relpath(path, ROOT)}:{i}:{line.rstrip()}")
                except OSError:
                    pass
    if hits:
        print("\n".join(hits))
        print("::error::رجع النمط القديم بلا with — استخدم read_json من أدوات-مشتركة.py")
        fails.append("guard")
    else:
        print("لا استخدامات للنمط القديم")

    # 2) كل مجموعات الاختبار
    rc, out = run([sys.executable,
                   "files/استوديو-الإنتاج/البرنامج-النهائي/تشغيل-كل-الاختبارات.py"])
    m = re.findall(r"المجموع: (\d+)/(\d+)", out)
    if m:
        passed, total = int(m[-1][0]), int(m[-1][1])
        print(f"suites passed: {passed}/{total} (all groups required)")
        if not (total >= 20 and passed == total):
            fails.append("suites")
    else:
        print("suites passed: unknown (all groups required)")
        fails.append("suites")

    # 3) verify 5/5
    rc, out = run([sys.executable,
                   "files/استوديو-الإنتاج/البرنامج-النهائي/أساس-R/تحقق-verify.py"])
    m = re.findall(r"VERIFY: \S+ \((\d+)/5", out)
    if m:
        passed = int(m[-1])
        print(f"verify passed: {passed}/5 (5/5 required)")
        if passed != 5:
            fails.append("verify")
    else:
        print("verify passed: unknown/5 (5/5 required)")
        fails.append("verify")

    if fails:
        print("فحوص CI قبل الدفع: فاشل —", ", ".join(fails))
        return 1
    print("فحوص CI قبل الدفع: ناجح كله")
    return 0

if __name__ == "__main__":
    sys.exit(main())
