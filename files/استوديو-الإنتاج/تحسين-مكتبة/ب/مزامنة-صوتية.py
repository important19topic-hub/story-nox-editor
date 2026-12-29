#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مزامنة كاميرات بالصوت — تحسين Prompt05 فوق sync_offset القائمة في برنامج-المونتاج.py
==================================================================================
القديم: مغلف صوت 100Hz + np.correlate خام بلا تطبيع: يتأثر بالكسب المختلف،
وبطول التداخل (ارتباط أطول يفوز)، ولا ثقة ولا تجاوز يدوي ولا محاذاة فريم.
الجديد هنا (ملف مستقل، لا يمس القديم):
 1) GCC-PHAT على موجة 16kHz مرشحة نطاقيًا (200–4000Hz): PHAT يلغي أثر الكسب
    المختلف ويخفف الضجيج الثابت، والدقة بالعينة لا بـ10ms.
 2) تداخل جزئي: البحث محصور بإزاحات تترك تداخلًا >= min_overlap، والثقة
    تُحسب على الجزء المتداخل فقط بارتباط مطبّع (لا يكافئ طولًا أطول).
 3) ثقة معلنة 0–1 من: قمة PHAT، الارتباط المطبّع عند الإزاحة، نسبة التداخل،
    وبُعد القمة الثانية. حكم: عالية/متوسطة/منخفضة؛ المنخفضة لا تُوضع تلقائيًا.
 4) وضع تلقائي: نقاط قص البداية للكاميرتين على خط زمني مشترك + مدة مشتركة.
 5) ±1 فريم: إزاحة بالفريمات عند fps معلن + باقي بالملي ثانية بعد المحاذاة.
 6) تجاوز يدوي: --manual-offset ثوانٍ أو --manual-frames، يتخطى الكشف ويُوسم.

تعريف الإزاحة: موجبة = الكاميرا الأخرى بدأت التسجيل بعد المرجع، أي محتواها
عند t=0 يقابل المرجع عند t=offset، فيُقص من بداية المرجع بمقدارها.

الاستخدام:
  python3 مزامنة-صوتية.py مرجع.mp4 أخرى.mp4 [--fps 25] [--min-overlap 1.0]
  python3 مزامنة-صوتية.py مرجع.mp4 أخرى.mp4 --manual-frames 34 --fps 25
