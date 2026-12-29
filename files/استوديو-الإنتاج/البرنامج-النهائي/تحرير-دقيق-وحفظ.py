#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تحرير دقيق وحفظ تلقائي واسترداد — وحدة قابلة للدمج في برنامج.py
================================================================
تسدّ فجوات موثقة في البرنامج النهائي القائم (قراءة فقط، لا تعديل له):
التحرير القائم move/trim/reorder/delete + split/add_clip/caption_text/
move_track، واختصار لوحة واحد (Ctrl+Z)، وحفظ ذرّي + .bak واحد عند كل
تحرير — بلا ripple/roll/slip/slide، وبلا حفظ تلقائي دوري ولا استرداد
بعد انهيار إلا نسخة .bak الوحيدة.

  1. ripple_trim  قصّ يزيح كل ما بعد نقطة القص (مسار واحد أو كل المسارات).
  2. roll_trim    تحريك نقطة القطع بين كليبين متلاصقين؛ المدة الكلية ثابتة.
  3. slip_trim    إزاحة نافذة المصدر داخل الكليب؛ التايملاين ثابت حرفيًا.
  4. slide_trim   إزاحة الكليب؛ الجاران يمتصّان الفرق؛ محتوى الكليب ثابت.
  5. KEYMAP + patch_html(html)  خريطة اختصارات + حقن JS يُلصق لاحقًا
     في HTML القائمة (idempotent، بنفس نمط patch_html/patch_ui_html).
  6. AutosaveManager  حفظ تلقائي دوري (خيط أو maybe_save متزامن) بنسخ
     ذرّية متعددة + manifest ببصمة sha256 + كشف تلف + استرداد أحدث
     نسخة سليمة مع حفظ النسخة التالفة جانبًا (لا حذف صامت أبدًا).

عقد الدمج (نفس عقد وحدة-تحرير-متقدم.py القائم):
- duck-typing على UnifiedProject/Track/Clip القائمة: لا استيراد للمخطط
  في مسار التشغيل، ولا معرفة بـUiState، ولا تعديل أي ملف قائم.
- apply_fine_edit_op(project, body) يرجع detail dict أو يرفع ValueError،
  فيمرّ بعدها على UiState._commit القائم (validate + حفظ ذرّي + .bak +
  تاريخ دائم) كما هو. أسماء العمليات: ripple / roll / slip / slide.
- كل عملية معاملية (transactional): لقطة حالة قبل، وعند أي خطأ أو
  خطأ تحقق جديد أو تداخل جديد تُستعاد الحالة حرفيًا قبل الرفع.
- delta يُلجم (clamp) إلى الحد الممكن بدل الرفض، ويُبلَّغ requested
  مقابل applied مع أسباب اللجم — سلوك برامج المونتاج الاحترافية.
  اللجم الكامل إلى صفر = no-op مُبلَّغ (applied_delta=0) لا خطأ.
- الدقة 6 خانات عشرية (لا 3 كالقائم) حتى لا ينكسر لقط الفريم
  (1/24 = 0.041667). timeline_view القائمة تعرض 3 خانات كما هي.

دلالات الحواف (delta بالثواني، موجب = لاحقًا زمنيًا):
- ripple edge=end:   مدة الكليب += delta، وكل كليب يبدأ عند نهاية
  الكليب الأصلية أو بعدها يزاح += delta. بداية الكليب ثابتة.
- ripple edge=start: نقطة بداية الكليب على التايملاين ثابتة (نقطة
  القطع مع السابق محفوظة)، source_in += delta، المدة -= delta،
  وما بعد نهاية الكليب الأصلية يزاح -= delta. delta موجب = قصّ رأس.
- roll edge=end:     نقطة القطع بين الكليب والتالي المتلاصق تتحرك
  delta: مدة الكليب += delta، بداية التالي وsource_in له += delta،
  مدته -= delta. edge=start مرآة مع السابق. يشترط التلاصق.
- slip:              source_in/source_out += delta فقط.
- slide:             بداية الكليب += delta؛ السابق المتلاصق مدته
  += delta؛ التالي المتلاصق بدايته وsource_in += delta ومدته -= delta.
  بلا سابق: تظهر/تختفي فجوة في أول المسار. بلا تالٍ: المدة الكلية
  تتغير بـdelta (مُبلَّغ). يشترط تلاصق الجار الموجود.

حدود صريحة (انظر أيضًا INTEGRATION في آخر الملف):
- طول مصدر الوسائط غير معروف للنموذج القائم (لا حقل source_duration
  في Clip): تمديد source_out بعد نهاية الملف الحقيقية لا يُكشف إلا إن
  مرّر الدمج source_duration/source_durations (من ffprobe مثلًا).
  النتيجة تبلّغ source_limit_known صراحة بدل ادعاء الحماية.
- ripple/roll/slide ترفض مسارًا فيه تداخلات قائمة (slip مسموح لأنه
  لا يحرّك التايملاين) — إصلاح التداخل قرار تحريري لا تخمين آلي.
- كليب بلا duration وبلا source_out (مدة غير محسومة) مرفوض في الكل.
- slip مرفوض لكليب text/image (لا نافذة مصدر ذات معنى)، وقصّ رأس/ذيل
  النص والصورة لا يحرّك source_in (خلاف trim القائم الذي يحرّكه للكل
  فيمنع تمديد رأس كابشن source_in=0 — فرق مقصود وموثق هنا).

لا متصفح، لا ثري دي، لا نشر، لا مدفوع. مكتبة قياسية فقط.
الاختبار:  python3 تحرير-دقيق-وحفظ.py --self-test
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone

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
STUDIO = os.path.dirname(HERE)

MIN_CLIP = 0.1            # نفس حد برنامج.py: أقصر مدة كليب بعد أي قص
EPS = 1e-6
ADJ_TOL = 0.002           # سماحية تلاصق (2ms) لاعتبار كليبين متجاورين
OPS = ("ripple", "roll", "slip", "slide")
AUTOSAVE_SCHEMA = "story-nox-autosave/1"
_MEDIA_KINDS = ("video", "audio")   # لها نافذة مصدر in/out ذات معنى


def _r6(v) -> float:
    return round(float(v), 6)


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


# ------------------------------------------------------------ نموذج مساعد
def _find(project, clip_id):
    found = project.timeline.find_clip(str(clip_id or ""))
    if not found:
        raise ValueError(f"كليب غير موجود: {clip_id!r}")
    return found                       # (track, clip)


def _length(clip) -> float:
    """مدة محسومة أو رفض صريح — لا تخمين لنهاية مصدر مجهولة."""
    if getattr(clip, "duration", None) is not None:
        return float(clip.duration)
    if getattr(clip, "source_out", None) is not None:
        return float(clip.source_out) - float(clip.source_in or 0)
    raise ValueError(f"كليب {clip.id}: بلا duration ولا source_out "
                     "— المدة غير محسومة، التحرير الدقيق مرفوض")


def _end(clip) -> float:
    return float(clip.timeline_start) + _length(clip)


def _snap_clip(clip) -> dict:
    try:
        length = _r6(_length(clip))
    except ValueError:
        length = None
    return {"id": clip.id, "kind": getattr(clip, "kind", None),
            "start": _r6(clip.timeline_start),
            "end": _r6(float(clip.timeline_start) + length)
            if length is not None else None,
            "duration": length,
            "source_in": _r6(clip.source_in or 0),
            "source_out": _r6(clip.source_out)
            if getattr(clip, "source_out", None) is not None else None}


def _timeline_duration(project):
    ends = []
    for tr in project.timeline.tracks:
        for c in tr.clips:
            try:
                ends.append(_end(c))
            except ValueError:
                return None
    return _r6(max(ends)) if ends else 0.0


def _track_overlaps(track) -> list:
    """تداخلات المسار (أ، ب، ثوانٍ) — نفس دلالة Track.overlaps القائمة
    لكن دون افتراض وجودها (duck-typing كامل)."""
    out, cs = [], sorted(track.clips,
                         key=lambda c: (float(c.timeline_start), c.id))
    for a, b in zip(cs, cs[1:]):
        try:
            ov = _end(a) - float(b.timeline_start)
        except ValueError:
            continue
        if ov > 1e-9:
            out.append((a.id, b.id, round(ov, 6)))
    return out


def timeline_integrity(project) -> dict:
    """فحص سلامة بنيوي مستقل عن validate() القائمة (يكملها لا يكررها):
    تداخلات، بدايات سالبة، مدد دون الحد أو غير محسومة، معرّفات مكررة،
    source_out قبل source_in. يرجع قياسات رقمية لا حكمًا ثنائيًا فقط."""
    problems, overlaps = [], {}
    seen, dup = set(), []
    clip_count = 0
    for tr in project.timeline.tracks:
        ov = _track_overlaps(tr)
        if ov:
            overlaps[tr.id] = [{"a": a, "b": b, "seconds": s}
                               for a, b, s in ov]
        for c in tr.clips:
            clip_count += 1
            if c.id in seen:
                dup.append(c.id)
            seen.add(c.id)
            if not _num(c.timeline_start) or float(c.timeline_start) < 0:
                problems.append(f"{c.id}: timeline_start غير صالح "
                                f"{c.timeline_start!r}")
            if not _num(c.source_in or 0) or float(c.source_in or 0) < 0:
                problems.append(f"{c.id}: source_in سالب {c.source_in!r}")
            if getattr(c, "source_out", None) is not None and \
                    float(c.source_out) <= float(c.source_in or 0):
                problems.append(f"{c.id}: source_out ≤ source_in")
            try:
                length = _length(c)
            except ValueError:
                problems.append(f"{c.id}: مدة غير محسومة")
                continue
            if length < MIN_CLIP - EPS:
                problems.append(f"{c.id}: مدة {length:.3f} دون الحد "
                                f"{MIN_CLIP}")
    validation = []
    if hasattr(project, "validate"):
        try:
            validation = list(project.validate())
        except Exception as exc:            # validate نفسها لا تُسقط الفحص
            validation = [f"validate() رفعت: {exc}"]
    return {"ok": not problems and not overlaps and not dup
            and not validation,
            "clip_count": clip_count,
            "track_count": len(project.timeline.tracks),
            "timeline_duration": _timeline_duration(project),
            "overlaps": overlaps,
            "overlap_pairs": sum(len(v) for v in overlaps.values()),
            "duplicate_ids": dup,
            "problems": problems,
            "validation_errors": validation}


def _state_snapshot(project) -> list:
    """لقطة حقول كل الكليبات للاستعادة الحرفية عند فشل معاملة."""
    snap = []
    for tr in project.timeline.tracks:
        for c in tr.clips:
            snap.append((c, float(c.timeline_start),
                         float(c.source_in or 0),
                         getattr(c, "source_out", None),
                         getattr(c, "duration", None)))
    return snap


def _restore_state(snap) -> None:
    for c, start, s_in, s_out, dur in snap:
        c.timeline_start, c.source_in = start, s_in
        c.source_out, c.duration = s_out, dur


def _source_limit(clip, source_duration, source_durations):
    """حد نهاية المصدر إن عُرف: صريح بالمعامل، أو بقاموس، أو بحقل
    source_duration على الكليب إن أضافه الدمج مستقبلًا. None = مجهول."""
    if _num(source_duration):
        return float(source_duration)
    if isinstance(source_durations, dict) \
            and _num(source_durations.get(clip.id)):
        return float(source_durations[clip.id])
    v = getattr(clip, "source_duration", None)
    return float(v) if _num(v) and float(v) > 0 else None


def _check_delta(delta, snap_to_frame, project) -> float:
    if not _num(delta):
        raise ValueError("delta يجب أن يكون رقميًا بالثواني")
    delta = float(delta)
    if snap_to_frame:
        fps = getattr(project.timeline, "fps", None)
        if not _num(fps) or float(fps) <= 0:
            raise ValueError("snap_to_frame يحتاج timeline.fps صالحًا")
        frame = 1.0 / float(fps)
        delta = round(delta / frame) * frame
    return _r6(delta)


def _require_clean_track(track, op: str) -> None:
    ov = _track_overlaps(track)
    if ov:
        raise ValueError(
            f"{op} مرفوض: مسار {track.id} فيه تداخلات قائمة "
            f"{[(a, b, s) for a, b, s in ov]} — أصلحها أولًا "
            "(slip وحده مسموح لأنه لا يحرّك التايملاين)")


def _neighbors(track, clip):
    """السابق والتالي بترتيب البداية داخل المسار نفسه."""
    cs = sorted(track.clips, key=lambda c: (float(c.timeline_start), c.id))
    i = cs.index(clip)
    return (cs[i - 1] if i > 0 else None,
            cs[i + 1] if i + 1 < len(cs) else None)


