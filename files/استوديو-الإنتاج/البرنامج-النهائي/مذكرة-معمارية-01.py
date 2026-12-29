#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مذكرة معمارية محدثة 01 — مولّدة من الكود الفعلي، لا مكتوبة يدويًا
================================================================
المصدر: مكتبة البرومبتات Prompt 01 + تدقيق Q و01–16 (بند 01 جزئي):
«برنامج.py وحش أحادي يجمع واجهة وتصديرًا وتحريرًا؛ ليست كل وحدة
قابلة للتبديل دون لمس غيرها، والمذكرة المعمارية أقدم من الدمج
النهائي» (تحسين-مكتبة/أ/مذكرة-معمارية.txt قبل الدمج).

هذه الوحدة تمسح البرنامج-النهائي/ و أساس-R/ بـAST في كل تشغيل
وتولّد مذكرة-معمارية-01.txt (+ .json): لكل وحدة قانونية طبقتها
وحدودها (مدخل/مخرج/لا تفعل) من سجل صريح أدناه، واقترانها المقاس
(من يحمّلها، ماذا تحمّل هي، هل تستورد برنامج.py)، واختبارها
المقترن إن وجد، وحكم قابلية تبديل. وحدة غير مسجلة لا تُخفى:
تظهر «غير مصنفة» بعددها — فالمذكرة لا تتقادم بصمت، وإعادة
توليدها بعد أي دمج سطر واحد.

قاعدة الحدود المفحوصة آليًا: وحدة قانونية لا تستورد/تحمّل
برنامج.py (الاقتران اتجاه واحد: القانوني يحمّل الوحدات)، ووحدة
بلا اختبار مقترن تُسمى. المخاطر >=3 مشتقة من أرقام المسح نفسه
مع تخفيف مقترح لكلٍّ (توجيه 01 الذاتي).

الربط بسطر واحد (منسق): بعد أي دمج شغّل
  python3 مذكرة-معمارية-01.py --write
أو CLI «مذكرة-معمارية-01» في برنامج.py -> main(a).
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
RIYADH = timezone(timedelta(hours=3))
MEMO_TXT = os.path.join(HERE, "مذكرة-معمارية-01.txt")
MEMO_JSON = os.path.join(HERE, "مذكرة-معمارية-01.json")

