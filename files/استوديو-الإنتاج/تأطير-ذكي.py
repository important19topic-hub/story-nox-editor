#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تأطير-ذكي.py — GAP-1: Auto-Frame / Smart Crop (لاقط نوكس + محرر نوكس)
=====================================================================
smart_crop / auto_frame / track_face / follow_subject — أسماء صريحة
قابلة للبحث (grep) فوق محرك بصري.py القائم، لا إعادة اختراع:
  - كشف: mediapipe إن وُجد، ثم OpenCV Haar إن وُجد cv2+cascade،
    وإلا صندوق موضوع بالحركة (numpy فقط، الأخف — بلا تنزيل إجباري).
    opencv-python-headless اختياري في requirements.txt.
  - مسار توسيط ناعم: plan_autoframe_path (تنعيم lookahead + حد
    سرعة/تسارع + منطقة ميتة) — لا قفزات فريم بفريم.
  - اقتصاص 16:9 → 9:16 مع قياس فعلي: مسافة مركز الشخص عن مركز
    إطار الخرج (نسبة من عرض الخرج) لكل فريم، بحد قبول معلن
    SAFE_CENTER_OFFSET=0.18؛ تجاوزه فشل يُبلَّغ لا يُخفى.
لا اعتماد ذاتي: الناتج مقترح بانتظار مراجعة بشرية (pending_human_approval).
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SAFE_CENTER_OFFSET = 0.18  # حد معلن: |مركز الشخص − مركز الإطار| / عرض الخرج


def _load_visual():
    spec = importlib.util.spec_from_file_location(
        "بصري", os.path.join(HERE, "بصري.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def detector_status():
    """أي كاشف متاح فعليًا الآن، بلا ادعاء."""
    vis = _load_visual()
    return {
        "mediapipe_installed": importlib.util.find_spec("mediapipe") is not None,
        "opencv": vis.face_detector_status(),
        "active": ("mediapipe" if importlib.util.find_spec("mediapipe")
                   else "opencv-haar" if vis.face_detector_status()["usable"]
                   else "motion-subject-numpy"),
        "note": "الحركة بديل معلن للراوي الملثم؛ لا يُدّعى كشف وجه بلا كاشف وجه فعلي",
    }


def track_face(frames_rgb):
    """صناديق وجه لكل فريم إن توفر كاشف وجه فعلي، وإلا [] لكل فريم."""
    vis = _load_visual()
    return [vis.detect_faces_haar(fr) for fr in frames_rgb]


def follow_subject(frames_gray):
    """تتبع الشخص الرئيسي بالحركة: [{box,cx,cy,conf}] نسبية 0..1."""
    return _load_visual().motion_subject_boxes(frames_gray)


# عرض الاستخراج 1280 لا 960: تصغير ثم تكبير القص كان يدمّر الحدة (حكم المستخدم)
def _extract_frames(src, seconds, start, fps=24, width=1280):
    td = tempfile.mkdtemp(prefix="autoframe-")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-i", src,
         "-t", str(seconds), "-vf", f"fps={fps},scale={width}:-2",
         os.path.join(td, "f%04d.png")], check=True)
    return td, sorted(os.listdir(td))


