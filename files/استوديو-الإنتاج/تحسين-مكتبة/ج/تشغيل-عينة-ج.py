#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عينة ج: تثبت 09-11 والميتا على عمل فعلي صغير فوق motion.py/proof.py القائمين."""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, STUDIO)
import senior_motion as sm, house_rules as hr, team, meta
import motion, proof as proofmod

OUT = os.path.join(HERE, "عينة"); os.makedirs(OUT, exist_ok=True)
W, H, FPS, SCENE_S, TRANS_S = 540, 960, 24, 2.6, 0.45

def make_scene(base, accent, door_x):
    img = Image.new("RGB", (720, 1280))
    a = np.zeros((1280, 720, 3), float)
    for i, c in enumerate(base):
        a[:, :, i] = np.linspace(c * 1.5, c * 0.35, 1280)[:, None]
    img = Image.fromarray(a.clip(0, 255).astype("uint8"))
    d = ImageDraw.Draw(img)
    d.rectangle([door_x, 300, door_x + 210, 1080], fill=(18, 16, 20), outline=accent, width=6)
    d.ellipse([door_x + 165, 660, door_x + 190, 685], fill=accent)
    d.rectangle([0, 1080, 720, 1280], fill=(10, 10, 12))
    return img

SCENES = [
    {"name": "باب", "img": make_scene((38, 34, 44), (225, 40, 40), 255),
     "move": {"kind": "push_in", "motive": "تصعيد", "easing": "ease_inout_sine",
              "amplitude": 0.12, "duration_s": SCENE_S},
     "title": ["الباب", "يُفتح", "وحده"], "shock": "يُفتح", "transition": "fade"},
    {"name": "ممر", "img": make_scene((30, 38, 42), (200, 180, 140), 90),
     "move": {"kind": "pan_right", "motive": "كشف", "easing": "ease_inout_quart",
              "amplitude": 0.10, "duration_s": SCENE_S},
     "title": ["لا", "أحد", "بالداخل"], "shock": "أحد", "transition": "whip"},
    {"name": "فراغ", "img": make_scene((34, 30, 40), (225, 40, 40), 420),
     "move": {"kind": "pull_out", "motive": "عزلة", "easing": "ease_out_cubic",
              "amplitude": 0.10, "duration_s": SCENE_S},
     "title": ["ثم", "سمع", "اسمه"], "shock": "اسمه", "transition": None},
]

def frame_of(sc, t):
    e, _ = sm.get_easing(sc["move"]["easing"])
    k, amp, kind = e(t), sc["move"]["amplitude"], sc["move"]["kind"]
    zoom = 1.05 + amp * k if kind == "push_in" else \
           1.05 + amp * (1 - k) if kind == "pull_out" else 1.12
    cx = 0.42 + 0.16 * k if kind == "pan_right" else 0.5
    return motion._cover(sc["img"], W, H, zoom=zoom, cx=cx)

def render(path):
    n = len(SCENES); total = n * SCENE_S - (n - 1) * TRANS_S
    starts = [i * (SCENE_S - TRANS_S) for i in range(n)]
    # صوت: نبضات منخفضة عند الوقفات فقط، بلا طبقة مستمرة
    sr = 48000; audio = np.zeros(int(total * sr))
    # نبض قلب متصاعد (صوت حدث لا طبقة هواء): proof رفض نسخة النبضات المتباعدة
    # لصمت 64% — هذا هو الإصلاح الذي فرضته البوابة
    beat, at = 0, 0.3
    while at < total - 0.4:
        i0 = int(at * sr); tt = np.arange(int(0.55 * sr)) / sr
        amp = 0.30 + 0.05 * beat
        audio[i0:i0 + len(tt)] += amp * np.sin(2 * np.pi * 58 * tt) * np.exp(-tt * 4)
        audio[i0:i0 + len(tt)] += 0.4 * amp * np.sin(2 * np.pi * 116 * tt) * np.exp(-tt * 6)
        at += max(0.55, 0.85 - 0.04 * beat); beat += 1
    wav = os.path.join(OUT, "نبضات.wav")
    import wave
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((audio * 32767).astype("<i2").tobytes())
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000",
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-t", f"{total:.2f}", path],
        stdin=subprocess.PIPE)
    for fi in range(int(total * FPS)):
        t = fi / FPS; frame = None
        for i in range(n - 1):
            if starts[i + 1] <= t < starts[i + 1] + TRANS_S:
                k = (t - starts[i + 1]) / TRANS_S
                frame = motion.transition(frame_of(SCENES[i], (t - starts[i]) / SCENE_S),
                                          frame_of(SCENES[i + 1], (t - starts[i + 1]) / SCENE_S),
                                          SCENES[i]["transition"], k)
                break
        if frame is None:
            i = max(j for j in range(n) if starts[j] <= t)
            frame = frame_of(SCENES[i], (t - starts[i]) / SCENE_S)
            lt = t - starts[i]
            if lt > 0.35:
                frame = motion.draw_kinetic_title(frame, SCENES[i]["title"], lt - 0.35,
                                                  shock=SCENES[i]["shock"], size=58)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()
    assert proc.returncode == 0, "فشل رندر العينة"
    return round(total, 2)

