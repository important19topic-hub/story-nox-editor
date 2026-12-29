#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الثامن.py — مرشّح ثامن فوق مرشح-hybrid-السابع.py.
يصلح أسباب فشل بوابة السابع المحتجزة التي صارت مكشوفة
(15/18: محاذاة بلا مراسٍ أسوأ 0.0535 ومتوسط 0.0448
وwithin100 ‏0.856 وصمت 16/16 ناجحة؛ وفشل FP خطط
«كان لون السماء بنفسجي/برتقالي» وFP أزواج شديدة
«خالي/عمي» 0.929 ومتوسط محاذاة مراسٍ 0.0575 مقابل
hybrid ‏0.0464) بمبادئ عامة لا بحفظ أزواج البوابة:

تشخيص FP الموروثين (مقاس على المكشوفة):
1) قرابة بضمير ملكية: «خالي» مفهومه خال (عضو خانة شخص)
   لكن «عمي» مفهومه عمي لا عم، فلا يلتقي العضوان في
   خانة واحدة ويفلت حارس الاستبدال. التجذير يقصّ ياء
   الملكية عن بعض أسماء القرابة (خالي/جدي/أخي) ويبقيها
   على غيرها (عمي/كنتي→كنت/جدتي→وجد).
2) لون مشتق من اسم: «بنفسجي» مفهومه نفسج (لون) لكن
   «برتقالي» مفهومه رتقال (طعام: البرتقال الفاكهة)،
   و«ذهبي»→مشي و«فيروزي»→يروز و«كحلي»→كحل؛ صيغة
   النسبة (ياء/ية) من أسماء الألوان المشتقة لا تُقرأ
   لونًا في معجم الخانات، فيفلت استبدال اللون.

مبادئ الثامن العامة:
أ) حارس خانات دلالية على الكلمات الخام لا المفاهيم
   المجرّدة: معاجم عامة موسّعة (قرابة كاملة بالأصهار،
   ألوان أساسية ومشتقة بصيغتي المذكر/المؤنث واللهجة،
   حيوان، مكان، شيء، طعام، مركبة، جسم، زمن، طقس،
   مهنة) مع تطبيع صرفي عام قبل المطابقة: نزع «ال»،
   وضمائر الملكية (ي/تي/ها/ه/نا/كم/هم/ك) بشرط بقاء
   جذع معروف في المعجم، وتاء/ياء التأنيث، وألف تنوين
   النصب. عضوان مختلفان من خانة واحدة في موضع
   استبدال محاذٍ 1-1 (محاذاة كلمات DP فلا تتقاطع
   مرادفات متجاورة) داخل إطار مشترك يسقّفان عند 0.50.
   المرادفات الصريحة تلتقي قبل الحارس فلا تُعاقَب
   (أب/والد، أم/والدة، ابن/ولد، جواد/فرس/حصان،
   ظبي/غزال، ماعز/عنز، أفعى/ثعبان/حية، هر/قط،
   بيت/منزل/دار، باب/بوابة، نافذة/شباك، حقيبة/شنطة،
   مصباح/فانوس/لمبة، هاتف/جوال، طبيب/دكتور،
   معلم/أستاذ، سائق/سواق، رز/أرز، غرفة/حجرة).
ب) إنقاذ تطابق المفاهيم التام: إن تساوت قائمتا مفاهيم
   السابع وكل كلمة خام مختلفة مرادف كانن/ضمير ملكية
   لعضو الخانة نفسه (أمي/والدتي) فلا عقوبة شديدة
   باقية تسقّف عند 0.52؛ اختلاف نفي/رقم في الخام
   يمنع الإنقاذ ولو تساوت المفاهيم (ما دخلت/دخلت).
ج) محاذاة مراسٍ بلا V غير المرّساة: بمراسٍ موثوقة
   المرشحون Ga/Gi/Vae فقط (كلها مرّساة؛ V الجزر
   بلا مراسٍ تُسقط لأنها نسخة مترابطة من Vae تجرّ
   الإجماع الوسيطي حين Ga/Vae دقيقان، وهو سبب
   متوسط 0.0575) وإجماع وسيطي ثلاثي لكل كلمة، إلا
   جملة يختلف فيها مرشح عن آخر بوسيط فرق بدايات
   >0.25ث (انهيار/شذوذ) فتُؤخذ Ga المرّساة وحدها.
   على خطط الخامس/السادس/السابع المكشوفة الاثنتي
   عشرة: متوسط مراسٍ 0.0469 وأسوأ 0.0848 مقابل
   hybrid ‏0.0535/0.0943 والسابع 0.0541/0.0762؛
   وعلى خطط السابع الأربع 0.0402 مقابل hybrid
   ‏0.0464 والسابع 0.0575. بلا مراسٍ محاذاة السابع حرفيًا
   (أسوأ 0.0535 ومتوسط 0.0448 مكشوفتان) وصمت
   السابع حرفيًا (16/16 أكل 0.0ث).
