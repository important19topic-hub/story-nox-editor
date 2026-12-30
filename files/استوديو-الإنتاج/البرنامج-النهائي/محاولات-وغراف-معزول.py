#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
كاشف محاولات معادة بالفهم + رندر غراف/موشن كطبقة معزولة — عامل ج
====================================================================
محلي مجاني، بعيد عن متصفح المستخدم، بلا ثري دي/نشر/مدفوع/B-roll.

(1) كشف المحاولة المعادة من نص التفريغ لا من طاقة الصوت:
    تطبيع عربي + تجذير خفيف + حقول مرادفات/مفاهيم (لهجة + فصحى) +
    تشابه كلمات ومفاهيم واحتواء وتسلسل، مع عقوبات صريحة عند اختلاف
    النفي أو الأرقام أو الزمن أو السؤال أو الشخص أو المكان أو الاتجاه
    أو التضاد، وعند التكرار المروي قصدًا («وكررتها عليه…») — لأن
    «فتحت الباب» و«ما فتحت الباب» متشابهتان حرفيًا ومختلفتان معنى.
    قيس التعميم على مجموعة محتجزة جديدة (جولة-غراف-كليب-ومحاذاة/ج)
    قبل الضبط وبعده بمبادئ عامة فقط، بلا حفظ جمل الاختبار في القواعد.
    الناتج اقتراح قص فقط:
    auto_delete=False دائمًا، تُبقى المحاولة الأخيرة، والاعتماد بشري.
    لا نموذج تضمين (embedding) هنا: لا نموذج محلي موثق على الجهاز،
    فالفهم معجمي/مفاهيمي قابل للفحص والتوسيع، وحدّه معلن.

(2) طبقة غراف معزولة بألفا (qtrle .mov):
    عنصر موشن (كرة متوهجة + أثر) تحركه منحنيات x/y/scale/opacity
    ولوحة منحنيات كي فريم بمؤشر زمني ونقاط كي فريم — كلٌّ قابل
    للإطفاء وحده، والطبقة كلها قابلة للإطفاء عند التركيب (إطفاء =
    نسخة مطابقة بايتًا للأصل). تُركَّب فوق الفيديو بـoverlay فلا
    تتحرك الكابشن/البطاقة معها (عزل طبقة حقيقي، عكس رندر نافذة
    النهائي المركّب في رندر-غراف-وسرعة.py). منحنى speed يُرسم في
    اللوحة فقط؛ إعادة توقيت السرعة تبقى في وحدة رندر الغراف.

CLI (مباشرة أو عبر برنامج.py: «محاولات» و«غراف-معزول»):
  محاولات تفريغ.json [--out اقتراحات.json]
  طبقة منحنيات.json ناتج.mov [--duration 4 --width 540 --height 960]
  تركيب أساس.mp4 طبقة.mov ناتج.mp4 [--off]
  عينة مجلد-المخرجات      (عينة إثبات كاملة + قياسات عزل)
  اختبار                  (اختبار ذاتي بأرقام)
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

def _load_q24(name, filename):
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(name, os.path.join(HERE, filename))
    _mod = _ilu.module_from_spec(_spec)
    import sys as _sys
    _sys.modules[name] = _mod
    _spec.loader.exec_module(_mod)
    return _mod


_design_q2 = _load_q24("design_tokens_q2", "توكنات-تصميم-Q2.py")
TOKENS = _design_q2.load_design_tokens()
_motion_q4 = _load_q24("motion_config_q4", "إعدادات-موشن-Q4.py")
MOTION_CONFIG = _motion_q4.load_motion_config()
VERSION = "retakes-graph-layer/2"

# ============================================================ (1) المحاولات
_DIACRITICS = re.compile(r"[ً-ٰٟـ]")
_PUNCT = re.compile(r"[^\w\s؟?]", re.UNICODE)

STOP = {"في", "من", "الى", "إلى", "على", "عن", "ان", "أن", "إن", "هو",
        "هي", "انا", "أنا", "احنا", "نحن", "كان", "كانت", "يكون", "صار",
        "لما", "ثم", "او", "أو", "لكن", "بس", "يعني", "طيب", "اه",
        "امم", "همم", "كذا", "كده", "هذا", "هذه", "ذا", "دي", "اللي",
        "الي", "الذي", "التي", "مع", "بين", "كل", "اي", "أي", "شي",
        "شيء", "قد", "لقد", "و", "ف", "ب", "ل", "ك", "ما", "لا", "لم",
        "وما", "فيه", "فيها", "عليه", "عليها", "منه", "منها", "له",
        "لها", "به", "بها", "علي", "حتي", "يوم", "يومها", "وقتها", "ساعتها",
        "لن", "مو", "مش", "ليس", "ليست", "هو", "هي", "هم", "انت", "أنت",
        "ذاك", "هناك", "هنا", "جدا", "جدًا", "كثير", "مره", "مرة",
        # روابط/أفعال مساعدة/إشارات لا تحمل حدثًا: حشوها المشترك كان
        # يرفع تشابه جمل مختلفة المعنى (عشان/لين/نحو/جنب/إلا/مرات…)
        "يكن", "تلك", "ذيك", "ذلك", "عشان", "لين", "نحو", "جنب", "الا",
        "إلا", "كنت", "كانوا", "مرات", "كله", "كلها", "استمر", "استمرت",
        "تجاه", "باتجاه", "ايضا", "أيضا", "دون", "بدون", "بلا", "مرتين"}
# ملحوظة: «عند» ليست وقفًا: تُطوى لمفهوم قرب (عند الباب ≈ قرب الباب)
NEGATION = {"لا", "ما", "لم", "لن", "مو", "مش", "مب", "ليس", "ليست",
            "ابدا", "أبدا", "ابدًا", "ولا",
            "بدون", "دون", "بلا",   # نفي مرافقة/وجود: رجع بدون أخوه
            "وما", "ولم", "ولن", "ومو", "ومش", "فلم", "فلن", "فما"}
NUMBERS = {"واحد": 1, "وحده": 1, "اثنين": 2, "اثنان": 2, "ثلاثه": 3,
           "ثلاثة": 3, "اربعه": 4, "أربعة": 4, "خمسه": 5, "خمسة": 5,
           "سته": 6, "ستة": 6, "سبعه": 7, "سبعة": 7, "ثمانيه": 8,
           "تسعه": 9, "تسعة": 9, "عشره": 10, "عشرة": 10, "مئه": 100,
           "مية": 100, "الف": 1000, "ألف": 1000, "اول": 1, "أول": 1,
           "ثاني": 2, "ثالث": 3, "رابع": 4, "خامس": 5,
           "ثنتين": 2, "ثنين": 2, "تنين": 2, "ثلاث": 3, "اربع": 4,
           "خمس": 5, "ست": 6, "سبع": 7, "ثمان": 8, "تسع": 9, "عشر": 10,
           # مثنى/ترتيبي بعد التجذير (الثاني←ثان، مرتين، ساعتين…)
           "ثان": 2, "مرتين": 2, "ساعتين": 2, "يومين": 2, "ليلتين": 2,
           "دقيقتين": 2, "سنتين": 2, "شهرين": 2, "شخصين": 2}
TIME_WORDS = {"امس", "أمس", "اليوم", "غدا", "غدًا", "بكره", "بكرة",
              "الحين", "الآن", "الان", "قبل", "بعد", "بعدين", "امبارح"}
# فئات زمن: اختلاف داخل الفئة الواحدة (جمعة/سبت، شتاء/صيف) حدثان
# مختلفان، مع طيّ المرادفات (مغرب≈غروب) لقيمة قانونية واحدة.
TIME_GROUPS = [
    {"الجمعه": "الجمعه", "السبت": "السبت", "الاحد": "الاحد",
     "الاثنين": "الاثنين", "الثلاثاء": "الثلاثاء", "الاربعاء": "الاربعاء",
     "الخميس": "الخميس"},
    {"الشتاء": "شتاء", "شتاء": "شتاء", "الصيف": "صيف", "صيف": "صيف",
     "الربيع": "ربيع", "ربيع": "ربيع", "الخريف": "خريف", "خريف": "خريف"},
    {"الفجر": "فجر", "فجر": "فجر", "الصبح": "صبح", "صبح": "صبح",
     "الظهر": "ظهر", "ظهر": "ظهر", "العصر": "عصر", "عصر": "عصر",
     "المغرب": "مغرب", "مغرب": "مغرب", "الغروب": "مغرب", "غروب": "مغرب",
     "العشاء": "عشاء", "عشاء": "عشاء", "الشروق": "شروق", "شروق": "شروق"},
]
QUESTION_WORDS = {"هل", "مين", "منو", "وين", "فين", "ليش", "ليه", "كيف",
                  "متى", "كم", "شنو", "ايش", "إيش"}

