#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نواة برنامج المونتاج — كود الأساس المتين
=========================================
الأساس قبل الزخارف:
- نموذج مشروع واحد (JSON مصدر حقيقة) بتحقق صارم من الحقول.
- سجل مراحل خط المعالجة بترتيب فيديو البناء وبرومبتاته الـ11.
- مكتب إيجنتس: أدوار مسماة، لكل دور مدخلات ومخرجات ومعيار قبول.
- بوابات اعتماد: بطاقة أولى، مراجعة جمل، proof بعد كل تصدير، لا نشر دون إذن.
- أساس محلي مجاني؛ الموصلات اختيارية وبوابة منع استهلاك مدفوع افتراضيًا.

لا ثري دي، لا EffectCraft، لا Claude، لا B Studio.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- نموذج المشروع
REQUIRED_FIELDS = ("name", "clips")
OPTIONAL_FIELDS = ("style", "captions", "broll", "audio", "notes", "export")
STYLES = ("horror_cold", "warm", "bw", "cinematic", "none")
EXPORT_TARGETS = ("youtube", "shorts", "tiktok", "draft")

# إعدادات صوت/كابشن افتراضية — مصدر حقيقة واحد تستهلكه المراحل والبوابات
# (جولة أقوى أ: لا أرقام مبعثرة في سكربتات العينات)
DEFAULT_AUDIO = {"target_lufs": -16.0, "true_peak": -1.5,
                 "sfx_ceiling_lufs": -28.0, "below_voice_db": 12.0,
                 "duck": True}
DEFAULT_CAPTIONS = {"width": 720, "height": 1280, "max_words": 3,
                    "max_chars": 22, "max_group_s": 2.8, "font_scale": 1.0}


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


CLIP_FIELDS = ("path", "start", "end", "role")


@dataclass
class Clip:
    path: str
    start: float = 0.0
    end: float | None = None
    role: str = "main"  # main | broll | voice

    def validate(self) -> list[str]:
        errors = []
        if not isinstance(self.path, str) or not self.path.strip():
            errors.append(f"clip.path فارغ أو غير نصي: {self.path!r}")
        if not _is_number(self.start):
            errors.append(f"clip.start غير رقمي/غير منتهٍ: {self.start!r}")
        elif self.start < 0:
            errors.append(f"clip.start سالب: {self.start}")
        if self.end is not None:
            if not _is_number(self.end):
                errors.append(f"clip.end غير رقمي/غير منتهٍ: {self.end!r}")
            elif _is_number(self.start) and self.end <= self.start:
                errors.append(
                    f"clip.end ({self.end}) يجب أن يكون بعد start ({self.start})")
        if self.role not in ("main", "broll", "voice"):
            errors.append(f"clip.role غير معروف: {self.role}")
        return errors


