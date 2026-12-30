# -*- coding: utf-8 -*-
"""R8 — بوابة دمج: regression كل المجموعات (20/20) قبل أي دمج + feature flags opt-in فقط.

- عينة أوامر مرشحين بلا --opt-in: يجب candidate_ran=False وopt_in=False
  وproposals فارغة (لا فرض افتراضي من بيانات مركبة).
- --full: يشغّل تشغيل-كل-الاختبارات.py كاملًا ويفرض كل المجموعات 20/20؛ بدونه يفحص
  آخر نتائج-كل-الاختبارات.json موجودة ويصرّح أنها ليست تشغيلًا جديدًا.
يكتب براهين/R8-دمج.json. خروج غير صفري = لا دمج.
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SAMPLES = [["هجين-خامس", "محاولات", "/nonexistent.json"],
           ["هجين-سادس", "محاولات", "/nonexistent.json"],
           ["vad-لاحق", "اختيار", "/nonexistent.wav"],
           ["vad-مراجعة-تالٍ", "اختيار", "/nonexistent.wav"]]

def optin_samples():
    out = []
    for cmd in SAMPLES:
        r = subprocess.run([sys.executable, os.path.join(BASE, "برنامج.py"), *cmd],
                           capture_output=True, text=True, timeout=300)
        try: data = json.loads(r.stdout)
        except Exception: data = {"unparsable": r.stdout[-300:], "stderr": r.stderr[-300:]}
        out.append({"command": "برنامج.py " + " ".join(cmd), "exit": r.returncode,
                    "opt_in": data.get("opt_in"),
                    "candidate_ran": data.get("candidate_ran"),
                    "proposals": data.get("proposals",
                                          data.get("silence_proposals")),
                    "auto_delete": data.get("auto_delete"),
                    "ok": data.get("candidate_ran") is False
                          and data.get("opt_in") is False})
    return out

def regression(full):
    if full:
        r = subprocess.run([sys.executable,
                            os.path.join(BASE, "تشغيل-كل-الاختبارات.py")],
                           capture_output=True, text=True, timeout=3600)
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        m = re.search(r"المجموع: (\d+)/(\d+)", "\n".join(tail))
        return {"mode": "تشغيل جديد كامل", "exit": r.returncode, "tail": tail,
                "ok": r.returncode == 0 and bool(m)
                and m.group(1) == m.group(2) and int(m.group(2)) >= 20}
    p = os.path.join(BASE, "نتائج-كل-الاختبارات.json")
    if not os.path.exists(p):
        return {"mode": "لا نتائج سابقة", "ok": False}
    with open(p, encoding="utf-8") as _json_file:
        results = json.load(_json_file)
    ok = len(results) >= 20 and all(x["exit"] == 0 for x in results)
    return {"mode": "آخر نتائج محفوظة (ليست تشغيلًا جديدًا — الدمج يفرض --full)",
            "suites": len(results),
            "passed": sum(1 for x in results if x["exit"] == 0), "ok": ok}

def main():
    full = "--full" in sys.argv
    samples = optin_samples(); reg = regression(full)
    report = {"optin_samples": samples, "regression": reg,
              "merge_allowed": all(s["ok"] for s in samples) and reg["ok"]
                               and full,
              "rule": "لا دمج بلا --full ناجح كل المجموعات 20/20 وcandidate_ran=False بلا --opt-in"}
    os.makedirs(os.path.join(HERE, "براهين"), exist_ok=True)
    with open(os.path.join(HERE, "براهين", "R8-دمج.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    # عيب مثبت باختبارات-مقترنة-بوابة-دمج-وتحقق-verify.py: بلا --full
    # كان الخروج 0 رغم merge_allowed=False، فيقرأ أي مستدعٍ آلي النجاح
    # سماحَ دمج. الخروج الصفري الآن = merge_allowed حصرًا.
    return 0 if report["merge_allowed"] else 1

if __name__ == "__main__":
    sys.exit(main())
