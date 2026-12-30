# -*- coding: utf-8 -*-
"""حارس: لا قراءة JSON بفتح ملف بلا with في شجرة files، وread_json المركزية تعمل."""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILES_ROOT = os.path.dirname(HERE)  # files/
PATTERN = "json.load" + "(open("  # مجزأة حتى لا يطابق الحارس نفسه
fails = []


def check(name, ok, detail=""):
    print(f"[{'ناجح' if ok else 'فاشل'}] {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        fails.append(name)


hits = []
for dirpath, dirs, names in os.walk(FILES_ROOT):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for name in names:
        if name.endswith(".py"):
            p = os.path.join(dirpath, name)
            with open(p, encoding="utf-8", errors="ignore") as f:
                if PATTERN in f.read():
                    hits.append(os.path.relpath(p, FILES_ROOT))
check("لا نمط قديم في أي ملف .py", not hits, f"{len(hits)} ملفًا: {hits[:5]}")

shared = os.path.join(HERE, "أدوات-مشتركة.py")
check("أدوات-مشتركة.py موجودة", os.path.isfile(shared))
if os.path.isfile(shared):
    import importlib.util
    spec = importlib.util.spec_from_file_location("أدوات_مشتركة", shared)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump({"سلام": 1}, f, ensure_ascii=False)
        tmp = f.name
    try:
        check("read_json تقرأ فعليًا", mod.read_json(tmp) == {"سلام": 1})
    finally:
        os.unlink(tmp)

print(f"المجموع: {'الكل ناجح' if not fails else f'فشل {len(fails)}'}")
sys.exit(1 if fails else 0)
