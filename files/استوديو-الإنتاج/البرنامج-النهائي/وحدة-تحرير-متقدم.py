#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
وحدة تحرير متقدم قابلة للدمج في البرنامج-النهائي/برنامج.py — وحدة أ
====================================================================
تسدّ الفجوات الخمس الموثقة في حالة-بناء-برنامج-المونتاج.txt
(آخر تحديث: «لا split ولا إضافة كليب من ملف ولا تحرير نص كابشن داخل
الواجهة ولا سحب بين المسارات بالمؤشر؛ undo في الذاكرة فقط»):

  1. split_clip          قصّ كليب عند زمن مطلق على التايملاين.
  2. add_clip_from_file  إضافة كليب من ملف مع تحقق وجود ومدة بـffprobe.
  3. edit_caption_text   تحرير نص كليب كابشن.
  4. move_clip_to_track  نقل كليب بين المسارات (منطق API) + مقتطف
                         HTML/JS للسحب بين المسارات في HTML_JS_SNIPPET
                         (وملف واجهة-سحب-بين-المسارات.html بجانبها).
  5. PersistentHistory   undo/redo دائم على القرص (ملف جانبي
                         <مشروع>.history.json) يبقى بعد إعادة التشغيل.

التصميم للدمج دون كسر القائم:
- تعمل على كائنات UnifiedProject/Track/Clip القائمة (duck-typing):
  لا تستورد المخطط ولا تعدّل أي ملف قائم، ولا تعرف برنامج.py.
- apply_edit_op(project, body, ...) موزّع عمليات بنفس عقد
  UiState._apply الحالي: يرجع detail dict أو يرفع ValueError،
  فيمرّ بعدها على UiState._commit القائم (validate + حفظ ذرّي + .bak)
  كما هو. أسماء العمليات: split / add_clip / caption_text / move_track.
- PersistentHistory بنفس دلالات undo القائمة (push قبل/بعد كل تحرير
  ناجح، undo_step/redo_step بالحالة الحالية) لكن القيود دلتا مسار
  صغيرة لا نسخ مشروع كاملة (Prompt04)؛ هدف التراجع يُستخرج بـ
  peek_undo/peek_redo(current) لا بقراءة قمة القائمة مباشرة، وملفات
  اللقطات القديمة تُهاجَر عند التحميل.

لا متصفح، لا ثري دي، لا نشر، لا مدفوع. ffprobe محلي مجاني فقط.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import pickle
import shutil
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))

def _load_q24(name, filename):
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(name, os.path.join(HERE, filename))
    _mod = _ilu.module_from_spec(_spec)
    import sys as _sys
    _sys.modules[name] = _mod
    _spec.loader.exec_module(_mod)
    return _mod


_design_q2 = _load_q24("design_tokens_q2", "توكنات-تصميم-Q2.py")
TOKENS = _design_q2.load_design_tokens()
_motion_q4 = _load_q24("motion_config_q4", "إعدادات-موشن-Q4.py")
MOTION_CONFIG = _motion_q4.load_motion_config()

MIN_CLIP = 0.1            # نفس حد برنامج.py: أقصر مدة كليب بعد أي قص
UNDO_CAP = 50             # نفس سقف برنامج.py لعدد لقطات التراجع
HISTORY_SCHEMA = "story-nox-history/1"
OPS = ("split", "add_clip", "caption_text", "move_track")

# توافق نوع الكليب مع نوع المسار — أشدّ من Track.validate القائم
# (الذي يسمح بنص على مسار فيديو مثلًا) لأن النقل/الإضافة قرار تحريري
# صريح: كابشن↔نص فقط، صوت↔صوت فقط، فيديو↔فيديو/صورة فقط.
COMPAT = {
    "caption": ("text",),
    "audio": ("audio",),
    "video": ("video", "image"),
}

_IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
_AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac"}
_VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi"}


def _r3(v) -> float:
    return round(float(v), 3)


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


def _find(project, clip_id):
    found = project.timeline.find_clip(str(clip_id or ""))
    if not found:
        raise ValueError(f"كليب غير موجود: {clip_id!r}")
    return found                       # (track, clip)


def _find_track(project, track_id):
    track = next((t for t in project.timeline.tracks
                  if t.id == str(track_id or "")), None)
    if track is None:
        raise ValueError(f"مسار غير موجود: {track_id!r}")
    return track


def _unique_id(project, base: str) -> str:
    taken = {c.id for t in project.timeline.tracks for c in t.clips}
    base = str(base or "كليب").strip() or "كليب"
    if base not in taken:
        return base
    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"


def check_compat(track, clip_kind: str) -> None:
    allowed = COMPAT.get(track.kind)
    if allowed is None:
        raise ValueError(f"نوع مسار غير معروف: {track.kind!r}")
    if clip_kind not in allowed:
        raise ValueError(
            f"كليب {clip_kind} لا يوضع على مسار {track.id} ({track.kind})"
            f" — المسموح: {'/'.join(allowed)}")