def _require_adjacent(a, b, op: str) -> float:
    gap = float(b.timeline_start) - _end(a)
    if abs(gap) > ADJ_TOL:
        raise ValueError(
            f"{op} مرفوض: {a.id} و{b.id} غير متلاصقين "
            f"(فجوة {gap:.3f}ث) — استخدم move/ripple بدلًا منه")
    return gap


# ------------------------------------------- تعديلات أولية على كليب واحد
def _extend_end(clip, delta: float) -> None:
    """إطالة/تقصير من الذيل: duration وsource_out (إن وُجدا) معًا بنفس
    المقدار فيُحفظ فرقهما الأصلي إن اختلفا. النص/الصورة: duration فقط."""
    if getattr(clip, "duration", None) is not None:
        clip.duration = _r6(float(clip.duration) + delta)
    if getattr(clip, "kind", None) in _MEDIA_KINDS and \
            getattr(clip, "source_out", None) is not None:
        clip.source_out = _r6(float(clip.source_out) + delta)


def _trim_head(clip, delta: float) -> None:
    """قصّ/تمديد الرأس مع تثبيت نهاية التايملاين أو بدايته حسب المستدعي:
    هنا فقط source_in/duration؛ تحريك timeline_start قرار المستدعي.
    delta موجب = رأس لاحق في المصدر ومدة أقصر."""
    if getattr(clip, "kind", None) in _MEDIA_KINDS:
        clip.source_in = _r6(float(clip.source_in or 0) + delta)
    if getattr(clip, "duration", None) is not None:
        clip.duration = _r6(float(clip.duration) - delta)
    # duration=None: المدة مشتقة من source_out-source_in فتتعدل وحدها


class _Txn:
    """معاملة تحرير: قياسات قبل، وتنفيذ، وفحص بعد، واستعادة عند الفشل."""

    def __init__(self, project, op, clip, track):
        self.project, self.op = project, op
        self.clip, self.track = clip, track
        self.snap = _state_snapshot(project)
        self.before_clip = _snap_clip(clip)
        self.before_duration = _timeline_duration(project)
        self.before_integrity = timeline_integrity(project)
        self.before_errors = set(self.before_integrity["validation_errors"])
        self.shifted: list = []
        self.neighbors_before: dict = {}

    def note_neighbor(self, clip) -> None:
        if clip is not None and clip.id not in self.neighbors_before:
            self.neighbors_before[clip.id] = _snap_clip(clip)

    def shift(self, clip, delta: float) -> None:
        if abs(delta) <= EPS:
            return
        frm = _r6(clip.timeline_start)
        clip.timeline_start = _r6(float(clip.timeline_start) + delta)
        self.shifted.append({"id": clip.id, "from": frm,
                             "to": _r6(clip.timeline_start)})

    def finish(self, requested, applied, clamp_reasons,
               source_limit_known, extra=None) -> dict:
        after_integrity = timeline_integrity(self.project)
        new_errors = set(after_integrity["validation_errors"]) \
            - self.before_errors
        new_problems = set(after_integrity["problems"]) \
            - set(self.before_integrity["problems"])
        if after_integrity["overlap_pairs"] > \
                self.before_integrity["overlap_pairs"] or new_errors \
                or new_problems:
            _restore_state(self.snap)
            raise ValueError(
                f"{self.op} مرفوض واستُعيدت الحالة: "
                f"تداخلات {self.before_integrity['overlap_pairs']}←"
                f"{after_integrity['overlap_pairs']}، "
                f"أخطاء جديدة {sorted(new_errors | new_problems)}")
        neighbors_after = {}
        for cid in self.neighbors_before:
            found = self.project.timeline.find_clip(cid)
            if found:
                neighbors_after[cid] = _snap_clip(found[1])
        detail = {
            "op": self.op, "clip_id": self.clip.id,
            "track_id": self.track.id,
            "requested_delta": _r6(requested),
            "applied_delta": _r6(applied),
            "clamped": abs(float(applied) - float(requested)) > EPS,
            "clamp_reasons": clamp_reasons,
            "noop": abs(float(applied)) <= EPS,
            "source_limit_known": bool(source_limit_known),
            "before": self.before_clip,
            "after": _snap_clip(self.clip),
            "neighbors_before": self.neighbors_before,
            "neighbors_after": neighbors_after,
            "shifted_clips": self.shifted,
            "shifted_count": len(self.shifted),
            "timeline_duration_before": self.before_duration,
            "timeline_duration_after": _timeline_duration(self.project),
            "overlaps_before": self.before_integrity["overlap_pairs"],
            "overlaps_after": after_integrity["overlap_pairs"],
            "validation_errors_before": len(self.before_errors),
            "validation_errors_after":
                len(after_integrity["validation_errors"]),
        }
        if extra:
            detail.update(extra)
        return detail

    def rollback(self) -> None:
        _restore_state(self.snap)


# ------------------------------------------------------------- العمليات
def ripple_trim(project, clip_id, edge="end", delta=0.0, *,
                all_tracks=False, snap_to_frame=False,
                source_duration=None, source_durations=None) -> dict:
    """Ripple: تغيير مدة الكليب وإزاحة كل ما يبدأ عند نهايته الأصلية
    أو بعدها بنفس مقدار تغير المدة — لا فجوة ولا تداخل يُستحدث.
    all_tracks=True يزيح أيضًا كليبات المسارات الأخرى بعد نقطة القص
    (حفظ تزامن كابشن/صوت لاحق)؛ الكليبات الممتدة عبر نقطة القص على
    مسارات أخرى لا تُقصّ ولا تزاح (حدّ موثق)."""
    if edge not in ("start", "end"):
        raise ValueError("ripple يحتاج edge=start أو end")
    track, clip = _find(project, clip_id)
    requested = _check_delta(delta, snap_to_frame, project)
    _require_clean_track(track, "ripple")
    length = _length(clip)
    limit = _source_limit(clip, source_duration, source_durations)
    media = getattr(clip, "kind", None) in _MEDIA_KINDS
    reasons = []
    # تغير المدة = applied عند الذيل، و-applied عند الرأس
    if edge == "end":
        lo = MIN_CLIP - length
        hi = math.inf
        if media and limit is not None:
            out = float(clip.source_out) if clip.source_out is not None \
                else float(clip.source_in or 0) + length
            hi = limit - out
        applied = min(max(requested, lo), hi)
        if applied > requested + EPS:
            reasons.append("حد أدنى لمدة الكليب")
        if applied < requested - EPS:
            reasons.append("نهاية مصدر الوسائط")
        dur_change = applied
    else:
        lo, hi = -math.inf, length - MIN_CLIP
        if media:
            lo = -float(clip.source_in or 0)   # لا رأس قبل بداية المصدر
        applied = min(max(requested, lo), hi)
        if applied > requested + EPS:
            reasons.append("بداية مصدر الوسائط (source_in=0)")
        if applied < requested - EPS:
            reasons.append("حد أدنى لمدة الكليب")
        dur_change = -applied
    applied, dur_change = _r6(applied), _r6(dur_change)
    txn = _Txn(project, "ripple", clip, track)
    try:
        orig_end = _end(clip)
        if edge == "end":
            _extend_end(clip, applied)
        else:
            _trim_head(clip, applied)   # بداية التايملاين ثابتة عمدًا
        tracks = project.timeline.tracks if all_tracks else [track]
        for tr in tracks:
            for c in sorted(tr.clips,
                            key=lambda x: (float(x.timeline_start), x.id)):
                if c is clip:
                    continue
                if float(c.timeline_start) >= orig_end - ADJ_TOL:
                    txn.shift(c, dur_change)
        return txn.finish(requested, applied, reasons, limit is not None,
                          {"edge": edge, "all_tracks": bool(all_tracks),
                           "duration_change": dur_change})
    except Exception:
        txn.rollback()
        raise


def roll_trim(project, clip_id, edge="end", delta=0.0, *,
              snap_to_frame=False, source_duration=None,
              source_durations=None) -> dict:
    """Roll: تحريك نقطة القطع بين كليبين متلاصقين delta؛ أحدهما يطول
    والآخر يقصر بنفس المقدار، وبدايات الباقي والمدة الكلية ثابتة."""
    if edge not in ("start", "end"):
        raise ValueError("roll يحتاج edge=start أو end")
    track, clip = _find(project, clip_id)
    requested = _check_delta(delta, snap_to_frame, project)
    _require_clean_track(track, "roll")
    prev_c, next_c = _neighbors(track, clip)
    # a = الأيسر زمنيًا، b = الأيمن؛ delta يحرك نقطة القطع بينهما
    a, b = (clip, next_c) if edge == "end" else (prev_c, clip)
    if a is None or b is None:
        raise ValueError(f"roll مرفوض: لا جار {'تالٍ' if edge == 'end' else 'سابق'} "
                         f"للكليب {clip.id} على مساره")
    _require_adjacent(a, b, "roll")
    len_a, len_b = _length(a), _length(b)
    limit_a = _source_limit(a, source_duration if a is clip else None,
                            source_durations)
    reasons = []
    lo = MIN_CLIP - len_a                    # a لا يقصر دون الحد
    hi = len_b - MIN_CLIP                    # b لا يقصر دون الحد
    if getattr(b, "kind", None) in _MEDIA_KINDS:
        lo = max(lo, -float(b.source_in or 0))   # رأس b لا قبل مصدره
    if getattr(a, "kind", None) in _MEDIA_KINDS and limit_a is not None:
        out_a = float(a.source_out) if a.source_out is not None \
            else float(a.source_in or 0) + len_a
        hi = min(hi, limit_a - out_a)        # ذيل a لا بعد مصدره
    applied = _r6(min(max(requested, lo), hi))
    if applied > requested + EPS:
        reasons.append("حد أدنى لمدة الكليب الأيسر أو بداية مصدر الأيمن")
    if applied < requested - EPS:
        reasons.append("حد أدنى لمدة الكليب الأيمن أو نهاية مصدر الأيسر")
    txn = _Txn(project, "roll", clip, track)
    txn.note_neighbor(b if a is clip else a)
    try:
        _extend_end(a, applied)
        b.timeline_start = _r6(float(b.timeline_start) + applied)
        _trim_head(b, applied)
        return txn.finish(requested, applied, reasons,
                          limit_a is not None,
                          {"edge": edge, "edit_point_before":
                           _r6(_end(a) - applied),
                           "edit_point_after": _r6(_end(a))})
    except Exception:
        txn.rollback()
        raise


def slip_trim(project, clip_id, delta=0.0, *,
              snap_to_frame=False, source_duration=None,
              source_durations=None) -> dict:
    """Slip: إزاحة نافذة المصدر داخل الكليب؛ الموضع والمدة على
    التايملاين لا يتغيران إطلاقًا (يُثبت في القياسات قبل/بعد)."""
    track, clip = _find(project, clip_id)
    requested = _check_delta(delta, snap_to_frame, project)
    if getattr(clip, "kind", None) not in _MEDIA_KINDS:
        raise ValueError(f"slip مرفوض: كليب {clip.id} نوعه "
                         f"{getattr(clip, 'kind', None)!r} بلا نافذة مصدر "
                         "(فيديو/صوت فقط)")
    length = _length(clip)
    limit = _source_limit(clip, source_duration, source_durations)
    reasons = []
    lo = -float(clip.source_in or 0)
    hi = math.inf
    if limit is not None:
        out = float(clip.source_out) if clip.source_out is not None \
            else float(clip.source_in or 0) + length
        hi = limit - out
    applied = _r6(min(max(requested, lo), hi))
    if applied > requested + EPS:
        reasons.append("بداية مصدر الوسائط (source_in=0)")
    if applied < requested - EPS:
        reasons.append("نهاية مصدر الوسائط")
    txn = _Txn(project, "slip", clip, track)
    try:
        clip.source_in = _r6(float(clip.source_in or 0) + applied)
        if getattr(clip, "source_out", None) is not None:
            clip.source_out = _r6(float(clip.source_out) + applied)
        return txn.finish(requested, applied, reasons, limit is not None)
    except Exception:
        txn.rollback()
        raise


