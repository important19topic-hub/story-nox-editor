#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نموذج متعدد المسارات — تحسين Prompt01 + Prompt04 على البناء القائم
====================================================================
البناء القائم: نواة-البرنامج.Project قائمة كليبات مسطّحة (main/broll/voice)
وواجهة-تايملاين مسار فيديو تسلسلي واحد + مسارات عرض. الناقص كان هرمية
Project → Timeline → Tracks → Clips قابلة للتبديل والاختبار بمعزل عن
الواجهة والمحرك، مع تداخل وz-order وحفظ JSON دقيق.

هذه الوحدة مستقلة: لا تعدّل أي ملف قائم، وتستورد المشروع القديم
(من_المشروع_القديم) فلا كسر للبيانات الموجودة. الرندر بـffmpeg محلي مجاني:
قماش أساس + تركيب كليبات الفيديو/الصور بترتيب z + مزج كليبات الصوت.
لا ثري دي، لا نشر، لا استهلاك مدفوع.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import tempfile
from dataclasses import dataclass, field

SCHEMA = 1
TRACK_KINDS = ("video", "audio", "caption")
CLIP_KINDS = ("video", "image", "audio", "text")


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


@dataclass
class Clip:
    """كليب على التايملاين: موضعه timeline_start، ومصدره in/out بالثواني."""
    id: str
    kind: str                      # video | image | audio | text
    source: str = ""               # مسار ملف (فارغ للنص)
    timeline_start: float = 0.0
    source_in: float = 0.0
    source_out: float | None = None   # None = حتى نهاية المصدر (يُحسم عند الرندر)
    duration: float | None = None     # للصور/النص، أو تجاوز صريح
    text: str = ""
    opacity: float = 1.0
    gain_db: float = 0.0
    scale: float = 1.0             # نسبة من عرض القماش للتركيب (حجم الكليب فوق الإطار)
    zoom: float = 1.0              # زوم حقيقي 1..3: تكبير وقص من المنتصف، أبعاد الإطار ثابتة

    @property
    def length(self) -> float:
        if self.duration is not None:
            return float(self.duration)
        if self.source_out is not None:
            return float(self.source_out) - float(self.source_in)
        raise ValueError(f"كليب {self.id}: بلا duration ولا source_out — المدة غير محسومة")

    @property
    def timeline_end(self) -> float:
        return float(self.timeline_start) + self.length

    def validate(self) -> list[str]:
        e = []
        if not isinstance(self.id, str) or not self.id.strip():
            e.append(f"clip.id فارغ: {self.id!r}")
        if self.kind not in CLIP_KINDS:
            e.append(f"clip {self.id}: kind غير معروف {self.kind!r}")
        if self.kind in ("video", "image", "audio") and not str(self.source).strip():
            e.append(f"clip {self.id}: source فارغ")
        if self.kind == "text" and not str(self.text).strip():
            e.append(f"clip {self.id}: text فارغ")
        for name in ("timeline_start", "source_in"):
            v = getattr(self, name)
            if not _num(v) or v < 0:
                e.append(f"clip {self.id}: {name} غير صالح {v!r}")
        if self.source_out is not None and (
                not _num(self.source_out) or self.source_out <= self.source_in):
            e.append(f"clip {self.id}: source_out يجب أن يكون بعد source_in")
        if self.duration is not None and (not _num(self.duration) or self.duration <= 0):
            e.append(f"clip {self.id}: duration غير صالح {self.duration!r}")
        if self.duration is None and self.source_out is None and self.kind != "video":
            e.append(f"clip {self.id}: يلزم duration أو source_out")
        if not _num(self.opacity) or not 0.0 <= self.opacity <= 1.0:
            e.append(f"clip {self.id}: opacity خارج [0,1]: {self.opacity!r}")
        if not _num(self.scale) or not 0.05 <= self.scale <= 1.0:
            e.append(f"clip {self.id}: scale خارج [0.05,1]: {self.scale!r}")
        if not _num(self.zoom) or not 1.0 <= self.zoom <= 3.0:
            e.append(f"clip {self.id}: zoom خارج [1,3]: {self.zoom!r}")
        if not _num(self.gain_db) or not -60 <= self.gain_db <= 24:
            e.append(f"clip {self.id}: gain_db خارج [-60,24]: {self.gain_db!r}")
        return e

    def to_dict(self) -> dict:
        return {"id": self.id, "kind": self.kind, "source": self.source,
                "timeline_start": self.timeline_start, "source_in": self.source_in,
                "source_out": self.source_out, "duration": self.duration,
                "text": self.text, "opacity": self.opacity,
                "gain_db": self.gain_db, "scale": self.scale,
                "zoom": self.zoom}

    @classmethod
    def from_dict(cls, d: dict) -> "Clip":
        if not isinstance(d, dict):
            raise ValueError(f"كليب يجب أن يكون كائنًا: {type(d).__name__}")
        known = set(cls.__dataclass_fields__)
        unknown = set(d) - known
        if unknown:
            raise ValueError(f"حقول كليب غير معروفة: {sorted(unknown)}")
        for req in ("id", "kind"):
            if req not in d:
                raise ValueError(f"كليب بلا {req}")
        clip = cls(**d)  # مشروع قديم بلا zoom يأخذ الافتراضي 1 كما هو
        # قيم خارج المدى خطأ واضح عند الفتح، لا قبول صامت (scale=-2 كان يمر)
        for name, lo, hi in (("scale", 0.05, 1.0), ("zoom", 1.0, 3.0)):
            v = getattr(clip, name)
            if not _num(v) or not lo <= v <= hi:
                raise ValueError(
                    f"كليب {clip.id}: {name} خارج المدى [{lo},{hi}]: {v!r} "
                    f"— صحّح القيمة في ملف المشروع ثم أعد الفتح")
        return clip


