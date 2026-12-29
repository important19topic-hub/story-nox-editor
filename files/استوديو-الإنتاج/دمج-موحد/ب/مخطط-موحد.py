#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مخطط-موحد.py — عقد التايملاين الموحد ومحوّل كل أشكال المشاريع الموجودة إليه.

المشكلة قبل الدمج: ثلاث واجهات/أشكال لا تتكلم لغة واحدة:
  واجهة-الاستوديو.py  -> script.json فيه scenes[] بمدد متتابعة
                         (الخادم حُذف في F4؛ الشكل باقٍ كمدخل محوّل فقط)
  مشروع لقطات (قدرات-محلية ClipProject) -> clips[] (start/end داخل المصدر) + تفريغ sentences/proposals
  محرر.py             -> cards[] (start/end + caption/broll)
  نواة-البرنامج.py    -> Project{name, clips[{path,...}], captions, broll, audio}

العقد الموحد (story-nox/timeline@1) الذي تستهلكه الواجهة الموحدة فقط:
{
  "schema": "story-nox/timeline@1",
  "name": str, "width": int, "height": int, "fps": number,
  "duration": seconds,
  "source_shape": str,               # من أين جاء (شفافية، لا تخمين صامت)
  "tracks": [{"id","kind","label","clips":[
      {"id","start","end","label","src"?,"meta":{...}}]}],
  "validation": {"ok": bool, "errors": [...], "warnings": [...]}
}
kind ∈ caption|broll|video|audio|cut|graphics|sfx
كل الأزمنة ثوانٍ على خط زمن الناتج (لا داخل المصدر) بعد التحويل.
"""
from __future__ import annotations
import json, os

SCHEMA = "story-nox/timeline@1"
KINDS = ("caption", "broll", "video", "audio", "cut", "graphics", "sfx")
LABELS = {"caption": "كابشن", "broll": "B-roll", "video": "فيديو",
          "audio": "صوت", "cut": "قص مقترح", "graphics": "جرافيك", "sfx": "مؤثرات"}
# ترتيب العرض الثابت في الواجهة (من الأعلى)
ORDER = ("caption", "graphics", "broll", "video", "audio", "sfx", "cut")


def _clip(cid, start, end, label, src=None, meta=None):
    c = {"id": str(cid), "start": round(float(start), 3),
         "end": round(float(end), 3), "label": str(label or "")}
    if src:
        c["src"] = str(src)
    if meta:
        c["meta"] = {k: v for k, v in meta.items() if v is not None}
    return c


def _tracks(by_kind):
    return [{"id": k, "kind": k, "label": LABELS[k],
             "clips": sorted(by_kind.get(k, []), key=lambda c: (c["start"], c["end"]))}
            for k in ORDER if by_kind.get(k)]


def _finish(name, width, height, fps, by_kind, shape, duration=None):
    clips = [c for v in by_kind.values() for c in v]
    dur = float(duration) if duration else max((c["end"] for c in clips), default=0.0)
    out = {"schema": SCHEMA, "name": str(name or "مشروع"),
           "width": int(width or 1080), "height": int(height or 1920),
           "fps": fps or 24, "duration": round(dur, 3),
           "source_shape": shape, "tracks": _tracks(by_kind)}
    out["validation"] = validate(out)
    return out


def validate(tl):
    """فحص عقد صريح: أخطاء تمنع العرض، تحذيرات تُعرض ولا تمنع."""
    errors, warnings = [], []
    if tl.get("schema") != SCHEMA:
        errors.append(f"schema غير موحد: {tl.get('schema')!r}")
    dur = float(tl.get("duration") or 0)
    if dur <= 0:
        errors.append("duration يجب أن تكون > 0")
    seen = set()
    for tr in tl.get("tracks", []):
        if tr.get("kind") not in KINDS:
            errors.append(f"نوع مسار غير معروف: {tr.get('kind')!r}")
        prev_end = None
        for c in tr.get("clips", []):
            if c["id"] in seen:
                errors.append(f"id مكرر: {c['id']}")
            seen.add(c["id"])
            if c["start"] < 0 or c["end"] <= c["start"]:
                errors.append(f"{tr['kind']}/{c['id']}: حدود غير صالحة "
                              f"{c['start']}..{c['end']}")
            if dur and c["end"] > dur + 0.05:
                warnings.append(f"{tr['kind']}/{c['id']}: ينتهي {c['end']} بعد مدة الناتج {dur}")
            if tr["kind"] == "caption" and prev_end is not None and c["start"] < prev_end - 0.01:
                warnings.append(f"كابشن متداخل عند {c['start']}ث")
            prev_end = max(prev_end or 0, c["end"])
    if not tl.get("tracks"):
        errors.append("لا مسارات")
    return {"ok": not errors, "errors": errors, "warnings": warnings}


# ------------------------------------------------------------------ المحوّلات
def from_unified(d):
    by = {}
    for tr in d.get("tracks", []):
        kind = tr.get("kind") or tr.get("id")
        if kind not in KINDS:
            continue
        for i, c in enumerate(tr.get("clips", [])):
            by.setdefault(kind, []).append(_clip(
                c.get("id") or f"{kind}-{i+1}", c["start"], c["end"],
                c.get("label") or c.get("text"), c.get("src"), c.get("meta")))
    return _finish(d.get("name"), d.get("width"), d.get("height"), d.get("fps"),
                   by, "موحد", d.get("duration"))


def from_scenes(d):
    """عينة-سكربت.json: scenes بمدد متتابعة -> كابشن+جرافيك+مؤثرات+فيديو/صوت كاملان."""
    by, t = {}, 0.0
    for i, s in enumerate(d.get("scenes", [])):
        dur = float(s.get("duration") or 0)
        if dur <= 0:
            continue
        meta = {k: s.get(k) for k in ("keyword", "keyword_color", "motion", "type")}
        by.setdefault("caption", []).append(
            _clip(f"cap-{i+1}", t, t + dur, s.get("text", ""), meta=meta))
        by.setdefault("graphics", []).append(
            _clip(f"gfx-{i+1}", t, t + dur, s.get("type") or s.get("motion") or "مشهد",
                  meta={"motion": s.get("motion")}))
        if s.get("sfx") and s["sfx"] != "none":
            by.setdefault("sfx", []).append(
                _clip(f"sfx-{i+1}", t, min(t + dur, t + 1.0), s["sfx"]))
        t += dur
    by["video"] = [_clip("vid-1", 0, t, "المشاهد")]
    by["audio"] = [_clip("aud-1", 0, t, "سرد + مؤثرات")]
    return _finish(d.get("brand") or "سكربت مشاهد", d.get("width"), d.get("height"),
                   d.get("fps"), by, "scenes", t)


def from_cards(d):
    """مشروع-عينة.json (محرر.py): cards start/end + caption/broll اختياري."""
    by, dur = {}, 0.0
    for i, c in enumerate(d.get("cards", [])):
        a, b = float(c["start"]), float(c["end"])
        dur = max(dur, b)
        if c.get("caption"):
            by.setdefault("caption", []).append(_clip(
                f"cap-{i+1}", a, b, c["caption"],
                meta={"keyword": c.get("keyword"), "note": c.get("note")}))
        if c.get("broll"):
            by.setdefault("broll", []).append(_clip(
                f"br-{i+1}", a, b, "B-roll: " + os.path.basename(c["broll"]),
                src=c["broll"]))
    by["video"] = [_clip("vid-1", 0, dur, os.path.basename(d.get("input", "الخام")),
                         src=d.get("input"))]
    by["audio"] = [_clip("aud-1", 0, dur, "حوار")]
    return _finish("بطاقات محرر", d.get("width"), d.get("height"), d.get("fps"),
                   by, "cards", dur)


def from_clips(d):
    """مشروع لقطات ClipProject: clips بحدود داخل المصدر تُرصّ على الناتج
    مع تداخل انتقال 0.4ث (نفس TRANSITION_S هناك) إن لم يوجد timeline_start."""
    clips = d.get("clips", [])
    trans = float(d.get("transition_s", 0.4))
    by, t = {}, 0.0
    for i, c in enumerate(clips):
        if isinstance(c, str):  # نواة: clips كمسارات فقط، مدة مجهولة -> 2ث افتراضية معلنة
            c = {"path": c, "start": 0, "end": 2, "label": os.path.basename(c),
                 "_assumed_duration": True}
        a, b = float(c.get("start", 0)), float(c.get("end", 0))
        dur = b - a
        if dur <= 0:
            continue
        start = float(c["timeline_start"]) if "timeline_start" in c else t
        by.setdefault("video", []).append(_clip(
            c.get("id") or f"vid-{i+1}", start, start + dur,
            c.get("label") or os.path.basename(c.get("src") or c.get("path", "")),
            src=c.get("src") or c.get("path"),
            meta={"source_start": a, "source_end": b, "color": c.get("color"),
                  "transition": c.get("transition"),
                  "assumed_duration": c.get("_assumed_duration")}))
        t = start + dur - (trans if i < len(clips) - 1 else 0)
    total = float(d.get("total_duration") or t)
    if total > 0:
        by["audio"] = [_clip("aud-1", 0, total, "صوت اللقطات")]
    for i, b in enumerate(d.get("broll", []) or []):
        if isinstance(b, dict) and "start" in b:
            by.setdefault("broll", []).append(_clip(
                f"br-{i+1}", b["start"], b["end"], b.get("label", "B-roll"),
                src=b.get("path") or b.get("src")))
    return _finish(d.get("name"), d.get("width"), d.get("height"), d.get("fps"),
                   by, "clips", total)


def from_transcript(d, proposals=None, duration=None, name="تفريغ وقص"):
    """تفريغ.json sentences + اقتراحات-القص.json -> كابشن/قص/فيديو/صوت."""
    by = {}
    for i, s in enumerate(d.get("sentences", [])):
        by.setdefault("caption", []).append(_clip(
            f"cap-{i+1}", s["start"], s["end"], s.get("text", ""),
            meta={"words": len(s.get("words", [])) or None}))
    for i, p in enumerate(proposals or []):
        by.setdefault("cut", []).append(_clip(
            f"cut-{i+1}", p["start"], p["end"],
            f"قص مقترح: {p.get('type','')}",
            meta={"reason": p.get("reason"), "confidence": p.get("confidence"),
                  "text": p.get("text")}))
    dur = float(duration or max((c["end"] for v in by.values() for c in v), default=0))
    by["video"] = [_clip("vid-1", 0, dur, "الخام")]
    by["audio"] = [_clip("aud-1", 0, dur, "حوار الخام")]
    return _finish(name, 1080, 1920, 24, by, "transcript", dur)


def normalize(d, **kw):
    """نقطة الدخول الوحيدة: يكتشف الشكل من محتواه، ويرفض المجهول صراحة."""
    if not isinstance(d, dict):
        raise ValueError("المخطط يجب أن يكون كائن JSON")
    if d.get("schema") == SCHEMA or "tracks" in d:
        return from_unified(d)
    if "scenes" in d:
        return from_scenes(d)
    if "cards" in d:
        return from_cards(d)
    if "sentences" in d:
        return from_transcript(d, proposals=kw.get("proposals"),
                               duration=kw.get("duration"))
    if "clips" in d:
        return from_clips(d)
    raise ValueError(f"شكل مشروع غير معروف، مفاتيحه: {sorted(d)[:12]}")


def load_file(path, **kw):
    with open(path, encoding="utf-8") as f:
        return normalize(json.load(f), **kw)


if __name__ == "__main__":
    import sys
    tl = load_file(sys.argv[1])
    print(json.dumps(tl, ensure_ascii=False, indent=1))
