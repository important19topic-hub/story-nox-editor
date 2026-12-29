#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
إصلاح-fp-fn.py — مرشّح إصلاح FP الشديدة (2) وFN=1 في بوابة تعميم v3.
اقتراحات فقط: auto_delete=False دائمًا، ولا يُعدَّل برنامج.py ولا
القائم/v3 من هذا الملف؛ طبقة v4 مستقلة للقياس قبل أي دمج.

== أسباب مقاسة من نتائج-بوابة-تعميم-v3.json وتقريرها (تشخيص بعدي) ==
1) FP طقس 0.5713 «كان الجو مطر والهوا قوي»/«كان الجو صحو والهوا هادي»:
   حارس الطقس القائم {مطر،ريح} لا يرى «صحو» ولا «هادي» (هاد)،
   و«ريح» مشتركة فلا انفصال فئة، ولا قطبية شدة (قوي/هادي)،
   ومكافأة بداية مشتركة +0.05 رفعت 0.5213 فوق عتبة الاقتراح 0.55.
2) FP شيء 0.9106 «لقيت مفتاحا قديما تحت السجادة»/«لقيت سكينا...»:
   «سكينا» تُجذَّر «سكي» مجهولة، وحارس الشيء يُعمى لأن «سجادة»
   عضو فئة مشترك يمنع انفصال الفئة، وعقوبة «استبدال كلمة محتوى
   واحدة» في القائم (0.85×) سقطت في v3 لأنه يعيد حساب الدرجة
   ولا يستورد إلا العقوبات الشديدة، ثم مكافآت +0.11.
   الدرس العام: الاستبدال في خانة دلالية واحدة داخل إطار شبه
   متطابق هو أخطر نمط FP، وحارس «انفصال الفئة كاملة» لا يراه
   متى شارك الطرفان عضوًا آخر من الفئة نفسها.
3) FN خطة 0.4521 «طلعت الدرج وناديت جارنا» ←اعتراض← «صعدت السلم
   وناديت جارنا فما فتح الباب»: عقوبتا تكملة (0.65×0.7) تكدّستا
   على الدليل نفسه رغم احتواء النواة كاملًا، و«فما» عُدّت مفهوم
   محتوى جديدًا، وذيل النفي القصير (نتيجة: فما فتح الباب) عومل
   كأحداث قصة جديدة، وسياق الاعتراض بين المحاولتين لم يُحتسب
   دليل إعادة مستقلًا في درجة الزوج.
4) FN زوجي 0.4121 «شفت عيون تلمع في الظلام»/«لمحت عيونا تبرق وسط
   العتمة»: «عيونا» تُجذَّر «عيو» لا «عين»، و«تلمع/تبرق» بلا
   تجذير مضارع ولا حقل لمعان، فبقي مشتركًا مفهومان فقط.

== إصلاح عام (قواعد لغوية/ثقة/امتناع، لا حفظ حالات) ==
أ) محاذاة خانات: تُحاذى سلسلتا المفاهيم بـLCS، وأي مقطعين غير
   متطابقين بين مرساتين مشتركتين نفسهما = استبدال خانة. إن كان
   الطرفان مرجعًا/صفة (شيء/شخص/مكان/طقس/شدة/جسد) أو مجهولين
   غير فعليين، فالقرار امتناع: تُسقَف الدرجة عند 0.50 (نطاق
   مراجعة) ويُرفع علم مراجعة، ولا اقتراح قص مهما تشابه الإطار.
   المبرر: استبدال مرجع واحد لا يُميَّز آليًا عن مرادف مجهول؛
   كلفة حذف معلومة قصصية أشد من كلفة مراجعة بشرية. لا مكافآت
   بداية/احتواء مع خطر خانة أو قطبية (المكافأة لا تُصلح تناقضًا).
ب) حقول قطبية/دلالية واسعة لا كلمات الحالة: حالات طقس (مطر/صحو/
   غيم/شمس/ثلج/ضباب/رعد/عاصفة...)، شدة (قوي/شديد/غزير مقابل
   هادي/خفيف/ضعيف/ساكن)، أشخاص وأماكن وأشياء وجسد موسعة،
   ومرادفات أشياء شائعة (فانوس/سراج/مصباح، مقعد/كرسي،
   حقيبة/شنطة، رسالة/خطاب...) حتى لا يعاقب الامتناعُ إعادةَ
   صياغة معلومة المرادف. انفصال قطبين في خانة = عقوبة وسقف.
ج) صرف/وظائف: ف/و+نفي أو ضمير أو كان (فما/وما/فلم/وأنا/وهو)
   كلمات وظيفية لا مفاهيم؛ ألف تنوين لا تكسر الجذر (سكينا←سكين،
   عيونا←عيون←عين) مع تمييز ضمير «نا» بعد فعل معلوم؛ مضارع
   ت/ي وأنا-أفعل (تلمع←لمع، أركض←ركض) متى وصل لصيغة معلومة؛
   حقل لمعان (لمع/برق-فعل/ومض/توهج/تلألأ/سطع) وحقول حسية
   عامة، مع «برق» اسمًا في سياق طقس يبقى طقسًا لا لمعانًا.
د) تكملة بلا تكديس أعمى: عقوبتا التكملة لا تتكدسان إلا لذيل
   أحداث إيجابية متعددة (قصة تتقدم). ذيل نتيجة قصير منفي
   (فما/فلم/ما + فعل، ≤3 مفاهيم) بعد نواة محتواة كاملة عقوبته
   خفيفة، لأنه إغلاق حدث الإعادة لا حدث جديد. والاعتراض القصير
   بين محاولتين (لا لحظة/يعني) دليل إعادة مستقل في كاشف
   التسلسل يخفّض عتبة الاقتراح لنطاق المراجعة متى احتُويت
   النواة ولا خطر خانة/قطبية شديد.
