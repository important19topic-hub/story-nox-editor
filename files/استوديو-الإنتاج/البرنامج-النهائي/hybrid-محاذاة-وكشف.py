#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hybrid-محاذاة-وكشف.py — مرشّح hybrid يجمع القائم الافتراضي وv3
باختيار/دمج بثقة معلنة، للمحاذاة وكشف المحاولات المعادة.

الخلفية المقاسة (بوابة-تعميم-v3.py، نتائج-بوابة-تعميم-v3.json):
v3 فشل بوابته (7/19 فاشلة): محاولات خطط FN=1 وأزواج FP شديدة=2
(استبدال شيء مفتاح/سكين وطقس مطر/صحو)، محاذاة بلا مراسٍ MAE
متوسط أفضل من القائم لكن within100 أسوأ بكثير (0.6175 مقابل
0.7412) وأسوأ خطة 0.0995ث، وبمراسٍ أسوأ بكثير من القائم
(0.113 مقابل 0.0512ث). فلم يُفرض v3 وبقي اختياريًا خلف --v3.

تصميم hybrid (ضُبط على بيانات قديمة فقط: خطط dev/heldout/
original في تدريب-واقعي-أصعب.py وخطط/أزواج بوابة v3 بعد أن
صارت مكشوفة؛ بوابة hybrid في بوابة-تعميم-hybrid.py ببيانات
محتجزة جديدة تمامًا لم تُستخدم في الضبط):

محاذاة بلا مراسٍ — لكل جملة:
  G = align_with_guard (القائم الافتراضي)، V = align_harder
  robust (v3 جزر كلام+تدفق). إن اتفقا (وسيط فرق البدايات
  <=0.05ث) دُمجا 0.7G+0.3V. وإلا اختير بدرجة معلنة:
  تغطية الجملة لجزر كلام v3 ناقص انحراف سرعتها (حرف/ثانية)
  عن وسيط سرعة جمل V في نفس المقطع؛ التعادل للقائم.
  على بيانات الضبط السبع: MAE متوسط 0.0589 وأسوأ 0.0867
  وwithin100 ‏0.780، مقابل قائم 0.0922/0.1714/0.739 وv3
  ‏0.0779/0.0995/0.661 — يتفوق على كليهما في الثلاثة هناك.

محاذاة بمراسٍ — لكل جملة:
  Ga = حارس بمراسٍ (القائم)، Gi = حارس بمراسٍ نوافذ جزر v3،
  Vae = v3 بمراسٍ على صوت منظّف للمحاذاة فقط. إن اتفق Gi وVae
  مع Ga (وسيط فرق <=0.08ث لكل منهما) أُخذ وسيط الكلمات
  الثلاثة، وإلا بقي Ga وحده (v3 بمراسٍ وحده كارثي أحيانًا:
  أسوأ 0.2047ث على الضبط). ضبط: 0.0523/0.0748/0.812 مقابل
  قائم 0.0550/0.0782/0.803.

كشف محاولات — pair_similarity_hybrid فوق v3:
  - مرادفات عربية عامة موسّعة (نور/ضوء، عين/عيون، لمع/برق،
    مصباح/كشاف، درج/سلم...) ترفع الدرجة بأدلة مفاهيم فقط
    حين لا عقوبة شديدة والفروق صغيرة (تكملة بمحتوى كثير
    لا تُرفع).
  - احتواء كامل: مفاهيم الأولى كلها في الثانية وإكمال قصير
    (<=3 مفاهيم) بلا عقوبة شديدة = محاولة مكتملة.
  - حارس استبدال خانة: فروق الطرفين من نفس الفئة الدلالية
    (شيء/طقس/شخص/مكان/حيوان/لون/اتجاه/جسم/زمن/مركبة/طعام)
    مع احتواء عالٍ ولا قطع ولا علامة إعادة = حدث مختلف
    رغم تشابه الإطار، تُسقّف الدرجة عند 0.50 (مراجعة).
  - تضاد موسّع (مطر/صحو، قوي/هادئ، فوق/تحت...) بنمط قطبية
    مختلف يُسقّف عند 0.50، وعقوبة v3 الشديدة تُسقّف 0.52.
  على أزواج الضبط (131 زوجًا: محتجزة v3 + بوابة v3 + موسومة
  القائم + متجاورات الخطط): TP52 FP0 FN0 TN79 مقابل v3
  ‏TP50 FP3 FN2 وقائم TP39 FP4 FN13. رقم ضبط لا تعميم؛
  الحكم لبوابة hybrid المحتجزة.

قص الصمت: مكوّن v3 كما هو (نجح في بوابته 12/12 أكل كلام 0)
يُعاد تصديره propose_silence_hybrid وتفحصه بوابة hybrid
لعدم التراجع.

كل النواتج اقتراحات فقط: auto_delete=False واعتماد بشري،
إبقاء المحاولة الأخيرة، لا حذف آلي ولا نشر ولا مدفوع ولا
B-roll ولا ثري دي. لا يُفرض hybrid افتراضيًا إلا إن نجح
بوابة-تعميم-hybrid.py؛ الدمج في برنامج.py للمنسق.

