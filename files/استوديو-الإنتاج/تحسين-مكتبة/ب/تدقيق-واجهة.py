#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تدقيق واجهة 20 تحسينًا — Prompt07 فوق قائمة «20 تحسين واجهة» المجردة
====================================================================
القديم: 20 اسمًا بلا عنصر ولا معيار. هنا كل تحسين مربوط بـ:
 عنصر واجهة محدد في القانوني البرنامج-النهائي/برنامج.py وواجهة-prompt07.py
 وقدرات-محلية.py (F4: خادم واجهة-تايملاين تقاعد ونُقلت قدراته)، هيورستك Nielsen،
 تحسين قابل للقياس (مقياس + هدف + طريقة قياس)، ونمط NLE مقترح
 (Premiere/DaVinci/CapCut). الحالة لا تُدّعى: تُفحص آليًا بوجود رموز
 التنفيذ في ملف الواجهة الفعلي؛ غياب رمز = «غير مثبت في الكود».
المخرجات: تدقيق-واجهة.json + .txt بجانب هذا الملف.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(HERE, "..", "..", "البرنامج-النهائي")
UI = os.path.join(FINAL, "برنامج.py")
UI_FILES = [UI, os.path.join(FINAL, "واجهة-prompt07.py"),
            os.path.join(FINAL, "قدرات-محلية.py"),
            os.path.join(FINAL, "تشخيص-مصادر.py")]

# (التحسين, عنصر الواجهة, هيورستك, قياس قابل للتحقق, نمط NLE, رموز إثبات في الكود)
U = [
 ("معاينة حية", "#vid + #playhead", "وضوح حالة النظام", "زمن من تعديل لقطة لظهورها في المعاينة <1ث على عينة 720p؛ يقاس بساعة إيقاف 5 مرات", "Program Monitor في Premiere", ["id=\"vid\"", "playhead"]),
 ("عدّاد بناء بطاقات", "#cards + #caps", "وضوح حالة النظام", "العدّاد يطابق عدد البطاقات الفعلي في 10/10 عمليات إضافة/حذف", "عداد عناصر Sequence في DaVinci", ['id="cards"', 'id="caps"']),
 ("اختصارات قص وتراجع", "keydown: S قص، Ctrl+Z تراجع، J/K/L", "مرونة وكفاءة الخبير", "قص+تراجع بلوحة المفاتيح فقط في <3ث دون فأرة؛ اختبار مهمة موقوت", "JKL + S في Premiere/DaVinci", ["keydown", "ctrlKey"]),
 ("سحب كابشن للموضع", "#capoverlay سحب pointer (route caption-pos حي، overlay غير موجود بعد)", "تحكم المستخدم وحريته", "موضع الكابشن بعد السحب يطابق المحفوظ ±2% من الارتفاع بعد إعادة الفتح", "سحب نص Essential Graphics", ["capoverlay", "pointerup"]),
 ("بحث في المكتبة", "#libsearch + #libresults", "تعرف بدل تذكر", "نتيجة بحث «باب» تظهر <300ms محليًا وعددها يطابق ملفات المكتبة", "Media Browser بحث Premiere", ["libsearch", "library_search"]),
 ("زر proof واحد", "زر #bProof", "منع الخطأ", "ضغطة واحدة تنتج حكم pass/fail؛ صفر خطوات وسيطة في اختبار مهمة", "QC/Deliver في DaVinci", ["bProof", "/api/proof"]),
 ("مكتبة مشاريع", "#projSel قائمة المشاريع", "تعرف بدل تذكر", "فتح أي مشروع محفوظ في ≤2 ضغطة من بدء الواجهة", "Project Manager في DaVinci", ["projSel", "/api/projects"]),
 ("نسخ مشروع", "نسخة من الحالي #newProjCopy + /api/project/duplicate", "تحكم المستخدم وحريته", "النسخة مستقلة: تعديلها لا يغير الأصل (فحص revision للاثنين)", "Duplicate Sequence", ["newProjCopy", "duplicate"]),
 ("حفظ تلقائي", "#saveState + autosave", "منع الخطأ", "كل عملية ترفع revision وتظهر «حفظ تلقائي»؛ صفر فقد عند قتل الخادم وإعادة فتحه", "Autosave في CapCut/Premiere", ["saveState", "autosave"]),
 ("موجة صوتية", "#wave + /api/waveform", "وضوح حالة النظام", "قمم الموجة تطابق صمتًا معلوم الموضع ±0.2ث في عينة اختبار", "Waveform على مسار الصوت DaVinci", ["id=\"wave\"", "/api/waveform"]),
 ("رقائق كابشن", "#caps صفوف قابلة للنقر", "تعرف بدل تذكر", "كل رقاقة تنقل المعاينة لزمن كلمتها ±0.1ث عند الضغط", "Text panel كلمات Premiere", ['id="caps"', "seek("]),
 ("مفتش لون وصوت وإطار", "#selInfo + تحرير نص الكابشن", "اتساق ومعايير", "تغيير قيمة مفتش ينعكس في المشروع المحفوظ فورًا (فحص JSON)", "Inspector في DaVinci/CapCut", ["selInfo", "bCapText"]),
 ("قبل/بعد لون", "لوحة قبل/بعد في المفتش", "وضوح حالة النظام", "مقارنة قبل/بعد لنفس الفريم (نفس التوقيت ±1 فريم) لا فريمين مختلفين", "Before/After wipe DaVinci Color", ["قبل", "بعد"]),
 ("قائمة ملاحظات M", "#notes + #noteText", "تعرف بدل تذكر", "ملاحظة عند توقيت تظهر في القائمة وتنقل المعاينة له عند الضغط", "Markers panel Premiere", ["id=\"notes\"", "loadNotes"]),
 ("حالة تصدير", "#exportProg + #exportStage", "وضوح حالة النظام", "حالة التصدير تتحدث دون إعادة تحميل؛ زمن اكتمال معروض بعد الانتهاء", "Export queue CapCut", ["exportProg", "exportStage"]),
 ("قوالب جاهزة", "#templates", "تعرف بدل تذكر", "تطبيق قالب يملأ البطاقات كلها بضغطة واحدة (عدّ قبل/بعد)", "Templates CapCut", ["templates", "/api/templates"]),
 ("تبديل طولي/عرضي", "زر تبديل 720x1280/1280x720", "تحكم المستخدم وحريته", "التبديل قابل للتراجع ويحفظ اللقطات كلها (عدّ ثابت قبل/بعد)", "Sequence settings Premiere", ["orientation", "1280"]),
 ("بحث نصي في الكابشن", "#capsearch", "مرونة وكفاءة الخبير", "بحث كلمة يعيد رقائقها فقط؛ صفر نتائج لكلمة غائبة", "Transcript search Premiere", ["capsearch", 'id="caps"']),
 ("سجل فيدباك", "#notes + ملاحظات محفوظة JSON", "مساعدة على التعرف والاسترداد", "كل ملاحظة بتوقيت وحالة؛ لا ملاحظة تضيع بعد إعادة الفتح (عدّ ثابت)", "Review comments Frame.io-style", ["/api/feedback.txt", "loadNotes"]),
 ("وضع داكن/فاتح", "زر classList.toggle('light')", "جماليات وتصميم بسيط", "تباين نص/خلفية ≥4.5:1 في الوضعين (فحص ألوان CSS آليًا)", "UI brightness DaVinci", ["light", "classList.toggle"]),
]


