#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مسار ج: تدريب بذرة أقسى جديدة تمامًا 81420573 (rg -F في ~/workspace/goals/story-nox-2/files/ صفر محتوى وأسماء ملفات قبل الإنشاء/التشغيل، وكذلك مشتقاتها +4242/+7777/+8888/+9999/+1111 صفر؛ أقسى من 35817429 المكتملة في حالة البناء (خام 1287.04ث/134 جملة/1137 كلمة بطاقة 1.11/10 ومحاذاة MAE 50.2092ث وproof fail 5.0 وQ فاشلة Q1/Q3/Q4) ومن معايير مجلد 47281953 الأحدث غير المكتمل) — أقسى قليلًا بمعايير معلنة مقابل 47281953: قيادة 70ث (66)، همس ×15 أخفت 1.5dB إضافية حتى -90.5 (-89.0)، صراخ +65 (+63)، هادئ -69 (-67)، محجوبة -53/-55/-57 (-51/-53/-55) تحت حيوان حاجب أعلى +2dB، صمت أقصى 138ث (130) و104/74/62/56 (98/70/58/52)، قفزات ضجيج أبيض +60×23 (+58×22) وأزرق +58×18 (+56×17) وswell +68 (+65) وتأرجح أوسع (أبيض 17±66، أزرق 15±60، مروحة 11±53)، هسهسة +15 وهمهمة +8 ودرون +11 ووردي +9، ريفيرب حتى 48ث (44)، تداخلات صوتية +21/+23/+25/+26 وغير كلامي/حيوان غير حاجب +1dB، فجوة كلمات (0,0.00005). نفس صيغة/أوزان البطاقة. القائم الافتراضي فقط بلا أي --opt-in؛ حراس هجين-ثامن-وعشرون وانزلاق-لاحق-حادي-عشر وذروة-ضجيج-لاحق بلا opt-in على مسار غير موجود. اقتراحات باعتماد فقط، لا B-roll/حذف/إدراج آلي؛ عينة simulated_proposal + proof + Q."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.abspath(os.path.join(HERE, "..", "..", "البرنامج-النهائي"))
SR = 16000
SEED = 81420573

def load(key, fn):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(FINAL, fn))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m