كل النواتج اقتراحات فقط: auto_delete=False و
auto_apply=False واعتماد بشري، إبقاء المحاولة الأخيرة،
لا حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
لا يُفرض افتراضيًا مهما كانت نتيجة بوابته؛ الدمج في
برنامج.py لمسار ج أمر اختياري صريح --opt-in فقط.
حدود: معجم خانات/مرادفات يدوي بلا تضمين دلالي (عضو
غائب عن المعجم قد يفلت، ومرادف غير مسجل قد يُحرس)،
إسناد جزر خاطئ يُخطئ Gi/Vae معًا، فورمانت مركّب لا
راوٍ بشري موسوم، محاذاة بلا نموذج فونيمي، لا سماع
بشري ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_eighth / detect_retakes_eighth /
align_eighth / propose_silence_eighth / run_tests.
CLI: اختبار | محاولات <تفريغ.json>
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
__all__ = ["pair_similarity_eighth", "detect_retakes_eighth",
           "align_eighth", "propose_silence_eighth",
           "run_tests", "main"]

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


def _seventh():
    return _load("eighth_seventh", "مرشح-hybrid-السابع.py")


# =====================================================================
# 1) معاجم خانات دلالية عامة على الكلمات الخام + كانن مرادفات
# =====================================================================
# الصيغ بصيغة مطبّعة (ة←ه، إ/أ/آ←ا، ى←ي) وبلا «ال» وبلا ضمير.
_CANON = {
    # قرابة: مرادفات صريحة تلتقي قبل الحارس
    "اب": "والد", "ابو": "والد", "ابوي": "والد", "يبه": "والد",
    "اخوي": "اخ", "خلف": "ورا", "امام": "قدام",
    "اعلي": "فوق", "اسفل": "تحت",
    "ام": "والده", "يمه": "والده", "ولد": "ابن", "بنت": "ابنه",
    "ابنت": "ابنه",
    # حيوان
    "جواد": "حصان", "فرس": "حصان", "ظبي": "غزال",
    "ماعز": "عنز", "افعي": "حيه", "ثعبان": "حيه", "هر": "قط",
    "ذيب": "ذئب",
    # مكان/شيء
    "منزل": "بيت", "دار": "بيت", "بوابه": "باب",
    "شباك": "نافذه", "حجره": "غرفه", "شنطه": "حقيبه",
    "مصباح": "نور", "فانوس": "نور", "لمبه": "نور",
    "هاتف": "جوال", "تلفون": "جوال", "درج": "سلم",
    # طعام/مهنة
    "رز": "ارز", "دكتور": "طبيب", "استاذ": "معلم",
    "سواق": "سائق", "حائط": "جدار", "فناء": "حوش",
    "كوفي": "مقهي", "ميز": "طاوله", "شارع": "طريق",
    "درب": "طريق", "علبه": "صندوق", "ضيعه": "قريه",
    "بازار": "سوق", "مشفي": "مستشفي", "مقعد": "كرسي",
    "تخت": "سرير", "نعل": "حذاء", "طاقيه": "قبعه",
    "بعير": "جمل", "فراخ": "دجاج", "تلفزيون": "تلفاز",
    "محمول": "جوال", "شغال": "عامل", "غدا": "بكره",
    "البارحه": "امس", "سما": "سماء", "ايد": "يد",
    "توام": "توأم",
    # ألوان مؤنثة/لهجة ← مذكر
    "حمراء": "احمر", "حمرا": "احمر", "زرقاء": "ازرق",
    "زرقا": "ازرق", "خضراء": "اخضر", "خضرا": "اخضر",
    "صفراء": "اصفر", "صفرا": "اصفر", "سوداء": "اسود",
    "سودا": "اسود", "بيضاء": "ابيض", "بيضا": "ابيض",
    "سمراء": "اسمر", "شقراء": "اشقر",
}