# حقول مفاهيم: مرادفات لهجة/فصحى تُطوى لمفهوم واحد قبل المقارنة.
# المفاتيح بصيغة ما بعد التجذير الخفيف أدناه.
CONCEPT_GROUPS = [
    ("فتح", ["فتح", "انفتح", "شرع", "مفتوح"]),
    ("باب", ["باب", "بواب", "بوابه"]),
    ("سمع", ["سمع", "اسمع", "وصل"]),  # وصلني صوت ≈ سمعت
    ("صوت", ["صوت", "اصوات", "حس"]),
    ("نداء", ["ناد", "نادي", "مناد", "ينادي"]),
    ("رؤيه", ["شاف", "شف", "راي", "ابصر", "لمح", "شاهد", "شوف", "يرا"]),
    ("رجوع", ["رجع", "عاد", "رد"]),
    ("ذهاب", ["راح", "ذهب", "مشي", "توجه", "غادر", "رحت"]),
    ("وقف", ["وقف", "توقف", "ثبت", "جمد", "واقف", "ثابت", "مثبت", "عطل"]),
    ("خوف", ["خاف", "خف", "ارتعب", "رتعب", "فزع", "رعب", "خوف", "مرعوب"]),
    ("ظلام", ["ظلام", "عتم", "ظلم", "سواد", "مظلم"]),
    ("بيت", ["بيت", "منزل", "دار", "بيوت"]),
    ("غرفه", ["غرف", "حجر"]),
    ("سلم", ["سلم", "درج"]),
    ("نور", ["نور", "ضوء", "اضاء", "لمب", "انار", "كشاف", "مصباح"]),
    ("صمت", ["سكت", "صمت", "سكوت", "هدوء", "هدا", "ساكت", "صامت"]),
    ("قلب", ["قلب", "صدر"]),
    ("يد", ["يد", "ايد", "كف"]),
    ("وجه", ["وجه", "وش"]),
    ("عين", ["عين", "عيون"]),
    ("رجل", ["رجل", "رجال", "شخص", "زلم"]),
    ("امراه", ["امراه", "حرم", "ست", "بنت", "فتاه"]),
    ("طفل", ["طفل", "ولد", "صبي", "عيال"]),
    ("ليل", ["ليل", "ليله", "ليالي"]),
    ("فجاه", ["فجاه", "بغت", "فجأه", "فجا"]),
    ("قرب", ["قرب", "اقترب", "قترب", "دنا", "قريب", "عند"]),
    ("بعد", ["ابتعد", "بتعد", "بعيد", "بعد"]),
    ("دخول", ["دخل", "داخل", "جوه", "جوا"]),
    ("خروج", ["خرج", "طلع", "بره", "خارج"]),
    ("قول", ["قال", "قول", "تكلم", "حكي", "حكى", "نطق", "قلت", "حكت"]),
    ("اسم", ["اسم"]),
    ("كبير", ["كبير", "ضخم", "عملاق"]),
    ("صغير", ["صغير", "ضئيل"]),
    ("قديم", ["قديم", "عتيق", "مهجور"]),
    ("مقفل", ["مقفل", "مغلق", "مسكر", "قفل"]),
    ("كسر", ["كسر", "انكسر", "نكسر", "تحطم", "حطم"]),
    ("سقوط", ["وقع", "طاح", "سقط", "هوى"]),
    ("هرب", ["هرب", "ركض", "جرى", "جري", "فر"]),
    ("امساك", ["مسك", "امسك", "قبض", "شد"]),
    ("ترك", ["ترك", "خلى", "خلي"]),
    ("اطفاء", ["طفى", "انطفى", "نطفى", "نطفي", "اطفى", "انطفأ", "طفي",
               "طفا", "نطفا", "مطف", "مطفي", "اطفا", "اطف", "نطف"]),
    ("نوم", ["نام", "نوم", "رقد"]),
    ("استيقاظ", ["صحى", "صحي", "استيقظ", "ستيقظ", "قام", "فز"]),
    ("موت", ["مات", "ميت", "جث", "جثه", "قتيل"]),
    ("دم", ["دم", "دماء"]),
    ("صراخ", ["صرخ", "صراخ", "صياح", "صاح"]),
    ("بكاء", ["بكى", "بكي", "بكاء", "دموع", "تبك"]),
    ("طبخ", ["طبخ", "تطبخ"]),
    ("ضحك", ["ضحك", "ضحكه"]),
    ("همس", ["همس", "وشوش"]),
    ("قدم", ["قدم", "خطو", "خطوات", "دعس"]),
    ("طرق", ["طرق", "دق", "خبط"]),
    ("ريح", ["هوا", "هواء", "ريح", "هو"]),   # هوا←هو بعد نزع ألف التنوين
    ("مطر", ["مطر"]),
    ("سياره", ["سيار", "عربي"]),
    ("طريق", ["طريق", "شارع", "درب"]),
    ("مطبخ", ["مطبخ"]),
    ("حمام", ["حمام", "دوره"]),
    ("مجلس", ["صاله", "مجلس", "صالون"]),
    ("سطح", ["سطح", "اعل"]),   # أعلى←اعل بعد نزع ياء النسبة/المقصور
    ("قبو", ["قبو", "بدروم"]),
    ("ممر", ["ممر", "دهليز", "كوريدور"]),
    ("جدار", ["جدار", "حيط", "حايط"]),   # حائط تُطبَّع حايط
    ("نافذه", ["نافذ", "شباك", "دريش"]),
    ("مراه", ["مرا", "مراي", "مرآه"]),
    ("ظل", ["ظل", "خيال", "شبح", "طيف"]),
    ("جن", ["جني", "جن", "عفريت"]),
    ("وحيد", ["وحد", "وحيد", "لوحد", "لحال"]),
    ("صديق", ["صديق", "رفيق", "خوي", "صاحب"]),
    ("ام", ["ام"]),
    ("اب", ["ابو", "اب", "والد"]),
    # شخصيات متقاربة لفظًا مختلفة هوية: لا تُطوى لمفهوم واحد أبدًا
    ("اخ", ["اخو", "اخ"]),
    ("اخت", ["اخت"]),
    ("جد", ["جد"]),
    ("جده", ["جده", "جدت"]),
    ("بطء", ["بطء", "بطيء", "شويش", "بهدوء", "مهل", "ببط"]),
    ("سرعه", ["بسرعه", "سريع", "عجل"]),
    ("مره_ثانيه", ["ثانيه", "مجددا", "مجددًا", "اعيد", "كرر"]),
    ("نفس", ["نفس", "ذات", "عينه"]),
    ("مكان", ["مكان", "موضع", "محل"]),
    ("زمن_قصير", ["لحظ", "ثواني", "دقيق"]),
    ("نزول", ["نزل", "هبط"]),
    ("طول", ["طويل", "اطول"]),
    ("قصر", ["قصير", "اقصر"]),
    ("حركه", ["تحرك", "حرك", "اهتز", "ارتجف", "رتجف", "ترجف", "رجف"]),
    ("نفس_تنفس", ["تنفس", "انفاس", "نفس"]),
    # حقول عامة موسعة (أشياء/أماكن/أفعال قصص شائعة لهجة+فصحى)
    ("خلف", ["خلف", "ورا", "وراء"]),
    ("امام", ["امام", "قدام"]),
    ("هاتف", ["جوال", "هاتف", "تلفون", "موبايل"]),
    ("اتصال", ["اتصال", "خط"]),
    ("انقطاع", ["انقطع", "نقطع", "قطع", "فصل"]),
    ("خفيف", ["خفيف"]),
    ("خافت", ["واطي", "خافت", "منخفض"]),
    ("علو", ["عالي", "مرتفع"]),
    ("نظر", ["طالع", "نظر", "بص", "تفرج"]),
    ("اثر", ["اثر", "اثار"]),
    ("ارض", ["تراب", "رمل", "ارض"]),
    ("خيمه", ["خيم"]),
    ("احد", ["احد", "حدا"]),
    ("فناء", ["حوش", "فناء"]),
    ("قوه", ["شده", "قوه", "قوي"]),
    ("ضعف", ["ضعيف", "ضعف"]),
    ("كلب", ["كلب"]),
    ("نباح", ["نبح", "عوي", "يعو", "نباح", "عواء"]),
    ("مقبض", ["مقبض"]),
    ("صوره", ["صور"]),
    ("اطار", ["اطار"]),
    ("جلوس", ["قعد", "جلس", "قاعد", "جالس"]),
    ("انتظار", ["نتظر", "انتظر", "ستن", "استن"]),
    ("دخان", ["دخان", "حريق"]),
    ("رمش", ["رمش", "يرف", "رفرف"]),
    ("اعاده", ["كرر", "اعيد"]),
    ("جمله", ["جمل"]),
    ("قليل", ["شوي", "قليل"]),
    ("مغرب", ["مغرب", "غروب"]),
    ("فجر", ["فجر", "بزغ", "شروق"]),
    ("مدخل", ["مدخل"]),
    ("غريب", ["غريب"]),
    ("بروده", ["برد", "برود"]),
    ("عنق", ["رقب", "عنق"]),
    ("شعور", ["شعر"]),
    ("مرور", ["مرت", "سري", "يسري", "مر"]),
    ("وسط", ["نص", "وسط"]),
    ("صحراء", ["صحراء", "صحراو", "صحرا"]),
    ("سؤال_فعل", ["سال"]),
    ("اجابه", ["جاوب", "يجب", "اجب"]),
    ("كتابه", ["كتب", "خطط"]),
    ("رائحه", ["رايح"]),
    ("مفتاح", ["مفتاح"]),
    ("حجر", ["حجر"]),
    ("صندوق", ["صندوق"]),
    ("مدرسه", ["مدرس"]),
    ("مستشفي", ["مستشفي"]),
    ("محطه", ["محط"]),
    ("قريه", ["قري"]),
    ("وادي", ["وادي"]),
    ("بير", ["بير"]),
    ("سجاده", ["سجاد"]),
    ("مزرعه", ["مزرع"]),
    ("قبل", ["قبل"]),
    ("شمال", ["شمال"]),
    ("جنوب", ["جنوب"]),
    ("شرق", ["شرق"]),
    ("غرب", ["غرب"]),
    ("فوق", ["فوق"]),
    ("تحت", ["تحت"]),
    ("يمين", ["يمين"]),
    ("يسار", ["يسار"]),
    ("جديد", ["جديد"]),
    ("حياه", ["حي", "عايش", "حياه"]),
    ("وجد", ["وجد", "لقي"]),
    ("امتلاء", ["ملت", "متلا", "امتلا"]),
]
CONCEPT = {}
for _name, _forms in CONCEPT_GROUPS:
    for _f in _forms:
        CONCEPT[_f] = _name