@dataclass
class Project:
    name: str
    clips: list[Clip] = field(default_factory=list)
    style: str = "horror_cold"
    captions: dict = field(default_factory=dict)
    broll: list[dict] = field(default_factory=list)
    audio: dict = field(default_factory=dict)
    notes: list[dict] = field(default_factory=list)
    export: dict = field(default_factory=lambda: {"targets": ["draft"]})

    @classmethod
    def from_dict(cls, data: dict) -> "Project":
        if not isinstance(data, dict):
            raise ValueError(f"المشروع يجب أن يكون كائن JSON، لا {type(data).__name__}")
        unknown = set(data) - set(REQUIRED_FIELDS) - set(OPTIONAL_FIELDS)
        if unknown:
            raise ValueError(f"حقول مشروع غير معروفة: {sorted(unknown)}")
        missing = [f for f in REQUIRED_FIELDS if f not in data]
        if missing:
            raise ValueError(f"حقول مشروع إلزامية ناقصة: {missing}")
        if not isinstance(data["clips"], list):
            raise ValueError("clips يجب أن تكون قائمة")
        clips = []
        for i, c in enumerate(data["clips"]):
            if isinstance(c, dict):
                bad = set(c) - set(CLIP_FIELDS)
                if bad:
                    raise ValueError(f"clips[{i}] حقول غير معروفة: {sorted(bad)}")
                if "path" not in c:
                    raise ValueError(f"clips[{i}] بلا path")
                clips.append(Clip(**c))
            elif isinstance(c, str):
                clips.append(Clip(path=c))
            else:
                raise ValueError(f"clips[{i}] نوع غير صالح: {type(c).__name__}")
        return cls(name=data["name"], clips=clips,
                   style=data.get("style", "horror_cold"),
                   captions=data.get("captions", {}), broll=data.get("broll", []),
                   audio=data.get("audio", {}), notes=data.get("notes", []),
                   export=data.get("export", {"targets": ["draft"]}))

    @classmethod
    def load(cls, path: str) -> "Project":
        if not os.path.isfile(path):
            raise FileNotFoundError(f"ملف مشروع غير موجود: {path}")
        try:
            with open(path, encoding="utf-8") as f:
                return cls.from_dict(json.load(f))
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON مشروع تالف في {path}: {e}") from e

    def validate(self) -> list[str]:
        errors = []
        if not isinstance(self.name, str) or not self.name.strip():
            errors.append(f"name فارغ أو غير نصي: {self.name!r}")
        if not isinstance(self.clips, list) or not self.clips:
            errors.append("clips فارغة: مشروع بلا مقاطع")
        else:
            for i, clip in enumerate(self.clips):
                if not isinstance(clip, Clip):
                    errors.append(f"clips[{i}] ليس Clip: {type(clip).__name__}")
                else:
                    errors += [f"clips[{i}]: {e}" for e in clip.validate()]
        if self.style not in STYLES:
            errors.append(f"style غير معروف: {self.style} (المتاح: {STYLES})")
        for field_name, value in (("captions", self.captions),
                                  ("audio", self.audio),
                                  ("export", self.export)):
            if not isinstance(value, dict):
                errors.append(f"{field_name} يجب أن يكون كائنًا: {type(value).__name__}")
        for field_name, value in (("broll", self.broll), ("notes", self.notes)):
            if not isinstance(value, list) \
                    or any(not isinstance(x, dict) for x in value):
                errors.append(f"{field_name} يجب أن تكون قائمة كائنات")
        if isinstance(self.export, dict):
            targets = self.export.get("targets", [])
            if not isinstance(targets, list) or not targets:
                errors.append("export.targets فارغة أو غير قائمة")
            else:
                for target in targets:
                    if target not in EXPORT_TARGETS:
                        errors.append(f"export target غير معروف: {target}")
                if len(set(targets)) != len(targets):
                    errors.append(f"export.targets مكررة: {targets}")
        if isinstance(self.captions, dict):
            for key, lo, hi in (("font_size", 12, 200), ("max_words", 1, 5),
                                ("max_chars", 8, 40), ("max_group_s", 0.5, 6),
                                ("font_scale", 0.6, 1.6), ("width", 144, 4320),
                                ("height", 144, 4320), ("margin_v_px", 0, 2000),
                                ("margin_l_px", 0, 1000),
                                ("margin_r_px", 0, 1000)):
                if key in self.captions and (not _is_number(self.captions[key])
                                             or not lo <= self.captions[key] <= hi):
                    errors.append(
                        f"captions.{key} خارج [{lo},{hi}]: {self.captions[key]!r}")
        if isinstance(self.audio, dict):
            for key, lo, hi in (("target_lufs", -40, -6), ("true_peak", -9, -0.3),
                                ("sfx_ceiling_lufs", -45, -12),
                                ("below_voice_db", 0, 24)):
                if key in self.audio and (not _is_number(self.audio[key])
                                          or not lo <= self.audio[key] <= hi):
                    errors.append(f"audio.{key} خارج [{lo},{hi}]: {self.audio[key]!r}")
            if "duck" in self.audio and not isinstance(self.audio["duck"], bool):
                errors.append(f"audio.duck يجب أن يكون bool: {self.audio['duck']!r}")
        if isinstance(self.notes, list):
            for note in self.notes:
                if not isinstance(note, dict) \
                        or "time" not in note or "text" not in note:
                    errors.append(f"ملاحظة ناقصة time/text: {note}")
                elif not _is_number(note["time"]) or note["time"] < 0 \
                        or not isinstance(note["text"], str):
                    errors.append(f"ملاحظة غير صالحة القيم: {note}")
        if isinstance(self.broll, list):
            for i, item in enumerate(self.broll):
                if isinstance(item, dict):
                    for key in ("start", "end"):
                        if key in item and (not _is_number(item[key])
                                            or item[key] < 0):
                            errors.append(f"broll[{i}].{key} غير صالح: {item[key]!r}")
                    if _is_number(item.get("start")) and _is_number(item.get("end")) \
                            and item["end"] <= item["start"]:
                        errors.append(f"broll[{i}] end قبل start")
        return errors

    def audio_config(self) -> dict:
        """إعداد صوت مدمج بالافتراضي — ما تقرأه مرحلة الصوت وبوابتها."""
        return {**DEFAULT_AUDIO,
                **(self.audio if isinstance(self.audio, dict) else {})}

    def caption_config(self) -> dict:
        """إعداد كابشن مدمج بالافتراضي — ما تقرأه مرحلة الكابشن وبوابتها."""
        return {**DEFAULT_CAPTIONS,
                **(self.captions if isinstance(self.captions, dict) else {})}

    def to_dict(self) -> dict:
        return {"name": self.name,
                "clips": [vars(c) for c in self.clips],
                "style": self.style, "captions": self.captions,
                "broll": self.broll, "audio": self.audio,
                "notes": self.notes, "export": self.export}

    def save(self, path: str) -> None:
        errors = self.validate()
        if errors:
            raise ValueError("مشروع غير صالح:\n- " + "\n- ".join(errors))
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)  # ذرّي: لا مشروع نصف مكتوب عند انقطاع


