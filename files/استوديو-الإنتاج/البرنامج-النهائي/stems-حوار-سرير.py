#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
استخراج stems حوار/سرير من مسارات المشروع — قياس Q3/14 كاملًا
================================================================
المصدر: مكتبة البرومبتات Prompt Q3 (تقرير علو فيه نسبة حوار/سرير
كفحص قبول) وPrompt 14 (قياس فجوة LUFS بين مسار الحوار ومسار
المؤثرات واقتراح رفع بسقف لا يحجب الحوار) + حالة البناء: «الباقي
استخراج stems حوار/سرير» — بوابة Q3 (تقرير-علو-Q3.py) كانت لا تقيس
النسبة/التمركز إلا إن قدّم المستدعي مساري stem يدويًا
(export.q3_dialogue_path/q3_bed_path) وإلا خرجت not_applicable حتى
لو المشروع نفسه فيه مسارات حوار ومؤثرات فعلية، وبوابة 14 كانت تقيس
كليبات منفردة من مصادرها لا stem مسار مرندرًا على التايملاين.

ما تفعله هذه الوحدة المعزولة:
 1) تصنيف مسارات الصوت في المشروع الموحّد: حوار/سرد مقابل سرير
    (مؤثرات + موسيقى/أجواء)، بتصريح house_spec.audio_roles أولًا
    ثم تلميح اسم المسار. غير المصنف والملتبس الاسم يُعلنان ولا
    يُخمَّنان، والمكتوم
    (muted) مستبعد معلن لأنه لا يدخل المكس أصلًا.
 2) رندر stem لكل جانب موجود بـffmpeg محلي مجاني بنفس دلالات رندر
    المكس القائم حرفيًا (تحسين-مكتبة/أ/نموذج-متعدد-المسارات.render):
    قص ‎-ss source_in -t length‎، aresample=48000، volume=gain_db،
    adelay بـtimeline_start، amix normalize=0، ومدة الـstem هي مدة
    التايملاين كاملة (الصمت قبل/بين الكليبات جزء من القياس كما في
    المكس). ثلاثة stems عند وجودها: حوار، سرير (مؤثرات+موسيقى)،
    ومؤثرات وحدها (لقياس 14 الحرفي بين مسارين).
 3) قياس LUFS/ذروة كل stem بـloudnorm فعلي وحساب الفجوتين
    حوار−سرير وحوار−مؤثرات كأرقام مستقلة.
 4) تغذية البوابات: q3_inputs() يحوّل النتيجة إلى مدخلات
    run_q3_export_gate (مسار مستخرج لكل جانب موجود، وغياب جانب
    بلا مسارات = absent معلن بدليل مسح التصنيف لا نجاح صامت)،
    ونتيجة الاستخراج نفسها تُمرَّر لبوابات 08/14/15 فتُسجَّل قياسات
    الـstem في قسم 14. اقتراح رفع 14 يبقى applied=False دائمًا:
    هذه الوحدة تقيس وترندر stems قياس فقط، لا تعدّل مكسًا ولا
    تطبّع ولا تنشر ولا تحذف شيئًا.

غياب مسارات جانب = not_applicable معلن صريح في النتيجة والتقرير
(لا stem مخترع ولا صفر مفترض). لكن إن وُجد مسار صوت غير مصنف فلا
يُعلن غياب أي جانب: الجانب الغائب قد يكون داخل غير المصنف،
فالاستخراج incomplete معلن والاعتماد الكامل يبقى محجوبًا عند
المستدعي حتى يُصرَّح بالدور في house_spec.audio_roles.

صوت الفيديو المضمّن (حالة الراوي الأصلية: كليب فيديو بصوته) يُحسب
بتصريح صريح فقط: house_spec.audio_roles باسم كليب الفيديو أو مساره
(dialogue/sfx/bed…) فيدخل فجواته غير المغطاة بكليب صوت صريح من نفس
المصدر والإزاحة في stem جانبه بدلالات عكس المكس نفسها (بلا مضاعفة
المغطى، والمفصول audio_unlinked لا يُعكس ولا يدخل). مضمّن مسموع
فعليًا بلا تصريح = غير محسوب معلن يحجب الاكتمال والاعتماد حتى لو
وجدت مسارات صوت أخرى — كان يمرّ complete سابقًا متى وُجد أي مسار
صوت، فيُقاس Q3/14 على جزء من المكس صامتًا عن الباقي.

حدود صادقة: الـstem يطابق دلالات رندر المكس الحالي (gain/توقيت/
قص/amix) لا معالجات لاحقة على النهائي وحده (loudnorm/ducking إن
طُبّقا خارج المسارات لا يظهران في الـstem، فيُقاس أثرهما في LUFS
النهائي ببوابة Q3 نفسها)، ولا غراف سرعة على الكليبات. تصنيف
المضمّن بلا تصريح تخمين ممنوع. لا سماع بشري ولا فحص هاتف.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys

