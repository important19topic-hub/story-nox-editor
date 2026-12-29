#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محولات المخططات القديمة → المخطط الموحّد — دمج-موحد/أ
========================================================
المخططات القائمة في الاستوديو (مفحوصة من ملفاتها الفعلية):
1. موحّد أصلًا            story-nox-unified/2
2. هرمي schema=1          تحسين-مكتبة/أ وخارطة-بناء/أ (timeline/tracks)
3. نواة مسطّحة            نواة-البرنامج (name/clips بـpath/role)
4. محرر بطاقات            عينة-المحرر (input/cards بـcaption/keyword/broll)
5. تدريب كليبات src       مشاريع/تدريب-الإيجنت (clips بـsrc/start/end)
6. مشاهد نصية             قوالب/قالب-قصة وعينة-سكربت (scenes بـtext/keyword)
7. مشاهد جرافيك           تحسين-مكتبة/ب وخارطة-بناء/ب (scenes بلا نص)
8. مشروع قواعد منزل       خارطة-بناء/ج (مشروع/مواصفة)

قاعدة: لا فقد صامت — الأصل كاملًا في provenance.legacy، وكل افتراض
أو خسارة في warnings. مخطط غير معروف = خطأ صريح بأسبابه.
"""
from __future__ import annotations

import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    import sys; sys.modules[name] = mod  # dataclasses تحتاج الوحدة مسجلة
    spec.loader.exec_module(mod)
    return mod


schema = _load("dmj_schema", "مخطط-موحد.py")
hier, UnifiedProject = schema.hier, schema.UnifiedProject


def _highlight(text: str, keyword: str | None) -> str:
    if keyword and keyword in text and f"**{keyword}**" not in text:
        return text.replace(keyword, f"**{keyword}**", 1)
    return text


def _finish(project, kind, data, warnings):
    project.provenance = {**project.provenance, "converted_from": kind,
                          "warnings": warnings, "legacy": data}
    return {"project": project, "kind": kind, "warnings": warnings,
            "errors": project.validate()}


def detect(data) -> str:
    if not isinstance(data, dict):
        return "unknown"
    if data.get("schema") == schema.SCHEMA:
        return "unified"
    if isinstance(data.get("timeline"), dict):
        return "hierarchical-1"
    if "input" in data and isinstance(data.get("cards"), list):
        return "editor-cards"
    if isinstance(data.get("clips"), list) and data["clips"] and \
            isinstance(data["clips"][0], dict) and "src" in data["clips"][0]:
        return "training-src"
    if isinstance(data.get("clips"), list) and "name" in data:
        return "core-flat"
    if isinstance(data.get("scenes"), list):
        return "scenes-text" if any(s.get("text") for s in data["scenes"]
                                    if isinstance(s, dict)) else "scenes-graphic"
    if "مشروع" in data and "مواصفة" in data:
        return "house-spec"
    return "unknown"


def convert(data: dict) -> dict:
    kind = detect(data)
    if kind == "unknown":
        raise ValueError(f"مخطط قديم غير معروف، مفاتيحه: {sorted(data) if isinstance(data, dict) else type(data).__name__}")
    w: list[str] = []

    if kind == "unified":
        return _finish(UnifiedProject.from_dict(data), kind, data, w)

    if kind == "hierarchical-1":
        old = hier.Project.from_dict(data)
        return _finish(UnifiedProject(name=old.name, timeline=old.timeline),
                       kind, data, w)

    if kind == "core-flat":
        old = hier.من_المشروع_القديم(data)  # محول الهرمي القائم، لا إعادة اختراع
        p = UnifiedProject(
            name=data.get("name", old.name), timeline=old.timeline,
            style=data.get("style", "horror_cold"),
            captions=data.get("captions", {}), audio=data.get("audio", {}),
            export=data.get("export", {"targets": ["draft"]}),
            notes=data.get("notes", []), broll=data.get("broll", []))
        if p.broll:
            w.append("broll النواة بقي حقلًا وصفيًا ولم يتحول كليبات مسار "
                     "(لا توقيتات عرض مضمونة فيه)")
        return _finish(p, kind, data, w)

    if kind == "editor-cards":
        cards = data["cards"]
        total = max((float(c.get("end", 0)) for c in cards), default=0.0)
        main = hier.Track("رئيسي", "video", 0, [hier.Clip(
            id="خام-1", kind="video", source=data["input"],
            timeline_start=0.0, source_in=0.0, duration=total or None,
            source_out=total or None)])
        cap = hier.Track("كابشن", "caption", 20, [hier.Clip(
            id=f"بطاقة-{i+1}", kind="text",
            text=_highlight(c.get("caption", ""), c.get("keyword")),
            timeline_start=float(c.get("start", 0)),
            duration=float(c["end"]) - float(c["start"]))
            for i, c in enumerate(cards) if c.get("caption")])
        tracks = [main, cap]
        broll = [hier.Clip(id=f"بيرول-{i+1}", kind="image", source=c["broll"],
                           timeline_start=float(c.get("start", 0)),
                           duration=float(c["end"]) - float(c["start"]),
                           scale=0.6)
                 for i, c in enumerate(cards) if c.get("broll")]
        if broll:
            tracks.append(hier.Track("بي-رول", "video", 10, broll))
        tl = hier.Timeline(width=int(data.get("width", 720)),
                           height=int(data.get("height", 1280)),
                           fps=int(data.get("fps", 24)), tracks=tracks)
        notes = [{"time": float(c.get("start", 0)), "text": c["note"]}
                 for c in cards if c.get("note")]
        if data.get("silence"):
            w.append("إعداد silence بقي في provenance.legacy؛ قص الصمت "
                     "مرحلة خط لا حقل مشروع موحّد بعد")
        return _finish(UnifiedProject(name=data.get("name", "مشروع-بطاقات"),
                                      timeline=tl, notes=notes),
                       kind, data, w)

    if kind == "training-src":
        clips, cursor = [], 0.0
        for i, c in enumerate(data["clips"]):
            start, end = float(c.get("start", 0)), float(c.get("end", 0))
            length = end - start if end > start else 2.5
            clips.append(hier.Clip(id=f"تدريب-{i+1}", kind="video",
                                   source=c["src"], timeline_start=cursor,
                                   source_in=start, source_out=start + length,
                                   duration=length))
            cursor += length
        w.append("كليبات src رُتبت تسلسليًا على التايملاين (الأصل بلا "
                 "timeline_start؛ start/end فُسرا نافذة مصدر)")
        tl = hier.Timeline(width=int(data.get("width", 720)),
                           height=int(data.get("height", 1280)),
                           fps=int(data.get("fps", 24)),
                           tracks=[hier.Track("رئيسي", "video", 0, clips)])
        style = "horror_cold" if any(c.get("color") == "رعب-بارد"
                                      for c in data["clips"]) else "none"
        return _finish(UnifiedProject(name=data.get("name", "تدريب"),
                                      timeline=tl, style=style), kind, data, w)

    if kind in ("scenes-text", "scenes-graphic"):
        cap_clips, notes, cursor = [], [], 0.0
        for i, s in enumerate(data["scenes"]):
            dur = float(s.get("duration", 3.0))
            text = s.get("text") or s.get("type", "")
            if kind == "scenes-graphic":
                w.append(f"مشهد {i+1} بلا نص: نوعه «{text}» صار كابشن "
                         "وصفيًا مؤقتًا لا نص سرد")
            cap_clips.append(hier.Clip(
                id=f"مشهد-{i+1}", kind="text",
                text=_highlight(text, s.get("keyword")),
                timeline_start=cursor, duration=dur))
            notes.append({"time": cursor,
                          "text": f"مشهد {s.get('type','?')} "
                                  f"motion={s.get('motion','-')} "
                                  f"sfx={s.get('sfx','-')}"})
            cursor += dur
        tl = hier.Timeline(width=int(data.get("width", 720)),
                           height=int(data.get("height", 1280)),
                           fps=int(data.get("fps", 24)),
                           tracks=[hier.Track("كابشن", "caption", 20, cap_clips)])
        w.append("مشاهد بلا خام: التايملاين قماش أسود + كابشن حتى يُرفق خام")
        return _finish(UnifiedProject(name=data.get("brand", "مشروع-مشاهد"),
                                      timeline=tl, notes=notes), kind, data, w)

    if kind == "house-spec":
        p = UnifiedProject(name=data["مشروع"], house_spec=data["مواصفة"],
                           timeline=hier.Timeline())
        w.append("مشروع قواعد منزل بلا كليبات: المواصفة محفوظة والتحقق "
                 "سيعترض حتى يُرفق خام/تايملاين — لا اختراع محتوى")
        return _finish(p, kind, data, w)

    raise AssertionError(kind)  # لا يصل هنا


def convert_file(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return convert(json.load(f))