def slide_trim(project, clip_id, delta=0.0, *,
               snap_to_frame=False, source_duration=None,
               source_durations=None) -> dict:
    """Slide: إزاحة الكليب delta بمحتواه ثابتًا؛ السابق المتلاصق يطول/
    يقصر من ذيله، والتالي المتلاصق يزاح ويُقصّ رأسه/يمتد. بلا جارين
    معًا مرفوض (ذلك move عادي موجود قائمًا)."""
    track, clip = _find(project, clip_id)
    requested = _check_delta(delta, snap_to_frame, project)
    _require_clean_track(track, "slide")
    _length(clip)
    prev_c, next_c = _neighbors(track, clip)
    if prev_c is None and next_c is None:
        raise ValueError(f"slide مرفوض: {clip.id} وحيد على مساره "
                         "— استخدم move القائم")
    if prev_c is not None:
        _require_adjacent(prev_c, clip, "slide")
    if next_c is not None:
        _require_adjacent(clip, next_c, "slide")
    reasons = []
    lo, hi = -math.inf, math.inf
    limit_prev = None
    if prev_c is not None:
        lo = max(lo, MIN_CLIP - _length(prev_c))
        limit_prev = _source_limit(prev_c, None, source_durations)
        if getattr(prev_c, "kind", None) in _MEDIA_KINDS \
                and limit_prev is not None:
            out_p = float(prev_c.source_out) \
                if prev_c.source_out is not None \
                else float(prev_c.source_in or 0) + _length(prev_c)
            hi = min(hi, limit_prev - out_p)
    else:
        lo = max(lo, -float(clip.timeline_start))
    if next_c is not None:
        hi = min(hi, _length(next_c) - MIN_CLIP)
        if getattr(next_c, "kind", None) in _MEDIA_KINDS:
            lo = max(lo, -float(next_c.source_in or 0))
    applied = _r6(min(max(requested, lo), hi))
    if applied > requested + EPS:
        reasons.append("حد أدنى لمدة السابق أو بداية مصدر التالي "
                       "أو بداية التايملاين")
    if applied < requested - EPS:
        reasons.append("حد أدنى لمدة التالي أو نهاية مصدر السابق")
    txn = _Txn(project, "slide", clip, track)
    txn.note_neighbor(prev_c)
    txn.note_neighbor(next_c)
    try:
        if prev_c is not None:
            _extend_end(prev_c, applied)
        clip.timeline_start = _r6(float(clip.timeline_start) + applied)
        if next_c is not None:
            next_c.timeline_start = _r6(float(next_c.timeline_start)
                                        + applied)
            _trim_head(next_c, applied)
        return txn.finish(requested, applied, reasons,
                          limit_prev is not None,
                          {"has_prev": prev_c is not None,
                           "has_next": next_c is not None})
    except Exception:
        txn.rollback()
        raise


def apply_fine_edit_op(project, body: dict) -> dict:
    """نقطة الدمج الواحدة: نفس عقد UiState._apply (detail أو ValueError).
    body: {op: ripple|roll|slip|slide, clip_id, delta,
           edge?: start|end, all_tracks?: bool, snap_to_frame?: bool,
           source_duration?: float, source_durations?: {id: float}}
    بعد نجاحها يمرّ الناتج على UiState._commit القائم دون تغيير؛
    إن كان detail['noop'] فالأفضل للدمج تخطي الحفظ ودفع التاريخ."""
    if not isinstance(body, dict):
        raise ValueError("جسم التحرير يجب أن يكون كائن JSON")
    op = str(body.get("op") or "")
    common = {"snap_to_frame": bool(body.get("snap_to_frame")),
              "source_duration": body.get("source_duration"),
              "source_durations": body.get("source_durations")}
    if op == "ripple":
        return ripple_trim(project, body.get("clip_id"),
                           edge=str(body.get("edge") or "end"),
                           delta=body.get("delta"),
                           all_tracks=bool(body.get("all_tracks")),
                           **common)
    if op == "roll":
        return roll_trim(project, body.get("clip_id"),
                         edge=str(body.get("edge") or "end"),
                         delta=body.get("delta"), **common)
    if op == "slip":
        return slip_trim(project, body.get("clip_id"),
                         delta=body.get("delta"), **common)
    if op == "slide":
        return slide_trim(project, body.get("clip_id"),
                          delta=body.get("delta"), **common)
    raise ValueError(f"عملية تحرير دقيق غير معروفة: {op!r} "
                     f"(المعروفة: {'/'.join(OPS)})")


# ------------------------------------------------------- اختصارات لوحة
# المفاتيح بـe.code (موضع المفتاح لا حرفه) فتعمل على لوحة عربية أيضًا.
# مبدأ الاتجاه: الواجهة RTL والزمن يتقدم لليسار بصريًا (كما سحب
# الكليبات القائم)، فاليسار = لاحقًا زمنيًا في الأسهم والفاصلة/النقطة.
KEYMAP = [
    {"action": "play_pause", "keys": ["Space", "KeyK"],
     "label": "مسافة / K", "desc": "تشغيل/إيقاف المعاينة"},
    {"action": "shuttle_back", "keys": ["KeyJ"],
     "label": "J", "desc": "رجوع سريع (قفزة ‎-2ث؛ المتصفح لا يعكس التشغيل)"},
    {"action": "shuttle_forward", "keys": ["KeyL"],
     "label": "L", "desc": "تشغيل سريع متدرج ×1/×2/×4"},
    {"action": "frame_back", "keys": ["ArrowRight"],
     "label": "→", "desc": "فريم للخلف زمنيًا (يمين = أبكر في RTL)"},
    {"action": "frame_forward", "keys": ["ArrowLeft"],
     "label": "←", "desc": "فريم للأمام زمنيًا (يسار = لاحق في RTL)"},
    {"action": "second_back", "keys": ["Shift+ArrowRight"],
     "label": "Shift+→", "desc": "ثانية للخلف"},
    {"action": "second_forward", "keys": ["Shift+ArrowLeft"],
     "label": "Shift+←", "desc": "ثانية للأمام"},
    {"action": "goto_start", "keys": ["Home"],
     "label": "Home", "desc": "المؤشر لأول التايملاين"},
    {"action": "goto_end", "keys": ["End"],
     "label": "End", "desc": "المؤشر لآخر التايملاين"},
    {"action": "prev_clip", "keys": ["ArrowUp"],
     "label": "↑", "desc": "تحديد الكليب السابق على المسار"},
    {"action": "next_clip", "keys": ["ArrowDown"],
     "label": "↓", "desc": "تحديد الكليب التالي على المسار"},
    {"action": "mode_ripple", "keys": ["Digit1"],
     "label": "1", "desc": "وضع ripple (ثم ,/. للتطبيق بفريم)"},
    {"action": "mode_roll", "keys": ["Digit2"],
     "label": "2", "desc": "وضع roll على حافة نهاية المحدد"},
    {"action": "mode_slip", "keys": ["Digit3"],
     "label": "3", "desc": "وضع slip (نافذة المصدر)"},
    {"action": "mode_slide", "keys": ["Digit4"],
     "label": "4", "desc": "وضع slide (الافتراضي)"},
    {"action": "mode_apply_forward", "keys": ["Comma"],
     "label": ",", "desc": "تطبيق الوضع الحالي +فريم (يسار = لاحق)"},
    {"action": "mode_apply_back", "keys": ["Period"],
     "label": ".", "desc": "تطبيق الوضع الحالي ‎-فريم"},
    {"action": "mode_apply_forward_10", "keys": ["Shift+Comma"],
     "label": "Shift+,", "desc": "تطبيق الوضع الحالي +10 فريمات"},
    {"action": "mode_apply_back_10", "keys": ["Shift+Period"],
     "label": "Shift+.", "desc": "تطبيق الوضع الحالي ‎-10 فريمات"},
    {"action": "slip_forward", "keys": ["Alt+Comma"],
     "label": "Alt+,", "desc": "slip +فريم مباشرة بلا تغيير الوضع"},
    {"action": "slip_back", "keys": ["Alt+Period"],
     "label": "Alt+.", "desc": "slip ‎-فريم مباشرة"},
    {"action": "roll_forward", "keys": ["Ctrl+Comma"],
     "label": "Ctrl+,", "desc": "roll حافة النهاية +فريم مباشرة"},
    {"action": "roll_back", "keys": ["Ctrl+Period"],
     "label": "Ctrl+.", "desc": "roll حافة النهاية ‎-فريم مباشرة"},
    {"action": "ripple_head_to_playhead", "keys": ["KeyQ"],
     "label": "Q", "desc": "ripple رأس المحدد حتى المؤشر"},
    {"action": "ripple_tail_to_playhead", "keys": ["KeyW"],
     "label": "W", "desc": "ripple ذيل المحدد حتى المؤشر"},
    {"action": "split_at_playhead", "keys": ["KeyS"],
     "label": "S", "desc": "قصّ المحدد عند المؤشر (split القائم)"},
    {"action": "caption_text", "keys": ["KeyT"],
     "label": "T", "desc": "تحرير نص كابشن المحدد (القائم)"},
    {"action": "delete_selected", "keys": ["Delete", "Backspace"],
     "label": "Delete", "desc": "حذف المحدد (بتأكيد، كالزر القائم)"},
    {"action": "undo", "keys": ["Ctrl+KeyZ"],
     "label": "Ctrl+Z", "desc": "تراجع (معالج قائمًا في الواجهة)",
     "existing": True},
    {"action": "redo", "keys": ["Ctrl+Shift+KeyZ", "Ctrl+KeyY"],
     "label": "Ctrl+Shift+Z / Ctrl+Y",
     "desc": "إعادة (الأول قائم، الثاني تضيفه هذه الوحدة)"},
    {"action": "save_now", "keys": ["Ctrl+KeyS"],
     "label": "Ctrl+S",
     "desc": "حفظ تلقائي فوري عبر POST /api/autosave (عند الدمج)"},
    {"action": "clear_selection", "keys": ["Escape"],
     "label": "Esc", "desc": "إلغاء التحديد وإخفاء المساعدة"},
    {"action": "help_toggle", "keys": ["Shift+Slash"],
     "label": "?", "desc": "إظهار/إخفاء قائمة الاختصارات"},
]


def keymap_conflicts(keymap=None) -> list:
    """تركيبات مفاتيح مكررة بين أفعال مختلفة (يجب أن تكون فارغة)."""
    seen, conflicts = {}, []
    for entry in (keymap if keymap is not None else KEYMAP):
        for combo in entry["keys"]:
            if combo in seen and seen[combo] != entry["action"]:
                conflicts.append({"combo": combo,
                                  "actions": [seen[combo],
                                              entry["action"]]})
            seen[combo] = entry["action"]
    return conflicts


def shortcut_help_text() -> str:
    lines = ["اختصارات التحرير الدقيق (اليسار = لاحق زمنيًا، واجهة RTL):"]
    for e in KEYMAP:
        lines.append(f"  {e['label']:<22} {e['desc']}")
    return "\n".join(lines)