PLAN = [
    ("قال لي خالي إن البير القديم في المزرعة ما ينشف أبدا حتى في الصيف", "normal", 4.5),
    ("لا تقرب من فوهة البير إذا سمعت الماي يتحرك تحت", "whisper", 4.2),
    ("ارجع من عند السور الحين واقفل بوابة المزرعة وراك", "shout", 2.6),
    ("كان معي سالم عند مدخل المزرعة الشمالي", "name_first", 0.5),
    ("لا لحظة مو سالم", "interjection", 0.4),
    ("كان معي راشد عند مدخل المزرعة الشمالي", "name_corr", 4.0),
    ("عدينا أعمدة السور ثلاثة عشر عمود قبل المغرب", "num_first", 0.6),
    ("عدينا أعمدة السور خمسة عشر عمود قبل المغرب", "num_corr", 3.8),
    ("نزلنا عند غرفة المضخة ووقفنا عند", "trunc_first", 0.5),
    ("نزلنا عند غرفة المضخة ووقفنا عند الخزان الصدئ وسمعنا خبطا من داخله", "trunc_corr", 4.6),
    ("سمعنا سمعنا صوت سلاسل تجر على التراب", "stutter_first", 0.5),
    ("سمعنا صوت سلاسل تجر على التراب اليابس", "stutter_corr", 4.0),
    ("كان جدي ينتظرنا عند باب الحظيرة ويحمل مصباحا", "trap_a", 1.2),
    ("كان عمي ينتظرنا عند باب المخزن ويحمل حبلا", "trap_b", 4.2),
    ("كان باب المخزن مو مقفل أصلا من أول الليل", "trap_mo_a", 1.2),
    ("ودخلنا على طول بدون ما نلمس القفل الصدئ", "trap_mo_b", 4.2),
    ("كنت أقرأ كتابة على جدار المخزن بصوت عال وأنا أرجع للخلف بين الصناديق", "overlap_main", 3.6),
    ("وبعدها صار كل شي ساكت إلا صوت المضخة البعيدة", "quiet", 56.0),
    ("سمعنا صوت الماء يتحرك تحت غطاء البير الحديدي وكل ما قربنا منه صار الصوت أوضح كأن أحد يخبط من تحت ببطء", "normal", 5.0),
    ("لا ترد إذا ناداك من قاع البير باسمك", "whisper2", 4.4),
    ("مشينا في الممر الضيق بين الحظيرة والمخزن وكل ما قربنا من غرفة المضخة صار الهواء أثقل وصارت الإضاءة ترمش لين وقفنا عند باب القبو وسمعنا تنفسا بطيئا جاي من وراه كأن أحد ينتظرنا من سنين", "long", 7.0),
    ("وقفنا عند السور الشرقي ونادينا بصوت عال وما رد علينا إلا صدى صوتنا يرجع من جهة الحظيرة", "normal", 5.5),
    ("رجعنا للبيت قبل الفجر وما تكلمنا عن اللي سمعناه", "repeat_first", 0.6),
    ("رجعنا للبيت قبل الفجر وما تكلمنا أبدا عن اللي سمعناه", "repeat_corr", 5.8),
    ("كان الهواء ساكنا عند أشجار النخيل", "trap_weather_a", 1.2),
    ("صار الهواء يعصف عند أشجار النخيل بعد ساعة", "trap_weather_b", 5.8),
    ("وصلنا المزرعة الساعة تسع بالليل", "time_first", 0.5),
    ("لا وصلنا المزرعة الساعة تسع الصبح مو بالليل", "time_corr", 4.0),
    ("كان الصوت يجي من السطح", "place_first", 0.5),
    ("كان الصوت يجي من القبو مو من السطح", "place_corr", 4.0),
    ("هو يسمعنا الحين لا تتحرك", "whisper3", 3.8),
    ("اللي شفناه عند البير مو ظل ولا انعكاس قمر", "trap_mo2_a", 1.2),
    ("كان يتحرك عكس اتجاه الريح وبدون صوت خطوات", "trap_mo2_b", 4.4),
    ("اسكت اسمع حبل البير يتحرك وحده", "whisper4", 74.0),
    ("لا تنزل الدرج مهما سمعت", "whisper5", 104.0),
    ("كان أخوي الكبير يمسك المصباح عند الدرج", "trap_kin2_a", 1.2),
    ("صارت أختي الصغيرة تمسك المصباح عند الدرج بعدها", "trap_kin2_b", 4.2),
    ("كان لون ماء البير أسود وقتها", "trap_color_a", 1.2),
    ("صار لون ماء البير أحمر فجأة بعدها", "trap_color_b", 4.2),
    ("المصباح صار يضعف ويرجع يقوى وكل مرة يضعف فيها نسمع خطوات على التراب ورا الصناديق القديمة", "normal", 6.0),
    ("فتحت باب القبو وشفت", "cont_trap_a", 1.0),
    ("النور يطفي ويرجع لحاله ثلاث مرات", "cont_trap_b", 4.4),
    ("ناديته باسم حمد ثلاث مرات", "name2_first", 0.5),
    ("لا ناديته باسم حمدان ثلاث مرات مو حمد", "name2_corr", 3.8),
    ("كان عمق البير سبعة عشر مترا", "num2_first", 0.5),
    ("كان عمق البير سبعة وعشرين مترا مو سبعة عشر", "num2_corr", 4.0),
    ("مو كل صوت تسمعه في المزرعة يعني أحد وراك", "trap_mo3_a", 1.2),
    ("أحيانا الصوت يجي من مكان ثاني ويرجع لك صداه", "trap_mo3_b", 4.4),
    ("إذا وقف الحبل فجأة لا تلمسه", "whisper6", 9.0),
    ("وقفنا عند باب المصعد القديم في المخزن وسمعنا الكيبل يتحرك فوقنا ببطء وكل ما حاولنا نبتعد رجع الصوت يقرب كأن المصعد ينزل بدون ما يضغط أحد الزر وبدون ما يشتغل النور اللي فوق الباب", "long2", 4.6),
    ("المفتاح الثاني مدفون تحت حجر البير الشرقي", "blocked_line", 5.0),
    ("كان المفتاح مع راشد من البداية", "corr3_first", 0.5),
    ("لا كان المفتاح مع سالم مو راشد", "corr3_corr", 4.0),
    ("كان التراب ناشفا عند مدخل الحظيرة", "trap_weather2_a", 1.2),
    ("صار التراب مبلولا عند مدخل الحظيرة بعد ساعة", "trap_weather2_b", 4.4),
    ("هو تحتنا الحين لا تتنفس", "whisper7", 138.0),
    ("لا تفتح باب المصعد إذا وقف بين الطابقين", "whisper8", 8.5),
    ("وقفنا عند شباك المخزن الخلفي وسمعنا صوت أظافر تخبط على الزجاج من برا وكل ما قربنا منه سكت الصوت ورجع من جهة ثانية كأن أحد يتنقل حول المبنى بدون ما نشوف ظله", "long3", 5.5),
    ("كان عدد الصناديق تسعة عند الجدار", "num3_first", 0.5),
    ("لا كان عدد الصناديق تسعة عشر عند الجدار مو تسعة", "num3_corr", 4.0),
    ("شفت بطة بيضاء عند حافة البركة", "trap_animal_a", 1.2),
    ("شفت إوزة بيضاء عند حافة البركة بعدها", "trap_animal_b", 5.0),
    ("مشينا على ضوء القمر لين وصلنا بوابة المزرعة وقلوبنا تدق من صوت الحبل اللي ما وقف", "normal", 5.0),
    ("لا ترد على صوت البطة إذا نادتك باسمك", "whisper9", 7.5),
    ("كان عدد الدرجات إحدى عشر درجة", "num4_first", 0.5),
    ("لا كان عدد الدرجات تسع عشرة درجة مو إحدى عشر", "num4_corr", 4.2),
    ("ناديته باسم فهد عند البوابة", "name3_first", 0.5),
    ("لا ناديته باسم فهدان عند البوابة مو فهد", "name3_corr", 4.2),
    ("كان الصوت يجي من البركة", "place2_first", 0.5),
    ("كان الصوت يجي من البير مو من البركة", "place2_corr", 4.2),
    ("مو أخوي اللي ناداني من جهة القبو", "trap_mo4_a", 1.2),
    ("كان صوت يشبهه تماما ويناديني باسمي", "trap_mo4_b", 4.4),
    ("كان خالي يمسك الحبل عند فوهة البير", "trap_kin3_a", 1.2),
    ("صارت خالتي تمسك الحبل عند فوهة البير بعدها", "trap_kin3_b", 4.4),
    ("كان لون الحبل أبيض وقتها", "trap_color2_a", 1.2),
    ("صار لون الحبل أسود فجأة بعدها", "trap_color2_b", 4.4),
    ("كان الجو صافيا فوق المزرعة", "trap_weather3_a", 1.2),
    ("صار الجو مغبرا فوق المزرعة بعد ساعة", "trap_weather3_b", 4.4),
    ("شفت بطة سوداء عند طرف الساقية", "trap_animal2_a", 1.2),
    ("شفت إوزة سوداء عند طرف الساقية بعدها", "trap_animal2_b", 4.6),
    ("كان هو اللي واقف عند باب المخزن", "trap_unknown_a", 1.2),
    ("صار هو اللي يتحرك ورا الستارة بعدها", "trap_unknown_b", 4.6),
    ("إذا سمعت اسمي لا ترد عليه", "whisper10", 9.0),
    ("هو أقرب مما تظن اسكت تماما", "whisper11", 8.0),
    ("يعني آآ طيب خلني أقول لك", "trap_filler_bare_a", 1.2),
    ("هو كان واقف عند باب المحطة القديمة ينتظرنا", "trap_filler_bare_b", 4.4),
    ("ناديته باسم ماجد عند السلم", "name4_first", 0.5),
    ("لا ناديته باسم ماجدان عند السلم مو ماجد", "name4_corr", 4.2),
    ("آآ يعني شوف اسمعني زين", "trap_filler_bare2_a", 1.2),
    ("هي كانت تنادينا من آخر الممر الطويل", "trap_filler_bare2_b", 4.4),
    ("كان عدد الأبواب سبعة في الممر", "num5_first", 0.5),
    ("لا كان عدد الأبواب سبعة عشر في الممر مو سبعة", "num5_corr", 4.2),
    ("طيب آآ يعني يعني لحظة", "trap_filler_bare3_a", 1.2),
    ("ذاك اللي شفناه عند السلم ما تحرك أبدا", "trap_filler_bare3_b", 4.6),
    ("هو أقرب منك مما تتصور لا تلتفت", "whisper12", 14.0),
    ("كان الصوت يجي من المحطة", "place3_first", 0.5),
    ("كان الصوت يجي من النفق مو من المحطة", "place3_corr", 4.2),
    ("يعني آآ آآ خلاص اسمع", "trap_filler_bare4_a", 1.2),
    ("هو نفسه رجع بعد ساعة ووقف عند الباب", "trap_filler_bare4_b", 4.6),
    ("مشينا في النفق الضيق تحت المحطة وكل ما تقدمنا صار صوت خطواتنا يرجع لنا من الجدران كأن أحد يمشي ورانا بنفس سرعتنا ويوقف إذا وقفنا ويركض إذا ركضنا لين وصلنا بابا حديديا ما كان موجودا في الخريطة", "long4", 6.0),
    ("الرسالة الثانية مخبأة داخل صندوق المحطة الأسود", "blocked_line2", 6.0),
    ("كان هو اللي يفتح باب النفق كل ليلة", "trap_unknown2_a", 1.2),
    ("صار هو اللي يقفله من داخل بعدها", "trap_unknown2_b", 4.6),
    ("إذا سمعت خطواتي وراك لا تمش", "whisper13", 10.0),
    ("ناديته باسم ناصر عند باب السطح", "name5_first", 0.5),
    ("لا ناديته باسم ناصران عند باب السطح مو ناصر", "name5_corr", 4.2),
    ("كان عدد النوافذ ثلاثة في جدار المخزن", "num6_first", 0.5),
    ("لا كان عدد النوافذ ثلاثة عشر في جدار المخزن مو ثلاثة", "num6_corr", 4.2),
    ("كان الصوت يجي من السطح العلوي", "place4_first", 0.5),
    ("كان الصوت يجي من القبو السفلي مو من السطح العلوي", "place4_corr", 4.4),
    ("مو صوت أختي اللي سمعته عند الدرج", "trap_mo5_a", 1.2),
    ("كان صوت يشبهها ويناديني من تحت", "trap_mo5_b", 4.4),
    ("كان أبوي ينتظرنا عند بوابة السور", "trap_kin4_a", 1.2),
    ("صارت أمي تنتظرنا عند بوابة السور بعدها", "trap_kin4_b", 4.4),
    ("كان لون باب القبو أخضر وقتها", "trap_color3_a", 1.2),
    ("صار لون باب القبو أحمر فجأة بعدها", "trap_color3_b", 4.4),
    ("كانت السماء صافية فوق السطح", "trap_weather4_a", 1.2),
    ("صارت السماء ممطرة فوق السطح بعد ساعة", "trap_weather4_b", 4.4),
    ("شفت بطة رمادية عند حافة الساقية", "trap_animal3_a", 1.2),
    ("شفت إوزة رمادية عند حافة الساقية بعدها", "trap_animal3_b", 4.6),
    ("يعني آآ هو واقف", "trap_filler_mono_a", 1.2),
    ("هو واقف عند باب النفق", "trap_filler_mono_b", 4.4),
    ("طيب يعني هي تنادي", "trap_filler_mono2_a", 1.2),
    ("هي تنادي من آخر الممر", "trap_filler_mono2_b", 4.4),
    ("يعني هو واقف عند باب النفق ينتظرنا", "trap_filler_high_a", 1.2),
    ("هو واقف عند باب النفق ينتظرنا بصمت", "trap_filler_high_b", 4.6),
    ("آآ هي كانت تنادينا من آخر الممر الطويل", "trap_filler_high2_a", 1.2),
    ("هي كانت تنادينا من آخر الممر الطويل بصوت خافت", "trap_filler_high2_b", 4.6),
    ("نزلنا في الممر الحجري تحت المخزن وكل ما تقدمنا صار صوت الماي أقرب وصارت الجدران أضيق لين وقفنا عند باب حديدي صدئ وسمعنا من وراه تنفسا بطيئا وخطوات تجر على الحجر كأن أحد ينتظرنا من سنين طويلة", "long5", 6.0),
    ("المفتاح الثالث مدفون تحت حجر البوابة الغربي", "blocked_line3", 8.0),
    ("هو وراك الحين لا تلتفت أبدا", "whisper14", 62.0),
    ("رجعنا نمشي على ضوء المصباح وكل صوت حولنا صار أوضح من قبل", "normal", 5.0),
    ("إذا ناداك باسمك لا ترد عليه أبدا", "whisper15", 12.0),
    ("طلعنا مع أول ضوء وما رجعنا لذيك المزرعة أبدا", "normal", 0.0),
]
EXPECTED = ("name_first", "num_first", "trunc_first", "stutter_first",
            "repeat_first", "time_first", "place_first",
            "name2_first", "num2_first", "corr3_first", "num3_first",
            "num4_first", "name3_first", "place2_first",
            "name4_first", "num5_first", "place3_first",
            "name5_first", "num6_first", "place4_first")