هـ) ثقة معلنة: كل قرار يحمل decision (اقتراح-قص/مراجعة-امتناع/
   مراجعة/لا-اقتراح) وأسبابًا؛ الامتناع ليس ادعاء «ليست محاولة».

== معايير مجمدة قبل نتائج أي بيانات محتجزة جديدة ==
تُقاس في اختبارات-إصلاح-fp-fn.py على أزواج/تسلسلات محتجزة جديدة
لم تُستخدم في ضبط هذا الملف، وتُحسب بصمة المعايير+البيانات قبل
التشغيل. النجاح يتطلب معًا:
  severe_fp_v4 == 0
  fn_v4 <= fn_v3            (على المحتجزة نفسها)
  fp_v4 <= fp_v3
  tp_v4 >= tp_v3
  f1_v4 >= f1_v3
  auto_delete == False في كل ناتج
إن فشل معيار لا يُفرض الإصلاح ولا يُضبط على المحتجزة نفسها؛
يُوثَّق الفشل ويحتاج مرشّح تالٍ بيانات محتجزة أخرى.
فحص تراجع على أزواج بوابة v3 نفسها تشخيصي فقط (ليست محتجزة
لهذا الإصلاح) ولا يدخل حكم النجاح.

واجهة: pair_similarity_v4(a,b) / detect_retakes_v4(sentences)
       concepts_v4(text) / CRITERIA
CLI: زوج <أ> <ب> | اختبار-ذاتي (فحوص بنيوية صغيرة لا محتجزة)
حدود: معجمي بلا تضمين؛ مرادف مرجع مجهول تمامًا سيُمتنع عنه
(مراجعة) لا يُقترح قصه، وهذا مقايضة معلنة لصالح FP الشديدة.

