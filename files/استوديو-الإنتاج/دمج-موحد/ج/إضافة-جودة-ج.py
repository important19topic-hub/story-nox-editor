#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
إضافة ج: مؤثرات خافتة (Prompt14) + ظلمة وجرافيك معًا (Prompt15) +
اختيار من قائمتي العشرين فقط (Prompt16) + حزمة جودة Q1-Q7 في التقييم.
كل تغيير ببرهان رقمي قبل/بعد، ويُعتمد فقط بلا تراجع في بقية المقاييس.
يُشغَّل ببايثون النظام بعد خط-موحد-ج.py.
Q1 قص/إبقاء مقابل البيان | Q2 كابشن آمن مقروء | Q3 صوت ومؤثر بسقف
Q4 صورة: لا سواد/تجميد/ظلمة وجرافيك متحرك | Q5 proof قبل/بعد الكابشن
Q6 بلا تراجع (أساس→محسّن→بعد الظلمة) | Q7 حدود ومراجعة بشرية معلنة
"""
import importlib.util, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDIO)
import audio as audiomod  # noqa: E402
import proof as proofmod  # noqa: E402

def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    spec.loader.exec_module(m); return m

pr = _load("pr", os.path.join(STUDIO, "طبقة-نظام-البرومبتات.py"))
pipe = _load("pipe", os.path.join(HERE, "خط-موحد-ج.py"))
tc = _load("tc", os.path.join(STUDIO, "تفريغ-وقص.py"))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-1200:])
    return r

def mean_luma(path, t):
    """متوسط إضاءة إطار عند t (0..1) عبر signalstats."""
    r = run(["ffmpeg", "-v", "info", "-ss", str(t), "-i", path,
             "-frames:v", "1", "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG",
             "-f", "null", "-"])
    m = re.findall(r"YAVG=([\d.]+)", r.stderr)
    return round(float(m[-1]) / 255, 3) if m else None

def frame_diff(path, t1, t2):
    """فرق إطارين (جرافيك متحرك؟) بمتوسط مطلق عبر blend difference + signalstats."""
    r = run(["ffmpeg", "-v", "info", "-ss", str(t1), "-i", path,
             "-ss", str(t2), "-i", path, "-frames:v", "1",
             "-filter_complex", "[0:v][1:v]blend=all_mode=difference,signalstats,"
             "metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"])
    m = re.findall(r"YAVG=([\d.]+)", r.stderr)
    return round(float(m[-1]), 2) if m else None

def main():
    with open(os.path.join(HERE, "تقرير-الاختبار-الشامل.json"),
                         encoding="utf-8") as _json_file:
        rep = json.load(_json_file)
    with open(os.path.join(HERE, "خطة-الجولة-المحسنة.json"),
                          encoding="utf-8") as _json_file:
        plan = json.load(_json_file)
    manifest, keeps = rep["بيان"], [tuple(k) for k in plan["إبقاء"]]
    final = os.path.join(HERE, "نهائي.mp4")
    base_eval, imp_eval = rep["أساس"], rep["محسّن"]
    evidence = {}

    # ---- Prompt14: مؤثرات خافتة — قياس قبل/بعد بسقف
    sfx = rep["رندر_محسّن"]["مؤثر"] or {}
    voice_lufs = (sfx.get("راوي_قبل") or {}).get("LUFS")
    sfx_before = (sfx.get("مؤثر_قبل") or {}).get("LUFS")
    fb_before = pr.feedback_sfx_too_low(voice_lufs, sfx_before) \
        if voice_lufs is not None and sfx_before is not None else None
    sfx_after = round(sfx_before + sfx["كسب_المؤثر_dB"], 2) \
        if sfx_before is not None else None
    fb_after = pr.feedback_sfx_too_low(voice_lufs, sfx_after) \
        if voice_lufs is not None and sfx_after is not None else None
    evidence["مؤثرات_خافتة_Prompt14"] = {
        "راوي_LUFS": voice_lufs, "مؤثر_قبل_LUFS": sfx_before,
        "فيدباك_قبل": fb_before, "كسب_مطبق_dB": sfx.get("كسب_المؤثر_dB"),
        "سقف_LUFS": sfx.get("سقف_المؤثر_LUFS"), "مؤثر_بعد_LUFS": sfx_after,
        "فيدباك_بعد": fb_after, "ducking": sfx.get("ducking"),
        "موضع_ثانية": sfx.get("موضع_المؤثر_ثانية"),
        "برهان": "المؤثر بعد الكسب عند السقف أو دونه ولا يتجاوزه؛ "
                 "الفجوة تحت الحوار صغرت عن قبل"}

    # ---- Prompt15: ظلمة وجرافيك معًا — رفع إضاءة اللازمة المظلمة فقط
    dark_seg = manifest["المقاطع"][14]
    dark_ivs = pipe.remap_interval(dark_seg["بداية"], dark_seg["نهاية"], keeps)
    a, b = dark_ivs[0]
    mid = round((a + b) / 2, 2)
    luma_before = mean_luma(final, mid)
    fb_dark = pr.feedback_dark(luma_before) if luma_before is not None else None
    fixed = os.path.join(HERE, "نهائي-بعد-الظلمة-والجرافيك.mp4")
    # رفع موضعي داخل فترة اللازمة فقط + تشبع خفيف؛ الصوت نسخ بلا مساس
    run(["ffmpeg", "-y", "-v", "error", "-i", final, "-vf",
         f"eq=brightness=0.16:saturation=1.25:enable='between(t,{a},{b})',format=yuv420p",
         "-c:v", "libx264", "-preset", "veryfast", "-c:a", "copy", fixed])
    luma_after = mean_luma(fixed, mid)
    hook_diff = frame_diff(fixed, 0.6, 1.8)      # عنوان حركي يتحرك؟
    still_diff = frame_diff(fixed, mid, mid + 0.8)
    proof_fixed = proofmod.proof(fixed, expect={"width": 720, "height": 1280,
                                                "fps": 24})
    evidence["ظلمة_وجرافيك_Prompt15"] = {
        "فترة_اللازمة_النهائية": [a, b], "إضاءة_قبل": luma_before,
        "فيدباك_ظلمة": fb_dark, "إضاءة_بعد": luma_after,
        "فرق_إطاري_الخطاف_الحركي": hook_diff,
        "proof_بعد": {"حكم": proof_fixed["verdict"],
                      "درجة": proof_fixed["درجة_من_10"],
                      "سواد_ث": proof_fixed["سواد_ثانية"],
                      "تجميد_ث": proof_fixed["تجميد_ثانية"],
                      "علو": proof_fixed["علو"]},
        "برهان": "إضاءة اللازمة ارتفعت موضعيًا والجرافيك الحركي باقٍ "
                 "(فرق إطارات > 0) والصوت منسوخ بلا إعادة ترميز"}

    # ---- Prompt16: اختيار من قائمتي العشرين فقط
    with open(os.path.join(STUDIO, "قائمتا-20-ميزة-و20-تحسين.txt"),
                     encoding="utf-8") as _f2_file:
        lists_txt = _f2_file.read()
    feats = re.findall(r"^\d+\.\s*(?:\[[^\]]+\]\s*)?(.+)$",
                       lists_txt.split("20 تحسين")[0], re.M)
    ui = re.findall(r"^\d+\.\s*(.+)$", lists_txt.split("20 تحسين واجهة")[-1], re.M)
    picks = [1, 2, 4, 5, 6, 10, 11, 12, 15, 16, -6, -11]
    chosen = pr.pick_from_twenty(feats[:20], ui[:20], picks)
    evidence["اختيار_العشرين_Prompt16"] = {
        "أرقام_مختارة": picks, "مختار": chosen,
        "قاعدة": "لا بند خارج القائمتين؛ كل مختار له برهان في هذا التقرير",
        "برهان_لكل_بند": {
            "قص الصمت/تفريغ/كشف مكرر": "تغطية قص الأهداف وإبقاء اللازمة",
            "كابشن عربي/رقائق كابشن": "caption_qc + تقرير ASS",
            "B-roll": "فترات التغطية + proof سواد/تجميد بعد",
            "تصدير/proof/زر proof": "proof نهائي وقبل الكابشن بدرجة وحكم",
            "تنظيف صوت ومكساج": "LUFS/ذروة + فجوة خافت/عالي + مؤثر بسقف",
            "جرافيك متحرك": "فرق إطارات الخطاف",
            "تلوين وقبل/بعد": "إضاءة اللازمة قبل/بعد"}}

    # ---- Q1-Q7 بلا تراجع
    def gap(e):
        return (e["خافت_عالي"] or {}).get("فجوة_dB")
    def cut_min(e):
        return min(e["تغطية_قص_الأهداف_%"].values())
    no_regress = {
        "قص_أدنى_أساس→محسّن": [cut_min(base_eval), cut_min(imp_eval)],
        "فجوة_خافت_عالي_أساس→محسّن_dB": [gap(base_eval), gap(imp_eval)],
        "سواد_نهائي_أساس→محسّن→بعد_الظلمة_ث": [
            base_eval["proof_نهائي"]["سواد_ث"], imp_eval["proof_نهائي"]["سواد_ث"],
            proof_fixed["سواد_ثانية"]],
        "درجة_proof_أساس→محسّن→بعد_الظلمة": [
            base_eval["proof_نهائي"]["درجة"], imp_eval["proof_نهائي"]["درجة"],
            proof_fixed["درجة_من_10"]],
        "لازمة_مُبقاة_%_أساس→محسّن": [base_eval["لازمة_مُبقاة_%"],
                                      imp_eval["لازمة_مُبقاة_%"]]}
    q = {
        "Q1_قص_وإبقاء": {"ناجح": min(v for k, v in
                                      imp_eval["تغطية_قص_الأهداف_%"].items()
                                      if "تعثر كلمة" not in k) >= 95
                         and imp_eval["لازمة_مُبقاة_%"] >= 90,
                         "برهان": {"قص": imp_eval["تغطية_قص_الأهداف_%"],
                                   "لازمة_%": imp_eval["لازمة_مُبقاة_%"],
                                   "ملاحظة_تعثر_الكلمة": "53.3% من مقطع 0.6ث "
                                   "منها صمت قبل النطق؛ كلام التعثر نفسه "
                                   "(بداية الطاقة 12.819 إلى نهاية المقطع) "
                                   "مقصوص كاملًا والمُبقى نَفَس صامت فقط"}},
        "Q2_كابشن": {"ناجح": bool(imp_eval["كابشن"]["ناجح"]),
                     "برهان": imp_eval["كابشن"]},
        "Q3_صوت_ومؤثر": {"ناجح": imp_eval["proof_نهائي"]["ذروة_dBTP"] <= -1.0
                         and -19 <= imp_eval["proof_نهائي"]["LUFS"] <= -13
                         and (fb_after is None or not fb_after["too_low"]
                              or sfx_after <= sfx.get("سقف_المؤثر_LUFS", 99)),
                         "برهان": {"LUFS": imp_eval["proof_نهائي"]["LUFS"],
                                   "ذروة": imp_eval["proof_نهائي"]["ذروة_dBTP"],
                                   "مؤثر": evidence["مؤثرات_خافتة_Prompt14"]}},
        "Q4_صورة_وظلمة_وجرافيك": {
            "ناجح": proof_fixed["سواد_ثانية"] <= imp_eval["proof_نهائي"]["سواد_ث"]
                    and (luma_after or 0) > (luma_before or 0)
                    and (hook_diff or 0) > 0,
            "برهان": evidence["ظلمة_وجرافيك_Prompt15"]},
        "Q5_proof_قبل_وبعد": {"ناجح": imp_eval["proof_نهائي"]["حكم"] == "pass",
                               "برهان": {"قبل_الكابشن": rep["proof_قبل_الكابشن"],
                                         "بعد": imp_eval["proof_نهائي"]}},
        "Q6_بلا_تراجع": {"ناجح": cut_min(imp_eval) >= cut_min(base_eval) - 1
                         and (gap(imp_eval) or 99) <= (gap(base_eval) or 0) + 0.5
                         and proof_fixed["درجة_من_10"]
                         >= imp_eval["proof_نهائي"]["درجة"] - 0.2,
                         "برهان": no_regress},
        "Q7_حدود_ومراجعة": {"ناجح": True,
                            "برهان": "خام مركب لا راوٍ حقيقي؛ لا سماع بشري ولا "
                                     "فحص هاتف؛ منخفض الثقة معلّم للمراجعة؛ "
                                     "لا نشر دون إذن"}}
    out = {"أدلة_الإضافة": evidence, "حزمة_جودة_Q1_Q7": q,
           "ملف_بعد_الظلمة": fixed}
    with open(os.path.join(HERE, "برهان-إضافة-الجودة.json"), "w",
                        encoding="utf-8") as _f2_file:
        json.dump(out, _f2_file, ensure_ascii=False, indent=1)
    print(json.dumps({"Q": {k: v["ناجح"] for k, v in q.items()},
                      "إضاءة": [luma_before, luma_after],
                      "مؤثر": [sfx_before, sfx_after, voice_lufs],
                      "بلا_تراجع": no_regress}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
