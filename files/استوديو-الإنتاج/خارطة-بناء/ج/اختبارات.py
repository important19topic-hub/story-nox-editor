# -*- coding: utf-8 -*-
"""اختبارات تعريف إنجاز المراحل 8-10 على ملفات مؤقتة: python3 اختبارات.py"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import مرحلة8_قوائم as s8
import مرحلة9_قواعد_منزل as s9
import مرحلة10_فريق as s10
from مشغّل import SPEC_OK, SPEC_BAD

P = F = 0
def check(name, cond):
    global P, F
    print(("✓" if cond else "✗"), name)
    P, F = P + bool(cond), F + (not cond)

tmp = tempfile.mkdtemp()

# --- مرحلة 8: قائمتان منظمتان مرتبتان + إعادة تشغيل موثقة كسجل نسخ ---
lists = s8.build()
check("8: 20 ميزة و20 تحسين واجهة بالضبط",
      len(lists["ميزات"]) == 20 and len(lists["تحسينات_واجهة"]) == 20)
check("8: كل بند بجهد وأثر وحالة ومصدر حالة",
      all(r["جهد_ساعات"] > 0 and 1 <= r["أثر"] <= 5 and r["الحالة"] in s8.FACTOR
          and r["مصدر_الحالة"] for k in lists for r in lists[k]))
check("8: غير المنجز قبل التم، وداخل الطبقة تنازلي بالأولوية",
      all(all((a["الحالة"] == "تم") <= (b["الحالة"] == "تم") and
              (a["الحالة"] == "تم") != (b["الحالة"] == "تم") or a["أولوية"] >= b["أولوية"]
              for a, b in zip(v, v[1:])) for v in lists.values()))
check("8: غير المنجز يسبق المنجز ذا الجهد نفسه عمليًا (أعلى ميزة جزئية)",
      lists["ميزات"][0]["الحالة"] == "جزئي")
log = os.path.join(tmp, "سجل.jsonl")
r1 = s8.rerun(8, path=log)
r_dup = s8.rerun(8, path=log)
check("8: توثيق نسخة 1 عند مرحلة 8 ولا تكرار لنفس المرحلة",
      r1["موثقة"] and r1["نسخة"] == 1 and not r_dup["موثقة"])
check("8: إعادة التشغيل غير مستحقة بعد مرحلة واحدة ومستحقة بعد مرحلتين",
      not s8.due_for_rerun(9, log)[0] and s8.due_for_rerun(10, log)[0])
r2 = s8.rerun(10, path=log, overrides={"ذاكرة قواعد الفريق تطبق تلقائيًا": "تم"})
check("8: نسخة 2 عند مرحلة 10 تظهر فرق الحالة عن السابق",
      r2["موثقة"] and r2["نسخة"] == 2 and
      {"الاسم": "ذاكرة قواعد الفريق تطبق تلقائيًا", "من": "جزئي", "إلى": "تم"} in r2["تغيّرات"])
with open(log, encoding="utf-8") as _f2_file:
    check("8: السجل إلحاقي بسطر لكل نسخة", len(_f2_file.readlines()) == 2)

# --- مرحلة 9: قواعد نسخية من أعمال سابقة تُستشار في مشروع جديد فعليًا ---
led_path = os.path.join(tmp, "قواعد.json")
led = s9.seed(led_path)
check("9: ملف نسخي بقواعد لكل منها مصدر من عمل سابق",
      led["نسخة"] == "1.0" and len(led["قواعد"]) >= 12
      and all(r["مصدر"] and r["فحص"]["مفتاح"] for r in led["قواعد"]))
bad_dir = os.path.join(tmp, "مخالف")
bad = s9.create_project("مخالف", SPEC_BAD, bad_dir, led_path)
check("9: مشروع مخالف (3 كلمات صدمة/جرافيك ثابت/ستايلان/نشر بلا إذن) لا يُنشأ",
      not bad["أُنشئ"] and len(bad["استشارة"]["حاجبة"]) >= 4
      and not os.path.exists(os.path.join(bad_dir, "مشروع.json")))
ok = s9.create_project("جديد", SPEC_OK, os.path.join(tmp, "جديد"), led_path)
if ok["أُنشئ"]:
    with open(ok["مسار"], encoding="utf-8") as _json_file:
        proj = json.load(_json_file)
else:
    proj = {}
check("9: مشروع مطابق يُنشأ ويحمل نسخة القواعد والمطبقة داخله",
      ok["أُنشئ"] and proj["استشارة_قواعد_المنزل"]["نسخة_القواعد"] == "1.0"
      and len(proj["استشارة_قواعد_المنزل"]["قواعد_مطبقة"]) >= 12)
check("9: غياب إذن النشر تحذير مصرّح لا نجاح صامت ولا ادعاء إذن",
      any(w["id"] == "H12" for w in ok["استشارة"]["تحذيرات"]))
add = s9.add_rule("درس عينة جديد", "عمل عينة", "مونتاج", "x_key", "<=1", path=led_path)
dup = s9.add_rule("درس عينة جديد", "عمل عينة", "مونتاج", "x_key", "<=1", path=led_path)
check("9: درس جديد يرفع النسخة إلى 1.1 والتكرار لا يضاعف",
      add["أُضيفت"] and add["نسخة"] == "1.1" and not dup["أُضيفت"]
      and len(s9.load(led_path)["سجل_تغييرات"]) == 2)

# --- مرحلة 10: فريق مسمى ومدير يوزع ويدمج وتسليم واعتماد نهائي ---
check("10: أدوار مسماة بمسؤولية ومخرج لكل دور",
      len(s10.ROLES) >= 6 and "مدير" in s10.ROLES
      and all(v["مسؤولية"] and v["مخرج"] for v in s10.ROLES.values()))
mgr = s10.Manager(lambda spec: s9.consult(spec, led_path))
task = {"اسم": "عينة خطاف", "نوع": "خطاف",
        "أسطر": ["من كان يناديني بصوت أمي؟", "فتحت الباب وما لقيت أحد"]}
res = mgr.run(task, SPEC_OK, os.path.join(tmp, "مهمة"))
fin = res["تسليم"]
check("10: المهمة مرت بدورين+ (مونتير/صوت/مراجع) واعتماد نهائي",
      res["معتمدة"] and len(fin["أدوار_مرت_بها"]) >= 2
      and fin["أدوار_مرت_بها"][-1] == "مراجع_جودة")
handoffs = [e for e in fin["سجل_الفريق"] if e["حدث"] == "تسليم"]
check("10: كل تسليم من/إلى وبمخرج وملاحظة ومعيار قبول ومقبول",
      len(handoffs) == len(fin["أدوار_مرت_بها"]) and all(
          h["من"] and h["إلى"] and h["مخرج"] and h["ملاحظة"]
          and h["معيار_قبول"] and h["مقبول"] for h in handoffs))
check("10: مخرجات الأدوار ملفات فعلية على القرص",
      all(os.path.exists(os.path.join(tmp, "مهمة", m))
          for m in fin["مخرجات"].values()))
mgr2 = s10.Manager(lambda spec: s9.consult(spec, led_path))
res_bad = mgr2.run(task, SPEC_BAD, os.path.join(tmp, "مهمة-مخالفة"))
check("10: اعتماد نهائي محجوب عند مخالفات حاجبة رغم اكتمال الأدوار",
      not res_bad["معتمدة"]
      and not res_bad["تسليم"]["بوابات_الاعتماد"]["لا_مخالفات_حاجبة"])
mgr3 = s10.Manager(lambda spec: s9.consult(spec, led_path))
plan = mgr3.assign({"اسم": "x", "نوع": "غلاف"})
check("10: المدير يوزع حسب نوع المهمة (غلاف: موشن/كابشن/مراجع)",
      plan["أدوار_منفذة"] == ["موشن", "كابشن", "مراجع_جودة"])

print(f"\n{P}/{P+F} ناجح")
sys.exit(1 if F else 0)
