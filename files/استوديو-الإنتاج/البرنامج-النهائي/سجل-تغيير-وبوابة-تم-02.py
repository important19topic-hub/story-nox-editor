#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سجل تغيير واحد ملزم + بوابة «تم» 02 — جاهز للربط بسطر واحد
================================================================
المصدر: مكتبة البرومبتات Prompt 02 + Q7 + تدقيق Q و01–16 (بند 02
جزئي، وفجوة Q7): «لا سجل changelog واحد ملزم لكل تسليم؛ التاريخ
موزع على حالة البناء وتقارير الجولات، ولا بوابة تمنع «تم» مع فشل
مفتوح إلا يدويًا» و«لا changelog مؤرخ واحد بأرقام قبل/بعد».

ما تضيفه هذه الوحدة فوق القائم (سجل-تكرارات.py يحتفظ بفشل/نجاح
تكرارات رندر، وSTATE.json بسجل regression) دون لمسهما:
 1) سجل واحد إلحاقي JSONL (CHANGELOG.jsonl بجانب الوحدة افتراضيًا):
    كل تسليم/تغيير جودة سطر واحد مؤرخ بتوقيت الرياض فيه: ماذا،
    لماذا، قبل/بعد رقميان أو «لا قياس» معلن، برهان (أمر + نتيجة
    حرفية أو مسار ملف موجود)، وفشل وُجد وأُصلح أو فشل مفتوح.
    لا يُعاد كتابة التاريخ: لا حذف ولا تعديل سطر سابق (append فقط،
    وبصمة sha256 لكل سطر تربطه بالسابق — كسر السلسلة يُكشف).
 2) بوابة «تم» assert_done(): ترفض إعلان أي بند done إذا: لا سطر
    سجل له، أو آخر سطر له فشل مفتوح، أو برهانه غائب/ملفه مفقود،
    أو قبل/بعد غائبان بلا إعلان «لا قياس»، أو سلسلة البصمات
    مكسورة. الرفض صريح بالأسباب، لا تحذير يمر.
 3) فشل مفتوح لا يُغلق إلا بسطر لاحق لنفس البند يسمي إغلاقه
    (closes) ببرهان — لا يختفي بصمت.

حد صادق: البوابة تحكم على ما سُجّل؛ فشل لم يُسجّل أصلًا لا تراه.
إلزام التسجيل نفسه خطوة منسق (ربطها ببوابة الدمج/التسليم).

الربط بسطر واحد (منسق):
  CLI:   "سجل-تغيير-02": lambda a: _load("final_changelog02",
         os.path.join(HERE,"سجل-تغيير-وبوابة-تم-02.py")).main(a)
  قبل أي «تم»: assert_done(CHANGELOG, بند) — يرفع DoneBlocked.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LOG = os.path.join(HERE, "CHANGELOG.jsonl")
RIYADH = timezone(timedelta(hours=3))
FORBIDDEN_KEYS = ("publish", "نشر", "delete", "حذف", "paid", "مدفوع",
                  "auto_delete", "self_approve", "اعتماد_ذاتي")
KINDS = ("تسليم", "تغيير-جودة", "إصلاح-فشل", "فشل-مفتوح", "ملاحظة")


class DoneBlocked(RuntimeError):
    """إعلان «تم» محجوب: فشل مفتوح أو برهان/سجل ناقص."""


def _canonical(entry):
    return json.dumps(entry, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def _fingerprint(entry_without_fp, prev_fp):
    return hashlib.sha256(
        (prev_fp + _canonical(entry_without_fp)).encode("utf-8")).hexdigest()


def read_log(path=DEFAULT_LOG):
    if not os.path.isfile(path):
        return []
    entries = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"سطر سجل فاسد {path}:{n}: {e}") from e
    return entries


def verify_chain(entries):
    """يعيد قائمة كسور سلسلة البصمات (فارغة = سليمة)."""
    breaks, prev = [], ""
    for i, e in enumerate(entries):
        fp = e.get("بصمة", "")
        body = {k: v for k, v in e.items() if k != "بصمة"}
        if e.get("بصمة_سابق", "") != prev:
            breaks.append(f"سطر {i+1}: بصمة_سابق لا تطابق بصمة السطر قبله")
        if _fingerprint(body, prev) != fp:
            breaks.append(f"سطر {i+1}: بصمة لا تطابق محتواه (عُدّل بعد كتابته؟)")
        prev = fp
    return breaks


