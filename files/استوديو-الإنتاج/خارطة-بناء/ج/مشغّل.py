# -*- coding: utf-8 -*-
"""مشغّل المراحل 8-10: python3 مشغّل.py [الكل|8|9|10|حالة]
الكل: توثيق القوائم عند مرحلة 8 ← قواعد منزل ومشروع جديد يُستشار فيه
← مهمة فريق عينة ← إعادة تشغيل القوائم عند مرحلة 10 (بعد مرحلتين)
فيظهر الفرق في سجل النسخ. لا نشر، لا مدفوع، لا ثري دي."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import مرحلة8_قوائم as s8
import مرحلة9_قواعد_منزل as s9
import مرحلة10_فريق as s10

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "عينات")

SPEC_OK = {"transition_s": 0.2, "graphics_over_face": False,
 "hit_over_speech": False, "static_graphics": 0, "proof_planned": True,
 "shock_words": 1, "styles": 1, "min_shot_score": 7.5,
 "linear_unjustified": 0, "camera_unjustified": 0, "roles_planned": 3,
 "publish_permission": False, "continuous_music_bed": False,
 "hook_words": 5, "continuity_checked": True}
# ملحوظة: publish_permission=False حاجبة فقط إن كان النشر ضمن المواصفة؛
# مشروعنا داخلي بلا نشر، فنصرّح بها True بمعنى «لا نشر إلا بإذن»؟ لا —
# الصدق: القاعدة تفحص إذن النشر، والمشروع الداخلي لا ينشر، فنحذف المفتاح
# فيظهر تحذير «غير مصرّح» بدل ادعاء إذن غير موجود.
SPEC_OK.pop("publish_permission")

SPEC_BAD = dict(SPEC_OK, shock_words=3, static_graphics=2, styles=2,
                publish_permission=False)

def stage8():
    r = s8.rerun(8)
    lists = s8.build()
    with open(os.path.join(HERE, "قوائم-20-ميزة-و20-واجهة.txt"), "w", encoding="utf-8") as f:
        f.write(s8.render_txt(lists))
    with open(os.path.join(HERE, "قوائم-20-ميزة-و20-واجهة.json"), "w", encoding="utf-8") as f:
        json.dump(lists, f, ensure_ascii=False, indent=1)
    print("مرحلة 8:", json.dumps(r, ensure_ascii=False))
    return r

def stage9():
    led = s9.seed()
    bad = s9.create_project("مشروع-مخالف-عينة", SPEC_BAD,
                            os.path.join(SAMPLES, "مشروع-مخالف"))
    ok = s9.create_project("خطاف-قصة-جديدة-عينة", SPEC_OK,
                           os.path.join(SAMPLES, "مشروع-جديد"))
    print(f"مرحلة 9: قواعد نسخة {led['نسخة']} ({len(led['قواعد'])} قاعدة) | "
          f"مخالف أُنشئ؟ {bad['أُنشئ']} بحاجبات "
          f"{[b['id'] for b in bad['استشارة']['حاجبة']]} | "
          f"جديد أُنشئ؟ {ok['أُنشئ']} -> {ok.get('مسار')}")
    return led, bad, ok

def stage10():
    mgr = s10.Manager(s9.consult)
    task = {"اسم": "تجهيز خطاف تشويقي لقصة جديدة (عينة داخلية)",
            "نوع": "خطاف",
            "أسطر": ["من كان يناديني بصوت أمي؟",
                     "الساعة ثلاث الفجر والبيت نايم",
                     "فتحت الباب وما لقيت أحد",
                     "بس الصوت رجع من داخل الغرفة"],
            "أصول": ["ضربة-قصيرة.wav"]}
    res = mgr.run(task, SPEC_OK, os.path.join(SAMPLES, "مهمة-فريق"))
    print(f"مرحلة 10: أدوار {res['تسليم']['أدوار_مرت_بها']} | "
          f"اعتماد نهائي؟ {res['معتمدة']} -> {res['مسار_التسليم']}")
    # إعادة تشغيل القوائم بعد مرحلتين (8 -> 10): 9 و10 أكملتا بندين
    r = s8.rerun(10, overrides={
        "ذاكرة قواعد الفريق تطبق تلقائيًا": "تم",
        "سجل فيدباك محفوظ بتوقيت وحالة": "تم"})
    print("إعادة تشغيل القوائم عند مرحلة 10:", json.dumps(r, ensure_ascii=False))
    lists = s8.build({"ذاكرة قواعد الفريق تطبق تلقائيًا": "تم",
                      "سجل فيدباك محفوظ بتوقيت وحالة": "تم"})
    with open(os.path.join(HERE, "قوائم-20-ميزة-و20-واجهة.txt"), "w", encoding="utf-8") as f:
        f.write(s8.render_txt(lists))
    with open(os.path.join(HERE, "قوائم-20-ميزة-و20-واجهة.json"), "w", encoding="utf-8") as f:
        json.dump(lists, f, ensure_ascii=False, indent=1)
    return res

def board():
    lists = s8.build({"ذاكرة قواعد الفريق تطبق تلقائيًا": "تم",
                      "سجل فيدباك محفوظ بتوقيت وحالة": "تم"})
    def table(rows):
        return "".join(f"<tr><td>{r['ترتيب']}</td><td>{r['الاسم']}</td>"
                       f"<td>{r['الحالة']}</td><td>{r['جهد_ساعات']}س</td>"
                       f"<td>{r['أثر']}/5</td><td>{r['أولوية']}</td></tr>"
                       for r in rows)
    html = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><meta charset="utf-8">
<title>خارطة بناء ج — مراحل 8-10</title>
<style>body{{font-family:sans-serif;background:#111;color:#eee;padding:20px}}
table{{border-collapse:collapse;width:100%;margin-bottom:24px}}
td,th{{border:1px solid #444;padding:6px;text-align:right}}</style>
<h1>مراحل 8–10: قوائم مرتبة بجهد/أثر</h1>
<h2>20 ميزة</h2><table><tr><th>#</th><th>الميزة</th><th>الحالة</th><th>جهد</th><th>أثر</th><th>أولوية</th></tr>{table(lists['ميزات'])}</table>
<h2>20 تحسين واجهة</h2><table><tr><th>#</th><th>التحسين</th><th>الحالة</th><th>جهد</th><th>أثر</th><th>أولوية</th></tr>{table(lists['تحسينات_واجهة'])}</table>
<p>قواعد المنزل: قواعد-منزل-نسخي.json | سجل نسخ القوائم: سجل-نسخ-القوائم.jsonl | عينة الفريق: عينات/مهمة-فريق/تسليم-نهائي.json</p></html>"""
    p = os.path.join(HERE, "لوحة.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(html)
    return p

def status():
    log = s8._read_log()
    print("نسخ القوائم الموثقة:", [(e["نسخة"], e["مرحلة"]) for e in log])
    print("استحقاق إعادة التشغيل عند 11:", s8.due_for_rerun(11))
    if os.path.exists(s9.LEDGER):
        led = s9.load()
        print(f"قواعد المنزل نسخة {led['نسخة']}، {len(led['قواعد'])} قاعدة")
    print("أدوار الفريق:", list(s10.ROLES))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "الكل"
    if cmd in ("الكل", "8"):
        stage8()
    if cmd in ("الكل", "9"):
        stage9()
    if cmd in ("الكل", "10"):
        stage10()
    if cmd == "الكل":
        print("لوحة:", board())
    if cmd == "حالة":
        status()
