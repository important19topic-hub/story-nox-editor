#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""أدوات صوت ومهام — وحدة مستقلة للدمج في برنامج.py (لا تعدّله).

ثلاث قدرات محلية مجانية، كل دالة ترجع dict منظمًا فيه ok دائمًا،
والأخطاء المتوقعة ترجع {"ok": False, "code": ..., "error": ...}
بدل الاستثناءات:

1) Audio Plugins: سجل معلن لإضافات صوت محلية عبر مرشحات ffmpeg
   (EQ / Compressor / De-esser / Gate / Reverb خفيف بـaecho).
   إضافة مجهولة أو بارامتر خارج الحدود = رفض صريح قبل أي تشغيل.
   التطبيق يقيس قبل/بعد (RMS وذروة dBFS والمدة) ولا يكتب فوق ملف
   قائم إلا بـoverwrite=True صريح، ولا يحذف شيئًا أبدًا.

2) Multicam: مزامنة كاميرتين بارتباط متقاطع (cross-correlation) على
   غلاف طاقة الصوت (خشن 10ms ثم دقيق 1ms حول القمة)، واقتراح قطع
   متناوب بحالة pending_approval وapplied=False دائمًا؛ لا تطبيق آلي
   ولا رندر من هذه الوحدة — الاعتماد قرار بشري لاحق.

3) Render Queue: قائمة مهام تصدير متتابعة دائمة على القرص (JSON،
   كتابة ذرية بـos.replace). الأوامر تُبنى من Presets معلنة فقط
   وتُنفذ argv بلا shell أبدًا؛ لا بارامترات حرة ولا حذف ملفات:
   الإلغاء يغيّر الحالة فقط، وffmpeg يعمل بـ-n فلا يكتب فوق قائم.

4) مواصفات مهمة رندر Deliver (apply_render_job_spec): قدرة opt-in
   صريحة تطبّق فعليًا أبعاد/FPS/بتريت فيديو وصوت/نطاق In-Out/اسم
   ملف مهمة الواجهة (شكل settings في لوحة Deliver) بتمريرة ترميز
   من النهائي الذي مرّ ببوابات التصدير، إلى ملف جديد باسم المهمة
   دون استبدال النهائي أو إعادة ادعاء بواباته على المشتق. بلا
   مواصفات (None) لا يُنشأ شيء ويبقى السلوك القائم حرفيًا. تحقق
   صارم: قيمة فاسدة/خارج نطاق معقول = رفض بسبب مسمّى وصفر ملف
   ناتج، بلا تقريب/قصّ صامت؛ وما لا يقبل التطبيق فيزيائيًا
   (بتريت ProRes/WAV) يُعلن في النتيجة لا يُدّعى.

5) برهان كودكات العقد وproof على المشتق: كل تركيبة (format, codec)
   في JOB_SPEC_CODECS تُرندر فعليًا وتُتحقق ffprobe باسم الكودك
   نفسه (h265=hevc في ffprobe)؛ مشفّر غائب في ffmpeg المحلي =
   رفض job_spec_encoder_missing قبل أي ناتج. وprove_derived_output
   opt-in صريح يشغّل proof القانونية القائمة (../proof.py: فك
   ترميز/سواد/تجميد/صمت/LUFS/ذروة/تزامن مدد) على ملف المشتق نفسه
   ويعيد تقريرًا منسوبًا لاسمه وبصمته SHA-256، بلا ادعاء بوابات
   النهائي عليه وبلا حذف أي ملف عند الفشل؛ بلا opt-in لا يُشغَّل
   شيء ولا يُنشأ ملف. المشتق الصوتي وحده (wav/mp3 بلا مسار
   فيديو) له فرع proof صوتية بحدود proof القانونية نفسها: فك
   ترميز كامل وصمت وLUFS وذروة dBTP ومدة فعلية، وفحوص الفيديو
   (سواد/تجميد/تزامن صورة) تُعلن skipped بسبب «لا مسار فيديو»
   لا فشلًا ولا نجاحًا مدّعى؛ الفاسد/الصامت/غير القابل للفك
   يفشل مسمّى السبب ويبقى على القرص. تعدد مسارات الصوت يُقاس
   كل مسار منه على حدة (مدة/فك ترميز/صمت/LUFS/ذروة/معدل عينة،
   منسوبًا برقمه 0:a:N ورقم مساره وكودكه) وفشل أي مسار صامت/
   فاسد مسمّى باسمه؛ وصورة غلاف mp3 المرفقة تُكشف وتُعلن
   (وجود/أبعاد/كودك عبر ffprobe) دون ادعاء فحص بصري لمحتواها.

6) مواصفة مهمة بتمريرة واحدة (render_single_pass_job_spec): opt-in
   صريح يرندر مواصفة Deliver مباشرة داخل استدعاء ffmpeg نفسه الذي
   ينفّذ filter_complex المشروع (مدخلات + غراف من المستدعي بملصقي
   [vout]/[aout])، فلا ملف نهائي وسيط ولا إعادة ترميز ثانية تفقِد
   جودة ووقتًا. بلا مواصفة (None) لا يُنشأ شيء. vp9 مستثنى مسمّى
   لأن بتريته المستهدف يتطلب تمريرتي libvpx (مقاس) — يبقى على
   apply_render_job_spec. الناتج هنا هو النهائي نفسه: بوابات ما
   بعد التصدير وproof يجب أن تُقاس عليه هو، ولا ادعاء موروثًا.

7) توصيل التمريرة الواحدة بمسار التصدير (export_single_pass_job):
   عقد الربط الجاهز للاستدعاء من برنامج.py بعلم opt_in صريح
   (is True حصرًا)؛ بلا علم وبلا مواصفة لا شيء يُنشأ والسلوك
   القائم حرفيًا، ومواصفة بلا علم أو علم بلا مواصفة رفض مسمّى
   صفر ناتج. تعارضات تصدير معلنة من المستدعي (كلمة/مقسّم/Q2
   لاحق/غراف بعدي...) ترفض مسمّاة قبل أي رندر فيبقى مسار
   apply_render_job_spec هو البديل المعلن. عند التفعيل: رندر
   تمريرة واحدة ثم proof القانونية وبوابات 08/14/15 على الناتج
   نفسه حتمًا (لا علم فرعي لإسقاطهما)، وفشل أيٍّ منهما يحجب ok
   بسبب مسمّى والناتج يبقى على القرص بلا حذف؛ المواصفة الصوتية
   وحدها بواباتها skipped_declared بسبب «لا مسار فيديو» وproof
   صوتية. لا اعتماد نشر من هذه الدالة أبدًا.

