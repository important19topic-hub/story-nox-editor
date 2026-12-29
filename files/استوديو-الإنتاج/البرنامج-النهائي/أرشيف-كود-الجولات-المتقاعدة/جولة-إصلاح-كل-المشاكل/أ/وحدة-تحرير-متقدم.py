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
- PersistentHistory بنفس شكل لقطات undo القائمة (dict كامل للمشروع
  قبل كل تحرير ناجح) حتى تحلّ محل قائمتي _Entry.undo/redo دون تغيير
  منطق UiState.edit إلا في نقاط الحفظ/التحميل (انظر دمج.txt).

لا متصفح، لا ثري دي، لا نشر، لا مدفوع. ffprobe محلي مجاني فقط.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import shutil
import subprocess
import time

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
                       image_duration=3.0) -> dict:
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
    raw = json.dumps(d, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class PersistentHistory:
    """لقطات undo/redo على القرص بجانب ملف المشروع: <مشروع>.history.json.

    نفس دلالات القائم حرفيًا: push(before) بعد كل تحرير ناجح يمسح
    redo، وundo(current) يرجع اللقطة السابقة ويدفع الحالية إلى redo،
    والعكس. الفرق الوحيد: كل تغيير يُحفظ ذرّيًا (.tmp + os.replace)
    فورًا، فيبقى التراجع بعد إغلاق البرنامج وإعادة فتحه.
    بصمة آخر حالة محفوظة (sha256 لdict المشروع) تُخزَّن مع كل عملية
    حتى يكشف الدمجُ تعديلًا خارجيًا على ملف المشروع بين الجلستين
    (matches(current_dict)) بدل تراجع صامت فوق حالة لا يعرفها.
    ملف تاريخ تالف لا يُبتلع: يُنقل إلى .history.json.bad-<وقت>
    ويبدأ تاريخ فارغ مع تحذير في self.warning.
    """

    def __init__(self, project_path: str, cap: int = UNDO_CAP):
        self.project_path = os.path.abspath(project_path)
        self.path = self.project_path + ".history.json"
        self.cap = max(1, int(cap))
        self.undo: list = []
        self.redo: list = []
        self.last_hash: str | None = None
        self.warning: str | None = None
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
            self.undo = data["undo"][-self.cap:]
            self.redo = data["redo"][-self.cap:]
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
        data = {"schema": HISTORY_SCHEMA, "project": self.project_path,
                "undo": self.undo, "redo": self.redo,
                "last_hash": self.last_hash, "cap": self.cap}
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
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

    def push(self, before: dict, after: dict | None = None) -> None:
        """بعد تحرير ناجح: ادفع لقطة ما قبل، امسح redo، احفظ فورًا."""
        self.undo.append(copy.deepcopy(before))
        del self.undo[:-self.cap]
        self.redo.clear()
        if after is not None:
            self.last_hash = _hash_dict(after)
        self._save()

    def undo_step(self, current: dict) -> dict | None:
        """ارجع لقطة ما قبل آخر تحرير (أو None) وادفع الحالية إلى redo."""
        if not self.undo:
            return None
        target = self.undo.pop()
        self.redo.append(copy.deepcopy(current))
        del self.redo[:-self.cap]
        self.last_hash = _hash_dict(target)
        self._save()
        return copy.deepcopy(target)

    def redo_step(self, current: dict) -> dict | None:
        if not self.redo:
            return None
        target = self.redo.pop()
        self.undo.append(copy.deepcopy(current))
        del self.undo[:-self.cap]
        self.last_hash = _hash_dict(target)
        self._save()
        return copy.deepcopy(target)

    def clear(self) -> None:
        self.undo, self.redo, self.last_hash = [], [], None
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
     &&hoverTrack!==c.track_id)?'2px dashed #ffd43b':'')}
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