# ------------------------------------------------------------------ 1) split
def split_clip(project, clip_id, at, new_id=None, min_clip=MIN_CLIP) -> dict:
    """قصّ كليب عند زمن مطلق `at` (ثوانٍ على التايملاين) إلى كليبين متلاصقين.

    الأول يحتفظ بالمعرّف والبداية، والثاني يبدأ عند `at` بمعرّف جديد
    (<id>-ب افتراضيًا، فريد دائمًا) ويكمل المصدر من حيث انتهى الأول:
    source_in الثاني = source_in الأول + الإزاحة، وsource_out/duration
    يُقسمان باتساق أيًّا كان الحاضر منهما. كليب النص يُقسم نصه بالكلمات
    تناسبيًا مع الإزاحة إن أمكن، وإلا يُكرَّر النص مع علم needs_review.
    يرفض القص خارج الكليب أو أقرب من min_clip لأي حافة (نفس MIN_CLIP).
    """
    if not _num(at):
        raise ValueError("split يحتاج at رقميًا بالثواني (زمن مطلق)")
    track, clip = _find(project, clip_id)
    start, length = float(clip.timeline_start), clip.length
    offset = float(at) - start
    if offset < min_clip or length - offset < min_clip:
        raise ValueError(
            f"قص عند {float(at):.3f}ث خارج كليب {clip.id} "
            f"({start:.3f}–{start + length:.3f}ث) أو أقرب من "
            f"{min_clip}ث لحافة")
    offset = _r3(offset)
    second = copy.deepcopy(clip)
    second.id = _unique_id(project, new_id or f"{clip.id}-ب")
    second.timeline_start = _r3(start + offset)
    second.source_in = _r3(float(clip.source_in or 0) + offset)
    if clip.duration is not None:
        clip.duration = offset
        second.duration = _r3(length - offset)
    if clip.source_out is not None:
        second.source_out = clip.source_out
        clip.source_out = _r3(float(clip.source_in or 0) + offset)
    detail = {"clip_id": clip.id, "new_clip_id": second.id,
              "track_id": track.id, "at": _r3(at),
              "first": {"start": _r3(clip.timeline_start),
                        "duration": _r3(clip.length),
                        "source_in": _r3(clip.source_in or 0),
                        "source_out": clip.source_out},
              "second": {"start": _r3(second.timeline_start),
                         "duration": _r3(second.length),
                         "source_in": _r3(second.source_in),
                         "source_out": second.source_out}}
    if clip.kind == "text":
        words = str(clip.text or "").split()
        cut = round(len(words) * offset / length) if length else 0
        if len(words) >= 2 and 1 <= cut < len(words):
            clip.text = " ".join(words[:cut])
            second.text = " ".join(words[cut:])
            detail["text_split"] = True
        else:                # كلمة واحدة: لا اختراع نص — تكرار معلَّم
            detail["text_split"] = False
            detail["needs_review"] = "نص الكابشن مكرر في الشطرين"
        detail["first"]["text"] = clip.text
        detail["second"]["text"] = second.text
    track.clips.insert(track.clips.index(clip) + 1, second)
    return detail


# ------------------------------------------------------- 2) إضافة من ملف
def probe_media(path: str) -> dict:
    """تحقق وجود ملف وسائط ومدته ونوعه عبر ffprobe (محلي، بلا شبكة).

    يرجع {path, exists, duration|None, kind: video|audio|image,
    has_video, has_audio, width, height, fps}. يرفع ValueError إن
    الملف غائب أو ليس وسائط قابلة للقراءة. الصورة مدتها None.
    """
    if not path or not os.path.isfile(path):
        raise ValueError(f"ملف غير موجود: {path!r}")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise ValueError("ffprobe غير متاح على الجهاز — تعذر التحقق من المدة")
    proc = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,width,height,avg_frame_rate",
         "-of", "json", path],
        capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise ValueError(f"ffprobe رفض الملف {os.path.basename(path)}: "
                         + (proc.stderr or "").strip()[:200])
    try:
        data = json.loads(proc.stdout or "{}")
    except ValueError:
        raise ValueError(f"ناتج ffprobe غير مقروء لملف {path!r}")
    streams = data.get("streams") or []
    vids = [s for s in streams if s.get("codec_type") == "video"]
    auds = [s for s in streams if s.get("codec_type") == "audio"]
    ext = os.path.splitext(path)[1].lower()
    raw_dur = (data.get("format") or {}).get("duration")
    try:
        duration = float(raw_dur) if raw_dur not in (None, "N/A") else None
    except (TypeError, ValueError):
        duration = None
    # صورة ثابتة: مسار فيديو بلا مدة (أو امتداد صورة) — ليست فيديو
    if ext in _IMAGE_EXT or (vids and duration is None and not auds):
        kind, duration = "image", None
    elif vids:
        kind = "video"
    elif auds:
        kind = "audio"
    else:
        raise ValueError(f"لا مسار فيديو/صوت/صورة في الملف: {path!r}")
    if kind in ("video", "audio") and (duration is None or duration <= 0):
        raise ValueError(f"مدة غير محسومة بـffprobe لملف {path!r}")
    fps = None
    if vids and "/" in str(vids[0].get("avg_frame_rate") or ""):
        num, den = str(vids[0]["avg_frame_rate"]).split("/", 1)
        if float(den or 0):
            fps = round(float(num) / float(den), 3)
    return {"path": path, "exists": True,
            "duration": _r3(duration) if duration else None, "kind": kind,
            "has_video": bool(vids), "has_audio": bool(auds),
            "width": (vids[0].get("width") if vids else None),
            "height": (vids[0].get("height") if vids else None),
            "fps": fps}