# ---------------------------------------------------------------- مراحل خط المعالجة
@dataclass(frozen=True)
class Stage:
    key: str
    title: str
    owner: str          # دور الإيجنت المسؤول
    inputs: tuple
    outputs: tuple
    gate: str           # بوابة اعتماد أو ""


PIPELINE: tuple[Stage, ...] = (
    Stage("ingest", "استلام الخام وتسجيل المشروع", "manager",
          ("raw_files",), ("project.json",), ""),
    Stage("transcribe", "تفريغ كلام عربي محلي بكلمات موقوتة", "captions",
          ("project.json",), ("transcript.json",), ""),
    Stage("sentence_review", "كشف مكرر ومتعثر وصمت واقتراح قص", "lead_editor",
          ("transcript.json",), ("cut_suggestions.json",),
          "مراجعة بشرية: لا حذف آلي"),
    Stage("rough_cut", "قص أولي وإبقاء آخر محاولة صحيحة", "lead_editor",
          ("cut_suggestions.json",), ("rough_cut.mp4",), "اعتماد البطاقة الأولى"),
    Stage("audio", "تنظيف صوت وتطبيع ومؤثرات حسب الستايل", "sound",
          ("rough_cut.mp4",), ("audio_mix.wav",), ""),
    Stage("captions", "كابشن عربي متحرك من التفريغ", "captions",
          ("transcript.json",), ("captions.ass",), "فحص منطقة آمنة ومقاس هاتف"),
    Stage("broll", "B-roll فوق الخام بعيدًا عن الوجه والكابشن", "framing_broll",
          ("rough_cut.mp4",), ("broll_plan.json",), ""),
    Stage("color_frame", "تلوين ستايل واحد وAuto Frame", "color",
          ("rough_cut.mp4",), ("graded.mp4",), "قبل/بعد"),
    Stage("motion", "موشن بسيط وانتقالات مكتبة بلا ثري دي", "motion",
          ("graded.mp4",), ("motion.mp4",), ""),
    Stage("proof", "فحص proof بعد كل تصدير", "proof",
          ("motion.mp4",), ("proof.json",), "pass إلزامي قبل التسليم"),
    Stage("export", "تصدير منصات", "publisher",
          ("proof.json",), ("exports/",), "لا نشر دون إذن صريح"),
)


# ---------------------------------------------------------------- مكتب الإيجنتس
@dataclass(frozen=True)
class AgentRole:
    key: str
    title: str
    playbook: str
    acceptance: str