# تجاوزات على مستوى الكلمة الخام قبل التجذير: متجانسات يكسرها التجذير
# (أقدام←قدام، ريحة←ريح، أعاد بمعنى كرّر لا رجع، حسيت بمعنى شعرت).
TOKEN_CONCEPT = {"اقدام": "قدم", "أقدام": "قدم", "ريحه": "رائحه",
                 "رائحه": "رائحه", "اعاد": "اعاده", "أعاد": "اعاده",
                 "حسيت": "شعور", "المراه": "امراه", "امراه": "امراه",
                 "المرآة": "مراه", "مرآة": "مراه", "المرأة": "امراه"}


_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize(text: str) -> str:
    t = _DIACRITICS.sub("", str(text or "")).translate(_DIGITS)
    t = (t.replace("إ", "ا").replace("أ", "ا").replace("آ", "ا")
          .replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
          .replace("ة", "ه"))
    t = _PUNCT.sub(" ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


_W_INITIAL = {"وقف", "واقف", "وجه", "واحد", "وقت", "وسط", "ورق", "ورد",
              "وصل", "وعد", "وصف", "وضع", "ولد", "وحد", "ورا", "فوق",
              "فتح", "فجاه", "فزع", "باب", "بيت", "بنت", "بعد", "بين",
              "كبير", "كسر", "كلام", "ليل", "لقي"}


def stem(word: str) -> str:
    """تجذير خفيف محافظ: سوابق/لواحق شائعة فقط وبحد أدنى للطول.

    مبدأ حاكم: متى وصلت الكلمة لصيغة معروفة في المعجم توقّف التجذير
    (نافذ/ثابت/ساكت لا تُكسر إلى افذ/ثاب/ساك). اللاحقة قبل السابقة
    (تركته←ترك لا ركت)، ونزعٌ يترك حرفين لا يُقبل إلا للواحق مفردة
    تصل لصيغة معروفة (دقي←دق)، وسابقة الألف لا تُنزع من كلمة قصيرة
    (أخوي←اخو لا خوي).
    """
    w = word
    stripped_al = False
    for _ in range(5):
        if w in CONCEPT:
            break
        if (not stripped_al and w.startswith("ال") and len(w) > 3
                and w not in ("الله", "الذي", "التي", "اللي")):
            w = w[2:]; stripped_al = True
            continue
        # واو/فاء عطف ملتصقة بفعل (ومشيت/وشفت/فرأيت): تُنزع قبل لواحق
        # الماضي كي لا تكسرها، وبنظرة أمامية فقط إن كان الباقي معروفًا
        # وليست الكلمة جذرًا يبدأ بو/ف (وراي/فتحت/واقفا)
        if (w[0] in "وف" and len(w) > 3 and not any(
                w.startswith(e) and len(w) - len(e) <= 2
                for e in _W_INITIAL) and stem(w[1:]) in CONCEPT):
            w = w[1:]
            continue
        stripped = False
        for suf in ("ها", "هم", "هن", "كم", "كن", "نا", "ني", "وا", "ون",
                    "ين", "ات", "ه", "ي", "ت", "ا"):  # ا: ألف تنوين صامتًا
            if not w.endswith(suf):
                continue
            rest = w[: -len(suf)]
            if len(rest) >= 3 or (len(rest) == 2 and rest in CONCEPT
                                  and suf in ("ه", "ي", "ت")):
                w = rest; stripped = True
                break
        if stripped:
            continue
        if (not stripped_al and w[0] in "وفبلك" and len(w) > 3 and not any(
                w.startswith(e) and len(w) - len(e) <= 2
                for e in _W_INITIAL)):
            w = w[1:]
            continue
        if w[0] in "يتن" and (len(w) > 4 or w[1:] in CONCEPT):
            w = w[1:]                        # يفتح/يهمس/يرمش ← فتح/همس/رمش
            continue
        if w[0] == "ا" and len(w) > 4:
            w = w[1:]                        # استيقظ/انتظر ← ستيقظ/نتظر
            continue
        break
    return w


def tokens(text: str) -> list:
    return normalize(text).split()


def content_stems(text: str) -> list:
    return [stem(t) for t in tokens(text) if t not in STOP and len(t) > 1]


def concepts(text: str) -> list:
    # تجاوزات خام قبل التطبيع تفصل متجانسات الهمزة (المرآة/المرأة)
    raw = [w.strip("؟?.,!،؛:") for w in str(text or "").split()]
    toks = tokens(text)
    out = []
    for i, t in enumerate(toks):
        if t in STOP or len(t) <= 1:
            continue
        raw_tok = raw[i] if i < len(raw) and len(raw) == len(toks) else ""
        out.append(TOKEN_CONCEPT.get(raw_tok) or TOKEN_CONCEPT.get(t)
                   or CONCEPT.get(stem(t), stem(t)))
    return out


def _dice(a: set, b: set) -> float:
    return 2 * len(a & b) / (len(a) + len(b)) if a and b else 0.0


def _lcs_ratio(a: list, b: list) -> float:
    if not a or not b:
        return 0.0
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if x == y else max(prev[j], cur[-1]))
        prev = cur
    return prev[-1] / max(len(a), len(b))


def _numbers(text: str) -> set:
    out = set()
    for t in tokens(text):
        if t.isdigit():
            out.add(int(t))
        elif t in NUMBERS:
            out.add(NUMBERS[t])
        elif stem(t) in NUMBERS:      # الثالث←ثالث، الثاني←ثان
            out.add(NUMBERS[stem(t)])
    return out