def audit(ui_path=UI):
    # F4: الواجهة القانونية موزعة على برنامج.py + رقعة prompt07 + وحدتي
    # القدرات المنقولة؛ التدقيق يفحص مجموعها لا خادمًا متقاعدًا
    src = ""
    for fp in UI_FILES:
        with open(fp, encoding="utf-8") as _f2_file:
            src += _f2_file.read() + "\n"
    rows = []
    for name, element, heur, measure, nle, tokens in U:
        found = [t for t in tokens if t in src]
        rows.append({
            "تحسين": name, "عنصر_الواجهة": element, "هيورستك": heur,
            "تحسين_قابل_للقياس": measure, "نمط_NLE": nle,
            "رموز_الإثبات": tokens, "رموز_موجودة": found,
            "حالة": "مثبت في الكود" if len(found) == len(tokens)
                    else "جزئي/غير مثبت",
        })
    return {"ملف_الواجهة": os.path.abspath(ui_path), "العدد": len(rows),
            "مثبت": sum(1 for r in rows if r["حالة"] == "مثبت في الكود"),
            "بنود": rows}


if __name__ == "__main__":
    doc = audit()
    jp = os.path.join(HERE, "تدقيق-واجهة.json")
    tp = os.path.join(HERE, "تدقيق-واجهة.txt")
    with open(jp, "w", encoding="utf-8") as _f2_file:
        json.dump(doc, _f2_file, ensure_ascii=False, indent=1)
    lines = ["‏تدقيق واجهة Story Nox — 20 تحسينًا (Prompt07)",
             f"‏مثبت في الكود: {doc['مثبت']}/{doc['العدد']} — {doc['ملف_الواجهة']}", ""]
    for i, r in enumerate(doc["بنود"], 1):
        lines += [f"‏{i}. [{r['حالة']}] {r['تحسين']} — عنصر: {r['عنصر_الواجهة']}",
                  f"‏    هيورستك: {r['هيورستك']} | نمط NLE: {r['نمط_NLE']}",
                  f"‏    قياس: {r['تحسين_قابل_للقياس']}"]
    with open(tp, "w", encoding="utf-8") as _f2_file:
        _f2_file.write("\n".join(lines) + "\n")
    print(json.dumps({"json": jp, "txt": tp, "مثبت": doc["مثبت"],
                      "غير_مثبت": [r["تحسين"] for r in doc["بنود"]
                                   if r["حالة"] != "مثبت في الكود"]},
                     ensure_ascii=False, indent=1))
    sys.exit(0 if doc["العدد"] == 20 else 1)