# سجل الطبقات والحدود: (طبقة، مدخل -> مخرج، لا تفعل)
# وحدة جديدة غير مسجلة هنا تظهر «غير مصنفة» في المذكرة عمدًا.
REGISTRY = {
    "برنامج.py": ("نواة/واجهة", "طلب HTTP/CLI ومشروع -> رندر/حالة محفوظة",
                  "لا منطق جودة خاص؛ يحمّل الوحدات ولا يُستورد منها"),
    "واجهة-prompt07.py": ("نواة/واجهة", "حالة مشروع -> عناصر واجهة 07",
                          "لا رندر ولا حفظ مباشر"),
    "تحرير-دقيق-وحفظ.py": ("تحرير", "عمليات تحرير -> مشروع محفوظ ذريًا/undo",
                            "لا تصدير"),
    "سحب-قص-وغراف.py": ("تحرير", "سحب مؤشر/كي فريم -> خطة قص/غراف",
                         "لا رندر نهائي"),
    "وحدة-تحرير-متقدم.py": ("تحرير", "مشروع -> عمليات متقدمة", "لا واجهة"),
    "مميزات-تحرير.py": ("تحرير", "مشروع -> مميزات تحرير", "لا نشر"),
    "تمديد-وجلد.py": ("تحرير", "كليب -> تمديد/حماية جلد", "لا حذف آلي"),
    "تراكب-غراف-كليبات.py": ("رندر", "كليبات متراكبة -> تركيب بلا ترميز مزدوج",
                              "لا قرار قص"),
    "غراف-لكل-كليب.py": ("رندر", "كليب+غراف -> طبقة مرندرة", "لا تجميع نهائي"),
    "رندر-غراف-وسرعة.py": ("رندر", "منحنى غراف -> فريمات مرندرة", "لا تحرير"),
    "إصلاح-صوت-وكابشن.py": ("صوت/كابشن", "خام+نص -> صوت منظف وكابشن ASS/SRT/VTT",
                             "لا نشر"),
    "تلوين-وميكس.py": ("صوت/لون", "مشروع -> تلوين وميكسر", "لا قص محتوى"),
    "عجلات-تلوين-تصدير.py": ("صوت/لون", "spec عجلات opt-in -> تمريرة lutrgb ذرية",
                              "محايد بلا ملفات؛ لا تطبيق بلا opt-in"),
    "qualifier-تصدير.py": ("صوت/لون", "spec Qualifier HSL opt-in -> تمريرة geq ذرية",
                              "محايد بلا ملفات؛ لا تطبيق بلا opt-in؛ geq بطيء قصير فقط"),
    "power-window-تصدير.py": ("صوت/لون", "spec Power Window opt-in -> تمريرة geq ذرية",
                              "محايد بلا ملفات؛ لا تطبيق بلا opt-in؛ highlight مرفوض؛ geq بطيء جدًا قصير فقط"),
    "fairlight-تصدير.py": ("صوت/لون", "spec Fairlight EQ/Dynamics/Mixer opt-in -> تمريرة مرشحات صوت ذرية وفيديو منسوخ",
                           "محايد بلا ملفات؛ لا تطبيق بلا opt-in؛ limiter افتراضي الواجهة مشغّل ومعلن؛ لا عزل stems"),
    "color-node-graph-تصدير.py": ("صوت/لون", "spec Color Node Graph Serial opt-in -> تمريرة lutrgb/colorchannelmixer ذرية",
                                  "محايد/الكل Bypass بلا ملفات؛ لا تطبيق بلا opt-in؛ تعارض عجلات/منحنيات مفردة مرفوض؛ عجلة جزئية مرفوضة"),
    "photo-develop-تصدير.py": ("صوت/لون", "spec Photo Develop WB/Tone/Presence opt-in -> تمريرة colorchannelmixer/lutrgb/convolution ذرية",
                              "محايد/مطفأ بلا ملفات؛ لا تطبيق بلا opt-in؛ حالة كليب محدد على البرنامج كاملًا؛ تشبع فعّال >2 geq بطيء"),
    "fusion-تصدير.py": ("رندر", "spec عقد Fusion opt-in -> تمريرة Blur/Glow/Color/Transform/Background/Text ذرية",
                              "محايد/الكل Bypass بلا ملفات؛ لا تطبيق بلا opt-in؛ تركيب معاينة بتقريبات معلنة وخلفية مكشوف سوداء"),
    "transform-تصدير.py": ("رندر", "spec Transform/Crop/كي فريم opt-in -> تمريرة هندسة overlay ذرية بمقاس البرنامج",
                              "محايد بلا ملفات؛ لا تطبيق بلا opt-in؛ Mode غير normal مرفوض؛ هندسة كليب محدد على البرنامج كاملًا؛ شفافية متحركة geq بطيء"),
    "تلوين-حر-وسكوب.py": ("صوت/لون", "فريم -> سكوب/تلوين حر", "لا تصدير"),
    "موجة-صوتية.py": ("صوت/كابشن", "صوت -> قمم موجة للواجهة", "لا تعديل صوت"),
    "أساس-R/خط-لون-Q1.py": ("جودة", "وسوم مصدر -> خطة تحويل لون/حجب مجهول",
                             "لا رندر وحده؛ يقرر ويحوّل بأمر المستدعي"),
    "توكنات-تصميم-Q2.py": ("جودة", "design-tokens.json -> قيم جرافيك موحدة",
                            "لا قيم مخترعة خارج الملف"),
    "تقرير-علو-Q3.py": ("جودة", "ناتج+حوار+سرير -> حكم قبول loudness وتقرير",
                        "لا تطبيع ولا تعديل صوت"),
    "إعدادات-موشن-Q4.py": ("جودة", "motion-config.json -> مدد/easing محسومة",
                            "لا مدة مخترعة؛ null يُحسم مركزيًا أو يُرفض"),
    "انتقالات-Q5.py": ("جودة", "قطع معلنة -> قرار انتقال/conform/إيقاع",
                       "لا بناء قطع من مشروع وحده"),
    "أساس-R/زوم-وكاميرا-Q6.py": ("جودة", "خطة زوم بسبب -> قبول/رفض قبل الرندر",
                                 "لا حركة بلا سبب معلن"),
    "بوابات-تصدير-08-14-15.py": ("جودة", "ناتج مصدّر -> تقرير بوابات بعد التصدير",
                                  "اقتراح رفع مؤثرات فقط؛ لا تطبيق آلي"),
    "تحسين-جودة.py": ("جودة", "مشروع -> إصلاحات Q مقاسة", "لا فرض افتراضي"),
    "طبقة-موصلات-03.py": ("موصلات", "طلب موصل -> نتيجة/فشل منظم",
                           "مدفوع محجوب بلا إذن يسمي الكلفة والمأذِن"),
    "اعتماد-جماعي-12.py": ("اعتماد", "دفعة جاهزة -> اعتماد واحد + تدقيق JSONL",
                            "غير الجاهز يُرفض كله؛ لا نشر مستنتج"),
    "قواعد-منزل-10.py": ("اعتماد", "مشروع مفتوح -> حجب/اقتراحات pending_review",
                          "لا اعتماد آلي لقاعدة جديدة"),
    "منتقي-قائمتين-16.py": ("تخطيط", "اختيار+سبب لماذا-الآن -> قبول/رفض",
                             "خارج القائمتين مرفوض بلا استبدال"),
    "روبريك-موشن-09.py": ("جودة", "درجات معايير -> حكم إعادة تحت 6",
                           "معايير بشرية غائبة تحجب؛ لا حكم بصري آلي"),
    "مشغل-فريق-11.py": ("فريق", "مهمة -> تسليم محرر->QA ببصمة",
                         "ready_for_human_approval فقط؛ لا اعتماد ذاتي"),
    "استمرار-محدود-13.py": ("فريق", "معايير+حد جولات -> وقف معلن بسجل برهان",
                             "وقف الحد ليس نجاحًا"),
    "مزامنة-كاميرات-05.py": ("مزامنة", "كاميرات -> إزاحات بثقة وخطة وضع اقتراحية",
                              "applied=False؛ ثقة منخفضة محجوبة لا مخمّنة"),
    "سجل-تغيير-وبوابة-تم-02.py": ("عملية", "تسليم/بند -> سطر سجل ملزم/حكم «تم»",
                                   "لا حذف/تعديل تاريخ؛ فشل مفتوح يحجب «تم»"),
    "مذكرة-معمارية-01.py": ("عملية", "شجرة كود -> مذكرة حدود/اقتران/مخاطر",
                             "لا تعديل كود؛ مسح وتوليد فقط"),
    "تشخيص-مصادر.py": ("نواة/واجهة", "مصدر -> تشخيص قدرات", "لا تعديل مصدر"),
    "قدرات-محلية.py": ("نواة/واجهة", "طلب -> قدرة محلية مجانية", "لا مدفوع"),
    "مميزات-رؤية.py": ("رؤية", "فريم -> وجه/موضوع خوارزمي محلي",
                        "ليس نموذج وجوه؛ ثقة منخفضة fallback آمن"),
    "تصنيف-داكن-حي.py": ("رؤية", "فريمات -> داكن حي/سواد كاقتراح",
                          "اقتراح باعتماد بشري فقط"),
    "قناع-وتتبع-وبيرول.py": ("رؤية", "مشروع -> قناع/تتبع/B-roll مقترح",
                              "لا إدراج B-roll آلي"),
    "تتبع-وبيرول-دلالي.py": ("رؤية", "مشروع -> تتبع دلالي مقترح", "لا إدراج آلي"),
    "محاذاة-راوي-واقعي.py": ("محاذاة", "خام+نص -> محاذاة كلمات/اقتراحات قص",
                              "اقتراحات فقط؛ لا قص آلي"),
    "مسار-موحد-محاولات-وديناميكية.py": ("محاذاة", "خام -> محاولات/ديناميكية مقترحة",
                                         "لا حذف آلي"),
    "تشغيل-كل-الاختبارات.py": ("عملية", "مجموعات قائمة -> نتيجة regression",
                                "لا إخفاء فشل مجموعة"),
    "أساس-R/تحقق-verify.py": ("عملية", "STATE+ملفات -> حكم verify",
                               "لا إعادة تجميد لقطة"),
    "أساس-R/حالة-STATE.py": ("عملية", "حالة بنود -> STATE.json/check",
                              "مصدر حقيقة واحد لا يُكتب من وحدات جانبية"),
    "أساس-R/قفل-جلسة.py": ("عملية", "جلسة/وحدة -> قفل/رفض تعارض",
                            "لا كسر قفل حي صامت"),
    "أساس-R/بوابة-دمج.py": ("عملية", "regression -> سماح/حجب دمج",
                             "opt-in فقط للمرشحين"),
    "أساس-R/بوابة-نشر.py": ("اعتماد", "علامات مراجعة -> سماح/حجب نشر",
                             "لا اعتماد نشر من مركّب"),
    "أساس-R/بوابة-تصدير-أصول.py": ("اعتماد", "أصول -> سماح/حجب بترخيص موثق",
                                    "غير الموثق محجوب"),
    "تحسين-رؤية-وصوت.py": ("رؤية", "مشروع -> تحسينات رؤية/صوت مقاسة", "لا فرض افتراضي"),
    "تحسين-كابشن-محاذاة.py": ("صوت/كابشن", "كابشن -> محاذاة محسنة", "لا نشر"),
    "تحسين-موشن-وكاش.py": ("رندر", "موشن -> كي فريمات easing وكاش", "linear بلا تبرير مرفوض"),
    "محاذاة-بلا-فجوات.py": ("محاذاة", "كلام متصل -> محاذاة بلا فجوات", "اقتراحات فقط"),
    "محاذاة-نهائي-ملتصق.py": ("محاذاة", "نهائي ملتصق -> إصلاح محاذاة كلمات", "اقتراحات فقط"),
    "محاولات-وغراف-معزول.py": ("محاذاة", "خام -> كشف محاولات معادة مقترح", "لا حذف آلي"),
    "مسح-سواد-طويل.py": ("رؤية", "فيديو طويل -> مسح سواد هرمي مقترح", "اقتراح باعتماد"),
    "معالجة-تجميد-سواد.py": ("رؤية", "سواد مجمد -> معالجة مقترحة", "اقتراح باعتماد"),
    "ربط-انتقالات-Q5.py": ("جودة", "مشروع -> ربط انتقالات Q5 بالرندر", "لا قطع بلا سبب مسجل"),
    "أساس-R/manifest-تراخيص.py": ("اعتماد", "مكتبة ملحقات -> manifest تراخيص",
                                   "لا أصل بلا مصدر/ترخيص"),
    "stems-حوار-سرير.py": ("صوت", "مسارات مشروع -> stems حوار/سرير/مؤثرات مرندرة",
                            "لا تخمين دور؛ غير المصنف معلن ويحجب الاعتماد"),
    "بوابة-دمج-جودة-Q7.py": ("جودة", "حزمة تغيير جودة -> سماح/حجب دمج ببرهان",
                              "لا دمج فعلي؛ حكم بوابة فقط"),
    "رندر-جرافيك-Q2.py": ("جرافيك", "نص/توكنات -> رندر supersample مقاس",
                           "لا قص نص خارج منطقة الأمان صامتًا"),
    "فحص-باندينج-Q1.py": ("جودة", "فريم -> قياس banding/مقارنة تدهور",
                           "عتبات مقترحة لا حكم بشري"),
    "استلام-وتجهيز-فيديو.py": ("استلام", "خام+نوع/عنوان -> فحص قبول ومسار طويل/شورت",
                                "لا مونتاج ولا نشر؛ الأصل لا يُمس"),
    "بوابة-Q7-وتم-02-مفروضة.py": ("عملية/قياس", "حزمة جودة -> بوابة دمج/تم وbenchmark كليب",
                                    "أداة قياس تحمّل القانوني للbenchmark فقط؛ لا مسار إنتاج"),
    "حدود-توسع-prompt04.py": ("عملية/قياس", "أحجام مشروع -> قياس زمن تحرير/undo/redo",
                               "أداة قياس تحمّل القانوني في مجلد مؤقت؛ لا تعديل إنتاج"),
    "خطة-بطاقات-مرجع-06.py": ("تخطيط", "مقاطع/تفريغ مرجع -> بطاقات مشهد باعتماد بشري",
                               "لا جلب رابط ولا تطبيق آلي ولا B-roll مُدرج"),
    "ستايل-موشن-عمودي.py": ("جرافيك", "مشروع/كلمات -> preset موشن عمودي بهوية Story Nox",
                             "لا هوية مرجع منسوخة ولا حذف/تطبيق آلي"),
    "فحص-زوم-بكسل-Q6.py": ("جودة", "ناتج+خطة زوم -> قياس بكسل بعد التصدير",
                            "حجب اعتماد عند تجاوز؛ لا حذف ناتج"),
    "أدوات-صوت-ومهام.py": ("صوت/مهام",
                            "إضافات ffmpeg محلية + مزامنة Multicam اقتراحية "
                            "+ قائمة Render دائمة + مواصفة Deliver "
                            "مشتقة/بتمريرة واحدة opt-in -> نتائج مقاسة",
                            "قطع Multicam pending_approval وapplied=False؛ "
                            "مواصفة بلا opt-in لا شيء وvp9 لا single-pass؛ "
                            "لا كتابة فوق قائم ولا حذف ولا shell"),
    "أدوات-صورة-متقدمة.py": ("صورة",
                              "Clone متحقق SHA-256 + تثبيت vidstab/deshake "
                              "+ تصحيح عدسة -> ناتج مقاس قبل/بعد",
                              "الوجهة القائمة لا تُمس؛ لا حذف آلي ولا نشر"),
    "معايرة-أرضية-مؤثرات-14-Q3.py": ("جودة/قياس",
                                      "36 خلطة مولدة معلومة -> مقترح أرضية "
                                      "مؤثرات 14 وفجوة Q3 موثق",
                                      "applied=False بانتظار تأكيد المستخدم؛ "
                                      "لا تغيير افتراضي ولا سماع بشري مدّعى"),
    "benchmark-ظلمة-جرافيك-15.py": ("جودة/قياس",
                                     "15 مشهدًا مولّدًا موسومًا -> قياس "
                                     "تباين/حجب/رفع/banding بند 15",
                                     "applied=False؛ لا فرض ولا حكم بصري "
                                     "بشري مدّعى"),
    "benchmark-minterpolate-Q5.py": ("جودة/قياس",
                                     "مشاهد مولّدة بفريمات محتجزة -> "
                                     "PSNR/SSIM/فريمات/كلفة minterpolate Q5",
                                     "applied=False؛ الافتراضي fps filter "
                                     "ولا فرض من مولّد"),
    "benchmark-بان-بكسل-Q6.py": ("جودة/قياس",
                                 "مشاهد مولّدة موسومة -> قياس بان "
                                 "phase correlation وحكم Q6",
                                 "applied=False؛ مولّد لا خام راوٍ "
                                 "ولا حكم بصري بشري مدّعى"),
    "benchmark-دوران-بكسل-Q6.py": ("جودة/قياس",
                                   "مشاهد مولّدة موسومة -> قياس دوران "
                                   "log-polar وحكم Q6",
                                   "applied=False؛ حد 5°/ث مقترح بانتظار "
                                   "تأكيد ولا حجب اعتماد قبل التأكيد"),
    "تعويض-drift-مزامنة-05.py": ("مزامنة",
                                  "كاميرتان + opt-in صريح -> drift ppm "
                                  "من نوافذ عبر الزمن وخطة تعويض pending؛ "
                                  "opt-in ثانٍ -> منحنى قطعي غير خطي",
                                  "applied=False؛ بلا opt-in لا تقدير "
                                  "ولا لمس ملفات؛ ثقة منخفضة/متطرف/قفزة محجوب"),
    "benchmark-تعويض-drift-05.py": ("جودة/قياس",
                                     "حالات drift مولّدة موسومة -> خطأ "
                                     "ppm/نهاية قبل وبعد وحجب fp/fn بند 05",
                                     "applied=False؛ مولّد لا خام كاميرتين "
                                     "حقيقيتين ولا فرض افتراضي"),
    "benchmark-تعويض-drift-غير-خطي-05.py": ("جودة/قياس",
                                     "drift غير خطي مولّد موسوم -> حجب "
                                     "fail-closed أو خطة ضمن تسامح معلن، fp/fn بند 05",
                                     "applied=False؛ مولّد لا خام كاميرتين "
                                     "حقيقيتين، المسار الخطي الافتراضي"),
    "benchmark-تمريرة-واحدة-Deliver.py": ("جودة/قياس",
                                     "غراف مولّد موسوم -> PSNR/زمن/استدعاءات "
                                     "مواصفة Deliver تمريرة واحدة مقابل ثنائي",
                                     "مولّد لا خام راوٍ؛ عتبات معلنة قبل "
                                     "التشغيل ولا حكم نشر مدّعى"),
    "benchmark-تعويض-drift-قطعي-05.py": ("جودة/قياس",
                                     "drift غير خطي مولّد موسوم -> خطة قطعية "
                                     "opt-in وخطأ قبل/بعد وحجب قفزة، fp/fn بند 05",
                                     "applied=False؛ مولّد لا خام كاميرتين "
                                     "حقيقيتين ولا رندر منفذ للخطة"),
}
# أدوات قياس معلنة تحمّل القانوني عمدًا لقياسه؛ ليست وحدات إنتاج
# ولا تُخفى: تظهر في المذكرة بسببها، وقابلية تبديلها غير مثبتة.
DECLARED_PROGRAM_LOADERS = {
    "بوابة-Q7-وتم-02-مفروضة.py": "benchmark نفس الكليب عبر المسار القانوني",
    "حدود-توسع-prompt04.py": "قياس حدود التوسع على النموذج القانوني",
}
# أنماط ليست وحدات قانونية: اختبارات ومرشحون opt-in وبواباتهم وتدريبات
NON_CANONICAL = re.compile(
    r"^(اختبارات|اختبار-|مرشح|opt-in|بوابة-محتجزة|بوابة-مرشح|قياس-مكشوفة|"
    r"برهان-مرشح|تدريب-|hybrid-|vad-|إصلاح-fp|بوابة-تعميم|واجهة-دمج|"
    r"تدقيق-|تقرير-F)")