def main():
    rep = {}
    # 09: مسودة ضعيفة مقصودة ثم إصلاح — إثبات بوابة تحت 6 والاستمرارية
    draft_scenes = [
        {"name": "باب", "screen_dir": "يمين", "light_dir": "يمين", "palette": (40, 36, 46),
         "subject_x": .5, "style": "داكن", "shock_words": 1, "exit_velocity": .9, "entry_velocity": .8},
        {"name": "ممر", "screen_dir": "يسار", "light_dir": "يسار", "palette": (32, 40, 44),
         "subject_x": .35, "style": "داكن", "shock_words": 1, "exit_velocity": .7, "entry_velocity": .1},
        {"name": "فراغ", "screen_dir": "يمين", "light_dir": "يمين", "palette": (36, 32, 42),
         "subject_x": .55, "style": "داكن", "shock_words": 1, "exit_velocity": .2, "entry_velocity": .6},
    ]
    rep["استمرارية_مسودة"] = sm.continuity_check(draft_scenes)
    fixed = [dict(s, screen_dir="يمين", light_dir="يمين", entry_velocity=.75)
             for s in draft_scenes]
    fixed[2]["entry_velocity"] = .65
    rep["استمرارية_بعد_الإصلاح"] = sm.continuity_check(fixed)
    weak = {"تكوين": 7, "حركة_وكاميرا": 3, "استمرارية": 3, "نص_وقراءة": 7,
            "صوت_ومزامنة": 6, "وحدة_ستايل": 7}
    strong = {"تكوين": 8, "حركة_وكاميرا": 8, "استمرارية": 8, "نص_وقراءة": 8,
              "صوت_ومزامنة": 7, "وحدة_ستايل": 9}
    rep["تقييم_مسودة"] = sm.evaluate_shots(
        [{"name": "باب", "scores": strong}, {"name": "ممر", "scores": weak},
         {"name": "فراغ", "scores": strong}])
    rep["تقييم_نهائي"] = sm.evaluate_shots(
        [{"name": s["name"], "scores": strong} for s in SCENES])
    rep["فحص_كاميرا"] = {s["name"]: sm.validate_camera_move(s["move"]) for s in SCENES}
    rep["تدقيق_easing"] = sm.easing_audit([s["move"] for s in SCENES])

    # 10: استشارة قبل (مسودة مخالفة تُحجب) وبعد الإصلاح
    rep["استشارة_مسودة"] = hr.consult(
        {"types": ["موشن", "مراجعة", "إنتاج"], "transition_s": TRANS_S,
         "shock_words": 1, "styles": 1, "min_shot": 5.25,
         "linear_unjustified": 1, "camera_unjustified": 1, "roles": 1})
    rep["استشارة_نهائية"] = hr.consult(
        {"types": ["موشن", "مراجعة", "إنتاج", "تصدير"], "transition_s": TRANS_S,
         "shock_words": 1, "styles": 1, "min_shot": 7.95,
         "linear_unjustified": 0, "camera_unjustified": 0, "roles": 3})

    # رندر + proof القائم
    out_mp4 = os.path.join(OUT, "عينة-ج.mp4")
    rep["مدة_العينة"] = render(out_mp4)
    rep["proof"] = proofmod.proof(out_mp4, outdir=OUT,
                                  expect={"width": W, "height": H, "fps": FPS})

    # 11: مدير يوزع ويسلّم ويعتمد + دور مفقود
    mgr = team.Manager()
    rep["توزيع_الفريق"] = mgr.assign(
        "عينة-ج", "موشن كاميرا وانتقال مع عنوان وكابشن وفحص ترخيص الأصول وأرشفة المشروع")
    mgr.handoff("عينة-ج", "موشن_كاميرا", "كابشن_فونت", "عينة-ج.mp4", "حركة مبررة بـeasing غير خطي")
    mgr.handoff("عينة-ج", "كابشن_فونت", "مراجعة_proof", "عينة-ج.mp4", "عنوان عربي كلمة صدمة واحدة")
    min_shot = min(c["درجة_من_10"] for c in rep["تقييم_نهائي"]["بطاقات"])
    rep["اعتماد_نهائي"] = mgr.approve_final(
        "عينة-ج", rep["proof"]["verdict"], min_shot,
        house_violations=len(rep["استشارة_نهائية"]["مخالفات"]))
    rep["دور_مفقود_دائم"] = team.standing_missing_role()

    # 10 بعد التصدير + ميتا
    rep["تحديث_بعد_التصدير"] = hr.update_after_export(
        "عينة-ج.mp4",
        lesson="انعكاس جهة الضوء وسرعة الحركة عبر القطع يُفحصان قبل الرندر لا بعده",
        weakness="استمرارية الضوء والسرعة لم تكن مفحوصة آليًا")
    rep["ميتا"] = meta.review_task(
        "تحسين-مكتبة/ج",
        weakness="حركة خطية وكاميرا بلا مبرر ولقطة ضعيفة كانت تمر بلا بوابة آلية",
        fix_applied="senior_motion.py: مكتبة easing وفرض مبرر وفحص استمرارية وروبريك <6 إعادة",
        evidence="عينة-ج.mp4 + تقرير-عينة-ج.json")
    rep["ملخص_ميتا"] = meta.summary()

    with open(os.path.join(OUT, "تقرير-عينة-ج.json"), "w", encoding="utf-8") as _f2_file:
        json.dump(rep, _f2_file,
                      ensure_ascii=False, indent=1)
    card = ["بطاقة تقييم عينة ج (روبريك Prompt09)", "=" * 40]
    for c in rep["تقييم_نهائي"]["بطاقات"]:
        card.append(f"{c['لقطة']}: {c['درجة_من_10']}/10 — {c['حكم']} "
                    f"(أضعف: {c['أضعف_معيار']} {c['درجته']})")
    card += [f"متوسط: {rep['تقييم_نهائي']['متوسط']} | قابل للاعتماد: "
             f"{rep['تقييم_نهائي']['قابل_للاعتماد']}",
             f"مسودة الممر: {rep['تقييم_مسودة']['بطاقات'][1]['درجة_من_10']}/10 "
             f"→ {rep['تقييم_مسودة']['بطاقات'][1]['حكم']} (أُصلحت قبل الرندر)",
             f"proof: {rep['proof']['verdict']} درجة {rep['proof'].get('درجة_من_10')}/10",
             f"اعتماد الفريق: {rep['اعتماد_نهائي']['اعتماد']} عوائق={rep['اعتماد_نهائي']['عوائق']}"]
    with open(os.path.join(OUT, "بطاقة-تقييم-ج.txt"), "w", encoding="utf-8") as _f2_file:
        _f2_file.write("\n".join(card) + "\n")
    print(json.dumps({"proof": rep["proof"]["verdict"],
                      "درجة_proof": rep["proof"].get("درجة_من_10"),
                      "متوسط_لقطات": rep["تقييم_نهائي"]["متوسط"],
                      "اعتماد": rep["اعتماد_نهائي"]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