واجهة:
  pair_similarity_hybrid(a, b) -> dict
  detect_retakes_hybrid(sentences) -> {proposals, review_flags}
  align_hybrid(script_text, samples, anchors=None) -> (words, meta)
  align_hybrid_default(...) نفس عقد align_harder_default
  propose_silence_hybrid(samples) -> (spans, meta)
  run_tests() -> dict
CLI: اختبار | محاولات <تفريغ.json> | محاذاة <wav> <سكربت.txt>
حدود: فورمانت مركّب معلوم التوقيت ليس راويًا بشريًا؛ معجم
يدوي بلا تضمين دلالي؛ محاذاة بلا نموذج فونيمي؛ لا سماع بشري
ولا فحص هاتف، غير جاهز لاعتماد نشر.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_hybrid", "detect_retakes_hybrid",
           "align_hybrid", "align_hybrid_default",
           "propose_silence_hybrid", "concepts_hybrid",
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


def _v3():
    return _load("hybrid_v3", "تدريب-واقعي-أصعب.py")


def _retakes():
    return _v3()._retakes()


def _realistic():
    return _v3()._realistic()


# =====================================================================
# 1) كشف محاولات hybrid
# =====================================================================
# مرادفات عامة (مفاهيم بعد تجذير القائم/v3) — لا تدمج أضدادًا
# ولا فروقًا شديدة (أخ/أخت، جد/جدة، أم/أب، فوق/تحت تبقى مختلفة)
_SYN_GROUPS = [
    ["نور", "ضوء", "ضوا"], ["عين", "عيون", "عيو"],
    ["لمع", "تلمع", "برق", "تبرق", "يبرق"],
    ["بدر", "مبكر"], ["انتظار", "است", "استنى"],
    ["يردد", "اعاده", "يكرر", "تكرار"],
    ["تحت", "اسفل"], ["فوق", "اعلى"], ["صوب", "نحو", "جهه"],
    ["قدام", "امام"], ["ورا", "خلف"], ["داخل", "جوا"],
    ["خارج", "برا"], ["مصباح", "كشاف", "فانوس"],
    ["وجد", "جده"], ["كان", "صار"], ["سمع", "وصول"],
    ["همس", "وشوش"], ["طرق", "دق", "خبط"],
    ["جدار", "حايط", "حيط"], ["باب", "بوابه"],
    ["سياره", "عربيه"], ["طريق", "شارع", "درب"],
    ["سكن", "نتقل"], ["ارفع", "رفع"],
    ["اقفل", "مقفل", "مسكر", "مغلق", "اغلق", "قفل"],
    ["مكسور", "محطم"], ["ميا", "ماء"], ["هارب", "اهرب", "هرب"],
    ["خوف", "رعب", "فزع", "ارتعب"], ["بكاء", "نحيب"],
    ["صراخ", "صياح"], ["نوم", "رقاد"], ["صحي", "استيقاظ"],
    ["قعد", "جلوس"], ["وقف", "توقف"], ["طاح", "سقط", "وقع"],
    ["كسر", "حطم"], ["ظلام", "عتمه"], ["ظل", "خيال"],
    ["قبو", "بدروم"], ["حجره", "غرفه"], ["بيت", "دار", "منزل"],
    ["جوال", "هاتف", "تلفون"], ["كنب", "اريك"],
    ["شباك", "نافذه"], ["مراه", "مرايه"], ["حوش", "فناء"],
    ["سطح", "سقف"], ["درج", "سلم"], ["صعود", "طلوع"],
    ["نزول", "هبوط"], ["ركض", "جري"], ["مشي", "ذهاب", "سير"],
    ["رجوع", "عوده"], ["دخول", "ولوج"], ["قدم", "خطوات"],
    ["طفل", "صغير", "ولد"], ["بنت", "فتاه"],
    ["رجل", "شخص"], ["امراه", "حرمه"], ["جار", "جيران"],
    ["والد", "اب"], ["والده", "ام"],
    ["مغرب", "غروب"], ["فجر", "صبح"],
    ["بسرعه", "عجله"], ["بطء", "مهل", "هدوء"],
    ["فجاه", "بغته"], ["تمام", "كليا"], ["وحيد", "وحدي"],
    ["قريب", "قرب", "جنب"], ["كبير", "ضخم"],
    ["قديم", "عتيق"], ["جديد", "حديث"], ["قوه", "شده"],
    ["حراره", "حر"], ["برد", "بروده"], ["مطر", "شتاء"],
    ["ريح", "هوا", "هواء"], ["غيم", "سحاب"],
    ["حاول", "جرب"], ["بدا", "شرع"], ["انتهى", "خلص"],
    ["استمر", "واصل"], ["اقترب", "دنا"], ["وصل", "بلغ"],
    ["غادر", "رحل"], ["كرس", "مقعد"], ["طاوله", "ميز"],
    ["سرير", "تخت"], ["سكي", "خنجر"], ["حبل", "سلك"],
    ["صوره", "لوحه"], ["رسايل", "خطاب"], ["قط", "هر"],
    ["حصان", "فرس"], ["جمل", "بعير"], ["حيه", "ثعبان", "افعى"],
    ["حديقه", "بستان"], ["قريه", "ضيعه"], ["مزرعه", "حقل"],
    ["محطه", "موقف"], ["اكل", "تناول"],
    ["بحث", "دور"], ["نظر", "طالع"], ["قام", "نهض"],
    ["نام", "رقد"], ["ضحك", "قهقه"], ["بكى", "نحب"],
    ["ساكت", "صامت"], ["صوت", "حس"], ["كلام", "حديث"],
    ["سر", "خفاء"], ["ظاهر", "واضح"], ["غامض", "مبهم"],
]
_SYNMAP = {}
for _grp in _SYN_GROUPS:
    for _w in _grp:
        _SYNMAP[_w] = _grp[0]