def pair_similarity(text_a: str, text_b: str) -> dict:
    """تشابه معنى/كلمات بين جملتين مع تفصيل كل مكوّن وعقوبة.

    لا يعرف الزمن/التجاور — قرار «محاولة معادة» في detect_retakes.
    """
    na, nb = normalize(text_a), normalize(text_b)
    sa, sb = content_stems(text_a), content_stems(text_b)
    ca, cb = concepts(text_a), concepts(text_b)
    set_a, set_b = set(sa), set(sb)
    con_a, con_b = set(ca), set(cb)
    dice_tok = _dice(set_a, set_b)
    dice_con = _dice(con_a, con_b)
    contain = (len(con_a & con_b) / min(len(con_a), len(con_b))
               if con_a and con_b else 0.0)
    seq = difflib.SequenceMatcher(None, na, nb).ratio() if na and nb else 0.0
    lcs = _lcs_ratio(ca, cb)
    prefix = bool(ca) and len(ca) < len(cb) and cb[:len(ca)] == ca
    last_stem = sa[-1] if sa else ""
    raw_a = na.split()
    # بداية ناقصة: قصيرة، أو تنتهي بفعل متعدٍّ/رابط، أو تبدأ بأداة
    # شرط/ظرف (يوم/لما/عندما…) فهي جملة تابعة تنتظر جوابها في التالية
    incomplete = bool(prefix and (
        len(ca) <= 2 or last_stem in DANGLING
        or raw_a[-1:] in (["و"], ["ثم"], ["لما"], ["في"], ["علي"],
                          ["من"], ["الي"], ["عشان"], ["حتي"])
        or raw_a[:1] and raw_a[0] in SUBORDINATORS))
    # المفاهيم/الاحتواء أثقل من حرفية الكلمات: إعادة الصياغة باللهجة
    # تغيّر الحروف وتبقي المعنى، والعقوبات أدناه تحرس الإنذار الكاذب
    score = (0.42 * dice_con + 0.26 * contain + 0.10 * dice_tok
             + 0.08 * seq + 0.14 * lcs)
    penalties = []
    ta, tb = set(tokens(text_a)), set(tokens(text_b))

    def _neg(toks):
        # «ما دريت إلا وهو…» استثناء لا نفي للحدث الرئيس
        neg = toks & NEGATION
        if "الا" in toks:
            neg = neg - {"ما"}
        return bool(neg)

    neg_a, neg_b = _neg(ta), _neg(tb)
    absence = any((x in con_a and y in con_b and neg_a)
                  or (x in con_b and y in con_a and neg_b)
                  for x, y in (("نور", "ظلام"), ("صوت", "صمت"),
                               ("فتح", "مقفل")))
    if neg_a != neg_b and not absence:
        score *= 0.45
        penalties.append("اختلاف نفي: المعنى معكوس رغم تشابه الكلمات")
    numa, numb = _numbers(text_a), _numbers(text_b)
    if numa and numb and numa != numb:
        score *= 0.5
        penalties.append(f"اختلاف أرقام {sorted(numa)} مقابل {sorted(numb)}")
    twa, twb = ta & TIME_WORDS, tb & TIME_WORDS
    if twa and twb and twa != twb:
        score *= 0.6
        penalties.append("اختلاف زمن مذكور: حدثان مختلفان غالبًا")
    for group in TIME_GROUPS:
        ga = {group[t] for t in ta if t in group}
        gb = {group[t] for t in tb if t in group}
        if ga and gb and ga != gb:
            score *= 0.55
            penalties.append("اختلاف زمن داخل فئة واحدة (يوم/فصل/وقت)")
            break
    qa = "؟" in str(text_a) or "?" in str(text_a) or bool(ta & QUESTION_WORDS)
    qb = "؟" in str(text_b) or "?" in str(text_b) or bool(tb & QUESTION_WORDS)
    if qa != qb:
        score *= 0.65
        penalties.append("سؤال مقابل خبر")
    # شخص/مكان/طقس منفصل تمامًا بين الجملتين: حدثان لا إعادة صياغة
    for cat_name, cat, factor in CATEGORIES:
        xa, xb = con_a & cat, con_b & cat
        if xa and xb and not (xa & xb):
            score *= factor
            penalties.append(f"اختلاف {cat_name}: {sorted(xa)} مقابل "
                             f"{sorted(xb)}")
    # ضمير جنس متعاكس وحده (هو/هي) يغيّر الفاعل رغم تطابق الباقي
    for masc, fem in (("هو", "هي"), ("هم", "هن"), ("انت", "انتي")):
        if ((masc in ta and fem in tb and fem not in ta and masc not in tb)
                or (fem in ta and masc in tb and masc not in ta
                    and fem not in tb)):
            score *= 0.45
            penalties.append("اختلاف ضمير الفاعل (هو/هي)")
            break
    # تكرار مروي قصدًا: الثانية تنبّه أنها إعادة («وكررتها عليه»،
    # «مرة ثانية») فهي توكيد داخل القصة لا تعثّر راوٍ
    def _repeat_marker(toks, text):
        nt = normalize(text)
        return ("كرر" in nt or "اكد" in nt or "مره ثانيه" in nt
                or "مره اخري" in nt)

    if _repeat_marker(tb, text_b) and not _repeat_marker(ta, text_a):
        score *= 0.5
        penalties.append("الثانية تروي التكرار قصدًا (توكيد لا محاولة)")
    for x, y in ANTONYMS:
        if (x in con_a and y in con_b) or (y in con_a and x in con_b):
            score *= 0.5
            penalties.append(f"تضاد معنى: {x} مقابل {y}")
            break
    if (len(con_a - con_b) == 1 and len(con_b - con_a) == 1
            and max(len(con_a), len(con_b)) <= 7 and not absence
            and not ((con_a ^ con_b) <= {"بطء", "صمت", "سرعه", "خوف"})):
        # الاستبدال في نفس الخانة الدلالية (حجر/مفتاح، مطر/ريح) تعاقبه
        # عقوبات الفئات/التضاد أعلاه؛ هنا عقوبة خفيفة فقط حتى لا تُعاقب
        # تفصيلة زائدة في كل طرف (صوت/بيت) كأنها حدث آخر
        diff = con_a ^ con_b
        n_action = len(diff & ACTION_CONCEPTS)
        if n_action == 2 and max(len(con_a), len(con_b)) <= 3:
            score *= 0.7    # جملة قصيرة: الفعل المختلف هو الحدث نفسه
        else:
            score *= 0.9 if n_action == 2 else 0.85
        penalties.append("اختلاف كلمة محتوى واحدة في جملة شبه متطابقة")
    if prefix and not incomplete and len(con_b - con_a) >= 2:
        # الأولى جملة تامة والثانية تبدأ بها ثم تكمل الحدث: تكملة قصة
        # غالبًا لا إعادة؛ تُترك لعلم مراجعة بدل اقتراح قص
        score *= 0.75
        penalties.append("الأولى تامة والثانية تكملها بمحتوى جديد")
    new_ratio = (len(con_b - con_a) / len(con_b)) if con_b else 0.0
    if new_ratio > 0.55 and not incomplete and len(con_b) >= 4:
        # الثانية تضيف حدثًا جديدًا غالبًا: تكملة قصة لا إعادة محاولة
        score *= 0.8
        penalties.append("الثانية تضيف محتوى جديدًا كثيرًا (تكملة محتملة)")
    return {
        "score": round(score, 4), "dice_concepts": round(dice_con, 4),
        "containment": round(contain, 4), "dice_tokens": round(dice_tok, 4),
        "sequence": round(seq, 4), "lcs": round(lcs, 4),
        "prefix": prefix,
        "prefix_incomplete": incomplete, "new_content_ratio": round(new_ratio, 4),
        "shared_concepts": sorted(con_a & con_b), "penalties": penalties,
    }


ANTONYMS = [("ضحك", "بكاء"), ("فتح", "مقفل"), ("دخول", "خروج"),
            ("نوم", "استيقاظ"), ("كبير", "صغير"), ("طول", "قصر"),
            ("موت", "حياه"), ("صمت", "صراخ"), ("رجوع", "ذهاب"),
            ("قرب", "بعد"), ("خوف", "امان"), ("قبل", "بعد"),
            ("شمال", "جنوب"), ("شرق", "غرب"), ("فوق", "تحت"),
            ("يمين", "يسار"), ("قوه", "ضعف"), ("سرعه", "بطء"),
            ("جديد", "قديم"), ("علو", "خافت"), ("خلف", "امام")]
# فئات دلالية: عضو منفصل تمامًا في كل جملة = مرجع مختلف
CATEGORIES = [
    ("شخص", {"رجل", "امراه", "طفل", "ام", "اب", "اخ", "اخت", "جد",
             "جده", "صديق"}, 0.45),
    ("مكان", {"بيت", "غرفه", "مطبخ", "حمام", "مجلس", "سطح", "قبو",
              "ممر", "مدرسه", "مستشفي", "مزرعه", "خيمه", "فناء",
              "مدخل", "محطه", "قريه", "بير"}, 0.55),
    ("طقس", {"مطر", "ريح"}, 0.55),
    ("شيء", {"حجر", "مفتاح", "صندوق", "هاتف", "مقبض", "صوره", "اطار",
             "سجاده", "سياره", "باب", "نافذه", "مراه"}, 0.55),
]
# مفاهيم فعل/حدث: اختلافها وحده أخف من اختلاف اسم ملموس
ACTION_CONCEPTS = {
    "فتح", "سمع", "نداء", "رؤيه", "رجوع", "ذهاب", "وقف", "خوف", "صمت",
    "قرب", "بعد", "دخول", "خروج", "قول", "كسر", "سقوط", "هرب", "امساك",
    "ترك", "اطفاء", "نوم", "استيقاظ", "موت", "صراخ", "بكاء", "ضحك",
    "همس", "طرق", "نزول", "حركه", "نفس_تنفس", "نظر", "جلوس", "انتظار",
    "انقطاع", "نباح", "رمش", "اعاده", "شعور", "مرور", "سؤال_فعل",
    "اجابه", "كتابه", "وجد", "امتلاء", "مقفل", "طبخ"}
SUBORDINATORS = {"يوم", "لما", "عندما", "حين", "بينما", "بعدما", "قبلما",
                 "اذا", "لو"}
# أفعال متعدية إن انتهت بها الجملة الأولى فهي ناقصة تنتظر مفعولًا
DANGLING = {"شف", "شاف", "سمع", "لقي", "وجد", "قال", "قول", "مسك",
            "فتح", "ناد", "نادي", "راي", "لمح"}

LIKELY = 0.55      # عتبة اقتراح قص (محاولة معادة مرجحة)
REVIEW = 0.42      # عتبة علم مراجعة فقط بلا اقتراح قص