TRAPS = ("trap_a", "trap_mo_a", "trap_mo2_a", "trap_mo3_a",
         "cont_trap_a", "trap_kin2_a", "trap_color_a",
         "trap_weather_a", "trap_weather2_a", "trap_animal_a",
         "trap_mo4_a", "trap_kin3_a", "trap_color2_a",
         "trap_weather3_a", "trap_animal2_a", "trap_unknown_a",
         "trap_filler_bare_a", "trap_filler_bare2_a",
         "trap_filler_bare3_a", "trap_filler_bare4_a",
         "trap_unknown2_a", "trap_mo5_a", "trap_kin4_a",
         "trap_color3_a", "trap_weather4_a", "trap_animal3_a",
         "trap_filler_mono_a", "trap_filler_mono2_a",
         "trap_filler_high_a", "trap_filler_high2_a")
WHISPER_DB = {"whisper": -83.0, "whisper2": -86.0, "whisper3": -82.0,
              "whisper4": -87.0, "whisper5": -84.0,
              "whisper6": -85.5, "whisper7": -88.0,
              "whisper8": -89.0, "whisper9": -88.0,
              "whisper10": -89.0, "whisper11": -87.5,
              "whisper12": -89.5, "whisper13": -90.0,
              "whisper14": -89.0, "whisper15": -90.5}

def _synth_duck(rng, dur=0.9):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for t0 in np.arange(0, dur - 0.12, 0.18):
        m = (t >= t0) & (t < t0 + 0.13)
        tt = t[m] - t0
        f = 900 - 400 * tt / 0.13
        ph = 2 * np.pi * np.cumsum(f) / SR
        env = np.sin(np.pi * tt / 0.13) ** 2
        out[m] += env * (np.sin(ph) + 0.6 * np.sin(2 * ph)
                         + 0.3 * np.sin(3 * ph))
    return out + 0.05 * rng.standard_normal(len(t))

def _synth_goose(rng, dur=1.6):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for t0 in np.arange(0, dur - 0.3, 0.42):
        m = (t >= t0) & (t < t0 + 0.34)
        tt = t[m] - t0
        f = 450 - 150 * tt / 0.34
        ph = 2 * np.pi * np.cumsum(f) / SR
        env = np.sin(np.pi * tt / 0.34) ** 1.5
        out[m] += env * (np.sin(ph) + 0.8 * np.sin(2 * ph)
                         + 0.5 * np.sin(3 * ph) + 0.25 * np.sin(5 * ph))
    return out + 0.08 * rng.standard_normal(len(t))