_JS_TEMPLATE = r"""
<script>
/*__FINE_EDIT_KEYS__ اختصارات تحرير دقيق — تحرير-دقيق-وحفظ.py */
(function(){
 if(window.__fineEditKeys)return;window.__fineEditKeys=true;
 const KEYMAP=__KEYMAP_JSON__;
 const byCombo={};KEYMAP.forEach(e=>e.keys.forEach(k=>byCombo[k]=e.action));
 let mode='slide',busy=false,pendingDelta=0,pendingBody=null,rateIdx=0;
 const el=id=>document.getElementById(id);
 const msg=m=>{if(typeof show==='function')show(m);else console.log(m)};
 const frame=()=>((typeof TL!=='undefined'&&TL&&TL.fps)?1/TL.fps:1/24);
 const sel=()=>((typeof SEL!=='undefined')?SEL:null);
 const vid=()=>el('vid');
 const bar=document.createElement('div');
 bar.id='fineModeBar';
 bar.style.cssText='position:fixed;bottom:10px;inset-inline-start:10px;'
  +'background:__DT:ui.card__;color:__DT:ui.text__;border:1px solid __DT:ui.border__;'
  +'border-radius:__DT_PX:radii.ui_button_px__;padding:__DT_PX:spacing.ui_fine_bar_padding_px__;font-size:__DT_PX:fonts.ui_small_px__;z-index:50';
 document.body.appendChild(bar);
 const help=document.createElement('div');
 help.id='fineHelp';help.style.cssText='position:fixed;inset:8% 12%;'
  +'background:__DT:ui.card__;color:__DT:ui.text__;border:1px solid __DT:colors.ui_accent_2__;'
  +'border-radius:__DT_PX:radii.ui_card_large_px__;padding:__DT_PX:spacing.ui_fine_help_padding_px__;overflow:auto;z-index:60;'
  +'display:none;font-size:__DT_PX:fonts.ui_body_px__;line-height:1.9';
 help.innerHTML='<b>اختصارات التحرير الدقيق</b> '
  +'<small>(اليسار = لاحق زمنيًا — واجهة RTL، ? للإغلاق)</small><br>'
  +KEYMAP.map(e=>'<b>'+e.label+'</b> — '+e.desc).join('<br>');
 document.body.appendChild(help);
 function paintBar(){bar.textContent='وضع القص: '+mode
  +' · 1 ripple · 2 roll · 3 slip · 4 slide · ,/. فريم · ? مساعدة'}
 paintBar();
 function setMode(m){mode=m;paintBar();msg('وضع القص: '+m)}
 async function flush(body,label){
  busy=true;
  try{await editOp(body,label)}catch(e){msg('خطأ: '+e.message)}
  busy=false;
  if(pendingBody&&Math.abs(pendingDelta)>1e-9){
   const b=pendingBody;b.delta=Math.round(pendingDelta*1e6)/1e6;
   pendingBody=null;pendingDelta=0;flush(b,label)}}
 function sendFine(op,delta,extra){
  const s=sel();if(!s)return msg('اختر كليبًا أولًا');
  if(typeof editOp!=='function')return msg('editOp غير متاحة في الصفحة');
  const body=Object.assign({op:op,clip_id:s.id,
   delta:Math.round(delta*1e6)/1e6},extra||{});
  if(busy){ /* تراكم دفعات الفريم أثناء طلب جارٍ بدل إسقاطها */
   if(pendingBody&&pendingBody.op===op&&pendingBody.clip_id===s.id)
    pendingDelta+=delta;
   else{pendingBody=body;pendingDelta=delta}
   return}
  flush(body,op+' '+s.id+' '+(delta>=0?'+':'')+body.delta+'ث')}
 function applyMode(frames){
  const d=frames*frame();
  if(mode==='ripple')sendFine('ripple',d,{edge:'end'});
  else if(mode==='roll')sendFine('roll',d,{edge:'end'});
  else if(mode==='slip')sendFine('slip',d,{});
  else sendFine('slide',d,{})}
 function rippleToPlayhead(edge){
  const s=sel(),v=vid();if(!s||!v)return msg('اختر كليبًا أولًا');
  const t=v.currentTime||0;
  if(t<=s.start||t>=s.end)
   return msg('ضع المؤشر داخل المحدد ('+s.start+'–'+s.end+'ث) أولًا');
  sendFine('ripple',edge==='start'?t-s.start:t-s.end,{edge:edge})}
 function stepSelection(dir){
  const s=sel();
  if(!s||typeof TL==='undefined'||!TL)return msg('اختر كليبًا أولًا');
  const tr=TL.tracks.find(t=>t.id===s.track_id);if(!tr)return;
  const i=tr.clips.findIndex(c=>c.id===s.id),j=i+dir;
  if(j<0||j>=tr.clips.length)return msg('عند طرف المسار أصلًا');
  SEL=tr.clips[j];
  document.querySelectorAll('.clip.sel').forEach(x=>x.classList.remove('sel'));
  document.querySelectorAll('.clip').forEach(x=>{
   if((x.title||'').split(' ')[0]===SEL.id)x.classList.add('sel')});
  const info=el('selInfo');
  if(info)info.textContent='المحدد: '+SEL.id+' · '+SEL.start+'–'+SEL.end+'ث'}
 async function saveNow(){
  try{const r=(typeof api==='function')
    ?await api('/api/autosave',{reason:'shortcut'})
    :await (await fetch('/api/autosave',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({reason:'shortcut'})})).json();
   msg('حفظ تلقائي: '+JSON.stringify(r))}
  catch(e){msg('الحفظ التلقائي غير مدمج بعد في الخادم ('+e.message+')')}}
 const ACTIONS={
  play_pause:()=>{const v=vid();if(!v)return;
   v.paused?v.play().catch(()=>{}):v.pause()},
  shuttle_back:()=>{const v=vid();if(!v)return;v.pause();
   v.currentTime=Math.max(0,(v.currentTime||0)-2);rateIdx=0},
  shuttle_forward:()=>{const v=vid();if(!v)return;
   rateIdx=(rateIdx+1)%4;v.playbackRate=[1,1,2,4][rateIdx];
   v.play().catch(()=>{});msg('سرعة ×'+v.playbackRate)},
  frame_back:()=>{const v=vid();if(v){v.pause();
   v.currentTime=Math.max(0,(v.currentTime||0)-frame())}},
  frame_forward:()=>{const v=vid();if(v){v.pause();
   v.currentTime=(v.currentTime||0)+frame()}},
  second_back:()=>{const v=vid();if(v)
   v.currentTime=Math.max(0,(v.currentTime||0)-1)},
  second_forward:()=>{const v=vid();if(v)
   v.currentTime=(v.currentTime||0)+1},
  goto_start:()=>{const v=vid();if(v)v.currentTime=0},
  goto_end:()=>{const v=vid();if(v&&typeof TL!=='undefined'&&TL)
   v.currentTime=Math.max(0,TL.duration-frame())},
  prev_clip:()=>stepSelection(-1),
  next_clip:()=>stepSelection(1),
  mode_ripple:()=>setMode('ripple'),
  mode_roll:()=>setMode('roll'),
  mode_slip:()=>setMode('slip'),
  mode_slide:()=>setMode('slide'),
  mode_apply_forward:()=>applyMode(1),
  mode_apply_back:()=>applyMode(-1),
  mode_apply_forward_10:()=>applyMode(10),
  mode_apply_back_10:()=>applyMode(-10),
  slip_forward:()=>sendFine('slip',frame(),{}),
  slip_back:()=>sendFine('slip',-frame(),{}),
  roll_forward:()=>sendFine('roll',frame(),{edge:'end'}),
  roll_back:()=>sendFine('roll',-frame(),{edge:'end'}),
  ripple_head_to_playhead:()=>rippleToPlayhead('start'),
  ripple_tail_to_playhead:()=>rippleToPlayhead('end'),
  split_at_playhead:()=>{const b=el('bSplit');if(b)b.click()},
  caption_text:()=>{const b=el('bCapText');if(b)b.click()},
  delete_selected:()=>{const b=el('bDelete');if(b)b.click()},
  undo:()=>{}, /* Ctrl+Z معالج قائمًا — لا ازدواج */
  redo:combo=>{if(combo==='Ctrl+KeyY'&&typeof editOp==='function')
   editOp({op:'redo'},'إعادة')}, /* Ctrl+Shift+Z قائم */
  save_now:()=>saveNow(),
  clear_selection:()=>{help.style.display='none';
   if(typeof SEL!=='undefined')SEL=null;
   document.querySelectorAll('.clip.sel')
    .forEach(x=>x.classList.remove('sel'));
   const info=el('selInfo');
   if(info)info.textContent='اختر كليبًا (نقر) ثم اسحبه أو قصّ حافتيه'},
  help_toggle:()=>{help.style.display=
   help.style.display==='none'?'block':'none'}
 };
 document.addEventListener('keydown',e=>{
  const tg=e.target;
  if(tg&&(/INPUT|TEXTAREA|SELECT/.test(tg.tagName||'')
   ||tg.isContentEditable))return;
  let combo=((e.ctrlKey||e.metaKey)?'Ctrl+':'')
   +(e.altKey?'Alt+':'')+(e.shiftKey?'Shift+':'')+e.code;
  let action=byCombo[combo];
  if(!action&&e.shiftKey){ /* حرف كبير بلا تركيبة Shift خاصة */
   combo=combo.replace('Shift+','');action=byCombo[combo]}
  if(!action||!ACTIONS[action])return;
  if(action==='undo')return; /* المعالج القائم يتولاه */
  if(action==='redo'&&combo!=='Ctrl+KeyY')return;
  e.preventDefault();ACTIONS[action](combo)});
 window.__fineEdit={keymap:KEYMAP,getMode:()=>mode,setMode:setMode,
  sendFine:sendFine};
})();
</script>
"""


def fine_edit_js(tokens=None) -> str:
    """مقتطف HTML/JS جاهز للحقن، خريطة المفاتيح مضمّنة من KEYMAP
    نفسها (مصدر حقيقة واحد بين بايثون والواجهة)."""
    return _design_q2.fill_placeholders(
        _JS_TEMPLATE.replace(
            "__KEYMAP_JSON__",
            json.dumps(KEYMAP, ensure_ascii=False)),
        tokens or TOKENS)


def patch_html(html: str) -> tuple:
    """يحقن اختصارات التحرير الدقيق قبل </body>. idempotent، وبنفس
    عقد patch_html/patch_ui_html القائمين: (html_جديد, تقرير)."""
    report = {"applied": 0, "already_patched": False, "missing": [],
              "shortcuts": len(KEYMAP),
              "combos": sum(len(e["keys"]) for e in KEYMAP)}
    if "__FINE_EDIT_KEYS__" in html:
        report["already_patched"] = True
        return html, report
    snippet = fine_edit_js()
    if "</body>" in html:
        out = html.replace("</body>", snippet + "</body>", 1)
    else:
        report["missing"].append("</body> — أُلحق المقتطف في آخر الملف")
        out = html + snippet
    report["applied"] = 1
    return out, report


# ------------------------------------------- حفظ تلقائي واسترداد انهيار
def validate_project_dict(d) -> list:
    """تحقق بنيوي لdict مشروع موحّد قبل حفظه/استعادته: لا يقبل نسخة
    تالفة البنية فوق نسخ سليمة. ليس بديل UnifiedProject.validate()
    الكاملة (الدمج يمرّرها عبر validator إن أراد)، لكنه يمسك التلف
    البنيوي: أنواع خاطئة، معرّفات مكررة، بدايات سالبة، مدد فاسدة."""
    errors = []
    if not isinstance(d, dict):
        return [f"المشروع ليس كائن JSON: {type(d).__name__}"]
    if not d:
        return ["المشروع فارغ {}"]
    timeline = d.get("timeline")
    if timeline is None:
        return ["بلا timeline — ليس مشروعًا موحّدًا"]
    if not isinstance(timeline, dict):
        return ["timeline ليس كائنًا"]
    tracks = timeline.get("tracks")
    if not isinstance(tracks, list):
        return ["timeline.tracks ليست قائمة"]
    seen = set()
    total_clips = 0
    for ti, tr in enumerate(tracks):
        if not isinstance(tr, dict) or not isinstance(
                tr.get("clips"), list):
            errors.append(f"tracks[{ti}] بلا clips قائمة")
            continue
        for c in tr["clips"]:
            total_clips += 1
            if not isinstance(c, dict) or not str(c.get("id", "")).strip():
                errors.append(f"tracks[{ti}]: كليب بلا id")
                continue
            if c["id"] in seen:
                errors.append(f"معرّف كليب مكرر: {c['id']}")
            seen.add(c["id"])
            for field_name in ("timeline_start", "source_in"):
                v = c.get(field_name, 0)
                if not _num(v) or float(v) < 0:
                    errors.append(f"{c['id']}: {field_name} غير صالح {v!r}")
            dur, out = c.get("duration"), c.get("source_out")
            if dur is not None and (not _num(dur) or float(dur) <= 0):
                errors.append(f"{c['id']}: duration غير صالح {dur!r}")
            if out is not None and (not _num(out) or float(out)
                                    <= float(c.get("source_in") or 0)):
                errors.append(f"{c['id']}: source_out ≤ source_in")
    if total_clips == 0:
        errors.append("مشروع بلا أي كليب")
    return errors


def _canonical_bytes(d: dict) -> bytes:
    # مضغوط + sort_keys: لقطة autosave ملف آلي للاسترداد لا للقراءة
    # البشرية، وindent=2 يفرض مشفّر بايثون البطيء (~6× عند 1000 كليب
    # مقاسًا في حدود-توسع-prompt04). البصمة/إلغاء التكرار ذاتيا
    # الاتساق مع الصيغة الجديدة؛ اللقطات القديمة تُقرأ JSON كالمعتاد
    # وبصمات manifest تبقى بصمات بايتات ملفاتها كما هي.
    # check_circular=False: dict مشروع من to_dict/JSON بلا دورات،
    # والبايتات/البصمة مطابقة حرفيًا للصيغة القائمة؛ دورة افتراضية
    # ترفع ValueError كما كانت dumps ترفعها.
    try:
        raw = json.dumps(d, ensure_ascii=False, sort_keys=True,
                         check_circular=False)
    except RecursionError:
        raise ValueError("Circular reference detected") from None
    return (raw + "\n").encode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fsync_dir(path: str) -> None:
    """تثبيت إدخال المجلد بعد replace (أفضل جهد؛ بعض الأنظمة ترفض)."""
    try:
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass


