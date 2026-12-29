#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مخطط مشروع موحّد واحد — دمج-موحد/أ
====================================
يجمع في وثيقة JSON واحدة ما كان مبعثرًا:
- النموذج الهرمي (تحسين-مكتبة/أ): Project→Timeline→Tracks→Clips،
  ومنه مسار كابشن نصي كان يُحفظ ولا يُرندر (فجوة موثقة في خارطة-بناء/أ).
- حقول نواة-البرنامج المسطّحة: style/captions/audio/export/notes/broll
  وافتراضياتها (مصدر حقيقة واحد، لا أرقام مبعثرة).
- طبقة نظام البرومبتات الـ16: سجل مرجعي + طلبات تعديل + موافقات،
  لا نسخ للنصوص (المرجع طبقة-نظام-البرومبتات.py يبقى المصدر).
- مواصفة قواعد المنزل (خارطة-بناء/ج) وprovenance للمحولات القديمة.

لا يعدّل أي ملف قائم؛ يستورد الوحدات القائمة قراءةً عبر importlib.
لا ثري دي، لا نشر، لا استهلاك مدفوع.
"""
from __future__ import annotations

import importlib.util
import json
import os
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))  # استوديو-الإنتاج/
SCHEMA = "story-nox-unified/2"


def _load(name: str, *parts: str):
    path = os.path.join(STUDIO, *parts)
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"تعذر تحميل وحدة قائمة: {path}")
    mod = importlib.util.module_from_spec(spec)
    import sys; sys.modules[name] = mod  # dataclasses تحتاج الوحدة مسجلة
    spec.loader.exec_module(mod)
    return mod


# الوحدات القائمة — تُحمَّل مرة واحدة وتُعاد كمراجع للطبقات الأخرى
core = _load("dmj_core", "نواة-البرنامج.py")                    # نواة مسطّحة + خط + مكتب
engine = _load("dmj_engine", "محرك-داخلي.py")                  # Pipeline/proof/بوابات
prompts16 = _load("dmj_prompts16", "طبقة-نظام-البرومبتات.py")  # 16 برومبتًا/16 إيجنت
hier = _load("dmj_hier", "تحسين-مكتبة", "أ", "نموذج-متعدد-المسارات.py")  # هرمي + رندر

FIELDS = ("schema", "name", "timeline", "style", "captions", "audio",
          "export", "notes", "broll", "house_spec", "edit_requests",
          "approvals", "provenance")


@dataclass
class UnifiedProject:
    """المشروع الموحّد: هرمي التايملاين + إعدادات النواة + طبقة البرومبتات."""
    name: str
    timeline: object = field(default_factory=hier.Timeline)
    style: str = "horror_cold"
    captions: dict = field(default_factory=dict)
    audio: dict = field(default_factory=dict)
    export: dict = field(default_factory=lambda: {"targets": ["draft"]})
    notes: list = field(default_factory=list)
    broll: list = field(default_factory=list)
    house_spec: dict = field(default_factory=dict)      # مواصفة قواعد المنزل
    edit_requests: list = field(default_factory=list)   # Ask for an edit
    approvals: dict = field(default_factory=dict)       # موافقة هاتف/نشر
    provenance: dict = field(default_factory=dict)      # أصل التحويل وخسائره
    schema: str = SCHEMA

    # ---------------------------------------------------------- إعدادات مدمجة
    def caption_config(self) -> dict:
        """افتراضيات النواة + تجاوز المشروع؛ أبعاد التايملاين تحسم PlayRes."""
        cfg = {**core.DEFAULT_CAPTIONS, **(self.captions or {})}
        cfg["width"], cfg["height"] = self.timeline.width, self.timeline.height
        return cfg

    def audio_config(self) -> dict:
        return {**core.DEFAULT_AUDIO, **(self.audio or {})}

    def caption_clips(self) -> list:
        """كليبات الكابشن النصية من كل مسارات caption الظاهرة، مرتبة زمنيًا."""
        out = []
        for tr in self.timeline.sorted_tracks():
            if tr.kind == "caption" and not tr.hidden:
                out += sorted(tr.clips, key=lambda c: (c.timeline_start, c.id))
        return sorted(out, key=lambda c: (c.timeline_start, c.id))

    # ---------------------------------------------------------- تحقق
    def validate(self) -> list[str]:
        e: list[str] = []
        if self.schema != SCHEMA:
            e.append(f"schema غير مدعوم: {self.schema!r} (المدعوم {SCHEMA})")
        if not isinstance(self.name, str) or not self.name.strip():
            e.append(f"name فارغ: {self.name!r}")
        # هرمي: تفويض كامل للنموذج القائم (مسارات/كليبات/z/توافق أنواع)
        e += [f"timeline: {x}" for x in self.timeline.validate()]
        if not any(t.clips for t in self.timeline.tracks):
            e.append("مشروع بلا أي كليب")
        # حقول النواة: إعادة استخدام تحققها ببناء مشروع مسطّح وهمي بكليب واحد
        probe = core.Project(
            name=self.name if isinstance(self.name, str) and self.name.strip() else "x",
            clips=[core.Clip(path="probe")], style=self.style,
            captions=self.captions, audio=self.audio, export=self.export,
            notes=self.notes, broll=self.broll)
        e += [x for x in probe.validate()
              if not x.startswith(("name", "clips"))]
        # طبقة البرومبتات: طلبات التعديل صالحة الشكل
        for i, r in enumerate(self.edit_requests or []):
            if not isinstance(r, dict) or not str(r.get("text", "")).strip():
                e.append(f"edit_requests[{i}] بلا text")
            elif r.get("status", "open") not in ("open", "done", "rejected"):
                e.append(f"edit_requests[{i}].status غير معروف: {r.get('status')}")
        # كابشن: تداخل كليبات النص على مسار واحد = غموض عرض، يُرفض صراحة
        for tr in self.timeline.tracks:
            if tr.kind == "caption":
                for a, b, ov in tr.overlaps():
                    e.append(f"كابشن متداخل على {tr.id}: {a}×{b} بمقدار {ov}ث")
        # نشر: لا هدف نشر بلا موافقة صريحة مسجلة (بوابة النواة والبرومبت 12/16)
        targets = (self.export or {}).get("targets", [])
        if any(t != "draft" for t in targets) \
                and not (self.approvals or {}).get("publish_permission"):
            e.append("export لهدف نشر بلا approvals.publish_permission صريح")
        return e

    # ---------------------------------------------------------- تسلسل
    def to_dict(self) -> dict:
        return {"schema": self.schema, "name": self.name,
                "timeline": self.timeline.to_dict(), "style": self.style,
                "captions": self.captions, "audio": self.audio,
                "export": self.export, "notes": self.notes,
                "broll": self.broll, "house_spec": self.house_spec,
                "edit_requests": self.edit_requests,
                "approvals": self.approvals, "provenance": self.provenance}

    @classmethod
    def from_dict(cls, d: dict) -> "UnifiedProject":
        if not isinstance(d, dict):
            raise ValueError("المشروع الموحّد يجب أن يكون كائن JSON")
        unknown = set(d) - set(FIELDS)
        if unknown:  # لا ابتلاع صامت لحقول مستقبلية/خاطئة
            raise ValueError(f"حقول مشروع موحّد غير معروفة: {sorted(unknown)}")
        if "name" not in d or "timeline" not in d:
            raise ValueError("مشروع موحّد بلا name/timeline")
        return cls(name=d["name"],
                   timeline=hier.Timeline.from_dict(d["timeline"]),
                   style=d.get("style", "horror_cold"),
                   captions=d.get("captions", {}), audio=d.get("audio", {}),
                   export=d.get("export", {"targets": ["draft"]}),
                   notes=d.get("notes", []), broll=d.get("broll", []),
                   house_spec=d.get("house_spec", {}),
                   edit_requests=d.get("edit_requests", []),
                   approvals=d.get("approvals", {}),
                   provenance=d.get("provenance", {}),
                   schema=d.get("schema", SCHEMA))

    def save(self, path: str) -> None:
        errors = self.validate()
        if errors:
            raise ValueError("مشروع موحّد غير صالح:\n- " + "\n- ".join(errors))
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)  # ذرّي كالنواة والهرمي

    @classmethod
    def load(cls, path: str) -> "UnifiedProject":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))


def prompt_layer_summary() -> dict:
    """ملخص طبقة الـ16 كما هي من مصدرها — بلا نسخ قد يتباعد."""
    reg = prompts16.registry()
    return {"prompts": len(reg["prompts"]), "agents": len(reg["agents"]),
            "playbook_steps": len(reg["playbook"]), "skills": len(reg["skills"]),
            "job": reg["job_description"]["المسمى"]}


if __name__ == "__main__":
    print(json.dumps({"schema": SCHEMA, "prompt_layer": prompt_layer_summary(),
                      "core_stages": len(core.PIPELINE),
                      "core_agents": len(core.AGENT_OFFICE)},
                     ensure_ascii=False, indent=2))
