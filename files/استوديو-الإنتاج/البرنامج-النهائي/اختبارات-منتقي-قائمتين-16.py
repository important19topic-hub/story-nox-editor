# -*- coding: utf-8 -*-
"""اختبارات منتقي 16 — أعداد حرفية، بلا regression كامل."""
import importlib.util
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "منتقي", HERE / "منتقي-قائمتين-16.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

passed = failed = 0


def check(name, cond):
    global passed, failed
    if cond:
        passed += 1
        print(f"ناجح: {name}")
    else:
        failed += 1
        print(f"فاشل: {name}")


lists = M.load_lists()
check("قائمتان 20+20", len(lists["06"]) == 20 and len(lists["07"]) == 20)
check("06 جزئي 5 ومنجز/بحد 15 ومشكوك 3",
      sum(1 for i in lists["06"] if i["حالة"] == "جزئي") == 5
      and sum(1 for i in lists["06"] if i["حالة"] != "جزئي") == 15
      and sum(1 for i in lists["06"] if i["مشكوك_بأولويتها"]) == 3)
check("07 منجز 15 وبحد 5",
      sum(1 for i in lists["07"] if i["حالة"] == "منجز") == 15
      and sum(1 for i in lists["07"] if i["حالة"] == "منجز بحد") == 5)
check("06 كل بند جهد وأثر وقبول",
      all(i["جهد_متبقٍ_ساعات"] > 0 and 1 <= i["أثر_من_5"] <= 5
          and i["اختبار_قبول"] for i in lists["06"]))
check("07 كل بند عنصر وهيورستك وقياس",
      all(i["عنصر_الواجهة"] and i["هيورستك"] and i["تحسين_قابل_للقياس"]
          for i in lists["07"]))

# قبول صحيح: برقم من 06 وباسم حرفي من 07 وبمعرف
name07 = next(i["بند"] for i in lists["07"] if i["رقم"] == 17)
r = M.select_batch([
    {"list": "06", "item": 1, "why_now": "أعلى أثر/جهد بين الجزئي"},
    {"list": "07", "item": name07, "why_now": "حد R7 يمنع اعتماد الواجهة"},
    {"item": "06-16", "why_now": "مزامنة غير مدمجة في القانوني"},
], lists)
check("قبول 3 بمعرفات حرفية", r["ok"] and r["count"] == 3
      and [b["id"] for b in r["batch"]] == ["06-01", "07-17", "06-16"]
      and all(b["why_now"] for b in r["batch"]) and r["rejected"] == [])

# رفض خارج القائمة: رقم واسم وقائمة ثالثة وتقريب اسم
for label, sel in [
    ("رقم 21 خارج 06", {"list": "06", "item": 21, "why_now": "سبب"}),
    ("رقم 0 خارج 07", {"list": "07", "item": 0, "why_now": "سبب"}),
    ("اسم مخترع", {"list": "06", "item": "ميزة ثلاثية الأبعاد", "why_now": "سبب"}),
    ("قائمة 08", {"list": "08", "item": 1, "why_now": "سبب"}),
    ("اسم مقرب لا حرفي", {"list": "07", "item": "تدقيق RTL", "why_now": "سبب"}),
    ("معرف خارج 07-99", {"item": "07-99", "why_now": "سبب"}),
]:
    r = M.select_batch([sel], lists)
    check(f"رفض {label}", not r["ok"] and r["count"] == 0
          and r["batch"] == [] and len(r["rejected"]) == 1)

# رفض بلا سبب لماذا-الآن: غائب وفارغ ومسافات
for label, sel in [
    ("سبب غائب", {"list": "06", "item": 1}),
    ("سبب فارغ", {"list": "07", "item": 5, "why_now": ""}),
    ("سبب مسافات", {"list": "06", "item": 18, "why_now": "   "}),
]:
    r = M.select_batch([sel], lists)
    check(f"رفض {label}", not r["ok"] and len(r["rejected"]) == 1
          and "لماذا-الآن" in r["rejected"][0]["reason"])

# مختلط صالح+خارج: رفض كلي بلا قبول جزئي ولا استبدال
r = M.select_batch([
    {"list": "06", "item": 1, "why_now": "سبب صالح"},
    {"list": "06", "item": "نشر تلقائي", "why_now": "سبب"},
], lists)
check("مختلط يرفض الدفعة كلها", not r["ok"] and r["batch"] == []
      and len(r["rejected"]) == 1)

# تكرار وفارغة وبلا بند
r = M.select_batch([{"list": "06", "item": 1, "why_now": "أ"},
                    {"item": "06-01", "why_now": "ب"}], lists)
check("رفض تكرار", not r["ok"] and "تكرار" in r["rejected"][0]["reason"])
check("رفض دفعة فارغة", not M.select_batch([], lists)["ok"])
check("رفض بلا بند", not M.select_batch(
    [{"list": "06", "why_now": "سبب"}], lists)["ok"])

# CLI: قبول خروج 0 ورفض خروج 2
ok = subprocess.run([sys.executable, str(HERE / "منتقي-قائمتين-16.py"),
                     json.dumps([{"list": "07", "item": 5,
                                  "why_now": "تاريخ الجلسة فقط"}],
                                ensure_ascii=False)],
                    capture_output=True, text=True)
check("CLI قبول خروج 0", ok.returncode == 0
      and json.loads(ok.stdout)["count"] == 1)
bad = subprocess.run([sys.executable, str(HERE / "منتقي-قائمتين-16.py"),
                      json.dumps([{"list": "06", "item": 99,
                                   "why_now": "سبب"}])],
                     capture_output=True, text=True)
check("CLI رفض خروج 2", bad.returncode == 2
      and json.loads(bad.stdout)["ok"] is False)

print(f"المجموع: {passed} ناجح، {failed} فاشل")
raise SystemExit(0 if failed == 0 else 1)