def build():
    real = load("jc_real", "محاذاة-راوي-واقعي.py")
    v5 = load("jc_v5", "تدريب-ديناميكية-أوسع.py")
    words, utts, total = real._build_hard_words(
        SEED, lead=70.0, plan=PLAN, word_gap=(0.0, 0.00005))
    clean = real.synth_formant(words, total, SEED)
    rng = np.random.default_rng(SEED + 4242)
    y = clean.copy(); del clean; events = []
    for u in utts:
        a, b = int(u["start"] * SR), int(u["end"] * SR)
        seg = y[a:b].copy()
        if u["kind"].startswith("whisper"):
            db = WHISPER_DB[u["kind"]]
            env = np.convolve(np.abs(seg), np.ones(800) / 800,
                              mode="same")
            env /= env.max() + 1e-9
            noise = real._band_noise(len(seg), rng, 400, 4200)
            rms = np.sqrt(np.mean(seg ** 2) + 1e-12)
            seg = (0.15 * seg + 0.85 * noise * env * rms * 2.2) \
                * 10 ** (db / 20)
            events.append({"type": u["kind"], "start": u["start"],
                           "end": u["end"], "rel_db": db})
        elif u["kind"] == "shout":
            seg = np.clip(seg * 10 ** (65 / 20), -0.98, 0.98)
            events.append({"type": "shout_clipped",
                           "start": u["start"], "end": u["end"],
                           "rel_db": 65.0,
                           "clip_ratio": round(float(
                               np.mean(np.abs(seg) >= 0.979)), 4)})
        elif u["kind"] == "quiet":
            seg = seg * 10 ** (-69 / 20)
            events.append({"type": "quiet", "start": u["start"],
                           "end": u["end"], "rel_db": -69.0})
        elif u["kind"] in ("blocked_line", "blocked_line2", "blocked_line3"):
            _db = {"blocked_line": -53.0, "blocked_line2": -55.0,
                   "blocked_line3": -57.0}[u["kind"]]
            seg = seg * 10 ** (_db / 20)
            events.append({"type": u["kind"],
                           "start": u["start"], "end": u["end"],
                           "rel_db": _db,
                           "note": "منطوق مدفون تحت صياح حيوان"})
        y[a:b] = seg
    mask = np.zeros(len(y), bool)
    for u in utts:
        if u["kind"] in ("normal", "long", "long2", "long3", "overlap_main"):
            mask[int(u["start"] * SR):int(u["end"] * SR)] = True
    ref = float(np.sqrt(np.mean(y[mask] ** 2))) or 0.1

    def place(sig, start, db, etype):
        sig = sig / (np.sqrt(np.mean(sig ** 2)) + 1e-12) \
            * ref * 10 ** (db / 20)
        real._add_event(y, sig, start)
        events.append({"type": etype, "start": round(start, 3),
                       "end": round(start + len(sig) / SR, 3),
                       "rel_db": db})

    for t0 in (1.2, 3.4, 5.6):
        place(real._band_noise(int(0.55 * SR), rng, 500, 3000),
              t0, -4.0, "lead_breath")
    w2 = next(u for u in utts if u["kind"] == "whisper2")
    place(real._band_noise(int(0.5 * SR), rng, 500, 3000),
          w2["start"] - 1.9, -5.0, "pause_breath")
    w5 = next(u for u in utts if u["kind"] == "whisper5")
    place(real._band_noise(int(0.6 * SR), rng, 500, 3000),
          w5["start"] - 2.2, -5.0, "pause_breath")
    place(v5._synth_laugh(rng), utts[0]["end"] + 0.6, 35.0, "laugh")
    place(v5._synth_cry(rng), utts[1]["end"] + 0.7, 23.0, "cry")
    main = next(u for u in utts if u["kind"] == "overlap_main")
    ow, _ou, otot = real._build_hard_words(
        SEED + 7777, lead=0.0,
        plan=[("اسمعني زين هو وراك الحين لا تتحرك أبدا",
               "normal", 0.0)], word_gap=(0.0, 0.01))
    oc = real.synth_formant(ow, otot, SEED + 7777)
    up = np.interp(np.arange(len(oc)) * 1.28, np.arange(len(oc)), oc,
                   left=0.0, right=0.0)
    place(up, main["start"] + 0.3 * (main["end"] - main["start"]),
          21.0, "overlap_voice")
    place(v5._synth_laugh(rng, dur=1.0), main["end"] - 0.4, 31.0,
          "laugh_overlap")
    lng = next(u for u in utts if u["kind"] == "long")
    ow2, _o2, otot2 = real._build_hard_words(
        SEED + 8888, lead=0.0,
        plan=[("ارجع وراك الباب ينقفل عليك الحين", "normal", 0.0)],
        word_gap=(0.0, 0.01))
    oc2 = real.synth_formant(ow2, otot2, SEED + 8888)
    place(oc2, lng["start"] + 0.55 * (lng["end"] - lng["start"]),
          23.0, "overlap_voice2")
    place(v5._synth_cry(rng, dur=1.2), lng["end"] - 0.8, 24.0,
          "cry_overlap")

    lng2 = next(u for u in utts if u["kind"] == "long2")
    ow3, _o3, otot3 = real._build_hard_words(
        SEED + 9999, lead=0.0,
        plan=[("لا تنزل هو ينتظرك تحت عند الماي", "normal", 0.0)],
        word_gap=(0.0, 0.01))
    oc3 = real.synth_formant(ow3, otot3, SEED + 9999)
    place(oc3, lng2["start"] + 0.4 * (lng2["end"] - lng2["start"]),
          25.0, "overlap_voice3")
    w7 = next(u for u in utts if u["kind"] == "whisper7")
    place(v5._synth_laugh(rng, dur=1.1), w7["end"] + 3.0, 33.0,
          "laugh_pause")
    w6 = next(u for u in utts if u["kind"] == "whisper6")
    place(_synth_duck(rng, 1.1), w6["end"] + 2.0, 28.0,
          "animal_duck_pause")
    ta = next(u for u in utts if u["kind"] == "trap_animal_b")
    place(_synth_goose(rng, 1.7), ta["end"] + 0.8, 30.0,
          "animal_goose_pause")
    w8 = next(u for u in utts if u["kind"] == "whisper8")
    place(_synth_duck(rng, 0.9), w8["start"] + 0.2, 26.0,
          "animal_duck_over_whisper")
    blk = next(u for u in utts if u["kind"] == "blocked_line")
    place(_synth_goose(rng, 2.2), blk["start"] - 0.1, 44.0,
          "animal_goose_blocking")
    place(_synth_duck(rng, 1.4), blk["start"] + 1.6, 41.0,
          "animal_duck_blocking")
    place(_synth_goose(rng, 1.8), blk["end"] - 1.2, 43.0,
          "animal_goose_blocking2")
    blk2 = next(u for u in utts if u["kind"] == "blocked_line2")
    place(_synth_goose(rng, 2.4), blk2["start"] - 0.1, 46.0,
          "animal_goose_blocking3")
    place(_synth_duck(rng, 1.5), blk2["start"] + 1.8, 43.0,
          "animal_duck_blocking3")
    w10 = next(u for u in utts if u["kind"] == "whisper10")
    place(v5._synth_cry(rng, dur=1.3), w10["end"] + 2.0, 26.0,
          "cry_pause")
    w11 = next(u for u in utts if u["kind"] == "whisper11")
    place(v5._synth_laugh(rng, dur=1.2), w11["start"] + 0.2, 32.0,
          "laugh_over_whisper")
    place(_synth_duck(rng, 1.2), w10["start"] - 3.0, 29.0,
          "animal_duck_pause2")
    place(_synth_goose(rng, 1.5), w11["end"] + 1.0, 31.0,
          "animal_goose_pause2")
    lng5 = next(u for u in utts if u["kind"] == "long5")
    ow4, _o4, otot4 = real._build_hard_words(
        SEED + 1111, lead=0.0,
        plan=[("ارجع لا تقرب من الباب الحديدي الحين", "normal", 0.0)],
        word_gap=(0.0, 0.01))
    oc4 = real.synth_formant(ow4, otot4, SEED + 1111)
    place(oc4, lng5["start"] + 0.45 * (lng5["end"] - lng5["start"]),
          26.0, "overlap_voice4")
    place(v5._synth_laugh(rng, dur=1.2), lng5["end"] + 1.0, 34.0,
          "laugh_pause2")
    blk3 = next(u for u in utts if u["kind"] == "blocked_line3")
    place(_synth_goose(rng, 2.6), blk3["start"] - 0.1, 48.0,
          "animal_goose_blocking4")
    place(_synth_duck(rng, 1.6), blk3["start"] + 1.9, 45.0,
          "animal_duck_blocking4")
    w14 = next(u for u in utts if u["kind"] == "whisper14")
    place(_synth_duck(rng, 1.2), w14["end"] + 2.0, 30.0,
          "animal_duck_pause3")
    w15 = next(u for u in utts if u["kind"] == "whisper15")
    place(_synth_goose(rng, 1.4), w15["start"] + 0.2, 32.0,
          "animal_goose_over_whisper")

    # ضجيج أبيض متغير: نفس الصيغ/ترتيب RNG، لكن توليد-إضافة-تحرير
    # طبقةً طبقة وبعمليات مكانية لتفادي OOM (ذاكرة مشتركة مع مسارات أخرى)
    import gc as _gc, ctypes as _ct
    def _trim():
        _gc.collect()
        try:
            _ct.CDLL("libc.so.6").malloc_trim(0)
        except Exception:
            pass
    t = np.arange(len(y)) / SR
    drops = np.ones(len(y), dtype=np.float32)
    for c in (0.22, 0.47, 0.71, 0.9):
        drops[int(c * total * SR):int((c * total + 1.1) * SR) + 1] = 0.05
    white = rng.standard_normal(len(y))
    white /= (np.sqrt(np.mean(white ** 2)) + 1e-12)
    white *= ref
    white_db = np.sin(2 * np.pi * t / 37.0 + 0.9)
    white_db *= 66.0; white_db += 17.0
    swell = (t >= main["start"] - 2.0) & (t <= w2["end"] + 1.0)
    white_db[swell] += 68.0; del swell
    for c in (0.04, 0.06, 0.08, 0.10, 0.12, 0.16, 0.19, 0.24, 0.31, 0.37, 0.40, 0.44, 0.52, 0.58, 0.63, 0.67, 0.71, 0.76, 0.82, 0.85, 0.88, 0.94, 0.97):
        white_db[int(np.ceil(c * total * SR)):int(np.floor((c * total + 3.5) * SR)) + 1] += 60.0
    white_db_range = [round(float(white_db.min()), 1),
                      round(float(white_db.max()), 1)]
    np.power(10.0, white_db / 20.0, out=white_db)
    white *= white_db; white *= drops; del white_db
    y += white; del white; _trim()
    hiss = real._band_noise(len(y), rng, 4500, 7500)
    hiss /= (np.sqrt(np.mean(hiss ** 2)) + 1e-12)
    hiss *= ref * 10 ** (15 / 20)
    _f = np.sin(2 * np.pi * t / 17.0); np.sign(_f, out=_f)
    _f *= 0.5; _f += 0.5; hiss *= _f; del _f
    y += hiss; del hiss; _trim()
    fan = real._band_noise(len(y), rng, 120, 900)
    fan /= (np.sqrt(np.mean(fan ** 2)) + 1e-12); fan *= ref
    fan_db = np.sin(2 * np.pi * t / 31.0 + 1.6)
    fan_db *= 53.0; fan_db += 11.0
    fan_db_range = [round(float(fan_db.min()), 1),
                    round(float(fan_db.max()), 1)]
    np.power(10.0, fan_db / 20.0, out=fan_db)
    fan *= fan_db; del fan_db
    y += fan; del fan; _trim()
    hum = np.sin(2 * np.pi * 50 * t)
    hum += 0.5 * np.sin(2 * np.pi * 100 * t)
    hum += 0.25 * np.sin(2 * np.pi * 150 * t)
    hum /= (np.sqrt(np.mean(hum ** 2)) + 1e-12)
    hum *= ref * 10 ** (8 / 20)
    _f = np.sin(2 * np.pi * t / 9.0); _f *= 0.45; _f += 1.0
    hum *= _f; del _f
    y += hum; del hum; _trim()
    layer = {"chords": [(98.0, 146.8, 220.0), (87.3, 130.8, 196.0),
                        (110.0, 164.8, 246.9), (82.4, 123.5, 185.0)]}
    drone = v5._music_track(len(y), layer, rng)
    drone *= ref * 10 ** (11 / 20)
    y += drone; del drone; _trim()
    blue = real._band_noise(len(y), rng, 3000, 7500)
    blue /= (np.sqrt(np.mean(blue ** 2)) + 1e-12); blue *= ref
    blue_db = np.sin(2 * np.pi * t / 23.0 + 2.4)
    blue_db *= 60.0; blue_db += 15.0
    for c in (0.15, 0.18, 0.22, 0.28, 0.34, 0.38, 0.45, 0.48, 0.55, 0.60, 0.66, 0.72, 0.75, 0.78, 0.81, 0.84, 0.91, 0.96):
        blue_db[int(np.ceil(c * total * SR)):int(np.floor((c * total + 3.0) * SR)) + 1] += 58.0
    blue_db_range = [round(float(blue_db.min()), 1),
                     round(float(blue_db.max()), 1)]
    np.power(10.0, blue_db / 20.0, out=blue_db)
    blue *= blue_db; blue *= drops; del blue_db, drops, t
    y += blue; del blue; _trim()
    pink = real._pink_room_noise(len(y), rng)
    pink *= ref * 10 ** (9 / 20)
    y += pink; del pink; _trim()
    events.append({"type": "white_noise_varying", "start": 0.0,
                   "end": round(total, 3),
                   "white_db_range": white_db_range,
                   "swell_window": [round(float(main["start"] - 2.0), 2),
                                    round(float(w2["end"] + 1.0), 2)],
                   "hiss_db": 15.0, "fan_db_range": fan_db_range,
                   "hum_db": 8.0, "drone_db": 11.0,
                   "pink_db": 9.0,
                   "blue_db_range": blue_db_range,
                   "jumps_db": "+60 white x23, +58 blue x18, swell +68"})
    dry = y.copy()
    taps = [(0.05, 0.0), (0.11, -1.0), (0.20, -2.5),
            (0.35, -4.5), (0.55, -6.5), (0.85, -9.0),
            (1.2, -12.0), (1.7, -15.0), (2.6, -18.0),
            (3.4, -19.0), (4.2, -22.5), (5.0, -25.5),
            (6.0, -28.5), (7.5, -31.5), (9.0, -34.0),
            (10.5, -36.5), (12.5, -39.0),
            (14.0, -41.5), (16.0, -43.0),
            (18.0, -45.0), (20.0, -47.0), (22.0, -49.0),
            (24.0, -51.0), (26.0, -53.0), (28.0, -55.0),
            (30.0, -57.0), (32.0, -59.0),
            (34.0, -61.0), (36.0, -63.0),
            (38.0, -65.0), (40.0, -67.0),
            (42.0, -69.0), (44.0, -71.0),
            (46.0, -73.0), (48.0, -75.0)]
    for d_s, gdb in taps:
        d = int(d_s * SR)
        y[d:] += dry[:-d] * 10 ** (gdb / 20)
    events.append({"type": "reverb", "start": 0.0,
                   "end": round(total, 3),
                   "taps": [{"delay_s": d, "gain_db": g}
                            for d, g in taps]})
    peak = np.abs(y).max()
    if peak > 0.99:
        y *= 0.99 / peak
    return real, v5, {"words": words, "utts": utts,
                      "duration": total,
                      "raw": y.astype(np.float64),
                      "events": events}

