#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يشغّل كل مجموعات اختبارات استوديو-الإنتاج القائمة ذات الصلة بالبرنامج
النهائي بالتتابع، ويسجّل رمز الخروج والمدة وآخر سطور المخرجات في
نتائج-كل-الاختبارات.json/.txt بجانبه. لا يعدّل أي مجموعة.

بند 02 (حداثة بلا mtime): يكتب أيضًا نتائج-كل-الاختبارات.manifest.json
فيه بصمات sha256 للمصادر القانونية قبل التشغيل وبعده وبصمتا ملفي
النتائج، فتكشف بوابة-Q7-وتم-02 تعديل مصدر بعد النتائج ولو ضُبط
mtime يدويًا للخلف، وتغيّر مصدر أثناء التشغيل نفسه."""
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
SUITES = [
    "اختبارات-النواة.py",
    "اختبارات-الأساس.py",
    "اختبارات-طبقة-نظام-البرومبتات.py",
    "اختبارات-جولة-تالية-أ.py",
    "اختبارات-جولة-أقوى-أ.py",
    os.path.join("تحسين-مكتبة", "أ", "اختبارات-تحسين-أ.py"),
    os.path.join("تحسين-مكتبة", "ب", "اختبارات-تحسين-ب.py"),
    os.path.join("تحسين-مكتبة", "ج", "اختبارات-ج.py"),
    os.path.join("خارطة-بناء", "أ", "اختبارات-مراحل-0-3.py"),
    os.path.join("خارطة-بناء", "ب", "اختبارات-مراحل-4-7.py"),
    os.path.join("خارطة-بناء", "ج", "اختبارات.py"),
    os.path.join("دمج-موحد", "أ", "اختبارات-دمج-أ.py"),
    os.path.join("دمج-موحد", "ب", "اختبارات-واجهة.py"),
    os.path.join("دمج-موحد", "ب", "اختبارات-جودة-Q.py"),
    os.path.join("دمج-موحد", "ج", "اختبارات-شامل-ج.py"),
    os.path.join("البرنامج-النهائي", "اختبارات-النهائي.py"),
    os.path.join("البرنامج-النهائي", "اختبارات-التحرير-والمشاريع.py"),
    os.path.join("تطوير-كابشن-وتصدير", "اختبارات.py"),
    os.path.join("البرنامج-النهائي", "اختبارات-دمج-كابشن-وتصدير.py"),
    "اختبارات-صوت-منصة-أ.py",
    "اختبارات-قص-وصوت-ب.py",
    "اختبارات-عقد-مشروع-خطوة1.py",
    "اختبارات-zoom-خطوة2.py",
    "اختبارات-واجهة-قابلة-للاستخدام.py",
    "اختبارات-متصفح-تحديد-وسحب.py",
]
TIMEOUT = 1800
# نفس قائمة CANONICAL_SOURCES في بوابة-Q7-وتم-02-مفروضة.py حرفيًا؛
# اختبار مقترن يفرض تطابق القائمتين فلا تنحرف إحداهما صامتًا.
CANONICAL_SOURCES = ("برنامج.py", "بوابة-Q7-وتم-02-مفروضة.py",
                     "سجل-تغيير-وبوابة-تم-02.py",
                     "بوابة-دمج-جودة-Q7.py", "تشغيل-كل-الاختبارات.py")
RIYADH = timezone(timedelta(hours=3))


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_manifest():
    """{اسم: sha256|None} للمصادر القانونية الآن؛ الغائب None معلن."""
    out = {}
    for name in CANONICAL_SOURCES:
        p = os.path.join(HERE, name)
        out[name] = _sha256_file(p) if os.path.isfile(p) else None
    return out


def main():
    only = sys.argv[1:] or None
    # عيب مثبت باختبارات-مقترنة-تشغيل-كل-الاختبارات.py: مرشح لا يطابق
    # أي مجموعة كان يرجع نجاح 0/0 ويمسح نتائج-كل-الاختبارات.txt.
    if only and not any(o in rel for rel in SUITES for o in only):
        print(f"خطأ: المرشح {only} لا يطابق أي مجموعة من {len(SUITES)}؛ "
              "لم يُشغَّل شيء ولم تُمس النتائج السابقة")
        return 2
    manifest_before = source_manifest()
    results = []
    for rel in SUITES:
        if only and not any(o in rel for o in only):
            continue
        path = os.path.join(STUDIO, rel)
        print(f"\n===== {rel}", flush=True)
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, path], cwd=os.path.dirname(path),
                               capture_output=True, text=True, timeout=TIMEOUT)
            code, out = r.returncode, (r.stdout or "") + (r.stderr or "")
        except subprocess.TimeoutExpired as e:
            code = -1
            out = ((e.stdout or b"").decode("utf-8", "replace")
                   if isinstance(e.stdout, bytes) else (e.stdout or "")) \
                + f"\nTIMEOUT بعد {TIMEOUT}ث"
        secs = round(time.time() - t0, 1)
        tail = "\n".join(out.strip().splitlines()[-6:])
        print(tail, flush=True)
        print(f"--> خروج {code} في {secs}ث", flush=True)
        results.append({"suite": rel, "exit": code, "seconds": secs,
                        "tail": tail})
        with open(os.path.join(HERE, "نتائج-كل-الاختبارات.json"), "w",
                  encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=1)
    lines = ["نتائج كل مجموعات اختبارات استوديو-الإنتاج (تشغيل فعلي بالتتابع)",
             "=" * 60]
    for r in results:
        lines.append(f"[{'ناجح' if r['exit'] == 0 else 'فاشل'}] {r['suite']} "
                     f"— خروج {r['exit']}، {r['seconds']}ث")
        lines += ["    " + ln for ln in r["tail"].splitlines()]
    ok = sum(1 for r in results if r["exit"] == 0)
    lines.append(f"\nالمجموع: {ok}/{len(results)} مجموعة ناجحة")
    text = "\n".join(lines)
    with open(os.path.join(HERE, "نتائج-كل-الاختبارات.txt"), "w",
              encoding="utf-8") as f:
        f.write(text + "\n")
    manifest_after = source_manifest()
    manifest = {
        "generated_at": datetime.now(RIYADH).isoformat(timespec="seconds"),
        "suites_total": len(results),
        "suites_passed": ok,
        "results_json_sha256": _sha256_file(
            os.path.join(HERE, "نتائج-كل-الاختبارات.json")),
        "results_txt_sha256": _sha256_file(
            os.path.join(HERE, "نتائج-كل-الاختبارات.txt")),
        "sources_before": manifest_before,
        "sources_after": manifest_after,
        "sources_changed_during_run": [
            n for n in CANONICAL_SOURCES
            if manifest_before[n] != manifest_after[n]],
    }
    with open(os.path.join(HERE, "نتائج-كل-الاختبارات.manifest.json"),
              "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("\n" + text)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