def _scan_file(path):
    text = open(path, encoding="utf-8", errors="ignore").read()
    try:
        tree = ast.parse(text)
        defs = [n.name for n in tree.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef,
                                  ast.ClassDef))]
        doc = (ast.get_docstring(tree) or "").strip().splitlines()
        parse_error = ""
    except SyntaxError as e:
        defs, doc, parse_error = [], [], str(e)
    # اقتران محلي مقاس: أسماء ملفات .py مذكورة حرفيًا في المصدر
    refs = sorted({r for r in re.findall(r'"([^"\n]+\.py)"', text)
                   if " " not in r and len(r) < 60})
    # تحميل النواة مخالفة فقط بسياق تحميل فعلي؛ الذكر النصي أو تشغيل
    # CLI بعملية منفصلة (بوابة دمج) ليس اقتران استيراد
    load_tokens = ("_load(", "spec_from_file_location", "exec_module",
                   "importlib")
    quoted = ('"برنامج.py"', "'برنامج.py'")
    loads_program = any(any(q in ln for q in quoted)
                        and any(t in ln for t in load_tokens)
                        for ln in text.splitlines())
    invokes_program = any(any(q in ln for q in quoted) and "subprocess" in ln
                          for ln in text.splitlines())
    return {"lines": len(text.splitlines()), "defs": defs,
            "doc_first": doc[0][:90] if doc else "",
            "refs": refs, "parse_error": parse_error,
            "loads_program": loads_program,
            "invokes_program_cli": invokes_program}


