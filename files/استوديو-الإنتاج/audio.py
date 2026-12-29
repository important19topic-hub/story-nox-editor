#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audio.py — تنظيف وتطبيع علو الصوت + سقف مؤثرات (Story Nox، Linux، بالكود فقط)
================================================================================
جولة أقوى أ (صوت): معالجة أضعف نقطة سابقة — الناتج كان يقف عند -18.5 LUFS
وذروته بعد AAC تتجاوز -1.5 (-1.27) رغم أن الهدف -16/-1.5. الأسباب المقاسة:
 1) التنظيف القديم ضاغط واحد بلا تعويض كسب: خفّض الراوي من -22.7 إلى
    -25.83 LUFS، فصار على التطبيع رفع ~10dB دفعة واحدة.
 2) التطبيع كسب خطي + محدّد عند -1.5 بالضبط: لا هامش لذروة ما بين العينات
    ولا لتجاوز AAC، وكسبه مقيّد بسقف الذروة+3 فلا يبلغ -16 أصلًا.
العلاج المرحلي هنا:
 - تنظيف: highpass + إزالة ضجيج متكيفة مع أرضية ضجيج مقاسة من أهدأ نافذة
   (لا رقم ثابت أعمى) + ضاغطان متدرجان بعتبات متكيفة مع علو المدخل
   وتعويض كسب، فينخفض عامل الذروة (crest) بلطف قبل أي رفع كبير.
 - تطبيع: كسب نحو الهدف + ضاغط ذروة سريع يمسك القمم فقط + محدّد lookahead
   عند رفع العينة إلى 192kHz (يمسك ذروة ما بين العينات) بسقف داخلي
   true_peak-0.5dB هامشًا لـAAC، ثم قياس وتصحيح حتى 4 محاولات.
 - ducking بعتبة متكيفة مع علو الراوي المقاس (لا 0.02 ثابتة)، وتلاشي
   قصير على أطراف المؤثر ضد النقرات، وسقف المؤثر كما كان (لا يغطي الجملة).
 - أدوات واجهة: waveform_peaks (موجة صوتية) وaudio_inspector (مفتش صوت).