@dataclass
class Track:
    """مسار: z_order أعلى = فوق في التركيب (للفيديو) / أولوية مزج (للصوت)."""
    id: str
    kind: str                      # video | audio | caption
    z_order: int = 0
    clips: list[Clip] = field(default_factory=list)
    muted: bool = False
    hidden: bool = False

    def validate(self) -> list[str]:
        e = []
        if not str(self.id).strip():
            e.append("track.id فارغ")
        if self.kind not in TRACK_KINDS:
            e.append(f"track {self.id}: kind غير معروف {self.kind!r}")
        if not isinstance(self.z_order, int) or isinstance(self.z_order, bool):
            e.append(f"track {self.id}: z_order يجب أن يكون عددًا صحيحًا")
        ids = [c.id for c in self.clips]
        if len(set(ids)) != len(ids):
            e.append(f"track {self.id}: معرّفات كليبات مكررة {ids}")
        for c in self.clips:
            e += c.validate()
            # توافق نوع الكليب مع المسار يمنع صوتًا على مسار فيديو بصمت
            if self.kind == "audio" and c.kind != "audio":
                e.append(f"track {self.id}: كليب {c.id} نوعه {c.kind} على مسار صوت")
            if self.kind == "video" and c.kind == "audio":
                e.append(f"track {self.id}: كليب صوت {c.id} على مسار فيديو")
            if self.kind == "caption" and c.kind != "text":
                e.append(f"track {self.id}: كليب {c.id} ليس نصًا على مسار كابشن")
        return e

    def overlaps(self) -> list[tuple[str, str, float]]:
        """تداخلات داخل المسار نفسه: (كليب أ، كليب ب، ثواني التداخل)."""
        out, cs = [], sorted(self.clips, key=lambda c: (c.timeline_start, c.id))
        for a, b in zip(cs, cs[1:]):
            try:
                ov = a.timeline_end - b.timeline_start
            except ValueError:
                continue
            if ov > 1e-9:
                out.append((a.id, b.id, round(ov, 6)))
        return out

    def to_dict(self) -> dict:
        return {"id": self.id, "kind": self.kind, "z_order": self.z_order,
                "muted": self.muted, "hidden": self.hidden,
                "clips": [c.to_dict() for c in self.clips]}

    @classmethod
    def from_dict(cls, d: dict) -> "Track":
        if not isinstance(d, dict):
            raise ValueError("مسار يجب أن يكون كائنًا")
        unknown = set(d) - {"id", "kind", "z_order", "muted", "hidden", "clips"}
        if unknown:
            raise ValueError(f"حقول مسار غير معروفة: {sorted(unknown)}")
        return cls(id=d["id"], kind=d["kind"], z_order=d.get("z_order", 0),
                   muted=bool(d.get("muted", False)), hidden=bool(d.get("hidden", False)),
                   clips=[Clip.from_dict(c) for c in d.get("clips", [])])