# فئات خانة دلالية: استبدال داخلها مع إطار شبه متطابق = حدث آخر
_SLOT_CLASSES = {
    "شيء": {"سكين", "طاول", "ستار", "رسال", "ساع", "حقيب", "نظار", "سلسل", "شمع", "لاع", "ملعق", "مروح", "ثلاج", "غسال", "مفتاح", "سكي", "كرس", "طاوله", "صندوق", "مراه",
            "هاتف", "مصباح", "حبل", "سجاده", "ستاره", "صوره", "رسايل",
            "كتاب", "باب", "نافذه", "سرير", "كنب", "تلفز",
            "ساعه", "قفل", "مقص", "حجر", "خشب", "زجاج",
            "حديد", "ورق", "قلم", "حقيبه", "ملابس", "ثوب",
            "حذاء", "نظاره", "خاتم", "سلسله", "عصا", "شمعه",
            "ولاعه", "طبق", "كوب", "ابريق", "قدر", "ملعقه",
            "مروحه", "ثلاجه", "غساله", "فرن", "مكيف", "سخان"},
    "طقس": {"عاصف", "مطر", "صحو", "ريح", "غيم", "ثلج", "حر", "برد",
            "رعد", "ضباب", "عاصفه", "شمس", "قمر", "رطوبه"},
    "شخص": {"شرط", "اخ", "اخت", "ام", "اب", "جد", "جده", "رجل",
            "امراه", "طفل", "جار", "صديق", "بنت", "شيخ",
            "عجوز", "شاب", "زوجه", "زوج", "ابن", "ابنه",
            "عم", "خال", "عمه", "خاله", "طبيب", "شرطي",
            "معلم", "سايق", "حارس"},
    "مكان": {"مستشفي", "حديق", "غاب", "مدين", "مقبر", "غرفه", "مطبخ", "مجلس", "حمام", "سطح", "قبو",
             "حوش", "شارع", "قريه", "مزرعه", "محطه", "شقه",
             "بير", "سوق", "مدرسه", "مسجد", "مستشفى",
             "حديقه", "غابه", "جبل", "وادي", "بحر", "نهر",
             "صحراء", "مدينه", "حي", "مخزن", "مكتب", "سجن",
             "قصر", "كوخ", "خيمه", "مقبره", "جسر", "نفق",
             "كهف", "مطار", "ميناء", "فندق", "مطعم"},
    "حيوان": {"جمله", "بوم", "عنكبو", "بقر", "كلب", "قط", "حصان", "جمل", "ذيب", "ثعلب",
              "طير", "غراب", "بومه", "حيه", "عقرب",
              "عنكبوت", "فار", "خروف", "بقره", "حمار",
              "اسد", "نمر", "سمك", "ضفدع"},
    "لون": {"رماد", "ورد", "نفسج", "اسود", "ابيض", "احمر", "ازرق", "اخضر", "اصفر",
            "بني", "رمادي", "وردي", "بنفسجي", "ذهبي", "فضي"},
    "اتجاه": {"دخول", "خروج", "يمين", "يسار", "شمال", "جنوب", "شرق", "غرب",
              "فوق", "تحت", "امام", "خلف", "داخل", "خارج"},
    "جسم": {"شعور", "عنق", "يد", "راس", "عين", "اذن", "انف", "فم", "قلب",
            "صدر", "ظهر", "كتف", "اصبع", "شعر", "وجه", "رقبه"},
    "زمن": {"جمع", "اثن", "ربعاء", "بكر", "جمعه", "سبت", "احد", "اثنين", "ثلاثاء", "اربعاء",
            "خميس", "امس", "يوم", "بكره", "صباح", "مساء",
            "ظهر", "عصر", "مغرب", "فجر", "ليل", "نهار"},
    "مركبه": {"طيار", "سفين", "دراج", "شاحن", "سياره", "قطار", "طياره", "سفينه", "دراجه",
              "باص", "شاحنه", "قارب"},
    "طعام": {"قهو", "خبز", "رز", "لحم", "تمر", "قهوه", "شاي", "ماء",
             "حليب", "سكر", "ملح", "عسل", "جبن", "بيض"},
}
_SLOT_CLASSES = {k: {_SYNMAP.get(x, x) for x in v}
                 for k, v in _SLOT_CLASSES.items()}