_SLOTS = {
    "قرابة": {
        "والد", "والده", "جد", "جده", "خال", "خاله", "عم",
        "عمه", "اخ", "اخت", "ابن", "ابنه", "زوج", "زوجه",
        "حفيد", "حفيده", "صهر", "كنه", "نسيب", "سلف",
        "حماه", "حمو", "رضيع", "يتيم", "قريب", "توأم",
    },
    "لون": {
        "ابيض", "اسود", "احمر", "ازرق", "اخضر", "اصفر",
        "بني", "رمادي", "وردي", "بنفسجي", "برتقالي", "ذهبي",
        "فضي", "بيج", "كحلي", "فيروزي", "تركوازي", "سماوي",
        "عنابي", "زيتي", "خمري", "نيلي", "ليلكي", "مشمشي",
        "خوخي", "ليموني", "فستقي", "عسلي", "قرمزي",
        "ارجواني", "زمردي", "ياقوتي", "لؤلؤي", "مرجاني",
        "سكري", "كريمي", "رصاصي", "نحاسي", "برونزي",
        "طحيني", "حليبي", "قهوي", "كاكاوي", "شوكولاتي",
        "اسمر", "اشقر", "احمرار",
    },
    "حيوان": {
        "حصان", "حمار", "جمل", "بقره", "ثور", "خروف",
        "كبش", "نعجه", "عنز", "تيس", "مهر", "غزال", "ارنب",
        "قط", "كلب", "جرو", "ذئب", "ثعلب", "اسد", "نمر",
        "فيل", "قرد", "زرافه", "خنزير", "دب", "ضبع", "فهد",
        "صقر", "نسر", "بومه", "غراب", "حمامه", "عصفور",
        "دجاجه", "ديك", "بطه", "وزه", "سمكه", "حيه",
        "عقرب", "عنكبوت", "فار", "سحليه", "سلحفاه", "ضفدع",
        "نحله", "فراشه", "خنفساء",
    },
    "مكان": {
        "بيت", "غرفه", "مطبخ", "حمام", "مجلس", "قبو",
        "سطح", "حوش", "حديقه", "مدرسه", "جامعه", "مسجد",
        "كنيسه", "مستشفي", "صيدليه", "مكتبه", "سوق",
        "دكان", "مطعم", "مقهي", "فندق", "قصر", "كوخ",
        "خيمه", "كهف", "مغاره", "وادي", "جبل", "تل",
        "صحراء", "غابه", "قريه", "مدينه", "حي", "زقاق",
        "شارع", "طريق", "جسر", "نفق", "مقبره", "سجن",
        "محطه", "مطار", "ميناء", "مناره", "مرصد", "برج",
        "مخزن", "مستودع", "مكتب", "عياده", "مزرعه",
        "شاطئ", "بحر", "نهر", "بحيره", "بئر", "سلم",
        "مدخل", "مخرج", "ممر", "باب", "نافذه", "سور",
        "جدار", "ارض", "سماء",
    },
    "شيء": {
        "مفتاح", "قفل", "كتاب", "دفتر", "قلم", "حقيبه",
        "صندوق", "علبه", "زجاجه", "كوب", "ابريق", "سكين",
        "مقص", "سيف", "رمح", "درع", "سهم", "قوس", "فاس",
        "منشار", "مطرقه", "مسمار", "حبل", "سلسله", "خاتم",
        "سوار", "ساعه", "نظاره", "كاميرا", "جوال", "تلفاز",
        "كمبيوتر", "لابتوب", "راديو", "سماعه", "مايك",
        "نور", "شمعه", "ولاعه", "كبريت", "بطاريه", "كابل",
        "ثلاجه", "غساله", "فرن", "سخان", "مكيف", "مروحه",
        "طاوله", "كرسي", "سرير", "وساده", "بطانيه",
        "سجاده", "ستاره", "مراه", "خزانه", "رف", "مقعد",
        "تلسكوب", "منظار", "ميزان", "عصا", "حجر", "خشب",
        "حديد", "زجاج", "ورق", "صوره", "رساله", "ثوب",
        "عبايه", "حذاء", "قبعه", "محفظه", "جيب",
    },
    "طعام": {
        "خبز", "ارز", "لحم", "دجاج", "سمك", "بيض", "جبن",
        "حليب", "قهوه", "شاي", "عصير", "ماء", "تمر",
        "عسل", "سكر", "ملح", "تفاح", "موز", "عنب",
        "برتقال", "ليمون", "بطيخ", "خيار", "طماطم",
        "بطاطس", "بصل", "ثوم", "فلفل", "زيتون", "زبيب",
        "لوز", "جوز", "فستق",
    },
    "مركبة": {
        "سياره", "باص", "قطار", "طياره", "سفينه", "قارب",
        "دراجه", "شاحنه", "عربه", "زورق",
    },
    "جسم": {
        "راس", "وجه", "عين", "اذن", "انف", "فم", "رقبه",
        "كتف", "يد", "اصبع", "صدر", "ظهر", "قلب", "شعر",
        "عنق", "جبين", "خد", "ذقن", "ركبه", "قدم", "ذراع",
    },
    "زمن": {
        "السبت", "الاحد", "الاثنين", "الثلاثاء", "الاربعاء",
        "الخميس", "الجمعه", "صباح", "ظهر", "عصر", "مغرب",
        "عشاء", "ليل", "نهار", "فجر", "مساء", "امس", "بكره",
        "ربيع", "صيف", "خريف", "شتاء", "سنه", "شهر",
        "اسبوع", "يوم", "ساعه", "دقيقه",
    },
    "طقس": {
        "مطر", "ثلج", "ضباب", "غيم", "ريح", "عاصفه", "رعد",
        "برق", "شمس", "قمر", "نجم", "برد", "حر", "رطوبه",
        "صحو", "غبار",
    },
    "مهنة": {
        "حارس", "طبيب", "معلم", "شرطي", "سائق", "صياد",
        "فلاح", "نجار", "حداد", "خباز", "بائع", "مهندس",
        "محامي", "قاضي", "جندي", "ضابط", "شيخ", "امام",
        "ممرض", "صيدلي", "بواب", "عامل", "موظف", "مدير",
    },
    "اتجاه": {
        "شمال", "جنوب", "شرق", "غرب", "فوق", "تحت",
        "قدام", "ورا", "يمين", "يسار", "داخل", "خارج",
        "امام", "خلف", "قرب", "بعيد", "اعلي", "اسفل",
    },
}

# أعضاء تظهر في أكثر من خانة (ساعه شيء/زمن، درج سلم مكان،
# دجاج طعام/دجاجه حيوان، سمك طعام/سمكه حيوان) لا تُحسم
# إلا بعضويتها المشتركة مع المقابل.
_MEMBER_CLASS = {}
for _cls, _members in _SLOTS.items():
    for _m in _members:
        _MEMBER_CLASS.setdefault(_m, set()).add(_cls)
for _syn, _canon in _CANON.items():
    if _canon in _MEMBER_CLASS:
        _MEMBER_CLASS.setdefault(_syn, set()).update(
            _MEMBER_CLASS[_canon])

_POSSESSIVE = ("تي", "ها", "نا", "كم", "كن", "هم", "هن",
               "ي", "ه", "ك")