لا اعتماديات خارج المكتبة القياسية + ffmpeg/ffprobe المحليين.
"""
from __future__ import annotations

import array
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import time
import uuid
import wave

VERSION = "audio-tools-tasks/1"
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"


def _err(code, error, **extra):
    d = {"ok": False, "code": code, "error": error}
    d.update(extra)
    return d


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(float(v))


# ---------------------------------------------------------------- قياس صوت
def _decode_mono_s16(path, sample_rate=None):
    """يفك أي ملف صوت/فيديو إلى عينات mono s16 عبر ffmpeg (بلا shell).
    يرجع (array('h'), sample_rate) أو None عند الفشل."""
    cmd = [FFMPEG, "-nostdin", "-v", "error", "-i", str(path),
           "-vn", "-ac", "1"]
    if sample_rate:
        cmd += ["-ar", str(int(sample_rate))]
    cmd += ["-f", "s16le", "-"]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if p.returncode != 0 or not p.stdout:
        return None
    a = array.array("h")
    a.frombytes(p.stdout[: len(p.stdout) - (len(p.stdout) % 2)])
    return a


def measure_audio(path):
    """قياس ملف صوت: مدة ومعدل عينة وقنوات وRMS وذروة dBFS (mono mixdown)."""
    if not path or not os.path.isfile(str(path)):
        return _err("input_missing", f"الملف غير موجود: {path}")
    rate, channels, samples = None, None, None
    if str(path).lower().endswith(".wav"):
        try:
            with wave.open(str(path), "rb") as w:
                rate, channels = w.getframerate(), w.getnchannels()
                width, frames = w.getsampwidth(), w.getnframes()
                raw = w.readframes(frames)
            if width == 2:
                a = array.array("h")
                a.frombytes(raw[: len(raw) - (len(raw) % 2)])
                if channels and channels > 1:  # mixdown بمتوسط القنوات
                    mono = array.array("h", bytes(2 * (len(a) // channels)))
                    for i in range(len(mono)):
                        mono[i] = int(sum(a[i * channels:(i + 1) * channels])
                                      / channels)
                    samples = mono
                else:
                    samples = a
        except (wave.Error, EOFError, OSError):
            samples = None
    if samples is None:
        rate = rate or 48000
        samples = _decode_mono_s16(path, rate)
        channels = channels or 1
        if samples is None:
            return _err("decode_failed", f"تعذر فك الصوت: {path}")
    n = len(samples)
    if n == 0:
        return _err("empty_audio", f"لا عينات صوتية في: {path}")
    peak = max(max(samples), -min(samples)) / 32768.0
    rms = math.sqrt(sum(int(s) * int(s) for s in samples) / n) / 32768.0
    return {
        "ok": True, "path": str(path), "sample_rate": rate,
        "channels": channels, "samples": n,
        "duration_s": round(n / float(rate), 4),
        "peak_dbfs": round(20 * math.log10(peak), 3) if peak > 0 else None,
        "rms_dbfs": round(20 * math.log10(rms), 3) if rms > 0 else None,
    }


# ------------------------------------------------------- 1) إضافات الصوت
# كل إضافة: مرشح ffmpeg معلن + مخطط بارامترات بحدود صارمة. القيم
# الرقمية فقط تدخل سلسلة المرشح، فلا حقن أوامر ممكنًا من البارامترات.
AUDIO_PLUGINS = {
    "eq": {
        "name_ar": "معادل ترددات (EQ)", "ffmpeg_filter": "equalizer",
        "description": "رفع/خفض نطاق ترددي واحد حول تردد مركزي.",
        "params": {
            "frequency_hz": {"min": 20, "max": 16000, "default": 3000},
            "width_octaves": {"min": 0.1, "max": 4, "default": 1.0},
            "gain_db": {"min": -15, "max": 15, "default": 0.0},
        },
    },
    "compressor": {
        "name_ar": "ضاغط ديناميكية (Compressor)",
        "ffmpeg_filter": "acompressor",
        "description": "يخفض الذروات فوق العتبة بنسبة ضغط محددة.",
        "params": {
            "threshold": {"min": 0.001, "max": 1.0, "default": 0.125},
            "ratio": {"min": 1, "max": 20, "default": 4.0},
            "attack_ms": {"min": 0.01, "max": 2000, "default": 5.0},
            "release_ms": {"min": 0.01, "max": 9000, "default": 100.0},
            "makeup_gain": {"min": 1, "max": 64, "default": 1.0},
        },
    },
    "deesser": {
        "name_ar": "مخفف صفير (De-esser)", "ffmpeg_filter": "deesser",
        "description": "يخفف حدة أصوات السين والصفير في السرد. "
                       "reduction_floor أرضية الخفض: 0 أقوى خفض، 1 بلا خفض.",
        "params": {
            "intensity": {"min": 0, "max": 1, "default": 0.5},
            "reduction_floor": {"min": 0, "max": 1, "default": 0.5},
            "frequency": {"min": 0, "max": 1, "default": 0.5},
        },
    },
    "gate": {
        "name_ar": "بوابة ضجيج (Gate)", "ffmpeg_filter": "agate",
        "description": "يخفض ما دون العتبة (سكتات وضجيج خلفي).",
        "params": {
            "threshold": {"min": 0.0001, "max": 1.0, "default": 0.05},
            "ratio": {"min": 1, "max": 100, "default": 4.0},
            "attack_ms": {"min": 0.01, "max": 9000, "default": 5.0},
            "release_ms": {"min": 0.01, "max": 9000, "default": 100.0},
            "range": {"min": 0, "max": 1, "default": 0.01},
        },
    },
    "reverb_light": {
        "name_ar": "صدى خفيف (Reverb)", "ffmpeg_filter": "aecho",
        "description": "انعكاسان قصيران خفيفان يحاكيان غرفة صغيرة؛ "
                       "ليس Reverb التفافيًا كاملًا.",
        "params": {
            "delay_ms": {"min": 10, "max": 500, "default": 60},
            "decay": {"min": 0, "max": 0.9, "default": 0.25},
            "in_gain": {"min": 0, "max": 1, "default": 0.8},
            "out_gain": {"min": 0, "max": 1, "default": 0.9},
        },
    },
}


def _validate_params(plugin_id, params):
    """يرجع (قيم مكتملة بالافتراضيات، None) أو (None, dict خطأ)."""
    spec = AUDIO_PLUGINS[plugin_id]["params"]
    params = params or {}
    if not isinstance(params, dict):
        return None, _err("bad_params", "params يجب dict")
    unknown = sorted(set(params) - set(spec))
    if unknown:
        return None, _err("unknown_param",
                          f"بارامترات غير معلنة لـ{plugin_id}: {unknown}",
                          known_params=sorted(spec))
    out = {}
    for name, s in spec.items():
        v = params.get(name, s["default"])
        if not _num(v):
            return None, _err("bad_param_value",
                              f"{name} يجب رقمًا منتهيًا: {v!r}")
        v = float(v)
        if v < s["min"] or v > s["max"]:
            return None, _err("param_out_of_range",
                              f"{name}={v} خارج [{s['min']}, {s['max']}]")
        out[name] = v
    return out, None


def _filter_string(plugin_id, p):
    """يبني سلسلة مرشح ffmpeg من أرقام موثقة فقط."""
    f = AUDIO_PLUGINS[plugin_id]["ffmpeg_filter"]
    if plugin_id == "eq":
        return (f"{f}=frequency={p['frequency_hz']:.1f}:width_type=o"
                f":width={p['width_octaves']:.3f}:gain={p['gain_db']:.2f}")
    if plugin_id == "compressor":
        return (f"{f}=threshold={p['threshold']:.4f}:ratio={p['ratio']:.2f}"
                f":attack={p['attack_ms']:.2f}:release={p['release_ms']:.2f}"
                f":makeup={p['makeup_gain']:.2f}")
    if plugin_id == "deesser":
        return (f"{f}=i={p['intensity']:.3f}:m={p['reduction_floor']:.3f}"
                f":f={p['frequency']:.3f}")
    if plugin_id == "gate":
        return (f"{f}=threshold={p['threshold']:.4f}:ratio={p['ratio']:.2f}"
                f":attack={p['attack_ms']:.2f}:release={p['release_ms']:.2f}"
                f":range={p['range']:.4f}")
    if plugin_id == "reverb_light":
        d1 = int(round(p["delay_ms"]))
        return (f"{f}=in_gain={p['in_gain']:.3f}:out_gain={p['out_gain']:.3f}"
                f":delays={d1}|{d1 * 2}"
                f":decays={p['decay']:.3f}|{p['decay'] * 0.5:.3f}")
    raise AssertionError(plugin_id)  # لا يصل: التحقق قبل البناء


def list_audio_plugins():
    """سجل الإضافات المعلنة كاملًا (للواجهة/الدمج)."""
    return {"ok": True, "version": VERSION, "plugins": [
        {"id": pid, "name_ar": s["name_ar"],
         "ffmpeg_filter": s["ffmpeg_filter"],
         "description": s["description"], "params": s["params"]}
        for pid, s in AUDIO_PLUGINS.items()]}


def describe_audio_plugin(plugin_id):
    if plugin_id not in AUDIO_PLUGINS:
        return _err("unknown_plugin", f"إضافة صوت مجهولة: {plugin_id!r}",
                    known_plugins=sorted(AUDIO_PLUGINS))
    s = AUDIO_PLUGINS[plugin_id]
    return {"ok": True, "id": plugin_id, "name_ar": s["name_ar"],
            "ffmpeg_filter": s["ffmpeg_filter"],
            "description": s["description"], "params": s["params"]}


def apply_audio_plugin(input_path, output_path, plugin_id, params=None,
                       overwrite=False, timeout_s=300):
    """يطبق إضافة واحدة على ملف صوت ويقيس قبل/بعد. المخرج wav دائمًا
    (pcm_s16le) حتى يكون القياس دقيقًا وقابلًا للمقارنة."""
    return apply_audio_chain(
        input_path, output_path,
        [{"plugin": plugin_id, "params": params or {}}],
        overwrite=overwrite, timeout_s=timeout_s)


def apply_audio_chain(input_path, output_path, chain, overwrite=False,
                      timeout_s=300):
    """يطبق سلسلة إضافات معلنة بترتيبها في تمريرة ffmpeg واحدة."""
    if not input_path or not os.path.isfile(str(input_path)):
        return _err("input_missing", f"المدخل غير موجود: {input_path}")
    if not output_path:
        return _err("output_missing", "مسار المخرج مطلوب")
    if os.path.abspath(str(input_path)) == os.path.abspath(str(output_path)):
        return _err("same_path", "المخرج لا يساوي المدخل (لا تعديل أصلي)")
    if os.path.exists(str(output_path)) and not overwrite:
        return _err("output_exists",
                    f"المخرج قائم ولا حذف/كتابة فوقه بلا overwrite: "
                    f"{output_path}")
    if not isinstance(chain, list) or not chain:
        return _err("empty_chain", "chain قائمة غير فارغة من الإضافات")
    filters, applied = [], []
    for step in chain:
        if not isinstance(step, dict):
            return _err("bad_chain_step", f"خطوة سلسلة فاسدة: {step!r}")
        pid = step.get("plugin")
        if pid not in AUDIO_PLUGINS:
            return _err("unknown_plugin", f"إضافة صوت مجهولة: {pid!r}",
                        known_plugins=sorted(AUDIO_PLUGINS))
        values, bad = _validate_params(pid, step.get("params"))
        if bad:
            return bad
        filters.append(_filter_string(pid, values))
        applied.append({"plugin": pid, "params": values,
                        "ffmpeg_filter": AUDIO_PLUGINS[pid]["ffmpeg_filter"]})
    before = measure_audio(input_path)
    if not before["ok"]:
        return before
    parent = os.path.dirname(os.path.abspath(str(output_path)))
    os.makedirs(parent, exist_ok=True)
    cmd = [FFMPEG, "-nostdin", "-v", "error",
           "-y" if overwrite else "-n",
           "-i", str(input_path), "-vn", "-af", ",".join(filters),
           "-c:a", "pcm_s16le", str(output_path)]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return _err("timeout", f"تجاوز ffmpeg مهلة {timeout_s}ث",
                    command=cmd)
    except OSError as e:
        return _err("ffmpeg_unavailable", f"تعذر تشغيل ffmpeg: {e}")
    if p.returncode != 0 or not os.path.isfile(str(output_path)):
        return _err("ffmpeg_failed", (p.stderr or "").strip()[-500:],
                    command=cmd, returncode=p.returncode)
    after = measure_audio(output_path)
    delta = {}
    if after["ok"]:
        for k in ("rms_dbfs", "peak_dbfs", "duration_s"):
            if before.get(k) is not None and after.get(k) is not None:
                delta[k] = round(after[k] - before[k], 3)
    return {"ok": True, "input": str(input_path),
            "output": str(output_path), "applied": applied,
            "filter_chain": ",".join(filters),
            "before": before, "after": after, "delta": delta,
            "elapsed_s": round(time.time() - t0, 3)}


# ------------------------------------------------------------- 2) Multicam
def _envelope(samples, hop):
    """غلاف RMS لكل hop عينة، بمتوسط صفري ومطبّع الطاقة."""
    env = []
    for i in range(0, len(samples) - hop + 1, hop):
        seg = samples[i:i + hop]
        env.append(math.sqrt(sum(int(s) * int(s) for s in seg) / hop))
    if not env:
        return env
    mean = sum(env) / len(env)
    env = [v - mean for v in env]
    norm = math.sqrt(sum(v * v for v in env))
    if norm > 0:
        env = [v / norm for v in env]
    return env


def _best_lag(env_a, env_b, max_lag, lag_lo=None, lag_hi=None):
    """أفضل إزاحة L بحيث env_b[t+L] ≈ env_a[t] (ارتباط مطبّع تقريبي).
    يرجع (lag, score). L>0 يعني محتوى B متأخرًا عن A."""
    lo = -max_lag if lag_lo is None else lag_lo
    hi = max_lag if lag_hi is None else lag_hi
    best_lag, best = 0, -2.0
    na, nb = len(env_a), len(env_b)
    for lag in range(lo, hi + 1):
        start = max(0, -lag)
        end = min(na, nb - lag)
        if end - start < 20:
            continue
        score = sum(env_a[t] * env_b[t + lag] for t in range(start, end))
        # تعويض جزئي عن قصر التداخل حتى لا تفوز إزاحة قصيرة صدفة
        score *= math.sqrt((end - start) / float(max(na, 1)))
        if score > best:
            best, best_lag = score, lag
    return best_lag, best


def sync_multicam_by_audio(path_a, path_b, max_offset_s=15.0):
    """مزامنة كاميرتين بالصوت. offset_b_relative_to_a_s > 0 يعني أن
    محتوى B يبدأ متأخرًا: لقص المزامنة يُحذف هذا القدر من رأس B
    (trim_b_s) أو يُزاح على التايملاين؛ والعكس عند السلب."""
    for label, path in (("a", path_a), ("b", path_b)):
        if not path or not os.path.isfile(str(path)):
            return _err("input_missing", f"ملف الكاميرا {label} غير موجود: "
                                         f"{path}")
    if not _num(max_offset_s) or not (0 < float(max_offset_s) <= 120):
        return _err("bad_max_offset", "max_offset_s في (0, 120]")
    rate = 16000
    sa = _decode_mono_s16(path_a, rate)
    sb = _decode_mono_s16(path_b, rate)
    if sa is None or sb is None:
        return _err("decode_failed", "تعذر فك صوت إحدى الكاميرتين")
    if len(sa) < rate // 2 or len(sb) < rate // 2:
        return _err("too_short", "صوت أقصر من نصف ثانية لا يزامَن بثقة")
    # خشن: hop=160 عينة = 10ms
    hop_c = 160
    ea, eb = _envelope(sa, hop_c), _envelope(sb, hop_c)
    max_lag = int(float(max_offset_s) * rate / hop_c)
    lag_c, score_c = _best_lag(ea, eb, max_lag)
    # دقيق: hop=16 عينة = 1ms حول القمة الخشنة ±15ms
    hop_f = 16
    fa, fb = _envelope(sa, hop_f), _envelope(sb, hop_f)
    center = lag_c * (hop_c // hop_f)
    lag_f, score_f = _best_lag(fa, fb, 0, lag_lo=center - 15,
                               lag_hi=center + 15)
    offset_s = lag_f * hop_f / float(rate)
    confidence = max(0.0, min(1.0, score_f))
    return {
        "ok": True, "path_a": str(path_a), "path_b": str(path_b),
        "offset_b_relative_to_a_s": round(offset_s, 4),
        "trim_a_s": round(max(0.0, -offset_s), 4),
        "trim_b_s": round(max(0.0, offset_s), 4),
        "confidence": round(confidence, 4),
        "low_confidence": confidence < 0.3,
        "resolution_s": hop_f / float(rate),
        "duration_a_s": round(len(sa) / rate, 3),
        "duration_b_s": round(len(sb) / rate, 3),
        "method": "cross_correlation_energy_envelope",
        "status": "measured", "applied": False,
    }


def propose_multicam_cuts(sync, segment_s=4.0, first_camera="a"):
    """اقتراح قطع متناوب بين الكاميرتين بعد المزامنة. اقتراح فقط:
    status=pending_approval وapplied=False، ولا يُنفذ أي قص هنا."""
    if not isinstance(sync, dict) or not sync.get("ok"):
        return _err("bad_sync", "sync يجب نتيجة sync_multicam_by_audio ناجحة")
    if not _num(segment_s) or not (0.5 <= float(segment_s) <= 60):
        return _err("bad_segment", "segment_s في [0.5, 60]")
    if first_camera not in ("a", "b"):
        return _err("bad_camera", "first_camera إما a أو b")
    trim = {"a": float(sync["trim_a_s"]), "b": float(sync["trim_b_s"])}
    usable = min(float(sync["duration_a_s"]) - trim["a"],
                 float(sync["duration_b_s"]) - trim["b"])
    if usable <= 0:
        return _err("no_overlap", "لا تداخل زمني بين الكاميرتين بعد المزامنة")
    cuts, t, cam = [], 0.0, first_camera
    while t < usable - 1e-9:
        end = min(usable, t + float(segment_s))
        cuts.append({
            "index": len(cuts), "camera": cam,
            "timeline_start_s": round(t, 4),
            "timeline_end_s": round(end, 4),
            "source_in_s": round(t + trim[cam], 4),
            "source_out_s": round(end + trim[cam], 4),
        })
        t, cam = end, ("b" if cam == "a" else "a")
    return {
        "ok": True, "status": "pending_approval", "applied": False,
        "requires_approval": True,
        "offset_b_relative_to_a_s": sync["offset_b_relative_to_a_s"],
        "confidence": sync["confidence"],
        "low_confidence": sync["low_confidence"],
        "usable_duration_s": round(usable, 4),
        "segment_s": float(segment_s), "cuts": cuts,
        "note": "اقتراح فقط؛ لا قص ولا رندر قبل اعتماد صريح",
    }


def approve_multicam_proposal(proposal, approved=False):
    """اعتماد بشري صريح للاقتراح. حتى بعد الاعتماد applied=False:
    التنفيذ (قص/رندر) خطوة لاحقة للمنسق/قائمة المهام، لا تلقائية هنا."""
    if not isinstance(proposal, dict) or not proposal.get("ok") \
            or proposal.get("status") != "pending_approval":
        return _err("bad_proposal", "proposal يجب اقتراحًا pending_approval")
    if approved is not True:
        return _err("not_approved",
                    "لا اعتماد بلا approved=True صريح؛ بقي الاقتراح معلقًا",
                    status="pending_approval", applied=False)
    out = dict(proposal)
    out["status"] = "approved"
    out["applied"] = False
    out["requires_approval"] = False
    out["note"] = "معتمد وجاهز للتنفيذ اللاحق؛ لم يُطبق آليًا"
    return out


# ---------------------------------------------------------- 3) Render Queue
RENDER_PRESETS = {
    "wav_pcm16": {"description": "صوت WAV ‏pcm_s16le",
                  "params": {}},
    "mp3_192k": {"description": "صوت MP3 ‏192k",
                 "params": {"bitrate_kbps": {"min": 64, "max": 320,
                                             "default": 192}}},
    "mp4_h264_aac": {"description": "فيديو MP4 ‏H.264 + AAC",
                     "params": {
                         "crf": {"min": 0, "max": 51, "default": 20},
                         "audio_bitrate_kbps": {"min": 64, "max": 320,
                                                "default": 160}}},
    "copy": {"description": "نسخ الحاويات بلا إعادة ترميز (-c copy)",
             "params": {}},
}
_JOB_STATES = ("pending", "running", "done", "failed", "cancelled")


def list_render_presets():
    return {"ok": True, "presets": [
        {"id": pid, "description": s["description"], "params": s["params"]}
        for pid, s in RENDER_PRESETS.items()]}


def _preset_argv(preset, params, input_path, output_path):
    """argv مقيد من preset معلن فقط — لا وسائط حرة من المستدعي."""
    base = [FFMPEG, "-nostdin", "-v", "error", "-n", "-i", str(input_path)]
    if preset == "wav_pcm16":
        return base + ["-vn", "-c:a", "pcm_s16le", str(output_path)]
    if preset == "mp3_192k":
        return base + ["-vn", "-c:a", "libmp3lame",
                       "-b:a", f"{int(params['bitrate_kbps'])}k",
                       str(output_path)]
    if preset == "mp4_h264_aac":
        return base + ["-c:v", "libx264", "-crf", str(int(params["crf"])),
                       "-preset", "medium", "-c:a", "aac",
                       "-b:a", f"{int(params['audio_bitrate_kbps'])}k",
                       str(output_path)]
    if preset == "copy":
        return base + ["-c", "copy", str(output_path)]
    raise AssertionError(preset)


def _validate_preset_params(preset, params):
    spec = RENDER_PRESETS[preset]["params"]
    params = params or {}
    if not isinstance(params, dict):
        return None, _err("bad_params", "params يجب dict")
    unknown = sorted(set(params) - set(spec))
    if unknown:
        return None, _err("unknown_param",
                          f"بارامترات غير معلنة لـ{preset}: {unknown}",
                          known_params=sorted(spec))
    out = {}
    for name, s in spec.items():
        v = params.get(name, s["default"])
        if not _num(v) or float(v) != int(float(v)):
            return None, _err("bad_param_value",
                              f"{name} يجب عددًا صحيحًا: {v!r}")
        v = int(v)
        if v < s["min"] or v > s["max"]:
            return None, _err("param_out_of_range",
                              f"{name}={v} خارج [{s['min']}, {s['max']}]")
        out[name] = v
    return out, None


class RenderQueue:
    """قائمة تصدير متتابعة دائمة في ملف JSON واحد. كل الطرق dict.
    لا حذف لأي ملف: الإلغاء حالة فقط، والمخرجات القائمة لا تُكتب فوقها."""

    def __init__(self, queue_path):
        self.queue_path = str(queue_path)

    # -- تخزين
    def _load(self):
        if not os.path.isfile(self.queue_path):
            return {"version": VERSION, "jobs": []}
        with open(self.queue_path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
            raise ValueError("ملف قائمة فاسد البنية")
        return data

    def _save(self, data):
        parent = os.path.dirname(os.path.abspath(self.queue_path))
        os.makedirs(parent, exist_ok=True)
        tmp = self.queue_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, self.queue_path)  # ذري؛ لا حذف لمخرجات/مهام

    def _load_or_err(self):
        try:
            return self._load(), None
        except (OSError, ValueError) as e:
            return None, _err("queue_unreadable",
                              f"تعذر قراءة القائمة {self.queue_path}: {e}")

    # -- إضافة/حالة/إلغاء
    def add_job(self, input_path, output_path, preset, params=None,
                label=None):
        if preset not in RENDER_PRESETS:
            return _err("unknown_preset", f"preset مجهول: {preset!r}",
                        known_presets=sorted(RENDER_PRESETS))
        values, bad = _validate_preset_params(preset, params)
        if bad:
            return bad
        if not input_path or not os.path.isfile(str(input_path)):
            return _err("input_missing", f"المدخل غير موجود: {input_path}")
        if not output_path:
            return _err("output_missing", "مسار المخرج مطلوب")
        if os.path.abspath(str(input_path)) == \
                os.path.abspath(str(output_path)):
            return _err("same_path", "المخرج لا يساوي المدخل")
        if os.path.exists(str(output_path)):
            return _err("output_exists",
                        f"المخرج قائم ولا كتابة فوقه: {output_path}")
        data, bad = self._load_or_err()
        if bad:
            return bad
        if any(j["output_path"] == str(output_path)
               and j["status"] in ("pending", "running")
               for j in data["jobs"]):
            return _err("output_queued",
                        f"المخرج محجوز لمهمة قائمة: {output_path}")
        job = {
            "id": uuid.uuid4().hex[:12], "label": label,
            "input_path": str(input_path), "output_path": str(output_path),
            "preset": preset, "params": values, "status": "pending",
            "cancel_requested": False, "attempts": 0,
            "created_at": time.time(), "started_at": None,
            "finished_at": None, "returncode": None, "error": None,
            "command": _preset_argv(preset, values, input_path, output_path),
        }
        data["jobs"].append(job)
        self._save(data)
        return {"ok": True, "job": job, "queue_path": self.queue_path}

    def status(self):
        data, bad = self._load_or_err()
        if bad:
            return bad
        counts = {s: 0 for s in _JOB_STATES}
        for j in data["jobs"]:
            counts[j.get("status", "pending")] = \
                counts.get(j.get("status", "pending"), 0) + 1
        return {"ok": True, "queue_path": self.queue_path,
                "counts": counts, "total": len(data["jobs"]),
                "jobs": data["jobs"]}

    def cancel_job(self, job_id):
        """pending -> cancelled فورًا؛ running -> علم cancel_requested
        يلتقطه مشغّل القائمة فيوقف ffmpeg الجاري. لا حذف ملفات."""
        data, bad = self._load_or_err()
        if bad:
            return bad
        for j in data["jobs"]:
            if j["id"] == job_id:
                if j["status"] == "pending":
                    j["status"] = "cancelled"
                    j["finished_at"] = time.time()
                elif j["status"] == "running":
                    j["cancel_requested"] = True
                else:
                    return _err("not_cancellable",
                                f"مهمة بحالة {j['status']} لا تُلغى",
                                job=j)
                self._save(data)
                return {"ok": True, "job": j}
        return _err("job_not_found", f"لا مهمة بهذا المعرف: {job_id}")

    def retry_job(self, job_id):
        """failed/cancelled -> pending من جديد، بشرط ألا يكون المخرج
        قائمًا (جزئيًا مثلًا) لأن لا حذف ولا كتابة فوق قائم هنا."""
        data, bad = self._load_or_err()
        if bad:
            return bad
        for j in data["jobs"]:
            if j["id"] == job_id:
                if j["status"] not in ("failed", "cancelled"):
                    return _err("not_retryable",
                                f"مهمة بحالة {j['status']} لا تُعاد", job=j)
                if os.path.exists(j["output_path"]):
                    return _err("output_exists",
                                "المخرج قائم (ربما جزئي) ولا حذف هنا؛ "
                                "أضف مهمة بمخرج جديد", job=j)
                j.update(status="pending", cancel_requested=False,
                         error=None, returncode=None, finished_at=None)
                self._save(data)
                return {"ok": True, "job": j}
        return _err("job_not_found", f"لا مهمة بهذا المعرف: {job_id}")

    # -- تشغيل/استئناف
    def _update_job(self, job_id, **fields):
        """يحدّث مهمة بعد إعادة قراءة الملف، محافظًا على cancel_requested
        الذي قد كُتب من عملية أخرى أثناء التشغيل."""
        data = self._load()
        for j in data["jobs"]:
            if j["id"] == job_id:
                keep = j.get("cancel_requested", False)
                j.update(fields)
                if "cancel_requested" not in fields:
                    j["cancel_requested"] = keep
                self._save(data)
                return j
        return None

    def _cancel_requested(self, job_id):
        try:
            data = self._load()
        except (OSError, ValueError):
            return False
        return any(j["id"] == job_id and j.get("cancel_requested")
                   for j in data["jobs"])

    def run(self, max_jobs=None, timeout_per_job_s=3600):
        """ينفذ pending بالتتابع (واحدة تلو الأخرى) حتى تنفد أو max_jobs.
        مهمة running متروكة من تشغيل منقطع لا تُلمس هنا؛ resume يعيدها."""
        if max_jobs is not None and (not _num(max_jobs) or max_jobs < 1):
            return _err("bad_max_jobs", "max_jobs موجب أو None")
        results, ran = [], 0
        while max_jobs is None or ran < int(max_jobs):
            data, bad = self._load_or_err()
            if bad:
                return bad
            nxt = next((j for j in data["jobs"]
                        if j["status"] == "pending"), None)
            if nxt is None:
                break
            if nxt.get("cancel_requested"):
                self._update_job(nxt["id"], status="cancelled",
                                 finished_at=time.time())
                results.append({"id": nxt["id"], "status": "cancelled"})
                continue
            results.append(self._run_one(nxt, timeout_per_job_s))
            ran += 1
        st = self.status()
        return {"ok": True, "queue_path": self.queue_path,
                "ran": ran, "results": results,
                "counts": st.get("counts"), "total": st.get("total")}

    def _run_one(self, job, timeout_s):
        parent = os.path.dirname(os.path.abspath(job["output_path"]))
        os.makedirs(parent, exist_ok=True)
        argv = _preset_argv(job["preset"], job["params"],
                            job["input_path"], job["output_path"])
        self._update_job(job["id"], status="running",
                         started_at=time.time(),
                         attempts=int(job.get("attempts", 0)) + 1,
                         command=argv)
        t0 = time.time()
        try:
            proc = subprocess.Popen(argv, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE, text=True)
        except OSError as e:
            self._update_job(job["id"], status="failed",
                             finished_at=time.time(), error=str(e))
            return {"id": job["id"], "status": "failed", "error": str(e)}
        cancelled = timed_out = False
        while proc.poll() is None:
            if self._cancel_requested(job["id"]):
                cancelled = True
                proc.terminate()
                break
            if time.time() - t0 > timeout_s:
                timed_out = True
                proc.terminate()
                break
            time.sleep(0.05)
        try:
            _, stderr = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            _, stderr = proc.communicate()
        if cancelled:
            status, error = "cancelled", "أُلغيت أثناء التشغيل"
        elif timed_out:
            status, error = "failed", f"تجاوزت مهلة {timeout_s}ث"
        elif proc.returncode == 0 and os.path.isfile(job["output_path"]):
            status, error = "done", None
        else:
            status = "failed"
            error = (stderr or "").strip()[-500:] or \
                f"ffmpeg returncode={proc.returncode}"
        self._update_job(job["id"], status=status,
                         finished_at=time.time(),
                         returncode=proc.returncode, error=error)
        return {"id": job["id"], "status": status,
                "output_path": job["output_path"],
                "elapsed_s": round(time.time() - t0, 3),
                "error": error}

    def resume(self, run=True, max_jobs=None, timeout_per_job_s=3600):
        """استئناف بعد انقطاع: running المتروكة ترجع pending (أو cancelled
        إن كان الإلغاء مطلوبًا)، ثم تشغيل متتابع اختياري."""
        data, bad = self._load_or_err()
        if bad:
            return bad
        recovered = []
        for j in data["jobs"]:
            if j["status"] == "running":
                j["status"] = "cancelled" if j.get("cancel_requested") \
                    else "pending"
                recovered.append({"id": j["id"], "status": j["status"]})
        if recovered:
            self._save(data)
        out = {"ok": True, "queue_path": self.queue_path,
               "recovered": recovered}
        if run:
            out["run"] = self.run(max_jobs=max_jobs,
                                  timeout_per_job_s=timeout_per_job_s)
            out["ok"] = bool(out["run"].get("ok"))
        out["counts"] = self.status().get("counts")
        return out


# واجهات دالة رفيعة فوق الصنف (لمن يفضّل الدوال في الدمج)
def add_render_job(queue_path, input_path, output_path, preset,
                   params=None, label=None):
    return RenderQueue(queue_path).add_job(input_path, output_path, preset,
                                           params=params, label=label)


def run_render_queue(queue_path, max_jobs=None, timeout_per_job_s=3600):
    return RenderQueue(queue_path).run(
        max_jobs=max_jobs, timeout_per_job_s=timeout_per_job_s)


def render_queue_status(queue_path):
    return RenderQueue(queue_path).status()


def cancel_render_job(queue_path, job_id):
    return RenderQueue(queue_path).cancel_job(job_id)


def resume_render_queue(queue_path, run=True, max_jobs=None,
                        timeout_per_job_s=3600):
    return RenderQueue(queue_path).resume(
        run=run, max_jobs=max_jobs, timeout_per_job_s=timeout_per_job_s)


# ------------------------------------------------- مواصفات مهمة رندر Deliver
# عقد المواصفات = شكل settings في لوحة Deliver Queue Pro حرفيًا:
# {name, format, codec, width, height, fps, videoKbps, audioKbps,
#  range: "full"|"inout", rangeIn, rangeOut} وتُقبل أسماء snake_case
# مكافئة (video_kbps/audio_kbps/range_in/range_out). مفاتيح الواجهة
# غير المحرّكية (preset/burnCaptions/layeredCaptions/chunked/
# chunkSec) معروفة ومُعلنة ignored_by_engine لأنها تُطبَّق في مسار
# التصدير القائم لا هنا؛ أي مفتاح آخر مجهول = رفض مسمّى. المواصفة
# الناقصة تُرفض بقائمة النواقص — لا افتراضيات صامتة داخل المحرك.
JOB_SPEC_FORMATS = ("mp4", "mov", "webm", "wav", "mp3")
JOB_SPEC_CODECS = {"mp4": ("h264", "h265"), "mov": ("h264", "prores"),
                   "webm": ("vp9",), "wav": ("pcm",), "mp3": ("mp3",)}
_JOB_SPEC_ALIASES = {"video_kbps": "videoKbps",
                     "audio_kbps": "audioKbps",
                     "range_in": "rangeIn", "range_out": "rangeOut"}
_JOB_SPEC_ENGINE_KEYS = {"name", "format", "codec", "width", "height",
                         "fps", "videoKbps", "audioKbps", "range",
                         "rangeIn", "rangeOut"}
_JOB_SPEC_UI_KEYS = {"preset", "burnCaptions", "layeredCaptions",
                     "chunked", "chunkSec"}
# حدود معقولة معلنة (نفس حدود حقول الواجهة حيث وُجدت، أضيق حيث
# يفرض الكودك سقفًا حقيقيًا حتى لا يقصّ ffmpeg بصمت)
JOB_SPEC_LIMITS = {"width": (160, 7680), "height": (160, 4320),
                   "fps": (1, 120), "videoKbps": (100, 100000),
                   "audioKbps": (32, 1536)}
_JOB_SPEC_AUDIO_CAPS = {"aac": 320, "mp3": 320, "opus": 510}
# مشفّرات ffmpeg المطلوبة لكل تركيبة عقد، وأسماء الكودك كما يقرؤها
# ffprobe في الناتج (h265 يظهر hevc؛ الصوت بحسب الحاوية/الكودك)
JOB_SPEC_ENCODERS = {("mp4", "h264"): ("libx264", "aac"),
                     ("mp4", "h265"): ("libx265", "aac"),
                     ("mov", "h264"): ("libx264", "aac"),
                     ("mov", "prores"): ("prores_ks", "pcm_s16le"),
                     ("webm", "vp9"): ("libvpx-vp9", "libopus"),
                     ("wav", "pcm"): ("pcm_s16le",),
                     ("mp3", "mp3"): ("libmp3lame",)}
_JOB_SPEC_PROBE_VIDEO_CODEC = {"h264": "h264", "h265": "hevc",
                               "vp9": "vp9", "prores": "prores"}
_JOB_SPEC_PROBE_AUDIO_CODEC = {("mp4", "h264"): "aac",
                               ("mp4", "h265"): "aac",
                               ("mov", "h264"): "aac",
                               ("mov", "prores"): "pcm_s16le",
                               ("webm", "vp9"): "opus",
                               ("wav", "pcm"): "pcm_s16le",
                               ("mp3", "mp3"): "mp3"}


def _available_encoders():
    """أسماء مشفّرات ffmpeg المحلي فعليًا (تشغيل حقيقي، بلا تخزين
    مؤقت حتى يظهر غياب المشفّر فورًا). فشل التشغيل = مجموعة فارغة
    فيُرفض الطلب مسمّى بدل ادعاء توفر."""
    try:
        p = subprocess.run([FFMPEG, "-hide_banner", "-encoders"],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return set()
    if p.returncode != 0:
        return set()
    names = set()
    for line in (p.stdout or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and len(parts[0]) == 6 \
                and parts[0][0] in "VAS":
            names.add(parts[1])
    return names


def _spec_int(spec, key):
    v = spec.get(key)
    if not _num(v) or float(v) != int(float(v)):
        return None, _err("job_spec_bad_value",
                          f"{key} يجب عددًا صحيحًا: {v!r}", field=key)
    return int(v), None


def validate_render_job_spec(spec):
    """تحقق صارم نقي (بلا قرص) من مواصفة مهمة رندر.

    يرجع (normalized, None) أو (None, err) حيث err فيه code مسمّى
    وfield عند الاقتضاء. لا تقريب ولا قصّ: أبعاد فردية (yuv420)
    تُرفض، وامتداد الاسم المخالف للformat يُرفض، وبتريت فوق سقف
    الكودك الحقيقي يُرفض بدل أن يقصّه ffmpeg بصمت."""
    if not isinstance(spec, dict):
        return None, _err("job_spec_not_dict",
                          f"مواصفة المهمة يجب dict: {type(spec).__name__}")
    s = {}
    for k, v in spec.items():
        s[_JOB_SPEC_ALIASES.get(k, k)] = v
    unknown = sorted(set(s) - _JOB_SPEC_ENGINE_KEYS - _JOB_SPEC_UI_KEYS)
    if unknown:
        return None, _err("job_spec_unknown_key",
                          f"مفاتيح مواصفة غير معلنة: {unknown}",
                          unknown_keys=unknown)
    fmt = s.get("format")
    if fmt not in JOB_SPEC_FORMATS:
        return None, _err("job_spec_bad_format",
                          f"format يجب أحد {JOB_SPEC_FORMATS}: {fmt!r}",
                          field="format")
    codec = s.get("codec")
    if codec not in JOB_SPEC_CODECS[fmt]:
        return None, _err(
            "job_spec_codec_format_mismatch",
            f"codec {codec!r} لا يصلح لـformat {fmt!r}؛ "
            f"المسموح {JOB_SPEC_CODECS[fmt]}", field="codec")
    audio_only = fmt in ("wav", "mp3")
    required = ["name", "format", "codec", "audioKbps", "range"]
    if not audio_only:
        required += ["width", "height", "fps", "videoKbps"]
    if s.get("range") == "inout":
        required += ["rangeIn", "rangeOut"]
    missing = [k for k in required if s.get(k) is None]
    if missing:
        return None, _err("job_spec_missing_fields",
                          f"مواصفة ناقصة، الحقول المطلوبة غائبة: "
                          f"{missing}", missing_fields=missing)
    name = s["name"]
    if not isinstance(name, str) or not name.strip() \
            or name != name.strip() or len(name) > 120 \
            or any(c in name for c in '/\\:*?"<>|') \
            or name.startswith(".") or name in (".", ".."):
        return None, _err("job_spec_bad_name",
                          f"اسم ملف غير صالح (اسم أساسي فقط بلا "
                          f"مسار/رموز): {name!r}", field="name")
    if not name.lower().endswith("." + fmt) \
            or len(name) <= len(fmt) + 1:
        return None, _err(
            "job_spec_name_extension_mismatch",
            f"امتداد الاسم يجب .{fmt} مطابقًا للformat: {name!r}",
            field="name")
    rng = s["range"]
    if rng not in ("full", "inout"):
        return None, _err("job_spec_bad_range",
                          f"range يجب full أو inout: {rng!r}",
                          field="range")
    out = {"name": name, "format": fmt, "codec": codec, "range": rng,
           "audio_only": audio_only,
           "ignored_by_engine": sorted(set(s) & _JOB_SPEC_UI_KEYS)}
    for key in ("width", "height", "videoKbps", "audioKbps"):
        if audio_only and key != "audioKbps":
            if s.get(key) is not None:
                out.setdefault("declared_not_applied", []).append(
                    f"{key}={s[key]!r} لا ينطبق على format صوتي "
                    f"{fmt} — مُعلن غير مطبَّق")
            continue
        v, bad = _spec_int(s, key)
        if bad:
            return None, bad
        lo, hi = JOB_SPEC_LIMITS[key]
        if not lo <= v <= hi:
            return None, _err("job_spec_out_of_range",
                              f"{key}={v} خارج النطاق المعقول "
                              f"[{lo}, {hi}]", field=key)
        if key in ("width", "height") and v % 2:
            return None, _err(
                "job_spec_odd_dimension",
                f"{key}={v} فردي؛ ترميز yuv420 يتطلب أبعادًا زوجية "
                f"ولا تقريب صامت هنا", field=key)
        out[key] = v
    if not audio_only:
        fps = s["fps"]
        if not _num(fps):
            return None, _err("job_spec_bad_value",
                              f"fps يجب رقمًا: {fps!r}", field="fps")
        lo, hi = JOB_SPEC_LIMITS["fps"]
        if not lo <= float(fps) <= hi:
            return None, _err("job_spec_out_of_range",
                              f"fps={fps} خارج النطاق المعقول "
                              f"[{lo}, {hi}]", field="fps")
        out["fps"] = float(fps)
    # سقف بتريت الصوت الحقيقي لكل كودك صوت سيُستخدم فعلًا
    audio_codec = {"mp4": "aac", "mov": "aac" if codec == "h264"
                   else "pcm", "webm": "opus", "wav": "pcm",
                   "mp3": "mp3"}[fmt]
    cap = _JOB_SPEC_AUDIO_CAPS.get(audio_codec)
    if cap and out["audioKbps"] > cap:
        return None, _err(
            "job_spec_audio_bitrate_above_codec_cap",
            f"audioKbps={out['audioKbps']} فوق سقف {audio_codec} "
            f"الحقيقي {cap}kbps؛ الرفض بدل قصّ ffmpeg الصامت",
            field="audioKbps")
    if codec == "prores":
        out.setdefault("declared_not_applied", []).append(
            "videoKbps/audioKbps لا يتحكمان في ProRes/PCM (بروفايل "
            "ومعدل عينة) — يُرندر prores_ks HQ + pcm_s16le ويُعلن "
            "البتريت الفعلي المقاس بدل ادعاء المطلوب")
    if fmt == "wav":
        out.setdefault("declared_not_applied", []).append(
            "audioKbps لا يتحكم في WAV PCM — البتريت مشتق من معدل "
            "العينة والقنوات ويُعلن المقاس")
    if rng == "inout":
        for key in ("rangeIn", "rangeOut"):
            if not _num(s[key]) or float(s[key]) < 0:
                return None, _err(
                    "job_spec_bad_range_value",
                    f"{key} يجب رقمًا >= 0: {s[key]!r}", field=key)
        rin, rout = float(s["rangeIn"]), float(s["rangeOut"])
        # rangeOut=0 يعني «إلى النهاية» بدلالة الواجهة نفسها
        if rout and rout <= rin:
            return None, _err(
                "job_spec_range_empty",
                f"نطاق فارغ/معكوس: In={rin} Out={rout}",
                field="rangeOut")
        out["rangeIn"], out["rangeOut"] = rin, rout
    else:
        out["rangeIn"], out["rangeOut"] = 0.0, 0.0
        if _num(s.get("rangeIn")) and float(s["rangeIn"]) or \
                _num(s.get("rangeOut")) and float(s["rangeOut"]):
            out.setdefault("declared_not_applied", []).append(
                f"range=full مع rangeIn={s.get('rangeIn')!r}/"
                f"rangeOut={s.get('rangeOut')!r} محفوظة في الواجهة "
                f"— النطاق الكامل هو المطبَّق والمُعلن")
    return out, None


def _probe_streams(path):
    """ffprobe JSON: (streams, format) أو (None, None)."""
    try:
        p = subprocess.run(
            [FFPROBE, "-v", "error", "-show_streams", "-show_format",
             "-of", "json", str(path)],
            capture_output=True, text=True, timeout=60)
        data = json.loads(p.stdout or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None, None
    return data.get("streams") or [], data.get("format") or {}


def _stream_fps(stream):
    raw = stream.get("avg_frame_rate") or stream.get("r_frame_rate") \
        or "0/1"
    try:
        num, den = raw.split("/")
        return float(num) / float(den) if float(den) else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0


def _job_spec_argv(spec, input_path, output_path, vp9_pass=None,
                   vp9_passlog=None):
    """argv مقيد من مواصفة مُتحقق منها فقط — بلا shell وبلا كتابة
    فوق قائم (-n)؛ النطاق بseek دقيق قبل الإدخال مع إعادة ترميز.
    vp9_pass=1: تمريرة تحليل إلى null بلا صوت؛ =2: الترميز الفعلي
    (تمريرة واحدة من libvpx تقصّر كثيرًا عن بتريت الهدف على محتوى
    سهل — مقاس هنا — فالتمريرتان هما طريقة VBR القياسية)."""
    argv = [FFMPEG, "-nostdin", "-v", "error", "-n"]
    if spec["range"] == "inout":
        argv += ["-ss", f"{spec['rangeIn']:.3f}"]
    argv += ["-i", str(input_path)]
    if spec["range"] == "inout" and spec["rangeOut"]:
        argv += ["-t", f"{spec['rangeOut'] - spec['rangeIn']:.3f}"]
    fmt = spec["format"]
    if fmt == "wav":
        return argv + ["-vn", "-c:a", "pcm_s16le", str(output_path)]
    if fmt == "mp3":
        return argv + ["-vn", "-c:a", "libmp3lame",
                       "-b:a", f"{spec['audioKbps']}k",
                       str(output_path)]
    vf = (f"scale={spec['width']}:{spec['height']}:flags=lanczos,"
          f"setsar=1,fps={spec['fps']:g}")
    argv += ["-vf", vf, "-map", "0:v:0", "-map", "0:a:0"]
    argv += _job_spec_encode_args(spec, vp9_pass, vp9_passlog)
    # تمريرة تحليل vp9 تنتهي بمخرج null داخل وسائط الترميز نفسها
    return argv if vp9_pass == 1 else argv + [str(output_path)]


def _job_spec_encode_args(spec, vp9_pass=None, vp9_passlog=None):
    """وسائط ترميز المواصفة وحدها (بلا مدخلات/خرائط/ناتج) — مشتركة
    بين تمريرة المشتق (_job_spec_argv) والتمريرة الواحدة حتى لا
    تنحرف إعدادات الكودك/البتريت بين المسارين. تمريرة vp9 الأولى
    ترجع بلا صوت وبمخرج null كما كان حرفيًا."""
    fmt, codec = spec["format"], spec["codec"]
    argv = []
    if codec == "h264":
        argv += ["-c:v", "libx264", "-preset", "medium",
                 "-b:v", f"{spec['videoKbps']}k",
                 "-maxrate", f"{spec['videoKbps']}k",
                 "-bufsize", f"{2 * spec['videoKbps']}k",
                 "-pix_fmt", "yuv420p"]
    elif codec == "h265":
        argv += ["-c:v", "libx265", "-preset", "medium",
                 "-b:v", f"{spec['videoKbps']}k",
                 "-maxrate", f"{spec['videoKbps']}k",
                 "-bufsize", f"{2 * spec['videoKbps']}k",
                 "-pix_fmt", "yuv420p", "-tag:v", "hvc1"]
    elif codec == "vp9":
        argv += ["-c:v", "libvpx-vp9", "-b:v",
                 f"{spec['videoKbps']}k", "-deadline", "good",
                 "-cpu-used", "4" if vp9_pass == 1 else "2",
                 "-pix_fmt", "yuv420p"]
        if vp9_pass:
            argv += ["-pass", str(vp9_pass),
                     "-passlogfile", str(vp9_passlog)]
    elif codec == "prores":
        argv += ["-c:v", "prores_ks", "-profile:v", "3",
                 "-pix_fmt", "yuv422p10le"]
    if vp9_pass == 1:
        return argv + ["-an", "-f", "null", "-"]
    if fmt == "webm":
        argv += ["-c:a", "libopus", "-b:a", f"{spec['audioKbps']}k"]
    elif codec == "prores":
        argv += ["-c:a", "pcm_s16le"]
    else:
        argv += ["-c:a", "aac", "-b:a", f"{spec['audioKbps']}k"]
    if fmt in ("mp4", "mov"):
        argv += ["-movflags", "+faststart"]
    return argv


def _packet_kbps(path, duration_s):
    """بتريت كل مسار من مجموع أحجام حزمه فعليًا (ffprobe packets)
    حين لا يعطي الحاوي bit_rate لكل مسار (WebM). يرجع
    {stream_index: kbps} أو {} عند تعذر القياس — لا تقدير مخترع."""
    if not duration_s or duration_s <= 0:
        return {}
    try:
        p = subprocess.run(
            [FFPROBE, "-v", "error", "-show_entries",
             "packet=stream_index,size", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError):
        return {}
    if p.returncode != 0:
        return {}
    totals = {}
    for line in (p.stdout or "").splitlines():
        parts = line.strip().split(",")
        if len(parts) != 2:
            continue
        try:
            idx, size = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        totals[idx] = totals.get(idx, 0) + size
    return {i: round(n * 8 / duration_s / 1000, 1)
            for i, n in totals.items()}


def _verify_job_spec_output(output, norm, expected_dur):
    """تحقق ffprobe ذاتي على ناتج مواصفة مهمة (مشتق أو تمريرة
    واحدة): اسم كودك، أبعاد دقيقة، FPS، مدة متوقعة (None = فحص
    المدة skipped معلن لا نجاح مدّعى)، بتريت ضمن تسامح معلن.
    يرجع (measured, checks, verified)."""
    # تحقق ذاتي ffprobe على الناتج الفعلي بتسامح معلن قبل الحكم
    streams, fmt_info = _probe_streams(output)
    v = next((x for x in streams or []
              if x.get("codec_type") == "video"), None)
    a = next((x for x in streams or []
              if x.get("codec_type") == "audio"), None)
    try:
        dur = float((fmt_info or {}).get("duration") or 0)
    except (TypeError, ValueError):
        dur = 0.0

    _pkt = None

    def _kbps(stream):
        nonlocal _pkt
        try:
            return round(float(stream["bit_rate"]) / 1000, 1)
        except (KeyError, TypeError, ValueError):
            pass
        if _pkt is None:      # WebM: لا bit_rate لكل مسار — حزم فعلية
            _pkt = _packet_kbps(output, dur)
        return _pkt.get(stream.get("index"))

    def _kbps_source(stream):
        return "ffprobe_stream" if stream.get("bit_rate") \
            else "ffprobe_packets"

    measured = {"duration_s": round(dur, 3),
                    "expected_duration_s": (round(expected_dur, 3)
                                        if expected_dur is not None
                                        else None),
                "video": None, "audio": None,
                "size_bytes": os.path.getsize(output)}
    checks = {}
    if expected_dur is not None:
        checks["duration"] = abs(dur - expected_dur) \
            <= max(0.15, 2.0 / max(norm.get("fps") or 30, 1))
    if not norm["audio_only"] and not v:
        checks["video_stream"] = False
    if not a:
        checks["audio_stream"] = False
    if v:
        checks["video_codec"] = (
            v.get("codec_name")
            == _JOB_SPEC_PROBE_VIDEO_CODEC[norm["codec"]])
        measured["video"] = {
            "codec": v.get("codec_name"), "width": v.get("width"),
            "height": v.get("height"),
            "fps": round(_stream_fps(v), 3), "kbps": _kbps(v),
            "kbps_source": _kbps_source(v)}
        checks["dimensions"] = (
            v.get("width") == norm["width"]
            and v.get("height") == norm["height"])
        checks["fps"] = abs(_stream_fps(v) - norm["fps"]) <= 0.01
        if norm["codec"] != "prores" and _kbps(v):
            checks["video_bitrate"] = (
                abs(_kbps(v) - norm["videoKbps"])
                <= 0.40 * norm["videoKbps"])
    if a:
        checks["audio_codec"] = (
            a.get("codec_name") == _JOB_SPEC_PROBE_AUDIO_CODEC[
                (norm["format"], norm["codec"])])
        measured["audio"] = {"codec": a.get("codec_name"),
                             "kbps": _kbps(a),
                             "kbps_source": _kbps_source(a),
                             "sample_rate": a.get("sample_rate"),
                             "channels": a.get("channels")}
        if norm["format"] not in ("wav",) \
                and norm["codec"] != "prores" and _kbps(a):
            checks["audio_bitrate"] = (
                abs(_kbps(a) - norm["audioKbps"])
                <= 0.25 * norm["audioKbps"])
    verified = bool(checks) and all(checks.values())
    return measured, checks, verified


def apply_render_job_spec(input_path, out_dir, spec=None,
                          timeout_s=3600, *, proof_derivative=False,
                          proof_contact=False):
    """يطبّق مواصفة مهمة رندر فعليًا على ملف نهائي قائم.

    opt-in صريح: spec=None يرجع applied=False ولا ينشئ أي ملف
    (السلوك القائم حرفيًا). بمواصفة: تحقق صارم أولًا (رفض مسمّى =
    صفر ناتج)، ثم فحص المدخل/النطاق ضد مدته الفعلية، ثم ترميز
    لمؤقت داخل مجلد الناتج وإحلال ذرّي باسم المهمة، ثم تحقق
    ffprobe ذاتي (اسم كودك، أبعاد دقيقة، FPS، مدة النطاق، بتريت
    ضمن تسامح معلن في النتيجة). مشفّر مطلوب غائب في ffmpeg المحلي
    = رفض job_spec_encoder_missing قبل إنشاء أي ملف. لا كتابة فوق
    ناتج قائم ولا حذف لغير مؤقتنا. الناتج مشتق من النهائي المحروس
    بالبوابات ولا يرث ادعاء بواباته: gates_note يعلن ذلك صراحة.
    proof_derivative=True (opt-in ثانٍ مستقل) يشغّل بعد الرندر
    proof القانونية على المشتق نفسه عبر prove_derived_output
    ويضمّن تقريرها المنسوب للمشتق؛ فشلها يقلب ok=False بسبب
    مسمّى والمشتق يبقى على القرص. بلا هذا العلم لا proof ولا
    ملفات إضافية، كما كان حرفيًا."""
    if spec is None:
        return {"ok": True, "applied": False,
                "reason": "no_job_spec_behavior_unchanged",
                "note": "بلا مواصفات مهمة: لا ملف أُنشئ والسلوك "
                        "القائم حرفيًا"}
    norm, bad = validate_render_job_spec(spec)
    if bad:
        return {**bad, "applied": False}
    if not input_path or not os.path.isfile(str(input_path)):
        return {**_err("job_spec_input_missing",
                       f"المدخل غير موجود: {input_path}"),
                "applied": False}
    out_dir = os.path.abspath(str(out_dir))
    output = os.path.join(out_dir, norm["name"])
    if os.path.abspath(str(input_path)) == output:
        return {**_err("job_spec_same_path",
                       "ناتج المهمة لا يساوي المدخل"),
                "applied": False}
    if os.path.exists(output):
        return {**_err("job_spec_output_exists",
                       f"ناتج المهمة قائم ولا كتابة فوقه: {output}"),
                "applied": False}
    streams, fmt_info = _probe_streams(input_path)
    if streams is None:
        return {**_err("job_spec_input_unprobeable",
                       f"تعذر ffprobe للمدخل: {input_path}"),
                "applied": False}
    v_in = next((x for x in streams
                 if x.get("codec_type") == "video"), None)
    a_in = next((x for x in streams
                 if x.get("codec_type") == "audio"), None)
    try:
        in_dur = float(fmt_info.get("duration") or 0)
    except (TypeError, ValueError):
        in_dur = 0.0
    if not norm["audio_only"] and not v_in:
        return {**_err("job_spec_input_no_video",
                       "المدخل بلا مسار فيديو ومواصفة الفيديو "
                       "تتطلبه"), "applied": False}
    if not a_in:
        return {**_err("job_spec_input_no_audio",
                       "المدخل بلا مسار صوت وبتريت الصوت المطلوب "
                       "لا يُخترع"), "applied": False}
    if in_dur <= 0:
        return {**_err("job_spec_input_no_duration",
                       "مدة المدخل غير مقروءة؛ النطاق لا يُتحقق منه"),
                "applied": False}
    expected_dur = in_dur
    if norm["range"] == "inout":
        if norm["rangeIn"] >= in_dur:
            return {**_err(
                "job_spec_range_beyond_input",
                f"In={norm['rangeIn']}ث عند/بعد نهاية المدخل "
                f"{in_dur:.3f}ث — رفض بلا قصّ صامت",
                field="rangeIn"), "applied": False}
        if norm["rangeOut"] and norm["rangeOut"] > in_dur + 0.05:
            return {**_err(
                "job_spec_range_beyond_input",
                f"Out={norm['rangeOut']}ث بعد نهاية المدخل "
                f"{in_dur:.3f}ث — رفض بلا قصّ صامت",
                field="rangeOut"), "applied": False}
        expected_dur = (norm["rangeOut"] or in_dur) - norm["rangeIn"]
    warnings = list(norm.get("declared_not_applied") or [])
    if v_in and not norm["audio_only"]:
        src_ar = (v_in.get("width") or 0) / max(v_in.get("height") or 1, 1)
        dst_ar = norm["width"] / norm["height"]
        if abs(src_ar - dst_ar) / max(src_ar, 0.01) > 0.02:
            warnings.append(
                f"نسبة أبعاد المواصفة {dst_ar:.3f} تختلف عن المصدر "
                f"{src_ar:.3f}: يُمدَّد الإطار للأبعاد المطلوبة "
                f"حرفيًا (لا letterbox صامت) — راجع بصريًا")
    required_enc = JOB_SPEC_ENCODERS[(norm["format"], norm["codec"])]
    missing_enc = [e for e in required_enc
                   if e not in _available_encoders()]
    if missing_enc:
        return {**_err(
            "job_spec_encoder_missing",
            f"مشفّر غائب في ffmpeg المحلي {missing_enc} لتركيبة "
            f"{norm['format']}/{norm['codec']} — رفض قبل أي ناتج، "
            f"لا بديل صامت ولا ادعاء رندر",
            missing_encoders=missing_enc,
            required_encoders=list(required_enc)), "applied": False}
    os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(
        out_dir, f".{norm['name']}.job-{uuid.uuid4().hex[:8]}.tmp"
        f".{norm['format']}")
    argv = _job_spec_argv(norm, input_path, tmp)
    passlog = None
    if norm["codec"] == "vp9":
        passlog = os.path.join(
            out_dir, f".{norm['name']}.vp9-{uuid.uuid4().hex[:8]}")
        argv = _job_spec_argv(norm, input_path, tmp, vp9_pass=2,
                              vp9_passlog=passlog)
        pass1 = _job_spec_argv(norm, input_path, tmp, vp9_pass=1,
                               vp9_passlog=passlog)
        try:
            p1 = subprocess.run(pass1, capture_output=True, text=True,
                                timeout=timeout_s)
            p1_err = (p1.stderr or "").strip()[-500:]
            p1_ok = p1.returncode == 0
        except (OSError, subprocess.SubprocessError) as e:
            p1_ok, p1_err = False, f"{type(e).__name__}: {e}"
        if not p1_ok:
            for suffix in ("-0.log", "-0.log.mbtree"):
                try:
                    os.unlink(passlog + suffix)   # مؤقتنا نحن فقط
                except OSError:
                    pass
            return {**_err("job_spec_render_failed",
                           f"فشل تمريرة تحليل vp9 الأولى: {p1_err}",
                           command=pass1), "applied": False}
    try:
        proc = subprocess.run(argv, capture_output=True, text=True,
                              timeout=timeout_s)
    except (OSError, subprocess.SubprocessError) as e:
        proc = None
        err_text = f"{type(e).__name__}: {e}"
    else:
        err_text = (proc.stderr or "").strip()[-500:]
    if passlog:
        for suffix in ("-0.log", "-0.log.mbtree"):
            try:
                os.unlink(passlog + suffix)       # مؤقتنا نحن فقط
            except OSError:
                pass
    if proc is None or proc.returncode != 0 \
            or not os.path.isfile(tmp):
        try:
            os.unlink(tmp)          # مؤقتنا نحن فقط
        except OSError:
            pass
        return {**_err("job_spec_render_failed",
                       f"فشل ترميز مواصفة المهمة: {err_text}",
                       command=argv), "applied": False}
    os.replace(tmp, output)
    measured, checks, verified = _verify_job_spec_output(
        output, norm, expected_dur)
    result = {
        "ok": verified, "applied": True, "verified": verified,
        "code": None if verified else "job_spec_verify_failed",
        "output": output, "name": norm["name"], "spec": norm,
        "input": str(input_path), "input_duration_s": round(in_dur, 3),
        "measured": measured, "checks": checks,
        "tolerances": {"codec": "exact ffprobe codec_name",
                       "dimensions": "exact", "fps": "±0.01",
                       "duration_s": "±max(0.15, 2/fps)",
                       "video_bitrate": "±40% (ABR قصير)",
                       "audio_bitrate": "±25%"},
        "warnings": warnings, "command": argv,
        "gates_note": "ناتج مشتق بمواصفات المهمة من النهائي الذي "
                      "مرّ بproof/بوابات ما بعد التصدير؛ البوابات "
                      "قِيست على النهائي بإعدادات المشروع ولم تُعد "
                      "على هذا المشتق، فلا اعتماد نشر منه وحده "
                      "(نطاق مقصوص/أبعاد مختلفة قد يغيّران العلو "
                      "وموضع الكابشن المقاسين)"}
    if proof_derivative:
        expect = None
        if not norm["audio_only"]:
            tol = max(0.15, 2.0 / max(norm.get("fps") or 30, 1))
            expect = {"width": norm["width"], "height": norm["height"],
                      "fps": norm["fps"],
                      "dur_min": max(0.0, expected_dur - tol),
                      "dur_max": expected_dur + tol}
        result["derivative_proof"] = prove_derived_output(
            output, opt_in=True, expect=expect, contact=proof_contact)
        result["gates_note"] += (
            "؛ وشُغّلت proof القانونية opt-in على هذا المشتق نفسه "
            "وتقريرها في derivative_proof منسوب لاسمه وبصمته، وهي "
            "ليست بوابات النهائي ولا اعتماد نشر")
        if result["derivative_proof"].get("audio_only"):
            result["gates_note"] += (
                "؛ والمشتق صوتي وحده فproofه صوتية بحدود القانونية "
                "وفحوص الفيديو فيه skipped معلنة «لا مسار فيديو»")
        if verified and not result["derivative_proof"].get("ok"):
            result["ok"] = False
            result["code"] = result["derivative_proof"].get(
                "code") or "derived_proof_failed"
    return result



# --------------------------------------- مواصفة مهمة بتمريرة واحدة (opt-in)
# حدّ Deliver المعلن «تمريرة إعادة ترميز لا single-pass»: هنا تُرندر
# المواصفة داخل استدعاء ffmpeg نفسه الذي ينفّذ غراف المشروع، فلا
# نهائي وسيط ولا ترميز ثانٍ. المستدعي (المنسق في برنامج.py) يمرر
# وسائط الإدخال وfilter_complex ينتهي بملصقي فيديو/صوت؛ الباني يلحق
# سلسلة scale/fps المواصفة وخرائطها ووسائط ترميزها المشتركة نفسها
# (_job_spec_encode_args) حتى لا ينحرف المساران. vp9 مستثنى مسمّى:
# بتريته المستهدف يتطلب تمريرتي libvpx (مقاس في apply) فلا يُدّعى
# single-pass له. النطاق In-Out بseek مخرجي دقيق داخل الاستدعاء
# نفسه (إعادة ترميز قائمة أصلًا فالدقة فريمًا بفريم).
_SINGLE_PASS_FORBIDDEN_INPUT_ARGS = {
    "-filter_complex", "-filter_complex_script", "-vf", "-af",
    "-filter:v", "-filter:a", "-map", "-c", "-c:v", "-c:a",
    "-codec", "-codec:v", "-codec:a", "-b:v", "-b:a", "-y",
    "-pass", "-passlogfile"}
_SINGLE_PASS_LABEL_RE = re.compile(r"^[A-Za-z0-9_]+$")


def build_single_pass_job_argv(input_args, filter_complex, output_path,
                               spec=None, *, video_label="vout",
                               audio_label="aout"):
    """يبني argv تمريرة واحدة من مواصفة مُتحقق منها — نقي، بلا قرص.

    spec=None يرجع applied=False وargv=None (لا شيء يُبنى). أي
    إخلال بالعقد = رفض مسمّى: وسائط إدخال ليست قائمة نصوص فيها -i،
    أو تحمل مرشحًا/خريطة/ترميزًا يعرّفه الباني نفسه (تعريف مزدوج)،
    أو غراف بلا ملصقي الخرج المعلنين، أو تصادم ملصق vfinal/afinal،
    أو vp9. النطاق يُلحق seek مخرجيًا قبل اسم الناتج."""
    if spec is None:
        return {"ok": True, "applied": False, "argv": None,
                "reason": "no_job_spec_behavior_unchanged",
                "note": "بلا مواصفات مهمة: لا argv بُني والسلوك "
                        "القائم حرفيًا"}
    norm, bad = validate_render_job_spec(spec)
    if bad:
        return {**bad, "applied": False, "argv": None}
    if norm["codec"] == "vp9":
        return {**_err(
            "single_pass_vp9_two_pass_required",
            "vp9 ببتريت مستهدف يتطلب تمريرتي libvpx (مقاس: تمريرة "
            "واحدة تقصّر كثيرًا عن الهدف)؛ استخدم "
            "apply_render_job_spec ولا ادعاء single-pass له"),
            "applied": False, "argv": None}
    if not isinstance(input_args, (list, tuple)) or not input_args \
            or not all(isinstance(a, str) and a for a in input_args):
        return {**_err("single_pass_bad_input_args",
                       "input_args يجب قائمة نصوص غير فارغة "
                       "(وسائط إدخال ffmpeg بلا shell)"),
                "applied": False, "argv": None}
    if "-i" not in input_args:
        return {**_err("single_pass_no_input",
                       "input_args بلا -i: لا مدخل للغراف"),
                "applied": False, "argv": None}
    clash = sorted(set(input_args)
                   & _SINGLE_PASS_FORBIDDEN_INPUT_ARGS)
    if clash:
        return {**_err(
            "single_pass_input_arg_clash",
            f"وسائط إدخال تعرّف ما يعرّفه الباني نفسه {clash} — "
            f"تعريف مزدوج مرفوض بدل تخمين أيهما يغلب",
            clash=clash), "applied": False, "argv": None}
    for label, role in ((video_label, "video_label"),
                        (audio_label, "audio_label")):
        if not isinstance(label, str) \
                or not _SINGLE_PASS_LABEL_RE.match(label) \
                or label in ("vfinal", "afinal"):
            return {**_err("single_pass_bad_label",
                           f"{role} ملصق غير صالح أو محجوز: "
                           f"{label!r}", field=role),
                    "applied": False, "argv": None}
    if not isinstance(filter_complex, str) \
            or not filter_complex.strip():
        return {**_err("single_pass_bad_filter_complex",
                       "filter_complex يجب نصًا غير فارغ ينتهي "
                       "بملصقي الخرج المعلنين"),
                "applied": False, "argv": None}
    if "[vfinal]" in filter_complex or "[afinal]" in filter_complex:
        return {**_err("single_pass_label_collision",
                       "الغراف يستخدم [vfinal]/[afinal] المحجوزين "
                       "لسلسلة المواصفة — تصادم ملصق مرفوض"),
                "applied": False, "argv": None}
    if norm["audio_only"] and f"[{video_label}]" in filter_complex:
        return {**_err(
            "single_pass_audio_spec_video_label",
            "مواصفة صوتية والغراف ينتج ملصق فيديو — رفض مسمّى "
            "بدل إسقاط صامت أو فشل ffmpeg غامض"),
            "applied": False, "argv": None}
    need = [f"[{audio_label}]"]
    if not norm["audio_only"]:
        need.append(f"[{video_label}]")
    missing = [n for n in need if n not in filter_complex]
    if missing:
        return {**_err(
            "single_pass_graph_missing_output_label",
            f"الغراف لا ينتج الملصقين المعلنين؛ الغائب {missing} "
            f"— لا خريطة مخمّنة", missing_labels=missing),
            "applied": False, "argv": None}
    graph = filter_complex.strip()
    argv = [FFMPEG, "-nostdin", "-v", "error", "-n"] \
        + list(input_args)
    if norm["audio_only"]:
        # لا سلسلة فيديو: الصوت وحده يخرج (ملصق فيديو في الغراف
        # رُفض أعلاه مسمّى فلا إسقاط صامت)
        argv += ["-filter_complex", graph,
                 "-map", f"[{audio_label}]", "-vn"]
        if norm["format"] == "wav":
            argv += ["-c:a", "pcm_s16le"]
        else:
            argv += ["-c:a", "libmp3lame",
                     "-b:a", f"{norm['audioKbps']}k"]
    else:
        graph += (f";[{video_label}]scale={norm['width']}:"
                  f"{norm['height']}:flags=lanczos,setsar=1,"
                  f"fps={norm['fps']:g}[vfinal]")
        argv += ["-filter_complex", graph,
                 "-map", "[vfinal]", "-map", f"[{audio_label}]"]
        argv += _job_spec_encode_args(norm)
    if norm["range"] == "inout":
        argv += ["-ss", f"{norm['rangeIn']:.3f}"]
        if norm["rangeOut"]:
            argv += ["-t",
                     f"{norm['rangeOut'] - norm['rangeIn']:.3f}"]
    argv += [str(output_path)]
    return {"ok": True, "applied": True, "argv": argv, "spec": norm,
            "single_pass": True, "ffmpeg_invocations": 1,
            "warnings": list(norm.get("declared_not_applied") or [])}


def render_single_pass_job_spec(input_args, filter_complex, out_dir,
                                spec=None, *, video_label="vout",
                                audio_label="aout",
                                expected_duration_s=None,
                                timeout_s=3600,
                                proof_derivative=False,
                                proof_contact=False):
    """يرندر مواصفة Deliver بتمريرة واحدة داخل غراف المشروع نفسه.

    opt-in صريح: spec=None يرجع applied=False ولا ينشئ أي ملف.
    بمواصفة: بناء صارم (رفض مسمّى = صفر ناتج)، فحص مشفّر قبل أي
    ملف، ترميز لمؤقت وإحلال ذري باسم المهمة، تحقق ffprobe ذاتي
    بنفس تسامحات apply المعلنة. expected_duration_s من المستدعي
    (مدة المشروع المتوقعة)؛ بلا قيمة ونطاق full فحص المدة skipped
    معلن في checks بغيابه وduration_check="skipped_declared" لا
    نجاح مدّعى. الناتج هو النهائي نفسه لا مشتق: بوابات ما بعد
    التصدير وproof تُقاس عليه هو (gates_note)، وproof_derivative
    opt-in مستقل يشغّل proof القانونية عليه مباشرة."""
    if spec is None:
        return {"ok": True, "applied": False,
                "reason": "no_job_spec_behavior_unchanged",
                "note": "بلا مواصفات مهمة: لا ملف أُنشئ والسلوك "
                        "القائم حرفيًا"}
    norm, bad = validate_render_job_spec(spec)
    if bad:
        return {**bad, "applied": False}
    if expected_duration_s is not None and (
            not _num(expected_duration_s)
            or float(expected_duration_s) <= 0):
        return {**_err("single_pass_bad_expected_duration",
                       f"expected_duration_s يجب رقمًا موجبًا أو "
                       f"None: {expected_duration_s!r}"),
                "applied": False}
    out_dir = os.path.abspath(str(out_dir))
    output = os.path.join(out_dir, norm["name"])
    if os.path.exists(output):
        return {**_err("job_spec_output_exists",
                       f"ناتج المهمة قائم ولا كتابة فوقه: {output}"),
                "applied": False}
    required_enc = JOB_SPEC_ENCODERS[(norm["format"], norm["codec"])]
    missing_enc = [e for e in required_enc
                   if e not in _available_encoders()]
    if missing_enc:
        return {**_err(
            "job_spec_encoder_missing",
            f"مشفّر غائب في ffmpeg المحلي {missing_enc} لتركيبة "
            f"{norm['format']}/{norm['codec']} — رفض قبل أي ناتج",
            missing_encoders=missing_enc,
            required_encoders=list(required_enc)), "applied": False}
    os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(
        out_dir, f".{norm['name']}.single-{uuid.uuid4().hex[:8]}.tmp"
        f".{norm['format']}")
    built = build_single_pass_job_argv(
        input_args, filter_complex, tmp, spec,
        video_label=video_label, audio_label=audio_label)
    if not built.get("ok"):
        return {**built, "applied": False}
    argv = built["argv"]
    try:
        proc = subprocess.run(argv, capture_output=True, text=True,
                              timeout=timeout_s)
    except (OSError, subprocess.SubprocessError) as e:
        proc, err_text = None, f"{type(e).__name__}: {e}"
    else:
        err_text = (proc.stderr or "").strip()[-500:]
    if proc is None or proc.returncode != 0 \
            or not os.path.isfile(tmp):
        try:
            os.unlink(tmp)          # مؤقتنا نحن فقط
        except OSError:
            pass
        return {**_err("single_pass_render_failed",
                       f"فشل رندر التمريرة الواحدة: {err_text}",
                       command=argv), "applied": False}
    os.replace(tmp, output)
    if norm["range"] == "inout" and norm["rangeOut"]:
        expected = norm["rangeOut"] - norm["rangeIn"]
    elif expected_duration_s is not None:
        expected = float(expected_duration_s)
        if norm["range"] == "inout":
            expected -= norm["rangeIn"]
    else:
        expected = None
    measured, checks, verified = _verify_job_spec_output(
        output, norm, expected)
    result = {
        "ok": verified, "applied": True, "verified": verified,
        "code": None if verified else "job_spec_verify_failed",
        "output": output, "name": norm["name"], "spec": norm,
        "single_pass": True, "ffmpeg_invocations": 1,
        "measured": measured, "checks": checks,
        "duration_check": ("measured" if expected is not None
                           else "skipped_declared"),
        "tolerances": {"codec": "exact ffprobe codec_name",
                       "dimensions": "exact", "fps": "±0.01",
                       "duration_s": "±max(0.15, 2/fps)",
                       "video_bitrate": "±40% (ABR قصير)",
                       "audio_bitrate": "±25%"},
        "warnings": built.get("warnings") or [], "command": argv,
        "gates_note": "ناتج تمريرة واحدة هو النهائي نفسه بمواصفات "
                      "المهمة؛ بوابات ما بعد التصدير وproof يجب أن "
                      "تُقاس على هذا الملف نفسه لا على نهائي آخر، "
                      "ولا اعتماد نشر منه وحده"}
    if proof_derivative:
        expect = None
        if not norm["audio_only"] and expected is not None:
            tol = max(0.15, 2.0 / max(norm.get("fps") or 30, 1))
            expect = {"width": norm["width"], "height": norm["height"],
                      "fps": norm["fps"],
                      "dur_min": max(0.0, expected - tol),
                      "dur_max": expected + tol}
        result["derivative_proof"] = prove_derived_output(
            output, opt_in=True, expect=expect, contact=proof_contact)
        result["gates_note"] += (
            "؛ وشُغّلت proof القانونية opt-in على هذا الناتج نفسه "
            "وتقريرها في derivative_proof منسوب لاسمه وبصمته")
        if verified and not result["derivative_proof"].get("ok"):
            result["ok"] = False
            result["code"] = result["derivative_proof"].get(
                "code") or "derived_proof_failed"
    return result


# --------------------------------- توصيل التمريرة الواحدة بمسار التصدير
# عقد الربط الوحيد الذي يستدعيه برنامج.py من مسار export: علم opt-in
# صريح + مواصفة + غراف المشروع (مدخلات + filter_complex بملصقي
# [vout]/[aout]) + مشروع موحّد dict لبوابات 08/14/15. بلا العلم لا
# يتغير شيء حرفيًا؛ وبعلمه لا نهائي وسيط ولا إعادة ترميز، وproof
# والبوابات على ناتج التمريرة الواحدة نفسه حتمًا. وحدة البوابات
# تُحمَّل كسولًا عند التفعيل فقط كوحدة proof.
_GATES_MOD = None


def _load_export_gates_module():
    global _GATES_MOD
    if _GATES_MOD is not None:
        return _GATES_MOD
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "بوابات-تصدير-08-14-15.py")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"وحدة بوابات 08/14/15 غائبة: {path}")
    spec = importlib.util.spec_from_file_location(
        "story_nox_export_gates_08_14_15", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "run_gates", None)):
        raise AttributeError(f"لا دالة run_gates في {path}")
    _GATES_MOD = mod
    return mod


def export_single_pass_job(input_args, filter_complex, out_dir,
                           spec=None, *, opt_in=False, project=None,
                           base_dir=None, audio_cfg=None, stems=None,
                           export_conflicts=(), video_label="vout",
                           audio_label="aout",
                           expected_duration_s=None, timeout_s=3600,
                           proof_contact=False):
    """يرندر مواصفة Deliver بتمريرة واحدة كبوابة تصدير كاملة.

    opt_in يجب أن يكون True حرفيًا (is True): بلا علم وبلا مواصفة
    يرجع applied=False ولا يُنشأ أي ملف (السلوك القائم حرفيًا —
    مسار apply_render_job_spec/التصدير العادي لا يمر هنا أصلًا)؛
    مواصفة بلا علم = رفض single_pass_opt_in_required وعلم بلا
    مواصفة = single_pass_spec_required، وكلاهما صفر ناتج حتى لا
    تُسقَط مواصفة صامتًا ولا يُفعَّل مسار بلا مواصفة. تعارضات
    التصدير المعلنة من المستدعي export_conflicts (قائمة أكواد أو
    dicts فيها code: كلمة/مقسّم/Q2 بتمريرة لاحقة/غراف منحنيات
    بعدي/Q1 مشروط...) = رفض single_pass_export_conflict قبل أي
    رندر، والبديل المعلن عندها apply_render_job_spec على النهائي
    المستقر. مشروع موحّد dict فيه timeline مطلوب قبل الرندر
    لمواصفة فيديو (بوابات 08/14/15 بلا مرجع مشروع لا تُقاس) وإلا
    single_pass_gates_project_required صفر ناتج؛ الصوتية وحدها
    بواباتها skipped_declared معلنة وproof صوتية على الناتج.

    عند التفعيل: render_single_pass_job_spec بـproof_derivative
    حتمًا ثم run_gates 08/14/15 على ملف الناتج نفسه (تقريرها
    بجانبه وfinal فيها هو الناتج بعينه). فشل الرندر/التحقق/proof/
    البوابات أو تعذر تشغيل البوابات يحجب ok بسبب مسمّى
    (single_pass_gates_blocked عند حجب البوابات) وsign_off_blocked
    وdelivery_blocked، والناتج يبقى على القرص مسودة بلا حذف آلي.
    publish_approval=False دائمًا: ok نتيجة تصدير لا اعتماد نشر."""
    if spec is None and opt_in is not True:
        return {"ok": True, "applied": False, "single_pass": False,
                "reason": "single_pass_opt_in_absent_behavior_unchanged",
                "note": "بلا علم opt-in وبلا مواصفة: لا ملف أُنشئ "
                        "والسلوك القائم حرفيًا"}
    if opt_in is not True:
        return {**_err(
            "single_pass_opt_in_required",
            "مواصفة تمريرة واحدة بلا علم opt_in=True صريح — رفض "
            "مسمّى صفر ناتج بدل إسقاط المواصفة صامتًا أو تفعيل "
            "مسار لم يُطلب"), "applied": False, "single_pass": False}
    if spec is None:
        return {**_err(
            "single_pass_spec_required",
            "علم opt-in مفعّل بلا مواصفة مهمة — رفض مسمّى صفر "
            "ناتج؛ مرّر spec أو أطفئ العلم فيبقى السلوك القائم"),
            "applied": False, "single_pass": False}
    if not isinstance(export_conflicts, (list, tuple)):
        return {**_err(
            "single_pass_bad_export_conflicts",
            "export_conflicts يجب قائمة أكواد/dicts معلنة من "
            f"المستدعي: {type(export_conflicts).__name__}"),
            "applied": False, "single_pass": False}
    conflicts = []
    for c in export_conflicts:
        code = c.get("code") if isinstance(c, dict) else c
        if not isinstance(code, str) or not code.strip():
            return {**_err(
                "single_pass_bad_export_conflicts",
                f"تعارض تصدير بلا كود مسمّى: {c!r} — لا تخمين"),
                "applied": False, "single_pass": False}
        conflicts.append({"code": code.strip(),
                          "detail": (c.get("detail")
                                     if isinstance(c, dict) else None)})
    if conflicts:
        return {**_err(
            "single_pass_export_conflict",
            "تعارضات تصدير معلنة تمنع التمريرة الواحدة "
            f"{[c['code'] for c in conflicts]} — صفر ناتج، "
            "والبديل المعلن apply_render_job_spec على النهائي "
            "المستقر بعد خيارات التصدير",
            conflicts=conflicts,
            fallback="apply_render_job_spec"),
            "applied": False, "single_pass": False}
    norm, bad = validate_render_job_spec(spec)
    if bad:
        return {**bad, "applied": False, "single_pass": False}
    if not norm["audio_only"] and (
            not isinstance(project, dict)
            or not isinstance(project.get("timeline"), dict)):
        return {**_err(
            "single_pass_gates_project_required",
            "بوابات 08/14/15 على ناتج التمريرة الواحدة تحتاج "
            "مشروعًا موحّدًا dict فيه timeline قبل الرندر — رفض "
            "مسمّى صفر ناتج بدل رندر بلا بوابات أو بوابات بلا "
            "مرجع"), "applied": False, "single_pass": False}
    result = render_single_pass_job_spec(
        input_args, filter_complex, out_dir, spec,
        video_label=video_label, audio_label=audio_label,
        expected_duration_s=expected_duration_s,
        timeout_s=timeout_s, proof_derivative=True,
        proof_contact=proof_contact)
    result["opt_in"] = True
    result["publish_approval"] = False
    result["ok_meaning"] = \
        "single_pass_export_result_not_publish_approval"
    output = result.get("output")
    if not result.get("applied") or not output \
            or not os.path.isfile(output):
        # فشل رندر/رفض قبل ناتج: لا بوابات على غائب ولا ادعاؤها
        result["export_gates_08_14_15"] = {
            "applied": False, "verdict": "not_run_no_output",
            "reason": "لا ناتج تمريرة واحدة على القرص للقياس"}
        result["sign_off_blocked"] = True
        result["delivery_blocked"] = [
            f"تمريرة واحدة: {result.get('code') or 'فشل رندر'} — "
            "لا ناتج ولا بوابات/proof عليه"]
        return result
    if norm["audio_only"]:
        result["export_gates_08_14_15"] = {
            "applied": False, "verdict": "skipped_declared",
            "reason": "مواصفة صوتية بلا مسار فيديو: بوابات "
                      "08/14/15 (LUFS/جرافيك/look-pass على نهائي "
                      "فيديو) لا تنطبق؛ proof الصوتية شُغّلت على "
                      "الناتج نفسه في derivative_proof"}
        gates_blocked = False
    else:
        try:
            gates = _load_export_gates_module().run_gates(
                output, project, base_dir=base_dir,
                audio_cfg=audio_cfg,
                report_dirs=[os.path.abspath(str(out_dir))],
                stems=stems)
            if not isinstance(gates, dict) \
                    or gates.get("final") != os.path.abspath(output):
                raise TypeError(
                    "بوابات 08/14/15 لم ترجع تقريرًا منسوبًا لناتج "
                    f"التمريرة الواحدة نفسه: {gates!r:.200}")
        except Exception as e:  # تعذر البوابة حجب صريح لا تخطي صامت
            gates = {"schema": "story-nox-export-gates-08-14-15/1",
                     "final": os.path.abspath(output),
                     "verdict": "blocked", "sign_off_blocked": True,
                     "blocks_ok": True,
                     "errors": [f"تعذر تشغيل بوابات 08/14/15 على "
                                f"ناتج التمريرة الواحدة: {e}"],
                     "fails": [], "warns": [], "report_path": None}
            gates["delivery_blocked"] = list(gates["errors"])
        result["export_gates_08_14_15"] = {"applied": True, **gates}
        gates_blocked = bool(gates.get("blocks_ok"))
    proof_ok = bool((result.get("derivative_proof") or {}).get("ok"))
    blocked_reasons = []
    if not result.get("verified"):
        blocked_reasons.append(
            "تحقق مواصفة التمريرة الواحدة فشل "
            f"({result.get('code') or 'job_spec_verify_failed'})")
    if not proof_ok:
        blocked_reasons.append(
            "proof على ناتج التمريرة الواحدة فشلت/تعذرت: "
            + "; ".join(str(x) for x in (
                (result.get("derivative_proof") or {}).get("fails")
                or [(result.get("derivative_proof") or {}).get("code")
                    or "derived_proof_failed"])))
    if gates_blocked:
        blocked_reasons += [str(x) for x in (
            result["export_gates_08_14_15"].get("delivery_blocked")
            or result["export_gates_08_14_15"].get("errors")
            or ["بوابات 08/14/15 حجبت الاعتماد"])]
    result["sign_off_blocked"] = bool(blocked_reasons)
    result["delivery_blocked"] = blocked_reasons
    if blocked_reasons:
        result["ok"] = False
        if gates_blocked and result.get("verified") and proof_ok:
            result["code"] = "single_pass_gates_blocked"
        elif not result.get("code"):
            result["code"] = "single_pass_export_blocked"
    result["gates_note"] = (
        "ناتج التمريرة الواحدة هو النهائي نفسه؛ proof القانونية "
        "وبوابات 08/14/15 قِيستا عليه هو (derivative_proof ببصمته "
        "وexport_gates_08_14_15 بـfinal هو الناتج وتقرير بجانبه) "
        "لا على نهائي وسيط، وفشلهما يحجب ok والناتج يبقى مسودة "
        "بلا حذف، ولا اعتماد نشر من ok وحده")
    return result


# ------------------------------------------------- proof على المشتق (opt-in)
# الوحدة القانونية القائمة في مجلد الاستوديو الأب؛ تُحمَّل كسولًا عند
# opt-in فقط حتى لا يتغير سلوك الاستيراد/المسار القائم إطلاقًا.
_PROOF_MOD = None


def _load_proof_module():
    global _PROOF_MOD
    if _PROOF_MOD is not None:
        return _PROOF_MOD
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(os.path.dirname(here), "proof.py")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"وحدة proof القانونية غائبة: {path}")
    spec = importlib.util.spec_from_file_location(
        "story_nox_canonical_proof", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "proof", None)):
        raise AttributeError(f"لا دالة proof في {path}")
    _PROOF_MOD = mod
    return mod


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# امتدادات تُعامل كصوتية حتى لو عجز ffprobe عن قراءة أي مسار فيها
# (ملف فاسد بامتداد صوتي يفشل في فرع الصوت مسمّى، لا في proof فيديو).
_AUDIO_ONLY_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".oga",
                    ".opus", ".flac"}


def _real_video_streams(streams):
    """مسارات فيديو حقيقية؛ صورة غلاف mp3 المرفقة ليست فيديو."""
    return [s for s in (streams or [])
            if s.get("codec_type") == "video"
            and not (s.get("disposition") or {}).get("attached_pic")]


def _silence_intervals(starts, ends, dur):
    out = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else dur
        if e > s:
            out.append([round(s, 2), round(min(e, dur), 2)])
    return out


def _audio_decode_silence_pass(path, dur, silence_db, audio_index=0):
    """فك ترميز صوتي كامل + silencedetect في مرور واحد لمسار صوت
    واحد صراحة (0:a:audio_index؛ الافتراضي الأول كما كان). يرجع
    dict فيه ok وفترات الصمت ورسائل الخطأ والمدة المفكوكة فعلًا
    (آخر time= في مخرجات ffmpeg أو None إن غابت)."""
    try:
        p = subprocess.run(
            [FFMPEG, "-nostdin", "-v", "info", "-i", path,
             "-map", f"0:a:{int(audio_index)}", "-vn",
             "-af", f"silencedetect=noise={silence_db}dB:d=0.5",
             "-f", "null", "-"],
            capture_output=True, text=True, timeout=3600)
    except (OSError, subprocess.SubprocessError) as e:
        return {"ok": False, "silence_s": 0.0, "silence_intervals": [],
                "longest_silence": 0.0, "decoded_duration_s": None,
                "errors": [f"{type(e).__name__}: {e}"]}
    err = p.stderr or ""
    iv = _silence_intervals(
        [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)],
        [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)],
        dur)
    # سطرا Input/Output يحملان اسم الملف نفسه؛ اسم فيه corrupt
    # لا يجعل ملفًا سليمًا فاسدًا
    errors = [ln for ln in err.splitlines()
              if re.search(r"(error|invalid|corrupt)", ln, re.I)
              and "silencedetect" not in ln
              and not ln.startswith(("Input #", "Output #"))]
    times = re.findall(r"time=(\d+):(\d\d):([\d.]+)", err)
    decoded = None
    if times:
        hh, mm, ss = times[-1]
        decoded = round(int(hh) * 3600 + int(mm) * 60 + float(ss), 3)
    return {"ok": p.returncode == 0, "decoded_duration_s": decoded,
            "silence_s": round(sum(e - s for s, e in iv), 2),
            "silence_intervals": iv,
            "longest_silence": round(
                max((e - s for s, e in iv), default=0.0), 2),
            "errors": errors[:5]}


def _audio_loudness(path, audio_index=0):
    """LUFS متكامل + ذروة dBTP بـloudnorm print (نفس قياس proof
    القانونية، على مسار صوت واحد صراحة 0:a:audio_index؛ الافتراضي
    الأول كما كان) أو None عند تعذر القياس."""
    try:
        p = subprocess.run(
            [FFMPEG, "-nostdin", "-v", "info", "-i", path,
             "-map", f"0:a:{int(audio_index)}", "-vn",
             "-af", "loudnorm=print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, timeout=3600)
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr or "", re.S)
    if not m:
        return None
    try:
        j = json.loads(m.group(0))

        def _f(v):
            v = float(v)
            return None if v == float("-inf") else round(v, 2)
        return {"LUFS": _f(j["input_i"]), "ذروة_dBTP": _f(j["input_tp"]),
                "LRA": _f(j.get("input_lra", "-inf"))}
    except (ValueError, KeyError, TypeError):
        return None


def _stream_duration_s(stream):
    """مدة مسار من ffprobe float>0 أو None (N/A/غياب لا يُخترع)."""
    try:
        v = float((stream or {}).get("duration"))
    except (TypeError, ValueError):
        return None
    return v if v > 0 else None


def _track_label(audio_index, stream):
    return (f"مسار صوت 0:a:{audio_index} "
            f"(stream #{(stream or {}).get('index')}, "
            f"codec={(stream or {}).get('codec_name')})")


def _cover_art_info(streams):
    """كشف صورة/صور الغلاف المرفقة بـffprobe فقط: وجود وأبعاد
    وكودك ورقم مسار لكل غلاف، وvisual_content_inspected=False
    دائمًا — لا ادعاء فحص بصري للمحتوى أبدًا."""
    covers = []
    for s in (streams or []):
        if s.get("codec_type") == "video" and \
                (s.get("disposition") or {}).get("attached_pic"):
            def _dim(v):
                return v if isinstance(v, int) and v > 0 else None
            covers.append({
                "stream_index": s.get("index"),
                "codec": s.get("codec_name"),
                "width": _dim(s.get("width")),
                "height": _dim(s.get("height")),
                "attached_pic": True, "source": "ffprobe",
                "visual_content_inspected": False})
    return {"present": bool(covers), "covers": covers,
            "visual_content_inspected": False,
            "note": "الوجود/الأبعاد/الكودك من ffprobe فقط؛ محتوى "
                    "صورة الغلاف لم يُفحص بصريًا"}


def _prove_audio_only_derivative(path, mod, expect, out_dir, contact,
                                 derivative, streams, fmt_info):
    """proof صوتية صادقة على مشتق بلا مسار فيديو.

    الحدود من DEFAULT_THRESHOLDS في proof القانونية نفسها، والفحوص
    الصوتية فعلية (مسار/مدة/فك ترميز كامل/صمت/LUFS/ذروة/معدل
    عينة) على كل مسار صوت على حدة منسوبًا برقمه وكودكه في
    audio_tracks/مسارات_الصوت؛ المسار الواحد يبقى بفحوصه
    وأسباب فشله القائمة حرفيًا، وفي التعدد تُنسب أسباب الأول
    باسمه أيضًا وأي مسار صامت/فاسد (فك فاشل أو رسائل خطأ فك أو
    مدة مفكوكة منهارة عن مدة مساره) يفشل مسمّى بلا حذف ملف.
    صورة الغلاف المرفقة تُعلن في cover_art/صورة_الغلاف
    (وجود/أبعاد/كودك ffprobe) دون فحص بصري للمحتوى. فحوص
    الفيديو (سواد/تجميد/تزامن
    صورة، وكونتاكت إن طُلب) skipped معلنة بسبب «لا مسار فيديو»
    في checks وskipped_checks — لا فشل ولا نجاح مدّعى، ونسب
    السواد/التجميد في التقرير None لا صفر مقاس. expect بمفاتيح
    فيديو (width/height/fps) على صوتي = فشل مسمّى لا تخطٍّ صامت.
    التقرير *-proof.json منسوب لاسم المشتق وبصمته قبل/بعد،
    والملف لا يُحذف ولا يُعدَّل عند أي فشل."""
    th = dict(getattr(mod, "DEFAULT_THRESHOLDS", None) or {})
    fails, warns = [], []
    checks = {}
    skipped = []

    def _skip(name, label, reason="لا مسار فيديو"):
        entry = {"check": name, "label": label, "status": "skipped",
                 "reason": reason}
        checks[name] = entry
        skipped.append(entry)

    audio_streams = [s for s in (streams or [])
                     if s.get("codec_type") == "audio"]
    a = audio_streams[0] if audio_streams else None
    multi = len(audio_streams) > 1
    # نسبة أسباب المسار الأول باسمه عند التعدد فقط؛ الواحد حرفيًا
    tp = (_track_label(0, a) + ": ") if multi and a else ""
    cover_art = _cover_art_info(streams)
    checks["cover_art"] = {"status": "declared", **cover_art}
    for cv in cover_art["covers"]:
        dims = (f"{cv['width']}x{cv['height']}"
                if cv["width"] and cv["height"] else "غير مقروءة")
        warns.append(
            "صورة غلاف مرفقة (attached_pic) ليست مسار فيديو؛ "
            "لم تُفحص بصريًا — كُشفت بـffprobe فقط: "
            f"stream #{cv['stream_index']} codec={cv['codec']} "
            f"أبعاد {dims} (وجود/أبعاد/كودك معلنة في cover_art، "
            "محتوى الصورة غير مفحوص بصريًا)")
        if dims == "غير مقروءة" or not cv["codec"]:
            checks["cover_art"]["status"] = "warn"
            warns.append(
                f"غلاف stream #{cv['stream_index']}: أبعاد/كودك "
                "غير مقروءة في ffprobe — مُعلنة None لا مُخترعة، "
                "والمحتوى غير مفحوص بصريًا")
    try:
        dur = float((fmt_info or {}).get("duration")
                    or (a or {}).get("duration") or 0)
    except (TypeError, ValueError):
        dur = 0.0

    if not a:
        reason = ("لا مسار صوت قابل للقراءة في المشتق الصوتي "
                  "(ffprobe: لا مسارات) — ملف فاسد أو غير قابل "
                  "لفك الترميز" if not streams else
                  "لا مسار صوت في المشتق الصوتي")
        fails.append(reason)
        checks["audio_stream"] = {"status": "fail", "reason": reason}
        checks["decode"] = {"status": "fail",
                            "reason": "لا مسار صوت قابل لفك الترميز"}
    else:
        checks["audio_stream"] = {
            "status": "pass", "codec": a.get("codec_name"),
            "sample_rate": a.get("sample_rate"),
            "channels": a.get("channels"),
            "audio_streams": len(audio_streams)}

    # المدة وexpect (مدة فقط؛ مفاتيح فيديو فشل مسمّى)
    exp = expect or {}
    video_keys = [k for k in ("width", "height", "fps") if exp.get(k)]
    if video_keys:
        reason = (f"expect فيديو {video_keys} على مشتق صوتي بلا "
                  f"مسار فيديو — لا يُتخطى صامتًا")
        fails.append(reason)
        checks["expect_video"] = {"status": "fail", "reason": reason}
    dur_bad = [k for k in ("dur_min", "dur_max")
               if exp.get(k) is not None and not _num(exp.get(k))]
    if dur_bad:
        reason = f"expect مدة غير رقمية {dur_bad}: لا تُقارن صامتًا"
        fails.append(reason)
        checks["expect_duration"] = {"status": "fail", "reason": reason}
    if dur <= 0:
        if a:
            fails.append("مدة المشتق الصوتي غير مقروءة")
        checks["duration"] = {"status": "fail", "duration_s": dur,
                              "reason": "مدة غير مقروءة"}
    elif dur < th.get("min_duration", 0.5):
        fails.append(f"مدة قصيرة جدًا: {dur:.2f}ث")
        checks["duration"] = {"status": "fail",
                              "duration_s": round(dur, 3)}
    else:
        checks["duration"] = {"status": "pass",
                              "duration_s": round(dur, 3)}
        if not dur_bad:
            if exp.get("dur_min") is not None \
                    and dur < float(exp["dur_min"]):
                fails.append(f"مدة {dur:.2f}ث دون الحد المتوقع "
                             f"{exp['dur_min']}ث")
                checks["duration"]["status"] = "fail"
            if exp.get("dur_max") is not None \
                    and dur > float(exp["dur_max"]):
                fails.append(f"مدة {dur:.2f}ث فوق الحد المتوقع "
                             f"{exp['dur_max']}ث")
                checks["duration"]["status"] = "fail"

    # فك ترميز كامل + صمت فعليان
    dec = {"ok": False, "silence_s": 0.0, "silence_intervals": [],
           "longest_silence": 0.0, "decoded_duration_s": None,
           "errors": []}
    sr = 0.0
    if a:
        dec = _audio_decode_silence_pass(
            path, dur, th.get("silence_db", -40))
        if not dec["ok"]:
            reason = tp + "فشل فك الترميز الكامل للصوت"
            if dec["errors"]:
                reason += f": {dec['errors'][0][:200]}"
            fails.append(reason)
            checks["decode"] = {"status": "fail", "reason": reason,
                                "errors": dec["errors"]}
            _skip("silence", "صمت صوتي", "فشل فك الترميز الكامل")
        else:
            checks["decode"] = {"status": "pass",
                                "errors": dec["errors"]}
            if dec["errors"] and not multi:
                warns.append("رسائل خطأ أثناء الفك: "
                             f"{dec['errors'][:2]}")
            sr = dec["silence_s"] / dur if dur > 0 else 0.0
            checks["silence"] = {
                "status": "pass", "silence_s": dec["silence_s"],
                "ratio": round(sr, 3),
                "longest_s": dec["longest_silence"],
                "intervals": dec["silence_intervals"]}
            if sr > th.get("silence_fail_ratio", 0.60):
                fails.append(tp + f"صمت صوتي {sr:.0%} من المدة")
                checks["silence"]["status"] = "fail"
            elif dec["longest_silence"] > th.get(
                    "silence_warn_longest", 2.0):
                warns.append(
                    tp + f"أطول صمت متصل {dec['longest_silence']}ث "
                    f"(فترات: {dec['silence_intervals'][:4]})")
                checks["silence"]["status"] = "warn"

    # LUFS وذروة فعليان (لا قياس مدّعى عند فشل الفك/غياب المسار)
    loud = None
    if a and dec["ok"]:
        loud = _audio_loudness(path)
        if not loud or loud["LUFS"] is None \
                or loud["LUFS"] < th.get("lufs_silent_below", -50.0):
            fails.append(tp + "الصوت صامت أو غير قابل للقياس")
            checks["loudness_lufs"] = {
                "status": "fail", "measured": loud,
                "reason": "الصوت صامت أو غير قابل للقياس"}
            checks["peak_dbtp"] = {
                "status": "skipped",
                "reason": "الصوت صامت أو غير قابل للقياس"}
            skipped.append({"check": "peak_dbtp", "label": "ذروة dBTP",
                            "status": "skipped",
                            "reason": "الصوت صامت أو غير قابل للقياس"})
        else:
            warn_range = th.get("lufs_warn_range", (-19.0, -13.0))
            checks["loudness_lufs"] = {"status": "pass",
                                       "LUFS": loud["LUFS"],
                                       "LRA": loud.get("LRA")}
            if loud["LUFS"] > th.get("lufs_fail_above", -9.0):
                fails.append(tp + f"علو مفرط {loud['LUFS']} LUFS")
                checks["loudness_lufs"]["status"] = "fail"
            elif not (warn_range[0] <= loud["LUFS"] <= warn_range[1]):
                warns.append(tp + f"LUFS {loud['LUFS']} خارج نطاق التحذير "
                             f"{tuple(warn_range)} (الهدف "
                             f"{th.get('lufs_target', -16.0)})")
                checks["loudness_lufs"]["status"] = "warn"
            peak = loud.get("ذروة_dBTP")
            checks["peak_dbtp"] = {"status": "pass", "dBTP": peak}
            if peak is not None \
                    and peak > th.get("peak_max_dbtp", -1.0):
                fails.append(tp + f"ذروة {peak} dBTP فوق "
                             f"{th.get('peak_max_dbtp', -1.0)}")
                checks["peak_dbtp"]["status"] = "fail"
            elif peak is not None \
                    and peak > th.get("peak_warn_dbtp", -1.5):
                warns.append(tp + f"ذروة قريبة من الحد: {peak} dBTP")
                checks["peak_dbtp"]["status"] = "warn"
    elif a:
        _skip("loudness_lufs", "علو LUFS", "فشل فك الترميز الكامل")
        _skip("peak_dbtp", "ذروة dBTP", "فشل فك الترميز الكامل")

    if a:
        if str(a.get("sample_rate")) not in ("48000", "44100"):
            warns.append(tp + f"معدل عينة غير معتاد: "
                         f"{a.get('sample_rate')}Hz "
                         f"(المتوقع 48000)")
            checks["sample_rate"] = {
                "status": "warn", "sample_rate": a.get("sample_rate")}
        else:
            checks["sample_rate"] = {
                "status": "pass", "sample_rate": a.get("sample_rate")}

    # كل مسار صوت يُقاس ويُنسب باسمه؛ الأول بقياساته أعلاه حرفيًا
    # (مع فحوص تعدد إضافية مسمّاة)، والإضافي بحدود proof نفسها.
    audio_tracks = []
    if a:
        sd0 = _stream_duration_s(a)
        eff0 = sd0 or dec.get("decoded_duration_s") or dur
        if multi and dec["ok"]:
            if dec["errors"]:
                reason = (tp + "رسائل خطأ أثناء فك الترميز (مسار "
                          f"فاسد): {dec['errors'][0][:200]}")
                fails.append(reason)
                checks["decode"] = {"status": "fail",
                                    "reason": reason,
                                    "errors": dec["errors"]}
            ratio0 = dec["silence_s"] / eff0 if eff0 > 0 else 0.0
            if ratio0 > th.get("silence_fail_ratio", 0.60) and \
                    checks.get("silence", {}).get("status") != "fail":
                fails.append(tp + f"صمت صوتي {ratio0:.0%} من مدة "
                             f"المسار نفسه ({eff0:.2f}ث)")
                checks["silence"]["status"] = "fail"
                checks["silence"]["ratio_track"] = round(ratio0, 3)
            dd0 = dec.get("decoded_duration_s")
            if dd0 == 0 or (sd0 and dd0 is not None
                            and dd0 < 0.5 * sd0):
                reason = (tp + f"مدة مفكوكة {dd0}ث منهارة عن مدة "
                          f"المسار {sd0}ث — مسار فاسد/مبتور")
                fails.append(reason)
                checks["decode"] = {"status": "fail",
                                    "reason": reason,
                                    "errors": dec["errors"]}
        rec0 = {
            "audio_index": 0, "map": "0:a:0",
            "stream_index": a.get("index"),
            "codec": a.get("codec_name"),
            "sample_rate": a.get("sample_rate"),
            "channels": a.get("channels"),
            "duration_s": round(eff0, 3) if eff0 else None,
            "duration_source": ("stream" if sd0 else
                                "decoded" if dec.get(
                                    "decoded_duration_s") else
                                "format_fallback"),
            "stream_duration_s": sd0,
            "decoded_duration_s": dec.get("decoded_duration_s"),
            "decode": {"ok": bool(dec["ok"]),
                       "errors": dec["errors"]},
            "silence": {"silence_s": dec["silence_s"],
                        "ratio": round(
                            dec["silence_s"] / eff0, 3)
                        if eff0 > 0 else None,
                        "longest_s": dec["longest_silence"],
                        "intervals": dec["silence_intervals"]},
            "loudness": loud,
            "peak_dbtp": (loud or {}).get("ذروة_dBTP"),
            "check_statuses": {
                k: checks.get(k, {}).get("status")
                for k in ("decode", "silence", "loudness_lufs",
                          "peak_dbtp", "sample_rate")},
            "named_fails": [f for f in fails
                            if tp and f.startswith(tp)],
        }
        rec0["status"] = (
            "fail" if rec0["named_fails"] or "fail" in
            rec0["check_statuses"].values() else
            "warn" if "warn" in rec0["check_statuses"].values()
            else "pass")
        audio_tracks.append(rec0)
        checks["audio_track_0"] = rec0

    for idx, st in enumerate(audio_streams[1:], start=1):
        label = _track_label(idx, st)
        lp = label + ": "
        t_fails, t_warns, t_checks = [], [], {}
        sd = _stream_duration_s(st)
        probe_dur = sd or dur
        t_dec = _audio_decode_silence_pass(
            path, probe_dur, th.get("silence_db", -40),
            audio_index=idx)
        dd = t_dec.get("decoded_duration_s")
        eff = sd or dd or dur
        if eff <= 0:
            t_fails.append(lp + "مدة المسار غير مقروءة "
                           "(لا مدة مسار ولا مفكوكة ولا حاوية)")
            t_checks["duration"] = {"status": "fail",
                                    "duration_s": None}
        elif eff < th.get("min_duration", 0.5):
            # حد min_duration للمشتق كله؛ قصَر مسار إضافي يُعلن
            # تحذيرًا مسمّى لا فشلًا مخترعًا
            t_warns.append(lp + f"مدة مسار قصيرة {eff:.2f}ث دون "
                           f"{th.get('min_duration', 0.5)}ث")
            t_checks["duration"] = {"status": "warn",
                                    "duration_s": round(eff, 3)}
        else:
            t_checks["duration"] = {"status": "pass",
                                    "duration_s": round(eff, 3)}
        decode_bad = False
        if not t_dec["ok"]:
            reason = lp + "فشل فك الترميز الكامل للصوت"
            if t_dec["errors"]:
                reason += f": {t_dec['errors'][0][:200]}"
            t_fails.append(reason)
            decode_bad = True
        elif t_dec["errors"]:
            t_fails.append(lp + "رسائل خطأ أثناء فك الترميز "
                           f"(مسار فاسد): {t_dec['errors'][0][:200]}")
            decode_bad = True
        if t_dec["ok"] and (dd == 0 or (sd and dd is not None
                                        and dd < 0.5 * sd)):
            t_fails.append(lp + f"مدة مفكوكة {dd}ث منهارة عن مدة "
                           f"المسار {sd}ث — مسار فاسد/مبتور")
            decode_bad = True
        t_checks["decode"] = {
            "status": "fail" if decode_bad else "pass",
            "errors": t_dec["errors"], "decoded_duration_s": dd}
        t_loud = None
        if not t_dec["ok"]:
            t_checks["silence"] = {
                "status": "skipped",
                "reason": "فشل فك الترميز الكامل"}
            t_checks["loudness_lufs"] = {
                "status": "skipped",
                "reason": "فشل فك الترميز الكامل"}
            t_checks["peak_dbtp"] = {
                "status": "skipped",
                "reason": "فشل فك الترميز الكامل"}
        else:
            ratio = t_dec["silence_s"] / eff if eff > 0 else 0.0
            t_checks["silence"] = {
                "status": "pass", "silence_s": t_dec["silence_s"],
                "ratio": round(ratio, 3),
                "longest_s": t_dec["longest_silence"],
                "intervals": t_dec["silence_intervals"]}
            if ratio > th.get("silence_fail_ratio", 0.60):
                t_fails.append(lp + f"صمت صوتي {ratio:.0%} من "
                               f"مدة المسار نفسه ({eff:.2f}ث)")
                t_checks["silence"]["status"] = "fail"
            elif t_dec["longest_silence"] > th.get(
                    "silence_warn_longest", 2.0):
                t_warns.append(lp + "أطول صمت متصل "
                               f"{t_dec['longest_silence']}ث "
                               f"(فترات: "
                               f"{t_dec['silence_intervals'][:4]})")
                t_checks["silence"]["status"] = "warn"
            t_loud = _audio_loudness(path, audio_index=idx)
            if not t_loud or t_loud["LUFS"] is None or \
                    t_loud["LUFS"] < th.get("lufs_silent_below",
                                            -50.0):
                t_fails.append(lp + "الصوت صامت أو غير قابل "
                               "للقياس")
                t_checks["loudness_lufs"] = {
                    "status": "fail", "measured": t_loud,
                    "reason": "الصوت صامت أو غير قابل للقياس"}
                t_checks["peak_dbtp"] = {
                    "status": "skipped",
                    "reason": "الصوت صامت أو غير قابل للقياس"}
            else:
                warn_range = th.get("lufs_warn_range",
                                    (-19.0, -13.0))
                t_checks["loudness_lufs"] = {
                    "status": "pass", "LUFS": t_loud["LUFS"],
                    "LRA": t_loud.get("LRA")}
                if t_loud["LUFS"] > th.get("lufs_fail_above", -9.0):
                    t_fails.append(lp + f"علو مفرط "
                                   f"{t_loud['LUFS']} LUFS")
                    t_checks["loudness_lufs"]["status"] = "fail"
                elif not (warn_range[0] <= t_loud["LUFS"]
                          <= warn_range[1]):
                    t_warns.append(
                        lp + f"LUFS {t_loud['LUFS']} خارج نطاق "
                        f"التحذير {tuple(warn_range)} (الهدف "
                        f"{th.get('lufs_target', -16.0)})")
                    t_checks["loudness_lufs"]["status"] = "warn"
                peak = t_loud.get("ذروة_dBTP")
                t_checks["peak_dbtp"] = {"status": "pass",
                                         "dBTP": peak}
                if peak is not None and peak > th.get(
                        "peak_max_dbtp", -1.0):
                    t_fails.append(lp + f"ذروة {peak} dBTP فوق "
                                   f"{th.get('peak_max_dbtp', -1.0)}")
                    t_checks["peak_dbtp"]["status"] = "fail"
                elif peak is not None and peak > th.get(
                        "peak_warn_dbtp", -1.5):
                    t_warns.append(lp + f"ذروة قريبة من الحد: "
                                   f"{peak} dBTP")
                    t_checks["peak_dbtp"]["status"] = "warn"
        if str(st.get("sample_rate")) not in ("48000", "44100"):
            t_warns.append(lp + "معدل عينة غير معتاد: "
                           f"{st.get('sample_rate')}Hz "
                           "(المتوقع 48000)")
            t_checks["sample_rate"] = {
                "status": "warn",
                "sample_rate": st.get("sample_rate")}
        else:
            t_checks["sample_rate"] = {
                "status": "pass",
                "sample_rate": st.get("sample_rate")}
        fails.extend(t_fails)
        warns.extend(t_warns)
        rec = {
            "audio_index": idx, "map": f"0:a:{idx}",
            "stream_index": st.get("index"),
            "codec": st.get("codec_name"),
            "sample_rate": st.get("sample_rate"),
            "channels": st.get("channels"),
            "duration_s": round(eff, 3) if eff else None,
            "duration_source": ("stream" if sd else
                                "decoded" if dd else
                                "format_fallback"),
            "stream_duration_s": sd, "decoded_duration_s": dd,
            "decode": {"ok": bool(t_dec["ok"]) and not decode_bad,
                       "ffmpeg_ok": bool(t_dec["ok"]),
                       "errors": t_dec["errors"]},
            "silence": {"silence_s": t_dec["silence_s"],
                        "ratio": t_checks.get("silence", {}).get(
                            "ratio"),
                        "longest_s": t_dec["longest_silence"],
                        "intervals": t_dec["silence_intervals"]},
            "loudness": t_loud,
            "peak_dbtp": (t_loud or {}).get("ذروة_dBTP"),
            "checks": t_checks,
            "check_statuses": {k: v.get("status")
                               for k, v in t_checks.items()},
            "named_fails": t_fails, "warns": t_warns,
            "status": ("fail" if t_fails else
                       "warn" if t_warns else "pass"),
        }
        audio_tracks.append(rec)
        checks[f"audio_track_{idx}"] = rec

    checks["audio_tracks"] = {
        "status": ("fail" if any(t["status"] == "fail"
                                 for t in audio_tracks)
                   else "warn" if any(t["status"] == "warn"
                                      for t in audio_tracks)
                   else "pass" if audio_tracks else "fail"),
        "count": len(audio_streams),
        "measured": len(audio_tracks),
        "measured_all": bool(audio_streams) and
        len(audio_tracks) == len(audio_streams),
        "tracks": audio_tracks}

    # فحوص الفيديو: skipped معلنة، لا فشل ولا نجاح مدّعى
    _skip("black", "سواد")
    _skip("freeze", "تجميد صورة")
    _skip("av_sync", "تزامن مدد الصورة والصوت")
    if contact:
        _skip("contact_sheet", "كونتاكت شيت")

    sha_after = _sha256_file(path) if os.path.isfile(path) else None
    preserved = sha_after == derivative["sha256"]
    if not preserved:
        fails.append("المشتق تغيّر/اختفى أثناء proof")
    verdict = "fail" if fails else "pass"
    try:
        score, score_why = mod._score(fails, warns, 0.0, 0.0, sr,
                                      loud, th)
    except Exception:
        score, score_why = None, []
    derivative_out = {**derivative,
                      "sha256_before": derivative["sha256"],
                      "sha256_after": sha_after}
    gates_note = ("proof صوتية opt-in شُغّلت على هذا المشتق الصوتي "
                  "نفسه منسوبة لاسمه وبصمته قبل/بعد، بحدود proof "
                  "القانونية؛ فحوص الفيديو skipped معلنة «لا مسار "
                  "فيديو» لا نجاح مدّعى؛ ليست بوابات النهائي "
                  "(08/14/15/Q) ولا اعتماد نشر من المشتق وحده")
    if multi:
        gates_note += (f"؛ قِيست مسارات الصوت كلها "
                       f"({len(audio_streams)}) كلٌّ على حدة "
                       "منسوبة برقمها وكودكها في audio_tracks")
    if cover_art["present"]:
        gates_note += ("؛ صورة الغلاف معلنة بوجودها وأبعادها "
                       "وكودكها من ffprobe في cover_art دون فحص "
                       "بصري لمحتواها")
    rep = {
        "ملف": path, "verdict": verdict,
        "حكم": "ناجح" if verdict == "pass" else "فاشل",
        "نوع_المشتق": "audio_only",
        "مشتق": derivative_out,
        "درجة_من_10": score, "خصومات_الدرجة": score_why,
        "درجة_ملحوظة": "الدرجة على الفحوص الصوتية فقط؛ فحوص "
                        "الفيديو skipped لا تُحتسب نجاحًا ولا خصمًا"
                        + ("؛ نسبة الصمت/العلو في الدرجة من المسار "
                           "الأول وأسباب فشل/تحذير بقية المسارات "
                           "داخلة في القائمتين منسوبة بأسمائها"
                           if multi else ""),
        "متوقع": expect,
        "مدة_ثانية": round(dur, 2),
        "حجم_بايت": derivative["size_bytes"],
        "فيديو": None,
        "صوت_مسار": ({"codec": a.get("codec_name"),
                      "sample_rate": a.get("sample_rate"),
                      "channels": a.get("channels")} if a else None),
        "مسارات_الصوت": audio_tracks,
        "صورة_الغلاف": cover_art,
        "فك_ترميز_كامل": bool(dec["ok"]),
        "سواد_ثانية": None, "نسبة_السواد": None, "فترات_السواد": None,
        "تجميد_ثانية": None, "نسبة_التجميد": None,
        "فترات_التجميد": None,
        "صمت_ثانية": dec["silence_s"], "نسبة_الصمت": round(sr, 3),
        "أطول_صمت_ثانية": dec["longest_silence"],
        "فترات_الصمت": dec["silence_intervals"],
        "علو": loud, "كونتاكت": None,
        "فحوص": checks, "فحوص_متخطاة": skipped,
        "أسباب_الفشل": fails, "تحذيرات": warns,
        "حدود": {k: (list(v) if isinstance(v, tuple) else v)
                 for k, v in th.items()},
        "قواعد_متعلمة_مقروءة": (mod.load_rules()
                                if callable(getattr(mod, "load_rules",
                                                    None)) else {}),
        "ملحوظة_بوابات": gates_note,
    }
    od = os.path.abspath(str(out_dir)) if out_dir \
        else os.path.dirname(path)
    base = os.path.splitext(os.path.basename(path))[0]
    report_path = os.path.join(od, base + "-proof.json")
    try:
        os.makedirs(od, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as fh:
            json.dump({**rep, "تقرير": report_path}, fh,
                      ensure_ascii=False, indent=1)
    except OSError as e:
        return {**_err("derived_proof_error",
                       f"تعذر كتابة تقرير proof الصوتية: "
                       f"{type(e).__name__}: {e}"),
                "applied": True, "audio_only": True,
                "derivative": derivative_out,
                "file_preserved": preserved, "proof": rep,
                "audio_tracks": audio_tracks,
                "cover_art": cover_art,
                "fails": fails, "warns": warns,
                "skipped_checks": skipped, "checks": checks,
                "gates_note": gates_note}
    rep["تقرير"] = report_path
    ok = verdict == "pass" and preserved
    result = {"ok": ok, "applied": True, "audio_only": True,
              "verdict": verdict,
              "code": None if ok else "derived_proof_failed",
              "derivative": derivative_out,
              "file_preserved": preserved,
              "audio_tracks": audio_tracks, "cover_art": cover_art,
              "proof": rep, "fails": fails, "warns": warns,
              "checks": checks, "skipped_checks": skipped,
              "proof_report": report_path,
              "gates_note": gates_note}
    if not ok:
        result["error"] = ("فشل proof الصوتية على المشتق: "
                           + "؛ ".join(fails or [f"حكم {verdict!r}"]))
    return result


def prove_derived_output(path, *, opt_in=False, expect=None,
                         out_dir=None, contact=False):
    """proof القانونية على ملف مشتق نفسه — opt-in صريح فقط.

    بلا opt_in=True: applied=False ولا يُشغَّل شيء ولا يُنشأ أي ملف
    (السلوك القائم حرفيًا). بـopt-in: تُحمَّل proof القائمة فعلًا
    (فك ترميز كامل/سواد/تجميد/صمت/LUFS/ذروة dBTP/تزامن مدد
    المسارات/مقاس وfps ومدة عند expect) وتُشغَّل على هذا الملف
    بعينه، ويُكتب تقريرها *-proof.json بجانبه (أو في out_dir)
    وكونتاكت فقط إن contact=True. النتيجة منسوبة للمشتق باسمه
    وبصمته SHA-256 قبل/بعد (إثبات أن proof لم تعدّله)، وفشل
    الحكم أو تعذر التشغيل يظهر بسبب مسمّى والمشتق يبقى على
    القرص — لا حذف آلي أبدًا. هذه proof على المشتق ليست بوابات
    النهائي (08/14/15/Q) ولا اعتماد نشر منه وحده. المشتق
    الصوتي وحده (بلا مسار فيديو حقيقي، أو فاسد بامتداد صوتي
    بلا مسارات مقروءة) يأخذ فرع proof صوتية بحدود القانونية:
    فحوص صوتية فعلية وفحوص فيديو skipped معلنة «لا مسار
    فيديو»؛ والمشتق المرئي يبقى على proof القانونية حرفيًا."""
    if not opt_in:
        return {"ok": True, "applied": False,
                "reason": "derived_proof_not_opted_in",
                "note": "بلا opt-in صريح: لا proof على المشتق ولا "
                        "ملف أُنشئ والسلوك القائم حرفيًا"}
    if expect is not None and not isinstance(expect, dict):
        return {**_err("derived_proof_bad_expect",
                       f"expect يجب dict أو None: "
                       f"{type(expect).__name__}"), "applied": False}
    if not path or not os.path.isfile(str(path)):
        return {**_err("derived_proof_input_missing",
                       f"ملف المشتق غير موجود: {path}"),
                "applied": False}
    path = os.path.abspath(str(path))
    derivative = {"name": os.path.basename(path), "path": path,
                  "sha256": _sha256_file(path),
                  "size_bytes": os.path.getsize(path)}
    gates_note = ("proof القانونية شُغّلت على هذا المشتق نفسه "
                  "منسوبة لاسمه وبصمته؛ ليست بوابات النهائي "
                  "(08/14/15/Q) المقاسة على النهائي بإعدادات "
                  "المشروع، ولا اعتماد نشر من المشتق وحده")
    try:
        mod = _load_proof_module()
    except Exception as e:      # غياب/كسر الوحدة: رفض مسمّى لا تخطٍّ
        return {**_err("derived_proof_unavailable",
                       f"تعذر تحميل proof القانونية: "
                       f"{type(e).__name__}: {e}"),
                "applied": False, "derivative": derivative,
                "file_preserved": os.path.isfile(path),
                "gates_note": gates_note}
    streams, fmt_info = _probe_streams(path)
    has_audio = any(s.get("codec_type") == "audio"
                    for s in (streams or []))
    if not _real_video_streams(streams) and (
            has_audio
            or os.path.splitext(path)[1].lower() in _AUDIO_ONLY_EXTS):
        return _prove_audio_only_derivative(
            path, mod, expect, out_dir, bool(contact), derivative,
            streams, fmt_info)
    try:
        rep = mod.proof(path, outdir=out_dir, contact=bool(contact),
                        write=True, expect=expect or None)
    except Exception as e:
        return {**_err("derived_proof_error",
                       f"تعذر تشغيل proof على المشتق: "
                       f"{type(e).__name__}: {e}"),
                "applied": True, "derivative": derivative,
                "file_preserved": os.path.isfile(path),
                "gates_note": gates_note}
    if not isinstance(rep, dict) or "verdict" not in rep:
        return {**_err("derived_proof_error",
                       f"proof أعادت {type(rep).__name__} لا "
                       f"تقريرًا بحكم"), "applied": True,
                "derivative": derivative,
                "file_preserved": os.path.isfile(path),
                "gates_note": gates_note}
    preserved = os.path.isfile(path) \
        and _sha256_file(path) == derivative["sha256"]
    verdict = rep.get("verdict")
    fails = list(rep.get("أسباب_الفشل") or [])
    ok = verdict == "pass" and preserved
    result = {"ok": ok, "applied": True, "verdict": verdict,
              "code": None if ok else "derived_proof_failed",
              "derivative": derivative, "file_preserved": preserved,
              "proof": rep, "fails": fails,
              "warns": list(rep.get("تحذيرات") or []),
              "proof_report": rep.get("تقرير"),
              "gates_note": gates_note}
    if not ok:
        reasons = fails or [f"حكم proof على المشتق {verdict!r}"]
        if not preserved:
            reasons = reasons + ["المشتق تغيّر/اختفى أثناء proof"]
        result["error"] = "فشل proof على المشتق: " + "؛ ".join(reasons)
    if rep.get("فيديو") is None:
        result["declared_limit"] = (
            "المشتق بلا مسار فيديو وproof القانونية موجهة "
            "للفيديو: حكمها عليه فشل مسمّى لا نجاح صامت؛ "
            "فحصه الصوتي وحده خارج هذه الوحدة")
    return result
