#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرحلة 7 — موشن رفيع ثنائي الأبعاد فقط (بلا ثري دي):
easing غير خطي افتراضيًا ورفض الخطي بلا مبرر، حركة كاميرا مبررة
سرديًا إلزاميًا، فحص استمرارية بين المشاهد، وروبريك لقطة /10
(تحت 6 = إعادة تمنع الاعتماد). يبني على تحسين-مكتبة/ج/senior_motion.py
وmotion.py دون تعديلهما، ويضيف رندر عينة فعلي يثبت أن القواعد
تُنتج حركة لا مجرد فحص ورقي: دفع كاميرا ease_inout_sine مبرر
(تصعيد) + عنوان حركي عربي كلمة صدمة واحدة حمراء.
"""
import importlib.util, json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_sm = _mo = None
def senior():
    global _sm
    if _sm is None:
        _sm = _load("senior_motion", os.path.join(
            STUDIO, "تحسين-مكتبة", "ج", "senior_motion.py"))
    return _sm


def motion_mod():
    global _mo
    if _mo is None:
        _mo = _load("motion", os.path.join(STUDIO, "motion.py"))
    return _mo


# إعادة تصدير واجهة المرحلة من مكتبة ج (مصدر واحد للحقيقة)
def get_easing(name=None, use="transition", justification=None):
    return senior().get_easing(name, use=use, justification=justification)


def easing_audit(moves):
    return senior().easing_audit(moves)


def validate_camera_move(move):
    return senior().validate_camera_move(move)


def continuity_check(scenes):
    return senior().continuity_check(scenes)


def evaluate_shot(name, scores):
    return senior().evaluate_shot(name, scores)


def evaluate_shots(shots):
    return senior().evaluate_shots(shots)


def plan_move(kind="push_in", motive="تصعيد", amplitude=0.12,
              duration_s=3.0, easing=None, justification=None):
    """بناء حركة كاميرا لا تُقبل إلا مبررة وبمنحنى غير خطي (أو خطي
    بمبرر مكتوب). يعيد الخطة مع دالة easing محلولة أو يرفع ValueError."""
    move = {"kind": kind, "motive": motive, "amplitude": amplitude,
            "duration_s": duration_s, "easing": easing,
            "justification": justification}
    problems = validate_camera_move(move)
    if problems:
        raise ValueError("حركة مرفوضة: " + "؛ ".join(problems))
    use = {"push_in": "camera_push", "pull_out": "camera_push",
           "pan_left": "camera_pan", "pan_right": "camera_pan"}.get(
               kind, "transition")
    fn, name = get_easing(easing, use=use, justification=justification)
    return {**move, "easing": name, "دالة": fn,
            "مبرر_سردي": senior().CAMERA_MOTIVES[motive]}


def render_thin_motion(out, words=("من", "يناديني", "بصوت", "أمي؟"),
                       shock="أمي؟", seconds=3.2, w=720, h=1280, fps=24,
                       move=None):
    """رندر عينة موشن رفيع: خلفية باب داكنة مرسومة 2D، دفع كاميرا
    مبرر بمنحنى غير خطي، عنوان حركي. بلا أي ثري دي."""
    from PIL import Image, ImageDraw
    move = move or plan_move()
    fn, amp = move["دالة"], move["amplitude"]
    mo = motion_mod()
    # خلفية أكبر من الإطار ليتحرك القص داخلها (دفع فعلي لا زوم رقمي أعمى)
    bg = Image.new("RGB", (int(w * 1.3), int(h * 1.3)), (14, 14, 20))
    d = ImageDraw.Draw(bg)
    bw, bh = bg.size
    # باب في المنتصف بإطار ومقبض وضوء خافت من الشق
    dx0, dy0, dx1, dy1 = bw * 0.34, bh * 0.16, bw * 0.66, bh * 0.78
    d.rectangle([dx0 - 14, dy0 - 14, dx1 + 14, dy1], fill=(52, 44, 38))
    d.rectangle([dx0, dy0, dx1, dy1], fill=(30, 26, 30))
    d.line([dx0 + 6, dy1 - 4, dx1 - 6, dy1 - 4], fill=(190, 150, 90), width=5)
    d.ellipse([dx1 - 52, bh * 0.47, dx1 - 30, bh * 0.47 + 22],
              fill=(150, 130, 95))
    for i in range(5):  # ألواح الباب
        x = dx0 + (dx1 - dx0) * (i + 1) / 6
        d.line([x, dy0 + 10, x, dy1 - 10], fill=(22, 19, 24), width=4)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
         "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo",
         "-t", str(seconds), "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest", out],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    n = int(seconds * fps)
    for i in range(n):
        t = i / fps
        k = fn(min(1.0, t / seconds))          # منحنى غير خطي فعليًا
        zoom = 1.0 + amp * k
        frame = mo._cover(bg, w, h, zoom=zoom)
        if t >= 0.5:
            frame = mo.draw_kinetic_title(frame, list(words), t - 0.5,
                                          shock=shock, y_ratio=0.84, size=58)
        # تلاشي دخول/خروج ناعم بمنحنى لا قفزة
        fade = min(1.0, t / 0.35, max(0.0, (seconds - t) / 0.35))
        if fade < 1.0:
            frame = Image.blend(Image.new("RGB", (w, h)), frame,
                                senior().EASING["ease_inout_sine"](fade))
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    err = proc.stderr.read().decode(errors="replace")
    proc.wait()
    if proc.returncode != 0 or not os.path.isfile(out):
        raise RuntimeError(f"فشل رندر الموشن: {err[-500:]}")
    return {"ناتج": out, "مدة": seconds, "حركة": {k: v for k, v in move.items()
                                                 if k != "دالة"},
            "ثري_دي": False}


def stage7_report(moves, scenes, shots):
    """حكم مرحلة 7 مجمع: تدقيق easing + تبرير كاميرا + استمرارية + روبريك.
    أي خطي بلا مبرر أو حركة بلا مبرر أو لقطة <6 = غير قابل للاعتماد."""
    audit = easing_audit(moves)
    cam_problems = {i: validate_camera_move(m) for i, m in enumerate(moves)}
    cam_problems = {i: p for i, p in cam_problems.items() if p}
    cont = continuity_check(scenes)
    rubric = evaluate_shots(shots)
    ok = (audit["خطي_بلا_مبرر"] == 0 and not cam_problems
          and cont["ناجح"] and rubric["قابل_للاعتماد"])
    return {"تدقيق_easing": audit, "مشاكل_كاميرا": cam_problems,
            "استمرارية": cont, "روبريك": rubric, "قابل_للاعتماد": ok}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        HERE, "عينات", "موشن-رفيع-مرحلة7.mp4")
    print(json.dumps(render_thin_motion(out), ensure_ascii=False, indent=1))
