#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
معالجة-تجميد-سواد.py — معالجة تجميد السواد الذي يُفشل Q4، باقتراح واعتماد فقط.

المشكلة (حالة البناء 20 ديسمبر 2026): سواد مزروع 24-29ث في الخام المركّب
أفشل Q4 (أطول تجميد > 3.0ث) والدفع لا يحرّك سوادًا، ولم يُمرَّر بـgrain.
هذه الوحدة لا تصلح بصمت ولا تحذف آليًا ولا تضيف grain: تكشف، تقترح،
وتنتظر اعتمادًا صريحًا برقم الاقتراح، ثم تطبّق المعتمد وحده.

العتبات نفسها في وحدات الجودة القائمة (لا عتبة جديدة مخترعة):
  - بكسل أسود: إضاءة < 16، فريم أسود: > 92% بكسلات سوداء
    (قياس-روبريك-فريمات.py: BLACK_PIXEL/BLACK_FRAME)
  - فريم مجمّد: متوسط فرق مطلق/255 < 0.002 عن سابقه (FREEZE_DIFF)
  - Q4 (جودة-Q1-Q7.py): وسيط حركة 0.0015..0.08، نسبة تجميد <= 0.45،
    أطول تجميد <= 3.0ث، jerk وسيط <= 0.02
قياس Q4 قبل/بعد يستدعي وحدة الجودة القائمة نفسها متى وُجدت، فالعتبة
واحدة حرفيًا؛ وعند غيابها بديل داخلي يطابق صيغ الروبريك/Q4 المعلنة.

الاقتراحات لكل فترة سواد+تجميد قابلة للمعالجة (كلها «بانتظار-اعتماد»):
  cut          قص الفترة صوتًا وصورة (يقصّر المدة؛ يحذّر إن كان سردًا فوقها)
  title_card   تغطية ببطاقة عنوان متحركة (دفع بطيء + fade) تحفظ المدة والصوت
  freeze_last  تغطية بتجميد آخر فريم حي تحفظ المدة والصوت — لكنها تجميد
               بذاتها، فلا تُصلح Q4 إن تجاوزت 3ث، ويُعلَن ذلك في التحذير
  push_last    دفع بطيء على آخر فريم حي (حركة حقيقية) يحفظ المدة والصوت
سواد قصير (< 1ث افتراضيًا) يُعلَّم «محتمل درامي» بثقة منخفضة ولا يُقترح
قصّه ولا تغطيته؛ تجاوز ذلك قرار صريح بخفض --min-duration من المستدعي.

بوابة الاعتماد:
  - apply بلا --approve يرفض قبل لمس أي ملف، ويُثبت ببصمة SHA-256 أن
    المصدر (والمخرج إن وُجد) لم يتغيرا، ويخرج برمز 2.
  - رقم اعتماد غير موجود/مكرر لفترة واحدة/بصمة مصدر لا تطابق الاقتراحات
    (اقتراحات قديمة على ملف تغيّر) = رفض بلا كتابة.
  - لا كتابة فوق المصدر أبدًا؛ الرندر لملف مؤقت ثم استبدال ذرّي للمخرج.

استعمال:
  python3 معالجة-تجميد-سواد.py اقتراح فيديو.mp4 --title «عنوان» -o اقتراحات.json
  python3 معالجة-تجميد-سواد.py تطبيق فيديو.mp4 --proposals اقتراحات.json \
      -o ناتج.mp4 --approve 4 [--report تقرير.json]
  python3 معالجة-تجميد-سواد.py قياس فيديو.mp4
دالتا الدمج المقترحتان: propose_black_freeze_fixes() و
apply_approved_black_freeze_fix() (انظر آخر الملف).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import sys
import tempfile

try:
    import numpy as np
except ImportError:  # بيئة بلا numpy: خطأ صريح لا صامت
    raise SystemExit("numpy مطلوب لمعالجة-تجميد-سواد.py")

HERE = os.path.dirname(os.path.abspath(__file__))

# --- عتبات قائمة (روبريك + Q4) — لا تُغيَّر هنا دون تغيير مصدرها ---
BLACK_PIXEL = 16
BLACK_FRAME = 0.92
FREEZE_DIFF = 0.002
Q4_THRESHOLDS = {
    "median_motion": "0.0015..0.08",
    "freeze_ratio": "<=0.45",
    "longest_freeze_s": "<=3.0",
    "motion_jerk_median": "<=0.02",
}
# --- عتبات قرار الاقتراح (معلنة، قابلة للضبط من المستدعي) ---
DRAMATIC_MAX_S = 1.0      # سواد أقصر من هذا: محتمل درامي، لا اقتراح قص
Q4_FREEZE_ALLOW_S = 3.0   # حد Q4 نفسه: فترة أطول منه تُفشل البوابة وحدها
AUDIO_ACTIVE_DB = -40.0   # نافذة 0.1ث فوقها = صوت حاضر (سرد محتمل)
DETECT_FPS = 4.0          # معدل عيّنة الكشف (حدود بحدّة 0.25ث)
DETECT_WIDTH = 270        # عرض عيّنة الروبريك نفسه
PUSH_ZOOM = 0.15          # دفع 1.00 -> 1.15 عبر الفترة (حركة حقيقية لا grain)