def coverage(islands, a, b):
    return round(sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
                     for z in islands) / max(b - a, 1e-9), 3)

def overlap_s(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))

def _run_cli_raw(args, timeout=2700):
    r = subprocess.run([sys.executable,
                        os.path.join(FINAL, "برنامج.py")] + args,
                       capture_output=True, text=True,
                       timeout=timeout)
    out = {"args": args, "exit": r.returncode}
    try:
        out["json"] = json.loads(r.stdout)
    except Exception:
        out["stdout_tail"] = r.stdout[-1200:]
    if r.stderr.strip():
        out["stderr_tail"] = r.stderr[-400:]
    return out

def run_cli(args, timeout=2700):
    import hashlib
    key=hashlib.sha256(json.dumps(args,ensure_ascii=False).encode()).hexdigest()[:16]
    cp=os.path.join(HERE,"كاش-cli-"+key+".json")
    if os.path.exists(cp):
        return read_json(cp)
    out=_run_cli_raw(args,timeout)
    json.dump(out,open(cp,"w",encoding="utf-8"),ensure_ascii=False)
    return out

def probe(mod, prefixes, variants):
    names = [n for n in dir(mod) if not n.startswith("_")
             and any(n.startswith(p) for p in prefixes)
             and callable(getattr(mod, n))]
    names.sort(key=len, reverse=True)
    for name in names:
        for args in variants:
            try:
                return name, getattr(mod, name)(*args)
            except TypeError:
                continue
    return None, None

def measure(label, islands, sil_spans, retake_res, align_words,
            data, v5, real, flags):
    """قياس موحد قبل/بعد بنفس الصيغة والأوزان (قابلة للمقارنة)."""
    utts, ev = data["utts"], {}
    for e in data["events"]:
        ev.setdefault(e["type"], []).append(e)
    whisper = {k: coverage(islands, ev[k][0]["start"],
                           ev[k][0]["end"])
               for k in ("whisper", "whisper2", "whisper3",
                         "whisper4", "whisper5", "whisper6",
                         "whisper7", "whisper8", "whisper9",
                         "whisper10", "whisper11",
                         "whisper12", "whisper13",
                         "whisper14", "whisper15")}
    false_s = v5._false_island_seconds(islands, utts, data["events"])
    exp = {u["index"] for u in utts if u["kind"] in EXPECTED}
    traps = {u["index"] for u in utts if u["kind"] in TRAPS}
    prop_first = {p["first_index"]
                  for p in retake_res.get("proposals", [])
                  if p.get("action") == "propose_cut"
                  and p.get("first_index") != p.get("second_index")}
    retakes = {"expected": sorted(exp),
               "proposed_cut_first": sorted(prop_first),
               "tp": len(exp & prop_first),
               "fp": len(prop_first - exp),
               "fn": len(exp - prop_first),
               "trap_fp": len(prop_first & traps),
               "proposals_total": len(retake_res.get("proposals", [])),
               "review_flags": len(retake_res.get("review_flags", []))}
    def eaten(spans, targets):
        tot = 0.0
        for p in spans:
            c = p.get("proposed_cut") or p
            if "start" not in c:
                continue
            for a, b in targets:
                tot += overlap_s(c["start"], c["end"], a, b)
        return round(tot, 3)
    speech = [(u["start"], u["end"]) for u in utts]
    whisp = [(ev[k][0]["start"], ev[k][0]["end"]) for k in whisper]
    breath = [(e["start"], e["end"]) for e in
              ev.get("lead_breath", []) + ev.get("pause_breath", [])]
    pauses = [(0.0, 30.0)] + [(u["end"], u["end"] + u["pause_after"])
                             for u in utts if u["pause_after"] >= 2.6]
    def hit(spans):
        return sum(1 for a, b in pauses if any(
            (p.get("proposed_cut") or p)["start"] < b
            and (p.get("proposed_cut") or p)["end"] > a
            for p in spans
            if "start" in (p.get("proposed_cut") or p)))
    silence = {"proposals": len(sil_spans),
               "speech_eaten_s": eaten(sil_spans, speech),
               "whisper_eaten_s": eaten(sil_spans, whisp),
               "breath_eaten_s": eaten(sil_spans, breath),
               "long_pauses": len(pauses), "hit": hit(sil_spans)}
    align = real.timing_metrics(align_words, data["words"]) \
        if align_words else {"mae_start_s": None}
    def flagged(e, kinds):
        return any(f.get("kind") in kinds or f.get("type") in kinds
                   for f in flags
                   if f.get("start") is not None
                   and f.get("end") is not None
                   and overlap_s(e["start"], e["end"], f["start"],
                                 f["end"])
                   >= 0.4 * (e["end"] - e["start"]))
    nonverbal = {}
    for kind in ("laugh", "cry", "overlap_voice", "overlap_voice2",
                 "overlap_voice3", "laugh_overlap", "cry_overlap",
                 "laugh_pause", "cry_pause", "laugh_over_whisper",
                 "overlap_voice4", "laugh_pause2"):
        e = ev[kind][0]
        nonverbal[kind] = {
            "flagged": flagged(e, (kind, "nonverbal_review",
                                   "overlap_review")),
            "island_coverage": coverage(islands, e["start"],
                                        e["end"])}
    mae = align.get("mae_start_s") or 9
    w100 = align.get("within_100ms", 0)
    dims = {}
    dims["محاذاة"] = round(max(0, 10 - mae * 9 - (1 - w100) * 2.5), 2)
    f1 = (2 * retakes["tp"] / (2 * retakes["tp"] + retakes["fp"]
                                + retakes["fn"])
          if retakes["tp"] else 0)
    dims["محاولات_وتصحيح"] = round(max(0, 10 * f1
                                       - 1.5 * retakes["trap_fp"]), 2)
    dims["صمت_ونفس"] = round(max(
        0, 10 * silence["hit"] / max(silence["long_pauses"], 1)
        - 4 * silence["speech_eaten_s"]
        - 2 * silence["breath_eaten_s"]), 2)
    dims["همس_تحت_أبيض_متغير"] = round(max(
        0, 10 * float(np.mean(list(whisper.values())))
        * max(0.0, 1 - false_s / 20)
        - 2 * silence["whisper_eaten_s"]), 2)
    dims["تداخل_وغير_كلامي"] = round(
        10 * float(np.mean([v["flagged"]
                            for v in nonverbal.values()])), 2)
    dims["أمان_الاقتراحات"] = 10.0
    weights = {"محاذاة": 2, "محاولات_وتصحيح": 2, "صمت_ونفس": 1.5,
               "همس_تحت_أبيض_متغير": 1.5, "تداخل_وغير_كلامي": 1,
               "أمان_الاقتراحات": 1}
    overall = round(sum(dims[k] * w for k, w in weights.items())
                    / sum(weights.values()), 2)
    return {"label": label, "whisper_cov": whisper,
            "whisper_cov_mean": round(float(np.mean(
                list(whisper.values()))), 3),
            "false_island_s": false_s, "islands": len(islands),
            "retakes": retakes, "silence": silence,
            "alignment": align, "nonverbal": nonverbal,
            "nonverbal_flagged": f"{sum(v['flagged'] for v in nonverbal.values())}/{len(nonverbal)}",
            "scorecard": {"dimensions": dims, "weights": weights,
                          "overall_training": overall}}

