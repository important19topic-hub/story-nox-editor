#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
برومبتات 12–16 + Q7 داخل الخط الموحّد — دمج-موحد/أ
====================================================
12 موافقة جماعية عن بُعد: تعتمد الجاهز فقط، والباقي يبقى معلّقًا بأسبابه.
13 Keep going: تكرار محدود بمعيار وقوف صريح وحدّ جولات، لا حلقة مفتوحة.
14 فيدباك مؤثرات خافتة / 15 فيدباك ظلمة: من طبقة البرومبتات كما هي.
16 اختيار من قائمتي العشرين: من قوائم تحسين-مكتبة/ب الفعلية.
Q7 برهان مرفق لكل تغيير + بوابة لا-تراجع: كل تغيير بسجل (ماذا/لماذا/
   ملف برهان وبصمته/نتيجة اختبارات قبل وبعد)، وأي نقص في عدد الاختبارات
   الناجحة أو فشل جديد يحجب الاعتماد.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


schema = _load("dmj_schema_p", os.path.join(HERE, "مخطط-موحد.py"))
prompts16, STUDIO = schema.prompts16, schema.STUDIO


# ------------------------------------------------------------------ 12
def phone_approval(project, items: list[str], ready: set[str]) -> dict:
    """اعتماد جماعي عن بُعد: الجاهز فقط يُعتمد ويُسجَّل في المشروع،
    وغير الجاهز يبقى معلّقًا — لا اعتماد شامل أعمى (برومبت 12)."""
    if not items:
        raise ValueError("موافقة جماعية بلا بنود")
    approval = prompts16.PhoneApproval(items=list(items))
    approved = approval.approve_all(set(ready))
    pending = [i for i in items if i not in approved]
    project.approvals = {**project.approvals,
                         "phone_approved": approved,
                         "phone_pending": pending}
    # إذن النشر لا يُستنتج: يلزم بند «نشر» جاهزًا ومعتمدًا صراحة
    if "نشر" in approved:
        project.approvals["publish_permission"] = True
    return {"approved": approved, "pending": pending,
            "publish_permission": bool(
                project.approvals.get("publish_permission"))}


# ------------------------------------------------------------------ 13
def keep_going_bounded(step_fn, criteria, max_rounds: int = 3,
                       label: str = "keep-going") -> dict:
    """Keep going محدود: معيار وقوف إلزامي + حدّ جولات صلب + برهان كل
    جولة مسجل. بلا معيار أو بحدّ غير موجب = رفض قبل البدء."""
    if not callable(step_fn) or not callable(criteria):
        raise ValueError("Keep going يحتاج خطوة ومعيار وقوف قابلين للنداء")
    if not isinstance(max_rounds, int) or not 1 <= max_rounds <= 20:
        raise ValueError(f"max_rounds خارج [1,20]: {max_rounds!r}")
    result = prompts16.keep_going(step_fn, criteria, max_rounds=max_rounds)
    return {"label": label, "done": result["done"],
            "rounds": result["rounds"], "max_rounds": max_rounds,
            "stopped_by": "criteria" if result["done"] else "round-limit",
            "history": result["history"]}


# --------------------------------------------------------------- 14/15
def feedback_gates(mean_luma: float | None, dialogue_lufs: float,
                   sfx_lufs: float) -> dict:
    return {"p14_sfx": prompts16.feedback_sfx_too_low(dialogue_lufs, sfx_lufs),
            "p15_dark": (prompts16.feedback_dark(mean_luma)
                         if mean_luma is not None else None)}


# ------------------------------------------------------------------ 16
def _twenty_lists() -> tuple[list[str], list[str]]:
    """قائمتا العشرين الفعليتان من تحسين-مكتبة/ب (ميزات/واجهة)."""
    def titles(fname):
        path = os.path.join(STUDIO, "تحسين-مكتبة", "ب", fname)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rows = data if isinstance(data, list) else next(
            (v for v in data.values() if isinstance(v, list)), [])
        out = []
        for r in rows:
            if isinstance(r, dict):
                out.append(str(r.get("عنوان") or r.get("ميزة") or
                               r.get("عنصر") or r.get("title") or
                               next(iter(r.values()), "")))
            else:
                out.append(str(r))
        return out
    return titles("خارطة-طريق-مرتبة.json"), titles("تدقيق-واجهة.json")


def pick_next_work(picks: list[int]) -> dict:
    """اختيار بنود التنفيذ التالي من قائمتي العشرين (برومبت 16):
    موجب=ميزات، سالب=واجهة؛ خارج النطاق خطأ صريح من طبقة البرومبتات."""
    features, ui = _twenty_lists()
    chosen = prompts16.pick_from_twenty(features, ui, picks)
    return {"features_total": len(features), "ui_total": len(ui),
            "chosen": chosen}


# ------------------------------------------------------------------ Q7
def _fingerprint(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def evidence_entry(change: str, why: str, proof_path: str,
                   tests_before: dict, tests_after: dict) -> dict:
    """سجل برهان تغيير واحد (Q7): لا تغيير بلا ملف برهان موجود وبصمة،
    ولا اعتماد إن تراجعت الاختبارات (ناجح أقل أو فشل أكثر)."""
    if not change.strip() or not why.strip():
        raise ValueError("سجل البرهان يحتاج ماذا ولماذا")
    if not os.path.isfile(proof_path) or os.path.getsize(proof_path) == 0:
        raise FileNotFoundError(f"برهان مفقود/فارغ: {proof_path}")
    for label, t in (("before", tests_before), ("after", tests_after)):
        if not isinstance(t, dict) or "passed" not in t or "failed" not in t:
            raise ValueError(f"tests_{label} يحتاج passed/failed")
    regression = (tests_after["passed"] < tests_before["passed"]
                  or tests_after["failed"] > tests_before["failed"])
    return {"change": change, "why": why, "proof": proof_path,
            "proof_sha256_16": _fingerprint(proof_path),
            "proof_bytes": os.path.getsize(proof_path),
            "tests_before": tests_before, "tests_after": tests_after,
            "regression": regression, "accepted": not regression}


def append_evidence(ledger_path: str, entry: dict) -> dict:
    """إلحاق ذرّي بسجل برهان JSONL؛ تغيير متراجع يُسجَّل مرفوضًا لا يُخفى."""
    os.makedirs(os.path.dirname(os.path.abspath(ledger_path)), exist_ok=True)
    with open(ledger_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