def _clean_sentences(sentences) -> list:
    out = []
    for s in sentences or []:
        if not isinstance(s, dict):
            continue
        text = str(s.get("text", "")).strip()
        if not text and s.get("words"):
            text = " ".join(str(w.get("word", "")) for w in s["words"])
        try:
            start, end = float(s["start"]), float(s["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if text and end > start >= 0:
            out.append({"start": start, "end": end, "text": text,
                        "words": s.get("words") or []})
    return sorted(out, key=lambda s: s["start"])


def detect_retakes(sentences, max_gap=6.0, likely=LIKELY, review=REVIEW):
    """اقتراحات قص لمحاولات معادة متجاورة + أعلام مراجعة. لا حذف آلي.

    - متجاورة وبفاصل <= max_gap وscore >= likely ← اقتراح قص الأولى.
    - بداية ناقصة تكتمل في التالية (prefix) ← اقتراح قص بثقة أعلى.
    - score بين review وlikely، أو مكررة بعيدة (لازمة محتملة) ← علم
      مراجعة فقط بلا اقتراح قص (تجنب إنذار كاذب يقطع القصة).
    """
    sents = _clean_sentences(sentences)
    proposals, flags = [], []
    for i in range(len(sents) - 1):
        a, b = sents[i], sents[i + 1]
        gap = b["start"] - a["end"]
        sim = pair_similarity(a["text"], b["text"])
        entry = {
            "first_index": i, "second_index": i + 1,
            "first": {"start": round(a["start"], 3),
                      "end": round(a["end"], 3), "text": a["text"]},
            "second": {"start": round(b["start"], 3),
                       "end": round(b["end"], 3), "text": b["text"]},
            "gap_seconds": round(gap, 3), "similarity": sim,
            "auto_delete": False, "needs_human_approval": True,
            "keep": "الأخيرة",
        }
        if len(content_stems(a["text"])) < 2:
            continue                      # كلمة/كلمتان: لا حكم معنى
        if gap <= max_gap and (sim["score"] >= likely
                               or (sim["prefix_incomplete"]
                                   and sim["score"] >= review)):
            conf = min(0.97, 0.55 + 0.45 * sim["score"]
                       - 0.02 * max(0.0, gap - 1.0))
            if sim["prefix_incomplete"]:
                conf = max(conf, 0.85)
            entry.update({
                "type": "محاولة ناقصة" if sim["prefix_incomplete"]
                        else "محاولة معادة",
                "action": "propose_cut",
                "cut": {"start": round(a["start"], 3),
                        "end": round(a["end"], 3)},
                "confidence": round(conf, 3),
                "reason": ("بداية توقفت واكتملت في المحاولة التالية"
                           if sim["prefix_incomplete"] else
                           "نفس المعنى/الكلمات في محاولة تالية قريبة؛ "
                           "تُبقى الأخيرة"),
            })
            proposals.append(entry)
        elif gap > max_gap and sim["score"] >= 0.8:
            entry.update({"type": "تكرار بعيد (لازمة محتملة)",
                          "action": "review", "confidence": 0.4,
                          "reason": "تكرار بعد فاصل طويل؛ لازمة مقصودة "
                                    "غالبًا، لا قص"})
            flags.append(entry)
        elif sim["score"] >= review and gap <= max_gap:
            entry.update({"type": "تشابه يستحق مراجعة", "action": "review",
                          "confidence": round(sim["score"], 3),
                          "reason": "تشابه متوسط؛ قد تكون تكملة لا إعادة"})
            flags.append(entry)
    # مكررة بعيدة = لازمة مقصودة غالبًا: علم فقط مهما بلغ التشابه
    proposed_first = {p["first_index"] for p in proposals}
    for i, a in enumerate(sents):
        if i in proposed_first or len(content_stems(a["text"])) < 3:
            continue
        for j in range(i + 2, len(sents)):
            b = sents[j]
            if b["start"] - a["end"] <= max_gap:
                continue
            sim = pair_similarity(a["text"], b["text"])
            if sim["score"] >= 0.8:
                flags.append({
                    "type": "تكرار بعيد (لازمة محتملة)", "action": "review",
                    "first_index": i, "second_index": j,
                    "first": {"start": round(a["start"], 3),
                              "end": round(a["end"], 3), "text": a["text"]},
                    "second": {"start": round(b["start"], 3),
                               "end": round(b["end"], 3), "text": b["text"]},
                    "gap_seconds": round(b["start"] - a["end"], 3),
                    "similarity": sim, "confidence": 0.4,
                    "auto_delete": False, "needs_human_approval": True,
                    "reason": "تكرار بعيد قد يكون لازمة مقصودة؛ لا قص",
                })
                break
    # إعادة داخل الجملة الواحدة بتوقيت كلمات: عبارة تتكرر ثم تكتمل
    for i, s in enumerate(sents):
        words = [w for w in s["words"]
                 if isinstance(w, dict) and str(w.get("word", "")).strip()]
        if len(words) < 5:
            continue
        stems = [stem(normalize(w["word"])) for w in words]
        for n in (3, 2):
            hit = None
            for k in range(len(stems) - 2 * n + 1):
                frag = stems[k:k + n]
                if any(not x or x in STOP for x in frag):
                    continue
                for m in range(k + n, min(len(stems) - n + 1, k + n + 3)):
                    if stems[m:m + n] == frag:
                        hit = (k, m)
                        break
                if hit:
                    break
            if hit:
                k, m = hit
                proposals.append({
                    "type": "إعادة داخل الجملة", "action": "propose_cut",
                    "first_index": i, "second_index": i,
                    "cut": {"start": round(float(words[k]["start"]), 3),
                            "end": round(float(words[m]["start"]), 3)},
                    "first": {"start": round(float(words[k]["start"]), 3),
                              "end": round(float(words[m - 1]["end"]), 3),
                              "text": " ".join(str(w["word"])
                                               for w in words[k:m])},
                    "second": {"start": round(float(words[m]["start"]), 3),
                               "end": round(s["end"], 3), "text": s["text"]},
                    "gap_seconds": 0.0, "confidence": 0.86,
                    "auto_delete": False, "needs_human_approval": True,
                    "keep": "الأخيرة",
                    "reason": "عبارة أُعيدت داخل الجملة نفسها؛ تُبقى الثانية",
                })
                break
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"version": VERSION, "sentences": len(sents),
            "proposals": proposals, "review_flags": flags,
            "auto_delete": False,
            "note": "اقتراحات فقط؛ لا حذف دون اعتماد بشري، وتُبقى الأخيرة"}


# مجموعة تقييم موسومة يدويًا: (أ، ب، فاصل، محاولة معادة؟)
LABELED_PAIRS = [
    # مكررة حرفيًا / شبه حرفيًا
    ("فتحت باب الغرفة ببطء وسمعت صوت خطوات", "فتحت باب الغرفة ببطء وسمعت صوت خطوات", 0.8, True),
    ("كان البيت ظلام وكل شيء ساكت", "كان البيت ظلام وكل شي ساكت", 0.5, True),
    ("رجعت للبيت الساعة ثنتين بالليل", "رجعت للبيت الساعه ثنتين بالليل", 1.0, True),
    ("سمعت صوت أمي يناديني من المطبخ", "سمعت صوت امي يناديني من المطبخ", 0.7, True),
    # بداية ناقصة تكتمل
    ("فتحت الباب وشفت", "فتحت الباب وشفت ظل واقف عند السلم", 0.6, True),
    ("لما دخلت الغرفة", "لما دخلت الغرفة لقيت النور مطفي والمراية مكسورة", 0.9, True),
    # معادة بصياغة (مرادفات/ترتيب)
    ("سمعت صوت يناديني من داخل الغرفة", "وصلني صوت ينادي اسمي من الغرفة", 1.2, True),
    ("شفت ظل واقف عند باب المطبخ", "لمحت خيال واقف عند باب المطبخ", 0.8, True),
    ("رجعت للمنزل وكان الظلام في كل مكان", "عادت إلى البيت والعتمة في كل مكان", 1.5, True),
    ("فتحت باب الحجرة بهدوء", "فتحت باب الغرفة ببطء", 0.9, True),
    ("خفت لما سمعت صوت الطرق على الجدار", "ارتعبت يوم سمعت صوت الدق على الحيط", 1.1, True),
    ("هربت من القبو بسرعة وقلبي يدق", "ركضت من البدروم بسرعة وقلبي يدق", 0.8, True),
    ("طاح الكرسي وانطفى النور فجأة", "وقع الكرسي وانطفى الضوء فجأة", 0.7, True),
    ("قال لي أخوي لا تفتح الباب أبدا", "حكى لي أخي لا تفتح الباب أبدا", 1.0, True),
    # مشابهة ليست محاولة: نفي/أرقام/زمن/سؤال
    ("فتحت باب الغرفة ببطء", "ما فتحت باب الغرفة ببطء", 0.8, False),
    ("سمعت صوت أمي يناديني", "ما سمعت صوت أمي يناديني", 0.8, False),
    ("كانوا تسعة طلاب في الغرفة", "كانوا ثلاثة طلاب في الغرفة", 0.8, False),
    ("رجعت البيت الساعة ثنتين", "رجعت البيت الساعة خمسة", 0.8, False),
    ("شفت الظل أمس عند السلم", "شفت الظل اليوم عند السلم", 0.8, False),
    ("فتحت باب الغرفة", "هل فتحت باب الغرفة؟", 0.8, False),
    # مشابهة ليست محاولة: حدث مختلف/تكملة قصة
    ("فتحت باب الغرفة ببطء", "فتحت باب المطبخ ببطء وسمعت صوت ماء", 0.8, False),
    ("سمعت صوت خطوات عند السلم", "سمعت صوت خطوات تقرب مني وقلبي صار يدق بسرعة وخفت أتحرك", 0.8, False),
    ("دخلت الغرفة وكان النور مطفي", "دخلت الغرفة وشغلت النور وشفت المراية مكسورة والدم على الأرض", 0.8, False),
    ("وقف الرجل عند الباب", "وقف الرجل عند الباب ثم مشى نحو السلم ونزل للقبو", 0.8, False),
    ("كان البيت قديم ومهجور من سنين", "كان البيت كبير وفيه غرف كثيرة وممر طويل", 0.8, False),
    ("أمي نادتني من المطبخ", "أبوي ناداني من المجلس", 0.8, False),
    ("شفت طفل واقف عند النافذة", "شفت رجل واقف عند الباب", 0.8, False),
    ("الريح حركت باب السطح", "المطر نزل على سطح البيت", 0.8, False),
    ("قلبي يدق من الخوف", "يدي ترتجف من البرد", 0.8, False),
    ("ضحك الطفل بصوت عالي", "بكى الطفل بصوت عالي", 0.8, False),
    # لازمة بعيدة: تكرار مقصود لا قص
    ("ولا واحد منهم رجع", "ولا واحد منهم رجع", 45.0, False),
    ("سمعت صوت يناديني من الغرفة", "سمعت صوت يناديني من الغرفة", 60.0, False),
]


def evaluate_labeled(pairs=LABELED_PAIRS) -> dict:
    """دقة/استدعاء على المجموعة الموسومة: إيجابي = اقتراح قص فعلي."""
    tp = fp = fn = tn = 0
    rows = []
    for a, b, gap, label in pairs:
        sents = [{"start": 0.0, "end": 2.0, "text": a},
                 {"start": 2.0 + gap, "end": 4.0 + gap, "text": b}]
        res = detect_retakes(sents)
        pred = bool(res["proposals"])
        sim = pair_similarity(a, b)
        rows.append({"a": a, "b": b, "gap": gap, "label_retake": label,
                     "predicted_cut": pred, "score": sim["score"],
                     "penalties": sim["penalties"]})
        if pred and label:
            tp += 1
        elif pred and not label:
            fp += 1
        elif not pred and label:
            fn += 1
        else:
            tn += 1
    prec = tp / (tp + fp) if tp + fp else 1.0
    rec = tp / (tp + fn) if tp + fn else 1.0
    return {"pairs": len(pairs), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(prec, 4), "recall": round(rec, 4),
            "false_alarm_rate": round(fp / (fp + tn), 4) if fp + tn else 0.0,
            "rows": rows}


# ============================================================ (2) طبقة غراف
PROPS = ("x", "y", "scale", "opacity", "speed")
PROP_DEFAULTS = {"x": 0.0, "y": 0.0, "scale": 1.0, "opacity": 1.0,
                 "speed": 1.0}
# Q2: ألوان الخصائص من design-tokens.json (graph_layer.prop_colors)
PROP_COLORS = {k: tuple(v) for k, v in
               TOKENS["graph_layer"]["prop_colors"].items()}
# نطاقات رسم ثابتة لكل خاصية (لا تتغير بين الفريمات فلا يقفز الرسم)
PROP_RANGES = {"x": (-160.0, 160.0), "y": (-160.0, 160.0),
               "scale": (0.4, 2.0), "opacity": (0.0, 1.0),
               "speed": (0.0, 3.0)}


def _graph_mod():
    """نموذج المنحنى القائم (تحقق/تقييم بيزير) — لا إعادة اختراع."""
    path = os.path.join(HERE, "سحب-قص-وغراف.py")
    spec = importlib.util.spec_from_file_location("graph_model_layer", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["graph_model_layer"] = mod
    spec.loader.exec_module(mod)
    return mod


def normalize_curves(curves) -> dict:
    """يقبل {property: curve|points} أو {clip_id: {...}}؟ لا: خاصية فقط.

    curve بصيغة Graph Editor {property, points:[{t,value,interp,in,out}]}
    أو قائمة نقاط مباشرة. يتحقق بالنموذج القائم ويرجع {prop: curve}.
    """
    if not isinstance(curves, dict) or not curves:
        raise ValueError("curves يجب أن تكون dict خاصية ← منحنى")
    gm = _graph_mod()
    out = {}
    for prop, curve in curves.items():
        if prop not in PROPS:
            raise ValueError(f"خاصية غراف مجهولة: {prop!r}")
        if isinstance(curve, list):
            curve = {"property": prop, "points": curve}
        curve = dict(curve)
        curve.setdefault("property", prop)
        out[prop] = gm.validate_curve(curve)
    return out


def curve_value(curves: dict, prop: str, t: float) -> float:
    if prop not in curves:
        return PROP_DEFAULTS[prop]
    return float(_graph_mod().evaluate_curve(curves[prop], t))


def _run(cmd, what="ffmpeg"):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{what} فشل ({p.returncode}): "
                           f"{(p.stderr or p.stdout)[-1200:]}")
    return p


def probe(path) -> dict:
    out = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                "-of", "json", os.path.abspath(path)], "ffprobe").stdout
    data = json.loads(out)
    v = next((s for s in data.get("streams", [])
              if s.get("codec_type") == "video"), None)
    if v is None:
        raise ValueError(f"لا مسار فيديو في {path}")
    return {"width": v.get("width"), "height": v.get("height"),
            "codec": v.get("codec_name"), "pix_fmt": v.get("pix_fmt"),
            "duration": float(data.get("format", {}).get("duration") or 0),
            "has_audio": any(s.get("codec_type") == "audio"
                             for s in data.get("streams", []))}


