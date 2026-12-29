#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
استمرار-محدود-13.py — Prompt 13: keep-going محدود بسجل برهان كل جولة.

يسد فجوة التدقيق (بند 13): keep_going_bounded القائم في وحدة دمج
أداة متاحة لا حلقة تشغيل بسجل برهان أمر/مخرجات/بصمة. هنا حلقة
تشغيل فعلية معزولة:
- حد جولات صلب [1,20] ومعيار وقوف إلزاميان قبل البدء، بلا استثناء.
- كل جولة تسجل: الأمر/الوصف، المخرجات، بصمة SHA-256 للمخرجات،
  نتيجة المعيار، ووقت الرياض. سجل JSONL اختياري بجانب المستدعي.
- وقوف صريح: تحقق المعايير (stopped_by=criteria, success=True) أو
  حد الجولات (stopped_by=round-limit, success=False) مع إعلان صريح
  أن الحد هو من وقفها لا المعايير — لا تقرير نجاح كاذب أبدًا.
- خطأ خطوة يوقف صراحة (stopped_by=error) مسجلًا في سجل الجولة.
لا نشر ولا اعتماد ذاتي ولا حذف آلي داخل الحلقة؛ الخطوة مسؤولية
المستدعي وحدودها حدوده.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

RIYADH = ZoneInfo("Asia/Riyadh")
MIN_ROUNDS, MAX_ROUNDS = 1, 20


def _now() -> str:
    return datetime.now(RIYADH).isoformat(timespec="seconds")


def fingerprint(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True,
                     default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def keep_going_bounded(step_fn, criteria_fn, max_rounds: int = 3,
                       label: str = "keep-going",
                       ledger_path: str | None = None) -> dict:
    """step_fn(round_no, prev_output) -> {command, output} أو قيمة خام
    (تُسجل كـ output بأمر وصفي). criteria_fn(output) -> bool.
    يعيد سجلًا كاملًا ببرهان كل جولة وحالة وقوف صريحة."""
    if not callable(step_fn) or not callable(criteria_fn):
        raise ValueError("keep-going يحتاج خطوة ومعيار وقوف قابلين للنداء")
    if isinstance(max_rounds, bool) or not isinstance(max_rounds, int) \
            or not (MIN_ROUNDS <= max_rounds <= MAX_ROUNDS):
        raise ValueError(
            f"max_rounds خارج [{MIN_ROUNDS},{MAX_ROUNDS}]: {max_rounds!r} — "
            "لا حلقة غير محدودة")
    if not str(label).strip():
        raise ValueError("حلقة بلا اسم — لا سجل مجهول")

    rounds = []
    prev = None
    stopped_by, success = None, False
    for round_no in range(1, max_rounds + 1):
        entry = {"round": round_no, "at_riyadh": _now(), "command": None,
                 "output": None, "output_fingerprint": None,
                 "criteria_met": False, "error": None}
        try:
            result = step_fn(round_no, prev)
        except Exception as e:
            entry["error"] = f"{type(e).__name__}: {e}"
            rounds.append(entry)
            stopped_by = "error"
            break
        if isinstance(result, dict) and "output" in result:
            entry["command"] = result.get("command") or f"step round {round_no}"
            entry["output"] = result["output"]
        else:
            entry["command"] = f"step round {round_no}"
            entry["output"] = result
        entry["output_fingerprint"] = fingerprint(entry["output"])
        try:
            entry["criteria_met"] = bool(criteria_fn(entry["output"]))
        except Exception as e:
            entry["error"] = f"criteria: {type(e).__name__}: {e}"
            rounds.append(entry)
            stopped_by = "error"
            break
        rounds.append(entry)
        prev = entry["output"]
        if entry["criteria_met"]:
            stopped_by, success = "criteria", True
            break
    if stopped_by is None:
        stopped_by = "round-limit"

    if stopped_by == "criteria":
        announcement = (f"وقفت الحلقة بتحقق المعايير في الجولة "
                        f"{len(rounds)}/{max_rounds}")
    elif stopped_by == "round-limit":
        announcement = (f"وقفها حد الجولات ({max_rounds}) لا المعايير — "
                        "ليست نجاحًا ولا تُقرَّر كنجاح")
    else:
        announcement = f"وقفت الحلقة بخطأ في الجولة {len(rounds)} — ليست نجاحًا"

    record = {"label": label, "max_rounds": max_rounds,
              "rounds_run": len(rounds), "stopped_by": stopped_by,
              "success": success, "announcement": announcement,
              "rounds": rounds}
    if ledger_path:
        with open(ledger_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        record["ledger_path"] = os.path.abspath(ledger_path)
    return record


def run_demo(ledger_path: str | None = None) -> dict:
    """برهان تشغيل فعلي صغير: كل جولة أمر subprocess حقيقي يرفع درجة
    لقطة تجريبية، والمعيار بلوغ 6 (عتبة Prompt 09). يبدأ 3 ويزيد 1
    كل جولة فيتحقق في الجولة 3 من حد 5."""
    state = {"score": 3}

    def step(round_no, prev):
        state["score"] += 1
        cmd = [sys.executable, "-c",
               f"print({state['score']} * {state['score']})"]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if out.returncode != 0:
            raise RuntimeError(f"أمر الجولة فشل: {out.stderr.strip()}")
        return {"command": " ".join(cmd),
                "output": {"score": state["score"],
                           "square": int(out.stdout.strip())}}

    return keep_going_bounded(step, lambda o: o["score"] >= 6,
                              max_rounds=5, label="demo-رفع-درجة-لقطة-لـ6",
                              ledger_path=ledger_path)


if __name__ == "__main__":
    print(json.dumps(run_demo(), ensure_ascii=False, indent=1))