def record(item, what, why, before=None, after=None, no_measure_reason="",
           proof_command="", proof_result="", proof_path="",
           failure_found="", open_failure="", closes="", kind="تسليم",
           path=DEFAULT_LOG, at=None):
    """ألحق سطرًا واحدًا بالسجل الملزم. يرفض الناقص صراحة."""
    for name, v in (("item/بند", item), ("what/ماذا", what), ("why/لماذا", why)):
        if not str(v or "").strip():
            raise ValueError(f"سطر سجل بلا {name} — مرفوض؛ السجل الملزم لا يقبل فراغًا")
    if kind not in KINDS:
        raise ValueError(f"نوع سطر مجهول {kind!r}؛ المسموح {KINDS}")
    if (before is None or after is None) and not str(no_measure_reason).strip():
        raise ValueError("قبل/بعد رقميان مطلوبان (Q7) أو إعلان صريح "
                         "no_measure_reason — «حسّنت» وحدها مرفوضة")
    if not (str(proof_result).strip() or str(proof_path).strip()):
        raise ValueError("برهان مطلوب: proof_result حرفي أو proof_path لملف؛ "
                         "ادعاء بلا برهان مرفوض (Q7/R2)")
    if proof_path and not os.path.isfile(proof_path):
        raise ValueError(f"ملف البرهان غير موجود: {proof_path}")
    entries = read_log(path)
    breaks = verify_chain(entries)
    if breaks:
        raise ValueError("سلسلة بصمات السجل مكسورة، لا إلحاق فوق تاريخ "
                         f"مشكوك: {breaks}")
    entry = {
        "تسلسل": len(entries) + 1,
        "وقت_الرياض": (at or datetime.now(RIYADH)).isoformat(timespec="seconds"),
        "بند": str(item), "نوع": kind,
        "ماذا": str(what), "لماذا": str(why),
        "قبل": before, "بعد": after,
        "لا_قياس_سبب": str(no_measure_reason or ""),
        "برهان": {"أمر": str(proof_command or ""),
                  "نتيجة_حرفية": str(proof_result or ""),
                  "مسار": str(proof_path or "")},
        "فشل_وُجد_وأُصلح": str(failure_found or ""),
        "فشل_مفتوح": str(open_failure or ""),
        "يغلق": str(closes or ""),
        "بصمة_سابق": entries[-1]["بصمة"] if entries else "",
    }
    entry["بصمة"] = _fingerprint(entry, entry["بصمة_سابق"])
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def open_failures(entries, item=None):
    """فشل مفتوح حي: سُجّل ولم يُغلق بسطر لاحق يسميه في «يغلق»."""
    live = []
    for e in entries:
        if item is not None and e.get("بند") != str(item):
            continue
        if str(e.get("فشل_مفتوح") or "").strip():
            live.append({"تسلسل": e["تسلسل"], "بند": e["بند"],
                         "فشل": e["فشل_مفتوح"]})
        closes = str(e.get("يغلق") or "").strip()
        if closes:
            live = [x for x in live
                    if not (x["بند"] == e["بند"]
                            and (closes == str(x["تسلسل"])
                                 or closes in x["فشل"]))]
    return live


def done_gate(item, path=DEFAULT_LOG):
    """حكم بوابة «تم» لبند: {allowed, reasons, open_failures, last}."""
    entries = read_log(path)
    reasons = []
    breaks = verify_chain(entries)
    if breaks:
        reasons.append(f"سلسلة بصمات السجل مكسورة: {breaks}")
    mine = [e for e in entries if e.get("بند") == str(item)]
    if not mine:
        reasons.append(f"لا سطر في السجل الملزم للبند {item!r} — "
                       "«تم» بلا سجل مرفوض")
    live = open_failures(entries, item)
    if live:
        reasons.append("فشل مفتوح لم يُغلق ببرهان: "
                       + "؛ ".join(f"#{x['تسلسل']} {x['فشل']}" for x in live))
    last = mine[-1] if mine else None
    if last is not None:
        proof = last.get("برهان") or {}
        if not (str(proof.get("نتيجة_حرفية") or "").strip()
                or str(proof.get("مسار") or "").strip()):
            reasons.append("آخر سطر للبند بلا برهان مرفق")
        elif proof.get("مسار") and not os.path.isfile(proof["مسار"]):
            reasons.append(f"ملف برهان آخر سطر مفقود الآن: {proof['مسار']}")
        if (last.get("قبل") is None or last.get("بعد") is None) \
                and not str(last.get("لا_قياس_سبب") or "").strip():
            reasons.append("آخر سطر بلا قبل/بعد وبلا إعلان «لا قياس»")
    return {"item": str(item), "allowed": not reasons, "reasons": reasons,
            "open_failures": live,
            "entries_for_item": len(mine),
            "last_sequence": last["تسلسل"] if last else None}