@dataclass
class Timeline:
    width: int = 720
    height: int = 1280
    fps: int = 24
    tracks: list[Track] = field(default_factory=list)

    @property
    def duration(self) -> float:
        ends = [c.timeline_end for t in self.tracks for c in t.clips
                if c.duration is not None or c.source_out is not None]
        return max(ends) if ends else 0.0

    def sorted_tracks(self) -> list[Track]:
        # حسم تعادل z_order حتميًا بترتيب الإدراج ثم المعرّف — لا غموض تركيب
        return [t for _, t in sorted(enumerate(self.tracks),
                                      key=lambda p: (p[1].z_order, p[0], p[1].id))]

    def clips_at(self, t: float) -> list[tuple[Track, Clip]]:
        """الكليبات النشطة عند لحظة، مرتبة من الأسفل للأعلى (z تصاعدي)."""
        out = []
        for tr in self.sorted_tracks():
            for c in sorted(tr.clips, key=lambda c: (c.timeline_start, c.id)):
                if c.timeline_start <= t < c.timeline_end:
                    out.append((tr, c))
        return out

    def find_clip(self, clip_id: str) -> tuple[Track, Clip] | None:
        for tr in self.tracks:
            for c in tr.clips:
                if c.id == clip_id:
                    return tr, c
        return None

    def remove_clip(self, clip_id: str) -> bool:
        """حذف كليب لا يكسر البنية: المسار يبقى ولو فارغًا، والباقي كما هو."""
        found = self.find_clip(clip_id)
        if not found:
            return False
        found[0].clips.remove(found[1])
        return True

    def remove_track(self, track_id: str) -> bool:
        before = len(self.tracks)
        self.tracks = [t for t in self.tracks if t.id != track_id]
        return len(self.tracks) != before

    def validate(self) -> list[str]:
        e = []
        for name, lo, hi in (("width", 144, 4320), ("height", 144, 4320), ("fps", 1, 120)):
            v = getattr(self, name)
            if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
                e.append(f"timeline.{name} خارج [{lo},{hi}]: {v!r}")
        tids = [t.id for t in self.tracks]
        if len(set(tids)) != len(tids):
            e.append(f"معرّفات مسارات مكررة: {tids}")
        all_ids = [c.id for t in self.tracks for c in t.clips]
        if len(set(all_ids)) != len(all_ids):
            e.append(f"معرّفات كليبات مكررة عبر المسارات: {all_ids}")
        for t in self.tracks:
            e += t.validate()
        return e

    def to_dict(self) -> dict:
        return {"width": self.width, "height": self.height, "fps": self.fps,
                "tracks": [t.to_dict() for t in self.tracks]}

    @classmethod
    def from_dict(cls, d: dict) -> "Timeline":
        if not isinstance(d, dict):
            raise ValueError("timeline يجب أن يكون كائنًا")
        unknown = set(d) - {"width", "height", "fps", "tracks"}
        if unknown:
            raise ValueError(f"حقول timeline غير معروفة: {sorted(unknown)}")
        return cls(width=d.get("width", 720), height=d.get("height", 1280),
                   fps=d.get("fps", 24),
                   tracks=[Track.from_dict(t) for t in d.get("tracks", [])])