_ANTONYMS_H = [("مطر", "صحو"), ("قوه", "هاد"), ("حراره", "برد"),
               ("سريع", "بطء"), ("عالي", "واطي"), ("كبير", "صغير"),
               ("طويل", "قصير"), ("قريب", "بعيد"), ("فوق", "تحت"),
               ("داخل", "خارج"), ("يمين", "يسار"), ("اول", "اخر"),
               ("حي", "ميت"), ("مليان", "فاض"), ("نظيف", "وسخ"),
               ("امن", "خطر"), ("ساكت", "صاخب"), ("نور", "ظلام"),
               ("شغل", "اطفاء"), ("فتح", "مقفل"), ("ضحك", "بكاء"),
               ("قبل", "بعد"), ("دخول", "خروج"), ("نوم", "استيقاظ"),
               ("صمت", "صراخ"), ("رجوع", "ذهاب"), ("خوف", "امان"),
               ("جديد", "قديم"), ("حار", "بارد"), ("شمال", "جنوب"),
               ("شرق", "غرب"), ("صباح", "مساء"), ("ممتلئ", "فارغ")]
_ANTONYMS_H = [(_SYNMAP.get(a, a), _SYNMAP.get(b, b))
               for a, b in _ANTONYMS_H]


def concepts_hybrid(text):
    return [_SYNMAP.get(c, c) for c in _v3().concepts_v3(text)]


# أزواج شخص مؤنث/مذكر على مستوى الكلمة: التجذير يدمج بعضها
# (زوجتي/زوجي، ابنتي/ابني) فيفلت من عقوبات المفاهيم
_PERSON_GENDER_PAIRS = [
    ("زوجت", "زوج"), ("ابنت", "ابن"), ("اخت", "اخ"),
    ("جدت", "جد"), ("خالت", "خال"), ("عمت", "عم"),
    ("بنت", "ولد"), ("فتاه", "فتى"), ("صبيه", "صبي"),
    ("امراه", "رجل"), ("حرمه", "رجل"), ("شيخه", "شيخ"),
    ("معلمه", "معلم"), ("طبيبه", "طبيب"), ("شرطيه", "شرطي"),
    ("حارسه", "حارس"), ("جاره", "جار"), ("صديقه", "صديق"),
    ("عجوزه", "عجوز"), ("شابه", "شاب"),
]


def _person_token_forms(text):
    """جذوع كلمات شخص بعد نزع ضمائر الملكية الشائعة."""
    ret = _retakes()
    forms = set()
    for tok in ret.tokens(text):
        t = tok
        for suf in ("ها", "هم", "كم", "نا", "ي", "ه", "ك"):
            if t.endswith(suf) and len(t) > len(suf) + 2:
                t = t[:-len(suf)]
                break
        forms.add(t)
        forms.add(tok)
    return forms


def pair_similarity_hybrid(text_a, text_b):
    """تشابه hybrid: v3 أساسًا + مرادفات/احتواء رفعًا مشروطًا
    + حارس استبدال خانة وتضاد موسّع وسقف عقوبة شديدة خفضًا.
    يعيد score + score_v3 + score_old + notes معلنة."""
    v3 = _v3()
    ret = _retakes()
    v = v3.pair_similarity_v3(text_a, text_b)
    o = ret.pair_similarity(text_a, text_b)
    ca, cb = set(concepts_hybrid(text_a)), set(concepts_hybrid(text_b))
    shared = ca & cb
    da, db = ca - cb, cb - ca
    contain = len(shared) / min(len(ca), len(cb)) if ca and cb else 0.0
    dice = 2 * len(shared) / (len(ca) + len(cb)) if (ca or cb) else 0.0
    score = v["score"]
    notes, guards = [], []
    severe = bool(v.get("severe_penalty"))
    # رفع بالمرادفات: أدلة مفاهيم فقط، فروق صغيرة، بلا شديدة
    if not severe and len(da) <= 3 and len(db) <= 3:
        concept_score = 0.6 * dice + 0.4 * contain
        if concept_score > score:
            score = min(1.0, 0.5 * score + 0.5 * concept_score + 0.08)
            notes.append(
                f"مرادفات موسعة: dice={dice:.2f} contain={contain:.2f}")
    # احتواء كامل + إكمال قصير = محاولة مكتملة
    if not da and len(shared) >= 3 and 1 <= len(db) <= 3 and not severe:
        if score < 0.60:
            score = 0.60
            notes.append("احتواء كامل للأولى وإكمال قصير في الثانية")
    # حارس استبدال خانة
    trunc = bool(v.get("prefix_incomplete"))
    head_b = ret.tokens(text_b)[:3]
    restart = any(t in v3.RESTART_MARKERS for t in head_b)
    if da and db and contain >= 0.45 and len(shared) >= 2 \
            and not trunc and not restart:
        for cls, members in _SLOT_CLASSES.items():
            if (da & members) and (db & members):
                score = min(score, 0.50)
                guards.append(
                    f"استبدال خانة {cls}: {sorted(da & members)} "
                    f"مقابل {sorted(db & members)} — حدث مختلف "
                    "رغم تشابه الإطار")
                break
    # تضاد موسّع بنمط قطبية مختلف
    for x, y in _ANTONYMS_H:
        pa, pb = (x in ca, y in ca), (x in cb, y in cb)
        if pa != pb and (x in ca or y in ca) and (x in cb or y in cb):
            score = min(score, 0.50)
            guards.append(f"تضاد قطبية موسّع: {x} مقابل {y}")
            break
    # حارس شخص مؤنث/مذكر على مستوى الكلمة
    fa, fb = _person_token_forms(text_a), _person_token_forms(text_b)
    for fem, masc in _PERSON_GENDER_PAIRS:
        if (fem in fa and masc in fb and fem not in fb) or \
                (masc in fa and fem in fb and masc not in fb):
            score = min(score, 0.50)
            guards.append(
                f"اختلاف شخص مؤنث/مذكر: {fem} مقابل {masc}")
            break
    # عقوبة v3 الشديدة لا تتجاوز عتبة الاقتراح أبدًا
    if severe and score > 0.52:
        score = 0.52
        guards.append("سقف عقوبة شديدة من v3")
    return {"score": round(score, 4), "score_v3": v["score"],
            "score_old": o["score"], "dice_hybrid": round(dice, 4),
            "containment_hybrid": round(contain, 4),
            "shared_concepts": sorted(shared),
            "diff_a": sorted(da), "diff_b": sorted(db),
            "notes": notes, "guards": guards,
            "severe_penalty": severe or bool(guards),
            "prefix_incomplete": trunc,
            "penalties_v3": v.get("penalties", []),
            "corrections_v3": v.get("corrections", []),
            "cues_v3": v.get("cues", [])}