_PLOT_CACHE = {}


def _plot_points(curves, prop, duration, x0, x1, y0, y1):
    key = (prop, duration, x0, x1, y0, y1,
           json.dumps(curves[prop], sort_keys=True))
    if key not in _PLOT_CACHE:
        lo, hi = PROP_RANGES[prop]
        pts = []
        for i in range(121):
            tt = duration * i / 120
            v = curve_value(curves, prop, tt)
            frac = max(0.0, min(1.0, (v - lo) / (hi - lo)))
            pts.append((x0 + (x1 - x0) * i / 120, y1 - frac * (y1 - y0)))
        _PLOT_CACHE[key] = pts
    return _PLOT_CACHE[key]


def _draw_layer_frame(curves, t, duration, width, height, trail,
                      show_motion=True, show_plot=True, tokens=None):
    _gl = (tokens or TOKENS)["graph_layer"]
    _prop_colors = {k: tuple(v) for k, v in _gl["prop_colors"].items()}
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    vals = {p: curve_value(curves, p, t) for p in PROPS}
    if show_motion:
        _ref = (tokens or TOKENS)["caption"]
        cx = width / 2 + vals["x"] * width / _ref["reference_width_px"]
        cy = (height * _gl["center_y_ratio"]
              + vals["y"] * height / _ref["reference_height_px"])
        r = max(float(_gl["core_min_radius_px"]),
                _gl["core_radius_px"] * vals["scale"] * width
                / _ref["reference_width_px"])
        alpha = max(0.0, min(1.0, vals["opacity"]))
        # أثر الحركة: مواقع سابقة بخفوت متدرج
        for k, (px, py, pr, pa) in enumerate(trail):
            f = (k + 1) / max(1, len(trail))
            d.ellipse([px - pr, py - pr, px + pr, py + pr],
                      fill=tuple(_gl["trail_rgb"]) + (int(_gl["trail_alpha"] * f * pa),))
        for rr, aa in zip((r * _gl["glow_radius_1_ratio"],
                           r * _gl["glow_radius_2_ratio"],
                           r * _gl["glow_radius_3_ratio"]),
                          _gl["glow_alphas"]):
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                      fill=tuple(_gl["glow_rgb"]) + (int(aa * alpha),))
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  fill=tuple(_gl["core_rgba_rgb"]) + (int(255 * alpha),),
                  outline=tuple(_gl["core_outline_rgb"]) + (int(255 * alpha),),
                  width=_gl["core_outline_width_px"])
        _hr = r * _gl["highlight_radius_ratio"]
        d.ellipse([cx - _hr, cy - _hr, cx + _hr, cy + _hr],
                  fill=tuple(_gl["core_highlight_rgb"]) + (int(255 * alpha),))
        trail.append((cx, cy, r * _gl["trail_radius_ratio"], alpha))
        del trail[:-_gl["trail_length"]]
    if show_plot:
        pad = int(width * _gl["plot_pad_ratio"])
        ph = int(height * _gl["plot_height_ratio"])
        x0, x1 = pad, width - pad
        # فوق منطقة كابشن أسفل الإطار حتى لا تغطيها اللوحة
        y1 = int(height * _gl["plot_bottom_ratio"])
        y0 = y1 - ph
        d.rounded_rectangle([x0 - _gl["panel_inset_x_px"],
                             y0 - _gl["panel_inset_top_px"],
                             x1 + _gl["panel_inset_x_px"],
                             y1 + _gl["panel_inset_bottom_px"]],
                            radius=(tokens or TOKENS)["radii"]["graph_panel_px"],
                            fill=tuple(_gl["panel_fill_rgba"]),
                            outline=tuple(_gl["panel_outline_rgba"]),
                            width=_gl["panel_outline_width_px"])
        try:
            font = ImageFont.truetype(_gl["font_bold_path"],
                                      _gl["title_size_px"])
            small = ImageFont.truetype(_gl["font_path"],
                                       _gl["label_size_px"])
        except OSError as exc:
            raise FileNotFoundError(
                "لا خط متاح لرندر الغراف — أوقف بدل خط افتراضي بلا "
                f"تشكيل: {_gl['font_bold_path']} / {_gl['font_path']}") from exc
        d.text((x0, y0 - _gl["title_offset_y_px"]), "GRAPH LAYER (isolated, alpha)",
               fill=tuple(_gl["title_rgba"]), font=font)
        # شبكة
        for f in (0.0, 0.25, 0.5, 0.75, 1.0):
            gy = y0 + f * ph
            d.line([x0, gy, x1, gy], fill=tuple(_gl["grid_rgba"]),
                   width=_gl["grid_width_px"])
        present = [p for p in PROPS if p in curves]
        for prop in present:
            lo, hi = PROP_RANGES[prop]
            d.line(_plot_points(curves, prop, duration, x0, x1, y0, y1),
                   fill=_prop_colors[prop] + (255,), width=_gl["line_width_px"])
            for p in curves[prop]["points"]:
                if p["t"] > duration:
                    continue
                frac = max(0.0, min(1.0, (p["value"] - lo) / (hi - lo)))
                kx = x0 + (x1 - x0) * p["t"] / duration
                ky = y1 - frac * ph
                _kr = _gl["keyframe_radius_px"]
                d.ellipse([kx - _kr, ky - _kr, kx + _kr, ky + _kr],
                          fill=tuple(_gl["keyframe_fill_rgba"]),
                          outline=_prop_colors[prop] + (255,),
                          width=_gl["keyframe_outline_width_px"])
        # مؤشر الزمن + قيم حالية
        tx = x0 + (x1 - x0) * min(1.0, t / duration)
        d.line([tx, y0, tx, y1], fill=tuple(_gl["playhead_rgba"]),
               width=_gl["playhead_width_px"])
        lx = x0
        for prop in present:
            label = f"{prop}={vals[prop]:.2f}"
            d.text((lx, y1 - _gl["label_offset_y_px"]), label,
                   fill=_prop_colors[prop] + (255,), font=small)
            lx += int(d.textlength(label, font=small)) + _gl["label_gap_px"]
    return img