AGENT_OFFICE: tuple[AgentRole, ...] = (
    AgentRole("manager", "مدير الإنتاج",
              "يعيّن الأدوار ويوزّع المراحل ويحفظ حالة المشروع",
              "كل مرحلة لها مسؤول ومخرج وبوابة"),
    AgentRole("lead_editor", "الإيجنت المحرر (قائد المونتاج)",
              "قص صمت ومكرر ومتعثر، إبقاء آخر محاولة، وصلات قصيرة",
              "لا حذف آلي؛ اقتراح بسبب وثقة ومراجعة"),
    AgentRole("framing_broll", "فريمينج وB-roll",
              "تأطير آمن ولقطات مساندة من مكتبة موثقة الترخيص",
              "B-roll بعيد عن الوجه والكابشن"),
    AgentRole("captions", "كابشن وفونت",
              "تفريغ محلي وقاموس مصطلحات وكابشن كلمة بكلمة",
              "فونت عربي أصيل، لا قصّ، مقاس هاتف"),
    AgentRole("color", "لون وإضاءة",
              "ستايل واحد محفوظ وقبل/بعد وAuto Frame",
              "لا دمج ستايلات"),
    AgentRole("motion", "موشن وانتقالات",
              "عنوان حركي وانتقالات مكتبة بسيطة بلا ثري دي",
              "حركة تخدم المعنى، لا جرافيك ثابت"),
    AgentRole("sound", "ساوند ديزاين",
              "تنظيف وتطبيع ومؤثرات تحت الحوار، صمت قبل الضربة",
              "لا صوت صاخب يغطي الكلام، قياس LUFS/ذروة"),
    AgentRole("script", "سكربت وخطاف",
              "خطاف من قلب القصة وبنية تصعيد",
              "أول مفاجأة مبكرة بلا حرق نهاية"),
    AgentRole("thumbnail", "صور مصغرة وأغلفة",
              "خلفية من الحدث ونص مقروء",
              "مقروء على الهاتف"),
    AgentRole("proof", "مراجعة جودة وproof",
              "فحص بعد كل تصدير ومقارنة ورفض السيئ",
              "إعادة أي لقطة تحت 6 من 10"),
    AgentRole("publisher", "نشر وأرقام",
              "تصدير منصات ومتابعة أرقام موثقة",
              "لا نشر دون إذن صريح"),
)

ROLES = {r.key: r for r in AGENT_OFFICE}
STAGE_KEYS = tuple(s.key for s in PIPELINE)


def validate_pipeline() -> list[str]:
    """فحص ذاتي لبنية الخط ومكتب الإيجنتس — يُستدعى عند الإقلاع والاختبار."""
    errors = []
    if len(set(STAGE_KEYS)) != len(STAGE_KEYS):
        errors.append("مفاتيح مراحل مكررة")
    if len({r.key for r in AGENT_OFFICE}) != len(AGENT_OFFICE):
        errors.append("مفاتيح أدوار مكررة")
    for s in PIPELINE:
        if s.owner not in ROLES:
            errors.append(f"مرحلة {s.key} مسؤولها غير موجود: {s.owner}")
        if not s.inputs or not s.outputs:
            errors.append(f"مرحلة {s.key} بلا مدخلات/مخرجات معلنة")
    if "proof" in STAGE_KEYS and "export" in STAGE_KEYS \
            and STAGE_KEYS.index("proof") > STAGE_KEYS.index("export"):
        errors.append("proof يجب أن يسبق export")
    if not any("لا نشر" in s.gate for s in PIPELINE):
        errors.append("بوابة «لا نشر دون إذن» مفقودة")
    if not any("لا حذف آلي" in s.gate for s in PIPELINE):
        errors.append("بوابة «لا حذف آلي» مفقودة")
    return errors


def next_stage(completed) -> str | None:
    """أول مرحلة غير مكتملة بترتيب الخط (لاستئناف العمل من حيث توقف)."""
    done = set(completed or ())
    unknown = done - set(STAGE_KEYS)
    if unknown:
        raise ValueError(f"مراحل مكتملة غير معروفة: {sorted(unknown)}")
    for key in STAGE_KEYS:
        if key not in done:
            return key
    return None


def pipeline_report() -> dict:
    return {
        "stages": [{"key": s.key, "title": s.title, "owner": s.owner,
                    "owner_title": ROLES[s.owner].title,
                    "inputs": list(s.inputs), "outputs": list(s.outputs),
                    "gate": s.gate} for s in PIPELINE],
        "agents": [{"key": r.key, "title": r.title, "playbook": r.playbook,
                    "acceptance": r.acceptance} for r in AGENT_OFFICE],
        "rules": [
            "أساس محلي مجاني أولًا؛ الموصلات اختيارية",
            "Runway احتياطي: لا استهلاك مدفوع دون إذن صريح",
            "لا ثري دي، لا EffectCraft، لا Claude، لا B Studio",
            "proof إلزامي بعد كل تصدير",
            "لا حذف آلي للجمل؛ اقتراح ومراجعة",
            "لا نشر دون إذن صريح",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(pipeline_report(), ensure_ascii=False, indent=2))