SCHEMA = "story-nox-dialogue-bed-stems/1"
SAMPLE_RATE = 48000            # قائم: صوت التصدير/الرندر 48kHz
STEM_FILES = {"dialogue": "stem-حوار.wav",
              "bed": "stem-سرير.wav",
              "sfx": "stem-مؤثرات.wav"}
REPORT_JSON = "تقرير-stems-حوار-سرير.json"
REPORT_TXT = "تقرير-stems-حوار-سرير.txt"

# أدوار معلنة مقبولة في house_spec.audio_roles (تصريح يتقدم على التلميح)
_DECLARED = {
    "dialogue": ("dialogue", "voice", "narration", "speech",
                 "حوار", "راوٍ", "راوي", "سرد", "تعليق", "تعليق-صوتي"),
    "sfx": ("sfx", "fx", "مؤثر", "مؤثرات", "sound-effect", "sound_effect"),
    "bed": ("bed", "music", "ambient",
            "سرير", "موسيقى", "أجواء", "خلفية"),
}
# تلميحات اسم المسار — نفس تلميحات بوابات 08/14/15 للحوار/المؤثرات
# مضافًا إليها الموسيقى/السرير التي لم تكن مصنفة هناك.
_SFX_HINTS = ("sfx", "مؤثر", "مؤثرات", "fx", "sound-effect", "sound_effect")
_BED_HINTS = ("music", "موسيقى", "bed", "سرير", "ambient", "أجواء")
_DIALOGUE_HINTS = ("dialogue", "voice", "حوار", "راو", "سرد", "تعليق",
                   "narration", "speech")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


# ------------------------------------------------------------------ تصنيف
def classify_audio_tracks(project):
    """تصنيف مسارات الصوت: dialogue / sfx / bed_music / unclassified.

    السرير الكامل لQ3 = sfx + bed_music. التصريح في
    house_spec.audio_roles يتقدم؛ دور معلن مجهول القيمة لا يُخمَّن
    فيقع المسار في unclassified مع سبب معلن. اسم يحمل تلميحات أكثر
    من جانب (حوار+مؤثرات مثلًا) ملتبس: unclassified معلن لا تخمين
    جانب بأسبقية ترتيب الفحص. muted مستبعد معلن
    (لا يدخل المكس). مسارات غير الصوت لا تُمس."""
    roles = (project.get("house_spec") or {}).get("audio_roles") or {}
    if not isinstance(roles, dict):
        roles = {}
    out = {"dialogue": [], "sfx": [], "bed_music": [],
           "unclassified": [], "muted_excluded": [],
           "declared_unknown_role": [], "ambiguous_name_tracks": []}
    for tr in ((project.get("timeline") or {}).get("tracks") or []):
        if not isinstance(tr, dict) or tr.get("kind") != "audio":
            continue
        if tr.get("muted"):
            out["muted_excluded"].append(tr)
            continue
        declared = str(roles.get(tr.get("id"), "")).strip().lower()
        tid = str(tr.get("id", "")).lower()
        if declared:
            placed = False
            for side, values in _DECLARED.items():
                if declared in values:
                    out["bed_music" if side == "bed" else side].append(tr)
                    placed = True
                    break
            if not placed:
                out["unclassified"].append(tr)
                out["declared_unknown_role"].append(
                    {"track_id": tr.get("id"), "declared_role": declared})
        else:
            matched = [side for side, hints in (
                ("sfx", _SFX_HINTS), ("bed_music", _BED_HINTS),
                ("dialogue", _DIALOGUE_HINTS))
                if any(h in tid for h in hints)]
            if len(matched) > 1:
                out["unclassified"].append(tr)
                out["ambiguous_name_tracks"].append(
                    {"track_id": tr.get("id"), "matched_sides": matched})
            elif matched:
                out[matched[0]].append(tr)
            else:
                out["unclassified"].append(tr)
    return out


# ------------------------------------------------------------------ قياس
def measure_loudness(path):
    """integrated LUFS + true peak عبر ffmpeg loudnorm print؛
    None إن تعذر (صمت تام/بلا صوت) — المستدعي يعلنه خطأ صريحًا."""
    if not path or not os.path.isfile(path) or os.path.getsize(path) == 0:
        return None
    try:
        r = subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "info", "-i", path, "-vn",
             "-af", "loudnorm=print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return None
    try:
        j = json.loads(m.group(0))
        lufs, tp = float(j["input_i"]), float(j["input_tp"])
    except (ValueError, KeyError, TypeError):
        return None
    if not (math.isfinite(lufs) and math.isfinite(tp)):
        return None
    return {"integrated_lufs": round(lufs, 2),
            "true_peak_dbtp": round(tp, 2)}