STATUS_PENDING = "بانتظار-اعتماد"
STATUS_APPLIED = "مُعتمد-ومُطبَّق"

PROPOSAL_LABELS = {
    "cut": "قص الفترة",
    "title_card": "تغطية ببطاقة عنوان متحركة",
    "freeze_last": "تغطية بتجميد آخر فريم حي",
    "push_last": "دفع بطيء على آخر فريم حي",
}


class ApprovalRefused(Exception):
    """رفض تطبيق: بلا اعتماد صريح صحيح لا يُلمس أي ملف."""


# ------------------------------------------------------------------ أدوات
def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def probe(path: str) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,width,height,r_frame_rate,"
         "sample_rate,channels", "-of", "json", path],
        capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"ffprobe فشل على {path}: {r.stderr.strip()[:200]}")
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        raise ValueError("لا مسار فيديو")
    num, den = (v.get("r_frame_rate", "0/1").split("/") + ["1"])[:2]
    fps = float(num) / float(den) if float(den) else 24.0
    return {"duration": float(d["format"]["duration"]),
            "width": int(v["width"]), "height": int(v["height"]),
            "fps": round(fps, 3) or 24.0, "has_audio": a is not None,
            "audio_rate": int(a["sample_rate"]) if a else None,
            "audio_channels": int(a["channels"]) if a else 0}


def _gray_frames(path: str, duration: float, fps: float, width: int,
                 max_frames: int):
    """فريمات رمادية معيّنة بمعدل fps (يُخفَّض للطويل بسقف معلن)."""
    fps = min(fps, max_frames / max(duration, 0.1))
    info = probe(path)
    h = max(2, int(round(width * info["height"] / info["width"] / 2)) * 2)
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"fps={fps:.4f},scale={width}:{h},format=gray",
         "-f", "rawvideo", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise ValueError("فك فريمات الكشف فشل")
    n = len(r.stdout) // (width * h)
    frames = np.frombuffer(r.stdout[:n * width * h], dtype=np.uint8)
    return frames.reshape(n, h, width).copy(), fps


def _audio_windows_db(path: str, rate: int = 16000, win_s: float = 0.1):
    """RMS بالديسيبل لكل نافذة 0.1ث (أحادي للقياس فقط؛ لا ذروة هنا).
    None إن غاب الصوت."""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
         "-ar", str(rate), "-f", "f32le", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None, win_s
    x = np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)
    win = int(rate * win_s)
    n = len(x) // win
    if n == 0:
        return None, win_s
    rms = np.sqrt(np.mean(x[:n * win].reshape(n, win) ** 2, axis=1))
    return 20 * np.log10(np.maximum(rms, 1e-9)), win_s


def _audio_over(windows_db, win_s: float, start: float, end: float) -> dict:
    if windows_db is None:
        return {"audio_rms_db": None, "audio_active_fraction": 0.0,
                "narration_likely": False}
    i0, i1 = int(start / win_s), max(int(start / win_s) + 1,
                                     int(math.ceil(end / win_s)))
    seg = windows_db[i0:min(i1, len(windows_db))]
    if len(seg) == 0:
        return {"audio_rms_db": None, "audio_active_fraction": 0.0,
                "narration_likely": False}
    # RMS كلي من نوافذ dB: متوسط الطاقة لا متوسط الديسيبل
    total_db = float(10 * np.log10(np.mean(10 ** (seg / 10))))
    active = float((seg > AUDIO_ACTIVE_DB).mean())
    return {"audio_rms_db": round(total_db, 2),
            "audio_active_fraction": round(active, 3),
            "narration_likely": bool(active > 0.35 and total_db > -38)}