_GRAPH_LAYER_EL = MOTION_CONFIG["elements"]["graph_layer"]


def render_graph_layer(curves, output,
                       duration=_GRAPH_LAYER_EL["duration_s"], width=540,
                       height=960, fps=_GRAPH_LAYER_EL["fps"],
                       show_motion=True,
                       show_plot=True) -> dict:
    """يرندر طبقة ألفا معزولة (.mov qtrle) من منحنيات كي فريم.

    الطبقة وحدها ملف مستقل قابل للتركيب/الإطفاء/إعادة الاستخدام فوق
    أي أساس بنفس المقاس؛ لا تلمس الأساس أصلًا.
    """
    curves = normalize_curves(curves)
    if duration <= 0 or width < 64 or height < 64 or fps <= 0:
        raise ValueError("duration/width/height/fps غير صالحة")
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    frames = int(round(duration * fps))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgba", "-s", f"{width}x{height}", "-r", str(fps),
           "-i", "-", "-an", "-c:v", "qtrle", "-pix_fmt", "argb",
           os.path.abspath(output)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    trail = []
    try:
        for i in range(frames):
            img = _draw_layer_frame(curves, i / fps, duration, width,
                                    height, trail, show_motion, show_plot)
            proc.stdin.write(img.tobytes())
        proc.stdin.close()
        err = proc.stderr.read().decode(errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(f"رندر الطبقة فشل: {err[-1200:]}")
    except BrokenPipeError as e:
        raise RuntimeError("انقطع أنبوب ffmpeg أثناء رندر الطبقة") from e
    info = probe(output)
    return {"ok": True, "layer": os.path.abspath(output),
            "duration": duration, "width": width, "height": height,
            "fps": fps, "frames": frames, "show_motion": show_motion,
            "show_plot": show_plot, "properties": sorted(curves),
            "probe": info, "alpha": "qtrle/argb",
            "toggle": "composite_layer(enabled=False) = الأصل كما هو"}


def composite_layer(base, layer, output, enabled=True) -> dict:
    """تركيب الطبقة فوق الأساس، أو إطفاؤها (نسخة مطابقة بايتًا)."""
    if not os.path.isfile(base):
        raise FileNotFoundError(f"أساس غير موجود: {base}")
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    if not enabled:
        shutil.copyfile(base, output)
        same = (_sha(base) == _sha(output))
        return {"ok": True, "enabled": False, "output": os.path.abspath(output),
                "identical_to_base": same,
                "note": "الطبقة مطفأة: الناتج هو الأصل بايتًا ببايت"}
    if not os.path.isfile(layer):
        raise FileNotFoundError(f"طبقة غير موجودة: {layer}")
    binfo, linfo = probe(base), probe(layer)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", os.path.abspath(base),
           "-i", os.path.abspath(layer),
           "-filter_complex",
           "[1:v]scale=%d:%d[ly];[0:v][ly]overlay=0:0:shortest=0[v]"
           % (binfo["width"], binfo["height"]),
           "-map", "[v]"]
    if binfo["has_audio"]:
        cmd += ["-map", "0:a", "-c:a", "aac", "-b:a", "128k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            os.path.abspath(output)]
    _run(cmd, "تركيب الطبقة")
    return {"ok": True, "enabled": True, "output": os.path.abspath(output),
            "base": binfo, "layer": linfo, "probe": probe(output)}


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _frame_png(video, t, out):
    _run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i",
          os.path.abspath(video), "-frames:v", "1", os.path.abspath(out)],
         "استخراج فريم")
    return out


def measure_isolation(base, layer, composite, t=2.0, workdir=None) -> dict:
    """قياس عزل بالبكسل: فرق المركّب عن الأساس داخل ألفا الطبقة وخارجها.

    خارج قناع الألفا (موسّعًا 3px لامتصاص ترميز H.264) يجب أن يبقى
    الفرق ضجيج ترميز فقط؛ وداخله فرق واضح. هذا إثبات أن الطبقة لا
    تحرك/تغير بقية الإطار (كابشن/بطاقة) كما يفعل رندر النافذة.
    """
    import numpy as np
    from PIL import Image
    workdir = workdir or os.path.dirname(os.path.abspath(composite))
    os.makedirs(workdir, exist_ok=True)
    paths = {}
    for name, vid in (("base", base), ("layer", layer),
                      ("composite", composite)):
        paths[name] = _frame_png(vid, t, os.path.join(
            workdir, f"_iso-{name}.png"))
    b = np.asarray(Image.open(paths["base"]).convert("RGB")).astype(float)
    c = np.asarray(Image.open(paths["composite"]).convert("RGB")).astype(float)
    lay = np.asarray(Image.open(paths["layer"]).convert("RGBA"))
    if lay.shape[:2] != b.shape[:2]:
        lay = np.asarray(Image.fromarray(lay).resize(
            (b.shape[1], b.shape[0])))
    alpha = lay[:, :, 3] > 12
    diff = np.abs(c - b).mean(axis=2)
    dilated = alpha.copy()
    for _ in range(3):
        d = dilated.copy()
        d[1:, :] |= dilated[:-1, :]; d[:-1, :] |= dilated[1:, :]
        d[:, 1:] |= dilated[:, :-1]; d[:, :-1] |= dilated[:, 1:]
        dilated = d
    outside = ~dilated
    return {
        "t": t, "frame": [int(b.shape[1]), int(b.shape[0])],
        "alpha_coverage_ratio": round(float(alpha.mean()), 4),
        "diff_inside_alpha_mean": round(float(diff[alpha].mean()), 3)
        if alpha.any() else 0.0,
        "diff_outside_alpha_mean": round(float(diff[outside].mean()), 3),
        "diff_outside_alpha_p99": round(
            float(np.percentile(diff[outside], 99)), 3),
        "outside_pixels_changed_gt12_ratio": round(
            float((diff[outside] > 12).mean()), 5),
        "isolated": bool(diff[outside].mean() < 2.0
                         and (diff[outside] > 12).mean() < 0.005
                         and alpha.any()
                         and diff[alpha].mean() > 8.0),
    }