def _probe_duration(path):
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=60)
        return float(r.stdout.strip())
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None


def _clip_length(clip, path):
    """طول الكليب كما يحسمه الرندر: duration ثم source_out−source_in
    ثم حتى نهاية المصدر. None إن تعذر الحسم."""
    if _num(clip.get("duration")):
        return float(clip["duration"])
    source_in = float(clip.get("source_in") or 0.0)
    if _num(clip.get("source_out")):
        return float(clip["source_out"]) - source_in
    dur = _probe_duration(path) if path and os.path.isfile(path) else None
    return dur - source_in if dur is not None else None


def timeline_duration(project, base_dir):
    """مدة التايملاين كما في الرندر: أقصى نهاية كليب على كل المسارات.
    كليب بمدة غير محسومة يُتخطى هنا فقط (خطؤه يظهر عند استخراج
    جانبه إن كان صوتًا مصنفًا) ولا يُخترع له طول."""
    total = 0.0
    for tr in ((project.get("timeline") or {}).get("tracks") or []):
        if not isinstance(tr, dict):
            continue
        for clip in tr.get("clips") or []:
            if not isinstance(clip, dict) or not _num(
                    clip.get("timeline_start", 0.0)):
                continue
            src = clip.get("source") or ""
            path = src if os.path.isabs(src) else os.path.join(
                base_dir or "", src)
            length = _clip_length(clip, path)
            if length is not None and length > 0:
                total = max(total, float(clip.get("timeline_start") or 0.0)
                            + length)
    return round(total, 3)


# ------------------------------------------------------------------ رندر stem
def _side_clips(tracks, base_dir):
    """كليبات جانب واحد محققة للرندر + أخطاء صريحة لكل كليب فاسد.
    لا كليب يُسقط صامتًا: غير الصوتي/المفقود/الفاسد خطأ معلن يمنع
    ادعاء stem كامل."""
    clips, errors = [], []
    for tr in tracks:
        for clip in tr.get("clips") or []:
            if not isinstance(clip, dict):
                errors.append(f"كليب غير صالح على مسار «{tr.get('id')}»")
                continue
            cid = clip.get("id")
            if clip.get("kind") != "audio":
                errors.append(
                    f"كليب «{cid}» على مسار صوت «{tr.get('id')}» نوعه "
                    f"{clip.get('kind')!r} لا audio — لا يدخل stem صوت "
                    "ولا يُسقط صامتًا")
                continue
            src = clip.get("source") or ""
            path = src if os.path.isabs(src) else os.path.join(
                base_dir or "", src)
            start = clip.get("timeline_start", 0.0)
            source_in = clip.get("source_in", 0.0)
            gain = clip.get("gain_db", 0.0)
            if not os.path.isfile(path):
                errors.append(f"مصدر كليب «{cid}» مفقود: {src!r}")
                continue
            if not (_num(start) and start >= 0 and _num(source_in)
                    and source_in >= 0 and _num(gain)):
                errors.append(
                    f"كليب «{cid}» قيم توقيت/كسب فاسدة: "
                    f"timeline_start={start!r} source_in={source_in!r} "
                    f"gain_db={gain!r} — لا افتراض صامت")
                continue
            length = _clip_length(clip, path)
            if length is None or length <= 0:
                errors.append(f"كليب «{cid}» مدة غير محسومة/غير موجبة: "
                              f"{length!r}")
                continue
            clips.append({"id": cid, "track_id": tr.get("id"),
                          "source": src, "path": os.path.abspath(path),
                          "timeline_start": float(start),
                          "source_in": float(source_in),
                          "length_s": round(float(length), 3),
                          "gain_db": float(gain)})
    clips.sort(key=lambda c: (c["timeline_start"], str(c["id"])))
    return clips, errors


def _render_stem(clips, total_s, out_path):
    """رندر stem واحد بدلالات المكس حرفيًا؛ يعيد (ok, خطأ_أو_None)."""
    inputs, filters, labels = [], [], []
    for i, c in enumerate(clips):
        inputs += ["-ss", f"{c['source_in']:.3f}",
                   "-t", f"{c['length_s']:.3f}", "-i", c["path"]]
        delay = int(round(c["timeline_start"] * 1000))
        filters.append(
            f"[{i}:a]aresample={SAMPLE_RATE},"
            f"volume={c['gain_db']:.2f}dB,adelay={delay}|{delay}[a{i}]")
        labels.append(f"a{i}")
    filters.append(
        "".join(f"[{a}]" for a in labels)
        + f"amix=inputs={len(labels)}:duration=longest:normalize=0,"
          f"apad,atrim=0:{total_s:.3f},asetpts=N/SR/TB[aout]")
    tmp = out_path + ".tmp.wav"
    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", *inputs,
           "-filter_complex", ";".join(filters), "-map", "[aout]",
           "-t", f"{total_s:.3f}", "-c:a", "pcm_s16le",
           "-ar", str(SAMPLE_RATE), tmp]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"تعذر تشغيل ffmpeg لرندر stem: {e}"
    if r.returncode != 0 or not os.path.isfile(tmp) \
            or os.path.getsize(tmp) == 0:
        tail = (r.stderr or "").strip()[-400:]
        return False, f"فشل رندر stem بـffmpeg: {tail}"
    os.replace(tmp, out_path)
    return True, None