def add_clip_from_file(project, source, track_id=None, start=None,
                       clip_id=None, duration=None, kind=None,
                       base_dir=None, clip_factory=None,
                       image_duration=MOTION_CONFIG["elements"]["image_clip"]["duration_s"]) -> dict:
    """إضافة كليب من ملف: تحقق وجود/مدة بـffprobe ثم إدراج على مسار متوافق.

    source: مسار كما سيُحفظ في المشروع (نسبي يبقى نسبيًا، ويُحلّ
    للتحقق مقابل base_dir). track_id اختياري: أول مسار متوافق النوع.
    start اختياري: نهاية آخر كليب على المسار (إلحاق) أو 0 إن فارغًا.
    duration اختياري: قصّ من بداية المصدر (لا يتجاوز مدته المقاسة)؛
    للصورة هو مدة العرض (افتراضي image_duration).
    clip_factory: منشئ Clip (hier.Clip عند الدمج)؛ بلا تمرير يُستنتج
    من نوع أول كليب قائم في المشروع.
    """
    if not isinstance(source, str) or not source.strip():
        raise ValueError("add_clip يحتاج source (مسار ملف)")
    source = source.strip()
    resolved = source if os.path.isabs(source) else os.path.join(
        os.path.abspath(base_dir) if base_dir else os.getcwd(), source)
    info = probe_media(resolved)                 # وجود + مدة + نوع فعلي
    clip_kind = str(kind or info["kind"])
    if clip_kind != info["kind"]:
        raise ValueError(f"kind={clip_kind} يخالف نوع الملف الفعلي "
                         f"{info['kind']} (ffprobe)")
    if track_id:
        track = _find_track(project, track_id)
    else:
        track = next((t for t in project.timeline.sorted_tracks()
                      if clip_kind in COMPAT.get(t.kind, ())), None)
        if track is None:
            raise ValueError(f"لا مسار متوافق مع كليب {clip_kind} في المشروع")
    check_compat(track, clip_kind)
    if duration is not None and not _num(duration):
        raise ValueError("duration يجب أن يكون رقميًا بالثواني")
    if clip_kind == "image":
        dur = float(duration) if duration is not None else float(image_duration)
        if dur < MIN_CLIP:
            raise ValueError(f"مدة صورة أقصر من {MIN_CLIP}ث")
        source_out = None
    else:
        dur = float(duration) if duration is not None else info["duration"]
        if dur < MIN_CLIP or dur > info["duration"] + 0.001:
            raise ValueError(f"duration {dur} خارج مدة الملف المقاسة "
                             f"{info['duration']}ث")
        dur = min(dur, info["duration"])
        source_out = _r3(dur)
    if start is None:
        ends = [c.timeline_end for c in track.clips
                if c.duration is not None or c.source_out is not None]
        start = max(ends) if ends else 0.0
    if not _num(start) or float(start) < 0:
        raise ValueError("start يجب أن يكون رقميًا ≥ 0")
    factory = clip_factory
    if factory is None:
        existing = next((c for t in project.timeline.tracks
                         for c in t.clips), None)
        if existing is None:
            raise ValueError("مشروع بلا كليبات: مرّر clip_factory=hier.Clip")
        factory = type(existing)
    stem = os.path.splitext(os.path.basename(source))[0]
    clip = factory(id=_unique_id(project, clip_id or stem), kind=clip_kind,
                   source=source, timeline_start=_r3(start), source_in=0.0,
                   source_out=source_out, duration=_r3(dur), text="",
                   opacity=1.0, gain_db=0.0, scale=1.0)
    track.clips.append(clip)
    return {"clip_id": clip.id, "track_id": track.id, "kind": clip_kind,
            "source": source, "start": clip.timeline_start,
            "duration": clip.duration, "source_out": clip.source_out,
            "probe": info}


# ------------------------------------------------- 3) تحرير نص كابشن
def edit_caption_text(project, clip_id, text, max_len=500) -> dict:
    """تحرير نص كليب كابشن (kind=text على مسار caption حصرًا).

    النص يُجرَّد من الطرفين ويُرفض فارغًا أو أطول من max_len؛ ترميز
    الإبراز **كلمة** القائم يبقى كما يكتبه المحرر. لا يمسّ التوقيت.
    """
    track, clip = _find(project, clip_id)
    if clip.kind != "text" or track.kind != "caption":
        raise ValueError(f"كليب {clip.id} ليس كابشن نصيًا "
                         f"(kind={clip.kind} على مسار {track.kind})")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("نص الكابشن فارغ")
    new = text.strip()
    if len(new) > max_len:
        raise ValueError(f"نص الكابشن أطول من {max_len} حرفًا")
    old, clip.text = clip.text, new
    return {"clip_id": clip.id, "track_id": track.id,
            "old_text": old, "text": new,
            "start": _r3(clip.timeline_start), "duration": _r3(clip.length)}