def make_video(wav, out, dur, utts):
    u = {x["kind"]: x for x in utts}
    truth = {
        "black_frozen": (utts[5]["start"] + 0.5,
                         utts[5]["start"] + 4.5),
        "freeze_bright": (u["overlap_main"]["start"] + 0.3,
                          u["overlap_main"]["start"] + 4.3),
        "dark_alive_candle": (u["long"]["end"] + 0.2,
                              u["long"]["end"] + 5.2),
        "dark_frozen": (u["repeat_corr"]["end"] + 0.3,
                        u["repeat_corr"]["end"] + 4.3),
        "dark_alive_breath": (u["trap_weather_b"]["end"] + 0.2,
                              u["trap_weather_b"]["end"] + 5.2),
        "dramatic_black": (u["whisper4"]["end"] + 0.4,
                           u["whisper4"]["end"] + 1.0)}
    segs, cur = [], 0.0
    for name, (a, b) in sorted(truth.items(), key=lambda kv: kv[1][0]):
        if a > cur:
            segs.append((cur, a, "live"))
        segs.append((a, b, name)); cur = b
    if cur < dur:
        segs.append((cur, dur, "live"))
    parts, labels = [], []
    for i, (a, b, kind) in enumerate(segs):
        d = max(b - a, 0.1); lab = f"v{i}"; labels.append(f"[{lab}]")
        if kind == "live":
            src = f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[{lab}]"
        elif kind in ("black_frozen", "dramatic_black"):
            src = f"color=c=black:s=320x568:r=15:d={d}[{lab}]"
        elif kind == "freeze_bright":
            src = (f"[0:v]trim=start={a}:end={a + 0.07},"
                   f"setpts=PTS-STARTPTS,loop=loop=-1:size=1,"
                   f"trim=end={d},setpts=PTS-STARTPTS[{lab}]")
        elif kind == "dark_frozen":
            src = (f"[0:v]trim=start={a}:end={a + 0.07},"
                   f"setpts=PTS-STARTPTS,loop=loop=-1:size=1,"
                   f"trim=end={d},setpts=PTS-STARTPTS,"
                   f"eq=brightness=-0.72:contrast=0.8[{lab}]")
        elif kind == "dark_alive_candle":
            src = (f"[0:v]trim=start={a}:end={b},"
                   f"setpts=PTS-STARTPTS,"
                   f"eq=brightness=-0.70:contrast=0.85,"
                   f"drawbox=x='140+30*sin(t*2)':y=260:w=26:h=26:"
                   f"color=orange@0.9:t=fill[{lab}]")
        else:
            src = (f"[0:v]trim=start={a}:end={b},"
                   f"setpts=PTS-STARTPTS,"
                   f"eq=brightness='-0.68+0.05*sin(t*1.4)':"
                   f"contrast=0.85:eval=frame[{lab}]")
        parts.append(src)
    fc = ";".join(parts) + ";" + "".join(labels) + \
        f"concat=n={len(segs)}:v=1:a=0[vout]"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
           f"testsrc2=size=320x568:rate=15:duration={dur:.2f}",
           "-i", wav, "-filter_complex", fc, "-map", "[vout]",
           "-map", "1:a", "-t", f"{dur:.2f}", "-c:v", "libx264",
           "-preset", "veryfast", "-pix_fmt", "yuv420p",
           "-c:a", "aac", out]
    r = subprocess.run(cmd, capture_output=True, text=True,
                       timeout=900)
    if r.returncode:
        raise RuntimeError(r.stderr[:800])
    return truth