# ------------------------------------------------------------------ تصنيف
def classify_period(duration_s: float, frozen_fraction: float,
                    narration_likely: bool,
                    min_duration_s: float = DRAMATIC_MAX_S) -> dict:
    """قرار الاقتراح لفترة سواد واحدة — دالة صافية قابلة لاختبار وحدة.

    ترجع: kind / confidence / actionable / reason.
    سواد متحرك (fade/مشهد مظلم حي) ليس تجميد سواد فلا اقتراح؛ قصير محتمل
    درامي فلا اقتراح قص؛ ضمن سماح Q4 (<=3ث) اقتراحات بثقة منخفضة وإبقاء
    موصى به؛ أطول من سماح Q4 ثقة عالية لأنه يُفشل البوابة وحده."""
    if frozen_fraction < 0.5:
        return {"kind": "سواد-متحرك", "confidence": 0.2, "actionable": False,
                "reason": "سواد غير مجمّد (fade أو مشهد مظلم حي) — ليس تجميد Q4"}
    if duration_s < min_duration_s:
        return {"kind": "سواد-قصير-محتمل-درامي", "confidence": 0.25,
                "actionable": False,
                "reason": (f"سواد {duration_s:.2f}ث أقصر من {min_duration_s:.2f}ث: "
                           "يُحتمل وقفة درامية مقصودة، لا يُقترح قصّه")}
    if duration_s <= Q4_FREEZE_ALLOW_S:
        return {"kind": "تجميد-سواد-ضمن-سماح-Q4", "confidence": 0.45,
                "actionable": True,
                "reason": (f"تجميد سواد {duration_s:.2f}ث ضمن حد Q4 "
                           f"({Q4_FREEZE_ALLOW_S:.1f}ث): لا يُفشل البوابة وحده، "
                           "الإبقاء موصى به ما لم يكن عيبًا معروفًا")}
    conf = 0.9
    reason = (f"تجميد سواد {duration_s:.2f}ث يتجاوز حد Q4 "
              f"({Q4_FREEZE_ALLOW_S:.1f}ث) فيُفشل البوابة وحده")
    if narration_likely:
        reason += "؛ سرد حاضر فوقه فالتغطية تحفظ الصوت والقص يحذفه"
    return {"kind": "تجميد-سواد-يُفشل-Q4", "confidence": conf,
            "actionable": True, "reason": reason}


def _proposal_confidence(ptype: str, base: float, narration: bool,
                         duration_s: float) -> float:
    c = base
    if ptype == "cut" and narration:
        c -= 0.35           # قص يحذف سردًا حاضرًا
    if ptype == "freeze_last" and duration_s > Q4_FREEZE_ALLOW_S:
        c -= 0.3            # تجميد يعالج تجميدًا: لا يصلح Q4
    if ptype in ("push_last", "title_card") and narration:
        c += 0.05           # يحفظ السرد والمدة ويحرّك الصورة
    return round(max(0.05, min(0.98, c)), 2)


def _recommended_type(duration_s: float, narration: bool):
    if duration_s <= Q4_FREEZE_ALLOW_S:
        return None         # ضمن السماح: الإبقاء هو التوصية
    return "push_last" if narration else "cut"