SAMPLE_CURVES = {
    "x": {"property": "x", "points": [
        {"t": 0, "value": -130, "interp": "bezier"},
        {"t": 2, "value": 130, "interp": "bezier"},
        {"t": 4, "value": -40, "interp": "linear"}]},
    "y": {"property": "y", "points": [
        {"t": 0, "value": 90, "interp": "bezier"},
        {"t": 2, "value": -110, "interp": "bezier"},
        {"t": 4, "value": 20, "interp": "linear"}]},
    "scale": {"property": "scale", "points": [
        {"t": 0, "value": 0.65, "interp": "bezier"},
        {"t": 2, "value": 1.55, "interp": "bezier"},
        {"t": 4, "value": 1.0, "interp": "linear"}]},
    "opacity": {"property": "opacity", "points": [
        {"t": 0, "value": 0.35, "interp": "linear"},
        {"t": 1, "value": 1.0, "interp": "linear"},
        {"t": 4, "value": 0.85, "interp": "linear"}]},
    "speed": {"property": "speed", "points": [
        {"t": 0, "value": 0.6, "interp": "bezier"},
        {"t": 2, "value": 2.2, "interp": "bezier"},
        {"t": 4, "value": 1.0, "interp": "linear"}]},
}

SAMPLE_TRANSCRIPT = [
    {"start": 0.0, "end": 2.4, "text": "رجعت للبيت الساعة ثنتين بالليل وكان كل شيء ساكت"},
    {"start": 3.0, "end": 5.2, "text": "سمعت صوت يناديني من داخل الغرفة"},
    {"start": 5.8, "end": 8.0, "text": "وصلني صوت ينادي اسمي من الغرفة"},
    {"start": 8.6, "end": 10.4, "text": "فتحت الباب ببطء وشفت"},
    {"start": 11.0, "end": 14.0, "text": "فتحت الباب ببطء وشفت ظل واقف عند السلم"},
    {"start": 14.6, "end": 17.0, "text": "ما تحرك الظل ولا قرب مني"},
    {"start": 17.6, "end": 20.0, "text": "تحرك الظل وقرب مني خطوة"},
    {"start": 20.6, "end": 23.0, "text": "كانوا تسعة طلاب دخلوا البيت ذيك الليلة"},
    {"start": 23.6, "end": 26.0, "text": "كانوا ثلاثة طلاب دخلوا البيت ذيك الليلة"},
    {"start": 70.0, "end": 72.4, "text": "ولا واحد منهم رجع"},
    {"start": 130.0, "end": 132.4, "text": "ولا واحد منهم رجع"},
]


def make_sample(outdir) -> dict:
    """عينة إثبات: أساس + طبقة وحدها + مركبة + مطفأة + قياس عزل."""
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, "أساس-بلا-طبقة.mp4")
    # أساس داكن متدرج + شريط كابشن ثابت أسفل (يثبت أنه لا يتحرك)
    _run(["ffmpeg", "-y", "-v", "error",
          "-f", "lavfi", "-i",
          "gradients=s=540x960:c0=0x0b1026:c1=0x1c1030:c2=0x05070f:"
          "c3=0x101828:x0=0:y0=0:x1=540:y1=960:d=4:r=24",
          "-f", "lavfi", "-i", "sine=frequency=110:duration=4",
          "-vf", "drawbox=x=40:y=800:w=460:h=64:color=white@0.92:t=fill,"
                 "drawtext=text='STORY NOX caption (static)':"
                 "fontsize=26:fontcolor=black:x=(w-text_w)/2:y=818",
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
          "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", base],
         "توليد الأساس")
    layer = os.path.join(outdir, "طبقة-غراف-معزولة.mov")
    layer_info = render_graph_layer(SAMPLE_CURVES, layer,
                                    width=540, height=960)
    # الطبقة وحدها فوق رقعة شطرنج حتى تُرى الألفا بالعين
    alone = os.path.join(outdir, "طبقة-وحدها-على-شفافية.mp4")
    from PIL import Image
    from PIL import ImageDraw as _ID
    checker = Image.new("RGB", (540, 960), (170, 170, 180))
    _cd = _ID.Draw(checker)
    for yy in range(0, 960, 30):
        for xx in range(0, 540, 30):
            if (xx // 30 + yy // 30) % 2:
                _cd.rectangle([xx, yy, xx + 29, yy + 29],
                              fill=(70, 70, 80))
    checker_path = os.path.join(outdir, "_checker.png")
    checker.save(checker_path)
    _run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "24",
          "-t", "4", "-i", checker_path, "-i", layer,
          "-filter_complex", "[0:v][1:v]overlay=0:0[v]",
          "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast",
          "-crf", "18", "-pix_fmt", "yuv420p", alone], "طبقة وحدها")
    os.remove(checker_path)
    composite = os.path.join(outdir, "مركبة-فوق-الأساس.mp4")
    comp_info = composite_layer(base, layer, composite, enabled=True)
    off = os.path.join(outdir, "مطفأة-الأصل.mp4")
    off_info = composite_layer(base, layer, off, enabled=False)
    iso = measure_isolation(base, layer, composite, t=2.0, workdir=outdir)
    curves_path = os.path.join(outdir, "منحنيات-العينة.json")
    with open(curves_path, "w", encoding="utf-8") as f:
        json.dump(SAMPLE_CURVES, f, ensure_ascii=False, indent=1)
    return {"base": base, "layer": layer_info, "layer_alone": alone,
            "composite": comp_info, "off": off_info, "isolation": iso,
            "curves": curves_path}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="محاولات-وغراف-معزول.py",
        description="كاشف محاولات بالفهم + طبقة غراف معزولة بألفا")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("محاولات", aliases=["retakes"],
                       help="اقتراحات قص من تفريغ JSON (بلا حذف آلي)")
    p.add_argument("transcript")
    p.add_argument("--out", default=None)
    p.add_argument("--max-gap", type=float, default=6.0)
    p = sub.add_parser("طبقة", aliases=["layer"],
                       help="رندر طبقة غراف ألفا من منحنيات JSON")
    p.add_argument("curves"); p.add_argument("output")
    p.add_argument("--duration", type=float, default=4.0)
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--no-motion", action="store_true")
    p.add_argument("--no-plot", action="store_true")
    p = sub.add_parser("تركيب", aliases=["composite"],
                       help="تركيب طبقة فوق أساس أو إطفاؤها")
    p.add_argument("base"); p.add_argument("layer"); p.add_argument("output")
    p.add_argument("--off", action="store_true", help="إطفاء الطبقة")
    p = sub.add_parser("عينة", aliases=["sample"], help="عينة إثبات كاملة")
    p.add_argument("outdir")
    sub.add_parser("اختبار", aliases=["test"], help="اختبار ذاتي بأرقام")
    args = ap.parse_args(argv)
    try:
        if args.cmd in ("محاولات", "retakes"):
            with open(args.transcript, encoding="utf-8") as f:
                data = json.load(f)
            sents = data.get("sentences") if isinstance(data, dict) else data
            res = detect_retakes(sents, max_gap=args.max_gap)
            if args.out:
                with open(args.out, "w", encoding="utf-8") as f:
                    json.dump(res, f, ensure_ascii=False, indent=1)
            print(json.dumps(res, ensure_ascii=False, indent=1))
            return 0
        if args.cmd in ("طبقة", "layer"):
            with open(args.curves, encoding="utf-8") as f:
                curves = json.load(f)
            res = render_graph_layer(
                curves, args.output, duration=args.duration,
                width=args.width, height=args.height, fps=args.fps,
                show_motion=not args.no_motion, show_plot=not args.no_plot)
            print(json.dumps(res, ensure_ascii=False, indent=1))
            return 0
        if args.cmd in ("تركيب", "composite"):
            res = composite_layer(args.base, args.layer, args.output,
                                  enabled=not args.off)
            print(json.dumps(res, ensure_ascii=False, indent=1))
            return 0
        if args.cmd in ("عينة", "sample"):
            res = make_sample(args.outdir)
            print(json.dumps(res, ensure_ascii=False, indent=1))
            return 0 if res["isolation"]["isolated"] else 1
        if args.cmd in ("اختبار", "test"):
            ev = evaluate_labeled()
            res = detect_retakes(SAMPLE_TRANSCRIPT)
            print(json.dumps({
                "labeled": {k: ev[k] for k in ev if k != "rows"},
                "sample_proposals": len(res["proposals"]),
                "sample_review_flags": len(res["review_flags"]),
                "auto_delete": res["auto_delete"]},
                ensure_ascii=False, indent=1))
            return 0 if ev["fp"] == 0 and ev["recall"] >= 0.9 else 1
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        print(json.dumps({"ok": False, "error": str(e)},
                         ensure_ascii=False))
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
