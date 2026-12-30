# -*- coding: utf-8 -*-
"""R2 — verify واحد: ملفات أساسية + 20 مجموعة + STATE.json + اختبارات الأساس.

python3 تحقق-verify.py           # كامل: يشغّل تشغيل-كل-الاختبارات.py (20/20)
python3 تحقق-verify.py --quick   # بلا المجموعات الـ20 (يصرّح بذلك، لا يدّعيها)
يخرج بتقرير ناجح/فاشل صريح لكل فحص، ويكتب براهين/R2-verify.json.
خروج 0 ناجح، 1 فاشل. لا نشر ولا حذف.
"""
import json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
CORE_FILES = ["برنامج.py", "تشغيل-كل-الاختبارات.py", "مميزات-رؤية.py",
              "تحسين-رؤية-وصوت.py"]
R_FILES = ["STATE.json", "حالة-STATE.py", "تحقق-verify.py", "قفل-جلسة.py",
           "بوابة-نشر.py", "بوابة-تصدير-أصول.py", "manifest-تراخيص.py", "manifest-التراخيص.json",
           "تدقيق-كاش-وبروكسي.py", "تدقيق-وجه.py", "اختبار-واجهة-headless.py",
           "بوابة-دمج.py", "اختبارات-أساس-R.py", "قائمة-مراجعة-بشرية.md",
           "README.md"]

def run(cmd, timeout=3600):
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r, round(time.time() - t0, 1)

def main():
    quick = "--quick" in sys.argv
    checks = []
    def add(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        print(f"[{'ناجح' if ok else 'فاشل'}] {name} {detail}", flush=True)
    missing = [f for f in CORE_FILES
               if not os.path.exists(os.path.join(BASE, f))]
    add("ملفات أساسية في البرنامج-النهائي", not missing, f"غائب: {missing}")
    missing_r = [f for f in R_FILES
                 if not os.path.exists(os.path.join(HERE, f))]
    add("ملفات أساس-R", not missing_r, f"غائب: {missing_r}")
    r, secs = run([sys.executable, os.path.join(HERE, "اختبارات-أساس-R.py")],
                  timeout=600)
    add("اختبارات أساس-R (R1/R3/R5/R6/R9/R10)", r.returncode == 0,
        f"خروج {r.returncode} في {secs}ث — {(r.stdout+r.stderr).strip().splitlines()[-1:] }")
    r, secs = run([sys.executable, os.path.join(HERE, "حالة-STATE.py"), "check"],
                  timeout=120)
    add("STATE.json: كل done ببرهان على القرص", r.returncode == 0,
        f"خروج {r.returncode}")
    suites = "تخطي --quick (لا ادعاء 20/20)"
    if not quick:
        r, secs = run([sys.executable,
                       os.path.join(BASE, "تشغيل-كل-الاختبارات.py")])
        tail = (r.stdout + r.stderr).strip().splitlines()[-1:]
        suites = f"{tail} في {secs}ث"
        m = re.search(r"المجموع: (\d+)/(\d+)", tail[0]) if tail else None
        add("تشغيل-كل-الاختبارات.py كل المجموعات (20/20)", r.returncode == 0
            and bool(m) and m.group(1) == m.group(2)
            and int(m.group(2)) >= 20, suites)
    else:
        print(f"[تخطي] المجموعات الـ20 — {suites}", flush=True)
    ok = all(c["ok"] for c in checks)
    report = {"ok": ok, "quick": quick, "suites": suites, "checks": checks}
    os.makedirs(os.path.join(HERE, "براهين"), exist_ok=True)
    with open(os.path.join(HERE, "براهين", "R2-verify.json"), "w",
              encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"\nVERIFY: {'ناجح' if ok else 'فاشل'} "
          f"({sum(c['ok'] for c in checks)}/{len(checks)} فحص)")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