# ------------------------------------------------------------------ كشف
def detect_black_freeze(path: str, min_duration_s: float = DRAMATIC_MAX_S,
                        title: str = "") -> dict:
    """كشف فترات سواد+تجميد بحدود زمنية + اقتراحات بانتظار اعتماد.

    لا يعدّل الملف إطلاقًا. الحدود بدقة عيّنة الكشف (0.25ث عند 4fps)."""
    if not os.path.isfile(path):
        raise ValueError(f"ملف غير موجود: {path}")
    info = probe(path)
    frames, fps = _gray_frames(path, info["duration"], DETECT_FPS,
                               DETECT_WIDTH, max_frames=2400)
    n = len(frames)
    black_ratio = (frames < BLACK_PIXEL).mean(axis=(1, 2))
    mean_luma = frames.mean(axis=(1, 2))
    motion = np.zeros(n)
    if n > 1:
        motion[1:] = np.abs(frames[1:].astype(np.float32)
                            - frames[:-1].astype(np.float32)).mean(axis=(1, 2)) / 255.0
    black = black_ratio > BLACK_FRAME
    frozen = np.zeros(n, dtype=bool)
    frozen[1:] = motion[1:] < FREEZE_DIFF

    # فترات سواد متصلة، مع جسر فجوة عيّنة واحدة إن كانت مجمّدة (ضجيج ترميز)
    runs, i = [], 0
    while i < n:
        if not black[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and (black[j + 1]
                             or (j + 2 < n and black[j + 2] and frozen[j + 1])):
            j += 1
        runs.append((i, j))
        i = j + 1

    windows_db, win_s = _audio_windows_db(path) if info["has_audio"] \
        else (None, 0.1)

    periods, proposals = [], []
    next_id = 1
    for idx, (a, b) in enumerate(runs, 1):
        start, end = a / fps, min((b + 1) / fps, info["duration"])
        dur = round(end - start, 3)
        # نسبة التجميد داخل الفترة دون فريم الانتقال الأول
        inside = frozen[a + 1:b + 1] if b > a else frozen[a:b + 1]
        frozen_frac = float(inside.mean()) if len(inside) else 1.0
        audio = _audio_over(windows_db, win_s, start, end)
        cls = classify_period(dur, frozen_frac, audio["narration_likely"],
                              min_duration_s)
        position = ("بداية" if start < 0.5 else
                    "نهاية" if end > info["duration"] - 0.5 else "وسط")
        period = {
            "id": idx, "start_s": round(start, 3), "end_s": round(end, 3),
            "duration_s": dur, "position": position,
            "black_ratio_mean": round(float(black_ratio[a:b + 1].mean()), 4),
            "mean_luma": round(float(mean_luma[a:b + 1].mean()), 2),
            "frozen_fraction": round(frozen_frac, 3),
            **audio, "kind": cls["kind"], "confidence": cls["confidence"],
            "actionable": cls["actionable"], "reason": cls["reason"],
        }
        periods.append(period)
        if not cls["actionable"]:
            continue
        recommended = _recommended_type(dur, audio["narration_likely"])
        has_live_before = start > 0.3
        has_live_after = end < info["duration"] - 0.3
        for ptype in ("cut", "title_card", "freeze_last", "push_last"):
            warnings = []
            if ptype == "cut" and audio["narration_likely"]:
                warnings.append(
                    "سرد حاضر فوق الفترة: القص يحذف "
                    f"{dur:.2f}ث من الصوت مع الصورة ويقرّب ما قبلها مما بعدها")
            if ptype == "cut" and position == "وسط":
                warnings.append("قص وسطي: تحقق من استمرارية الجملة حول القطع")
            if ptype == "freeze_last" and dur > Q4_FREEZE_ALLOW_S:
                warnings.append(
                    f"تغطية مجمّدة {dur:.2f}ث تتجاوز حد Q4 "
                    f"({Q4_FREEZE_ALLOW_S:.1f}ث): تُخفي السواد لكن Q4 يبقى "
                    "فاشلًا بأطول تجميد — الدفع أو البطاقة المتحركة يصلحانه")
            if ptype in ("freeze_last", "push_last") and not has_live_before \
                    and not has_live_after:
                warnings.append("لا فريم حي قبل الفترة ولا بعدها: غير قابل للتنفيذ")
            if ptype == "title_card" and not title:
                warnings.append("لم يُمرَّر عنوان: البطاقة ستُبنى بعنوان افتراضي "
                                "يجب استبداله قبل أي اعتماد نشر")
            proposals.append({
                "id": next_id, "period_id": idx, "type": ptype,
                "label": PROPOSAL_LABELS[ptype],
                "start_s": period["start_s"], "end_s": period["end_s"],
                "duration_s": dur, "status": STATUS_PENDING,
                "confidence": _proposal_confidence(
                    ptype, cls["confidence"], audio["narration_likely"], dur),
                "recommended": ptype == recommended,
                "preserves_duration": ptype != "cut",
                "preserves_audio": ptype != "cut",
                "expected_q4_effect": (
                    "يزيل التجميد ويقصّر المدة" if ptype == "cut" else
                    "يستبدل السواد بحركة حقيقية (دفع) فيزيل التجميد"
                    if ptype in ("push_last", "title_card") else
                    "يخفي السواد لكنه تجميد بذاته: أطول تجميد يبقى كما هو"),
                "title": title if ptype == "title_card" else "",
                "warnings": warnings,
            })
            next_id += 1

    # تنبيه تجميد غير أسود طويل (خارج نطاق السواد: تقرير فقط، لا اقتراح)
    freeze_alerts = []
    i = 0
    while i < n:
        if frozen[i] and not black[i]:
            j = i
            while j + 1 < n and frozen[j + 1] and not black[j + 1]:
                j += 1
            if (j + 1 - i) / fps > Q4_FREEZE_ALLOW_S:
                freeze_alerts.append({
                    "start_s": round(i / fps, 3),
                    "end_s": round((j + 1) / fps, 3),
                    "duration_s": round((j + 1 - i) / fps, 3),
                    "note": "تجميد غير أسود أطول من حد Q4 — تنبيه فقط، "
                            "لا اقتراح في وحدة السواد"})
            i = j + 1
        else:
            i += 1

    return {
        "schema": "black-freeze-proposals/1",
        "source": os.path.abspath(path),
        "source_sha256": sha256_file(path),
        "duration_s": round(info["duration"], 3),
        "width": info["width"], "height": info["height"], "fps": info["fps"],
        "has_audio": info["has_audio"],
        "thresholds": {
            "black_pixel_luma_lt": BLACK_PIXEL,
            "black_frame_ratio_gt": BLACK_FRAME,
            "freeze_motion_lt": FREEZE_DIFF,
            "dramatic_max_s": min_duration_s,
            "q4": Q4_THRESHOLDS,
        },
        "detect_sample_fps": round(fps, 3),
        "periods": periods,
        "proposals": proposals,
        "freeze_only_alerts": freeze_alerts,
        "note": "كل الاقتراحات بانتظار اعتماد صريح برقمها؛ لا حذف آلي ولا grain",
    }


# ------------------------------------------------------------------ قياس Q4
def _load_quality_module():
    """وحدة الجودة القائمة نفسها (نفس العتبة حرفيًا) إن وُجدت في مكانها."""
    cand = os.path.join(HERE, "..", "دمج-موحد", "ب", "جودة-Q1-Q7.py")
    if not os.path.isfile(cand):
        return None
    spec = importlib.util.spec_from_file_location("جودة_Q1_Q7", cand)
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("جودة_Q1_Q7", mod)
    spec.loader.exec_module(mod)
    return mod


def measure_q4(path: str) -> dict:
    """Q4 قبل/بعد بنفس العتبة: من وحدة الجودة القائمة، أو بديل مطابق."""
    mod = _load_quality_module()
    if mod is not None:
        rep = mod.measure_quality(path, expect_caption=False)
        gate = next(g for g in rep["gates"] if g["id"] == "Q4")
        return {"pass": gate["pass"], "score": gate["score"],
                "measured": gate["measured"],
                "acceptance": gate["acceptance"],
                "freeze_intervals": gate["proof"].get("freeze_intervals", []),
                "thresholds": Q4_THRESHOLDS,
                "method": "جودة-Q1-Q7.py القائمة (measure_quality) — عتبة واحدة"}
    # بديل داخلي يطابق صيغ الروبريك/Q4: عيّنة حتى 2fps بعرض 270
    info = probe(path)
    frames, fps = _gray_frames(path, info["duration"], 2.0, 270,
                               max_frames=240)
    n = len(frames)
    motion = [0.0]
    for i in range(1, n):
        motion.append(float(np.abs(frames[i].astype(np.float32)
                                   - frames[i - 1].astype(np.float32)
                                   ).mean() / 255.0))
    frozen = [i > 0 and motion[i] < FREEZE_DIFF for i in range(n)]
    freeze_ratio = float(np.mean(frozen[1:])) if n > 1 else 0.0
    intervals, start = [], None
    for i, f in enumerate(frozen + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            intervals.append([round(start / fps, 2), round(i / fps, 2)])
            start = None
    longest = max((b - a for a, b in intervals), default=0.0)
    median_motion = float(np.median(motion)) if n > 2 else float(np.mean(motion))
    jerk = float(np.median(np.abs(np.diff(motion[1:])))) if n > 3 else 0.0
    checks = [
        ("median_motion", round(median_motion, 5), Q4_THRESHOLDS["median_motion"],
         0.0015 <= median_motion <= 0.08),
        ("freeze_ratio", round(freeze_ratio, 4), Q4_THRESHOLDS["freeze_ratio"],
         freeze_ratio <= 0.45),
        ("longest_freeze_s", round(longest, 2),
         Q4_THRESHOLDS["longest_freeze_s"], longest <= 3.0),
        ("motion_jerk_median", round(jerk, 5),
         Q4_THRESHOLDS["motion_jerk_median"], jerk <= 0.02),
    ]
    return {"pass": all(c[3] for c in checks),
            "score": round(10 * sum(c[3] for c in checks) / len(checks), 2),
            "measured": {c[0]: c[1] for c in checks},
            "acceptance": [{"metric": c[0], "value": c[1],
                            "threshold": c[2], "pass": bool(c[3])}
                           for c in checks],
            "freeze_intervals": intervals, "thresholds": Q4_THRESHOLDS,
            "method": "بديل داخلي مطابق لصيغ الروبريك/Q4 (وحدة الجودة غائبة)"}


# ------------------------------------------------------------------ تنفيذ
_FONT_CANDIDATES = [
    os.path.expanduser("~/.local/share/fonts/Almarai/Almarai-ExtraBold.ttf"),
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _font(size: int):
    from PIL import ImageFont
    for p in _FONT_CANDIDATES:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_title_card(path_png: str, width: int, height: int, title: str,
                    subtitle: str = "") -> str:
    """بطاقة عنوان داكنة (خلفية متدرجة + خط أحمر + عنوان عربي RTL).
    الحركة تأتي من الدفع عند التركيب، لا من grain."""
    from PIL import Image, ImageDraw
    w, h = width, height
    top = np.array([16, 14, 22], dtype=np.float32)
    bottom = np.array([42, 18, 20], dtype=np.float32)
    grad = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    img = (top[None, None, :] * (1 - grad) + bottom[None, None, :] * grad)
    img = np.repeat(img, w, axis=1).astype(np.uint8)
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    # إطار رفيع وخط أحمر تحت العنوان (عناصر ثابتة الشكل، تتحرك بالدفع)
    m = int(min(w, h) * 0.06)
    d.rectangle([m, m, w - m, h - m], outline=(120, 40, 44), width=max(2, w // 270))
    title = title.strip() or "قصة جديدة"
    size = max(28, int(w * 0.085))
    font = _font(size)
    # لفّ بسيط بالكلمات حتى لا يخرج العنوان عن الإطار
    words, lines, cur = title.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=font) > w - 3 * m and cur:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    line_h = int(size * 1.35)
    y = h // 2 - line_h * len(lines) // 2
    for line in lines:
        d.text((w // 2, y), line, font=font, fill=(238, 232, 222),
               anchor="ma", direction="rtl", language="ar")
        y += line_h
    rule_y = y + int(size * 0.35)
    d.rectangle([w // 2 - w // 8, rule_y, w // 2 + w // 8,
                 rule_y + max(3, h // 320)], fill=(178, 34, 40))
    if subtitle.strip():
        d.text((w // 2, rule_y + int(size * 0.8)), subtitle.strip(),
               font=_font(max(20, int(size * 0.55))), fill=(190, 180, 168),
               anchor="ma", direction="rtl", language="ar")
    im.save(path_png)
    return path_png


def _extract_live_frame(src: str, period: dict, duration: float,
                        out_png: str) -> dict:
    """آخر فريم حي قبل الفترة (أو أول حي بعدها إن بدأت عند الصفر).
    يتحقق أن المستخرج ليس أسود، ويتراجع خطوات إن كان كذلك."""
    from PIL import Image
    candidates = []
    if period["start_s"] > 0.3:
        t = period["start_s"] - 0.15
        while t > max(0.0, period["start_s"] - 2.5) and len(candidates) < 8:
            candidates.append(round(t, 3))
            t -= 0.3
        origin = "آخر فريم حي قبل الفترة"
    else:
        t = period["end_s"] + 0.15
        while t < min(duration, period["end_s"] + 2.5) and len(candidates) < 8:
            candidates.append(round(t, 3))
            t += 0.3
        origin = "أول فريم حي بعد الفترة (لا حي قبلها)"
    for t in candidates:
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(t), "-i", src,
             "-frames:v", "1", "-y", out_png], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.isfile(out_png):
            continue
        gray = np.asarray(Image.open(out_png).convert("L"), dtype=np.float32)
        black_ratio = float((gray < BLACK_PIXEL).mean())
        if black_ratio <= BLACK_FRAME:
            return {"frame_time_s": t, "origin": origin,
                    "frame_black_ratio": round(black_ratio, 4),
                    "frame_mean_luma": round(float(gray.mean()), 2)}
    raise ValueError("تعذر العثور على فريم حي غير أسود حول الفترة")


def _render(src: str, out: str, info: dict, approved: list[dict],
            workdir: str) -> list[dict]:
    """تركيب القطع: حي كما هو، والمعتمد وحده يستبدل/يقص فترته.
    الصوت يُحفظ في التغطيات ويُقص مع القص فقط."""
    w, h, fps, dur = info["width"], info["height"], info["fps"], info["duration"]
    approved = sorted(approved, key=lambda p: p["start_s"])
    pieces = []          # (kind, start, end, proposal|None)
    cursor = 0.0
    for p in approved:
        if p["start_s"] > cursor + 0.04:
            pieces.append(("live", cursor, p["start_s"], None))
        if p["type"] != "cut":
            pieces.append((p["type"], p["start_s"], p["end_s"], p))
        cursor = max(cursor, p["end_s"])
    if cursor < dur - 0.04:
        pieces.append(("live", cursor, dur, None))
    if not pieces:
        raise ValueError("لا قطع للتركيب (قصّ كل المدة؟)")

    inputs = ["-i", src]
    filters, labels = [], []
    details = []
    img_idx = 1
    for n, (kind, s, e, p) in enumerate(pieces):
        seg_dur = round(e - s, 3)
        if kind == "live":
            filters.append(
                f"[0:v]trim=start={s:.3f}:end={e:.3f},setpts=PTS-STARTPTS,"
                f"fps={fps},scale={w}:{h},setsar=1,format=yuv420p[v{n}]")
        else:
            png = os.path.join(workdir, f"cover-{p['id']}.png")
            if kind == "title_card":
                make_title_card(png, w, h, p.get("title") or "")
                details.append({"proposal_id": p["id"], "kind": kind,
                                "title": p.get("title") or "(افتراضي)"})
            else:
                det = _extract_live_frame(src, p, dur, png)
                details.append({"proposal_id": p["id"], "kind": kind, **det})
            inputs += ["-loop", "1", "-framerate", str(fps),
                       "-t", str(seg_dur), "-i", png]
            if kind == "freeze_last":
                filters.append(
                    f"[{img_idx}:v]scale={w}:{h},fps={fps},"
                    f"trim=duration={seg_dur},setpts=PTS-STARTPTS,"
                    f"setsar=1,format=yuv420p[v{n}]")
            else:  # push_last / title_card: دفع بطيء حقيقي
                frames_n = max(2, int(round(seg_dur * fps)))
                fade = ""
                if kind == "title_card" and seg_dur > 1.0:
                    fade = (f",fade=t=in:st=0:d=0.40,"
                            f"fade=t=out:st={seg_dur - 0.40:.3f}:d=0.40")
                filters.append(
                    f"[{img_idx}:v]scale={w * 2}:{h * 2}:flags=lanczos,"
                    f"zoompan=z='1+{PUSH_ZOOM}*on/{frames_n}'"
                    f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                    f":d=1:s={w}x{h}:fps={fps},"
                    f"trim=duration={seg_dur},setpts=PTS-STARTPTS{fade},"
                    f"setsar=1,format=yuv420p[v{n}]")
            img_idx += 1
        if info["has_audio"]:
            filters.append(
                f"[0:a]atrim=start={s:.3f}:end={e:.3f},"
                f"asetpts=PTS-STARTPTS,aresample=48000[a{n}]")
            labels.append(f"[v{n}][a{n}]")
        else:
            labels.append(f"[v{n}]")
    n = len(pieces)
    if info["has_audio"]:
        filters.append("".join(labels) + f"concat=n={n}:v=1:a=1[vout][aout]")
        maps = ["-map", "[vout]", "-map", "[aout]",
                "-c:a", "aac", "-b:a", "160k"]
    else:
        filters.append("".join(labels) + f"concat=n={n}:v=1:a=0[vout]")
        maps = ["-map", "[vout]"]
    tmp_out = out + ".tmp.mp4"
    cmd = (["ffmpeg", "-v", "error", "-y"] + inputs
           + ["-filter_complex", ";".join(filters)] + maps
           + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
              "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp_out])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.isfile(tmp_out):
        if os.path.isfile(tmp_out):
            os.remove(tmp_out)
        raise RuntimeError(f"رندر التطبيق فشل: {r.stderr.strip()[:400]}")
    os.replace(tmp_out, out)
    return details


def apply_approved(src: str, out: str, proposals_doc: dict,
                   approved_ids, measure: bool = True) -> dict:
    """تطبيق الاقتراحات المعتمدة صراحة فقط. أي نقص اعتماد = رفض بلا كتابة.

    approved_ids: أرقام الاقتراحات المعتمدة (واحد على الأقل). يُتحقق من
    بصمة المصدر مقابل الاقتراحات، ومن عدم تكرار فترة، ومن أن المخرج ليس
    المصدر نفسه. يرجع تقريرًا فيه Q4 قبل/بعد بنفس العتبة."""
    ids = [int(i) for i in (approved_ids or [])]
    if not ids:
        raise ApprovalRefused(
            "لا اعتماد صريح: مرّر --approve مع رقم الاقتراح. لم يُلمس أي ملف.")
    if os.path.abspath(src) == os.path.abspath(out):
        raise ApprovalRefused("المخرج هو المصدر نفسه: الكتابة فوق الأصل مرفوضة")
    if not os.path.isfile(src):
        raise ValueError(f"ملف غير موجود: {src}")
    src_hash = sha256_file(src)
    if proposals_doc.get("source_sha256") != src_hash:
        raise ApprovalRefused(
            "بصمة المصدر لا تطابق الاقتراحات (ملف تغيّر بعد الاقتراح): "
            "أعد توليد الاقتراحات. لم يُلمس أي ملف.")
    by_id = {p["id"]: p for p in proposals_doc.get("proposals", [])}
    unknown = [i for i in ids if i not in by_id]
    if unknown:
        raise ApprovalRefused(f"أرقام اعتماد غير موجودة: {unknown}. لم يُلمس أي ملف.")
    approved = [by_id[i] for i in ids]
    period_ids = [p["period_id"] for p in approved]
    if len(set(period_ids)) != len(period_ids):
        raise ApprovalRefused("اعتمادان للفترة نفسها: اختر اقتراحًا واحدًا لكل فترة")
    for p in approved:
        if p.get("status") != STATUS_PENDING:
            raise ApprovalRefused(
                f"الاقتراح {p['id']} حالته «{p.get('status')}» لا «{STATUS_PENDING}»")

    info = probe(src)
    q4_before = measure_q4(src) if measure else None
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="black-freeze-") as workdir:
        details = _render(src, out, info, approved, workdir)
    out_info = probe(out)
    q4_after = measure_q4(out) if measure else None
    return {
        "applied": [{"id": p["id"], "type": p["type"], "label": p["label"],
                     "period_id": p["period_id"], "start_s": p["start_s"],
                     "end_s": p["end_s"], "status": STATUS_APPLIED,
                     "warnings": p["warnings"]} for p in approved],
        "render_details": details,
        "source": os.path.abspath(src), "source_sha256": src_hash,
        "output": os.path.abspath(out), "output_sha256": sha256_file(out),
        "duration_before_s": round(info["duration"], 3),
        "duration_after_s": round(out_info["duration"], 3),
        "q4_before": q4_before, "q4_after": q4_after,
        "note": "طُبّق المعتمد وحده؛ بقية الاقتراحات ما تزال بانتظار اعتماد",
    }


# ------------------------------------------------------------------ واجهة دمج
def propose_black_freeze_fixes(path: str, title: str = "",
                               min_duration_s: float = DRAMATIC_MAX_S) -> dict:
    """لدمج برنامج.py لاحقًا: اقتراحات فقط، بلا أي تعديل على الملف."""
    return detect_black_freeze(path, min_duration_s=min_duration_s, title=title)


def apply_approved_black_freeze_fix(path: str, out: str, proposals_doc: dict,
                                    approved_ids) -> dict:
    """لدمج برنامج.py لاحقًا: لا تطبيق إلا بأرقام اعتماد صريحة."""
    return apply_approved(path, out, proposals_doc, approved_ids)


# ------------------------------------------------------------------ CLI
def _print_proposals(doc: dict) -> None:
    print(f"المصدر: {doc['source']} ({doc['duration_s']}ث "
          f"{doc['width']}x{doc['height']})")
    if not doc["periods"]:
        print("لا فترات سواد مكتشفة.")
    for per in doc["periods"]:
        print(f"فترة {per['id']}: {per['start_s']:.2f}-{per['end_s']:.2f}ث "
              f"({per['duration_s']:.2f}ث، {per['position']}) {per['kind']} "
              f"ثقة {per['confidence']} تجميد {per['frozen_fraction']:.0%} "
              f"صوت {per['audio_rms_db']}dB — {per['reason']}")
    for p in doc["proposals"]:
        rec = " ★ موصى به" if p["recommended"] else ""
        print(f"  اقتراح {p['id']}: {p['label']} للفترة {p['period_id']} "
              f"[{p['status']}] ثقة {p['confidence']}{rec}")
        for w in p["warnings"]:
            print(f"    تحذير: {w}")
    for a in doc["freeze_only_alerts"]:
        print(f"تنبيه تجميد غير أسود: {a['start_s']}-{a['end_s']}ث — {a['note']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="معالجة تجميد السواد Q4 باقتراح واعتماد صريح فقط")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("اقتراح", aliases=["propose"])
    p.add_argument("input")
    p.add_argument("--title", default="")
    p.add_argument("--min-duration", type=float, default=DRAMATIC_MAX_S,
                   help="أقصر سواد يُقترح معالجته (افتراضي 1.0ث حماية للدرامي)")
    p.add_argument("-o", "--output", default="",
                   help="حفظ الاقتراحات JSON هنا")

    p = sub.add_parser("تطبيق", aliases=["apply"])
    p.add_argument("input")
    p.add_argument("--proposals", required=True)
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--approve", type=int, action="append", default=[],
                   metavar="N", help="رقم الاقتراح المعتمد (يُكرر لفترات عدة)")
    p.add_argument("--report", default="")

    p = sub.add_parser("قياس", aliases=["q4"])
    p.add_argument("input")

    args = ap.parse_args(argv)
    cmd = {"propose": "اقتراح", "apply": "تطبيق", "q4": "قياس"}.get(
        args.cmd, args.cmd)

    if cmd == "اقتراح":
        doc = detect_black_freeze(args.input,
                                  min_duration_s=args.min_duration,
                                  title=args.title)
        _print_proposals(doc)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False, indent=2)
            print(f"حُفظت الاقتراحات: {args.output}")
        return 0

    if cmd == "قياس":
        q4 = measure_q4(args.input)
        print(json.dumps(q4, ensure_ascii=False, indent=2))
        return 0 if q4["pass"] else 1

    # تطبيق: بوابة الاعتماد قبل أي كتابة، مع إثبات عدم التغير عند الرفض
    src_hash_before = sha256_file(args.input) if os.path.isfile(args.input) else None
    out_hash_before = sha256_file(args.output) if os.path.isfile(args.output) else None
    with open(args.proposals, encoding="utf-8") as f:
        doc = json.load(f)
    try:
        report = apply_approved(args.input, args.output, doc, args.approve)
    except ApprovalRefused as e:
        src_hash_after = sha256_file(args.input) if os.path.isfile(args.input) else None
        out_hash_after = sha256_file(args.output) if os.path.isfile(args.output) else None
        print(json.dumps({
            "refused": str(e),
            "source_sha256_before": src_hash_before,
            "source_sha256_after": src_hash_after,
            "source_unchanged": src_hash_before == src_hash_after,
            "output_existed_before": out_hash_before is not None,
            "output_unchanged": out_hash_before == out_hash_after,
        }, ensure_ascii=False, indent=2))
        return 2
    for a in report["applied"]:
        print(f"طُبّق الاقتراح {a['id']}: {a['label']} "
              f"{a['start_s']:.2f}-{a['end_s']:.2f}ث")
    print(f"المدة: {report['duration_before_s']}ث -> "
          f"{report['duration_after_s']}ث")
    qb, qa = report["q4_before"], report["q4_after"]
    print(f"Q4 قبل: {'ناجح' if qb['pass'] else 'فاشل'} {qb['score']}/10 "
          f"أطول تجميد {qb['measured']['longest_freeze_s']}ث")
    print(f"Q4 بعد: {'ناجح' if qa['pass'] else 'فاشل'} {qa['score']}/10 "
          f"أطول تجميد {qa['measured']['longest_freeze_s']}ث")
    print(f"المخرج: {report['output']}")
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"حُفظ التقرير: {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