@dataclass
class Project:
    name: str
    timeline: Timeline = field(default_factory=Timeline)
    schema: int = SCHEMA

    def validate(self) -> list[str]:
        e = []
        if not isinstance(self.name, str) or not self.name.strip():
            e.append(f"name فارغ: {self.name!r}")
        if self.schema != SCHEMA:
            e.append(f"schema غير مدعوم: {self.schema} (المدعوم {SCHEMA})")
        e += self.timeline.validate()
        if not any(t.clips for t in self.timeline.tracks):
            e.append("مشروع بلا أي كليب")
        return e

    def to_dict(self) -> dict:
        return {"schema": self.schema, "name": self.name,
                "timeline": self.timeline.to_dict()}

    @classmethod
    def from_dict(cls, d: dict) -> "Project":
        if not isinstance(d, dict):
            raise ValueError("المشروع يجب أن يكون كائن JSON")
        unknown = set(d) - {"schema", "name", "timeline"}
        if unknown:
            raise ValueError(f"حقول مشروع غير معروفة: {sorted(unknown)}")
        if "name" not in d or "timeline" not in d:
            raise ValueError("مشروع بلا name/timeline")
        return cls(name=d["name"], timeline=Timeline.from_dict(d["timeline"]),
                   schema=d.get("schema", SCHEMA))

    def save(self, path: str) -> None:
        errors = self.validate()
        if errors:
            raise ValueError("مشروع غير صالح:\n- " + "\n- ".join(errors))
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)  # ذرّي كالنواة القائمة

    @classmethod
    def load(cls, path: str) -> "Project":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))


def من_المشروع_القديم(data: dict) -> Project:
    """محول ترحيل: مشروع نواة-البرنامج المسطّح → هرمية مسارات، بلا فقد.
    main→مسار فيديو z=0 تسلسليًا، broll→مسار فيديو z=10، voice→مسار صوت."""
    tracks = {"main": Track("رئيسي", "video", 0),
              "broll": Track("بي-رول", "video", 10),
              "voice": Track("صوت", "audio", 0)}
    cursor = 0.0
    for i, c in enumerate(data.get("clips", [])):
        if isinstance(c, str):
            c = {"path": c}
        role = c.get("role", "main")
        start, end = float(c.get("start", 0.0)), c.get("end")
        kind = "audio" if role == "voice" else "video"
        clip = Clip(id=f"قديم-{i+1}", kind=kind, source=c["path"],
                    timeline_start=cursor if role == "main" else 0.0,
                    source_in=start,
                    source_out=float(end) if end is not None else None,
                    duration=(float(end) - start) if end is not None else None)
        tracks[role].clips.append(clip)
        if role == "main" and end is not None:
            cursor += float(end) - start
    return Project(name=data.get("name", "مشروع-مرحّل"),
                   timeline=Timeline(tracks=[t for t in tracks.values() if t.clips]))