رمز الخروج: 0 ثقة كافية/يدوي، 1 ثقة منخفضة (لا وضع تلقائي)، 2 خطأ.
"""
import argparse, json, subprocess, sys

import numpy as np

SR = 16000


def decode_mono(path):
    """صوت أحادي 16kHz مرشح نطاقيًا؛ غياب مسار صوت = خطأ صريح لا صفر صامت."""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR),
         "-af", "highpass=f=200,lowpass=f=4000", "-f", "s16le", "-"],
        capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float64) / 32768.0
    if r.returncode != 0 or len(a) < SR // 2:
        raise ValueError(f"لا صوت قابل للفك في: {path}")
    return a - a.mean()


def _gcc_phat(a, b, lag_min, lag_max):
    """يعيد (lag بالعينات, منحنى PHAT). lag موجب = b بدأت بعد a (تُتحقق بالاختبار)."""
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    A, B = np.fft.rfft(a, n), np.fft.rfft(b, n)
    cross = A * np.conj(B)
    # إبسيلون نسبي لا مطلق: المطلق يضخّم خانات طيفية شبه صفرية (صمت/نغمات
    # متفرقة) فيصنع قمة وهمية عند فرق مدد المقطعين — لوحظ فعليًا في الاختبار.
    cross /= np.abs(cross) + 1e-6 * np.abs(cross).max()
    corr = np.fft.irfft(cross, n)
    # corr[k] يقابل إزاحة k، وcorr[n-k] يقابل -k؛ نرتب من -max_lag إلى +max_lag
    lags = np.arange(lag_min, lag_max + 1)
    vals = corr[lags % n]
    return lags, vals


def _norm_corr_at(a, b, lag):
    """ارتباط مطبّع على التداخل فقط عند lag (عينات، موجب = b متأخرة البدء)."""
    if lag >= 0:
        x, y = a[lag:lag + len(b)], b[:len(a) - lag]
    else:
        x, y = a[:len(b) + lag], b[-lag:-lag + len(a)]
    m = min(len(x), len(y))
    if m < SR // 4:
        return 0.0, m / SR
    x, y = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
    den = np.sqrt((x @ x) * (y @ y))
    return (float(x @ y / den) if den else 0.0), m / SR


def placement(ref_dur, other_dur, offset):
    """وضع تلقائي على خط مشترك: قص بداية كل كاميرا والمدة المشتركة."""
    ref_trim = max(0.0, offset)
    other_trim = max(0.0, -offset)
    common = min(ref_dur - ref_trim, other_dur - other_trim)
    return {"قص_بداية_المرجع_ثانية": round(ref_trim, 4),
            "قص_بداية_الأخرى_ثانية": round(other_trim, 4),
            "مدة_مشتركة_ثانية": round(common, 4)}


def sync(ref, other, fps=25.0, min_overlap=1.0, manual_offset=None):
    a, b = decode_mono(ref), decode_mono(other)
    ref_dur, other_dur = len(a) / SR, len(b) / SR
    if manual_offset is not None:
        offset, conf, verdict, detail = float(manual_offset), None, "يدوي", {}
    else:
        # مدى غير متماثل: إزاحة موجبة حدها مدة المرجع، وسالبة حدها مدة
        # الأخرى؛ المتماثل كان يقصي تداخلًا جزئيًا مشروعًا (لوحظ بالاختبار)
        lag_max = int(len(a) - min_overlap * SR)
        lag_min = -int(len(b) - min_overlap * SR)
        if lag_max <= 0 or lag_min >= 0:
            raise ValueError("المقطعان أقصر من حد التداخل الأدنى")
        lags, vals = _gcc_phat(a, b, lag_min, lag_max)
        i = int(np.argmax(vals))
        lag, peak = int(lags[i]), float(vals[i])
        # قمة ثانية بعيدًا عن الأولى بـ>100ms: قريبة منها = التباس (تكرار دوري)
        mask = np.abs(lags - lag) > SR // 10
        second = float(vals[mask].max()) if mask.any() else 0.0
        nc, overlap = _norm_corr_at(a, b, lag)
        overlap_ratio = overlap / min(ref_dur, other_dur)
        # ثقة مركبة معلنة الأوزان، كل مكوّن محصور 0–1
        parts = {
            "قمة_phat": round(min(1.0, max(0.0, peak * 20)), 3),
            "ارتباط_مطبّع": round(min(1.0, max(0.0, nc)), 3),
            "نسبة_التداخل": round(min(1.0, overlap_ratio), 3),
            "تميّز_القمة": round(min(1.0, max(0.0, 1 - second / peak))
                                 if peak > 0 else 0.0, 3),
        }
        conf = round(0.35 * parts["ارتباط_مطبّع"] + 0.30 * parts["قمة_phat"]
                     + 0.20 * parts["تميّز_القمة"] + 0.15 * parts["نسبة_التداخل"], 3)
        verdict = ("عالية" if conf >= 0.65 else
                   "متوسطة" if conf >= 0.40 else "منخفضة")
        if nc < 0.30:  # بوابة صلبة: قمة بلا ارتباط فعلي لا تُوضع تلقائيًا أبدًا
            verdict = "منخفضة"
        offset = lag / SR
        detail = {"مكونات_الثقة": parts, "ارتباط_مطبّع": round(nc, 4),
                  "تداخل_ثانية": round(overlap, 3),
                  "قمة_ثانية_نسبية": round(second / peak, 3) if peak else None}
    place = placement(ref_dur, other_dur, offset)
    frames = int(round(offset * fps))
    aligned = frames / fps
    return {
        "مرجع": ref, "أخرى": other,
        "إزاحة_ثانية": round(offset, 4),
        "إزاحة_فريمات": frames, "fps": fps,
        "إزاحة_محاذاة_فريم_ثانية": round(aligned, 4),
        "باقي_بعد_المحاذاة_ms": round(abs(offset - aligned) * 1000, 2),
        "داخل_فريم_واحد": abs(offset - aligned) <= 1.0 / fps,
        "ثقة": conf, "حكم_الثقة": verdict,
        "وضع_تلقائي_مسموح": verdict != "منخفضة"
                             and place["مدة_مشتركة_ثانية"] > 0,
        "مدة_المرجع_ثانية": round(ref_dur, 3),
        "مدة_الأخرى_ثانية": round(other_dur, 3),
        "وضع": place, **detail,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="مزامنة كاميرتين بالصوت GCC-PHAT")
    ap.add_argument("ref"); ap.add_argument("other")
    ap.add_argument("--fps", type=float, default=25.0)
    ap.add_argument("--min-overlap", type=float, default=1.0)
    ap.add_argument("--manual-offset", type=float, default=None,
                    help="تجاوز يدوي بالثواني (موجب = الأخرى بدأت بعد المرجع)")
    ap.add_argument("--manual-frames", type=int, default=None,
                    help="تجاوز يدوي بالفريمات عند --fps")
    a = ap.parse_args()
    manual = a.manual_offset
    if a.manual_frames is not None:
        manual = a.manual_frames / a.fps
    try:
        rep = sync(a.ref, a.other, fps=a.fps, min_overlap=a.min_overlap,
                   manual_offset=manual)
    except (ValueError, FileNotFoundError) as e:
        print(json.dumps({"خطأ": str(e)}, ensure_ascii=False)); sys.exit(2)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    sys.exit(0 if rep["وضع_تلقائي_مسموح"] else 1)