def _atomic_write_bytes(path: str, data: bytes) -> None:
    """كتابة ذرّية: tmp في نفس المجلد + fsync + os.replace + fsync مجلد.
    انهيار في المنتصف يترك الملف القديم أو الجديد كاملًا، لا نصف ملف."""
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    tmp = f"{path}.tmp-{os.getpid()}-{threading.get_ident()}"
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        _fsync_dir(directory)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def check_project_file(path: str, expected_sha256=None,
                       validator=None) -> dict:
    """كشف تلف ملف مشروع/نسخة: وجود، حجم، JSON صالح غير مقطوع،
    بصمة مطابقة إن عُرفت، وبنية صالحة. لا يعدّل شيئًا."""
    result = {"path": os.path.abspath(path), "ok": False, "errors": [],
              "sha256": None, "size": None, "project_name": None,
              "schema": None}
    if not os.path.isfile(path):
        result["errors"].append("الملف غير موجود")
        return result
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as exc:
        result["errors"].append(f"تعذرت القراءة: {exc}")
        return result
    result["size"] = len(data)
    result["sha256"] = _sha256(data)
    if not data.strip():
        result["errors"].append("الملف فارغ")
        return result
    if expected_sha256 and result["sha256"] != expected_sha256:
        result["errors"].append(
            f"بصمة غير مطابقة: متوقع {expected_sha256[:12]}… "
            f"فعلي {result['sha256'][:12]}… (تلف أو تعديل خارجي)")
    try:
        parsed = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        result["errors"].append(f"JSON تالف/مقطوع: {exc}")
        return result
    if isinstance(parsed, dict):
        result["project_name"] = parsed.get("name")
        result["schema"] = parsed.get("schema")
    check = validator or validate_project_dict
    result["errors"] += list(check(parsed))
    result["ok"] = not result["errors"]
    return result