كل الدوال تتحقق من المدخلات وترفع خطأ واضحًا بدل إنتاج ملف صامت/تالف.
"""
import array, json, math, os, re, shutil, subprocess, tempfile

TARGET_LUFS = -16.0
TRUE_PEAK = -1.5
SFX_CEILING_LUFS = -28.0     # سقف مطلق للمؤثر الواحد قبل المكس
SFX_BELOW_VOICE_DB = 12.0    # المؤثر أخفض من الراوي بهذا الهامش على الأقل
# إعدادات منصات اختيارية (لا تغيّر الافتراضي -16 المعتمد للقناة)
PLATFORM_LUFS = {"يوتيوب": -14.0, "شورتس": -14.0, "تيك-توك": -16.0,
                 "افتراضي": TARGET_LUFS}


def _run(cmd, timeout=600):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as e:
        raise RuntimeError(f"أداة غير موجودة: {cmd[0]}") from e
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"انتهت مهلة {timeout}ث: {' '.join(map(str, cmd[:4]))}") from e
    if r.returncode != 0:
        raise RuntimeError(f"فشل: {' '.join(map(str, cmd[:6]))}\n{r.stderr[-1200:]}")
    return r


def _require_file(path, label="الملف"):
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"{label} غير موجود: {path}")
    if os.path.getsize(path) == 0:
        raise ValueError(f"{label} فارغ (0 بايت): {path}")


def _check_targets(target_lufs, true_peak):
    for name, v, lo, hi in (("target_lufs", target_lufs, -40.0, -6.0),
                            ("true_peak", true_peak, -9.0, -0.3)):
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError(f"{name} خارج النطاق الآمن [{lo}, {hi}]: {v!r}")


def measure_loudness(path):
    """{input_i, input_tp, ...} أو None إن كان الصوت صامتًا/غير قابل للقياس."""
    _require_file(path, "ملف قياس الصوت")
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "loudnorm=print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return None
    try:
        j = json.loads(m.group(0))
        if not math.isfinite(float(j["input_i"])):
            return None
    except (ValueError, KeyError):
        return None
    return j


def _summary(j):
    if j is None:
        return None
    return {"LUFS": round(float(j["input_i"]), 2),
            "ذروة_dBTP": round(float(j["input_tp"]), 2)}


def _pcm_mono(path, sr=16000, max_s=180):
    """عينات float أحادية للتحليل (أرضية ضجيج/موجة) — أول max_s ثانية."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-t", str(max_s),
                        "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return array.array("f"), sr
    a = array.array("f")
    a.frombytes(r.stdout[:len(r.stdout) // 4 * 4])
    return a, sr


def noise_floor_db(path, window_s=0.4):
    """أرضية الضجيج: RMS أهدأ نافذة (dBFS) أو None إن تعذر/كان صامتًا تمامًا.

    تُستخدم لتكييف إزالة الضجيج بدل nf ثابت: ملف نظيف لا يُعالج بقوة
    ملف صاخب، وملف صاخب لا يبقى ضجيجه لأن الرقم الثابت كان أخفض منه.
    """
    _require_file(path, "ملف قياس الضجيج")
    a, sr = _pcm_mono(path)
    n = int(window_s * sr)
    if len(a) < n:
        return None
    best = None
    step = max(1, n // 2)
    for i in range(0, len(a) - n + 1, step):
        seg = a[i:i + n]
        rms = math.sqrt(sum(x * x for x in seg) / n)
        if best is None or rms < best:
            best = rms
    if not best or best <= 1e-7:
        return None
    return round(20 * math.log10(best), 2)


def waveform_peaks(path, buckets=240):
    """قمم موجة للواجهة (تحسين 10): [{t, peak_dB, rms_dB}] بعدد buckets."""
    _require_file(path, "ملف الموجة")
    if not isinstance(buckets, int) or not 8 <= buckets <= 4000:
        raise ValueError(f"buckets خارج النطاق [8,4000]: {buckets!r}")
    a, sr = _pcm_mono(path, sr=16000, max_s=3600)
    if not a:
        raise ValueError("لا عينات صوتية في الملف")
    per = max(1, len(a) // buckets)
    out = []
    for b in range(buckets):
        seg = a[b * per:(b + 1) * per]
        if not seg:
            break
        peak = max(abs(x) for x in seg)
        rms = math.sqrt(sum(x * x for x in seg) / len(seg))
        db = lambda v: round(20 * math.log10(v), 2) if v > 1e-7 else -90.0
        out.append({"t": round(b * per / sr, 3), "peak_dB": db(peak),
                    "rms_dB": db(rms)})
    return out


def audio_inspector(path):
    """مفتش صوت للواجهة (تحسين 12): علو/ذروة/مدى/أرضية ضجيج/عامل ذروة."""
    _require_file(path, "ملف مفتش الصوت")
    j = measure_loudness(path)
    info = {"ملف": path, "علو": _summary(j),
            "LRA": round(float(j["input_lra"]), 2) if j else None,
            "أرضية_ضجيج_dBFS": noise_floor_db(path)}
    if j:
        info["عامل_ذروة_dB"] = round(float(j["input_tp"]) - float(j["input_i"]), 2)
        info["انحراف_عن_الهدف_LUFS"] = round(float(j["input_i"]) - TARGET_LUFS, 2)
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_name,sample_rate,channels",
                        "-of", "json", path], capture_output=True, text=True)
    try:
        p = json.loads(r.stdout)
        info["مدة_ثانية"] = round(float(p["format"]["duration"]), 2)
        s = (p.get("streams") or [{}])[0]
        info["codec"] = s.get("codec_name")
        info["sample_rate"] = s.get("sample_rate")
        info["channels"] = s.get("channels")
    except Exception:
        pass
    return info


def normalize_loudness(src, out, target_lufs=TARGET_LUFS, true_peak=TRUE_PEAK):
    """تطبيع مرحلي بمرورين مع نسخ الفيديو كما هو. آمن عند src==out.

    كسب نحو الهدف (مقيّد بأن لا يدخل المحدّد أكثر من +6dB فوق الكسب الآمن
    للذروة حتى لا يُسحق الكلام) ثم ضاغط ذروة سريع ثم محدّد lookahead عند
    192kHz بسقف داخلي true_peak-0.5 (هامش AAC/ما بين العينات)، وقياس
    وتصحيح حتى 4 محاولات. يعيد قياس البعد مع عدد المحاولات وهل كان
    محدودًا بالذروة فعلًا.
    """
    _require_file(src, "مصدر التطبيع")
    _check_targets(target_lufs, true_peak)
    measured = measure_loudness(src)
    if measured is None:  # صامت: لا نرفع ضجيجًا؛ انسخ ودع proof يحكم
        if os.path.abspath(src) != os.path.abspath(out):
            os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
            shutil.copy(src, out)
        return None
    gain_target = target_lufs - float(measured["input_i"])
    gain_safe = true_peak - 0.3 - float(measured["input_tp"])
    gain = min(gain_target, gain_safe + 6.0)
    inner_peak = true_peak - 0.5
    limit = round(10 ** (inner_peak / 20), 4)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    attempts, result = 0, None
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, "norm" + (os.path.splitext(out)[1] or ".mp4"))
        codec = "pcm_s16le" if tmp.lower().endswith(".wav") else "aac"
        for attempts in range(1, 5):
            # ضاغط الذروة فقط عند رفع محدود بالذروة؛ عند الخفض أو الكسب
            # الخطي الآمن كان يسحق الجسم بلا حاجة (ظهر في اختبار إشارة
            # أعلى من الهدف أصلًا: -13.95 -> -17.05 بدل -16)
            peak_comp = (f"acompressor=threshold={inner_peak - 3.5:.1f}dB:"
                         f"ratio=6:attack=1:release=80:knee=3,"
                         if gain_target > gain_safe else "")
            af = (f"volume={gain:.2f}dB," + peak_comp +
                  f"aresample=192000,"
                  f"alimiter=limit={limit}:attack=2:release=60:"
                  f"level=false:latency=true,"
                  f"aresample=48000")
            _run(["ffmpeg", "-y", "-v", "error", "-i", src, "-map", "0:v?",
                  "-map", "0:a", "-c:v", "copy", "-af", af, "-c:a", codec,
                  "-ar", "48000", tmp])
            result = _summary(measure_loudness(tmp))
            if result is None:
                break
            if result["ذروة_dBTP"] > true_peak:  # تجاوز فعلي: اخفض وأعد
                gain -= result["ذروة_dBTP"] - true_peak + 0.2
                continue
            err = target_lufs - result["LUFS"]
            if abs(err) > 0.45 and attempts < 4:
                # رفع إضافي مقيّد بهامش الذروة المقاس فعليًا: تجاهله جعل
                # الحلقة تتذبذب (خفض للذروة ثم رفع للعلو) وتنتهي المحاولات
                # فوق حد الذروة (جولة أقوى ج: -0.72 dBTP رغم سقف داخلي -2).
                step = max(-2.5, min(2.5, err * 0.9))
                if step > 0:
                    headroom = true_peak - 0.3 - result["ذروة_dBTP"]
                    step = min(step, max(0.0, headroom))
                    if step < 0.05:  # لا هامش: العلو الحالي هو السقف الآمن
                        break
                gain += step
                continue
            break
        shutil.move(tmp, out)
    if result is not None:
        result["كسب_dB"] = round(gain, 2)
        result["محاولات_قياس"] = attempts
        result["سقف_داخلي_dBTP"] = inner_peak
        result["محدود_بالذروة"] = bool(
            result["LUFS"] < target_lufs - 0.7
            and result["ذروة_dBTP"] >= true_peak - 0.6)
        result["قبل"] = _summary(measured)
    return result


def clean_voice_filter(denoise_db=-28, highpass_hz=70, level_offset_db=0.0,
                       denoise_nr=10):
    """سلسلة تنظيف راوٍ مرحلية كفلتر واحد (قابلة للدمج في أي رندر).

    ضاغط أول لطيف (تسوية جمل) بتعويض كسب + ضاغط ثانٍ أسرع (قمم)،
    بعتبات تُزاح بـlevel_offset_db لتناسب علو المدخل المقاس.
    """
    if not -60 <= denoise_db <= -10:
        raise ValueError(f"denoise_db خارج النطاق الآمن [-60,-10]: {denoise_db}")
    if not 40 <= highpass_hz <= 150:
        raise ValueError(f"highpass_hz خارج النطاق الآمن [40,150]: {highpass_hz}")
    if not -15 <= level_offset_db <= 15:
        raise ValueError(f"level_offset_db خارج النطاق [-15,15]: {level_offset_db}")
    if not 1 <= denoise_nr <= 24:
        raise ValueError(f"denoise_nr خارج النطاق [1,24]: {denoise_nr}")
    t1 = -24 + level_offset_db
    t2 = -16 + level_offset_db
    return (f"highpass=f={highpass_hz},"
            f"afftdn=nr={denoise_nr}:nf={denoise_db}:tn=1,"
            f"acompressor=threshold={t1:.1f}dB:ratio=3:attack=10:"
            f"release=220:knee=6:makeup=3dB,"
            f"acompressor=threshold={t2:.1f}dB:ratio=4:attack=3:"
            f"release=120:knee=4,"
            f"aresample=48000")


def clean_voice(src, out, denoise_db=None):
    """تنظيف صوت فقط (WAV 48k) دون تطبيع علو — التطبيع خطوة أخيرة منفصلة.

    denoise_db=None يعني تكييفًا: nf من أرضية الضجيج المقاسة، وقوة
    الإزالة من نسبة الإشارة للضجيج، وعتبات الضغط من علو المدخل.
    يعيد قياس البعد + ما طُبّق فعلًا (للتقرير لا للتخمين).
    """
    _require_file(src, "مصدر تنظيف الصوت")
    before = measure_loudness(src)
    floor = noise_floor_db(src)
    offset = 0.0
    if before is not None:
        offset = max(-10.0, min(10.0, float(before["input_i"]) - (-23.0)))
    if denoise_db is None:
        denoise_db = -28 if floor is None else max(-45, min(-20, round(floor + 6)))
    snr = None
    nr = 10
    if before is not None and floor is not None:
        snr = round(float(before["input_i"]) - floor, 2)
        nr = 6 if snr > 35 else 10 if snr > 22 else 14
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, "clean.wav")
        _run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vn",
              "-af", clean_voice_filter(denoise_db, level_offset_db=offset,
                                        denoise_nr=nr),
              "-c:a", "pcm_s16le", tmp])
        shutil.move(tmp, out)
    result = _summary(measure_loudness(out)) or {}
    result.update({"قبل": _summary(before), "أرضية_ضجيج_dBFS": floor,
                   "نسبة_إشارة_لضجيج_dB": snr, "nf_مطبق": denoise_db,
                   "قوة_إزالة_nr": nr, "إزاحة_عتبات_dB": round(offset, 2)})
    return result