# ------------------------------------------------- 4) نقل بين المسارات
def move_clip_to_track(project, clip_id, track_id, start=None) -> dict:
    """نقل كليب إلى مسار آخر (واختياريًا بداية جديدة) مع فحص التوافق.

    يرفض النقل لنفس المسار (ذلك move القائم) ولنوع غير متوافق،
    ويرجع تداخلات الكليب مع كليبات المسار الهدف بعد النقل (للكابشن
    يرفضها validate القائم في _commit؛ للفيديو/الصوت تُبلَّغ فقط
    لأن التداخل تراكب مشروع هناك).
    """
    track, clip = _find(project, clip_id)
    target = _find_track(project, track_id)
    if target.id == track.id:
        raise ValueError(f"الكليب {clip.id} على المسار {track.id} أصلًا "
                         "— للنقل داخله استخدم move")
    check_compat(target, clip.kind)
    if start is not None and (not _num(start) or float(start) < 0):
        raise ValueError("start يجب أن يكون رقميًا ≥ 0")
    track.clips.remove(clip)
    if start is not None:
        clip.timeline_start = _r3(start)
    target.clips.append(clip)
    overlaps = [{"with": a, "seconds": ov}
                for a, b, ov in target.overlaps() if clip.id in (a, b)]
    return {"clip_id": clip.id, "from_track": track.id,
            "track_id": target.id, "start": _r3(clip.timeline_start),
            "duration": _r3(clip.length), "overlaps": overlaps}


# ------------------------------------------------- موزّع عمليات للدمج
def apply_edit_op(project, body: dict, base_dir=None,
                  clip_factory=None) -> dict:
    """نقطة الدمج الواحدة: نفس عقد UiState._apply (detail أو ValueError).

    body: {op: split|add_clip|caption_text|move_track, ...}
      split:        {clip_id, at, new_id?}
      add_clip:     {source, track_id?, start?, clip_id?, duration?}
      caption_text: {clip_id, text}
      move_track:   {clip_id, track_id, start?}
    بعد نجاحها يمرّ الناتج على UiState._commit القائم دون تغيير.
    """
    if not isinstance(body, dict):
        raise ValueError("جسم التحرير يجب أن يكون كائن JSON")
    op = str(body.get("op") or "")
    if op == "split":
        return split_clip(project, body.get("clip_id"), body.get("at"),
                          new_id=body.get("new_id"))
    if op == "add_clip":
        return add_clip_from_file(
            project, body.get("source"), track_id=body.get("track_id"),
            start=body.get("start"), clip_id=body.get("clip_id"),
            duration=body.get("duration"), kind=body.get("kind"),
            base_dir=base_dir, clip_factory=clip_factory)
    if op == "caption_text":
        return edit_caption_text(project, body.get("clip_id"),
                                 body.get("text"))
    if op == "move_track":
        return move_clip_to_track(project, body.get("clip_id"),
                                  body.get("track_id"),
                                  start=body.get("start"))
    raise ValueError(f"عملية تحرير متقدم غير معروفة: {op!r} "
                     f"(المعروفة: {'/'.join(OPS)})")


# ------------------------------------------------- 5) undo/redo دائم
def _hash_dict(d: dict) -> str:
    # check_circular=False: dict مشروع من to_dict/JSON لا دورات فيه،
    # والبايتات/البصمة مطابقة حرفيًا للصيغة القائمة (مقاسًا ~1.3ms
    # أسرع عند 2000 كليب) فلا تتغير بصمات ملفات التاريخ القائمة.
    # دورة افتراضية ترفع ValueError كما كانت dumps ترفعها.
    try:
        raw = json.dumps(d, ensure_ascii=False, sort_keys=True,
                         check_circular=False).encode("utf-8")
    except RecursionError:
        raise ValueError("Circular reference detected") from None
    return hashlib.sha256(raw).hexdigest()


_JSON_SCALARS = frozenset((str, int, float, bool, type(None)))


def _json_deepcopy(x):
    """deepcopy لحاويات JSON (dict/list/قيم عددية/نصية) أسرع من
    copy.deepcopy العام (~4× مقاسًا عند 2000 كليب: 20.4→4.6ms) لأنه
    لا يفحص __deepcopy__/memo لكل عقدة. أي نوع غير JSON يُنسخ
    بـcopy.deepcopy كما قبل. حدود معلنة: لا يحفظ مشاركة المرجع
    الواحد بين موضعين (يُكرَّر) ولا الدورات (RecursionError) —
    dict المشروع من to_dict/JSON لا دورات فيه ومشاركته الداخلية
    (house_spec) لا تعتمد عليها دلالات التاريخ؛ القيمة والبصمة
    والمساواة مطابقة لdeepcopy حرفيًا."""
    t = type(x)
    if t is dict:
        return {k: _json_deepcopy(v) for k, v in x.items()}
    if t is list:
        return [_json_deepcopy(v) for v in x]
    if t in _JSON_SCALARS:
        return x
    return copy.deepcopy(x)