def _declared_side(value):
    v = str(value or "").strip().lower()
    for side, values in _DECLARED.items():
        if v in values:
            return "bed_music" if side == "bed" else side
    return None


def _has_audio_stream(path):
    """True/False بفحص ffprobe فعلي؛ None إن تعذر الفحص/غاب الملف."""
    if not path or not os.path.isfile(path):
        return None
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a",
             "-show_entries", "stream=index", "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    return bool(r.stdout.strip())


def _unlinked_video_ids(project):
    raw = (project.get("house_spec") or {}).get("audio_unlinked")
    if isinstance(raw, dict):
        return {str(k) for k in raw}
    if isinstance(raw, (list, tuple, set)):
        return {str(x) for x in raw}
    return set()


def embedded_audio_accounting(project, base_dir):
    """حساب صوت الفيديو المضمّن كما يعكسه رندر المكس حرفيًا.

    كليب فيديو ظاهر غير مفصول بمصدر فيه صوت: فجواته غير المغطاة
    بكليب صوت صريح (نفس المصدر المحلول ونفس إزاحة بداية−source_in
    ضمن 0.05ث، كما _pipeline_audio) تدخل المكس فعلًا. دور مصرّح في
    house_spec.audio_roles باسم الكليب (يتقدم) أو مسار الفيديو ->
    كليبات stem لجانبه بكسب كليب الفيديو. بلا تصريح/بدور مجهول ->
    unaccounted معلن. مصدر مفقود/غير قابل للفحص -> unprobeable
    معلن (التصدير نفسه يفشل عليه؛ لا يُدّعى سماعه ولا غيابه).
    مصرّح بلا صوت في المصدر -> errors صريحة لا غياب صامت."""
    roles = (project.get("house_spec") or {}).get("audio_roles") or {}
    if not isinstance(roles, dict):
        roles = {}
    unlinked = _unlinked_video_ids(project)
    explicit = []
    for tr in ((project.get("timeline") or {}).get("tracks") or []):
        if not isinstance(tr, dict) or tr.get("kind") != "audio" \
                or tr.get("muted"):
            continue
        for clip in tr.get("clips") or []:
            if not isinstance(clip, dict) or clip.get("kind") != "audio":
                continue
            src = clip.get("source") or ""
            path = src if os.path.isabs(src) else os.path.join(
                base_dir or "", src)
            start, source_in = clip.get("timeline_start", 0.0), \
                clip.get("source_in", 0.0)
            if not (_num(start) and _num(source_in)):
                continue
            length = _clip_length(clip, path)
            if length is None or length <= 0:
                continue
            explicit.append((os.path.abspath(path), float(start),
                             float(start) + length,
                             float(start) - float(source_in)))
    declared = {"dialogue": [], "sfx": [], "bed_music": []}
    unaccounted, unprobeable, unknown, errors = [], [], [], []
    for tr in ((project.get("timeline") or {}).get("tracks") or []):
        if not isinstance(tr, dict) or tr.get("kind") != "video" \
                or tr.get("hidden"):
            continue
        for clip in tr.get("clips") or []:
            if not isinstance(clip, dict) or clip.get("kind") != "video" \
                    or str(clip.get("id")) in unlinked \
                    or not clip.get("source"):
                continue
            src = clip["source"]
            path = src if os.path.isabs(src) else os.path.join(
                base_dir or "", src)
            path = os.path.abspath(path)
            raw_role = roles.get(clip.get("id"), roles.get(tr.get("id")))
            side = _declared_side(raw_role) if raw_role else None
            has_audio = _has_audio_stream(path)
            base = {"track_id": tr.get("id"), "clip_id": clip.get("id"),
                    "source": src}
            if has_audio is None:
                unprobeable.append({**base, "declared_role": raw_role})
                continue
            if not has_audio:
                if raw_role:
                    errors.append(
                        f"دور مضمّن مصرّح {raw_role!r} لكليب فيديو "
                        f"«{clip.get('id')}» لكن مصدره بلا مسار صوت "
                        "فعليًا — تصريح لا يطابق المصدر، لا غياب صامت")
                continue
            start, source_in = clip.get("timeline_start", 0.0), \
                clip.get("source_in", 0.0)
            gain = clip.get("gain_db", 0.0)
            if not (_num(start) and start >= 0 and _num(source_in)
                    and source_in >= 0 and _num(gain)):
                errors.append(
                    f"كليب فيديو «{clip.get('id')}» قيم توقيت/كسب "
                    f"فاسدة لمضمّنه: timeline_start={start!r} "
                    f"source_in={source_in!r} gain_db={gain!r}")
                continue
            length = _clip_length(clip, path)
            if length is None or length <= 0:
                errors.append(
                    f"كليب فيديو «{clip.get('id')}» مدة مضمّنه غير "
                    f"محسومة/غير موجبة: {length!r}")
                continue
            start, length = float(start), float(length)
            offset = start - float(source_in)
            covered = sorted(
                (max(start, a), min(start + length, b))
                for s_, a, b, off in explicit
                if s_ == path and abs(off - offset) <= 0.05
                and min(start + length, b) > max(start, a))
            gaps, cursor = [], start
            for lo, hi in covered:
                if lo > cursor + 0.01:
                    gaps.append((cursor, lo))
                cursor = max(cursor, hi)
            if start + length > cursor + 0.01:
                gaps.append((cursor, start + length))
            if not gaps:
                continue      # مغطى صريحًا كله: كليبه الصريح يحسبه
            gap_rows = [{"start": round(a, 3), "end": round(b, 3)}
                        for a, b in gaps]
            if raw_role and side is None:
                unknown.append({**base, "declared_role": raw_role,
                                "gaps": gap_rows})
                unaccounted.append({**base, "declared_role": raw_role,
                                    "gaps": gap_rows,
                                    "reason": "دور مصرّح مجهول القيمة"})
                continue
            if side is None:
                unaccounted.append({**base, "declared_role": None,
                                    "gaps": gap_rows,
                                    "reason": "مضمّن مسموع بلا تصريح دور"})
                continue
            for n, (a, b) in enumerate(gaps, 1):
                declared[side].append({
                    "id": f"مضمّن-{clip.get('id')}"
                          + (f"-{n}" if len(gaps) > 1 else ""),
                    "track_id": tr.get("id"), "source": src,
                    "path": path, "timeline_start": round(a, 6),
                    "source_in": round(float(source_in) + a - start, 6),
                    "length_s": round(b - a, 3),
                    "gain_db": float(gain), "embedded": True,
                    "video_clip_id": clip.get("id")})
    for side in declared:
        declared[side].sort(key=lambda c: (c["timeline_start"],
                                           str(c["id"])))
    return {"declared": declared, "unaccounted": unaccounted,
            "unprobeable": unprobeable, "unknown_role": unknown,
            "errors": errors}