def sfx_gain_db(sfx_lufs, voice_lufs=None, ceiling_lufs=SFX_CEILING_LUFS,
                below_voice_db=SFX_BELOW_VOICE_DB, max_raise_db=6.0):
    """كسب المؤثر نحو السقف: خفض بلا حد، ورفع محدود (+6dB) إن كان أهدأ منه.

    السقف نفسه لا يُتجاوز أبدًا؛ الرفع المحدود يمنع مؤثرًا خافتًا أصلًا
    (طرقة باب -41 LUFS في العينة) من الاختفاء تحت الراوي.
    """
    cap = ceiling_lufs
    if voice_lufs is not None:
        cap = min(cap, voice_lufs - below_voice_db)
    return round(min(max_raise_db, cap - sfx_lufs), 2), round(cap, 2)


def _duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def mix_sfx_under_voice(voice, sfx, out, sfx_at=0.0,
                        ceiling_lufs=SFX_CEILING_LUFS,
                        below_voice_db=SFX_BELOW_VOICE_DB, duck=True):
    """مكس مؤثر واحد فوق صوت الراوي بسقف مقاس + ducking متكيف، ثم تطبيع.

    عتبة الـducking من علو الراوي المقاس (12dB تحت علوه المتكامل)
    لا رقم ثابت: راوٍ هادئ كان لا يُشغّل الـducking أصلًا بالعتبة
    القديمة، وراوٍ عالٍ كان يخنق المؤثر طوال الوقت.
    يعيد تقريرًا كاملًا؛ يرفع خطأ إن كان أي مدخل صامتًا — لا مكس أعمى.
    """
    _require_file(voice, "صوت الراوي")
    _require_file(sfx, "المؤثر الصوتي")
    if isinstance(sfx_at, bool) or not isinstance(sfx_at, (int, float)) \
            or sfx_at < 0 or not math.isfinite(sfx_at):
        raise ValueError(f"sfx_at غير صالح: {sfx_at!r}")
    vm, sm = measure_loudness(voice), measure_loudness(sfx)
    if vm is None:
        raise ValueError("صوت الراوي صامت/غير قابل للقياس — لا مكس")
    if sm is None:
        raise ValueError("المؤثر صامت/غير قابل للقياس — لا مكس")
    gain, cap = sfx_gain_db(float(sm["input_i"]), float(vm["input_i"]),
                            ceiling_lufs, below_voice_db)
    delay_ms = int(round(sfx_at * 1000))
    sfx_dur = _duration(sfx)
    fade_out_at = max(0.0, sfx_dur - 0.05)
    thr_db = max(-50.0, min(-18.0, float(vm["input_i"]) - 12.0))
    thr = round(10 ** (thr_db / 20), 5)
    fc = (f"[1:a]aresample=48000,volume={gain}dB,"
          f"afade=t=in:st=0:d=0.02,afade=t=out:st={fade_out_at:.3f}:d=0.05,"
          f"adelay={delay_ms}|{delay_ms}[fx];"
          f"[0:a]aresample=48000,asplit=2[vo][key];")
    if duck:
        fc += (f"[fx][key]sidechaincompress=threshold={thr}:ratio=8:"
               f"attack=3:release=300:knee=6[fxd];")
    else:
        fc += "[fx]anull[fxd];"
    fc += "[vo][fxd]amix=inputs=2:duration=first:normalize=0[mix]"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        mixed = os.path.join(td, "mixed.wav")
        _run(["ffmpeg", "-y", "-v", "error", "-i", voice, "-i", sfx,
              "-filter_complex", fc, "-map", "[mix]",
              "-c:a", "pcm_s16le", "-ar", "48000", mixed])
        final = normalize_loudness(mixed, out)
    return {"راوي_قبل": _summary(vm), "مؤثر_قبل": _summary(sm),
            "سقف_المؤثر_LUFS": cap, "كسب_المؤثر_dB": gain,
            "موضع_المؤثر_ثانية": sfx_at, "ducking": bool(duck),
            "عتبة_ducking_dB": round(thr_db, 2), "ناتج": final}