# دلتا JSON عامة بين حالتي مشروع: عمليات مسار تُحوّل a إلى b.
#   {"p": [مسار], "v": قيمة}        تعيين (إضافة/استبدال)
#   {"p": [مسار], "x": 1}            حذف مفتاح dict
#   {"p": [مسار-قائمة], "sp": [بداية, عدد-محذوف, [قيم-جديدة]]}
# قوائم: بادئة/لاحقة مشتركة تُختصر، والوسط متساوي الطول يُفاضل عنصرًا
# عنصرًا (نقل كليب واحد = عملية واحدة) وغير المتساوي splice واحد
# (split/delete/add كليب = splice صغير لا نسخة قائمة كاملة).
# اختصار a == b للحاويات سريع؛ تغيّر نوع عددي صرف داخل حاوية متساوية
# القيمة (1 مقابل 1.0) قد لا يُلتقط هنا لكن بصمة الهدف في القيد
# تكشفه عند التطبيق فيُرفض التراجع صراحة بدل حالة خاطئة صامتة.
def _diff(a, b, path: list, ops: list) -> None:
    if type(a) is dict and type(b) is dict:
        if a == b:
            return
        for k in a:
            if k not in b:
                ops.append({"p": path + [k], "x": 1})
        for k, v in b.items():
            if k not in a:
                ops.append({"p": path + [k], "v": _json_deepcopy(v)})
            else:
                _diff(a[k], v, path + [k], ops)
        return
    if type(a) is list and type(b) is list:
        if a == b:
            return
        pre = 0
        limit = min(len(a), len(b))
        while pre < limit and a[pre] == b[pre]:
            pre += 1
        suf = 0
        while suf < limit - pre and a[-1 - suf] == b[-1 - suf]:
            suf += 1
        mid_a = a[pre:len(a) - suf]
        mid_b = b[pre:len(b) - suf]
        if len(mid_a) == len(mid_b):
            for i, (x, y) in enumerate(zip(mid_a, mid_b)):
                _diff(x, y, path + [pre + i], ops)
        else:
            ops.append({"p": path,
                        "sp": [pre, len(mid_a), _json_deepcopy(mid_b)]})
        return
    if type(a) is not type(b) or a != b:
        ops.append({"p": path, "v": _json_deepcopy(b)})


def _delta_ops(source: dict, target: dict) -> list:
    """عمليات تحوّل source إلى target (كلتاهما dict مشروع)."""
    ops: list = []
    _diff(source, target, [], ops)
    return ops


def _apply_ops(current: dict, ops: list) -> dict:
    """نسخة عميقة من current بعد تطبيق عمليات الدلتا بالترتيب."""
    result = _json_deepcopy(current)
    for op in ops:
        path = op["p"]
        if "sp" in op:
            node = result
            for key in path:
                node = node[key]
            start, count, items = op["sp"]
            node[start:start + count] = _json_deepcopy(items)
        elif not path:
            result = _json_deepcopy(op["v"])
        else:
            node = result
            for key in path[:-1]:
                node = node[key]
            if op.get("x"):
                del node[path[-1]]
            else:
                node[path[-1]] = _json_deepcopy(op["v"])
    return result


def _is_delta_entry(entry) -> bool:
    return isinstance(entry, dict) and (
        set(entry) <= {"d", "h"} and isinstance(entry.get("d"), list)
        or set(entry) <= {"s", "h"} and isinstance(entry.get("s"), dict))


def _migrate_legacy_stack(snapshots: list) -> list:
    """لقطات كاملة قديمة -> قيود دلتا: كل قيد دلتا من خليفته في السلسلة،
    والقمة (خليفتها الحالة الحالية غير المعروفة هنا) لقطة واحدة تُحوّل
    كسولًا عند أول push/undo/redo يعرف الحالة الخليفة فعلًا."""
    # بصمة لكل لقطة عند الهجرة = 49 تسلسل مشروع كامل عند الفتح؛
    # تكفي بصمة القمة، وبقية القيود يحرسها عند التطبيق تطابق الحالة
    # الحالية مع last_hash المتسلسل خطوة خطوة (انظر _target).
    entries = []
    for i, snap in enumerate(snapshots):
        if i + 1 < len(snapshots):
            entries.append({"d": _delta_ops(snapshots[i + 1], snap)})
        else:
            entries.append({"s": snap, "h": _hash_dict(snap)})
    return entries