def extract_stems(project, base_dir, out_dir, duration_s=None,
                  write_report=True):
    """استخراج stems الحوار/السرير/المؤثرات من مسارات المشروع وقياسها.

    يعيد dict دائمًا ولا يرفع لبيانات ناقصة: كل نقص errors/not_applicable
    معلن. جانب بلا مسارات مصنفة = not_applicable؛ غيابه لا يُعلن
    absent مؤكدًا إن وُجد مسار صوت غير مصنف (قد يكون هو الجانب)."""
    errors, warns = [], []
    if not isinstance(project, dict) or not isinstance(
            project.get("timeline"), dict):
        errors.append("بيانات مشروع ناقصة/غير موحّدة — لا مسارات لاستخراج "
                      "stems منها؛ خطأ صريح لا تخطي صامت")
        project = project if isinstance(project, dict) else {}
    cls = classify_audio_tracks(project)
    unclassified_ids = [t.get("id") for t in cls["unclassified"]]
    if unclassified_ids:
        warns.append(
            f"مسارات صوت غير مصنفة حوار/سرير: {unclassified_ids} — "
            "لا تُخمَّن ولا تدخل أي stem؛ صرّح بها في "
            "house_spec.audio_roles حتى يكتمل قياس Q3/14")
    for u in cls["declared_unknown_role"]:
        warns.append(f"دور معلن مجهول لمسار «{u['track_id']}»: "
                     f"{u['declared_role']!r} — عومل غير مصنف صراحة")
    for u in cls["ambiguous_name_tracks"]:
        warns.append(f"اسم مسار ملتبس «{u['track_id']}» يحمل تلميحات "
                     f"{u['matched_sides']} — عومل غير مصنف معلن لا "
                     "تخمين جانب؛ صرّح بدوره في house_spec.audio_roles")
    emb = embedded_audio_accounting(project, base_dir)
    errors += emb["errors"]
    for u in emb["unaccounted"]:
        warns.append(
            f"صوت مضمّن غير محسوب لكليب فيديو «{u['clip_id']}» على "
            f"مسار «{u['track_id']}» ({u['reason']}) فجواته "
            f"{u['gaps']} تدخل المكس ولا تدخل أي stem — صرّح بدوره "
            "في house_spec.audio_roles باسم الكليب أو المسار "
            "(dialogue/sfx/bed) أو افصل صوته unlink حتى يكتمل "
            "قياس Q3/14")
    for u in emb["unprobeable"]:
        warns.append(
            f"مصدر كليب فيديو «{u['clip_id']}» غير قابل لفحص الصوت "
            f"المضمّن ({u['source']!r} مفقود/غير مقروء) — لا يُدّعى "
            "سماع مضمّنه ولا غيابه")
    total = float(duration_s) if _num(duration_s) and duration_s > 0 \
        else timeline_duration(project, base_dir)
    if total <= 0:
        errors.append("مدة التايملاين صفر/غير محسومة — لا stem يُرندر "
                      "على مدة مخترعة")
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError as e:
        errors.append(f"تعذر إنشاء مجلد stems {out_dir}: {e}")

    side_tracks = {"dialogue": cls["dialogue"],
                   "bed": cls["sfx"] + cls["bed_music"],
                   "sfx": cls["sfx"]}
    side_embedded = {"dialogue": emb["declared"]["dialogue"],
                     "bed": emb["declared"]["sfx"]
                     + emb["declared"]["bed_music"],
                     "sfx": emb["declared"]["sfx"]}
    sides = {}
    for side, tracks in side_tracks.items():
        entry = {"status": None, "path": None,
                 "tracks": [t.get("id") for t in tracks],
                 "embedded_clips": [c["id"]
                                    for c in side_embedded[side]],
                 "clips": [], "measured": None, "reason": None}
        sides[side] = entry
        if not tracks and not side_embedded[side]:
            entry["status"] = "not_applicable"
            entry["reason"] = (
                f"not_applicable معلن: لا مسار {side} مصنف في المشروع"
                + (" — لكن توجد مسارات غير مصنفة/مضمّن غير محسوب قد "
                   "تكون هي هذا الجانب، فالغياب غير مؤكد"
                   if unclassified_ids or emb["unaccounted"] else
                   " — غياب مؤكد بمسح التصنيف والمضمّن"))
            continue
        clips, clip_errors = _side_clips(tracks, base_dir)
        clips = sorted(clips + side_embedded[side],
                       key=lambda c: (c["timeline_start"], str(c["id"])))
        entry["clips"] = [{k: v for k, v in c.items() if k != "path"}
                          for c in clips]
        if clip_errors:
            entry["status"] = "error"
            entry["reason"] = "كليبات جانب فاسدة/مفقودة — لا stem جزئي " \
                              "يُقدَّم كاملًا"
            errors += clip_errors
            continue
        if not clips:
            entry["status"] = "not_applicable"
            entry["reason"] = (f"not_applicable معلن: مسارات {side} مصنفة "
                               "بلا أي كليب صوت فعلي — لا stem يُخترع")
            continue
        if total <= 0 or errors and not os.path.isdir(out_dir):
            entry["status"] = "error"
            entry["reason"] = "مدة/مجلد غير صالحين — رندر stem محجوب صراحة"
            continue
        out_path = os.path.join(out_dir, STEM_FILES[side])
        ok, err = _render_stem(clips, total, out_path)
        if not ok:
            entry["status"] = "error"
            entry["reason"] = err
            errors.append(f"stem {side}: {err}")
            continue
        entry["path"] = os.path.abspath(out_path)
        entry["measured"] = measure_loudness(out_path)
        if entry["measured"] is None:
            entry["status"] = "error"
            entry["reason"] = (f"stem {side} رُندر لكن LUFS غير قابل "
                               "للقياس (صمت تام على التايملاين) — "
                               "خطأ صريح لا صفر مفترض")
            errors.append(entry["reason"])
        else:
            entry["status"] = "rendered"

    def _lufs(side):
        m = sides[side]["measured"]
        return m["integrated_lufs"] if m else None

    dlg, bed, sfx = _lufs("dialogue"), _lufs("bed"), _lufs("sfx")
    gaps = {
        "dialogue_to_bed_db": round(dlg - bed, 2)
        if dlg is not None and bed is not None else None,
        "dialogue_to_sfx_db": round(dlg - sfx, 2)
        if dlg is not None and sfx is not None else None,
    }
    # غياب مؤكد فقط بلا غير مصنف وبلا خطأ جانب: عندها absent معلن
    # بدليل مسح، فيخرج Q3 بـnot_applicable[declared_absent] صريح.
    # استثناء حاسم: بلا أي مسار صوت غير مكتوم فيه كليبات يعكس
    # الرندر صوت الفيديو المضمّن مسارًا ضمنيًا، فتركيب المكس مجهول
    # ولا يُعلن غياب حوار/سرير أصلًا — not_applicable غير مؤكد
    # يحجب الاعتماد الكامل كما كان، لا نجاح صامت.
    has_rendered_audio_track = any(
        (tr.get("clips") or [])
        for group in (cls["dialogue"], cls["sfx"], cls["bed_music"],
                      cls["unclassified"])
        for tr in group)
    has_declared_embedded = any(emb["declared"][s] for s in emb["declared"])
    # مضمّن مسموع غير مصرّح يحجب دائمًا (حتى مع مسارات صوت أخرى:
    # جزء من المكس خارج القياس). غير قابل للفحص يحجب فقط إن لم
    # يوجد أي مصدر صوت محسوب أصلًا (سلوك ما قبل التصريح حرفيًا
    # لمشروع بلا مسارات صوت)؛ بمصادر محسوبة يُعلن في warns والتقرير
    # والتصدير نفسه يفشل على المصدر المفقود.
    embedded_possible = bool(
        emb["unaccounted"]
        or (emb["unprobeable"] and not has_rendered_audio_track
            and not has_declared_embedded))
    absent = {}
    for side in ("dialogue", "bed"):
        absent[side] = bool(
            sides[side]["status"] == "not_applicable"
            and not unclassified_ids and not errors
            and not embedded_possible)
    complete = bool(not errors and not unclassified_ids
                    and not embedded_possible and all(
        sides[s]["status"] in ("rendered", "not_applicable")
        for s in sides))
    result = {
        "schema": SCHEMA,
        "timeline_duration_s": total,
        "sample_rate": SAMPLE_RATE,
        "classification": {
            "dialogue_tracks": [t.get("id") for t in cls["dialogue"]],
            "sfx_tracks": [t.get("id") for t in cls["sfx"]],
            "bed_music_tracks": [t.get("id") for t in cls["bed_music"]],
            "bed_tracks": [t.get("id") for t in side_tracks["bed"]],
            "unclassified_audio_tracks": unclassified_ids,
            "muted_excluded_tracks":
                [t.get("id") for t in cls["muted_excluded"]],
            "declared_unknown_role": cls["declared_unknown_role"],
            "ambiguous_name_tracks": cls["ambiguous_name_tracks"],
            "embedded_declared_clips": {
                s: [c["id"] for c in emb["declared"][s]]
                for s in ("dialogue", "sfx", "bed_music")},
            "embedded_unaccounted": emb["unaccounted"],
            "embedded_unprobeable": emb["unprobeable"],
            "embedded_unknown_role": emb["unknown_role"],
        },
        "sides": sides,
        "gaps_db": gaps,
        "absent_declared": absent,
        "embedded_audio_possible": embedded_possible,
        "complete": complete,
        "errors": errors,
        "warns": warns,
        "applied_changes": [],
        "note": "stems قياس فقط بدلالات رندر المكس؛ اقتراح رفع 14 "
                "يبقى applied=False بانتظار اعتماد، لا تعديل مكس هنا",
        "limits": ["لا فصل مصادر من المكس النهائي: الـstem من مسارات "
                   "المشروع المصنفة فقط، وغير المصنف خارج القياس معلنًا",
                   "معالجات على النهائي وحده (loudnorm/ducking خارج "
                   "المسارات) لا تظهر في الـstem",
                   "صوت فيديو مضمّن بلا تصريح دور في audio_roles "
                   "(كليب/مسار) لا يُستخرج ولا يُخمَّن، وغير المحسوب "
                   "منه يحجب الاكتمال",
                   "قياس ffmpeg على ملفات فعلية؛ لا سماع بشري ولا فحص هاتف"],
        "report_paths": [],
    }
    if write_report and os.path.isdir(out_dir):
        try:
            jp = os.path.join(out_dir, REPORT_JSON)
            tp = os.path.join(out_dir, REPORT_TXT)
            result["report_paths"] = [os.path.abspath(jp),
                                      os.path.abspath(tp)]
            with open(jp, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2,
                          default=str)
            with open(tp, "w", encoding="utf-8") as f:
                f.write(render_report(result))
        except OSError as e:
            result["report_paths"] = []
            result["errors"].append(f"تعذرت كتابة تقرير stems: {e}")
            result["complete"] = False
    return result