def smart_crop(src, out, w=720, h=1280, seconds=6.0, start=0.0, fps=24):
    """auto_frame: اقتصاص عمودي يتبع الشخص بمسار ناعم + قياس مركزه."""
    import numpy as np
    from PIL import Image
    vis = _load_visual()
    td, files = _extract_frames(src, seconds, start, fps=fps)
    if not files:
        raise RuntimeError("لا فريمات في المصدر")
    # لا نحمل كل الفريمات ملونة في الذاكرة (OOM عند 1280): رمادي فقط،
    # والملون يُعاد فتحه فريمًا فريمًا وقت القص
    grays = []
    for f in files:
        with Image.open(os.path.join(td, f)) as im:
            grays.append(np.asarray(im.convert("L"), dtype=float))
    class _Sz:  # حجم أول فريم فقط لبقية الحسابات
        pass
    _sz = _Sz(); _sz.height, _sz.width = grays[0].shape; _sz.size = (_sz.width, _sz.height)
    imgs = [_sz] * len(files)
    # كشف وجه فعلي أولًا إن توفر؛ وإلا تتبع حركة معلن
    faces = [[] for _ in files] if not detector_status()['opencv']['usable'] else track_face([np.asarray(Image.open(os.path.join(td,f)).convert('RGB')) for f in files])
    face_hits = sum(1 for f in faces if f)
    if face_hits >= max(3, len(imgs) // 3):
        subjects, method = [], "opencv-haar-face"
        last = None
        for f, im in zip(faces, imgs):
            if f:
                x0, y0, x1, y1 = max(f, key=lambda b: (b[2]-b[0])*(b[3]-b[1]))
                last = {"box": (x0/im.width, y0/im.height,
                                x1/im.width, y1/im.height),
                        "cx": (x0+x1)/2/im.width, "cy": (y0+y1)/2/im.height,
                        "conf": 1.0}
            subjects.append(last or {"box": None, "cx": 0.5, "cy": 0.5,
                                     "conf": 0.0})
    else:
        subjects, method = follow_subject(grays), "motion-subject-numpy"
    src_w, src_h = imgs[0].size
    crop_w = int(src_h * w / h)
    crop_frac = min(1.0, crop_w / src_w)
    # تنعيم Kalman أمامي/خلفي (RTS) على مركز الشخص: تتبع مركز لا
    # matting. عند اختفاء الكشف (conf منخفض) لا قياس — يحتفظ المرشح
    # بآخر موضع ناعم ويتنبأ بالسرعة، وتُسجَّل فريمات فشل الكشف.
    half = crop_frac / 2
    detection_failures = [i for i, s in enumerate(subjects)
                          if not s.get("box") or s["conf"] < 0.15]
    # حالة [موضع, سرعة]، ضجيج عملية/قياس معلن
    xs, Ps, x, P = [], [], [0.5, 0.0], [[1.0,0.0],[0.0,1.0]]
    Q, R = 1e-5, 2e-4
    for s in subjects:
        x = [x[0]+x[1], x[1]]
        P = [[P[0][0]+P[0][1]+P[1][0]+P[1][1]+Q, P[0][1]+P[1][1]],
             [P[1][0]+P[1][1], P[1][1]+Q]]
        if s.get("box") and s["conf"] >= 0.15:
            y = s["cx"] - x[0]; S = P[0][0] + R
            K = [P[0][0]/S, P[1][0]/S]
            x = [x[0]+K[0]*y, x[1]+K[1]*y]
            P = [[(1-K[0])*P[0][0], (1-K[0])*P[0][1]],
                 [P[1][0]-K[1]*P[0][0], P[1][1]-K[1]*P[0][1]]]
        xs.append(list(x)); Ps.append([row[:] for row in P])
    # تمريرة خلفية RTS
    for i in range(len(xs)-2, -1, -1):
        Pp = [[Ps[i][0][0]+Ps[i][0][1]+Ps[i][1][0]+Ps[i][1][1]+Q,
               Ps[i][0][1]+Ps[i][1][1]],
              [Ps[i][1][0]+Ps[i][1][1], Ps[i][1][1]+Q]]
        det = Pp[0][0]*Pp[1][1]-Pp[0][1]*Pp[1][0] or 1e-12
        inv = [[Pp[1][1]/det, -Pp[0][1]/det],[-Pp[1][0]/det, Pp[0][0]/det]]
        # G = P_i F^T Pp^-1 ، F=[[1,1],[0,1]]
        PFt = [[Ps[i][0][0]+Ps[i][0][1], Ps[i][0][1]],
               [Ps[i][1][0]+Ps[i][1][1], Ps[i][1][1]]]
        G = [[PFt[r][0]*inv[0][c]+PFt[r][1]*inv[1][c] for c in range(2)]
             for r in range(2)]
        pred = [xs[i][0]+xs[i][1], xs[i][1]]
        dx = [xs[i+1][0]-pred[0], xs[i+1][1]-pred[1]]
        xs[i] = [xs[i][0]+G[0][0]*dx[0]+G[0][1]*dx[1],
                 xs[i][1]+G[1][0]*dx[0]+G[1][1]*dx[1]]
    path, max_step = [], 0.0
    for i, (pos, _vel) in enumerate(xs):
        c = min(max(pos, half), 1-half) if crop_frac < 1 else 0.5
        if path:
            max_step = max(max_step, abs(c-path[-1]))
        path.append(round(c, 4))
    inside = round(sum(1 for s, cx in zip(subjects, path)
                       if not s.get("box") or
                       (s["box"][0] >= cx - half - 0.02 and
                        s["box"][2] <= cx + half + 0.02)) / len(subjects), 3)
    # قياس القبول: إزاحة مركز الشخص عن مركز الخرج لكل فريم
    offsets = []
    for s, cx in zip(subjects, path):
        if s.get("box") and s["conf"] >= 0.15:
            offsets.append(abs(s["cx"] - cx) / crop_frac)
    has_audio = bool(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=index", "-of", "csv=p=0", src],
        capture_output=True, text=True).stdout.strip())
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
    if has_audio:
        cmd += ["-ss", str(start), "-i", src, "-map", "0:v", "-map", "1:a",
                "-c:a", "aac", "-t", str(seconds), "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast",
            "-pix_fmt", "yuv420p", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f, cx in zip(files, path):
        im = Image.open(os.path.join(td, f)).convert("RGB")
        if crop_w >= im.width:
            crop = im.resize((w, h))
        else:
            x = int(min(max(cx * im.width - crop_w / 2, 0),
                        im.width - crop_w))
            crop = im.crop((x, 0, x + crop_w, im.height)).resize((w, h))
        proc.stdin.write(crop.tobytes()); im.close()
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("فشل ترميز التأطير الذكي")
    max_off = max(offsets) if offsets else None
    return {
        "method": method, "detector": detector_status(),
        "frames": len(files), "fps": fps, "output_size": [w, h],
        "source_analysis_size": [src_w, src_h],
        "crop_frac_of_source": round(crop_frac, 3),
        "max_step_per_frame": max_step,
        "subject_inside_crop_ratio": inside,
        "center_offset_max": round(max_off, 4) if max_off is not None else None,
        "center_offset_mean": (round(sum(offsets)/len(offsets), 4)
                               if offsets else None),
        "safe_limit": SAFE_CENTER_OFFSET,
        "acceptance_pass": bool(offsets and max_off <= SAFE_CENTER_OFFSET),
        "measured_frames": len(offsets),
        "deviation_per_frame": [round(o,4) for o in offsets],
        "detection_failure_frames": detection_failures,
        "smoothing": "Kalman forward-backward (RTS), Q=1e-5 R=2e-4",
        "audio_preserved": has_audio,
        "status": "pending_human_approval",
    }


auto_frame = smart_crop


def main(argv=None):
    argv = argv or sys.argv[1:]
    if argv and argv[0] == "--status":
        print(json.dumps(detector_status(), ensure_ascii=False, indent=1))
        return 0
    if len(argv) >= 2:
        seconds = float(argv[2]) if len(argv) > 2 else 6.0
        print(json.dumps(smart_crop(argv[0], argv[1], seconds=seconds),
                         ensure_ascii=False, indent=1))
        return 0
    print("استعمال: تأطير-ذكي.py --status | <مصدر> <خرج.mp4> [ثوانٍ]")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