def scan(root=HERE):
    rel_files = []
    for base in (root, os.path.join(root, "أساس-R")):
        if os.path.isdir(base):
            for name in sorted(os.listdir(base)):
                if name.endswith(".py"):
                    rel_files.append(os.path.relpath(
                        os.path.join(base, name), root))
    scans = {rel: _scan_file(os.path.join(root, rel)) for rel in rel_files}
    tests = [r for r in rel_files if os.path.basename(r).startswith("اختبارات")]
    # اختبار مقترن: ملف اختبارات يذكر اسم الوحدة حرفيًا
    test_text = {}
    for t in tests:
        test_text[t] = open(os.path.join(root, t), encoding="utf-8",
                            errors="ignore").read()
    program_refs = set(scans.get("برنامج.py", {}).get("refs", []))
    modules = []
    for rel in rel_files:
        base = os.path.basename(rel)
        if NON_CANONICAL.match(base):
            continue
        s = scans[rel]
        paired = [t for t in tests if base in test_text[t]]
        loads_program = s["loads_program"] and rel != "برنامج.py"
        declared_loader = DECLARED_PROGRAM_LOADERS.get(rel) if loads_program else None
        layer, boundary, never = REGISTRY.get(
            rel, ("غير مصنفة", "غير مسجلة في سجل الحدود", "—"))
        modules.append({
            "module": rel, "layer": layer, "boundary": boundary,
            "never": never, "lines": s["lines"], "defs": len(s["defs"]),
            "doc_first": s["doc_first"], "parse_error": s["parse_error"],
            "loaded_by_program": base in program_refs and rel != "برنامج.py",
            "loads": [r for r in s["refs"] if r != base],
            "loads_program_violation": loads_program and not declared_loader,
            "loads_program_declared": declared_loader,
            "invokes_program_cli": s["invokes_program_cli"],
            "paired_tests": paired,
            "swappable": (not loads_program and not s["parse_error"]
                          and layer != "غير مصنفة"),
        })
    unclassified = [m["module"] for m in modules if m["layer"] == "غير مصنفة"]
    no_test = [m["module"] for m in modules
               if not m["paired_tests"] and m["module"] != "برنامج.py"]
    violations = [m["module"] for m in modules if m["loads_program_violation"]]
    prog = next((m for m in modules if m["module"] == "برنامج.py"), {})
    risks = [
        {"risk": f"نواة أحادية: برنامج.py ‏{prog.get('lines',0)} سطرًا و"
                 f"{prog.get('defs',0)} تعريفًا يجمع واجهة وتصديرًا وتحريرًا؛ "
                 "أي تعديل فيه يهدد الكل",
         "mitigation": "كل قدرة جديدة وحدة معزولة بسطر ربط واحد (كما 05/02/01)؛ "
                       "لا منطق جديد داخل النواة إلا ربطًا، وregression قبل/بعد"},
        {"risk": f"وحدات غير مصنفة في سجل الحدود: {len(unclassified)} "
                 f"({', '.join(unclassified[:6]) or 'لا شيء'}) — حدودها غير معلنة "
                 "فقابلية تبديلها غير مثبتة",
         "mitigation": "تسجيل كل وحدة قانونية في REGISTRY عند إنشائها؛ "
                       "المذكرة المولدة تُظهر غير المصنف ولا تخفيه"},
        {"risk": f"وحدات قانونية بلا اختبار مقترن يذكرها: {len(no_test)} — "
                 "تبديلها بلا شبكة أمان",
         "mitigation": "اختبار مستقل لكل وحدة قبل ربطها (Q7)؛ القائمة في المذكرة "
                       "هي قائمة العمل مرتبة بالأكبر حجمًا"},
        {"risk": "اقتران بالتحميل بالمسار (importlib + أسماء ملفات عربية حرفية): "
                 "إعادة تسمية ملف تكسر المحمّل صامتًا حتى وقت التشغيل",
         "mitigation": "فحص المذكرة: كل ref في برنامج.py يجب أن يوجد ملفه؛ "
                       "الكسر يظهر في missing_refs قبل أي دمج"},
    ]
    known = {os.path.basename(x) for x in rel_files}
    studio = os.path.dirname(os.path.abspath(root))
    for base, dirs, names in os.walk(studio):
        dirs[:] = [d for d in dirs if "أرشيف" not in d
                   and d not in ("__pycache__", "node_modules")]
        known.update(n for n in names if n.endswith(".py"))
    missing_refs = sorted({r for m in modules for r in m["loads"]
                           if r not in known and "/" not in r})
    return {
        "generated_at_riyadh": datetime.now(RIYADH).isoformat(timespec="seconds"),
        "root": root, "py_files_scanned": len(rel_files),
        "canonical_modules": len(modules),
        "unclassified": unclassified, "no_paired_test": no_test,
        "loads_program_violations": violations,
        "missing_refs": missing_refs,
        "modules": modules, "risks": risks,
        "limits": ["الاقتران مقاس من أسماء ملفات حرفية في المصدر؛ "
                   "تحميل ديناميكي محسوب الاسم قد لا يظهر",
                   "اختبار مقترن = يذكر اسم الوحدة؛ لا يثبت تغطية كاملة",
                   "المذكرة تصف البنية لا جودة المونتاج البصرية"],
    }