def q3_inputs(stems, declared_dialogue_path=None, declared_bed_path=None,
              bed_absent_declared=False, dialogue_absent_declared=False):
    """مدخلات run_q3_export_gate من stems مستخرجة + تصريحات المستدعي.

    مسار معلن يدويًا يتقدم على المستخرج (السلوك القائم حرفيًا).
    تصريح غياب مع جانب مستخرج فعليًا = تناقض معلن: يبقى تصريح
    الغياب ولا يُمرَّر المسار، ويُسجَّل التناقض ليحجب الاعتماد عند
    المستدعي — لا تجاوز صامت لأيٍّ منهما. جانب غائب مؤكد بالمسح
    يخرج absent=True فيُسجَّل Q3 نسبة not_applicable[declared_absent]
    صريحة؛ جانب مفقود لغير مصنف/خطأ يخرج بلا مسار وبلا absent
    فيُسجَّل stem_not_provided ويحجب الاعتماد الكامل كما كان."""
    sides = (stems or {}).get("sides") or {}
    absent = (stems or {}).get("absent_declared") or {}
    contradictions, source = [], {}

    def _side(side, declared_path, declared_absent):
        entry = sides.get(side) or {}
        extracted = entry.get("path") if entry.get("status") in (
            "rendered", "error") else None
        if declared_path:
            source[side] = "declared_path"
            if declared_absent:
                contradictions.append(
                    f"تناقض معلن: {side} له مسار معلن يدويًا وتصريح "
                    f"غياب {side}_absent معًا — يُمرَّران كما هما "
                    "ليحجبا الاعتماد عند بوابة Q3 والمستدعي، "
                    "لا تجاوز صامت لأيٍّ منهما")
            return declared_path, bool(declared_absent)
        if declared_absent and extracted:
            contradictions.append(
                f"تناقض معلن: {side}_absent مصرح في المشروع لكن مسارات "
                f"{side} فعلية استُخرجت ({entry.get('tracks')}) — "
                "الاعتماد محجوب حتى يُحسم التصريح، لا تجاوز صامت")
            source[side] = "contradiction_declared_absent_vs_tracks"
            return None, True
        if extracted and entry.get("status") == "rendered":
            source[side] = "extracted_stem"
            return extracted, False
        if declared_absent:
            source[side] = "declared_absent"
            return None, True
        if absent.get(side):
            source[side] = "absent_confirmed_by_track_scan"
            return None, True
        source[side] = "missing_unverified"
        return None, False

    dlg_path, dlg_absent = _side("dialogue", declared_dialogue_path,
                                 dialogue_absent_declared)
    bed_path, bed_absent = _side("bed", declared_bed_path,
                                 bed_absent_declared)
    return {"dialogue_path": dlg_path, "bed_path": bed_path,
            "dialogue_absent": dlg_absent, "bed_absent": bed_absent,
            "source": source, "contradictions": contradictions}