class AutosaveManager:
    """حفظ تلقائي دوري + استرداد بعد انهيار لمشروع واحد.

    النسخ في <project>.autosave/ بجانب المشروع: autosave-<seq>-<وقت>.json
    + manifest.json (كلاهما ذرّي، بصمة sha256 لكل نسخة). الاحتفاظ
    بأحدث keep نسخة. manifest تالف/مفقود لا يُسقط الاسترداد: يُعاد
    بناء القائمة بمسح الملفات والتحقق من كل واحد.
    الاسترداد لا يحذف التالف: يُنقل جانبًا بـ.corrupt-<وقت> أولًا."""

    def __init__(self, project_path: str, interval_s: float = 60.0,
                 keep: int = 10, autosave_dir: str = None,
                 validator=None, clock=None):
        if not _num(interval_s) or float(interval_s) < 0.01:
            raise ValueError("interval_s يجب أن يكون ≥ 0.01 ثانية")
        self.project_path = os.path.abspath(project_path)
        self.interval_s = float(interval_s)
        self.keep = max(1, int(keep))
        self.dir = os.path.abspath(autosave_dir) if autosave_dir \
            else self.project_path + ".autosave"
        self.manifest_path = os.path.join(self.dir, "manifest.json")
        self.validator = validator
        self._clock = clock or time.time
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread = None
        self._get_dict = None
        self.last_attempt_at = None
        self.last_saved_at = None
        self.last_hash = None
        self.last_error = None
        self.save_count = 0
        self.skip_count = 0

    # ------------------------------------------------------ manifest
    def _read_manifest(self):
        """(entries, status) — status: ok|missing|corrupt:<سبب>"""
        if not os.path.isfile(self.manifest_path):
            return [], "missing"
        try:
            with open(self.manifest_path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict) \
                    or data.get("schema") != AUTOSAVE_SCHEMA \
                    or not isinstance(data.get("entries"), list) \
                    or not all(isinstance(e, dict) and "file" in e
                               and "sha256" in e
                               for e in data["entries"]):
                raise ValueError("شكل manifest غير معروف")
            return data["entries"], "ok"
        except (OSError, ValueError) as exc:
            return [], f"corrupt:{exc}"

    def _write_manifest(self, entries) -> None:
        payload = {"schema": AUTOSAVE_SCHEMA,
                   "project_path": self.project_path,
                   "entries": entries}
        _atomic_write_bytes(
            self.manifest_path,
            (json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
            .encode("utf-8"))

    def _scan_files(self) -> list:
        """نسخ على القرص بلا manifest (أو manifest تالف): مسح + بصمة."""
        entries = []
        if not os.path.isdir(self.dir):
            return entries
        for name in sorted(os.listdir(self.dir)):
            if name.startswith("autosave-") and name.endswith(".json"):
                path = os.path.join(self.dir, name)
                seq = 0
                parts = name.split("-")
                if len(parts) > 1 and parts[1].isdigit():
                    seq = int(parts[1])
                entries.append({"file": name, "seq": seq,
                                "sha256": None, "reason": "scanned",
                                "created_at": None,
                                "mtime": os.path.getmtime(path)})
        return entries

    def list_snapshots(self, verify: bool = True) -> dict:
        """كل النسخ الأحدث أولًا مع حكم سلامة كل واحدة إن verify."""
        with self._lock:
            entries, status = self._read_manifest()
            scanned = False
            if status != "ok":
                on_disk = self._scan_files()
                if on_disk:
                    entries, scanned = on_disk, True
            entries = sorted(entries,
                             key=lambda e: (e.get("seq") or 0,
                                            e.get("mtime") or 0),
                             reverse=True)
            out = []
            for e in entries:
                item = dict(e)
                item["path"] = os.path.join(self.dir, e["file"])
                if verify:
                    check = check_project_file(
                        item["path"], expected_sha256=e.get("sha256"),
                        validator=self.validator)
                    item["ok"] = check["ok"]
                    item["errors"] = check["errors"]
                    item["size"] = check["size"]
                    if item.get("sha256") is None:
                        item["sha256"] = check["sha256"]
                out.append(item)
            return {"snapshots": out, "manifest_status": status,
                    "rebuilt_by_scan": scanned,
                    "count": len(out),
                    "valid_count": sum(1 for s in out if s.get("ok"))}

    # ---------------------------------------------------------- حفظ
    def save_now(self, project, reason: str = "manual", *,
                 _payload: bytes = None,
                 _prevalidated: bool = False) -> dict:
        """نسخة ذرّية واحدة الآن. project: dict أو كائن له to_dict().
        حالة غير صالحة بنيويًا تُرفض ولا تلوّث النسخ السليمة؛ حالة
        مطابقة لأحدث نسخة تُتخطى (لا نمو بلا تغيير).

        _payload/_prevalidated لمسار التحرير الموثوق فقط: المستدعي
        تحقق كاملًا بـUnifiedProject.validate (أقوى من التحقق
        البنيوي هنا: معرّفات/مدد/بدايات/تداخل كابشن) وسلسل
        canonical مرة واحدة تخدم الملف الرئيسي واللقطة معًا، فلا
        تحقق/تسلسل مكرر. عقد _payload أنه _canonical_bytes(d)
        نفسه؛ غيابهما يبقي السلوك القائم حرفيًا."""
        d = project.to_dict() if hasattr(project, "to_dict") else project
        if not isinstance(d, dict):
            raise ValueError("الحفظ التلقائي يحتاج dict مشروع أو to_dict()")
        if not _prevalidated:
            check = self.validator or validate_project_dict
            errors = list(check(d))
            if errors:
                raise ValueError("رفض حفظ حالة غير صالحة: "
                                 + "؛ ".join(errors))
        if _payload is not None and not isinstance(_payload, (bytes, bytearray)):
            raise ValueError("_payload يجب أن يكون بايتات canonical")
        data = bytes(_payload) if _payload is not None \
            else _canonical_bytes(d)
        digest = _sha256(data)
        with self._lock:
            self.last_attempt_at = self._clock()
            entries, _status = self._read_manifest()
            if not entries:
                entries = self._scan_files()
                for e in entries:      # بصمات الممسوح للمقارنة/الترقيم
                    p = os.path.join(self.dir, e["file"])
                    if os.path.isfile(p):
                        with open(p, "rb") as f:
                            e["sha256"] = _sha256(f.read())
            latest = max(entries, key=lambda e: e.get("seq") or 0,
                         default=None)
            if latest and latest.get("sha256") == digest and \
                    os.path.isfile(os.path.join(self.dir, latest["file"])):
                self.skip_count += 1
                self.last_hash = digest
                return {"ok": True, "skipped": True,
                        "reason": "لا تغيير عن أحدث نسخة",
                        "seq": latest.get("seq"), "sha256": digest,
                        "file": latest["file"]}
            seq = (max((e.get("seq") or 0) for e in entries) + 1) \
                if entries else 1
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
            name = f"autosave-{seq:06d}-{stamp}.json"
            path = os.path.join(self.dir, name)
            _atomic_write_bytes(path, data)
            # تحقق بعد الكتابة: بايتات القرص تطابق البصمة فعلًا.
            # المحتوى تُحقق منه قبل الكتابة (بنيويًا أو كاملًا عند
            # المستدعي) فإعادة قراءة JSON وتحليله وتحقق بنيته هنا
            # تكرار لا يضيف حكمًا فوق مطابقة sha256 للبايتات نفسها؛
            # check_project_file الكامل يبقى للتشخيص/الاسترداد.
            try:
                with open(path, "rb") as f:
                    on_disk = _sha256(f.read())
            except OSError as exc:
                on_disk = f"غير مقروء: {exc}"
            if on_disk != digest:
                raise IOError("نسخة الحفظ التلقائي فشلت تحقق ما بعد "
                              f"الكتابة: بصمة القرص {on_disk} "
                              f"لا تطابق {digest}")
            entry = {"file": name, "seq": seq, "sha256": digest,
                     "size": len(data), "reason": reason,
                     "created_at": datetime.now(timezone.utc)
                     .isoformat(timespec="seconds"),
                     "project_name": d.get("name")}
            entries.append(entry)
            pruned = []
            entries.sort(key=lambda e: e.get("seq") or 0)
            while len(entries) > self.keep:
                old = entries.pop(0)
                old_path = os.path.join(self.dir, old["file"])
                # لا حذف خارج مجلد الحفظ التلقائي مهما قال manifest
                if os.path.dirname(os.path.abspath(old_path)) == self.dir \
                        and os.path.isfile(old_path):
                    os.remove(old_path)
                    pruned.append(old["file"])
            self._write_manifest(entries)
            self.last_saved_at = self._clock()
            self.last_hash = digest
            self.last_error = None
            self.save_count += 1
            return {"ok": True, "skipped": False, "seq": seq,
                    "file": name, "path": path, "sha256": digest,
                    "size": len(data), "pruned": pruned,
                    "kept": len(entries)}

    def maybe_save(self, project=None, now=None,
                   reason: str = "periodic") -> dict:
        """حفظ إن حان الموعد (interval منذ آخر محاولة) — متزامن قابل
        للاختبار بساعة محقونة، ويستخدمه خيط الدورية نفسه."""
        now = self._clock() if now is None else float(now)
        if self.last_attempt_at is not None and \
                now - self.last_attempt_at < self.interval_s:
            return {"ok": True, "skipped": True, "reason": "not_due",
                    "next_in_s": round(self.interval_s
                                       - (now - self.last_attempt_at), 3)}
        if project is None:
            if self._get_dict is None:
                raise ValueError("maybe_save بلا project وبلا get_dict "
                                 "مسجل عبر start()")
            project = self._get_dict()
        return self.save_now(project, reason=reason)

    # -------------------------------------------------------- دورية
    def start(self, get_project_dict) -> dict:
        """خيط daemon: كل interval يجلب الحالة ويحفظ إن تغيرت.
        أخطاء الجلب/الحفظ تُسجل في last_error ولا تقتل الخيط/البرنامج."""
        if self._thread is not None and self._thread.is_alive():
            return {"ok": True, "already_running": True,
                    **self.status()}
        self._get_dict = get_project_dict
        self._stop.clear()

        def _loop():
            while not self._stop.wait(self.interval_s):
                try:
                    self.maybe_save(reason="periodic")
                except Exception as exc:
                    self.last_error = f"{type(exc).__name__}: {exc}"
                    self.last_attempt_at = self._clock()

        self._thread = threading.Thread(target=_loop, daemon=True,
                                        name="story-nox-autosave")
        self._thread.start()
        return {"ok": True, "started": True, **self.status()}

    def stop(self, timeout: float = 5.0) -> dict:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
        alive = bool(self._thread and self._thread.is_alive())
        return {"ok": not alive, "stopped": not alive, **self.status()}

    def status(self) -> dict:
        listing = self.list_snapshots(verify=False)
        return {"project_path": self.project_path,
                "autosave_dir": self.dir,
                "interval_s": self.interval_s, "keep": self.keep,
                "running": bool(self._thread
                                and self._thread.is_alive()),
                "snapshots": listing["count"],
                "manifest_status": listing["manifest_status"],
                "save_count": self.save_count,
                "skip_count": self.skip_count,
                "last_saved_at": self.last_saved_at,
                "last_hash": self.last_hash,
                "last_error": self.last_error}

    # ------------------------------------------------------- استرداد
    def diagnose(self) -> dict:
        """حالة الملف الرئيسي + النسخ + توصية، بلا أي تعديل."""
        main = check_project_file(self.project_path,
                                  validator=self.validator)
        listing = self.list_snapshots(verify=True)
        latest_valid = next((s for s in listing["snapshots"]
                             if s.get("ok")), None)
        if main["ok"]:
            recommendation = "none_needed"
        elif latest_valid:
            recommendation = "restore_latest_valid"
        else:
            recommendation = "no_valid_snapshot"
        return {"main": main, "snapshots": listing,
                "latest_valid": latest_valid,
                "recommendation": recommendation}

    def recover(self, target_path: str = None,
                restore: bool = False) -> dict:
        """أحدث نسخة سليمة (تتخطى التالفة مع ذكر سبب كل تخطٍّ).
        restore=False: تقرير فقط. restore=True: نسخ ذرّي إلى الهدف
        بعد نقل الهدف الحالي جانبًا إن وُجد (.corrupt-<وقت> إن كان
        تالفًا، .backup-before-restore-<وقت> إن كان سليمًا) ثم تحقق
        بصمة ما بعد الاستعادة. لا نسخة سليمة = لا لمس للهدف."""
        target = os.path.abspath(target_path or self.project_path)
        with self._lock:
            listing = self.list_snapshots(verify=True)
            skipped, chosen = [], None
            for snap in listing["snapshots"]:
                if snap.get("ok"):
                    chosen = snap
                    break
                skipped.append({"file": snap["file"],
                                "errors": snap.get("errors", [])})
            report = {"ok": chosen is not None, "target": target,
                      "manifest_status": listing["manifest_status"],
                      "rebuilt_by_scan": listing["rebuilt_by_scan"],
                      "skipped_corrupt": skipped,
                      "chosen": ({k: chosen[k] for k in
                                  ("file", "seq", "sha256", "size",
                                   "created_at", "reason")
                                  if k in chosen} if chosen else None),
                      "restored": False, "backup_of_target": None}
            if chosen is None:
                report["error"] = "لا نسخة حفظ تلقائي سليمة"
                return report
            if not restore:
                return report
            with open(chosen["path"], "rb") as f:
                data = f.read()
            if _sha256(data) != chosen["sha256"]:
                report["ok"] = False
                report["error"] = "تغيرت النسخة المختارة أثناء الاسترداد"
                return report
            if os.path.isfile(target):
                current = check_project_file(target,
                                             validator=self.validator)
                kind = "backup-before-restore" if current["ok"] \
                    else "corrupt"
                stamp = datetime.now(timezone.utc) \
                    .strftime("%Y%m%dT%H%M%S%f")
                backup = f"{target}.{kind}-{stamp}"
                n = 1
                while os.path.exists(backup):
                    n += 1
                    backup = f"{target}.{kind}-{stamp}-{n}"
                with open(target, "rb") as f:
                    _atomic_write_bytes(backup, f.read())
                report["backup_of_target"] = backup
            _atomic_write_bytes(target, data)
            verify = check_project_file(
                target, expected_sha256=chosen["sha256"],
                validator=self.validator)
            report["restored"] = verify["ok"]
            report["ok"] = verify["ok"]
            report["verify"] = verify
            return report


# ------------------------------------------------------------- اختبارات
def _load_hier():
    """نموذج المسارات الحقيقي للاختبار فقط (مسار التشغيل duck-typing)."""
    path = os.path.join(STUDIO, "تحسين-مكتبة", "أ",
                        "نموذج-متعدد-المسارات.py")
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("fine_hier", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["fine_hier"] = mod
    spec.loader.exec_module(mod)
    return mod


class _TestProject:
    """غلاف مشروع للاختبار: validate كالموحّد (هرمي + تداخل كابشن)
    + خطأ مسموم اختياري لإثبات الاستعادة المعاملية."""

    def __init__(self, timeline, name="اختبار", poison=None):
        self.timeline, self.name, self._poison = timeline, name, poison
        self.schema = "story-nox-unified/2"

    def validate(self):
        errors = list(self.timeline.validate())
        for tr in self.timeline.tracks:
            if tr.kind == "caption":
                for a, b, ov in tr.overlaps():
                    errors.append(f"كابشن متداخل {a}×{b} {ov}ث")
        if self._poison:
            errors += self._poison(self)
        return errors

    def to_dict(self):
        return {"schema": self.schema, "name": self.name,
                "timeline": self.timeline.to_dict()}


def _fixture(hier, poison=None):
    C, T, TL = hier.Clip, hier.Track, hier.Timeline
    timeline = TL(width=720, height=1280, fps=24, tracks=[
        T(id="V", kind="video", z_order=0, clips=[
            C(id="A", kind="video", source="a.mp4", timeline_start=0.0,
              source_in=2.0, source_out=6.0, duration=4.0),
            C(id="B", kind="video", source="b.mp4", timeline_start=4.0,
              source_in=0.0, source_out=3.0, duration=3.0),
            C(id="C", kind="video", source="c.mp4", timeline_start=7.0,
              source_in=5.0, source_out=8.0, duration=3.0)]),
        T(id="S", kind="audio", z_order=5, clips=[
            C(id="s1", kind="audio", source="s.wav", timeline_start=0.0,
              source_in=0.0, source_out=10.0, duration=10.0)]),
        T(id="T", kind="caption", z_order=20, clips=[
            C(id="t1", kind="text", text="أول", timeline_start=0.0,
              duration=4.0),
            C(id="t2", kind="text", text="ثانٍ", timeline_start=4.0,
              duration=3.0)]),
    ])
    return _TestProject(timeline, poison=poison)


def _clip(project, clip_id):
    return project.timeline.find_clip(clip_id)[1]


def _state_hash(project) -> str:
    return _sha256(json.dumps(project.timeline.to_dict(),
                              ensure_ascii=False,
                              sort_keys=True).encode("utf-8"))


def _project_dict(name="مشروع", clips=3, marker=0):
    return {"schema": "story-nox-unified/2", "name": name,
            "timeline": {"width": 720, "height": 1280, "fps": 24,
                         "tracks": [{"id": "V", "kind": "video",
                                     "z_order": 0, "muted": False,
                                     "hidden": False,
                                     "clips": [
                                         {"id": f"c{i}", "kind": "video",
                                          "source": "x.mp4",
                                          "timeline_start": float(i),
                                          "source_in": 0.0,
                                          "source_out": 1.0,
                                          "duration": 1.0, "text": "",
                                          "opacity": 1.0, "gain_db": 0.0,
                                          "scale": 1.0}
                                         for i in range(clips)]}]},
            "notes": [{"marker": marker}]}


def run_self_tests() -> dict:
    results, measurements = [], {}

    def check(name, cond, detail=None):
        results.append({"name": name, "ok": bool(cond),
                        "detail": detail or {}})
        return bool(cond)

    def expect_error(name, fn, project=None):
        before = _state_hash(project) if project is not None else None
        try:
            fn()
        except ValueError as exc:
            unchanged = before is None or _state_hash(project) == before
            return check(name, unchanged,
                         {"error": str(exc)[:160],
                          "state_unchanged": unchanged})
        return check(name, False, {"error": "لم يُرفع ValueError"})

    hier = _load_hier()
    check("نموذج المسارات الحقيقي متاح للاختبار", hier is not None,
          {"path": "تحسين-مكتبة/أ/نموذج-متعدد-المسارات.py"})
    if hier is None:
        return {"ok": False, "passed": 0, "total": len(results),
                "results": results, "measurements": measurements}

    # ---- ripple
    p = _fixture(hier)
    d = ripple_trim(p, "B", "end", 1.0, source_duration=10.0)
    check("ripple ذيل +1: B يطول وC يزاح والمدة 10←11",
          _clip(p, "B").duration == 4.0
          and _clip(p, "B").source_out == 4.0
          and _clip(p, "C").timeline_start == 8.0
          and d["timeline_duration_before"] == 10.0
          and d["timeline_duration_after"] == 11.0
          and d["shifted_count"] == 1 and d["overlaps_after"] == 0
          and timeline_integrity(p)["ok"], d)
    p = _fixture(hier)
    d = ripple_trim(p, "B", "end", -1.5)
    check("ripple ذيل ‎-1.5: فجوة تُغلق C عند 5.5 والمدة 8.5",
          _clip(p, "B").duration == 1.5
          and _clip(p, "C").timeline_start == 5.5
          and d["timeline_duration_after"] == 10.0  # s1 صوت 10ث يبقى
          and _end(_clip(p, "C")) == 8.5, d)
    p = _fixture(hier)
    d = ripple_trim(p, "B", "start", 1.0)
    check("ripple رأس +1: بداية B ثابتة 4، in=1، C عند 6",
          _clip(p, "B").timeline_start == 4.0
          and _clip(p, "B").source_in == 1.0
          and _clip(p, "B").duration == 2.0
          and _clip(p, "C").timeline_start == 6.0, d)
    p = _fixture(hier)
    d = ripple_trim(p, "C", "start", -10.0)
    check("ripple رأس C ‎-10 يُلجم لبداية المصدر ‎-5",
          d["applied_delta"] == -5.0 and d["clamped"]
          and _clip(p, "C").source_in == 0.0
          and _clip(p, "C").duration == 8.0, d)
    p = _fixture(hier)
    d = ripple_trim(p, "B", "end", -10.0)
    check("ripple ذيل ‎-10 يُلجم لحد المدة الأدنى ‎-2.9",
          d["applied_delta"] == -2.9
          and _clip(p, "B").duration == 0.1
          and abs(_clip(p, "C").timeline_start - 4.1) < 1e-9, d)
    p = _fixture(hier)
    d = ripple_trim(p, "B", "end", 10.0, source_duration=5.0)
    check("ripple ذيل +10 يُلجم لنهاية المصدر +2",
          d["applied_delta"] == 2.0 and d["source_limit_known"]
          and _clip(p, "B").source_out == 5.0, d)
    p = _fixture(hier)
    d = ripple_trim(p, "A", "end", 1.0, all_tracks=True)
    shifted = {s["id"] for s in d["shifted_clips"]}
    check("ripple كل المسارات: B/C/t2 تزاح، s1/t1 الممتدة لا تزاح",
          shifted == {"B", "C", "t2"}
          and _clip(p, "t2").timeline_start == 5.0
          and _clip(p, "s1").timeline_start == 0.0
          and d["timeline_duration_after"] == 11.0, d)
    p = _fixture(hier)
    d = ripple_trim(p, "t1", "end", 0.5)
    check("ripple كابشن نصي: t2 يزاح وsource_in لا يتحرك",
          _clip(p, "t1").duration == 4.5
          and _clip(p, "t1").source_in == 0.0
          and _clip(p, "t2").timeline_start == 4.5, d)
    p = _fixture(hier)
    d = ripple_trim(p, "B", "end", 0.04, snap_to_frame=True)
    check("لقط فريم 24fps: 0.04 ← 0.041667",
          abs(d["applied_delta"] - round(1 / 24, 6)) < 1e-9, d)

    # ---- roll
    p = _fixture(hier)
    d = roll_trim(p, "B", "end", 1.0)
    check("roll +1: B يطول C يقصر، المدة الكلية ثابتة 10",
          _clip(p, "B").duration == 4.0
          and _clip(p, "C").timeline_start == 8.0
          and _clip(p, "C").source_in == 6.0
          and _clip(p, "C").duration == 2.0
          and d["timeline_duration_before"]
          == d["timeline_duration_after"] == 10.0
          and d["edit_point_before"] == 7.0
          and d["edit_point_after"] == 8.0, d)
    p = _fixture(hier)
    d = roll_trim(p, "B", "end", 10.0)
    check("roll +10 يُلجم لحد C الأدنى +2.9",
          d["applied_delta"] == 2.9
          and abs(_clip(p, "C").duration - 0.1) < 1e-9, d)
    p = _fixture(hier)
    d = roll_trim(p, "C", "start", -1.0)
    check("roll رأس C ‎-1: B يقصر وC يمتد رأسه",
          _clip(p, "B").duration == 2.0
          and _clip(p, "C").timeline_start == 6.0
          and _clip(p, "C").source_in == 4.0
          and _clip(p, "C").duration == 4.0, d)
    p = _fixture(hier)
    _clip(p, "C").timeline_start = 7.5
    expect_error("roll بفجوة 0.5 مرفوض بلا تغيير",
                 lambda: roll_trim(p, "B", "end", 0.5), p)
    p = _fixture(hier)
    expect_error("roll بلا جار تالٍ مرفوض",
                 lambda: roll_trim(p, "C", "end", 0.5), p)

    # ---- slip
    p = _fixture(hier)
    before_pos = [(c.id, c.timeline_start, c.duration)
                  for tr in p.timeline.tracks for c in tr.clips]
    d = slip_trim(p, "B", 1.0, source_duration=10.0)
    after_pos = [(c.id, c.timeline_start, c.duration)
                 for tr in p.timeline.tracks for c in tr.clips]
    check("slip +1: نافذة المصدر فقط، التايملاين حرفيًا ثابت",
          _clip(p, "B").source_in == 1.0
          and _clip(p, "B").source_out == 4.0
          and before_pos == after_pos
          and d["timeline_duration_before"]
          == d["timeline_duration_after"], d)
    p = _fixture(hier)
    d = slip_trim(p, "A", -1.0)
    check("slip A ‎-1: in 2←1 وout 6←5",
          _clip(p, "A").source_in == 1.0
          and _clip(p, "A").source_out == 5.0, d)
    p = _fixture(hier)
    d = slip_trim(p, "B", 10.0, source_duration=5.0)
    check("slip +10 يُلجم لنهاية المصدر +2",
          d["applied_delta"] == 2.0
          and _clip(p, "B").source_out == 5.0, d)
    p = _fixture(hier)
    d = slip_trim(p, "B", -1.0)
    check("slip قبل بداية المصدر = no-op مُبلَّغ لا خطأ",
          d["applied_delta"] == 0.0 and d["noop"] and d["clamped"], d)
    p = _fixture(hier)
    expect_error("slip كابشن نصي مرفوض",
                 lambda: slip_trim(p, "t1", 0.5), p)

    # ---- slide
    p = _fixture(hier)
    d = slide_trim(p, "B", 1.0)
    check("slide B +1: A يطول، B يزاح بمحتواه، C يقصر، المدة ثابتة",
          _clip(p, "A").duration == 5.0
          and _clip(p, "A").source_out == 7.0
          and _clip(p, "B").timeline_start == 5.0
          and _clip(p, "B").source_in == 0.0
          and _clip(p, "B").duration == 3.0
          and _clip(p, "C").timeline_start == 8.0
          and _clip(p, "C").duration == 2.0
          and d["timeline_duration_after"] == 10.0, d)
    p = _fixture(hier)
    d = slide_trim(p, "B", 10.0,
                   source_durations={"A": 6.5})
    check("slide +10 يُلجم لنهاية مصدر السابق +0.5",
          d["applied_delta"] == 0.5
          and _clip(p, "A").source_out == 6.5, d)
    p = _fixture(hier)
    d = slide_trim(p, "A", 1.0)
    check("slide أول كليب +1: فجوة أولى وB يمتص",
          _clip(p, "A").timeline_start == 1.0
          and _clip(p, "B").timeline_start == 5.0
          and _clip(p, "B").duration == 2.0
          and not d["has_prev"] and d["has_next"], d)
    p = _fixture(hier)
    d = slide_trim(p, "C", -1.0)
    check("slide آخر كليب ‎-1: B يقصر ونهاية C عند 9",
          _clip(p, "B").duration == 2.0
          and _clip(p, "C").timeline_start == 6.0
          and _end(_clip(p, "C")) == 9.0
          and d["has_prev"] and not d["has_next"], d)
    p = _fixture(hier)
    _clip(p, "C").timeline_start = 7.5
    expect_error("slide بجوار غير متلاصق مرفوض بلا تغيير",
                 lambda: slide_trim(p, "B", 0.5), p)

    # ---- سلامة ومعاملات وحواف النموذج
    p = _fixture(hier)
    _clip(p, "B").timeline_start = 3.5        # تداخل قائم 0.5 مع A
    expect_error("ripple على مسار متداخل مرفوض",
                 lambda: ripple_trim(p, "B", "end", 0.5), p)
    d = slip_trim(p, "B", 0.5)
    check("slip مسموح رغم التداخل القائم (لا يحرك التايملاين)",
          d["applied_delta"] == 0.5 and d["overlaps_before"] == 1
          and d["overlaps_after"] == 1, d)
    p = _fixture(hier)
    _clip(p, "B").duration = None
    _clip(p, "B").source_out = None
    expect_error("مدة غير محسومة مرفوضة في ripple",
                 lambda: ripple_trim(p, "B", "end", 0.5), p)
    expect_error("مدة غير محسومة مرفوضة في slip",
                 lambda: slip_trim(p, "B", 0.5), p)
    p = _fixture(hier)
    _clip(p, "B").duration = None             # مدة من source_out فقط
    d = roll_trim(p, "B", "end", 1.0)
    check("كليب source_out فقط: roll يعدّل out والمدة المشتقة",
          _clip(p, "B").source_out == 4.0
          and _length(_clip(p, "B")) == 4.0, d)
    p = _fixture(hier)
    b = _clip(p, "B")
    b.kind, b.source_out = "image", None      # صورة duration فقط
    d = ripple_trim(p, "B", "end", 1.0)
    check("كليب صورة duration فقط: ripple بلا لمس source",
          b.duration == 4.0 and b.source_in == 0.0
          and _clip(p, "C").timeline_start == 8.0, d)
    poison = lambda proj: (["مسموم: B عند 5"]
                           if _clip(proj, "B").timeline_start == 5.0
                           else [])
    p = _fixture(hier, poison=poison)
    expect_error("خطأ تحقق جديد بعد slide = استعادة حرفية",
                 lambda: slide_trim(p, "B", 1.0), p)
    p = _fixture(hier)
    d = apply_fine_edit_op(p, {"op": "slip", "clip_id": "A",
                               "delta": 0.5})
    check("موزّع apply_fine_edit_op يعمل بعقد body",
          d["op"] == "slip" and _clip(p, "A").source_in == 2.5, d)
    expect_error("عملية مجهولة في الموزّع مرفوضة",
                 lambda: apply_fine_edit_op(p, {"op": "zoom"}), p)
    expect_error("delta غير رقمي مرفوض",
                 lambda: ripple_trim(p, "B", "end", "كثير"), p)
    p = _fixture(hier)
    _clip(p, "C").id = "B"
    integrity = timeline_integrity(p)
    check("فحص السلامة يكشف معرّفًا مكررًا",
          integrity["duplicate_ids"] == ["B"]
          and not integrity["ok"], integrity)

    # ---- مشروع العينة الحقيقي القائم (قراءة فقط)
    sample = os.path.join(HERE, "عينة", "مشروع-صغير.json")
    if os.path.isfile(sample):
        with open(sample, encoding="utf-8") as f:
            sample_dict = json.load(f)
        timeline = hier.Timeline.from_dict(sample_dict["timeline"])
        p = _TestProject(timeline, name=sample_dict["name"])
        d = ripple_trim(p, "ك1", "end", 0.2)
        check("عينة حقيقية: ripple كابشن ك1 +0.2 يزيح ك2 إلى 2.3",
              abs(_clip(p, "ك2").timeline_start - 2.3) < 1e-9
              and not validate_project_dict(sample_dict), d)
        measurements["sample_project"] = {
            "name": sample_dict["name"],
            "clips": timeline_integrity(p)["clip_count"]}
    else:
        check("عينة حقيقية موجودة", False, {"path": sample})

    # ---- أداء: 200 كليب
    big = _TestProject(hier.Timeline(width=720, height=1280, fps=24,
                       tracks=[hier.Track(id="V", kind="video", clips=[
                           hier.Clip(id=f"c{i}", kind="video",
                                     source="x.mp4",
                                     timeline_start=float(i),
                                     source_in=0.0, source_out=1.0,
                                     duration=1.0)
                           for i in range(200)])]))
    t0 = time.perf_counter()
    d = ripple_trim(big, "c0", "end", 0.5, source_duration=10.0)
    ripple_ms = (time.perf_counter() - t0) * 1000
    check("ripple على 200 كليب: إزاحة 199 وسلامة كاملة",
          d["shifted_count"] == 199
          and d["timeline_duration_after"] == 200.5
          and timeline_integrity(big)["ok"],
          {"ms": round(ripple_ms, 2)})
    measurements["ripple_200_clips_ms"] = round(ripple_ms, 2)

    # ---- اختصارات وحقن JS
    conflicts = keymap_conflicts()
    combos = sum(len(e["keys"]) for e in KEYMAP)
    check("خريطة اختصارات بلا تعارض",
          not conflicts and len(KEYMAP) >= 30,
          {"actions": len(KEYMAP), "combos": combos,
           "conflicts": conflicts})
    html0 = ("<!DOCTYPE html><html><body><video id='vid'></video>"
             "<script>let TL=null,SEL=null;</script></body></html>")
    html1, rep1 = patch_html(html0)
    html2, rep2 = patch_html(html1)
    js = fine_edit_js()
    check("patch_html يحقن مرة واحدة وidempotent",
          rep1["applied"] == 1 and rep2["already_patched"]
          and html1 == html2
          and html1.count("__FINE_EDIT_KEYS__") == 1, rep1)
    check("JS يحرس حقول الإدخال ويمنع الافتراضي ويراكم الدفعات",
          "isContentEditable" in js
          and "INPUT|TEXTAREA|SELECT" in js
          and "preventDefault" in js and "pendingDelta" in js
          and "editOp" in js, {"js_bytes": len(js.encode())})
    missing_actions = [e["action"] for e in KEYMAP
                       if f"{e['action']}:" not in js]
    check("كل فعل في الخريطة له معالج JS",
          not missing_actions, {"missing": missing_actions})
    import re as _re
    m = _re.search(r"const KEYMAP=(\[.*?\]);", js, _re.S)
    embedded = json.loads(m.group(1)) if m else []
    check("خريطة JS المضمّنة تطابق KEYMAP بايثون",
          len(embedded) == len(KEYMAP)
          and embedded[0]["action"] == KEYMAP[0]["action"],
          {"embedded_actions": len(embedded)})
    measurements["shortcuts"] = {"actions": len(KEYMAP),
                                 "combos": combos,
                                 "js_bytes": len(js.encode())}
    node = None
    for cand in ("/usr/bin/node", "node"):
        import shutil as _sh
        node = _sh.which(cand)
        if node:
            break
    if node:
        script = _re.search(r"<script>(.*)</script>", js, _re.S).group(1)
        with tempfile.NamedTemporaryFile(
                "w", suffix=".js", delete=False,
                encoding="utf-8") as f:
            f.write(script)
            js_path = f.name
        import subprocess as _sp
        proc = _sp.run([node, "--check", js_path],
                       capture_output=True, text=True, timeout=30)
        os.remove(js_path)
        check("صياغة JS سليمة (node --check)",
              proc.returncode == 0,
              {"node": node, "stderr": proc.stderr[:200]})
    else:
        check("صياغة JS سليمة (node --check)", False,
              {"error": "node غير موجود — لم يُتحقق"})

    # ---- حفظ تلقائي واسترداد
    with tempfile.TemporaryDirectory(prefix="fine-autosave-") as tmp:
        proj_path = os.path.join(tmp, "مشروع.json")
        mgr = AutosaveManager(proj_path, interval_s=60, keep=10)
        t0 = time.perf_counter()
        r1 = mgr.save_now(_project_dict(marker=1), reason="test")
        save_ms = (time.perf_counter() - t0) * 1000
        r_skip = mgr.save_now(_project_dict(marker=1), reason="test")
        r2 = mgr.save_now(_project_dict(marker=2), reason="test")
        listing = mgr.list_snapshots()
        check("حفظ ذرّي + بصمة + تخطي بلا تغيير + ترقيم متسلسل",
              r1["seq"] == 1 and r_skip["skipped"] and r2["seq"] == 2
              and listing["count"] == 2
              and listing["valid_count"] == 2
              and listing["manifest_status"] == "ok",
              {"save_ms": round(save_ms, 2), "size": r1["size"]})
        measurements["autosave_small"] = {
            "ms": round(save_ms, 2), "bytes": r1["size"]}
        leftovers = [n for n in os.listdir(mgr.dir) if ".tmp-" in n]
        check("لا ملفات tmp متبقية بعد الحفظ الذرّي",
              not leftovers, {"leftovers": leftovers})
        try:
            mgr.save_now({"timeline": {"tracks": "تالف"}})
            invalid_refused = False
        except ValueError:
            invalid_refused = True
        check("حالة بنيوية تالفة تُرفض ولا تلوّث النسخ",
              invalid_refused
              and mgr.list_snapshots()["count"] == 2, {})
        # احتفاظ
        mgr_keep = AutosaveManager(os.path.join(tmp, "ثانٍ.json"),
                                   keep=3)
        for i in range(5):
            mgr_keep.save_now(_project_dict(marker=i))
        kept = mgr_keep.list_snapshots()
        check("احتفاظ keep=3 بعد 5 حفظات: الأحدث 5/4/3",
              kept["count"] == 3
              and [s["seq"] for s in kept["snapshots"]] == [5, 4, 3],
              {"seqs": [s["seq"] for s in kept["snapshots"]]})
        # انهيار: أحدث مقطوع، ثانٍ معدّل (بصمة)، رئيسي تالف
        mgr.save_now(_project_dict(marker=3), reason="test")
        snaps = mgr.list_snapshots()["snapshots"]
        newest, second, oldest = snaps[0], snaps[1], snaps[2]
        with open(newest["path"], "r+b") as f:
            f.truncate(os.path.getsize(newest["path"]) // 2)
        with open(second["path"], encoding="utf-8") as f:
            tampered = f.read().replace('"marker": 2', '"marker": 9')
        with open(second["path"], "w", encoding="utf-8") as f:
            f.write(tampered)
        with open(proj_path, "w", encoding="utf-8") as f:
            f.write('{"schema": "story-nox-unified/2", "timeline": {')
        diag = mgr.diagnose()
        check("تشخيص انهيار: رئيسي تالف وتوصية استعادة",
              not diag["main"]["ok"]
              and diag["recommendation"] == "restore_latest_valid"
              and diag["latest_valid"]["seq"] == oldest["seq"],
              {"main_errors": diag["main"]["errors"][:2],
               "valid": diag["snapshots"]["valid_count"]})
        with open(proj_path, "rb") as _f2_file:
            main_hash_before = _sha256(_f2_file.read())
        dry = mgr.recover(restore=False)
        _f2_dry_ok = (dry["ok"] and not dry["restored"]
                      and dry["chosen"]["seq"] == oldest["seq"]
                      and len(dry["skipped_corrupt"]) == 2)
        if _f2_dry_ok:
            with open(proj_path, "rb") as _f2_file:
                _f2_dry_ok = _sha256(_f2_file.read()) == main_hash_before
        check("استرداد جاف: يختار الأقدم السليم ويتخطى تالفين بلا لمس",
              _f2_dry_ok,
              {"skipped": [s["file"] for s in dry["skipped_corrupt"]]})
        rec = mgr.recover(restore=True)
        with open(proj_path, "rb") as _f2_file:
            restored_hash = _sha256(_f2_file.read())
        check("استعادة فعلية: بصمة مطابقة والتالف محفوظ جانبًا",
              rec["ok"] and rec["restored"]
              and restored_hash == oldest["sha256"]
              and rec["backup_of_target"]
              and ".corrupt-" in rec["backup_of_target"]
              and os.path.isfile(rec["backup_of_target"]),
              {"backup": os.path.basename(rec["backup_of_target"] or "")})
        diag2 = mgr.diagnose()
        check("بعد الاستعادة: الرئيسي سليم ولا توصية",
              diag2["main"]["ok"]
              and diag2["recommendation"] == "none_needed", {})
        # manifest تالف: إعادة بناء بالمسح
        mgr_m = AutosaveManager(os.path.join(tmp, "ثالث.json"), keep=5)
        mgr_m.save_now(_project_dict(marker=1))
        mgr_m.save_now(_project_dict(marker=2))
        with open(mgr_m.manifest_path, "w", encoding="utf-8") as f:
            f.write("ليس JSON {{{")
        listing_m = mgr_m.list_snapshots()
        rec_m = mgr_m.recover(restore=False)
        check("manifest تالف: مسح يعيد البناء والاسترداد يعمل",
              listing_m["rebuilt_by_scan"]
              and listing_m["manifest_status"].startswith("corrupt")
              and rec_m["ok"] and rec_m["chosen"]["seq"] == 2,
              {"manifest_status": listing_m["manifest_status"]})
        # لا نسخة سليمة: لا لمس للهدف
        mgr_none = AutosaveManager(os.path.join(tmp, "رابع.json"))
        with open(mgr_none.project_path, "w", encoding="utf-8") as f:
            f.write("تالف")
        rec_none = mgr_none.recover(restore=True)
        _f2_none_ok = not rec_none["ok"] and not rec_none["restored"]
        if _f2_none_ok:
            with open(mgr_none.project_path,
                      encoding="utf-8") as _f2_file:
                _f2_none_ok = _f2_file.read() == "تالف"
        check("بلا نسخة سليمة: فشل صريح والهدف كما هو",
              _f2_none_ok, rec_none)
        # دورية بساعة محقونة
        clock_t = [1000.0]
        mgr_clock = AutosaveManager(os.path.join(tmp, "خامس.json"),
                                    interval_s=60,
                                    clock=lambda: clock_t[0])
        a = mgr_clock.maybe_save(_project_dict(marker=1))
        clock_t[0] = 1030.0
        b = mgr_clock.maybe_save(_project_dict(marker=2))
        clock_t[0] = 1061.0
        c = mgr_clock.maybe_save(_project_dict(marker=2))
        check("maybe_save: حفظ، ليس موعدًا (30ث متبقية)، حفظ",
              not a["skipped"] and b["skipped"]
              and b["reason"] == "not_due" and b["next_in_s"] == 30.0
              and not c["skipped"] and c["seq"] == 2,
              {"a_seq": a.get("seq"), "b": b, "c_seq": c.get("seq")})
        # خيط دوري حقيقي
        counter = [0]

        def changing():
            counter[0] += 1
            return _project_dict(marker=counter[0])

        mgr_thread = AutosaveManager(os.path.join(tmp, "سادس.json"),
                                     interval_s=0.05, keep=20)
        mgr_thread.start(changing)
        time.sleep(0.4)
        stopped = mgr_thread.stop(timeout=3)
        check("خيط حفظ دوري: حفظات متعددة وإيقاف نظيف",
              mgr_thread.save_count >= 2 and stopped["stopped"]
              and not stopped["running"]
              and mgr_thread.last_error is None,
              {"save_count": mgr_thread.save_count,
               "skip_count": mgr_thread.skip_count})
        measurements["autosave_thread"] = {
            "interval_s": 0.05, "window_s": 0.4,
            "saves": mgr_thread.save_count}
        # أداء حفظ 200 كليب
        mgr_big = AutosaveManager(os.path.join(tmp, "كبير.json"))
        t0 = time.perf_counter()
        r_big = mgr_big.save_now(_project_dict(clips=200, marker=1))
        big_ms = (time.perf_counter() - t0) * 1000
        check("حفظ تلقائي 200 كليب سليم",
              r_big["ok"] and not r_big["skipped"],
              {"ms": round(big_ms, 2), "bytes": r_big["size"]})
        measurements["autosave_200_clips"] = {
            "ms": round(big_ms, 2), "bytes": r_big["size"]}

    passed = sum(1 for r in results if r["ok"])
    return {"ok": passed == len(results), "passed": passed,
            "total": len(results), "results": results,
            "measurements": measurements}


INTEGRATION = """
كيفية الدمج في برنامج.py (لاحقًا، بلا تغيير عقد قائم)
======================================================
1) محمّل كالوحدات القائمة:
     def fine_edit_mod():
         return _load("final_fine_edit",
                      os.path.join(HERE, "تحرير-دقيق-وحفظ.py"))
2) عمليات التحرير: في UiState.edit أضف OPS إلى القائمة البيضاء،
   وفي UiState._apply قبل الفروع القائمة:
     if op in fine_edit_mod().OPS:
         return fine_edit_mod().apply_fine_edit_op(
             self.project, body)
   فيمرّ الناتج على _commit القائم (validate + حفظ ذرّي + .bak +
   تاريخ دائم). إن كان detail["noop"] تخطَّ _commit (لا حفظ/تاريخ).
   لحدود مصدر حقيقية: مرّر body["source_durations"] من ffprobe
   لمصادر الكليبات (add_clip القائم يقيس المدة أصلًا عند الإضافة).
3) اختصارات: بعد سطري patch القائمين:
     HTML, _FINE_KEYS_REPORT = fine_edit_mod().patch_html(HTML)
   JS يستخدم globals القائمة (SEL/TL/editOp/show/api) ويرسل
   {op: ripple|roll|slip|slide, clip_id, delta, edge} إلى /api/edit.
4) حفظ تلقائي: في _Entry أنشئ AutosaveManager(self.path,
   interval_s=60, keep=10)؛ في UiState بعد فتح مشروع:
     entry.autosave.start(lambda: entry.project.to_dict())
   وعند تبديل مشروع أوقف القديم وابدأ الجديد. نقطة HTTP:
     POST /api/autosave {reason?} -> entry.autosave.save_now(
         state.project.to_dict(), reason=body.get("reason","manual"))
     GET  /api/autosave -> entry.autosave.status()
     GET  /api/recovery -> entry.autosave.diagnose()  (بلا تعديل)
     POST /api/recovery {restore:true} -> recover(restore=True)
         ثم entry.reload() ومسح/إعادة بناء التاريخ الدائم لأن
         الحالة المستعادة قد لا تطابق last_hash فيه.
   عند بدء الواجهة: إن كان diagnose()["recommendation"] ==
   "restore_latest_valid" اعرض زر استرداد — لا استعادة صامتة أبدًا.
5) أوامر CLI مقترحة في main() القائمة:
     فحص-استرداد/recovery-check مشروع.json   (تشخيص فقط)
     استرداد/recover مشروع.json --restore    (صريح، مع نسخ التالف)
     حفظ-تلقائي/autosave مشروع.json --once   (نسخة واحدة الآن)
   هذه الوحدة تنفذها أصلًا مستقلة (انظر --help).
حدود الدمج: لا سحب بالمؤشر لأوضاع ripple/roll/slip/slide بعد
(لوحة مفاتيح + API فقط)؛ roll/slide من لوحة المفاتيح على حافة
النهاية فقط (البداية عبر API)؛ all_tracks عبر API فقط؛ J قفزة
‎-2ث لا تشغيل عكسي (قيد متصفح)؛ حدود مصدر الوسائط تحتاج ffprobe
من الدمج وإلا source_limit_known=false في كل نتيجة.
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="تحرير دقيق (ripple/roll/slip/slide) + اختصارات "
                    "+ حفظ تلقائي واسترداد — وحدة دمج لبرنامج.py")
    ap.add_argument("--self-test", action="store_true",
                    help="اختبارات ذاتية شاملة بقياسات رقمية")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("اختصارات", aliases=["shortcuts"],
                   help="قائمة اختصارات لوحة المفاتيح")
    sub.add_parser("دمج", aliases=["integration"],
                   help="كيفية الدمج في برنامج.py وحدوده")
    p = sub.add_parser("فحص-استرداد", aliases=["recovery-check"],
                       help="تشخيص تلف/نسخ بلا أي تعديل")
    p.add_argument("project")
    p = sub.add_parser("استرداد", aliases=["recover"],
                       help="أحدث نسخة سليمة؛ --restore للتنفيذ الفعلي")
    p.add_argument("project")
    p.add_argument("--restore", action="store_true",
                   help="تنفيذ الاستعادة (الافتراضي تقرير فقط)")
    p = sub.add_parser("حفظ-تلقائي", aliases=["autosave"],
                       help="نسخة حفظ تلقائي واحدة الآن من ملف مشروع")
    p.add_argument("project")
    p.add_argument("--keep", type=int, default=10)
    args = ap.parse_args(argv)

    if args.self_test:
        report = run_self_tests()
        for r in report["results"]:
            print(("✓" if r["ok"] else "✗"), r["name"])
            if not r["ok"]:
                print("   ", json.dumps(r["detail"],
                                         ensure_ascii=False)[:400])
        print(json.dumps({"passed": report["passed"],
                          "total": report["total"],
                          "measurements": report["measurements"]},
                         ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1
    if args.cmd in ("اختصارات", "shortcuts"):
        print(shortcut_help_text())
        return 0
    if args.cmd in ("دمج", "integration"):
        print(INTEGRATION)
        return 0
    if args.cmd in ("فحص-استرداد", "recovery-check"):
        diag = AutosaveManager(args.project).diagnose()
        print(json.dumps(diag, ensure_ascii=False, indent=2,
                         default=str))
        return 0 if diag["main"]["ok"] else 1
    if args.cmd in ("استرداد", "recover"):
        report = AutosaveManager(args.project).recover(
            restore=args.restore)
        print(json.dumps(report, ensure_ascii=False, indent=2,
                         default=str))
        return 0 if report["ok"] else 1
    if args.cmd in ("حفظ-تلقائي", "autosave"):
        check = check_project_file(args.project)
        if not check["ok"]:
            print(json.dumps({"ok": False, "main": check},
                             ensure_ascii=False, indent=2))
            return 1
        with open(args.project, encoding="utf-8") as f:
            data = json.load(f)
        result = AutosaveManager(args.project,
                                 keep=args.keep).save_now(
                                     data, reason="cli")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
