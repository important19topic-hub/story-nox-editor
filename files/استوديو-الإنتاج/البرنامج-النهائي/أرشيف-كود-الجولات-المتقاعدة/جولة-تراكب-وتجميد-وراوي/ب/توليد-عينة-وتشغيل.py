#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
توليد عينة سواد مزروع وتشغيل معالجة-تجميد-سواد.py عليها من الطرف للطرف.

العينة (تركيبية معلنة، 26ث 540x960/24fps):
  0.0-7.0   مشهد حي (غرفة داكنة، باب، قمر يتحرك، راوٍ ملثم يتمايل، كابشن)
  7.0-7.7   سواد قصير 0.7ث بصمت — وقفة درامية مقصودة، يجب ألا يُقترح قصه
  7.7-13.0  مشهد حي
  13.0-18.0 سواد مزروع 5ث بسرد حاضر فوقه — يُفشل Q4 (أطول تجميد > 3ث)
  18.0-26.0 مشهد حي
ثم: اقتراح، محاولة تطبيق بلا اعتماد (رفض + إثبات عدم التغير)، وتطبيق
معتمد صراحة لكل بديل على حدة (دفع/بطاقة/قص/تجميد) وقياس Q4 قبل/بعد
بنفس العتبة من وحدة الجودة القائمة. لا grain في أي خطوة.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, "..", "..", "البرنامج-النهائي",
                      "معالجة-تجميد-سواد.py")
W, H, FPS, DUR = 540, 960, 24, 26.0
DRAMATIC = (7.0, 7.7)
PLANTED = (13.0, 18.0)


def load_module():
    spec = importlib.util.spec_from_file_location("معالجة_تجميد_سواد", MODULE)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["معالجة_تجميد_سواد"] = mod
    spec.loader.exec_module(mod)
    return mod