_NEGATION = {"ما", "لا", "لم", "لن", "مو", "مش", "ابدا",
             "ولا", "غير", "بدون", "مافي", "مهوب"}
_NUMBERS = {"واحد", "وحده", "اثنين", "اثنتين", "ثلاثه",
            "ثلاث", "اربعه", "اربع", "خمسه", "خمس", "سته",
            "ست", "سبعه", "سبع", "ثمانيه", "ثمان", "تسعه",
            "تسع", "عشره", "عشر", "مره", "مرتين", "مرات",
            "اول", "ثاني", "ثالث", "رابع", "خامس"}


def _norm_raw(tok):
    t = re.sub(r"[^\w\u0600-\u06FF]", "", str(tok))
    t = (t.replace("إ", "ا").replace("أ", "ا").replace("آ", "ا")
          .replace("ى", "ي").replace("ة", "ه")
          .replace("ؤ", "و").replace("ئ", "ي"))
    return t


def _stem_candidates(tok):
    """جذوع مرشحة بتطبيع صرفي عام: نزع ال/ضمير ملكية/تأنيث/
    تنوين نصب، بترتيب الأقل قصًّا أولًا."""
    t = _norm_raw(tok)
    out = []

    def add(x):
        if x and len(x) >= 2 and x not in out:
            out.append(x)

    bases = [t]
    if t.startswith("ال") and len(t) > 3:
        bases.append(t[2:])
    if t.startswith("وال") and len(t) > 4:
        bases.append(t[3:])
    if t.startswith("بال") and len(t) > 4:
        bases.append(t[3:])
    if t.startswith("لل") and len(t) > 3:
        bases.append(t[2:])
    for base in list(bases):
        add(base)
        # تنوين نصب: ألف أخيرة على نكرة
        if base.endswith("ا") and len(base) >= 4 \
                and not base.startswith("ال"):
            add(base[:-1])
        # تأنيث ية/ه: بنفسجيه←بنفسجي، خاله تبقى كما هي أيضًا
        if base.endswith("يه") and len(base) >= 4:
            add(base[:-1])
        # ضمائر ملكية بشرط جذع لا يقل عن حرفين
        for suf in _POSSESSIVE:
            if base.endswith(suf) and len(base) - len(suf) >= 2:
                stem = base[:-len(suf)]
                # خالتي/والدتي: تي بعد تاء التأنيث ← خاله/
                # والده قبل الجذع المذكر (خال/والد) حتى لا
                # يُقرأ المؤنث مذكرًا فيُحرس مرادفه
                if suf == "تي":
                    add(stem + "ه")
                # زوجتي/ابنتي: ت أصلية في الجذع المؤنث
                if suf == "ي" and stem.endswith("ت"):
                    add(stem[:-1] + "ه")
                add(stem)
    return out


def _slot_of(tok):
    """(خانة, عضو كانن) لأول جذع معروف في المعاجم، أو None."""
    for cand in _stem_candidates(tok):
        canon = _CANON.get(cand, cand)
        if canon in _MEMBER_CLASS:
            return canon
    return None


def _tokens(text):
    sev = _seventh()
    ret = sev._sixth()._fifth()._after()._hybrid()._retakes()
    return ret.tokens(text)