def detect_retakes_hybrid(sentences, max_gap=6.0, likely=0.55,
                          review=0.42):
    """اقتراحات قص محاولات hybrid. لا حذف آلي؛ تُبقى الأخيرة.
    نفس هيكل detect_retakes_v3 (متجاورة + اعتراض قصير + إعادة
    داخل الجملة من القائم) بدرجة hybrid وثقة معلنة."""
    v3 = _v3()
    ret = _retakes()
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
                "needs_human_approval": True, "hybrid": True}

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
        sim = pair_similarity_hybrid(a["text"], b["text"])
        skip = j - i - 1
        if gap <= max_gap and (sim["score"] >= likely or (
                sim["prefix_incomplete"] and sim["score"] >= review)):
            conf = min(0.97, 0.55 + 0.45 * sim["score"]
                       - 0.02 * max(0.0, gap - 1.0) - 0.03 * skip)
            if sim["prefix_incomplete"]:
                conf = max(conf, 0.85)
            kind = ("محاولة ناقصة" if sim["prefix_incomplete"]
                    else "محاولة معادة باعتراض" if skip
                    else "محاولة معادة")
            proposals.append(entry(
                i, j, sim, gap, kind, conf,
                "نفس المعنى في محاولة تالية قريبة (hybrid قائم+v3)؛ "
                "تُبقى الأخيرة"
                + ("؛ بينهما اعتراض قصير يُراجع مع القص" if skip
                   else "")))
            proposed.add(i)
        elif j == i + 1 and gap <= max_gap and sim["score"] >= review:
            e = entry(i, j, sim, gap, "تشابه يستحق مراجعة",
                      sim["score"],
                      "تشابه متوسط أو حارس استبدال/تضاد؛ قد تكون "
                      "تكملة أو حدثًا مختلفًا")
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
                p["needs_human_approval"] = True
                p["hybrid"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "needs_human_approval": True,
            "hybrid": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


def propose_silence_hybrid(samples, sr=SR, min_silence=0.9, keep=0.25):
    """قص صمت: مكوّن v3 كما هو (نجح بوابته) بوسم hybrid."""
    spans, meta = _v3().propose_silence_cuts_v3(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    return spans, {**meta, "hybrid": True,
                   "component": "propose_silence_cuts_v3"}


# =====================================================================
# 2) محاذاة hybrid
# =====================================================================
def _sentences_of(script_text):
    sents = [ln.strip() for ln in str(script_text).splitlines()
             if ln.strip()]
    return sents or [str(script_text)]


def _split_by_sentences(words, sentences):
    out, pos = [], 0
    for s in sentences:
        k = len(s.split())
        out.append(words[pos:pos + k])
        pos += k
    return out


def _island_coverage(words, islands):
    if not words:
        return 0.0
    a, b = words[0]["start"], words[-1]["end"]
    if b <= a:
        return 0.0
    return sum(max(0.0, min(b, i["end"]) - max(a, i["start"]))
               for i in islands) / (b - a)


def _cps(words, text):
    if not words:
        return 0.0
    span = max(words[-1]["end"] - words[0]["start"], 0.01)
    return len(text) / span


def _median_abs_start_diff(a, b):
    if not a or len(a) != len(b):
        return 9.9
    return statistics.median(
        [abs(x["start"] - y["start"]) for x, y in zip(a, b)])


def align_hybrid(script_text, samples, anchors=None, sr=SR):
    """محاذاة hybrid باختيار/دمج بثقة لكل جملة. (words, meta)

    بلا مراسٍ: قائم G مقابل v3 ‏V — اتفاق <=0.05ث دمج
    0.7G+0.3V، وإلا اختيار بدرجة تغطية جزر − انحراف سرعة.
    بمراسٍ مطابقة: Ga أساس، ووسيط ثلاثي (Ga/Gi/Vae) عند
    اتفاق <=0.08ث، وإلا Ga وحده. أي فشل مرشّح = رجوع معلن
    للقائم الافتراضي وحده."""
    samples = np.asarray(samples, dtype=np.float64)
    duration = len(samples) / sr
    sentences = _sentences_of(script_text)
    script_words = [w.replace("**", "")
                    for w in str(script_text).split()]
    real, v3 = _realistic(), _v3()
    anchors_ok = None
    if anchors:
        anchor_words = []
        for a in anchors:
            anchor_words += [w.replace("**", "")
                             for w in str(a.get("text", "")).split()]
        if anchor_words == script_words and all(
                float(a["end"]) > float(a["start"]) for a in anchors) \
                and len(anchors) == len(sentences):
            anchors_ok = anchors
    try:
        if anchors_ok:
            words, meta = _align_hybrid_anchored(
                script_text, sentences, samples, anchors_ok, sr)
        else:
            words, meta = _align_hybrid_unanchored(
                script_text, sentences, samples, sr)
        if len(words) != len(script_words):
            raise ValueError(
                f"{len(words)} كلمة مقابل {len(script_words)} في السكربت")
        words, repair = real._continuous()._spliced() \
            .repair_word_timing(words, duration=duration)
        starts = [w["start"] for w in words]
        if any(b <= a for a, b in zip(starts, starts[1:])):
            raise ValueError("بدايات كلمات غير رتيبة بعد الإصلاح")
        meta["timing_repair"] = repair
    except Exception as exc:
        words, gmeta, _det = real.align_with_guard(
            script_text, samples, anchors_ext=anchors_ok)
        meta = {"method": "hybrid_fallback_align_with_guard",
                "fallback_reason": f"{type(exc).__name__}: {exc}",
                "anchors_used": len(anchors_ok or []),
                "guard": gmeta,
                "timing_repair": gmeta.get("timing_repair"),
                "picks": {"guard_fallback": len(sentences)}}
    meta.update({"hybrid": True,
                 "audio_duration": round(duration, 3),
                 "forced_aligner_available": False,
                 "note": "hybrid قائم+v3 باختيار/دمج بثقة معلنة "
                         "لكل جملة؛ ليست محاذاة فونيمية ولا "
                         "توقيت ASR؛ الرجوع للقائم معلن عند حدوثه"})
    return words, meta


def _align_hybrid_unanchored(script_text, sentences, samples, sr):
    real, v3 = _realistic(), _v3()
    guard_words, gmeta, _ = real.align_with_guard(script_text, samples)
    v3_words, vmeta = v3.align_harder(script_text, samples, sr=sr)
    islands, _bursts, _vm = v3.speech_islands(samples, sr)
    g_by = _split_by_sentences(guard_words, sentences)
    v_by = _split_by_sentences(v3_words, sentences)
    if any(len(g) != len(v) for g, v in zip(g_by, v_by)):
        raise ValueError("عدد كلمات المرشحين لا يطابق الجمل")
    med_cps = statistics.median(
        [_cps(v, s) for v, s in zip(v_by, sentences) if v] or [13.0])

    def score(words, text):
        return (_island_coverage(words, islands)
                - abs(math.log(max(_cps(words, text), 1.0) / med_cps)))

    words, per_sent = [], []
    picks = {"guard": 0, "v3_island": 0, "blend_guard_v3": 0}
    for si, (text, g, v) in enumerate(zip(sentences, g_by, v_by)):
        agree = _median_abs_start_diff(g, v)
        sg, sv = score(g, text), score(v, text)
        if agree <= 0.05:
            chosen = [{"word": g[i]["word"],
                       "start": round(0.7 * g[i]["start"]
                                      + 0.3 * v[i]["start"], 3),
                       "end": round(0.7 * g[i]["end"]
                                    + 0.3 * v[i]["end"], 3),
                       "sent": si, "source": "hybrid_blend_guard_v3",
                       "confidence": 0.9} for i in range(len(g))]
            pick = "blend_guard_v3"
            conf = 0.9
            why = "اتفاق القائم وv3: دمج 0.7/0.3"
        elif sv > sg:
            chosen = [dict(w, sent=si, source="hybrid_v3_island")
                      for w in v]
            pick = "v3_island"
            conf = round(min(0.95, 0.55 + 0.8 * (sv - sg)), 3)
            why = "درجة v3 أعلى: تغطية جزر/سرعة أصلح من القائم"
        else:
            chosen = [dict(w, sent=si, source="hybrid_guard")
                      for w in g]
            pick = "guard"
            conf = round(min(0.95, 0.55 + 0.8 * (sg - sv)), 3)
            why = "درجة القائم أعلى أو متعادلة: دقة القائم"
        picks[pick] += 1
        words += chosen
        per_sent.append({"sent": si, "text": text, "pick": pick,
                         "confidence": conf, "why": why,
                         "agree_median_s": round(agree, 3),
                         "score_guard": round(sg, 3),
                         "score_v3": round(sv, 3),
                         "coverage_guard": round(
                             _island_coverage(g, islands), 3),
                         "coverage_v3": round(
                             _island_coverage(v, islands), 3),
                         "words": len(chosen)})
    meta = {"method": "hybrid_guard_v3_unanchored",
            "anchors_used": 0, "picks": picks,
            "per_sentence": per_sent,
            "median_cps_v3": round(med_cps, 2),
            "guard_method": gmeta.get("method"),
            "v3_method": vmeta.get("method")}
    return words, meta


def _align_hybrid_anchored(script_text, sentences, samples, anchors, sr):
    real, v3 = _realistic(), _v3()
    ga_words, gmeta, _ = real.align_with_guard(
        script_text, samples, anchors_ext=anchors)
    # Gi: حارس بمراسٍ نوافذ جزر v3 (من محاذاة v3 بلا مراسٍ)
    v_words, vmeta = v3.align_harder(script_text, samples, sr=sr)
    ps = vmeta.get("per_sentence") or []
    gi_words = None
    if len(ps) == len(sentences):
        island_anchors = [{"text": s, "start": p["window"][0],
                           "end": p["window"][1]}
                          for s, p in zip(sentences, ps)]
        try:
            gi_words, _gm, _ = real.align_with_guard(
                script_text, samples, anchors_ext=island_anchors)
        except Exception:
            gi_words = None
    # Vae: v3 بمراسٍ على صوت منظّف للمحاذاة فقط
    vae_words = None
    try:
        enhanced, _em = real.enhance_for_alignment(samples)
        vae_words, _vam = v3.align_harder_default(
            script_text, enhanced, anchors=anchors, sr=sr)
    except Exception:
        vae_words = None
    ga_by = _split_by_sentences(ga_words, sentences)
    gi_by = _split_by_sentences(gi_words, sentences) \
        if gi_words and len(gi_words) == len(ga_words) else None
    vae_by = _split_by_sentences(vae_words, sentences) \
        if vae_words and len(vae_words) == len(ga_words) else None
    words, per_sent = [], []
    picks = {"guard_anchored": 0, "median3_anchored": 0}
    for si, text in enumerate(sentences):
        ga = ga_by[si]
        cands = [ga]
        agrees = []
        if gi_by and len(gi_by[si]) == len(ga):
            cands.append(gi_by[si])
            agrees.append(_median_abs_start_diff(ga, gi_by[si]))
        if vae_by and len(vae_by[si]) == len(ga):
            cands.append(vae_by[si])
            agrees.append(_median_abs_start_diff(ga, vae_by[si]))
        if len(cands) == 3 and max(agrees) <= 0.08:
            chosen = [{"word": ga[i]["word"],
                       "start": round(statistics.median(
                           [c[i]["start"] for c in cands]), 3),
                       "end": round(statistics.median(
                           [c[i]["end"] for c in cands]), 3),
                       "sent": si, "source": "hybrid_median3_anchored",
                       "confidence": 0.9} for i in range(len(ga))]
            pick, conf = "median3_anchored", 0.9
            why = "اتفاق Ga/Gi/Vae: وسيط كلمات ثلاثي"
        else:
            chosen = [dict(w, sent=si, source="hybrid_guard_anchored")
                      for w in ga]
            pick = "guard_anchored"
            conf = 0.75 if len(cands) == 3 else 0.65
            why = ("اختلاف المرشحين: القائم بمراسٍ وحده أسلم"
                   if len(cands) == 3 else
                   "مرشّح مساعد غير متاح: القائم بمراسٍ")
        picks[pick] += 1
        words += chosen
        per_sent.append({"sent": si, "text": text, "pick": pick,
                         "confidence": conf, "why": why,
                         "agree_median_s": [round(a, 3) for a in agrees],
                         "candidates": len(cands),
                         "words": len(chosen)})
    meta = {"method": "hybrid_guard_v3_anchored",
            "anchors_used": len(anchors), "picks": picks,
            "per_sentence": per_sent,
            "guard_method": gmeta.get("method"),
            "v3_method": vmeta.get("method"),
            "gi_available": gi_by is not None,
            "vae_available": vae_by is not None}
    return words, meta


def align_hybrid_default(script_text, samples, anchors=None, sr=SR):
    """مرشّح افتراضي hybrid لمسار --align-script (يُبوَّب قبل
    الفرض؛ لا يُستخدم افتراضيًا إلا بعد نجاح بوابة hybrid).
    نفس عقد align_harder_default: (words, meta)."""
    return align_hybrid(script_text, samples, anchors=anchors, sr=sr)


# =====================================================================
# اختبارات ذاتية (بيانات ضبط قديمة فقط، لا بيانات بوابة hybrid)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:300]})

    # محاولات: فشلا بوابة v3 الشديدان يُحرسان بمبدأ عام
    for a, b in (("لقيت مفتاحا قديما تحت السجادة",
                  "لقيت سكينا قديمة تحت السجادة"),
                 ("كان الجو مطر والهوا قوي",
                  "كان الجو صحو والهوا هادي")):
        h = pair_similarity_hybrid(a, b)
        chk(f"severe_substitution_guarded:{a[:16]}",
            h["score"] < 0.55 and h["guards"], h)
    # FN بوابة v3: احتواء كامل وإكمال قصير
    h = pair_similarity_hybrid("طلعت الدرج وناديت جارنا",
                               "صعدت السلم وناديت جارنا فما فتح الباب")
    chk("subset_completion_proposed", h["score"] >= 0.55, h)
    # مرادفات: عيون تلمع
    h = pair_similarity_hybrid("شفت عيون تلمع في الظلام",
                               "لمحت عيونا تبرق وسط العتمة")
    chk("synonym_paraphrase_proposed", h["score"] >= 0.55, h)
    # تكملة بمحتوى كثير لا تُرفع بالمرادفات
    h = pair_similarity_hybrid(
        "فتحت باب الحوش وطلعت",
        "فتحت باب الحوش وطلعت أركض صوب الشارع وأنا أصرخ")
    chk("continuation_not_raised", h["score"] < 0.55, h)
    # سؤال مقابل خبر لا يتجاوز العتبة
    h = pair_similarity_hybrid("هل سمعت الصوت اللي سمعته",
                               "سمعت الصوت اللي سمعته")
    chk("question_capped", h["score"] < 0.55, h)
    # أزواج ضبط مجمعة: لا تراجع عن v3
    v3, ret = _v3(), _retakes()
    pairs = [(a, b, t) for a, b, t in v3.HELDOUT_PAIRS]
    pairs += [(a, b, t) for a, b, g, t in ret.LABELED_PAIRS if g <= 6]

    def metrics(fn):
        tp = fp = fn_ = tn = 0
        for a, b, t in pairs:
            p = fn(a, b)["score"] >= 0.55
            tp += p and t
            fp += p and not t
            fn_ += (not p) and t
            tn += (not p) and not t
        return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn}
    mh = metrics(pair_similarity_hybrid)
    mv = metrics(v3.pair_similarity_v3)
    chk("tuning_pairs_no_regression_vs_v3",
        mh["tp"] >= mv["tp"] and mh["fp"] <= mv["fp"]
        and mh["fn"] <= mv["fn"], {"hybrid": mh, "v3": mv})
    # اعتراض قصير + لا حذف آلي
    sents = [{"start": 0.0, "end": 2.0,
              "text": "نزلت الدرج ببطء وناديت"},
             {"start": 2.7, "end": 3.2, "text": "لا لحظة"},
             {"start": 3.7, "end": 6.0,
              "text": "نزلت السلم على مهل وناديت أخي فما رد"}]
    det = detect_retakes_hybrid(sents)
    chk("interjection_retake_proposed",
        any(p["first_index"] == 0 and p["second_index"] == 2
            for p in det["proposals"]), det["proposals"])
    chk("no_auto_delete", not det["auto_delete"] and all(
        not p["auto_delete"] and p["needs_human_approval"]
        for p in det["proposals"] + det["review_flags"]))
    # محاذاة على خطة ضبط dev: hybrid لا أسوأ من القائم وv3 معًا
    real = _realistic()
    ev = v3.evaluate_plan(v3.PLAN_DEV, 20261223, lead=1.3, label="dev")
    data = ev.pop("_data")
    ev.pop("_new")
    utts, ref = data["utterances"], data["words_ref"]
    script = "\n".join(u["text"] for u in utts)
    hw, hm = align_hybrid(script, data["realistic"])
    hmae = real.timing_metrics(hw, ref)["mae_start_s"]
    chk("align_unanchored_not_worse_than_both",
        hmae <= max(ev["alignment_before"]["mae_start_s"],
                    ev["alignment_after"]["mae_start_s"]) + 0.005,
        {"hybrid": hmae, "guard": ev["alignment_before"]["mae_start_s"],
         "v3": ev["alignment_after"]["mae_start_s"],
         "picks": hm.get("picks")})
    chk("align_words_count_and_monotonic",
        len(hw) == len(ref) and all(
            b["start"] > a["start"] for a, b in zip(hw, hw[1:])))
    anchors = [{"text": u["text"],
                "start": max(0.0, u["start"] - 0.12),
                "end": u["end"] + 0.30} for u in utts]
    haw, ham = align_hybrid(script, data["realistic"], anchors=anchors)
    ga_words, _gm, _ = real.align_with_guard(
        script, data["realistic"], anchors_ext=anchors)
    hamae = real.timing_metrics(haw, ref)["mae_start_s"]
    gamae = real.timing_metrics(ga_words, ref)["mae_start_s"]
    chk("align_anchored_close_to_guard",
        hamae <= gamae + 0.01,
        {"hybrid": hamae, "guard_anchored": gamae,
         "picks": ham.get("picks")})
    chk("align_no_fallback_on_dev",
        "fallback" not in hm.get("method", "")
        and "fallback" not in ham.get("method", ""),
        [hm.get("method"), ham.get("method")])
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "tuning_pairs": {"hybrid": mh, "v3": mv}}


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
            sents = sents.get("sentences") or sents.get("utterances") or []
        print(json.dumps(detect_retakes_hybrid(sents),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("محاذاة", "align") and len(argv) >= 3:
        real = _realistic()
        samples = np.asarray(
            real._fix().decode_audio_mono_16k(argv[1]), dtype=np.float64)
        with open(argv[2], encoding="utf-8") as f:
            script = f.read()
        words, meta = align_hybrid(script, samples)
        print(json.dumps({"words": words, "meta": meta},
                         ensure_ascii=False, indent=1, default=str))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json> | "
          "محاذاة <wav> <سكربت.txt>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