def scene_frame(t: float) -> np.ndarray:
    """مشهد حي مرسوم: حركة حقيقية (قمر، تمايل راوٍ، شق ضوء باب، كابشن)."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    # جدار داكن متدرج + أرضية
    img = np.zeros((H, W, 3), dtype=np.float32)
    grad = y / H
    img[..., 0] = 34 - 14 * grad
    img[..., 1] = 30 - 12 * grad
    img[..., 2] = 44 - 16 * grad
    floor = y > H * 0.78
    img[floor] = (26, 20, 18)
    # نافذة يسار وقمر يتحرك ببطء
    win = (x > W * 0.08) & (x < W * 0.34) & (y > H * 0.10) & (y < H * 0.40)
    img[win] = (18, 26, 48)
    moon_x = W * (0.11 + 0.016 * t)
    moon = (x - moon_x) ** 2 + (y - H * 0.19) ** 2 < (W * 0.045) ** 2
    img[moon] = (214, 208, 186)
    # باب يمين وشق ضوء نابض
    door = (x > W * 0.68) & (x < W * 0.92) & (y > H * 0.16) & (y < H * 0.78)
    img[door] = (52, 36, 28)
    slit_w = 3 + 4.0 * (0.5 + 0.5 * math.sin(t * 2.3))
    slit = (np.abs(x - W * 0.80) < slit_w) & (y > H * 0.18) & (y < H * 0.76)
    img[slit] = (232, 178, 96)
    # بقعة ضوء مصباح تتحرك على الجدار (حركة حقيقية واسعة)
    lamp_x = W * (0.50 + 0.30 * math.sin(t * 0.55))
    lamp = np.exp(-(((x - lamp_x) / (W * 0.22)) ** 2
                    + ((y - H * 0.34) / (H * 0.20)) ** 2))
    img[..., 0] += 46 * lamp
    img[..., 1] += 34 * lamp
    img[..., 2] += 18 * lamp
    # راوٍ ملثم وسطًا يتمايل ويهتز رأسه مع السرد، وعينان
    cx = W * 0.50 + 17 * math.sin(t * 1.25)
    head_y = H * 0.42 + 7 * math.sin(t * 2.1)
    head = (x - cx) ** 2 / (W * 0.11) ** 2 + (y - head_y) ** 2 / (H * 0.075) ** 2 < 1
    body = (np.abs(x - cx) < W * 0.17 - (y - H * 0.50) * 0.06) & \
           (y > H * 0.50) & (y < H * 0.82)
    img[body] = (16, 16, 20)
    img[head] = (22, 20, 24)
    for sgn in (-1, 1):
        eye = (x - (cx + sgn * W * 0.04)) ** 2 + (y - (head_y - H * 0.005)) ** 2 < 7 ** 2
        img[eye] = (236, 230, 214)
    # شريط كابشن أسفل الثلث تتغير كلماته كل ثانيتين
    cap_y = int(H * 0.86)
    img[cap_y:cap_y + 34, int(W * 0.14):int(W * 0.86)] = (8, 8, 10)
    n_words = 3 + int(t // 2) % 3
    for i in range(n_words):
        x0 = int(W * (0.76 - i * 0.17))
        img[cap_y + 11:cap_y + 23, x0:x0 + int(W * 0.12)] = (228, 222, 206)
    return np.clip(img, 0, 255).astype(np.uint8)


def narration_wav(path: str) -> None:
    """سرد تركيبي (فورمانت بمقاطع) حاضر إلا في الوقفة الدرامية الصامتة."""
    rate = 22050
    t = np.arange(int(rate * DUR)) / rate
    syllable = (np.sin(2 * np.pi * 3.7 * t) > -0.2).astype(np.float32)
    phrase = ((t % 4.0) < 3.4).astype(np.float32)
    voice = (np.sin(2 * np.pi * 132 * t) * 0.6
             + np.sin(2 * np.pi * 264 * t) * 0.25
             + np.sin(2 * np.pi * 528 * t) * 0.12)
    env = syllable * phrase
    env = np.convolve(env, np.ones(400) / 400, mode="same")
    sig = voice * env * 0.32
    sig[(t >= DRAMATIC[0]) & (t < DRAMATIC[1])] = 0.0   # صمت درامي
    # ضربة قصيرة عند عودة الصورة بعد الوقفة
    hit = (t >= DRAMATIC[1]) & (t < DRAMATIC[1] + 0.12)
    sig[hit] += np.sin(2 * np.pi * 70 * t[hit]) * 0.4 * \
        np.linspace(1, 0, hit.sum())
    pcm = np.clip(sig, -0.95, 0.95)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes((pcm * 32767).astype(np.int16).tobytes())


def make_sample(out_mp4: str) -> None:
    wav = os.path.join(HERE, "سرد-العينة.wav")
    narration_wav(wav)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
           "-shortest", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    black = np.zeros((H, W, 3), dtype=np.uint8)
    for i in range(int(DUR * FPS)):
        t = i / FPS
        if (DRAMATIC[0] <= t < DRAMATIC[1]) or (PLANTED[0] <= t < PLANTED[1]):
            frame = black
        else:
            frame = scene_frame(t)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("توليد العينة فشل")


def main() -> int:
    mod = load_module()
    sample = os.path.join(HERE, "عينة-سواد-مزروع.mp4")
    if not os.path.isfile(sample):
        print("توليد العينة...")
        make_sample(sample)
    print(f"العينة: {sample}")

    doc = mod.detect_black_freeze(sample, title="اللي يناديني بصوت أمي")
    with open(os.path.join(HERE, "اقتراحات.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    mod._print_proposals(doc)

    # محاولة بلا اعتماد عبر CLI نفسه: يجب الرفض وإثبات عدم التغير
    refused_out = os.path.join(HERE, "مرفوض-بلا-اعتماد.mp4")
    if os.path.isfile(refused_out):
        os.remove(refused_out)
    r = subprocess.run(
        [sys.executable, MODULE, "تطبيق", sample,
         "--proposals", os.path.join(HERE, "اقتراحات.json"),
         "-o", refused_out], capture_output=True, text=True)
    refusal = {"exit_code": r.returncode, "stdout": r.stdout.strip(),
               "output_created": os.path.isfile(refused_out)}
    print(f"\nبلا اعتماد: خروج {r.returncode}، "
          f"مخرج أُنشئ؟ {refusal['output_created']}")
    print(r.stdout)

    # تطبيق كل بديل باعتماد صريح منفصل وقياس Q4 قبل/بعد
    planted = [p for p in doc["proposals"]
               if abs(p["start_s"] - PLANTED[0]) < 0.6]
    results = {"sample": sample, "dramatic_planted_s": list(DRAMATIC),
               "black_planted_s": list(PLANTED),
               "periods": doc["periods"], "refusal_without_approval": refusal,
               "variants": {}}
    names = {"push_last": "عينة-بعد-الدفع-المعتمد.mp4",
             "title_card": "عينة-بعد-بطاقة-العنوان.mp4",
             "cut": "عينة-بعد-القص-المعتمد.mp4",
             "freeze_last": "عينة-بعد-تجميد-آخر-فريم.mp4"}
    for p in planted:
        out = os.path.join(HERE, names[p["type"]])
        rep = mod.apply_approved(sample, out, doc, [p["id"]])
        qb, qa = rep["q4_before"], rep["q4_after"]
        results["variants"][p["type"]] = {
            "proposal_id": p["id"], "output": out,
            "duration_before_s": rep["duration_before_s"],
            "duration_after_s": rep["duration_after_s"],
            "q4_before": qb, "q4_after": qa,
            "warnings": p["warnings"]}
        print(f"{p['label']} (اعتماد {p['id']}): مدة "
              f"{rep['duration_before_s']}->{rep['duration_after_s']}ث | "
              f"Q4 {qb['score']}/10 {'ناجح' if qb['pass'] else 'فاشل'} "
              f"(أطول تجميد {qb['measured']['longest_freeze_s']}ث) -> "
              f"{qa['score']}/10 {'ناجح' if qa['pass'] else 'فاشل'} "
              f"(أطول تجميد {qa['measured']['longest_freeze_s']}ث)")

    with open(os.path.join(HERE, "تقرير-قبل-بعد.json"), "w",
              encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    lines = ["تقرير معالجة تجميد السواد Q4 — قبل/بعد (عينة تركيبية معلنة)",
             "=" * 64,
             f"سواد درامي مزروع {DRAMATIC[0]}-{DRAMATIC[1]}ث، "
             f"سواد عيب مزروع {PLANTED[0]}-{PLANTED[1]}ث بسرد حاضر فوقه.",
             ""]
    for per in doc["periods"]:
        lines.append(f"فترة {per['id']}: {per['start_s']}-{per['end_s']}ث "
                     f"{per['kind']} ثقة {per['confidence']} "
                     f"سرد محتمل: {per['narration_likely']}")
    lines += ["", f"بلا اعتماد: رفض برمز {refusal['exit_code']}، "
              f"مخرج أُنشئ: {refusal['output_created']} "
              "(بصمات عدم التغير في تقرير-قبل-بعد.json)", ""]
    for vtype, v in results["variants"].items():
        qb, qa = v["q4_before"], v["q4_after"]
        lines.append(
            f"{vtype} (اعتماد {v['proposal_id']}): مدة "
            f"{v['duration_before_s']}->{v['duration_after_s']}ث، Q4 "
            f"{qb['score']}/10 {'ناجح' if qb['pass'] else 'فاشل'} "
            f"أطول تجميد {qb['measured']['longest_freeze_s']}ث -> "
            f"{qa['score']}/10 {'ناجح' if qa['pass'] else 'فاشل'} "
            f"أطول تجميد {qa['measured']['longest_freeze_s']}ث، "
            f"نسبة تجميد {qb['measured']['freeze_ratio']}->"
            f"{qa['measured']['freeze_ratio']}، وسيط حركة "
            f"{qb['measured']['median_motion']}->{qa['measured']['median_motion']}")
    lines += ["", "حدود: عينة تركيبية لا خام راوٍ حقيقي؛ حدود الكشف بدقة "
              "0.25ث؛ لا سماع/مشاهدة بشرية ولا فحص هاتف؛ غير جاهز لاعتماد نشر."]
    with open(os.path.join(HERE, "تقرير-قبل-بعد.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