# ------------------------------------------------------------------- الرندر
def _probe_duration(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise ValueError(f"تعذر فحص المصدر {path}: {out.stderr.strip()[:200]}")
    return float(out.stdout.strip())


def render(project: Project, out_path: str, base_dir: str | None = None) -> dict:
    """رندر تركيبي حقيقي: قماش + overlay بترتيب z + amix للصوت.
    يفحص كل المصادر قبل بدء ffmpeg، ويرندر لملف مؤقت ثم يستبدل ذرّيًا،
    فلا ناتج نصف مكتوب عند فشل (ضعف رُوجع كمهندس أول وأُصلح هنا)."""
    errors = project.validate()
    if errors:
        raise ValueError("مشروع غير صالح:\n- " + "\n- ".join(errors))
    tl = project.timeline
    base_dir = base_dir or os.getcwd()

    def resolve(p: str) -> str:
        return p if os.path.isabs(p) else os.path.join(base_dir, p)

    # حسم مدد كليبات الفيديو المفتوحة النهاية وفحص وجود كل مصدر أولًا
    resolved: dict[str, tuple[str, float]] = {}
    for tr in tl.tracks:
        for c in tr.clips:
            if c.kind == "text":
                continue
            src = resolve(c.source)
            if not os.path.isfile(src):
                raise FileNotFoundError(f"مصدر كليب {c.id} مفقود: {src}")
            length = c.length if (c.duration is not None or c.source_out is not None) \
                else _probe_duration(src) - c.source_in
            if length <= 0:
                raise ValueError(f"كليب {c.id}: مدة محسومة غير موجبة {length}")
            resolved[c.id] = (src, length)
    total = max([c.timeline_start + resolved.get(c.id, (None, c.length))[1]
                 for tr in tl.tracks for c in tr.clips] or [0.0])
    if total <= 0:
        raise ValueError("مدة التايملاين صفر")

    inputs = ["-f", "lavfi", "-t", f"{total:.3f}",
              "-i", f"color=c=black:s={tl.width}x{tl.height}:r={tl.fps}"]
    filters, vlabel, alabels = [], "0:v", []
    idx = 1
    # الفيديو/الصور من الأسفل للأعلى حتى يعلو z الأعلى فعلًا
    for tr in tl.sorted_tracks():
        if tr.kind != "video" or tr.hidden:
            continue
        for c in sorted(tr.clips, key=lambda c: (c.timeline_start, c.id)):
            src, length = resolved[c.id]
            # zoom حقيقي: قص من المنتصف أولًا ثم scale لحجم الكليب فوق
            # الإطار — يعملان معًا وأبعاد الإطار النهائية ثابتة
            zoomcrop = (f"crop='trunc(iw/{c.zoom:.4f}/2)*2':"
                        f"'trunc(ih/{c.zoom:.4f}/2)*2',") if c.zoom > 1.0 else ""
            if c.kind == "image":
                inputs += ["-loop", "1", "-t", f"{length:.3f}", "-i", src]
            else:
                inputs += ["-ss", f"{c.source_in:.3f}", "-t", f"{length:.3f}", "-i", src]
            prep = (f"[{idx}:v]{zoomcrop}scale={int(tl.width*c.scale)}:-2,"
                    f"format=rgba,colorchannelmixer=aa={c.opacity},"
                    f"setpts=PTS+{c.timeline_start:.3f}/TB[v{idx}]")
            filters.append(prep)
            end = c.timeline_start + length
            filters.append(
                f"[{vlabel}][v{idx}]overlay=(W-w)/2:(H-h)/2:"
                f"enable='between(t,{c.timeline_start:.3f},{end:.3f})'[vx{idx}]")
            vlabel = f"vx{idx}"
            idx += 1
    # الصوت: تأخير لكل كليب ثم مزج بلا تطبيع يخنق المستوى
    for tr in tl.sorted_tracks():
        if tr.kind != "audio" or tr.muted:
            continue
        for c in sorted(tr.clips, key=lambda c: (c.timeline_start, c.id)):
            src, length = resolved[c.id]
            inputs += ["-ss", f"{c.source_in:.3f}", "-t", f"{length:.3f}", "-i", src]
            delay = int(c.timeline_start * 1000)
            filters.append(
                f"[{idx}:a]aresample=48000,volume={c.gain_db:.2f}dB,"
                f"adelay={delay}|{delay}[a{idx}]")
            alabels.append(f"a{idx}")
            idx += 1
    if alabels:
        filters.append("".join(f"[{a}]" for a in alabels) +
                       f"amix=inputs={len(alabels)}:duration=longest:normalize=0[aout]")
        amap = "[aout]"
    else:
        filters.append("anullsrc=r=48000:cl=stereo[aout]")
        amap = "[aout]"

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    # المؤقت بجانب الناتج نفسه: /tmp قد يكون نظام ملفات آخر فيفشل
    # os.replace الذرّي بـEXDEV (حدث فعليًا في أول تشغيل عينة)
    out_dir = os.path.dirname(os.path.abspath(out_path))
    with tempfile.TemporaryDirectory(dir=out_dir) as td:
        tmp_out = os.path.join(td, "render.mp4")
        cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
               "-filter_complex", ";".join(filters),
               "-map", f"[{vlabel}]", "-map", amap,
               "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast",
               "-pix_fmt", "yuv420p", "-r", str(tl.fps),
               "-c:a", "aac", "-ar", "48000", tmp_out]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if r.returncode != 0 or not os.path.isfile(tmp_out):
            raise RuntimeError(f"فشل رندر ffmpeg: {r.stderr.strip()[-500:]}")
        os.replace(tmp_out, out_path)
    return {"out": out_path, "expected_duration_s": round(total, 3),
            "actual_duration_s": round(_probe_duration(out_path), 3),
            "tracks": len(tl.tracks),
            "clips": sum(len(t.clips) for t in tl.tracks),
            "z_order": [(t.id, t.z_order) for t in tl.sorted_tracks()]}