def _aligned_substitutions(ta, tb):
    """محاذاة كلمات DP: أزواج الاستبدال 1-1 فقط، حتى لا
    تتقاطع كلمات مختلفة متجاورة (نافذة غرفتي/شباك حجرتي:
    كل زوج مرادف كانن فلا حارس)."""
    na = [_norm_raw(t) for t in ta]
    nb = [_norm_raw(t) for t in tb]
    sa = [_slot_of(t) for t in ta]
    sb = [_slot_of(t) for t in tb]

    def same(i, j):
        return na[i] == nb[j] or (sa[i] and sa[i] == sb[j])

    n, m = len(ta), len(tb)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i
    for j in range(1, m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            dp[i][j] = min(
                dp[i - 1][j] + 1, dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + (0 if same(i - 1, j - 1)
                                    else 1))
    subs, i, j = [], n, m
    while i > 0 and j > 0:
        if dp[i][j] == dp[i - 1][j - 1] + (
                0 if same(i - 1, j - 1) else 1):
            if not same(i - 1, j - 1):
                subs.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif dp[i][j] == dp[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    return list(reversed(subs))


def _raw_slot_guard(text_a, text_b):
    """حارس خانة خام: عضوان مختلفان من خانة واحدة في موضع
    استبدال محاذٍ 1-1. يرجع (خانة, عضو_أ, عضو_ب, كلمة_أ,
    كلمة_ب) أو None."""
    ta, tb = _tokens(text_a), _tokens(text_b)
    for i, j in _aligned_substitutions(ta, tb):
        sa, sb = _slot_of(ta[i]), _slot_of(tb[j])
        if not sa or not sb or sa == sb:
            continue
        shared = _MEMBER_CLASS.get(sa, set()) \
            & _MEMBER_CLASS.get(sb, set())
        if shared:
            return (sorted(shared)[0], sa, sb, ta[i], tb[j])
    return None


def _identical_concept_rescue(text_a, text_b, base):
    """مفاهيم متطابقة واختلاف الخام مرادف/ضمير فقط."""
    la, lb = base.get("concepts_a"), base.get("concepts_b")
    if not la or la != lb or len(la) < 2:
        return False
    if base.get("incomplete_first"):
        return False
    ta, tb = _tokens(text_a), _tokens(text_b)
    na = {_norm_raw(t) for t in ta}
    nb = {_norm_raw(t) for t in tb}
    diff = (na - nb) | (nb - na)
    if diff & _NEGATION or diff & _NUMBERS:
        return False
    # كل كلمة مختلفة يجب أن تكون عضو خانة كاننه موجود في
    # الطرف الآخر (مرادف/ضمير ملكية للعضو نفسه)
    slots_a = {_slot_of(t) for t in ta} - {None}
    slots_b = {_slot_of(t) for t in tb} - {None}
    for t in ta:
        if _norm_raw(t) in na - nb:
            s = _slot_of(t)
            if not s or s not in slots_b:
                return False
    for t in tb:
        if _norm_raw(t) in nb - na:
            s = _slot_of(t)
            if not s or s not in slots_a:
                return False
    return True


def pair_similarity_eighth(text_a, text_b):
    base = _seventh().pair_similarity_seventh(text_a, text_b)
    score = base["score"]
    guards = list(base.get("guards", []))
    notes = list(base.get("notes", []))
    slot = None
    contain = base.get("containment_sixth", 0.0)
    shared = base.get("shared_concepts", [])
    incomplete = base.get("incomplete_first", False)
    ret = _seventh()._sixth()._fifth()._after()._hybrid() \
        ._retakes()
    v3 = _seventh()._v3()
    restart = any(t in v3.RESTART_MARKERS
                  for t in ret.tokens(text_b)[:3])
    if contain >= 0.45 and len(shared) >= 2 \
            and not incomplete and not restart:
        slot = _raw_slot_guard(text_a, text_b)
    if slot:
        cls, sa, sb, wa, wb = slot
        if score > 0.50:
            score = 0.50
        guards.append(
            f"استبدال خانة {cls} على الكلمات الخام (ثامن): "
            f"{wa}({sa}) مقابل {wb}({sb}) — حدث مختلف رغم "
            "تشابه الإطار")
    elif _identical_concept_rescue(text_a, text_b, base):
        if score < 0.92:
            score = 0.92
            notes.append(
                "مفاهيم متطابقة واختلاف الخام مرادف/ضمير "
                "ملكية للعضو نفسه (ثامن): لا عقوبة باقية")
    return {**base, "score": round(score, 4),
            "score_seventh": base["score"],
            "guards": guards, "notes": notes,
            "raw_slot_guard": list(slot) if slot else None,
            "severe_penalty": bool(guards),
            "eighth_candidate": True,
            "component": "pair_similarity_seventh+raw_slot_guard",
            "auto_delete": False, "auto_apply": False}


# =====================================================================
# 2) كشف محاولات ثامن (منطق السادس بتشابه الثامن)
# =====================================================================
def detect_retakes_eighth(sentences, max_gap=6.0, likely=0.55,
                          review=0.42):
    sev = _seventh()
    sixth = sev._sixth()
    fifth = sixth._fifth()
    hyb = fifth._after()._hybrid()
    v3, ret = hyb._v3(), hyb._retakes()
    sents = ret._clean_sentences(sentences)
    proposals, flags, proposed = [], [], set()

    def entry(i, j, sim, gap, kind, conf, reason):
        a, b = sents[i], sents[j]
        return {"first_index": i, "second_index": j, "type": kind,
                "action": "propose_cut",
                "cut": {"start": round(a["start"], 3),
                        "end": round(a["end"], 3)},
                "first": {"start": round(a["start"], 3),
                          "end": round(a["end"], 3),
                          "text": a["text"]},
                "second": {"start": round(b["start"], 3),
                           "end": round(b["end"], 3),
                           "text": b["text"]},
                "gap_seconds": round(gap, 3), "similarity": sim,
                "confidence": round(conf, 3), "reason": reason,
                "keep": "الأخيرة", "auto_delete": False,
                "auto_apply": False,
                "needs_human_approval": True,
                "eighth_candidate": True}

    pairs = [(i, i + 1) for i in range(len(sents) - 1)]
    for i in range(len(sents) - 2):
        mid = sents[i + 1]["text"]
        if fifth._is_interjection_fifth(mid) \
                or v3._is_interjection(mid, ret):
            pairs.append((i, i + 2))
        elif len(ret.tokens(mid)) <= 3:
            sim = pair_similarity_eighth(sents[i]["text"],
                                         sents[i + 2]["text"])
            if sim["incomplete_first"] \
                    or sim["prefix_incomplete"]:
                pairs.append((i, i + 2))
    for i, j in sorted(set(pairs)):
        if i in proposed:
            continue
        a, b = sents[i], sents[j]
        if len(ret.content_stems(a["text"])) < 2:
            continue
        gap = b["start"] - a["end"]
        sim = pair_similarity_eighth(a["text"], b["text"])
        skip = j - i - 1
        if gap <= max_gap and (sim["score"] >= likely or (
                sim["prefix_incomplete"]
                and sim["score"] >= review)):
            conf = min(0.97, 0.55 + 0.45 * sim["score"]
                       - 0.02 * max(0.0, gap - 1.0) - 0.03 * skip)
            if sim["prefix_incomplete"] \
                    or sim["incomplete_first"]:
                conf = max(conf, 0.85)
            kind = ("محاولة ناقصة" if sim["incomplete_first"]
                    else "محاولة معادة باعتراض" if skip
                    else "محاولة معادة")
            proposals.append(entry(
                i, j, sim, gap, kind, conf,
                "نفس المعنى في محاولة تالية قريبة (مرشح "
                "ثامن)؛ تُبقى الأخيرة"
                + ("؛ بينهما اعتراض قصير يُراجع مع القص"
                   if skip else "")))
            proposed.add(i)
        elif j == i + 1 and gap <= max_gap \
                and sim["score"] >= review:
            e = entry(i, j, sim, gap, "تشابه يستحق مراجعة",
                      sim["score"],
                      "تشابه متوسط أو حارس استبدال/تكملة/شخص؛ "
                      "قد تكون تكملة أو حدثًا مختلفًا")
            e["action"] = "review"
            e.pop("cut", None)
            flags.append(e)
    try:
        old = ret.detect_retakes(sents, max_gap=max_gap)
        old_props = old[0] if isinstance(old, tuple) \
            else old.get("proposals", [])
        for p in old_props:
            if p.get("first_index") == p.get("second_index") \
                    and p.get("action") == "propose_cut":
                p = dict(p)
                p["auto_delete"] = False
                p["auto_apply"] = False
                p["needs_human_approval"] = True
                p["eighth_candidate"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "eighth_candidate": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


def propose_silence_eighth(samples, sr=16000, min_silence=0.9,
                           keep=0.25):
    spans, meta = _seventh().propose_silence_seventh(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    for span in spans:
        if isinstance(span, dict):
            span["auto_delete"] = False
            span["auto_apply"] = False
            span["needs_human_approval"] = True
    return spans, {**meta, "eighth_candidate": True,
                   "component": "propose_silence_seventh",
                   "auto_delete": False, "auto_apply": False}


# =====================================================================
# 3) محاذاة ثامنة: بلا مراسٍ سابع حرفيًا؛ بمراسٍ Ga/Gi/Vae بلا V
# =====================================================================
def align_eighth(script_text, samples, anchors=None, sr=16000):
    """محاذاة ثامنة. (words, meta)

    بلا مراسٍ مطابقة: محاذاة السابع حرفيًا. بمراسٍ مطابقة
    جملةً جملة: مرشحون مرّساة فقط Ga (حارس بمراسٍ) وGi
    (حارس بنوافذ جزر) وVae (جزر منظّفة بمراسٍ)، بلا V
    غير المرّساة، وإجماع وسيطي ثلاثي لكل كلمة مع حارس
    شذوذ 0.25ث يرجع لـGa. أي فشل = رجوع معلن لمحاذاة السابع
    بمراسٍ (لا رجوع صامت)."""
    sev = _seventh()
    samples = np.asarray(samples, dtype=np.float64)
    duration = len(samples) / sr
    sentences = sev._sentences_of(script_text)
    script_words = [w.replace("**", "")
                    for w in str(script_text).split()]
    anchors_ok = None
    if anchors:
        anchor_words = []
        for a in anchors:
            anchor_words += [w.replace("**", "")
                             for w in str(a.get("text", "")).split()]
        if anchor_words == script_words and all(
                float(a["end"]) > float(a["start"])
                for a in anchors) \
                and len(anchors) == len(sentences):
            anchors_ok = anchors
    if not anchors_ok:
        words, meta = sev.align_seventh(
            script_text, samples, anchors=None, sr=sr)
        return words, {**meta, "eighth_candidate": True,
                       "component": "align_seventh_unanchored",
                       "auto_delete": False,
                       "auto_apply": False}
    real, v3 = sev._realistic(), sev._v3()
    try:
        cand, errors = {}, {}

        def add(name, fn):
            try:
                words = fn()
                if len(words) == len(script_words):
                    cand[name] = words
                else:
                    errors[name] = (f"{len(words)} كلمة مقابل "
                                    f"{len(script_words)}")
            except Exception as exc:
                errors[name] = f"{type(exc).__name__}: {exc}"

        add("Ga", lambda: real.align_with_guard(
            script_text, samples, anchors_ext=anchors_ok)[0])

        def _gi():
            _w, vmeta = v3.align_harder(
                script_text, samples, sr=sr)
            ps = vmeta.get("per_sentence") or []
            if len(ps) != len(sentences):
                raise ValueError("نوافذ جزر لا تطابق الجمل")
            island_anchors = [
                {"text": s, "start": p["window"][0],
                 "end": p["window"][1]}
                for s, p in zip(sentences, ps)]
            return real.align_with_guard(
                script_text, samples,
                anchors_ext=island_anchors)[0]

        add("Gi", _gi)
        add("Vae", lambda: v3.align_harder_default(
            script_text,
            real.enhance_for_alignment(samples)[0],
            anchors=anchors_ok, sr=sr)[0])
        if len(cand) < 2:
            raise ValueError(
                f"مرشحون مرّساة متاحون {sorted(cand)} فقط: "
                f"{errors}")
        _ia, islands = sev._island_anchors(
            sentences, samples, sr)
        # إجماع وسيطي مرّساة Ga/Gi/Vae بلا V؛ جملة شاذة
        # (وسيط فرق بدايات >0.25ث بين أي مرشحين) تأخذ
        # Ga المرّساة وحدها فلا يجرّها منهار
        import statistics as _st
        names = [n for n in ("Ga", "Gi", "Vae") if n in cand]
        by = {n: sev._split_by_sentences(cand[n], sentences)
              for n in names}
        words, per_sent = [], []
        for si, sent in enumerate(sentences):
            cands = [by[n][si] for n in names]
            agrees = [sev._meddiff(cands[i], cands[j])
                      for i in range(len(cands))
                      for j in range(i + 1, len(cands))]
            if agrees and max(agrees) > 0.25 and "Ga" in by:
                chosen, pick = by["Ga"][si], "Ga_outlier_guard"
            elif len(cands) >= 3:
                chosen = [{
                    "word": cands[0][i]["word"],
                    "start": round(_st.median(
                        [c[i]["start"] for c in cands]), 3),
                    "end": round(_st.median(
                        [c[i]["end"] for c in cands]), 3)}
                    for i in range(len(cands[0]))]
                pick = "median3_anchored"
            elif len(cands) == 2:
                chosen = sev._blend(cands[0], cands[1], 0.5)
                pick = "mean2_anchored"
            else:
                chosen, pick = cands[0], names[0]
            words += [dict(w, sent=si,
                           source=f"eighth_{pick}",
                           confidence=0.9) for w in chosen]
            per_sent.append({
                "sent": si, "text": sent, "pick": pick,
                "agree_median_s": [round(a, 3)
                                   for a in agrees],
                "words": len(chosen)})
        pre_starts = [w["start"] for w in words]
        words, repair = real._continuous()._spliced() \
            .repair_word_timing(words, duration=duration)
        max_shift = max(
            (abs(w["start"] - p)
             for w, p in zip(words, pre_starts)), default=0.0)
        starts = [w["start"] for w in words]
        if any(b <= a for a, b in zip(starts, starts[1:])):
            raise ValueError("بدايات كلمات غير رتيبة بعد الإصلاح")
        picks = {}
        for p in per_sent:
            picks[p["pick"]] = picks.get(p["pick"], 0) + 1
        meta = {"method": "eighth_anchored_median3_no_unanchored_V",
                "anchors_used": len(anchors_ok),
                "candidates_available": sorted(cand),
                "candidate_errors": errors,
                "islands": len(islands),
                "picks": picks, "per_sentence": per_sent,
                "timing_repair": repair,
                "repair_max_shift_s": round(max_shift, 4)}
    except Exception as exc:
        words, meta = sev.align_seventh(
            script_text, samples, anchors=anchors_ok, sr=sr)
        meta = {**meta,
                "method": "eighth_fallback_align_seventh",
                "fallback_reason": f"{type(exc).__name__}: {exc}"}
    meta.update({
        "eighth_candidate": True,
        "audio_duration": round(duration, 3),
        "forced_aligner_available": False,
        "auto_delete": False, "auto_apply": False,
        "note": "محاذاة ثامنة بمراسٍ: إجماع وسيطي Ga/Gi/Vae "
                "مرّساة فقط بلا V غير المرّساة وحارس شذوذ "
                "0.25ث يرجع لـGa؛ "
                "ليست محاذاة فونيمية ولا توقيت ASR؛ الرجوع "
                "للسابع معلن عند حدوثه"})
    return words, meta


# =====================================================================
# اختبارات ذاتية (بيانات مكشوفة فقط: بوابة السابع المكشوفة
# وأمثلة تعميم قرابة/ألوان/خانات؛ لا بيانات البوابة الجديدة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    # FP السابع المكشوفان يُصلحان بمبدأ عام
    for a, b in [
            ("سمعت صوت خالي يناديني من الحوش",
             "سمعت صوت عمي يناديني من الحوش"),
            ("كان لون السماء بنفسجي",
             "كان لون السماء برتقالي")]:
        h = pair_similarity_eighth(a, b)
        chk(f"exposed_seventh_fp_fixed:{a[:18]}",
            h["score"] < 0.55 and h["raw_slot_guard"], h)
    # تعميم قرابة بضمائر ملكية وأصهار
    for a, b in [
            ("رجعت خالتي إلى البيت بدري",
             "رجعت عمتي إلى البيت بدري"),
            ("سمعت صوت جدي يناديني من المجلس",
             "سمعت صوت جدتي تناديني من المجلس"),
            ("وصل صهري إلى الحوش قبل المغرب",
             "وصل سلفي إلى الحوش قبل المغرب"),
            ("شفت حماتي عند باب المطبخ",
             "شفت كنتي عند باب المطبخ"),
            ("ناديت أخوي من عند السور",
             "ناديت أختي من عند السور")]:
        h = pair_similarity_eighth(a, b)
        chk(f"kinship_guard:{a[:18]}",
            h["score"] < 0.55 and h["guards"], h)
    # تعميم ألوان مشتقة ومؤنثة
    for a, b in [
            ("كان لون الباب فيروزي",
             "كان لون الباب عنابي"),
            ("لبست ثوبا ورديا ورحت",
             "لبست ثوبا كحليا ورحت"),
            ("صارت السماء ذهبية عند الغروب",
             "صارت السماء فضية عند الغروب"),
            ("شفت سيارة حمراء عند الباب",
             "شفت سيارة زرقاء عند الباب"),
            ("كان لون الستارة بيج",
             "كان لون الستارة زيتي")]:
        h = pair_similarity_eighth(a, b)
        chk(f"color_guard:{a[:18]}",
            h["score"] < 0.55 and h["raw_slot_guard"], h)
    # خانات أخرى موسّعة
    for a, b in [
            ("وقفت عند المنارة أنتظر أخوي",
             "وقفت عند الميناء أنتظر أخوي"),
            ("حملت منظارا صغيرا وطلعت",
             "حملت تلسكوبا صغيرا وطلعت"),
            ("شربت عصير برتقال بعد الفطور",
             "شربت عصير ليمون بعد الفطور")]:
        h = pair_similarity_eighth(a, b)
        chk(f"slot_guard:{a[:18]}",
            h["score"] < 0.55 and h["raw_slot_guard"], h)
    # مرادفات كانن لا تُحرس (لا FN)
    for a, b in [
            ("سمعت صوت أبي يناديني من الحوش",
             "سمعت صوت والدي يناديني من الحوش"),
            ("رجعت أمي إلى البيت بدري",
             "رجعت والدتي إلى البيت بدري"),
            ("شفت جوادا أبيض عند البئر",
             "شفت حصانا أبيض عند البئر"),
            ("حملت شنطة ثقيلة إلى السيارة",
             "شلت حقيبة ثقيلة إلى السيارة"),
            ("جلست في المكتبة جنب الشباك",
             "قعدت في المكتبة قرب النافذة")]:
        h = pair_similarity_eighth(a, b)
        chk(f"synonym_not_guarded:{a[:18]}",
            h["score"] >= 0.55 and not h["raw_slot_guard"], h)
    # نفي بمفاهيم متطابقة لا يُنقَذ
    h = pair_similarity_eighth("ما دخلت القبو ذيك الليلة",
                               "دخلت القبو ذيك الليلة")
    chk("negation_not_rescued", h["score"] < 0.55, h)

    # بوابة السابع المكشوفة: أزواج وخطط بلا تراجع، وFP
    # الموروثان مصلحان (أزواج TP18/FP0، خطط مرصد FP0)
    gate_seventh = _load("eighth_gate_seventh",
                         "بوابة-مرشح-hybrid-السابع.py")

    def metrics(pairs, fn):
        tp = fp = fn_ = tn = sev = 0
        for a, b, t, s in pairs:
            p = fn(a, b)["score"] >= 0.55
            tp += p and t
            fp += p and not t
            sev += p and not t and s
            fn_ += (not p) and t
            tn += (not p) and not t
        return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn,
                "severe_fp": sev}

    m = metrics(gate_seventh.GATE_PAIRS,
                pair_similarity_eighth)
    chk("exposed_seventh_gate_pairs_fixed",
        m == {"tp": 18, "fp": 0, "fn": 0, "tn": 18,
              "severe_fp": 0}, m)

    def plan_sents(spec):
        sents_out, t = [], spec["lead"]
        for text, _label, gap in spec["plan"]:
            dur = max(0.8, 0.35 * len(text.split()))
            sents_out.append({"start": round(t, 3),
                              "end": round(t + dur, 3),
                              "text": text})
            t += dur + gap
        return sents_out

    for name, spec in gate_seventh.GATE_PLANS.items():
        det = detect_retakes_eighth(plan_sents(spec))
        proposed = sorted(p["first_index"]
                          for p in det["proposals"])
        expected = [i for i, (_t, label, _g)
                    in enumerate(spec["plan"])
                    if label == "propose_cut_retake"]
        chk(f"exposed_seventh_plan_fixed:{name}",
            proposed == expected
            and not det["auto_delete"]
            and not det["auto_apply"],
            {"expected": expected, "proposed": proposed})
    # محاذاة مراسٍ على خطط السابع المكشوفة الأربع: قبل/بعد
    sev = _seventh()
    v3, real = sev._v3(), sev._realistic()
    anchored = {}
    for name, spec in gate_seventh.GATE_PLANS.items():
        ev = v3.evaluate_plan(spec["plan"], spec["seed"],
                              lead=spec["lead"], label=name)
        data = ev["_data"]
        utts, ref = data["utterances"], data["words_ref"]
        script = "\n".join(u["text"] for u in utts)
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        seventh_aw, _sm = sev.align_seventh(
            script, data["realistic"], anchors=anchors)
        eighth_aw, eighth_meta = align_eighth(
            script, data["realistic"], anchors=anchors)
        anchored[name] = {
            "seventh": real.timing_metrics(
                seventh_aw, ref)["mae_start_s"],
            "eighth": real.timing_metrics(
                eighth_aw, ref)["mae_start_s"],
            "method": eighth_meta["method"],
            "picks": eighth_meta.get("picks")}
    mean7 = sum(v["seventh"] for v in anchored.values()) / 4
    mean8 = sum(v["eighth"] for v in anchored.values()) / 4
    chk("exposed_anchored_mean_improved_no_fallback",
        mean8 < mean7 and all(
            "fallback" not in v["method"]
            for v in anchored.values()),
        {"mean_seventh": round(mean7, 4),
         "mean_eighth": round(mean8, 4), "plans": anchored})
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_anchored": anchored,
            "exposed_anchored_mean": {
                "seventh": round(mean7, 4),
                "eighth": round(mean8, 4)}}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("اختبار", "test"):
        res = run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if argv[0] in ("محاولات", "retakes") and len(argv) >= 2:
        with open(argv[1], encoding="utf-8") as f:
            sents = json.load(f)
        if isinstance(sents, dict):
            sents = sents.get("sentences") \
                or sents.get("utterances") or []
        print(json.dumps(detect_retakes_eighth(sents),
                         ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
