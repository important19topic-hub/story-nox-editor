#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""موجة-صوتية.py — الموديول القانوني لقمم الموجة الصوتية (F4).

نُقلت waveform_peaks هنا من واجهة-تايملاين.py (الخادم القديم 8766)
حتى لا يعتمد البرنامج القانوني (برنامج.py، 8770) على خادم متجاوَز.
السلوك مطابق حرفيًا للأصل: ffmpeg محلي s16le أحادي 8kHz، قمم
مطبّعة 0..1 بعدد buckets، وبلا مسار تُقرأ عينة الخام الافتراضية
(عينات-المراحل/تفريغ-وقص/خام-كلام.mp3) كما كان في الأصل.
ملاحظة: audio.py في الجذر له waveform_peaks أخرى مختلفة التوقيع
والناتج ([{t, peak_dB, rms_dB}]) — ليست هذه الدالة ولا بديلها.
"""
import os
import struct
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))          # البرنامج-النهائي/
STUDIO = os.path.dirname(HERE)                             # استوديو-الإنتاج/
SAMPLE = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص")


def waveform_peaks(path=None, buckets=120):
    """قمم موجة صوتية من ffmpeg محليًا (s16le أحادي 8kHz) للعرض في الواجهة."""
    path = path or os.path.join(SAMPLE, "خام-كلام.mp3")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn",
                        "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                       capture_output=True, timeout=300)
    raw = r.stdout
    n = len(raw) // 2
    if n == 0:
        return {"peaks": [], "duration": 0}
    samples = struct.unpack(f"<{n}h", raw[:n * 2])
    per = max(1, n // buckets)
    peaks = [round(max(abs(s) for s in samples[i:i + per]) / 32768, 3)
             for i in range(0, n, per)][:buckets]
    return {"peaks": peaks, "duration": round(n / 8000, 3)}
