#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سجل تكرارات No-Rush — تحسين Prompt02 على البناء القائم
=========================================================
القائم عنده proof وبطاقات تقييم متفرقة لكل جولة، لكن لا سجل موحد يقارن
كل تكرار بمعايير معلنة ويحتفظ بالفشل كما يحتفظ بالنجاح. هذه الوحدة:
- معايير قابلة للقياس (مدة/أبعاد/وجود صوت/حجم) تُفحص فعليًا بـffprobe.
- كل تكرار يُسجَّل سطر JSONL: المعايير، نتيجة كل معيار، الحكم، والملاحظة.
- مقارنة تكرارين: ما تحسّن وما تراجع، لا مجرد «نجح».
- الفشل يُسجَّل أيضًا (ملف مفقود/رندر فاشل) فلا يضيع درسه.
"""
from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

RIYADH = timezone(timedelta(hours=3))


@dataclass
class Criteria:
    duration_s: float | None = None
    duration_tol_s: float = 0.35
    width: int | None = None
    height: int | None = None
    require_audio: bool = True
    min_size_bytes: int = 10_000

    def to_dict(self) -> dict:
        return vars(self)


def probe(path: str) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_type,width,height",
         "-of", "json", path], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:300] or "ffprobe فشل")
    d = json.loads(r.stdout)
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video"), {})
    return {"duration_s": float(d["format"]["duration"]),
            "size_bytes": int(d["format"].get("size", 0)),
            "width": v.get("width"), "height": v.get("height"),
            "has_audio": any(s["codec_type"] == "audio"
                             for s in d.get("streams", []))}


def evaluate(path: str, criteria: Criteria) -> dict:
    """فحص فعلي ضد المعايير؛ كل معيار بنتيجته وقيمته المقاسة."""
    checks = []
    if not os.path.isfile(path):
        return {"ok": False, "measured": {},
                "checks": [{"criterion": "exists", "ok": False,
                            "measured": None, "expected": "ملف موجود"}]}
    m = probe(path)
    def add(name, ok, measured, expected):
        checks.append({"criterion": name, "ok": bool(ok),
                       "measured": measured, "expected": expected})
    if criteria.duration_s is not None:
        add("duration_s",
            abs(m["duration_s"] - criteria.duration_s) <= criteria.duration_tol_s,
            round(m["duration_s"], 3),
            f"{criteria.duration_s}±{criteria.duration_tol_s}")
    if criteria.width is not None:
        add("width", m["width"] == criteria.width, m["width"], criteria.width)
    if criteria.height is not None:
        add("height", m["height"] == criteria.height, m["height"], criteria.height)
    if criteria.require_audio:
        add("audio", m["has_audio"], m["has_audio"], True)
    add("min_size_bytes", m["size_bytes"] >= criteria.min_size_bytes,
        m["size_bytes"], f">={criteria.min_size_bytes}")
    return {"ok": all(c["ok"] for c in checks), "measured": m, "checks": checks}


@dataclass
class IterationLog:
    path: str
    entries: list = field(default_factory=list)

    def __post_init__(self):
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.entries = [json.loads(line) for line in f if line.strip()]

    def record(self, label: str, output_path: str, criteria: Criteria,
               note: str = "", failure: str = "") -> dict:
        """يسجّل تكرارًا: ناتج يُقيَّم، أو فشل صريح بلا ناتج."""
        if failure:
            result = {"ok": False, "measured": {},
                      "checks": [{"criterion": "render", "ok": False,
                                  "measured": failure, "expected": "رندر ناجح"}]}
        else:
            result = evaluate(output_path, criteria)
        entry = {"iteration": len(self.entries) + 1, "label": label,
                 "at_riyadh": datetime.now(RIYADH).isoformat(timespec="seconds"),
                 "output": output_path, "criteria": criteria.to_dict(),
                 "ok": result["ok"], "measured": result["measured"],
                 "checks": result["checks"], "note": note}
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.entries.append(entry)
        return entry

    def compare(self, a: int, b: int) -> dict:
        """مقارنة تكرارين برقمهما: معايير انقلبت نتيجتها بينهما."""
        ea, eb = self.entries[a - 1], self.entries[b - 1]
        ca = {c["criterion"]: c["ok"] for c in ea["checks"]}
        cb = {c["criterion"]: c["ok"] for c in eb["checks"]}
        flipped = {k: {"from": ca.get(k), "to": cb.get(k)}
                   for k in set(ca) | set(cb) if ca.get(k) != cb.get(k)}
        return {"from_iteration": a, "to_iteration": b,
                "ok_from": ea["ok"], "ok_to": eb["ok"], "flipped": flipped,
                "measured_from": ea["measured"], "measured_to": eb["measured"]}

    def summary(self) -> dict:
        return {"iterations": len(self.entries),
                "passed": sum(1 for e in self.entries if e["ok"]),
                "failed": sum(1 for e in self.entries if not e["ok"]),
                "labels": [e["label"] for e in self.entries]}