def assert_done(item, path=DEFAULT_LOG):
    gate = done_gate(item, path)
    if not gate["allowed"]:
        raise DoneBlocked(f"«تم» محجوب للبند {item!r}: "
                          + "؛ ".join(gate["reasons"]))
    return gate


def handle_request(payload, path=DEFAULT_LOG):
    """واجهة HTTP بسطر ربط واحد: POST /api/prompt02/changelog
    {action: record|gate, ...}. لا حذف/تعديل سطر سابق بأي شكل."""
    try:
        if not isinstance(payload, dict):
            raise ValueError("طلب سجل 02 يجب أن يكون كائن JSON")
        for k in payload:
            if str(k).strip().lower() in FORBIDDEN_KEYS:
                raise ValueError(f"مفتاح مرفوض صراحة في طلب سجل 02: {k!r}")
        action = payload.get("action")
        if action == "gate":
            gate = done_gate(payload.get("item", ""), path)
            return {"ok": gate["allowed"],
                    "status": 200 if gate["allowed"] else 422, "gate": gate}
        if action == "record":
            allowed = {"item", "what", "why", "before", "after",
                       "no_measure_reason", "proof_command", "proof_result",
                       "proof_path", "failure_found", "open_failure",
                       "closes", "kind"}
            entry = record(path=path,
                           **{k: v for k, v in payload.items() if k in allowed})
            return {"ok": True, "status": 200, "entry": entry}
        raise ValueError(f"action مجهول {action!r}؛ المسموح record/gate فقط")
    except (ValueError, DoneBlocked) as e:
        return {"ok": False, "status": 400, "error": str(e)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="سجل تغيير ملزم + بوابة «تم» 02")
    ap.add_argument("--log", default=DEFAULT_LOG)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("item"); r.add_argument("what"); r.add_argument("why")
    r.add_argument("--before", default=None); r.add_argument("--after", default=None)
    r.add_argument("--no-measure-reason", default="")
    r.add_argument("--proof-command", default="")
    r.add_argument("--proof-result", default="")
    r.add_argument("--proof-path", default="")
    r.add_argument("--failure-found", default="")
    r.add_argument("--open-failure", default="")
    r.add_argument("--closes", default="")
    r.add_argument("--kind", default="تسليم", choices=KINDS)
    g = sub.add_parser("gate"); g.add_argument("item")
    sub.add_parser("verify")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "record":
            def num(v):
                if v is None:
                    return None
                try:
                    return float(v)
                except ValueError:
                    return v
            out = record(a.item, a.what, a.why, before=num(a.before),
                         after=num(a.after),
                         no_measure_reason=a.no_measure_reason,
                         proof_command=a.proof_command,
                         proof_result=a.proof_result,
                         proof_path=a.proof_path,
                         failure_found=a.failure_found,
                         open_failure=a.open_failure, closes=a.closes,
                         kind=a.kind, path=a.log)
            print(json.dumps(out, ensure_ascii=False, indent=1)); return 0
        if a.cmd == "gate":
            gate = done_gate(a.item, a.log)
            print(json.dumps(gate, ensure_ascii=False, indent=1))
            return 0 if gate["allowed"] else 1
        entries = read_log(a.log)
        breaks = verify_chain(entries)
        print(json.dumps({"entries": len(entries), "chain_breaks": breaks,
                          "open_failures": open_failures(entries)},
                         ensure_ascii=False, indent=1))
        return 0 if not breaks else 1
    except (ValueError, DoneBlocked) as e:
        print(json.dumps({"ok": False, "خطأ": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