def render_memo(report):
    lines = [
        "مذكرة معمارية محدثة — برنامج مونتاج Story Nox (بند 01)",
        "=" * 60,
        f"وُلّدت من الكود الفعلي: {report['generated_at_riyadh']} بتوقيت الرياض",
        f"ملفات .py ممسوحة: {report['py_files_scanned']} | وحدات قانونية: "
        f"{report['canonical_modules']} | غير مصنفة: {len(report['unclassified'])}"
        f" | بلا اختبار مقترن: {len(report['no_paired_test'])}"
        f" | مخالفات تحميل النواة: {len(report['loads_program_violations'])}",
        "قاعدة الحدود: الاقتران اتجاه واحد — برنامج.py يحمّل الوحدات، "
        "ولا وحدة إنتاج تحمّله؛ أدوات القياس المعلنة وحدها تحمّله لقياسه.\n"
        "كل وحدة إنتاج قابلة للتبديل خلف واجهتها المعلنة.",
        "",
    ]
    by_layer = {}
    for m in report["modules"]:
        by_layer.setdefault(m["layer"], []).append(m)
    for layer in sorted(by_layer):
        lines.append(f"— طبقة {layer} —")
        for m in sorted(by_layer[layer], key=lambda x: -x["lines"]):
            lines.append(
                f"* {m['module']} ({m['lines']} سطرًا، {m['defs']} تعريفًا)"
                f"{' [يحمّلها برنامج.py]' if m['loaded_by_program'] else ''}"
                f"{' [مخالفة: تحمّل برنامج.py]' if m['loads_program_violation'] else ''}"
                f"{' [أداة قياس معلنة تحمّل برنامج.py: ' + m['loads_program_declared'] + ']' if m.get('loads_program_declared') else ''}")
            lines.append(f"  حدود: {m['boundary']} | لا تفعل: {m['never']}")
            lines.append(f"  اختبار مقترن: {', '.join(m['paired_tests']) or 'لا يوجد'}"
                         f" | قابلة تبديل: {'نعم' if m['swappable'] else 'غير مثبتة'}")
        lines.append("")
    lines.append("مخاطر معمارية وتخفيفها (توجيه 01: ثلاثة على الأقل)")
    for i, r in enumerate(report["risks"], 1):
        lines.append(f"{i}. خطر: {r['risk']}")
        lines.append(f"   تخفيف: {r['mitigation']}")
    lines += ["", "حدود هذه المذكرة:"]
    lines += [f"- {x}" for x in report["limits"]]
    if report["missing_refs"]:
        lines.append("- مراجع ملفات مذكورة غير موجودة في الشجرة: "
                     + ", ".join(report["missing_refs"]))
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="مذكرة معمارية 01 مولدة من الكود")
    ap.add_argument("--write", action="store_true",
                    help="اكتب مذكرة-معمارية-01.txt/.json بجانب الوحدة")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    report = scan()
    if a.write:
        with open(MEMO_TXT, "w", encoding="utf-8") as f:
            f.write(render_memo(report))
        with open(MEMO_JSON, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    if a.json:
        print(json.dumps({k: report[k] for k in
                          ("generated_at_riyadh", "py_files_scanned",
                           "canonical_modules", "unclassified",
                           "no_paired_test", "loads_program_violations",
                           "missing_refs")}, ensure_ascii=False, indent=1))
    else:
        print(render_memo(report))
    return 1 if report["loads_program_violations"] else 0


if __name__ == "__main__":
    sys.exit(main())