== جولة أولى فاشلة ومرشّح مصحح بنيويًا ==
أول محتجزة جديدة (36 زوجًا، بصمة c1bb8794...) فشلت بصدق:
v3 ‏TP15/FP6/FN3/شديدة5 ← مرشّح أول TP14/FP1/FN4/شديدة0،
فلم يُفرض. أسباب بنيوية عامة لا ضبط على حالاتها: استخراج
المفاهيم كلمة-كلمة كسر محاذاة v3 الجملية (أقدام←أمام بنزع
ألف، أخوي←صديق، نورا←خلف، الحجرة←حجر) فاخترع استبدالات
خانة وقطبيات كاذبة، وحارس مجهول-مجهول عاقب مرادفات ظرفية/
وصفية، وعقوبة «تروي التكرار» لم تُستورد لمطابقة بادئة خاطئة.
التصحيح: مفاهيم v3 الجملية أساسًا بمحاذاة كلمات محتوى موثقة،
تجاوزات v4 عند المحاذاة فقط، قطبية للمفاهيم غير المشتركة
فقط، ومجهول-مجهول خطرًا في موضع مفعول/مرجع فقط. المحتجزة
الأولى صارت بيانات تطوير؛ الحكم على محتجزة ثانية جديدة.
"""
from __future__ import annotations

import difflib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
__all__ = ["pair_similarity_v4", "detect_retakes_v4", "concepts_v4",
           "CRITERIA", "LIKELY", "REVIEW", "ABSTAIN_CAP"]

LIKELY = 0.55          # عتبة اقتراح قص (كما القائم/v3)
REVIEW = 0.42          # عتبة علم مراجعة
ABSTAIN_CAP = 0.50     # سقف الامتناع: داخل نطاق المراجعة، دون اقتراح

CRITERIA = {
    "severe_fp_v4_max": 0,
    "fn_v4_lte_fn_v3": True,
    "fp_v4_lte_fp_v3": True,
    "tp_v4_gte_tp_v3": True,
    "f1_v4_gte_f1_v3": True,
    "auto_delete_any": False,
    "heldout_must_be_new": True,
    "no_tuning_on_heldout": True,
}

_CACHE = {}


def _load(key, filename):
    if key not in _CACHE:
        path = os.path.join(HERE, filename)
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _v3():
    return _load("fp_fn_v3", "تدريب-واقعي-أصعب.py")


def _ret():
    return _v3()._retakes()


# ---------------------------------------------------------------- حقول
# مرادفات/صرف على مستوى الكلمة المطبَّعة قبل التجذير (تتفادى كسر
# الجذر: فانوس←انوس، كرسي←كرس، رسالة←رسال، عيونا←عيو).
_TOKEN_CONCEPT = {
    # لمعان وحس
    "يلمع": "لمعان", "تلمع": "لمعان", "لمع": "لمعان", "لمعان": "لمعان",
    "يبرق": "لمعان", "تبرق": "لمعان", "يومض": "لمعان", "تومض": "لمعان",
    "ومض": "لمعان", "ومضة": "لمعان", "يتوهج": "لمعان", "توهج": "لمعان",
    "يتلالا": "لمعان", "تلالا": "لمعان", "يسطع": "لمعان", "سطع": "لمعان",
    "يشع": "لمعان", "شعاع": "لمعان",
    # عين/جسد بصيغ الجمع والمثنى
    "عيون": "عين", "عيونا": "عين", "عينين": "عين", "عينيه": "عين",
    "عيني": "عين", "ايدين": "يد", "يدين": "يد", "راس": "راس",
    "راسه": "راس", "راسي": "راس", "اذن": "اذن", "اذنيه": "اذن",
    "فم": "فم", "شعر": "شعر_راس", "ظهر": "ظهر", "بطن": "بطن",
    "رجلين": "ساق", "ساق": "ساق", "اصابع": "اصبع", "اصبع": "اصبع",
    # طقس حالات
    "مطر": "مطر", "ممطر": "مطر", "تمطر": "مطر", "صحو": "صحو",
    "صافي": "صحو", "صاف": "صحو", "صافيه": "صحو", "غيم": "غيم",
    "غايم": "غيم", "مغيم": "غيم", "غيوم": "غيم", "مشمس": "شمس",
    "شمس": "شمس", "ثلج": "ثلج", "مثلج": "ثلج", "ضباب": "ضباب",
    "رعد": "رعد", "عاصفه": "عاصفه", "برق": "برق_طقس",
    # شدة قطبية
    "قوي": "شده_عاليه", "قويه": "شده_عاليه", "شديد": "شده_عاليه",
    "شديده": "شده_عاليه", "عنيف": "شده_عاليه", "غزير": "شده_عاليه",
    "غزيره": "شده_عاليه", "صاخب": "شده_عاليه",
    "هادي": "شده_منخفضه", "هاديه": "شده_منخفضه",
    "خفيف": "شده_منخفضه", "خفيفه": "شده_منخفضه",
    "ضعيف": "شده_منخفضه", "ضعيفه": "شده_منخفضه",
    "ساكن": "شده_منخفضه", "ساكنه": "شده_منخفضه",
    # أشخاص
    "جار": "جار", "جاره": "جاره", "جارنا": "جار", "عم": "عم",
    "عمي": "عم", "عمه": "عمه", "عمتي": "عمه", "خال": "خال",
    "خالي": "خال", "خاله": "خاله", "خالتي": "خاله", "ابن": "ابن",
    "ابني": "ابن", "بنت": "امراه", "بنتي": "ابنه", "ابنه": "ابنه",
    "زوج": "زوج", "زوجي": "زوج", "زوجه": "زوجه", "زوجتي": "زوجه",
    "ضيف": "ضيف", "ضيوف": "ضيف", "غريب": "غريب", "حارس": "حارس",
    "شرطي": "شرطي", "دكتور": "طبيب", "طبيب": "طبيب",
    # أماكن
    "سطح": "سطح", "حوش": "فناء", "فناء": "فناء", "سوق": "سوق",
    "مسجد": "مسجد", "جامع": "مسجد", "جبل": "جبل", "بحر": "بحر",
    "نهر": "نهر", "مقبره": "مقبره", "مخزن": "مخزن", "علبه": "علبه",
    # أشياء ومرادفاتها المعلومة
    "سكين": "سكين", "سكينا": "سكين", "مسدس": "مسدس", "بندقيه": "بندقيه",
    "عصا": "عصا", "عصايه": "عصا", "حبل": "حبل", "سلسله": "سلسله",
    "رساله": "رساله", "خطاب": "رساله", "ورقه": "ورقه", "كتاب": "كتاب",
    "دفتر": "دفتر", "خاتم": "خاتم", "سوار": "سوار", "قلاده": "قلاده",
    "مسبحه": "مسبحه", "فانوس": "نور", "سراج": "نور", "مصباح": "نور",
    "كشاف": "نور", "مقعد": "كرسي", "كرسي": "كرسي", "طاوله": "طاوله",
    "ميز": "طاوله", "سرير": "سرير", "فراش": "سرير", "خزانه": "خزانه",
    "دولاب": "خزانه", "حقيبه": "حقيبه", "شنطه": "حقيبه",
    "محفظه": "محفظه", "ساعه": "ساعه", "نظاره": "نظاره",
    "حذاء": "حذاء", "جزمه": "حذاء", "ثوب": "ثوب", "عبايه": "عبايه",
    "مفتاح": "مفتاح", "مفتاحا": "مفتاح", "صندوق": "صندوق",
    "هاتف": "هاتف", "جوال": "هاتف", "تلفون": "هاتف",
    "صوره": "صوره", "اطار": "اطار", "سجاده": "سجاده",
    "سياره": "سياره", "عربيه": "سياره", "باب": "باب",
    "نافذه": "نافذه", "شباك": "نافذه", "مراه": "مراه",
    "مرايه": "مراه", "حجر": "حجر", "مقبض": "مقبض",
    "كنبه": "اريك", "اريكه": "اريك",
    # أفعال مضارع/أنا-أفعل شائعة بصيغها
    "اركض": "هرب", "اجري": "هرب", "اهرب": "هرب", "اصرخ": "صراخ",
    "اشوف": "رؤيه", "اسمع": "سمع", "انادي": "نداء", "افتح": "فتح",
    "اقفل": "مقفل", "يزحف": "زحف", "زحف": "زحف", "يحبو": "زحف",
    "يرتعش": "حركه", "يرتجف": "حركه", "يهتز": "حركه",
    "يهمس": "همس", "يوشوش": "همس", "يضحك": "ضحك", "يبكي": "بكاء",
    "وميض": "لمعان", "وميضا": "لمعان", "بريق": "لمعان",
    "بريقا": "لمعان", "ظرف": "ظرف", "ظرفا": "ظرف", "علبه": "علبه",
    "مكسور": "كسر", "مكسوره": "كسر", "محطم": "كسر", "محطمه": "كسر",
    "سليم": "سليم", "سليمه": "سليم", "فوجدت": "وجد", "وجدت": "وجد",
    "فوجدتها": "وجد", "وجدتها": "وجد", "وصلني": "سمع",
    "وصلتني": "سمع", "بدري": "مبكر", "مبكرا": "مبكر",
    "مبكر": "مبكر", "قمر": "قمر", "ستاره": "ستاره",
    "وساده": "وساده", "بوابه": "باب", "جاوب": "اجابه",
    "يجب": "اجابه", "صياح": "صراخ", "صياحا": "صراخ",
    "يختفي": "اختفاء", "اختفي": "اختفاء", "اختفى": "اختفاء",
    "يظهر": "ظهور", "ظهر": "ظهور",
}
# فئات مرجع/صفة: استبدال داخلها في خانة واحدة خطر شديد
_CATEGORIES = {
    "شيء": {"سكين", "مسدس", "بندقيه", "عصا", "حبل", "سلسله", "رساله",
            "ورقه", "كتاب", "دفتر", "خاتم", "سوار", "قلاده", "مسبحه",
            "نور", "كرسي", "طاوله", "سرير", "خزانه", "حقيبه", "محفظه",
            "ساعه", "نظاره", "حذاء", "ثوب", "عبايه", "مفتاح", "صندوق",
            "هاتف", "صوره", "اطار", "سجاده", "سياره", "باب", "نافذه",
            "مراه", "حجر", "مقبض", "اريك", "ظرف", "علبه", "قمر",
            "ستاره", "وساده"},
    "شخص": {"رجل", "امراه", "طفل", "ام", "اب", "اخ", "اخت", "جد",
            "جده", "صديق", "جار", "جاره", "عم", "عمه", "خال", "خاله",
            "ابن", "ابنه", "زوج", "زوجه", "ضيف", "غريب", "حارس",
            "شرطي", "طبيب"},
    "مكان": {"بيت", "غرفه", "مطبخ", "حمام", "مجلس", "سطح", "قبو",
            "ممر", "مدرسه", "مستشفي", "مزرعه", "خيمه", "فناء", "مدخل",
            "محطه", "قريه", "بير", "سوق", "مسجد", "جبل", "بحر", "نهر",
            "مقبره", "مخزن", "طريق", "صحراء", "وادي"},
    "طقس": {"مطر", "صحو", "غيم", "شمس", "ثلج", "ضباب", "رعد",
            "عاصفه", "برق_طقس", "ريح"},
    "شدة": {"شده_عاليه", "شده_منخفضه", "قوه", "ضعف"},
    "جسد": {"عين", "يد", "وجه", "قلب", "راس", "اذن", "فم", "شعر_راس",
            "ظهر", "بطن", "ساق", "اصبع", "عنق"},
}
_CONCEPT_CATEGORY = {}
for _cat, _members in _CATEGORIES.items():
    for _m in _members:
        _CONCEPT_CATEGORY.setdefault(_m, _cat)
_POLARITY_PAIRS = [("شده_عاليه", "شده_منخفضه"), ("قوه", "ضعف"),
                   ("شغل", "اطفاء"), ("حراره", "برد"), ("نور", "ظلام"),
                   ("فتح", "مقفل"), ("ضحك", "بكاء"), ("دخول", "خروج"),
                   ("نوم", "استيقاظ"), ("صمت", "صراخ"), ("رجوع", "ذهاب"),
                   ("خوف", "امان"), ("جديد", "قديم"), ("قبل", "بعد"),
                   ("كبير", "صغير"), ("طول", "قصر"), ("قرب", "بعد"),
                   ("سرعه", "بطء"), ("علو", "خافت"), ("خلف", "امام"),
                   ("فوق", "تحت"), ("يمين", "يسار"), ("شمال", "جنوب"),
                   ("شرق", "غرب"), ("موت", "حياه"), ("اختفاء", "ظهور")]
_FUNCTION_BASE = {"ما", "لا", "لم", "لن", "مو", "مش", "انا", "انت",
                  "انتي", "هو", "هي", "هم", "هن", "احنا", "نحن",
                  "كان", "كانت", "يكون", "صار", "هل", "في", "من",
                  "الى", "علي", "عن", "مع", "بين", "ثم", "او", "لكن",
                  "بس", "يعني", "طيب", "اللي", "الذي", "التي", "هذا",
                  "هذه", "ذلك", "تلك", "كل", "اي", "قد", "لقد"}
_NEG_HEADS = {"ما", "لا", "لم", "لن", "مو", "مش", "فما", "وما",
              "فلم", "ولم", "فلن", "ولن", "فلا", "ولا", "فمو", "ومو"}


def _is_function(tok: str) -> bool:
    """و/ف ملتصقة بكلمة وظيفية (فما/وأنا/وهو/وكان) تبقى وظيفية."""
    if tok in _FUNCTION_BASE or tok in _NEG_HEADS:
        return True
    if len(tok) > 1 and tok[0] in "وف" and tok[1:] in _FUNCTION_BASE:
        return True
    return False


def _known_concepts():
    ret = _ret()
    known = {name for name, _ in ret.CONCEPT_GROUPS}
    known |= set(_TOKEN_CONCEPT.values())
    known |= set(_CONCEPT_CATEGORY)
    known |= set(_v3()._EXTRA_CONCEPT.values())
    known |= set(getattr(ret, "ACTION_CONCEPTS", set()))
    return known


_CONCEPT_FIX = {  # مفاهيم مكسورة التجذير في القائم/v3
    "هاد": "شده_منخفضه", "سكي": "سكين", "عيو": "عين",
    "انوس": "نور", "كرس": "كرسي", "رسال": "رساله",
    "مكسور": "كسر", "محطم": "كسر", "قوه": "شده_عاليه",
    "ضعف": "شده_منخفضه", "خفيف": "شده_منخفضه",
}


def concepts_v4(text):
    """مفاهيم v4 فوق مفاهيم v3 الجملية بمحاذاة موثقة.

    الأساس concepts_v3 للنص كاملًا (محاذاتها بكلمات المحتوى
    واحد-لواحد)؛ تجاوزات v4 تُطبق على الكلمة المحاذية فقط،
    والوظائف الملتصقة تُحذف. إن اختلت المحاذاة يُرجع لمفاهيم
    v3 مع إصلاح مفاهيم مكسورة فقط — لا استخراج كلمة-كلمة
    يكسر سياق الجملة (أقدام/أخوي/نورا/الحجرة).
    """
    ret, v3 = _ret(), _v3()
    toks = ret.tokens(text)
    content = [t for t in toks if t not in ret.STOP and len(t) > 1]
    cons = v3.concepts_v3(text)
    weather_ctx = any(t in ("مطر", "رعد", "غيم", "غيوم", "عاصفه",
                            "ممطر") for t in toks)
    if len(content) != len(cons):
        return [_CONCEPT_FIX.get(c, c) for c in cons
                if not _is_function(c)]
    out = []
    for tok, con in zip(content, cons):
        if _is_function(tok):
            continue
        if tok in ("برق", "البرق") and not weather_ctx:
            out.append("لمعان")
            continue
        if tok in _TOKEN_CONCEPT:
            out.append(_TOKEN_CONCEPT[tok])
            continue
        base = tok[2:] if tok.startswith("ال") and len(tok) > 3 else tok
        if base in _TOKEN_CONCEPT:
            out.append(_TOKEN_CONCEPT[base])
            continue
        # ألف تنوين تصل لصيغة معلومة: خاتما/سكينا/نورا/همسا
        if tok.endswith("ا") and len(tok) >= 4:
            cand = tok[:-1]
            verb_na = tok.endswith("نا") and (
                ret.stem(tok[:-2]) in ret.CONCEPT
                or tok[:-2] in _TOKEN_CONCEPT)
            if not verb_na and cand in _TOKEN_CONCEPT:
                out.append(_TOKEN_CONCEPT[cand])
                continue
            if not verb_na and tok.endswith("نا") and len(cand) >= 3:
                out.append(_TOKEN_CONCEPT.get(cand, cand))
                continue
        out.append(_CONCEPT_FIX.get(con, con))
    return out


def _align_slots(la, lb):
    """محاذاة LCS: مقاطع غير متطابقة بين مرساتين مشتركتين = خانات.

    يرجع (shared_count, slots) حيث slot = (tuple_a, tuple_b, pos)
    وpos عدد المراسي قبل الخانة. ذيل/مقدمة بلا مرساة لاحقة/سابقة
    خانة أيضًا (pos=0 أو pos=shared) لكن يميّزها المستدعي.
    """
    n, m = len(la), len(lb)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            dp[i][j] = (dp[i + 1][j + 1] + 1 if la[i] == lb[j]
                        else max(dp[i + 1][j], dp[i][j + 1]))
    slots, seg_a, seg_b, shared = [], [], [], 0
    i = j = 0
    while i < n and j < m:
        if la[i] == lb[j]:
            if seg_a or seg_b:
                slots.append((tuple(seg_a), tuple(seg_b), shared))
                seg_a, seg_b = [], []
            shared += 1
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            seg_a.append(la[i])
            i += 1
        else:
            seg_b.append(lb[j])
            j += 1
    seg_a.extend(la[i:])
    seg_b.extend(lb[j:])
    if seg_a or seg_b:
        slots.append((tuple(seg_a), tuple(seg_b), shared))
    return shared, slots


def _slot_risks(la, lb):
    """خانات استبدال مرجع/صفة/مجهول داخل إطار مشترك.

    خطر فقط لخانة داخلية أو مبتدئة/منتهية بطرفين غير فارغين
    ومتقاربي الحجم (استبدال لا إضافة)، وإطار مشترك ≥2 مرساة.
    فعل معلوم مقابل فعل معلوم ليس خطر مرجع (تحرسه القطبية/الفئات
    القائمة)؛ مجهول غير فعلي مقابل مرجع/مجهول خطر امتناع.
    """
    ret = _ret()
    known = _known_concepts()
    actions = set(getattr(ret, "ACTION_CONCEPTS", set())) | {
        "لمعان", "زحف", "اختفاء", "ظهور", "صعود", "وصول", "شغل",
        "بحث", "استيقاظ", "نوم"}
    shared, slots = _align_slots(la, lb)
    risks = []
    if shared < 2:
        return risks, shared, slots
    shared_list = []
    # مراسي مشتركة بترتيبها لمعرفة موضع الخانة (مفعول/ظرف/صفة)
    _n, _slots_tmp = _align_slots(la, lb)
    # إعادة اشتقاق المراسي من LCS عبر difflib للمقاطع المتطابقة
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, la, lb).get_opcodes():
        if tag == "equal":
            shared_list.extend(la[i1:i2])
    object_prev = {"وجد", "امساك", "رؤيه", "فتح", "حمل", "ترك"}
    object_next = {"تحت", "فوق", "قرب", "خلف", "امام", "وسط"}
    for seg_a, seg_b, pos in slots:
        if not seg_a or not seg_b:
            continue                      # إضافة/حذف لا استبدال
        if abs(len(seg_a) - len(seg_b)) > 1 or max(len(seg_a),
                                                   len(seg_b)) > 2:
            continue
        prev_c = shared_list[pos - 1] if 0 < pos <= len(shared_list) \
            else None
        next_c = shared_list[pos] if pos < len(shared_list) else None
        object_position = prev_c in object_prev \
            or next_c in object_next
        for x, y in zip(seg_a, seg_b):
            cx, cy = _CONCEPT_CATEGORY.get(x), _CONCEPT_CATEGORY.get(y)
            if cx and cy:
                risks.append(
                    f"استبدال خانة {cx}/{cy}: {x} مقابل {y}")
            elif x not in actions and y not in actions and (
                    cx or cy or (x not in known and y not in known
                                 and object_position)):
                risks.append(
                    f"استبدال خانة مرجع محتمل (مجهول): {x} مقابل {y}")
    return risks, shared, slots


def _polarity_diffs(ca, cb):
    """قطبان متقابلان في الجزء غير المشترك فقط.

    بنية مشتركة (نور يتوهج في الظلام في الجملتين) ليست تناقضًا،
    وحذف تفصيلة قطبية ليس استبدالًا بضدها؛ الخطر حين يظهر قطب
    في طرف وضده في الطرف الآخر وكلاهما غير مشترك.
    """
    out = []
    diff_a, diff_b = ca - cb, cb - ca
    for x, y in _POLARITY_PAIRS:
        if (x in diff_a and y in diff_b) or \
                (y in diff_a and x in diff_b):
            out.append(f"تضاد قطبية: {x} مقابل {y}")
    wa = diff_a & _CATEGORIES["طقس"]
    wb = diff_b & _CATEGORIES["طقس"]
    if wa and wb:
        out.append(f"اختلاف طقس: {sorted(wa)} مقابل {sorted(wb)}")
    return out


def _tail_kind(text_a, text_b, la, lb, slots, shared):
    """تصنيف ذيل الثانية بعد نواة الأولى: نتيجة منفية/أحداث/تفصيلة."""
    ret = _ret()
    tail = []
    for seg_a, seg_b, pos in slots:
        if pos == shared and seg_b and not seg_a:
            tail = list(seg_b)
    if not tail:
        return "لا-ذيل", tail
    toks_b = ret.tokens(text_b)
    # نفي في النصف الأخير من الثانية يرأس ذيل النتيجة عادة
    neg_tail = any(t in _NEG_HEADS for t in toks_b[len(toks_b) // 2:])
    actions = set(getattr(ret, "ACTION_CONCEPTS", set()))
    n_actions = sum(1 for c in tail if c in actions)
    if neg_tail and len(tail) <= 3:
        return "نتيجة-منفية-قصيرة", tail
    if len(tail) >= 3 or n_actions >= 2:
        return "أحداث-إيجابية", tail
    return "تفصيلة-قصيرة", tail


def pair_similarity_v4(text_a, text_b):
    """تشابه v4 بامتناع عند استبدال خانة/قطبية، وبلا تكديس تكملة.

    الدرجة الأساسية بنفس أوزان القائم/v3 للمقارنة العادلة؛
    التغيير في المفاهيم والعقوبات والمكافآت المشروطة والامتناع.
    """
    ret, v3 = _ret(), _v3()
    sim2 = ret.pair_similarity(text_a, text_b)
    la, lb = concepts_v4(text_a), concepts_v4(text_b)
    ca, cb = set(la), set(lb)
    dice_con = ret._dice(ca, cb)
    contain = (len(ca & cb) / min(len(ca), len(cb))
               if ca and cb else 0.0)
    dice_tok = ret._dice(set(ret.content_stems(text_a)),
                         set(ret.content_stems(text_b)))
    na, nb = ret.normalize(text_a), ret.normalize(text_b)
    seq = difflib.SequenceMatcher(None, na, nb).ratio() if na and nb else 0.0
    lcs = ret._lcs_ratio(la, lb)
    score = (0.42 * dice_con + 0.26 * contain + 0.10 * dice_tok
             + 0.08 * seq + 0.14 * lcs)
    penalties, corrections, cues = [], [], []
    # عقوبات شديدة قائمة بعوامل v3 المعلنة نفسها
    factor = {"اختلاف أرقام": 0.5, "اختلاف زمن مذكور": 0.6,
              "اختلاف زمن داخل": 0.55, "اختلاف شخص": 0.45,
              "اختلاف مكان": 0.55, "اختلاف طقس": 0.55,
              "اختلاف شيء": 0.55, "اختلاف ضمير": 0.45,
              "سؤال مقابل": 0.65, "تروي التكرار": 0.5}
    # تكرار مروي: علامة ميتا سردية فقط (كررتها/أعدتها/مرة ثانية)،
    # لا فعل محتوى يصف الصوت (همس يردد/وشوشة تكرر اسمي = إعادة)
    meta_repeat = any(m in ret.normalize(text_b) for m in (
        "كررت", "كررها", "كررتها", "اعدت", "اعدتها", "اعيدها",
        "مره ثانيه", "مره اخري"))
    for pen in sim2.get("penalties") or []:
        for key, f in factor.items():
            if pen.startswith(key) or key in pen:
                if key == "تروي التكرار" and not meta_repeat:
                    corrections.append(
                        "فعل تكرار محتوى لا علامة ميتا: لا عقوبة تروي")
                    break
                score *= f
                penalties.append(pen)
                break
    # نفي مفهوم مشترك فقط حارس (كما v3، بمفاهيم v4)
    neg_a = v3._negated_concepts(text_a)
    neg_b = v3._negated_concepts(text_b)
    if any(p.startswith("اختلاف نفي")
           for p in sim2.get("penalties") or []):
        shared_c = ca & cb
        if (neg_a & shared_c) or (neg_b & shared_c) \
                or (neg_a and neg_b and neg_a != neg_b):
            score *= 0.45
            penalties.append("اختلاف نفي لمفهوم مشترك")
        else:
            corrections.append("نفي لمفهوم غير مشترك (إكمال): لا عقوبة")
    # قطبية/طقس بمفاهيم v4 (تشمل شدة وحالات طقس لا يراها القائم)
    polarity = _polarity_diffs(ca, cb)
    for p in polarity:
        if p not in penalties:
            penalties.append(p)
    if polarity:
        score *= 0.55
    # خانات الاستبدال: امتناع لا اقتراح
    risks, shared_n, slots = _slot_risks(la, lb)
    # تكملة: لا تكديس إلا لذيل أحداث إيجابية؛ نتيجة منفية خفيفة
    new_ratio = (len(cb - ca) / len(cb)) if cb else 0.0
    prefix = bool(la) and len(la) < len(lb) and lb[:len(la)] == la
    incomplete = bool(prefix and v3._truncated_first(text_a, text_b, ret)) \
        or bool(sim2.get("prefix_incomplete"))
    tail_kind, tail = _tail_kind(text_a, text_b, la, lb, slots, shared_n)
    core_contained = contain >= 0.75 and len(ca & cb) >= 3
    if new_ratio > 0.55 and not incomplete and len(cb) >= 4 \
            and not core_contained:
        score *= 0.8
        penalties.append("الثانية تضيف محتوى جديدًا كثيرًا")
    elif new_ratio > 0.55 and core_contained:
        corrections.append("تفصيلة زائدة في إعادة محتواة النواة: لا عقوبة")
    if prefix and not incomplete and len(cb - ca) >= 2:
        if tail_kind == "نتيجة-منفية-قصيرة" and core_contained:
            score *= 0.92
            corrections.append(
                "ذيل نتيجة منفية قصير بعد نواة محتواة: عقوبة خفيفة "
                "لا تكديس تكملة")
        elif tail_kind == "أحداث-إيجابية":
            score *= 0.65 if len(cb - ca) >= 3 else 0.78
            penalties.append("الأولى تامة والثانية تكملها بأحداث جديدة")
            if len(lb) >= 1.7 * max(len(la), 1) and contain >= 0.75 \
                    and len(la) >= 4:
                score *= 0.7
                penalties.append(
                    "الثانية أطول بكثير بأحداث جديدة (تكملة)")
        else:
            score *= 0.78
            penalties.append("الأولى تامة والثانية تضيف تفصيلة")
    elif len(lb) >= 1.7 * max(len(la), 1) and contain >= 0.75 \
            and not v3._truncated_first(text_a, text_b, ret) \
            and len(la) >= 4 and tail_kind == "أحداث-إيجابية":
        score *= 0.7
        penalties.append("الثانية أطول بكثير بأحداث جديدة (تكملة)")
    severe = bool(risks or polarity) or any(
        p.startswith(v3._SEVERE) for p in penalties)
    # مكافآت أدلة مستقلة: ممنوعة مع خطر خانة/قطبية/شديد باقٍ
    bonus = 0.0
    if not severe:
        if la and lb and la[0] == lb[0]:
            bonus += 0.05
            cues.append("بداية مفاهيم مشتركة")
            if len(la) > 1 and len(lb) > 1 and la[1] == lb[1]:
                bonus += 0.04
                cues.append("أول مفهومين مشتركان")
        if contain >= 0.6 and len(ca & cb) >= 3:
            bonus += 0.06
            cues.append("احتواء نواة قوي")
        if len(lb) > len(la) and new_ratio <= 0.6 and contain >= 0.5:
            bonus += 0.03
            cues.append("الثانية أكمل من الأولى")
        if v3._truncated_first(text_a, text_b, ret):
            bonus += 0.10
            cues.append("الأولى مقطوعة/ناقصة")
        head_b = ret.tokens(text_b)[:3]
        if any(t in v3.RESTART_MARKERS for t in head_b) \
                and contain >= 0.4:
            bonus += 0.10
            cues.append("علامة إعادة في مطلع الثانية")
    bonus = min(bonus, 0.12)
    score = min(score + bonus, 1.0)
    # سؤال مقابل خبر اختلاف فعل كلامي: امتناع ولو تطابق الإطار
    question_mismatch = any(p.startswith("سؤال مقابل")
                            for p in penalties)
    abstain = bool(risks or polarity or question_mismatch)
    if abstain:
        score = min(score, ABSTAIN_CAP)
        penalties.extend(r for r in risks if r not in penalties)
    if abstain and shared_n >= 2:
        decision = "مراجعة-امتناع"
    elif score >= LIKELY:
        decision = "اقتراح-قص"
    elif score >= REVIEW:
        decision = "مراجعة"
    else:
        decision = "لا-اقتراح"
    return {"score": round(score, 4), "score_v3":
            v3.pair_similarity_v3(text_a, text_b)["score"],
            "decision": decision, "abstain": abstain,
            "slot_risks": risks, "polarity": polarity,
            "tail_kind": tail_kind, "tail": tail,
            "concepts_a": la, "concepts_b": lb,
            "dice_concepts": round(dice_con, 4),
            "containment": round(contain, 4),
            "shared_concepts": sorted(ca & cb),
            "prefix": prefix, "prefix_incomplete": incomplete,
            "new_content_ratio": round(new_ratio, 4),
            "bonus": round(bonus, 4), "cues": cues,
            "corrections": corrections, "penalties": penalties,
            "severe_penalty": severe, "auto_delete": False,
            "needs_human_approval": True}


def detect_retakes_v4(sentences, max_gap=6.0, likely=LIKELY,
                      review=REVIEW):
    """اقتراحات قص v4: لا حذف آلي، تُبقى الأخيرة، امتناع عند غموض.

    فوق v3: درجة/امتناع v4، والاعتراض القصير بين محاولتين دليل
    إعادة مستقل يسمح بالاقتراح من نطاق المراجعة متى احتُويت النواة
    (احتواء ≥0.6 ومشترك ≥3) ولا امتناع شديد. خانات الاستبدال
    تذهب لعلم مراجعة حتى لو انخفضت الدرجة عن عتبة المراجعة،
    متى كان الإطار مشتركًا (تشابه خادع يستحق عينًا بشرية).
    """
    ret, v3 = _ret(), _v3()
    sents = ret._clean_sentences(sentences)
    proposals, flags, proposed = [], [], set()

    def entry(i, j, sim, gap, kind, conf, reason):
        a, b = sents[i], sents[j]
        return {"first_index": i, "second_index": j, "type": kind,
                "action": "propose_cut",
                "cut": {"start": round(a["start"], 3),
                        "end": round(a["end"], 3)},
                "first": {"start": round(a["start"], 3),
                          "end": round(a["end"], 3), "text": a["text"]},
                "second": {"start": round(b["start"], 3),
                           "end": round(b["end"], 3), "text": b["text"]},
                "gap_seconds": round(gap, 3), "similarity": sim,
                "confidence": round(conf, 3), "reason": reason,
                "keep": "الأخيرة", "auto_delete": False,
                "needs_human_approval": True}

    pairs = [(i, i + 1) for i in range(len(sents) - 1)]
    pairs += [(i, i + 2) for i in range(len(sents) - 2)
              if v3._is_interjection(sents[i + 1]["text"], ret)]
    for i, j in sorted(pairs):
        if i in proposed:
            continue
        a, b = sents[i], sents[j]
        if len(ret.content_stems(a["text"])) < 2:
            continue
        gap = b["start"] - a["end"]
        if gap > max_gap:
            continue
        sim = pair_similarity_v4(a["text"], b["text"])
        skip = j - i - 1
        interjection_evidence = bool(
            skip and not sim["abstain"]
            and sim["containment"] >= 0.6
            and len(sim["shared_concepts"]) >= 3
            and sim["score"] >= review)
        if not sim["abstain"] and (sim["score"] >= likely
                                   or interjection_evidence or (
                sim["prefix_incomplete"] and sim["score"] >= review)):
            conf = min(0.97, 0.55 + 0.45 * sim["score"]
                       - 0.02 * max(0.0, gap - 1.0) - 0.03 * skip)
            if sim["prefix_incomplete"]:
                conf = max(conf, 0.85)
            if interjection_evidence and sim["score"] < likely:
                conf = max(conf, 0.7)
            kind = ("محاولة ناقصة" if sim["prefix_incomplete"]
                    else "محاولة معادة باعتراض" if skip
                    else "محاولة معادة")
            proposals.append(entry(
                i, j, sim, gap, kind, conf,
                "نفس المعنى في محاولة تالية قريبة؛ تُبقى الأخيرة"
                + ("؛ اعتراض قصير بينهما دليل إعادة مستقل"
                   if skip else "")))
            proposed.add(i)
        elif j == i + 1 and (sim["score"] >= review
                             or sim["decision"] == "مراجعة-امتناع"):
            e = entry(i, j, sim, gap,
                      "امتناع: استبدال خانة/قطبية"
                      if sim["abstain"] else "تشابه يستحق مراجعة",
                      sim["score"],
                      "إطار متشابه لكن مرجعًا/قطبًا مختلفًا؛ "
                      "لا اقتراح قص دون حسم بشري"
                      if sim["abstain"]
                      else "تشابه متوسط؛ قد تكون تكملة")
            e["action"] = "review"
            e.pop("cut", None)
            flags.append(e)
    # إعادة داخل الجملة من القائم كما v3 (نوع لا يغطيه الزوجي)
    try:
        old = ret.detect_retakes(sents, max_gap=max_gap)
        old_props = old[0] if isinstance(old, tuple) \
            else old.get("proposals", [])
        for p in old_props:
            if p.get("first_index") == p.get("second_index") \
                    and p.get("action") == "propose_cut":
                p = dict(p)
                p["auto_delete"] = False
                p["needs_human_approval"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "needs_human_approval": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري؛ الامتناع عند استبدال خانة/قطبية"}


def _self_test():
    """فحوص بنيوية على حالات البوابة المعلنة (تشخيص لا محتجزة)."""
    checks = []
    fp_weather = pair_similarity_v4("كان الجو مطر والهوا قوي",
                                    "كان الجو صحو والهوا هادي")
    checks.append(("fp_weather_abstain",
                   fp_weather["score"] < LIKELY
                   and fp_weather["abstain"], fp_weather))
    fp_object = pair_similarity_v4("لقيت مفتاحا قديما تحت السجادة",
                                   "لقيت سكينا قديمة تحت السجادة")
    checks.append(("fp_object_abstain",
                   fp_object["score"] < LIKELY
                   and fp_object["abstain"], fp_object))
    fn_pair = pair_similarity_v4("شفت عيون تلمع في الظلام",
                                 "لمحت عيونا تبرق وسط العتمة")
    checks.append(("fn_pair_propose", fn_pair["score"] >= LIKELY,
                   fn_pair))
    fn_plan = pair_similarity_v4(
        "طلعت الدرج وناديت جارنا",
        "صعدت السلم وناديت جارنا فما فتح الباب")
    checks.append(("fn_plan_propose", fn_plan["score"] >= LIKELY,
                   fn_plan))
    cont = pair_similarity_v4(
        "فتحت باب الحوش وطلعت",
        "فتحت باب الحوش وطلعت أركض صوب الشارع وأنا أصرخ")
    checks.append(("continuation_no_propose", cont["score"] < LIKELY,
                   cont))
    return {"passed": all(c[1] for c in checks),
            "checks": [{"name": n, "ok": bool(ok),
                        "score": d["score"], "decision": d["decision"]}
                       for n, ok, d in checks],
            "auto_delete": False}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["زوج"] and len(argv) == 3:
        print(json.dumps(pair_similarity_v4(argv[1], argv[2]),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[:1] == ["اختبار-ذاتي"]:
        out = _self_test()
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0 if out["passed"] else 1
    print("استخدام: زوج <أ> <ب> | اختبار-ذاتي")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