def render_report(r):
    lines = ["تقرير stems حوار/سرير — Story Nox (Q3/14)",
             f"مدة التايملاين: {r['timeline_duration_s']}ث | "
             f"اكتمال الاستخراج: {r['complete']}"]
    c = r["classification"]
    lines.append(f"تصنيف: حوار={c['dialogue_tracks']} "
                 f"مؤثرات={c['sfx_tracks']} "
                 f"موسيقى/سرير={c['bed_music_tracks']} "
                 f"غير مصنف={c['unclassified_audio_tracks']} "
                 f"مكتوم مستبعد={c['muted_excluded_tracks']}")
    for side in ("dialogue", "bed", "sfx"):
        s = r["sides"][side]
        lines.append(f"- {side}: {s['status']} مسارات={s['tracks']} "
                     f"مقاس={s['measured']} ملف={s['path']}"
                     + (f" — {s['reason']}" if s["reason"] else ""))
    _emb = r["classification"].get("embedded_declared_clips") or {}
    if any(_emb.values()):
        lines.append(f"مضمّن مصرّح داخل stems: {_emb}")
    for u in r["classification"].get("embedded_unaccounted") or []:
        lines.append(f"مضمّن غير محسوب: كليب «{u['clip_id']}» "
                     f"({u['reason']}) فجوات={u['gaps']}")
    lines.append(f"فجوات: حوار−سرير={r['gaps_db']['dialogue_to_bed_db']}dB "
                 f"حوار−مؤثرات={r['gaps_db']['dialogue_to_sfx_db']}dB")
    lines.append(f"غياب مؤكد معلن: {r['absent_declared']}")
    for w in r["warns"]:
        lines.append(f"تحذير صريح: {w}")
    for e in r["errors"]:
        lines.append(f"خطأ صريح: {e}")
    lines.append(r["note"])
    for lim in r["limits"]:
        lines.append(f"حد صادق: {lim}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="استخراج stems حوار/سرير من مسارات مشروع موحّد وقياسها")
    ap.add_argument("project")
    ap.add_argument("--base")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    with open(a.project, encoding="utf-8") as f:
        project = json.load(f)
    base = a.base or os.path.dirname(os.path.abspath(a.project))
    r = extract_stems(project, base, a.out)
    print(render_report(r), end="")
    return 0 if r["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