class PersistentHistory:
    """تاريخ undo/redo دلتا على القرص: <مشروع>.history.json.

    نفس دلالات القائم حرفيًا: push(before, after) بعد كل تحرير ناجح
    يمسح redo، وundo_step(current) يرجع حالة ما قبل آخر تحرير ويدفع
    الحالية إلى redo، والعكس. الفرق (Prompt04): القيد دلتا صغيرة
    (عمليات مسار تحوّل الحالة الحالية إلى المستهدفة) لا نسخة مشروع
    كاملة، فحجم الملف وزمن إعادة كتابته لا ينموان مع حجم المشروع ×50.
    قيد لقطة كاملة {"s": ...} يبقى فقط حيث لا تُعرف الحالة الخليفة
    (push بلا after، أو قمة تاريخ قديم قبل أول عملية) ويُحوّل لدلتا
    كسولًا متى عُرفت الخليفة. ملفات التاريخ القديمة (لقطات كاملة،
    بلا history_format) تُهاجَر عند التحميل لا تُرفض.
    كل قيد يحمل بصمة sha256 للحالة التي يستعيدها (h) وبصمة آخر حالة
    (last_hash) كما قبل: تطبيق دلتا على حالة عُدّلت خارجيًا لا ينتج
    بصمة الهدف فيُرفض صراحة بدل تراجع صامت فوق حالة مجهولة،
    وmatches(current) يكشف التعديل الخارجي عند الفتح كما قبل.
    كل تغيير يُحفظ ذرّيًا (dumps مضغوط + كتابة واحدة + fsync +
    os.replace) فورًا. ملف تالف لا يُبتلع: يُنقل إلى
    .history.json.bad-<وقت> ويبدأ تاريخ فارغ مع تحذير self.warning.
    push وحده يستخدم كاش بصمة صغيرًا داخل العملية (_cached_hash):
    بصمة before في التحرير المتتابع هي بصمة after سابقه المحسوبة
    توًا، وإعادة تسلسل المشروع كاملًا لها أغلى مكوّن في push
    (~10.5ms من ~23.7 عند 2000 كليب مقاسًا). قيمة البصمة نفسها
    لا تتغير أبدًا — الكاش يختصر إعادة حسابها فقط متى ثبت تطابق
    الحالة بايتًا ببايت (انظر _cached_hash لإثبات التكافؤ).
    """

    def __init__(self, project_path: str, cap: int = UNDO_CAP):
        self.project_path = os.path.abspath(project_path)
        self.path = self.project_path + ".history.json"
        self.cap = max(1, int(cap))
        self.undo: list = []      # قيود دلتا/لقطة، القمة آخر عنصر
        self.redo: list = []
        self.last_hash: str | None = None
        self.warning: str | None = None
        self._hash_cache: dict = {}   # مفتاح pickle -> بصمة (push فقط)
        self.load()

    # ------------------------------------------------ قراءة/كتابة ذرّية
    def load(self) -> "PersistentHistory":
        self.undo, self.redo, self.last_hash = [], [], None
        if not os.path.isfile(self.path):
            return self
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict) \
                    or data.get("schema") != HISTORY_SCHEMA \
                    or not isinstance(data.get("undo"), list) \
                    or not isinstance(data.get("redo"), list) \
                    or not all(isinstance(x, dict)
                               for x in data["undo"] + data["redo"]):
                raise ValueError("شكل ملف التاريخ غير معروف")
            fmt = data.get("history_format")
            if fmt == "delta/1":
                if not all(_is_delta_entry(x)
                           for x in data["undo"] + data["redo"]):
                    raise ValueError("قيود دلتا تالفة في ملف التاريخ")
                self.undo = data["undo"][-self.cap:]
                self.redo = data["redo"][-self.cap:]
            elif fmt is None:      # قديم: لقطات كاملة تُهاجَر لدلتا
                self.undo = _migrate_legacy_stack(
                    data["undo"][-self.cap:])
                self.redo = _migrate_legacy_stack(
                    data["redo"][-self.cap:])
            else:
                raise ValueError(f"history_format غير معروف: {fmt!r}")
            self.last_hash = data.get("last_hash")
        except (OSError, ValueError) as exc:
            bad = f"{self.path}.bad-{int(time.time())}"
            try:
                os.replace(self.path, bad)
            except OSError:
                bad = self.path
            self.warning = (f"ملف تاريخ تالف ({exc}) نُقل إلى "
                            f"{os.path.basename(bad)} وبُدئ تاريخ فارغ")
            self.undo, self.redo, self.last_hash = [], [], None
        return self

    def _save(self) -> None:
        data = {"schema": HISTORY_SCHEMA, "history_format": "delta/1",
                "project": self.project_path,
                "undo": self.undo, "redo": self.redo,
                "last_hash": self.last_hash, "cap": self.cap}
        payload = json.dumps(data, ensure_ascii=False)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)

    # ------------------------------------------------ دلالات القائم
    @property
    def can_undo(self) -> bool:
        return bool(self.undo)

    @property
    def can_redo(self) -> bool:
        return bool(self.redo)

    def matches(self, current: dict) -> bool:
        """هل حالة المشروع الحالية هي آخر حالة سجّلها التاريخ؟
        True أيضًا إن لا بصمة بعد (تاريخ جديد/قديم بلا بصمة)."""
        return self.last_hash is None or self.last_hash == _hash_dict(current)

    def _target(self, entry: dict, current: dict) -> dict:
        """الحالة التي يستعيدها القيد من current، بتحقق بصمة الهدف."""
        if "s" in entry:
            target = _json_deepcopy(entry["s"])
        else:
            target = _apply_ops(current, entry["d"])
        want = entry.get("h")
        if want is not None:
            ok = _hash_dict(target) == want
        elif self.last_hash is not None:
            # قيد مهاجَر بلا بصمة هدف: شرطه أن الحالة الحالية هي
            # آخر حالة سجّلها التاريخ (سلسلة last_hash)
            ok = _hash_dict(current) == self.last_hash
        else:
            ok = True
        if not ok:
            raise ValueError(
                "التاريخ لا يطابق حالة المشروع الحالية (تعديل خارجي؟) "
                "— أُلغي التراجع/الإعادة وبقي المشروع كما هو")
        return target

    def peek_undo(self, current: dict) -> dict | None:
        """هدف التراجع التالي دون تقدّم (للحفظ/التحقق قبل الالتزام)."""
        return self._target(self.undo[-1], current) if self.undo else None

    def peek_redo(self, current: dict) -> dict | None:
        return self._target(self.redo[-1], current) if self.redo else None

    @staticmethod
    def _convert_top(stack: list, successor: dict) -> None:
        """قمة لقطة كاملة -> دلتا متى عُرفت الحالة التي تُطبق عليها."""
        if stack and "s" in stack[-1]:
            snap = stack[-1]["s"]
            stack[-1] = {"d": _delta_ops(successor, snap),
                         "h": stack[-1].get("h") or _hash_dict(snap)}

    def _cached_hash(self, state: dict) -> str:
        """_hash_dict(state) نفسه حرفيًا، بكاش مفتاحه pickle(state).

        تكافؤ: pickle (dumps فقط، لا loads أبدًا) تسلسل قابل للعكس
        يميّز ما يميّزه تسلسل JSON القانوني في _hash_dict (1 مقابل
        1.0 مقابل True، و-0.0 مقابل 0.0)؛ تساوي بايتاته لحالتين
        يعني تطابقهما بنيويًا ونوعيًا (المشاركة المرجعية وترتيب
        المفاتيح إن اختلفا اختلفت البايتات فكان إخفاق كاش آمنًا لا
        إصابة خاطئة)، فتتطابق بايتات JSON القانونية والبصمة.
        بايتاته دالة في رسم الحالة وحده لا في refcount خارجه
        (marshal مرفوض مقاسًا: FLAG_REF يتبدل بتبدل المراجع
        الخارجية فلا إصابات). المفتاح بايتات منسوخة لا مرجع
        للحالة، فتعديل المستدعي حالته بعد push لا يفسد الكاش.
        الكاش داخل العملية فقط ومحدود بأربع حالات. عقد push حالة
        مشروع JSON (to_dict/ملف)؛ ما يقبله pickle ولا يقبله JSON
        (set/دورة/كائن مخصص) يمرّ على _hash_dict كما قبل ويرفع
        خطأه نفسه ولا يدخل الكاش، وما يرفضه pickle نفسه كذلك."""
        try:
            key = pickle.dumps(state, protocol=5)
        except Exception:
            return _hash_dict(state)
        hit = self._hash_cache.pop(key, None)
        if hit is not None:
            self._hash_cache[key] = hit      # الأحدث استخدامًا أخيرًا
            return hit
        digest = _hash_dict(state)
        self._hash_cache[key] = digest
        while len(self._hash_cache) > 4:
            del self._hash_cache[next(iter(self._hash_cache))]
        return digest

    def push(self, before: dict, after: dict | None = None) -> None:
        """بعد تحرير ناجح: ادفع دلتا ما قبل، امسح redo، احفظ فورًا.
        بلا after لا تُعرف الحالة الخليفة فيُدفع قيد لقطة (توافق)."""
        self._convert_top(self.undo, before)
        if after is None:
            entry = {"s": _json_deepcopy(before),
                     "h": self._cached_hash(before)}
        else:
            entry = {"d": _delta_ops(after, before),
                     "h": self._cached_hash(before)}
            self.last_hash = self._cached_hash(after)
        self.undo.append(entry)
        del self.undo[:-self.cap]
        self.redo.clear()
        self._save()

    def undo_step(self, current: dict,
                  target: dict | None = None) -> dict | None:
        """ارجع حالة ما قبل آخر تحرير (أو None) وادفع الحالية إلى redo.

        target اختياري: ناتج peek_undo(current) نفسه متى حُسب قبل
        الحفظ (UiState) فلا يُعاد بناؤه (deepcopy مشروع كامل) ولا
        بصمته؛ بصمة القيد h تحققت في peek فهي last_hash الجديدة.
        بلا target يُبنى ويُتحقق هنا كما قبل حرفيًا."""
        if not self.undo:
            return None
        entry = self.undo[-1]
        if target is None:
            target = self._target(entry, current)
        self.undo.pop()
        self.redo.append({"d": _delta_ops(target, current),
                          "h": _hash_dict(current)})
        del self.redo[:-self.cap]
        self._convert_top(self.undo, target)
        self.last_hash = entry.get("h") or _hash_dict(target)
        self._save()
        return target

    def redo_step(self, current: dict,
                  target: dict | None = None) -> dict | None:
        """target اختياري من peek_redo(current) كما في undo_step."""
        if not self.redo:
            return None
        entry = self.redo[-1]
        if target is None:
            target = self._target(entry, current)
        self.redo.pop()
        self.undo.append({"d": _delta_ops(target, current),
                          "h": _hash_dict(current)})
        del self.undo[:-self.cap]
        self._convert_top(self.redo, target)
        self.last_hash = entry.get("h") or _hash_dict(target)
        self._save()
        return target

    def clear(self) -> None:
        self.undo, self.redo, self.last_hash = [], [], None
        self._hash_cache.clear()       # تحرير ذاكرة فقط؛ البصمة نقية
        if os.path.isfile(self.path):
            os.remove(self.path)