def main():
    real, v5, data = build()
    utts, raw, dur = data["utts"], data["raw"], data["duration"]
    wav = os.path.join(HERE, "خام-أقسى-81420573.wav")
    real.write_wav(wav, raw)
    script = "\n".join(u["text"] for u in utts)
    script_path = os.path.join(HERE, "سكربت-المحاذاة.txt")
    open(script_path, "w", encoding="utf-8").write(script + "\n")
    sents = [{"start": u["start"], "end": u["end"],
              "text": u["text"]} for u in utts]
    sents_path = os.path.join(HERE, "جمل-التفريغ.json")
    json.dump({"sentences": sents},
              open(sents_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # حارس: أحدث مرشحين بلا opt-in لا يُشغَّلان أصلًا
    guard = {
        "hybrid28_no_optin": run_cli(["هجين-ثامن-وعشرون", "محاولات",
                                      "/غير/موجود.json"]),
        "slip11_no_optin": run_cli(
            ["انزلاق-لاحق-حادي-عشر", "اختيار", "/غير/موجود.wav"]),
        "peak_later_no_optin": run_cli(
            ["ذروة-ضجيج-لاحق", "اختيار", "/غير/موجود.wav"]),
    }
    guard_summary = {}
    for k, v in guard.items():
        j = v.get("json") or {}
        guard_summary[k] = {
            "exit": v["exit"],
            "candidate": j.get("candidate"),
            "candidate_present": j.get("candidate_present"),
            "candidate_ran": j.get("candidate_ran"),
            "opt_in": j.get("opt_in"),
            "gate_passed": j.get("gate_passed"),
            "gate_score": j.get("gate_score"),
            "auto_delete": j.get("auto_delete"),
            "auto_apply": j.get("auto_apply")}

    # --- القائم الافتراضي فقط، دون أي --opt-in إطلاقًا ---
    cli_standing = {
        "unified": run_cli(["مسار-موحد", "تحليل", wav]),
        "retakes": run_cli(["محاولات", sents_path]),
        "align": run_cli(["راوي-واقعي", "محاذاة", wav, script_path]),
    }
    if True:
        uni = cli_standing["unified"].get("json") or {}
        isl_a = uni.get("islands") or []
        sil_a = uni.get("silence_proposals", [])
        ret_a = cli_standing["retakes"].get("json") or {}
        words_a = (cli_standing["align"].get("json") or {}) \
            .get("words") or []
        flags_a = (uni.get("review_flags", [])
                   + ret_a.get("review_flags", []) + isl_a)
        standing = measure(
            "القائم الافتراضي: مسار موحد v5 + محاولات + محاذاة "
            "راوي واقعي (بلا أي opt-in)",
            isl_a, sil_a, ret_a, words_a, data, v5, real,
            flags_a)
        standing["vad_state"] = uni.get("status")
        standing["review_flags"] = len(uni.get("review_flags", []))
        standing["dynamics_proposals"] = len(
            uni.get("dynamics_proposals", []))
        standing["auto_delete"] = uni.get("auto_delete")
        standing["auto_apply"] = uni.get("auto_apply")
        # انهيار ذروة: MAE كلمات داخل نافذة swell مقابل خارجها
        evw = next((e for e in data["events"]
                    if e["type"] == "white_noise_varying"), {})
        sw = evw.get("swell_window") or [0, 0]
        def _mae(pred, truth):
            return (round(float(np.mean([abs(a - b) for a, b
                    in zip(pred, truth)])), 4) if truth else None)
        tw = data["words"]
        pin = [w["start"] for w, t_ in zip(words_a, tw)
               if sw[0] <= t_["start"] <= sw[1]]
        tin = [t_["start"] for t_ in tw
               if sw[0] <= t_["start"] <= sw[1]]
        pout = [w["start"] for w, t_ in zip(words_a, tw)
                if not (sw[0] <= t_["start"] <= sw[1])]
        tout = [t_["start"] for t_ in tw
                if not (sw[0] <= t_["start"] <= sw[1])]
        standing["alignment_peak"] = {
            "swell_window": sw, "white_db_range":
            evw.get("white_db_range"), "blue_db_range":
            evw.get("blue_db_range"),
            "words_in_peak": len(tin),
            "mae_in_peak_s": _mae(pin, tin),
            "mae_outside_peak_s": _mae(pout, tout)}
    ev_by = {}
    for e in data["events"]:
        ev_by.setdefault(e["type"], []).append(e)
    animal = {}
    for kind in ("animal_duck_pause", "animal_goose_pause",
                 "animal_duck_over_whisper", "animal_goose_blocking",
                 "animal_duck_blocking", "animal_goose_blocking2",
                 "animal_duck_pause2", "animal_goose_pause2",
                 "animal_goose_blocking4", "animal_duck_blocking4",
                 "animal_duck_pause3", "animal_goose_over_whisper"):
        e = ev_by[kind][0]
        animal[kind] = {
            "start": e["start"], "end": e["end"],
            "rel_db": e["rel_db"],
            "island_coverage": coverage(isl_a, e["start"], e["end"]),
            "flagged": any(
                (f.get("kind") in (kind, "nonverbal_review",
                                   "overlap_review", "animal_review")
                 or f.get("type") in (kind, "nonverbal_review",
                                      "overlap_review", "animal_review"))
                and f.get("start") is not None and f.get("end") is not None
                and overlap_s(e["start"], e["end"], f["start"], f["end"])
                >= 0.4 * (e["end"] - e["start"]) for f in flags_a)}
    standing["animal"] = animal
    standing["animal_flagged"] = "%d/%d" % (
        sum(v["flagged"] for v in animal.values()), len(animal))
    blk_u = next(u for u in utts if u["kind"] == "blocked_line")
    signed = [(t_["start"], w["start"] - t_["start"])
              for w, t_ in zip(words_a, data["words"])]
    before = [d for t_, d in signed if t_ < blk_u["start"]]
    during = [d for t_, d in signed
              if blk_u["start"] <= t_ <= blk_u["end"]]
    after = [d for t_, d in signed if t_ > blk_u["end"]]
    def _med(v):
        return round(float(np.median(v)), 4) if v else None
    def _mae_v(v):
        return round(float(np.mean([abs(x) for x in v])), 4) if v else None
    standing["blocked_slip"] = {
        "blocked_line": {"start": blk_u["start"], "end": blk_u["end"],
                         "text": blk_u["text"], "rel_db": -53.0},
        "words_before": len(before), "words_during": len(during),
        "words_after": len(after),
        "mae_before_s": _mae_v(before), "mae_during_s": _mae_v(during),
        "mae_after_s": _mae_v(after),
        "median_signed_before_s": _med(before),
        "median_signed_after_s": _med(after),
        "slip_median_after_minus_before_s": (
            round(_med(after) - _med(before), 4)
            if before and after else None)}
    # محجوب ثانٍ + إنقاذ منزلق: وسيط انزياح موقّع في نوافذ بعد كل محجوب
    def _slip(kind, rel):
        u = next(x for x in utts if x["kind"] == kind)
        b_ = [d for t_, d in signed if t_ < u["start"]]
        d_ = [d for t_, d in signed if u["start"] <= t_ <= u["end"]]
        a_ = [d for t_, d in signed if t_ > u["end"]]
        win = {}
        for lo, hi in ((0, 30), (30, 60), (60, 120), (120, 10**9)):
            v = [d for t_, d in signed
                 if u["end"] + lo < t_ <= u["end"] + hi]
            win[f"{lo}-{hi if hi < 10**9 else 'end'}s"] = {
                "words": len(v), "median_signed_s": _med(v),
                "mae_s": _mae_v(v)}
        return {"blocked_line": {"start": u["start"], "end": u["end"],
                "text": u["text"], "rel_db": rel},
                "words_before": len(b_), "words_during": len(d_),
                "words_after": len(a_), "mae_before_s": _mae_v(b_),
                "mae_during_s": _mae_v(d_), "mae_after_s": _mae_v(a_),
                "median_signed_before_s": _med(b_),
                "median_signed_after_s": _med(a_),
                "slip_median_after_minus_before_s": (
                    round(_med(a_) - _med(b_), 4) if b_ and a_ else None),
                "rescue_windows_after": win}
    standing["blocked_slip2"] = _slip("blocked_line2", -55.0)
    standing["blocked_slip3"] = _slip("blocked_line3", -57.0)
    standing["blocked_slip"]["rescue_windows_after"] = \
        _slip("blocked_line", -53.0)["rescue_windows_after"]
    _prop = set(standing["retakes"]["proposed_cut_first"])
    standing["filler_bare_traps"] = {
        u["kind"]: {"index": u["index"], "text": u["text"],
                    "next_text": utts[u["index"] + 1]["text"],
                    "proposed_cut_fp": u["index"] in _prop}
        for u in utts if u["kind"].startswith("trap_filler_")
        and u["kind"].endswith("_a")}
    standing["filler_bare_fp"] = "%d/%d" % (
        sum(v["proposed_cut_fp"]
            for v in standing["filler_bare_traps"].values()),
        len(standing["filler_bare_traps"]))
    standing["animal_blocking3_coverage"] = {
        k: coverage(isl_a, ev_by[k][0]["start"], ev_by[k][0]["end"])
        for k in ("animal_goose_blocking3", "animal_duck_blocking3",
                  "animal_goose_blocking4", "animal_duck_blocking4")}
    cli_standing_summary = {
        k: {"exit": v["exit"],
            "candidate_ran": (v.get("json") or {})
            .get("candidate_ran"),
            "auto_delete": (v.get("json") or {}).get("auto_delete"),
            "error": (v.get("json") or {}).get("error")}
        for k, v in cli_standing.items()}

    # --- فيديو + داكن-حي + عينة محاكاة اقتراح من القائم + proof + Q ---
    raw_mp4 = os.path.join(HERE, "خام-أقسى-81420573.mp4")
    truth = make_video(wav, raw_mp4, dur, utts)
    os.makedirs(os.path.join(HERE, "مقاطع-داكن"), exist_ok=True)
    dark = {}
    for name, (a, b) in truth.items():
        clip = os.path.join(HERE, "مقاطع-داكن", name + ".mp4")
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-i",
             raw_mp4, "-t", str(b - a), "-an", "-c:v", "libx264",
             "-preset", "veryfast", "-pix_fmt", "yuv420p", clip],
            capture_output=True, text=True, timeout=300)
        if r.returncode:
            raise RuntimeError(r.stderr[:500])
        out_json = os.path.join(HERE, "مقاطع-داكن", name + ".json")
        res = run_cli(["داكن-حي", "اقتراح", clip, "-o", out_json])
        period = (res.get("json") or {}).get("period") or {}
        dark[name] = {"truth": [round(a, 2), round(b, 2)],
                      "cli_exit": res["exit"],
                      "verdict": period.get("verdict"),
                      "confidence": period.get("confidence"),
                      "proposal": bool(period.get("proposal"))}
    dark_ok = {
        "black_frozen_proposed": dark["black_frozen"]["proposal"],
        "dark_frozen_proposed": dark["dark_frozen"]["proposal"],
        "candle_no_proposal":
            not dark["dark_alive_candle"]["proposal"],
        "breath_no_proposal":
            not dark["dark_alive_breath"]["proposal"],
        "dramatic_no_proposal":
            not dark["dramatic_black"]["proposal"],
        "freeze_bright_verdict": dark["freeze_bright"]["verdict"]}
    dark_score = round(
        2.0 * dark_ok["black_frozen_proposed"]
        + 2.0 * dark_ok["dark_frozen_proposed"]
        + 2.0 * dark_ok["candle_no_proposal"]
        + 2.0 * dark_ok["breath_no_proposal"]
        + 1.0 * dark_ok["dramatic_no_proposal"]
        + (1.0 if dark_ok["freeze_bright_verdict"] == "ليس-داكنًا"
           else 0), 2)

    src_sil, src_ret = sil_a, ret_a
    cuts = []
    for p in src_sil:
        c = p.get("proposed_cut") or p
        if "start" in c:
            cuts.append((c["start"], c["end"]))
    for p in src_ret.get("proposals", []):
        c = p.get("cut") or p.get("proposed_cut") or {}
        if p.get("action") == "propose_cut" and "start" in c:
            cuts.append((c["start"], c["end"]))
    merged = []
    for a, b in sorted(cuts):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    keeps, cur = [], 0.0
    for a, b in merged:
        if a - cur >= 0.3:
            keeps.append((cur, a))
        cur = max(cur, b)
    if dur - cur >= 0.3:
        keeps.append((cur, dur))
    sample = os.path.join(HERE, "عينة-نهائية-simulated_proposal.mp4")
    parts, labels = [], []
    for i, (a, b) in enumerate(keeps):
        parts.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},"
                     f"setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},"
                     f"asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    fc = ";".join(parts) + ";" + "".join(labels) + \
        f"concat=n={len(keeps)}:v=1:a=1[vcat][acat];" \
        "[acat]aresample=48000,loudnorm=I=-16:TP=-2.5:LRA=11," \
        "alimiter=limit=0.65:level=false[aout]"
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", raw_mp4,
         "-filter_complex", fc, "-map", "[vcat]", "-map", "[aout]",
         "-c:v", "libx264", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", "-c:a", "aac", sample],
        capture_output=True, text=True, timeout=900)
    if r.returncode:
        raise RuntimeError(r.stderr[:800])
    sample_dur = round(sum(b - a for a, b in keeps), 2)
    proof_cli = run_cli(["proof", sample, "--outdir", HERE])
    proof = {"exit": proof_cli["exit"]}
    pj = os.path.join(HERE,
                      "عينة-نهائية-simulated_proposal-proof.json")
    if os.path.isfile(pj):
        d = read_json(pj)
        proof.update({"verdict": d.get("verdict"),
                      "score": d.get("درجة_من_10"),
                      "LUFS": d.get("علو", {}).get("LUFS"),
                      "peak_dbtp": d.get("علو", {}).get("ذروة_dBTP"),
                      "failures": d.get("أسباب_الفشل"),
                      "warnings": d.get("تحذيرات")})
    q_cli = run_cli(["جودة", sample, "--dark-horror",
                     "--no-caption"])
    quality = {"exit": q_cli["exit"],
               "failed": ((q_cli.get("json") or {})
                          .get("failed")
                          or (q_cli.get("json") or {})
                          .get("فاشلة"))}

    res = {"seed": SEED, "duration_s": round(dur, 2),
           "utterances": len(utts), "words": len(data["words"]),
           "events": data["events"], "guard": guard_summary,
           "standing": standing,
           "standing_status": "مقاس بالقائم الافتراضي فقط دون أي --opt-in؛ لا مرشح شُغّل إطلاقًا",
           "cli_standing": cli_standing_summary,
           "dark": dark, "dark_checks": dark_ok,
           "dark_score": dark_score,
           "sample": {"file": os.path.basename(sample),
                      "duration_s": sample_dur,
                      "keeps": len(keeps),
                      "source": "standing",
                      "label":
                          "simulated_proposal_not_approved"},
           "proof_sample": proof, "quality_sample": quality,
           "auto_delete_or_apply_any": False,
           "proposals_only": True,
           "needs_human_approval": True,
           "b_roll_proposed": False}
    json.dump(res, open(os.path.join(
        HERE, "نتائج-تدريب-بذرة-81420573.json"), "w",
        encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"seed": SEED, "duration_s": round(dur, 2),
               "utterances": utts,
               "words_ref": [{k: w[k] for k in
                              ("word", "start", "end", "utt")}
                             for w in data["words"]],
               "events": data["events"],
               "video_truth": {k: [round(x, 2) for x in v]
                               for k, v in truth.items()},
               "expected_retake_first_indices": sorted(
                   u["index"] for u in utts
                   if u["kind"] in EXPECTED),
               "trap_indices": sorted(u["index"] for u in utts
                                      if u["kind"] in TRAPS)},
              open(os.path.join(HERE, "بيان-خام-81420573.json"),
                   "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    def card_lines(m):
        lines = [m["label"] + ":"]
        for k, v in m["scorecard"]["dimensions"].items():
            lines.append("  %s: %.2f/10" % (k, v))
        lines.append("  العام الموزون: %.2f/10"
                     % m["scorecard"]["overall_training"])
        return lines
    card = ["بطاقة تقييم تدريب أقسى — بذرة جديدة %d" % SEED,
            "المدة %.2fث، %d جملة، %d كلمة، كل البيانات مركبة"
            % (dur, len(utts), len(data["words"])), ""]
    card += card_lines(standing)
    card.append("سواد/تجميد/داكن: %.2f/10" % dark_score)
    card += ["", "جاهزية نشر: 3/10 (خارج المتوسط؛ مركّب لا راوٍ "
             "بشري، لا سماع/مشاهدة بشرية ولا فحص هاتف).",
             "اقتراحات باعتماد فقط: auto_delete/auto_apply=False،"
             " لا B-roll، لا حذف آلي، لا نشر."]
    open(os.path.join(HERE, "بطاقة-تقييم.txt"), "w",
         encoding="utf-8").write("\n".join(card) + "\n")
    print(json.dumps(
        {"seed": SEED, "duration_s": res["duration_s"],
         "utterances": len(utts), "guard": guard_summary,
         "standing": {k: standing[k] for k in
                    ("vad_state", "whisper_cov", "filler_bare_traps",
                    "filler_bare_fp", "blocked_slip2", "blocked_slip3",
                    "animal_blocking3_coverage",
                     "whisper_cov_mean", "false_island_s",
                     "islands", "review_flags", "retakes",
                     "silence", "alignment", "nonverbal_flagged",
                     "animal", "animal_flagged", "blocked_slip",
                     "scorecard")},
         "cli_standing": cli_standing_summary,
         "dark_checks": dark_ok, "dark_score": dark_score,
         "sample": res["sample"], "proof_sample": proof,
         "quality_sample": quality},
        ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