# --------------------------------------- مقتطف واجهة: سحب بين المسارات
# يُلصق في HTML القائم (انظر دمج.txt لمواضع دقيقة): يستبدل attachDrag
# بنسخة تكشف المسار تحت المؤشر أثناء السحب العمودي وترسل move_track،
# ويضيف أزرار split/إضافة كليب/تحرير نص كابشن تعمل على SEL القائم.
# يعتمد فقط على globals القائمة: $, TL, SEL, editOp, seek, show.
HTML_JS_SNIPPET = r"""
<!-- ===== تحرير متقدم (وحدة أ): أزرار split/إضافة/كابشن =====
     تُلصق داخل شريط التحرير بجانب bDelete/bUndo في HTML القائم -->
<button id="bSplit" class="alt">قصّ عند المؤشر (split)</button>
<button id="bCapText" class="alt">تحرير نص الكابشن</button>
<input id="addClipPath" placeholder="مسار ملف كليب للإضافة" style="width:200px">
<button id="bAddClip" class="alt">إضافة كليب من ملف</button>
<script>
/* ===== تحرير متقدم (وحدة أ) — يُلصق قبل load().catch الأخيرة =====
   1) في load() القائمة: lane.dataset.trackId=tr.id عند إنشاء lane.
   2) استبدل attachDrag(el,c,lane,dur) بـattachDragX(el,c,lane,dur). */
function laneAtPoint(x,y){const el=document.elementFromPoint(x,y);
 const lane=el&&el.closest?el.closest('.lane'):null;
 return lane?lane.dataset.trackId:null}
function attachDragX(el,c,lane,dur){el.addEventListener('pointerdown',e=>{
 SEL=c;document.querySelectorAll('.clip.sel').forEach(x=>x.classList.remove('sel'));
 el.classList.add('sel');
 $('selInfo').textContent='المحدد: '+c.id+' · '+c.start+'–'+c.end+'ث';
 const mode=e.target.classList.contains('hstart')?'trim-start'
  :e.target.classList.contains('hend')?'trim-end':'move';
 const x0=e.clientX,w=lane.getBoundingClientRect().width;
 let moved=false,dt=0,hoverTrack=c.track_id;
 try{el.setPointerCapture(e.pointerId)}catch(_){}
 const mv=ev=>{const dx=ev.clientX-x0;if(Math.abs(dx)>3)moved=true;
  dt=Math.round((-dx/w*dur)*20)/20;   // RTL ولقط 0.05ث كما القائم
  if(mode==='move'){el.style.right=Math.max(0,(c.start+dt)/dur*100)+'%';
   hoverTrack=laneAtPoint(ev.clientX,ev.clientY)||hoverTrack;
   document.querySelectorAll('.lane').forEach(l=>
    l.style.outline=(l.dataset.trackId===hoverTrack
     &&hoverTrack!==c.track_id)?'2px dashed __DT:colors.ui_accent__':'')}
  else if(mode==='trim-start'){const ns=Math.max(0,c.start+dt);
   el.style.right=(ns/dur*100)+'%';
   el.style.width=(Math.max(.1,c.duration-(ns-c.start))/dur*100)+'%'}
  else el.style.width=(Math.max(.1,c.duration+dt)/dur*100)+'%'};
 const up=()=>{el.removeEventListener('pointermove',mv);
  el.removeEventListener('pointerup',up);
  document.querySelectorAll('.lane').forEach(l=>l.style.outline='');
  if(!moved){seek(c.start);show(c);return}
  const start=Math.max(0,Math.round((c.start+dt)*1000)/1000);
  if(mode==='move'&&hoverTrack&&hoverTrack!==c.track_id)
   editOp({op:'move_track',clip_id:c.id,track_id:hoverTrack,start:start},
    'نُقل '+c.id+' إلى مسار '+hoverTrack);
  else if(mode==='move')editOp({op:'move',clip_id:c.id,start:start},
   'نُقل '+c.id);
  else editOp({op:'trim',clip_id:c.id,
   edge:mode==='trim-start'?'start':'end',delta:dt},'قُصّ '+c.id)};
 el.addEventListener('pointermove',mv);el.addEventListener('pointerup',up);
 e.stopPropagation()})}
$('bSplit').onclick=()=>{if(!SEL)return show('اختر كليبًا أولًا');
 const at=Math.round(($('vid').currentTime||0)*1000)/1000;
 editOp({op:'split',clip_id:SEL.id,at:at},
  'قُصّ '+SEL.id+' عند '+at+'ث')};
$('bCapText').onclick=()=>{if(!SEL)return show('اختر كليب كابشن أولًا');
 const t=prompt('نص الكابشن (**كلمة** للإبراز):',SEL.text||'');
 if(t===null)return;
 editOp({op:'caption_text',clip_id:SEL.id,text:t},
  'حُرّر نص '+SEL.id)};
$('bAddClip').onclick=()=>{const p=$('addClipPath').value.trim();
 if(!p)return show('اكتب مسار ملف الكليب أولًا');
 editOp({op:'add_clip',source:p,
  track_id:SEL?SEL.track_id:null},'أُضيف كليب من '+p)};
</script>
"""

# Q2: لون outline السحب بين المسارات من design-tokens.json الواحد
HTML_JS_SNIPPET = _design_q2.fill_placeholders(HTML_JS_SNIPPET, TOKENS)
