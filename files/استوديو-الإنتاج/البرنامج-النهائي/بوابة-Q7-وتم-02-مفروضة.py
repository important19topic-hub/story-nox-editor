#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة Q7 المفروضة + كشف الفشل غير المسجل 02 — وحدة معزولة
=============================================================
تسدّ الفجوتين المعلنتين في القائم دون لمسه:
 - سجل-تغيير-وبوابة-تم-02.py: «فشل لم يُسجّل أصلًا لا تراه» البوابة،
   وقبل/بعد يقبلان نصًا، ولا benchmark/بصمة برهان داخل السجل.
 - بوابة-دمج-جودة-Q7.py: تحكم على حزمة packet عابرة؛ changelog فيها
   قاموس داخل الحزمة لا السجل الواحد المؤرخ CHANGELOG.jsonl.

(1) Q7 مفروضة آليًا: تغيير الجودة لا يُسجَّل ولا يمر إلا بسطر
    «تغيير-جودة» في CHANGELOG.jsonl الواحد فيه: تاريخ رياض، قبل/بعد
    رقميان، benchmark مضمّن ضد النسخة السابقة على نفس الكليب
    (benchmark_compare القائمة: كليب مختلف/تراجع فوق التسامح =
    حجب)، مقياس benchmark المسمى يطابق رقمي قبل/بعد في السطر،
    وبرهان ببصمة sha256 لملف موجود تُعاد بصمته فعليًا عند البوابة.
    record_quality() يرفض الناقص قبل الإلحاق (لا يكتب شيئًا)،
    وquality_gate() يعيد فحص آخر سطر جودة كما هو مكتوب — سطر ناقص
    كُتب يدويًا أو عُبث به (كسر سلسلة البصمات) محجوب بالأسباب.

(2) Prompt 02 كشف فشل غير مسجل: done_gate_checked() = بوابة «تم»
    القائمة + مقارنة بأحدث نتائج اختبارات فعلية على القرص:
    نتائج-كل-الاختبارات.json ونتائج-كل-الاختبارات.txt معًا (لا
    أحدهما وحده: غياب/فساد/تباعد المجموعات أو الخروج أو المجموع
    بينهما يحجب)، وبسجل CHANGELOG وSTATE (أساس-R/STATE.json:
    آخر regression_log_F قابل للقراءة). غياب/فساد/فراغ/قِدم
    النتائج (افتراضيًا >24 ساعة) يحجب «تم» — لا done بلا نتائج
    حديثة. كل مجموعة فاشلة فعلًا في json أو txt (exit≠0 أو
    «N فاشل» N>0 في الذيل) يجب أن تُسمّى في حقول فشل السجل:
    غير مسماة = فشل غير مسجل يحجب؛ مسماة «وُجد وأُصلح» وما تزال
    فاشلة = تناقض يحجب؛ مسماة فشلًا مفتوحًا = يحجب (ولو لبند
    آخر). تراجع حديث غير مسجل يحجب أيضًا: مجموعات ناجحة/كلية
    فعلية أقل مما سجّله STATE أو سطر regression في CHANGELOG،
    أو آخر regression في STATE فاشل (EXIT≠0 أو ناجح<كلي).
    مصدر قانوني (برنامج.py وبوابات 02/Q7 ومشغّل الاختبارات، أو
    source_paths صريحة) أحدث من آخر سجل CHANGELOG = تغيير غير
    مسجل يحجب، وأحدث من ختم النتائج = نتائج لا تغطي الكود
    الحالي تحجب؛ الترتيب السليم: تعديل ← اختبارات ← تسجيل.
    fail-closed بلا حذف وبلا إخفاء: كل حاجب مسمى في reasons
    والأدلة كاملة في disk_evidence (حتى ما لا يحجب وحده مثل
    STATE أحدث من السجل يُعلن ولا يُخفى). تعطيل STATE/المصادر
    لا يكون إلا صراحةً (None/[]) ويُعلن في disk_evidence.

حداثة المصدر ببصمة محتوى: المشغّل يكتب manifest شقيقًا ببصمات
المصادر القانونية قبل/بعد التشغيل وبصمتي النتائج؛ غيابه/فساده أو
مخالفة أي بصمة (مصدر عُدّل بعد النتائج ولو ضُبط mtime للخلف، أو
تغيّر أثناء التشغيل، أو نتائج عُدّلت بعد توثيقها) يحجب «تم».
حدود صادقة: النتائج ملف يكتبه تشغيل-كل-الاختبارات.py؛ من يزوّر
المصدر والنتائج والmanifest والسجل كلها باتساق لا تكشفه بوابة محلية. صدق قياس benchmark نفسه
مسؤولية وحدات Q1–Q6. لا نشر/حذف/مدفوع/اعتماد ذاتي هنا؛ الحكم
allowed/blockers فقط، والربط بسطر واحد عند المنسق:
  CLI: "بوابة-Q7-02": lambda a: _load("q7_done02",
       os.path.join(HERE,"بوابة-Q7-وتم-02-مفروضة.py")).main(a)
  قبل أي «تم»: assert_done_checked(بند) — يرفع DoneBlocked02.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LOG = os.path.join(HERE, "CHANGELOG.jsonl")
DEFAULT_RESULTS = os.path.join(HERE, "نتائج-كل-الاختبارات.json")
RIYADH = timezone(timedelta(hours=3))
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
FAIL_TAIL_RE = re.compile(r"([1-9]\d*)\s*فاشل")
FORBIDDEN_KEYS = ("publish", "نشر", "delete", "حذف", "paid", "مدفوع",
                  "auto_delete", "self_approve", "اعتماد_ذاتي",
                  "command", "shell")


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


log02 = _load("q7done_log02", "سجل-تغيير-وبوابة-تم-02.py")
q7 = _load("q7done_q7", "بوابة-دمج-جودة-Q7.py")


class DoneBlocked02(RuntimeError):
    """«تم»/تغيير جودة محجوب: نقص Q7 أو فشل غير مسجل/مفتوح."""


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(float(v))


def _resolve_proof(ref, log_path):
    """مسار ملف البرهان: مطلق كما هو، ونسبي يُحل بجانب السجل ثم HERE."""
    if not str(ref or "").strip():
        return None
    ref = str(ref)
    if os.path.isabs(ref):
        return ref if os.path.isfile(ref) else None
    for base in (os.path.dirname(os.path.abspath(log_path)), HERE):
        cand = os.path.join(base, ref)
        if os.path.isfile(cand):
            return cand
    return None


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _proof_blockers(proof, log_path, label="برهان"):
    """برهان ببصمة: {ref,sha256} وملف موجود وبصمته تطابق الآن."""
    if not isinstance(proof, dict) \
            or not str(proof.get("ref") or "").strip() \
            or not SHA256_RE.match(str(proof.get("sha256") or "")):
        return [f"{label}: {{ref, sha256 بصمة 64 hex}} إلزامي — "
                "برهان بلا بصمة مرفوض (Q7)"]
    path = _resolve_proof(proof["ref"], log_path)
    if path is None:
        return [f"{label}: ملف البرهان غير موجود: {proof['ref']}"]
    if _sha256_file(path) != str(proof["sha256"]).lower():
        return [f"{label}: sha256 لا يطابق ملف البرهان {proof['ref']} "
                "الآن — برهان غير صالح"]
    return []


def _benchmark_blockers(bench, metric, before, after):
    """benchmark مضمّن {before,after} على نفس الكليب + ربط المقياس
    المسمى برقمي قبل/بعد في سطر السجل (لا أرقام منفصلة عن القياس)."""
    if not isinstance(bench, dict) \
            or not isinstance(bench.get("before"), dict) \
            or not isinstance(bench.get("after"), dict):
        return ["benchmark: {{before,after}} مضمّن في سطر السجل إلزامي "
                "— تغيير جودة بلا benchmark على نفس الكليب مرفوض (Q7)"], None
    cmp_ = q7.benchmark_compare(bench["before"], bench["after"])
    blockers = list(cmp_["blockers"])
    if not str(metric or "").strip():
        blockers.append("benchmark: اسم المقياس الرابط (metric) إلزامي")
        return blockers, cmp_
    row = next((r for r in cmp_["rows"] if r["metric"] == metric), None)
    if row is None:
        blockers.append(f"benchmark: المقياس {metric!r} غير موجود في "
                        "المقارنة — رقما السجل غير مربوطين بقياس")
    elif _num(before) and _num(after) and (
            row["before"] != float(before) or row["after"] != float(after)):
        blockers.append(
            f"benchmark[{metric}]: رقما السجل قبل/بعد ({before}/{after}) "
            f"لا يطابقان القياس ({row['before']}/{row['after']})")
    return blockers, cmp_


def record_quality(item, what, why, metric, before, after,
                   benchmark_before, benchmark_after, proof_ref,
                   proof_sha256="", proof_command="", proof_result="",
                   open_failure="", closes="", path=DEFAULT_LOG, at=None):
    """ألحق سطر تغيير-جودة كامل Q7 أو ارفض قبل كتابة أي شيء."""
    blockers = []
    for name, v in (("item/بند", item), ("what/ماذا", what),
                    ("why/لماذا", why)):
        if not str(v or "").strip():
            blockers.append(f"سطر جودة بلا {name} مرفوض")
    for name, v in (("قبل", before), ("بعد", after)):
        if not _num(v):
            blockers.append(f"changelog.{name}: رقم مقاس إلزامي لتغيير "
                            "الجودة (نص/غياب مرفوض، Q7)")
    bench = {"before": benchmark_before, "after": benchmark_after}
    bb, _ = _benchmark_blockers(bench, metric, before, after)
    blockers += bb
    proof_path = _resolve_proof(proof_ref, path)
    sha = str(proof_sha256 or "").lower()
    if proof_path is not None and not sha:
        sha = _sha256_file(proof_path)
    proof = {"ref": str(proof_ref or ""), "sha256": sha}
    blockers += _proof_blockers(proof, path)
    entries = log02.read_log(path)
    breaks = log02.verify_chain(entries)
    if breaks:
        blockers.append(f"سلسلة بصمات السجل مكسورة، لا إلحاق فوقها: {breaks}")
    if blockers:
        raise DoneBlocked02("تغيير جودة مرفوض قبل التسجيل: "
                            + "؛ ".join(blockers))
    entry = {
        "تسلسل": len(entries) + 1,
        "وقت_الرياض": (at or datetime.now(RIYADH)).isoformat(timespec="seconds"),
        "بند": str(item), "نوع": "تغيير-جودة",
        "ماذا": str(what), "لماذا": str(why),
        "قبل": float(before), "بعد": float(after), "لا_قياس_سبب": "",
        "مقياس": str(metric), "benchmark": bench,
        "برهان_بصمة": proof,
        "برهان": {"أمر": str(proof_command or ""),
                  "نتيجة_حرفية": str(proof_result or
                                      f"benchmark {metric}: {before}←{after}"),
                  "مسار": proof_path},
        "فشل_وُجد_وأُصلح": "", "فشل_مفتوح": str(open_failure or ""),
        "يغلق": str(closes or ""),
        "بصمة_سابق": entries[-1]["بصمة"] if entries else "",
    }
    entry["بصمة"] = log02._fingerprint(entry, entry["بصمة_سابق"])
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def quality_gate(item, path=DEFAULT_LOG):
    """أعد فحص آخر سطر تغيير-جودة للبند كما هو في السجل الواحد."""
    entries = log02.read_log(path)
    blockers = [f"سلسلة بصمات السجل مكسورة: {b}"
                for b in log02.verify_chain(entries)]
    mine = [e for e in entries if e.get("بند") == str(item)
            and e.get("نوع") == "تغيير-جودة"]
    if not mine:
        blockers.append(f"لا سطر تغيير-جودة في CHANGELOG الواحد للبند "
                        f"{item!r} — تغيير جودة بلا changelog مؤرخ "
                        "مرفوض (Q7)")
        return {"item": str(item), "allowed": False, "blockers": blockers,
                "sequence": None, "benchmark": None}
    last = mine[-1]
    try:
        when = datetime.fromisoformat(str(last.get("وقت_الرياض") or ""))
        if when.tzinfo is None:
            raise ValueError("بلا منطقة زمنية")
    except ValueError:
        blockers.append("changelog.وقت_الرياض: تاريخ/وقت ISO بمنطقة "
                        "زمنية إلزامي")
    for f in ("ماذا", "لماذا"):
        if not str(last.get(f) or "").strip():
            blockers.append(f"changelog.{f}: مطلوب")
    for f in ("قبل", "بعد"):
        if not _num(last.get(f)):
            blockers.append(f"changelog.{f}: رقم مقاس إلزامي "
                            "(نص/غياب/لا-قياس لا يمر لتغيير جودة)")
    bb, cmp_ = _benchmark_blockers(last.get("benchmark"),
                                   last.get("مقياس"),
                                   last.get("قبل"), last.get("بعد"))
    blockers += bb
    blockers += _proof_blockers(last.get("برهان_بصمة"), path)
    return {"item": str(item), "allowed": not blockers,
            "blockers": blockers, "sequence": last.get("تسلسل"),
            "benchmark": cmp_}



# --- توليد أسطر جودة regression حقيقية من STATE (02/Q7) ---
# حدّ دلالي صريح: regression_log_F لا يحوي أي benchmark كليب فيديو
# (لا clip_id/clip_sha256 ولا مقياس جودة صورة/صوت)؛ أسطره مجموعات
# اختبارات وزمن تشغيلها. لذلك لا يُخترع كليب ولا مقياس: الهوية في
# benchmark هي «regression-corpus:19-suites» كما هي، والمقياسان
# suites_passed (higher) وregression_seconds (lower) بتسامح 0،
# وكل سطر يحمل فشلًا مفتوحًا يعلن أن جودة الفيديو unverified.
# الأهلية صارمة: قبل/بعد رقميان للمقياسين معًا ولا تراجع في أيٍّ
# منهما؛ الباقي يُصنَّف ويُوثَّق في لقطة البرهان ولا يُلحق كجودة.
DEFAULT_STATE = os.path.join(HERE, "أساس-R", "STATE.json")
DEFAULT_REGRESSION_PROOF = os.path.join(
    HERE, "برهان-Q7-regression-2026-12-21.json")
REGRESSION_CORPUS_ID = "regression-corpus:19-suites"
_SEC_RE = re.compile(r"في\s*([0-9]+(?:\.[0-9]+)?)ث")
_SUITES_RE = re.compile(r"(\d+)\s*/\s*19")


def _regression_numbers(text):
    sec = _SEC_RE.search(str(text or ""))
    suites = _SUITES_RE.search(str(text or ""))
    return (float(sec.group(1)) if sec else None,
            int(suites.group(1)) if suites else None)


def classify_regression_log(state_path=DEFAULT_STATE):
    """صنّف كل سجل regression_log_F بلا اختراع: أهل/متراجع/ناقص."""
    with open(state_path, encoding="utf-8") as f:
        state = json.load(f)
    log = state.get("regression_log_F")
    if not isinstance(log, list):
        raise ValueError("STATE بلا regression_log_F قائمة — لا توليد")
    rows = []
    for i, e in enumerate(log, 1):
        if not isinstance(e, dict):
            rows.append({"index": i, "category": "malformed", "entry": e})
            continue
        label = str(e.get("round") or e.get("item") or e.get("step")
                    or e.get("scope") or e.get("when") or f"#{i}")
        b_sec, b_suites = _regression_numbers(e.get("before"))
        a_sec, a_suites = _regression_numbers(e.get("after"))
        row = {"index": i, "label": label, "entry": e,
               "before_seconds": b_sec, "after_seconds": a_sec,
               "before_suites_passed": b_suites,
               "after_suites_passed": a_suites}
        if e.get("before") is None or e.get("after") is None:
            row["category"] = "no_before_after_pair"
        elif None in (b_sec, a_sec, b_suites, a_suites):
            row["category"] = "incomplete_numeric"
        elif a_suites < b_suites or a_sec > b_sec:
            row["category"] = "regression_in_metric"
        else:
            row["category"] = "eligible"
        rows.append(row)
    counts = {}
    for r in rows:
        counts[r["category"]] = counts.get(r["category"], 0) + 1
    return {"state_path": str(state_path),
            "state_sha256": _sha256_file(state_path),
            "total": len(rows), "counts": counts, "rows": rows,
            "clip_benchmark_entries": sum(
                1 for r in rows if isinstance(r.get("entry"), dict)
                and ("clip_id" in r["entry"]
                     or "clip_sha256" in r["entry"]))}


def append_regression_quality(state_path=DEFAULT_STATE,
                              path=DEFAULT_LOG,
                              proof_path=DEFAULT_REGRESSION_PROOF,
                              item="Q7"):
    """ألحق الأسطر الأهلة فقط كتغيير-جودة regression موثّق، بلا تكرار.

    لقطة البرهان تُكتب مرة واحدة (لا تُستبدل لاحقًا حتى لا تنكسر
    بصمة سطر أُلحق بها) وتحوي تصنيف كل السجلات حرفيًا بمصدرها.
    إعادة التشغيل idempotent: سطر بنفس وسم regression_log_F#N
    لا يُلحق ثانية.
    """
    audit = classify_regression_log(state_path)
    if not os.path.isfile(proof_path):
        snapshot = {
            "kind": "Q7-regression-proof-snapshot",
            "generated_at_riyadh":
                datetime.now(RIYADH).isoformat(timespec="seconds"),
            "source_state": audit["state_path"],
            "source_state_sha256_at_extraction": audit["state_sha256"],
            "total": audit["total"], "counts": audit["counts"],
            "clip_benchmark_entries": audit["clip_benchmark_entries"],
            "semantic_limit": "benchmark مجموعة regression (19 مجموعة "
                              "اختبارات) لا كليب فيديو؛ جودة الفيديو "
                              "unverified بهذا البرهان",
            "rows": audit["rows"],
        }
        with open(proof_path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=1)
            f.write("\n")
    existing = log02.read_log(path)
    done_tags = {f"regression_log_F#{r['index']}"
                 for r in audit["rows"]
                 if any(f"[regression_log_F#{r['index']}]"
                        in str(e.get("ماذا") or "") for e in existing)}
    appended, skipped = [], []
    for r in audit["rows"]:
        if r["category"] != "eligible":
            continue
        tag = f"regression_log_F#{r['index']}"
        if tag in done_tags:
            skipped.append(r["index"])
            continue
        bench_b = {"clip_id": REGRESSION_CORPUS_ID, "metrics": {
            "suites_passed": {"value": float(r["before_suites_passed"]),
                              "direction": "higher", "tolerance": 0.0},
            "regression_seconds": {"value": r["before_seconds"],
                                   "direction": "lower",
                                   "tolerance": 0.0}}}
        bench_a = {"clip_id": REGRESSION_CORPUS_ID, "metrics": {
            "suites_passed": {"value": float(r["after_suites_passed"]),
                              "direction": "higher", "tolerance": 0.0},
            "regression_seconds": {"value": r["after_seconds"],
                                   "direction": "lower",
                                   "tolerance": 0.0}}}
        entry = record_quality(
            item,
            f"[{tag}] عدم تراجع regression في «{r['label']}»: "
            f"مجموعات {r['before_suites_passed']}/19←"
            f"{r['after_suites_passed']}/19 وزمن "
            f"{r['before_seconds']}ث←{r['after_seconds']}ث "
            "(benchmark مجموعة اختبارات، ليس كليب فيديو)",
            "تدقيق 02/Q7: CHANGELOG بلا سطر جودة مكتمل؛ الأرقام "
            "منقولة حرفيًا من STATE regression_log_F بلا اختراع "
            "benchmark كليب أو نتائج",
            "regression_seconds", r["before_seconds"],
            r["after_seconds"], bench_b, bench_a, proof_path,
            proof_command="python3 بوابة-Q7-وتم-02-مفروضة.py "
                          "regression-quality --append",
            proof_result=f"{tag} suites "
                         f"{r['before_suites_passed']}←"
                         f"{r['after_suites_passed']}/19, seconds "
                         f"{r['before_seconds']}←{r['after_seconds']}; "
                         f"تصنيف الكل {audit['counts']} من "
                         f"{audit['total']}",
            open_failure="لا benchmark جودة كليب فيديو حقيقي في STATE "
                         f"({audit['clip_benchmark_entries']}/"
                         f"{audit['total']} سجلًا بهوية كليب)؛ جودة "
                         "الفيديو unverified ولا يثبتها سطر regression "
                         "هذا، و«تم» يبقى محجوبًا حتى benchmark كليب "
                         "فعلي قبل/بعد",
            path=path)
        appended.append(entry["تسلسل"])
    return {"total": audit["total"], "counts": audit["counts"],
            "clip_benchmark_entries": audit["clip_benchmark_entries"],
            "eligible_indices": [r["index"] for r in audit["rows"]
                                 if r["category"] == "eligible"],
            "appended_sequences": appended,
            "skipped_already_recorded": skipped,
            "proof_path": str(proof_path),
            "proof_sha256": _sha256_file(proof_path),
            "state_sha256": audit["state_sha256"]}



# --- benchmark نفس الكليب قبل/بعد مسار الجودة الفعلي (Q7) ---
# يسدّ حدّ Q7TEAM11CONN03 المعلن: أسطر regression أثبتت عدم تراجع
# المجموعات لا جودة فيديو. هنا: نفس كليب العينة القائم
# (عينة/خام-صغير.mp4، هويته clip_sha256 لبصمة المصدر) يُقاس قبل
# (الكليب كما هو) وبعد (تصدير عينة/مشروع-صغير.json عبر المسار
# القانوني export_project_file في برنامج.py: Q1 لون/banding وQ2
# وQ3 علو وQ5 انتقالات/conform وQ6 زوم بكسل وتكامل Q1-Q6 وproof
# وبوابات 08/14/15). القياس حرفي: proof score وLUFS/ذروة
# وأبعاد/fps/مدة وسواد/تجميد/صمت وبكسل فريمات (متوسط/انحراف).
# حدود صادقة: كليب عينة مركّب قصير لا خام راوٍ بشري، وsign_off
# التصدير قد يبقى محجوبًا (banding بعتبات غير معايرة/Q3 stems
# غائبة) فلا يُفتح done-gate بهذا وحده؛ يُسجَّل الحد فشلًا مفتوحًا
# مسمى، ويُغلق به فشل «لا benchmark كليب» القديم فقط.
DEFAULT_CLIP = os.path.join(HERE, "عينة", "خام-صغير.mp4")
DEFAULT_PROJECT = os.path.join(HERE, "عينة", "مشروع-صغير.json")
DEFAULT_BENCH_OUT = os.path.join(HERE, "عينة", "ناتج-benchmark-Q7")
DEFAULT_CLIP_PROOF = os.path.join(
    HERE, "برهان-Q7-benchmark-كليب-2026-12-21.json")
CLIP_BENCH_TAG = "[benchmark-كليب-Q7:خام-صغير]"
CLIP_BENCH_CLOSES = "لا benchmark جودة كليب فيديو حقيقي"


def _ffprobe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", path], capture_output=True, text=True,
        timeout=120)
    if out.returncode != 0:
        raise ValueError(f"ffprobe فشل على {path}: {out.stderr[-300:]}")
    return json.loads(out.stdout)


def _frame_pixels(path, at_s, width, height):
    """بكسل فريم واحد فعليًا: متوسط/انحراف RGB من rawvideo."""
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(at_s), "-i", path,
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, timeout=120)
    raw = out.stdout
    if out.returncode != 0 or len(raw) < width * height * 3:
        raise ValueError(f"استخراج فريم {at_s}ث من {path} فشل "
                         f"({len(raw)} بايت)")
    raw = raw[:width * height * 3]
    means, stds = [], []
    for c in range(3):
        ch = raw[c::3]
        mean = sum(ch) / len(ch)
        var = sum((v - mean) ** 2 for v in ch) / len(ch)
        means.append(round(mean, 3))
        stds.append(round(var ** 0.5, 3))
    return {"at_s": at_s, "mean_rgb": means, "std_rgb": stds,
            "mean_luma": round(sum(means) / 3.0, 3)}


def measure_clip(path, proof_dir):
    """قياس حرفي لكليب واحد: ffprobe + proof القائمة + بكسل فريمات."""
    if not os.path.isfile(path):
        raise ValueError(f"كليب القياس غير موجود: {path}")
    probe = _ffprobe(path)
    video = next((st for st in probe["streams"]
                  if st.get("codec_type") == "video"), None)
    audio = next((st for st in probe["streams"]
                  if st.get("codec_type") == "audio"), None)
    if video is None:
        raise ValueError(f"لا مسار فيديو في {path}")
    num, _, den = str(video.get("avg_frame_rate") or "0/1").partition("/")
    fps = round(float(num) / float(den or 1), 3) if float(num) else 0.0
    width, height = int(video["width"]), int(video["height"])
    duration = round(float(probe["format"]["duration"]), 3)
    proof_mod = _load("q7bench_proof",
                      os.path.join("..", "proof.py"))
    pr = proof_mod.proof(os.path.abspath(path), outdir=proof_dir,
                         contact=False, write=True)
    loud = pr.get("علو") or {}
    frames = [_frame_pixels(path, t, width, height)
              for t in (0.25, 0.5, 0.75)
              for t in [round(duration * t, 3)]]
    return {
        "path": os.path.abspath(path),
        "sha256": _sha256_file(path),
        "bytes": os.path.getsize(path),
        "width": width, "height": height, "fps": fps,
        "duration_s": duration,
        "video_codec": video.get("codec_name"),
        "color_space": video.get("color_space"),
        "color_primaries": video.get("color_primaries"),
        "color_transfer": video.get("color_transfer"),
        "audio_codec": (audio or {}).get("codec_name"),
        "audio_sample_rate": (audio or {}).get("sample_rate"),
        "proof_verdict": pr.get("verdict"),
        "proof_score": float(pr["درجة_من_10"]),
        "proof_deductions": pr.get("خصومات_الدرجة"),
        "lufs": loud.get("LUFS"),
        "true_peak_dbtp": loud.get("ذروة_dBTP"),
        "lra": loud.get("LRA"),
        "black_seconds": float(pr.get("سواد_ثانية") or 0),
        "freeze_seconds": float(pr.get("تجميد_ثانية") or 0),
        "silence_seconds": float(pr.get("صمت_ثانية") or 0),
        "longest_silence_s": float(pr.get("أطول_صمت_ثانية") or 0),
        "decode_ok": bool(pr.get("فك_ترميز_كامل")),
        "frames_pixel": frames,
        "proof_report": pr.get("تقرير"),
    }


def _bench_metrics(m):
    """مقاييس benchmark باتجاهات معلنة؛ الخام كامل في لقطة البرهان.

    تسامح LUFS ‏0.05 لأن proof يقرّب LUFS لخانتين؛ الباقي 0.
    peak_headroom = حد proof ‏(-1dBTP) ناقص الذروة المقاسة.
    """
    if m["lufs"] is None or m["true_peak_dbtp"] is None:
        raise ValueError(f"قياس علو غائب في {m['path']} — لا benchmark")
    return {
        "proof_score": {"value": m["proof_score"],
                        "direction": "higher", "tolerance": 0.0},
        "lufs_deviation_from_-16": {
            "value": round(abs(float(m["lufs"]) + 16.0), 3),
            "direction": "lower", "tolerance": 0.05},
        "peak_headroom_db": {
            "value": round(-1.0 - float(m["true_peak_dbtp"]), 3),
            "direction": "higher", "tolerance": 0.0},
        "black_seconds": {"value": m["black_seconds"],
                          "direction": "lower", "tolerance": 0.0},
        "freeze_seconds": {"value": m["freeze_seconds"],
                           "direction": "lower", "tolerance": 0.0},
        "silence_seconds": {"value": m["silence_seconds"],
                            "direction": "lower", "tolerance": 0.0},
        "width_px": {"value": float(m["width"]),
                     "direction": "higher", "tolerance": 0.0},
        "height_px": {"value": float(m["height"]),
                      "direction": "higher", "tolerance": 0.0},
        "fps": {"value": m["fps"], "direction": "higher",
                "tolerance": 0.0},
        "duration_no_truncation_s": {
            "value": m["duration_s"], "direction": "higher",
            "tolerance": 0.0},
    }


def run_clip_benchmark(clip=DEFAULT_CLIP, project=DEFAULT_PROJECT,
                       out_dir=DEFAULT_BENCH_OUT,
                       proof_path=DEFAULT_CLIP_PROOF,
                       path=DEFAULT_LOG, append=False, item="Q7"):
    """benchmark قابل لإعادة التشغيل على نفس الكليب قبل/بعد.

    append=False قياس ومقارنة فقط بلا كتابة سجل/برهان. append=True
    يكتب لقطة البرهان مرة واحدة (لا تُستبدل حتى لا تنكسر بصمة سطر
    سُجّل بها) ويلحق سطر تغيير-جودة واحدًا بوسم ثابت (idempotent)،
    بشرط عدم تراجع benchmark؛ التراجع يرفع DoneBlocked02 ولا يكتب
    سطرًا. done-gate لا يُفتح هنا: حد sign_off/البشري يُسجَّل فشلًا
    مفتوحًا مسمى في السطر نفسه.
    """
    clip_sha = _sha256_file(clip) if os.path.isfile(clip) else None
    if not clip_sha:
        raise ValueError(f"كليب العينة غير موجود: {clip}")
    os.makedirs(out_dir, exist_ok=True)
    before = measure_clip(clip, os.path.join(out_dir, "proof-قبل"))
    prog = _load("q7bench_prog", "برنامج.py")
    summary = prog.export_project_file(
        project, out_dir, os.path.dirname(os.path.abspath(project)))
    final = summary.get("final")
    if not summary.get("ok") or not final or not os.path.isfile(final):
        raise DoneBlocked02(
            f"تصدير مسار الجودة لم ينجح: ok={summary.get('ok')} "
            f"final={final!r} — لا benchmark على ناتج ناقص")
    after = measure_clip(final, os.path.join(out_dir, "proof-بعد"))
    bench_b = {"clip_sha256": clip_sha, "metrics": _bench_metrics(before)}
    bench_a = {"clip_sha256": clip_sha, "metrics": _bench_metrics(after)}
    cmp_ = q7.benchmark_compare(bench_b, bench_a)
    integration = summary.get("q_integration") or {}
    sign_off_blocked = bool(summary.get("sign_off_blocked")
                            or integration.get("sign_off_blocked"))
    conflicts = list(integration.get("conflicts") or [])
    result = {
        "kind": "Q7-same-clip-benchmark",
        "generated_at_riyadh":
            datetime.now(RIYADH).isoformat(timespec="seconds"),
        "clip": os.path.abspath(clip), "clip_sha256": clip_sha,
        "project": os.path.abspath(project),
        "export_final": os.path.abspath(final),
        "export_ok": True,
        "sign_off_blocked": sign_off_blocked,
        "q_integration_conflicts": conflicts,
        "q_gates": {
            k: {f: summary[k].get(f) for f in
                ("verdict", "ok", "blocked", "sign_off_blocked",
                 "fully_verified", "reasons", "errors", "conflicts",
                 "banded_at_s", "peak_rate_pct_s", "moves")
                if isinstance(summary.get(k), dict)
                and summary[k].get(f) is not None}
            for k in ("proof_gate", "export_gates_08_14_15",
                      "q3_loudness_gate", "q1_banding_gate",
                      "q2_graphics_export", "q5_transitions",
                      "q6_zoom", "q6_pixel_gate")
            if isinstance(summary.get(k), dict)},
        "q1_color_kinds": (summary.get("q1_color") or {}).get("kinds"),
        "q_integration_dimensions": integration.get("dimensions"),
        "before": before, "after": after,
        "benchmark_before": bench_b, "benchmark_after": bench_a,
        "comparison": cmp_,
        "semantic_limit": "كليب عينة مركّب قصير (4ث) لا خام راوٍ "
                          "بشري؛ لا سماع/مشاهدة بشرية ولا فحص هاتف؛ "
                          "sign_off محجوب ما دامت تعارضات التكامل "
                          "قائمة، وdone-gate لا يُفتح بهذا وحده",
        "applied": False, "publish": False,
    }
    if not append:
        return {**result, "recorded_sequence": None,
                "skipped_already_recorded": False}
    if not cmp_["ok"]:
        raise DoneBlocked02("benchmark نفس الكليب متراجع، لا تسجيل: "
                            + "؛ ".join(cmp_["blockers"]))
    existing = log02.read_log(path)
    if any(CLIP_BENCH_TAG in str(e.get("ماذا") or "")
           for e in existing):
        return {**result, "recorded_sequence": None,
                "skipped_already_recorded": True,
                "proof_path": str(proof_path),
                "proof_sha256": _sha256_file(proof_path)
                if os.path.isfile(proof_path) else None}
    if not os.path.isfile(proof_path):
        with open(proof_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1,
                      default=str)
            f.write("\n")
    open_failure = (
        "benchmark الكليب منجز بلا تراجع، لكن اعتماد الجودة الكامل "
        f"sign_off_blocked={sign_off_blocked} بتعارضات تكامل Q1-Q6: "
        + ("؛ ".join(conflicts) if conflicts else "لا تعارضات مسجلة")
        + "؛ وكليب العينة مركّب لا خام راوٍ بشري موسوم، ولا "
          "سماع/مشاهدة بشرية ولا فحص هاتف (P1) — done-gate يبقى "
          "محجوبًا بهذا الحد المسمى لا بbenchmark")
    entry = record_quality(
        item,
        f"{CLIP_BENCH_TAG} benchmark نفس الكليب قبل/بعد مسار جودة "
        f"Q1-Q6/Q7 الفعلي: proof {before['proof_score']}←"
        f"{after['proof_score']}، LUFS {before['lufs']}←"
        f"{after['lufs']}، ذروة {before['true_peak_dbtp']}←"
        f"{after['true_peak_dbtp']} dBTP، "
        f"{before['width']}x{before['height']}@{before['fps']}fps "
        f"{before['duration_s']}ث←{after['width']}x"
        f"{after['height']}@{after['fps']}fps {after['duration_s']}ث",
        "حد Q7TEAM11CONN03: جودة الفيديو unverified وdone-gate "
        "محجوب حتى benchmark نفس الكليب قبل/بعد؛ أسطر regression "
        "لا تثبت جودة كليب",
        "proof_score", before["proof_score"], after["proof_score"],
        bench_b, bench_a, proof_path,
        proof_command="python3 بوابة-Q7-وتم-02-مفروضة.py "
                      "clip-benchmark --append",
        proof_result=(
            f"clip_sha256={clip_sha} proof "
            f"{before['proof_score']}←{after['proof_score']} LUFS "
            f"{before['lufs']}←{after['lufs']} peak "
            f"{before['true_peak_dbtp']}←{after['true_peak_dbtp']} "
            f"black {before['black_seconds']}←"
            f"{after['black_seconds']} freeze "
            f"{before['freeze_seconds']}←{after['freeze_seconds']} "
            f"silence {before['silence_seconds']}←"
            f"{after['silence_seconds']} comparison_ok={cmp_['ok']} "
            f"sign_off_blocked={sign_off_blocked}"),
        open_failure=open_failure, closes=CLIP_BENCH_CLOSES, path=path)
    return {**result, "recorded_sequence": entry["تسلسل"],
            "skipped_already_recorded": False,
            "proof_path": str(proof_path),
            "proof_sha256": _sha256_file(proof_path)}

def load_results(results_path=DEFAULT_RESULTS, max_age_hours=24.0,
                 now=None):
    """نتائج اختبارات فعلية حديثة أو أسباب حجب صريحة.

    يعيد (rows, blockers, age_hours): rows [{suite,exit,...}] فاشلة
    وناجحة كما في الملف؛ القِدم من generated_at إن حضر وإلا mtime.
    """
    now = now or datetime.now(RIYADH)
    if not os.path.isfile(results_path):
        return [], [f"نتائج اختبارات فعلية غائبة: {results_path} — "
                    "«تم» بلا نتائج حديثة محجوب (02)"], None
    try:
        with open(results_path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        return [], [f"نتائج الاختبارات فاسدة/غير مقروءة: {e}"], None
    generated = None
    if isinstance(data, dict):
        rows = data.get("results")
        generated = data.get("generated_at")
    else:
        rows = data
    if not isinstance(rows, list) or not rows:
        return [], ["نتائج الاختبارات فارغة/ليست قائمة — لا دليل فعلي"], None
    bad = [r for r in rows if not isinstance(r, dict)
           or not str(r.get("suite") or "").strip()
           or not isinstance(r.get("exit"), int)
           or isinstance(r.get("exit"), bool)]
    if bad:
        return [], [f"نتائج اختبارات مشوّهة ({len(bad)} صف بلا "
                    "suite/exit صحيح) — لا تُعتمد"], None
    suites = [r["suite"] for r in rows]
    dups = sorted({s for s in suites if suites.count(s) > 1})
    if dups:
        return [], [f"نتائج اختبارات مكررة المجموعات {dups} — "
                    "دليل مشوّه لا يُعتمد ولا يُحذف منه شيء"], None
    try:
        stamp = (datetime.fromisoformat(str(generated)) if generated
                 else datetime.fromtimestamp(
                     os.path.getmtime(results_path), tz=RIYADH))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=RIYADH)
    except (ValueError, OSError) as e:
        return [], [f"ختم وقت النتائج غير صالح: {e}"], None
    age_h = (now - stamp).total_seconds() / 3600.0
    blockers = []
    if age_h < -1.0:
        blockers.append(f"نتائج الاختبارات مؤرخة مستقبلًا ({age_h:.1f}س) "
                        "— لا تُعتمد")
    elif age_h > float(max_age_hours):
        blockers.append(f"نتائج الاختبارات قديمة: عمرها {age_h:.1f}س "
                        f"> حد {max_age_hours}س — أعد التشغيل قبل «تم»")
    return rows, blockers, round(age_h, 3)


def _failing_suites(rows):
    out = []
    for r in rows:
        tail_fail = FAIL_TAIL_RE.search(str(r.get("tail") or ""))
        if r["exit"] != 0 or tail_fail:
            out.append({"suite": r["suite"], "exit": r["exit"],
                        "tail_failure_count":
                            int(tail_fail.group(1)) if tail_fail else None})
    return out


def _recorded_status(entries, suite):
    """open/fixed/None: تسمية المجموعة في حقول فشل السجل حصرًا."""
    base = os.path.basename(suite)
    status = None
    for e in entries:
        if base in str(e.get("فشل_مفتوح") or ""):
            status = "open"
        elif base in str(e.get("فشل_وُجد_وأُصلح") or "") \
                or base in str(e.get("يغلق") or ""):
            status = "fixed"
    return status


# --- مقارنة أحدث نتائج فعلية على القرص بالسجل/STATE (02/Q7) ---
# حدّ «فشل لم يُسجَّل أصلًا لا تراه البوابة إلا بمقارنة نتائج حديثة»:
# json وحده لا يكفي؛ txt الشقيق وSTATE وحداثة المصدر أدلة إلزامية
# في المسار الافتراضي الحقيقي، وكل تباعد حاجب مسمى لا يُخفى.
DEFAULT_RESULTS_TXT = os.path.join(HERE, "نتائج-كل-الاختبارات.txt")
CANONICAL_SOURCES = ("برنامج.py", "بوابة-Q7-وتم-02-مفروضة.py",
                     "سجل-تغيير-وبوابة-تم-02.py",
                     "بوابة-دمج-جودة-Q7.py", "تشغيل-كل-الاختبارات.py")
_TXT_SUITE_RE = re.compile(
    r"^\[(ناجح|فاشل)\]\s+(.+?)\s+—\s+خروج\s+(-?\d+)", re.M)
_TXT_TOTAL_RE = re.compile(r"المجموع:\s*(\d+)\s*/\s*(\d+)\s+مجموعة ناجحة")
_STATE_SUITES_RE = re.compile(r"المجموعات\s*(\d+)\s*/\s*(\d+)")
_STATE_EXIT_RE = re.compile(r"EXIT\s*=\s*(-?\d+)")
_CORPUS_RE = re.compile(r"regression-corpus:(\d+)-suites")


def _mtime_dt(path):
    return datetime.fromtimestamp(os.path.getmtime(path), tz=RIYADH)


def _iso(dt):
    return dt.isoformat(timespec="seconds") if dt else None


def parse_results_txt(txt_path):
    """حلّل نتائج-كل-الاختبارات.txt كما يكتبها المشغّل القائم.

    يعيد (rows, total, blockers): rows [{suite,exit,verdict}]،
    total (ناجح,كلي) من سطر المجموع أو None. غياب/فساد/تكرار/
    تناقض حكم-خروج/مجموع لا يطابق الأسطر = حواجب صريحة.
    """
    if not txt_path or not os.path.isfile(txt_path):
        return [], None, [f"نتائج اختبارات txt غائبة: {txt_path} — "
                           "json وحده لا يكفي دليلًا (02)"]
    try:
        with open(txt_path, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        return [], None, [f"نتائج txt غير مقروءة/فاسدة: {e}"]
    rows = [{"suite": m.group(2).strip(), "exit": int(m.group(3)),
             "verdict": m.group(1)} for m in _TXT_SUITE_RE.finditer(text)]
    blockers = []
    if not rows:
        blockers.append("نتائج txt بلا أي سطر مجموعة "
                        "«[ناجح/فاشل] … — خروج N» — فاسدة/فارغة لا تُعتمد")
    suites = [r["suite"] for r in rows]
    dups = sorted({s for s in suites if suites.count(s) > 1})
    if dups:
        blockers.append(f"نتائج txt مكررة المجموعات {dups} — لا تُعتمد")
    for r in rows:
        if (r["verdict"] == "ناجح") != (r["exit"] == 0):
            blockers.append(
                f"نتائج txt متناقضة: {r['suite']} حكمها «{r['verdict']}» "
                f"وخروجها {r['exit']}")
    m = _TXT_TOTAL_RE.search(text)
    total = (int(m.group(1)), int(m.group(2))) if m else None
    if total is None:
        blockers.append("نتائج txt بلا سطر «المجموع: X/Y مجموعة ناجحة» "
                        "— ناقصة/مقطوعة لا تُعتمد")
    elif rows and total != (sum(1 for r in rows if r["exit"] == 0),
                             len(rows)):
        blockers.append(
            f"مجموع txt المعلن {total[0]}/{total[1]} لا يطابق أسطره "
            f"({sum(1 for r in rows if r['exit'] == 0)}/{len(rows)}) "
            "— تباعد لا يُخفى")
    return rows, total, blockers


def _results_stamp(results_path, txt_path):
    """ختم دليل النتائج: generated_at داخل json إن حضر وإلا mtime،
    ولا يتجاوز أحدث mtime بين json/txt (الدليل بقدر أحدث ملفيه)."""
    stamps = []
    if results_path and os.path.isfile(results_path):
        try:
            with open(results_path, encoding="utf-8") as f:
                data = json.load(f)
            gen = data.get("generated_at") if isinstance(data, dict) \
                else None
            if gen:
                stamp = datetime.fromisoformat(str(gen))
                stamps.append(stamp if stamp.tzinfo
                              else stamp.replace(tzinfo=RIYADH))
        except (OSError, ValueError, json.JSONDecodeError):
            pass
        stamps.append(_mtime_dt(results_path))
    if txt_path and os.path.isfile(txt_path):
        stamps.append(_mtime_dt(txt_path))
    return max(stamps) if stamps else None


def _last_log_stamp(entries):
    if not entries:
        return None
    try:
        stamp = datetime.fromisoformat(
            str(entries[-1].get("وقت_الرياض") or ""))
    except ValueError:
        return None
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=RIYADH)


def _recorded_regression(entries, state_latest):
    """أحدث أعداد مجموعات مسجلة: STATE و/أو سطر regression بالسجل."""
    recorded = []
    if state_latest and state_latest.get("suites_total"):
        recorded.append({"source": "STATE.regression_log_F",
                         "passed": state_latest["suites_passed"],
                         "total": state_latest["suites_total"]})
    for e in reversed(entries):
        bench = ((e.get("benchmark") or {}).get("after") or {})
        metric = ((bench.get("metrics") or {}).get("suites_passed")
                  or {})
        corpus = _CORPUS_RE.search(str(bench.get("clip_id") or ""))
        if _num(metric.get("value")) and corpus:
            recorded.append({
                "source": f"CHANGELOG#{e.get('تسلسل')}",
                "passed": int(metric["value"]),
                "total": int(corpus.group(1))})
            break
    return recorded


def _state_latest_regression(state_path):
    """آخر regression_log_F قابل للقراءة في STATE أو حواجب صريحة.

    قراءة فقط: لا تعديل STATE ولا حالة بناء هنا أبدًا.
    """
    if not os.path.isfile(state_path):
        return None, [f"STATE غائب: {state_path} — مقارنة السجل "
                       "بالحالة إلزامية في المسار الافتراضي (02)"]
    try:
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        return None, [f"STATE فاسد/غير مقروء: {e} — لا يُتجاوز صمتًا"]
    log = state.get("regression_log_F") if isinstance(state, dict) \
        else None
    if not isinstance(log, list) or not log:
        return None, ["STATE بلا regression_log_F قائمة غير فارغة "
                      "— لا أعداد مسجلة للمقارنة"]
    for i in range(len(log) - 1, -1, -1):
        e = log[i]
        if not isinstance(e, dict):
            continue
        after = str(e.get("after") or "")
        suites = _STATE_SUITES_RE.search(after)
        exit_m = _STATE_EXIT_RE.search(after)
        if suites or exit_m:
            return {"index": i + 1,
                    "label": str(e.get("round") or e.get("item")
                                 or e.get("step") or f"#{i + 1}"),
                    "after": after,
                    "suites_passed": int(suites.group(1))
                    if suites else None,
                    "suites_total": int(suites.group(2))
                    if suites else None,
                    "exit": int(exit_m.group(1)) if exit_m else None,
                    "entries": len(log)}, []
    return None, [f"STATE regression_log_F ({len(log)} سجلًا) بلا أي "
                   "«after» فيه مجموعات X/Y أو EXIT= — لا مقارنة ممكنة"]


def _manifest_path(results_path):
    base, _ext = os.path.splitext(str(results_path))
    return base + ".manifest.json"


def _check_source_manifest(results_path, txt_path, source_paths):
    """بند 02: حداثة المصدر ببصمة محتوى لا بـmtime وحده.

    المشغّل يكتب manifest شقيقًا ببصمات المصادر القانونية قبل
    التشغيل وبعده وبصمتي ملفي النتائج. هنا: غياب/فساد manifest،
    أو بصمة نتائج لا تطابق، أو مصدر تغيّر أثناء التشغيل، أو بصمة
    مصدر حالية تخالف المسجلة (ولو ضُبط mtime للخلف) = حجب مسمى.
    يعيد (blockers, evidence_dict). تزوير كل الملفات باتساق
    (مصدر+نتائج+manifest معًا) يبقى خارج كشف بوابة محلية — حد معلن.
    """
    mpath = _manifest_path(results_path)
    ev = {"manifest_path": mpath, "manifest_checked": True,
          "manifest_present": os.path.isfile(mpath),
          "sources_hash_matched": [], "sources_hash_mismatched": []}
    if not ev["manifest_present"]:
        return ([f"manifest بصمات المصادر غائب: {mpath} — نتائج بلا "
                 "بصمات محتوى لا تثبت تغطية الكود الحالي (mtime وحده "
                 "يُضبط يدويًا)، أعد تشغيل الاختبارات بالمشغّل الحالي "
                 "قبل «تم» (02)"], ev)
    try:
        with open(mpath, encoding="utf-8") as f:
            man = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        return ([f"manifest بصمات المصادر فاسد/غير مقروء: {e} — "
                 "لا يُعتمد دليل حداثة مشوّه (02)"], ev)
    if not isinstance(man, dict) \
            or not isinstance(man.get("sources_before"), dict) \
            or not isinstance(man.get("sources_after"), dict):
        return (["manifest بصمات المصادر مشوّه: sources_before/"
                 "sources_after كائنان إلزاميان — لا يُعتمد (02)"], ev)
    blockers = []
    for label, path, key in (
            ("json", results_path, "results_json_sha256"),
            ("txt", txt_path, "results_txt_sha256")):
        recorded = str(man.get(key) or "").lower()
        if not SHA256_RE.match(recorded):
            blockers.append(
                f"manifest بلا بصمة نتائج {label} صالحة ({key}) — "
                "النتائج غير مربوطة بتشغيل موثق (02)")
        elif path and os.path.isfile(path) \
                and _sha256_file(path) != recorded:
            blockers.append(
                f"بصمة نتائج {label} لا تطابق manifest: الملف عُدّل "
                "بعد التشغيل الموثق أو من تشغيل آخر — لا يُعتمد (02)")
    changed = man.get("sources_changed_during_run")
    if not isinstance(changed, list):
        blockers.append("manifest مشوّه: sources_changed_during_run "
                        "قائمة إلزامية — لا يُعتمد (02)")
    elif changed:
        blockers.append(
            f"مصادر تغيّرت أثناء تشغيل الاختبارات نفسه: {changed} — "
            "النتائج لا تغطي نسخة واحدة من الكود، أعد التشغيل (02)")
    before, after = man["sources_before"], man["sources_after"]
    for src in source_paths or []:
        name = os.path.basename(str(src))
        rec_before, rec_after = before.get(name), after.get(name)
        if rec_before != rec_after:
            blockers.append(
                f"مصدر تغيّر أثناء التشغيل (قبل≠بعد في manifest): "
                f"{src} — أعد الاختبارات على نسخة ثابتة (02)")
            ev["sources_hash_mismatched"].append(str(src))
            continue
        if not isinstance(rec_after, str) \
                or not SHA256_RE.match(rec_after):
            blockers.append(
                f"manifest بلا بصمة صالحة للمصدر {src} — حداثته "
                "غير مثبتة بالمحتوى (02)")
            ev["sources_hash_mismatched"].append(str(src))
            continue
        if os.path.isfile(src) and _sha256_file(src) != rec_after.lower():
            blockers.append(
                f"بصمة المصدر الحالية تخالف manifest النتائج: {src} "
                "عُدّل بعد تشغيل الاختبارات (ولو ضُبط mtime للخلف) "
                "— النتائج لا تغطي الكود الحالي، أعد الاختبارات "
                "قبل «تم» (02)")
            ev["sources_hash_mismatched"].append(str(src))
        elif os.path.isfile(src):
            ev["sources_hash_matched"].append(str(src))
    ev["manifest_generated_at"] = man.get("generated_at")
    return blockers, ev


def check_disk_evidence(entries, json_rows, results_path, txt_path,
                        state_path, source_paths, max_age_hours=24.0,
                        now=None, grace_s=2.0):
    """قارن أحدث دليل على القرص بالسجل/STATE؛ fail-closed مسمى.

    يعيد (blockers, evidence, txt_failing): txt_failing مجموعات
    فاشلة في txt لتصنيفها مع فشل json (مسجل/غير مسجل/متناقض).
    state_path/source_paths فارغة تعني تعطيلًا صريحًا معلنًا في
    evidence لا تجاوزًا صامتًا.
    """
    now = now or datetime.now(RIYADH)
    blockers, regressions, stale_sources = [], [], []
    last_stamp = _last_log_stamp(entries)
    if entries and last_stamp is None:
        blockers.append("آخر سجل CHANGELOG بلا وقت_الرياض قابل للقراءة "
                        "— حداثة المصدر/النتائج لا تُقارن، «تم» محجوب")
    stamp = _results_stamp(results_path, txt_path)
    actual_passed = sum(1 for r in json_rows if r["exit"] == 0)
    actual_total = len(json_rows)

    # txt الشقيق: حضور وصيغة وحداثة وتطابق مع json مجموعةً وخروجًا
    txt_rows, txt_total, txt_blockers = parse_results_txt(txt_path) \
        if txt_path else ([], None, [])
    blockers += txt_blockers
    txt_failing = [{"suite": r["suite"], "exit": r["exit"],
                    "tail_failure_count": None, "source": "txt"}
                   for r in txt_rows if r["exit"] != 0]
    if txt_path and os.path.isfile(txt_path):
        age_h = (now - _mtime_dt(txt_path)).total_seconds() / 3600.0
        if age_h < -1.0:
            blockers.append(f"نتائج txt مؤرخة مستقبلًا ({age_h:.1f}س) "
                            "— لا تُعتمد")
        elif age_h > float(max_age_hours):
            blockers.append(f"نتائج txt قديمة: عمرها {age_h:.1f}س > "
                            f"حد {max_age_hours}س — أعد التشغيل قبل «تم»")
        if results_path and os.path.isfile(results_path):
            skew = abs(os.path.getmtime(results_path)
                       - os.path.getmtime(txt_path))
            if skew > 300:
                blockers.append(
                    f"تباعد زمني بين نتائج json وtxt قدره {skew:.0f}ث "
                    "(>300ث): أحدهما من تشغيل آخر/مقطوع — لا يُعتمد "
                    "أيٌّ منهما وحده")
    if txt_rows and json_rows:
        by_json = {r["suite"]: r["exit"] for r in json_rows}
        by_txt = {r["suite"]: r["exit"] for r in txt_rows}
        only_json = sorted(set(by_json) - set(by_txt))
        only_txt = sorted(set(by_txt) - set(by_json))
        if only_json or only_txt:
            blockers.append(
                f"مجموعات json/txt متباعدة: في json فقط {only_json}، "
                f"في txt فقط {only_txt} — فشل قد يختبئ في أحدهما")
        for suite in sorted(set(by_json) & set(by_txt)):
            if by_json[suite] != by_txt[suite]:
                blockers.append(
                    f"خروج متباعد json/txt للمجموعة {suite}: "
                    f"json={by_json[suite]} txt={by_txt[suite]}")

    # STATE: آخر regression وفشله/تراجعه مقابل الفعلي والسجل
    state_latest, state_blockers = (None, [])
    if state_path:
        state_latest, state_blockers = _state_latest_regression(state_path)
        blockers += state_blockers
    if state_latest:
        failed_state = (state_latest["exit"] not in (None, 0)
                        or (state_latest["suites_passed"] is not None
                            and state_latest["suites_total"] is not None
                            and state_latest["suites_passed"]
                            < state_latest["suites_total"]))
        if failed_state:
            named = any(state_latest["label"] in str(
                e.get(f) or "") for e in entries for f in
                ("فشل_مفتوح", "فشل_وُجد_وأُصلح", "يغلق"))
            blockers.append(
                f"آخر regression في STATE فاشل: «{state_latest['label']}» "
                f"after={state_latest['after']!r} "
                + ("ومسمى في حقول فشل السجل — «تم» محجوب حتى إغلاق "
                   "ببرهان" if named else
                   "وغير مسمى في حقول فشل CHANGELOG — فشل غير مسجل "
                   "يحجب «تم» (02)"))
    recorded = _recorded_regression(entries, state_latest)
    for rec in recorded:
        if actual_total and actual_total < rec["total"]:
            msg = (f"تراجع/نقص غير مسجل: مجموعات فعلية {actual_total} "
                   f"أقل من المسجل {rec['total']} في {rec['source']} "
                   "— مجموعة اختفت/لم تُشغَّل ولا سجل بذلك")
            regressions.append(msg); blockers.append(msg)
        if actual_total and actual_passed < rec["passed"]:
            msg = (f"تراجع غير مسجل: ناجحة فعلية {actual_passed}/"
                   f"{actual_total} أقل من المسجل {rec['passed']}/"
                   f"{rec['total']} في {rec['source']}")
            regressions.append(msg); blockers.append(msg)

    # المصدر: أحدث من آخر سجل = غير مسجل؛ أحدث من النتائج = لا تغطية
    source_rows = []
    for src in source_paths or []:
        if not os.path.isfile(src):
            blockers.append(f"مصدر قانوني غائب: {src} — لا مقارنة حداثة")
            source_rows.append({"path": str(src), "missing": True})
            continue
        mtime = _mtime_dt(src)
        newer_log = bool(last_stamp and (mtime - last_stamp)
                         .total_seconds() > grace_s)
        newer_res = bool(stamp and (mtime - stamp)
                         .total_seconds() > grace_s)
        source_rows.append({"path": str(src), "mtime": _iso(mtime),
                            "newer_than_last_log": newer_log,
                            "newer_than_results": newer_res})
        if newer_log:
            msg = (f"مصدر أحدث من آخر سجل CHANGELOG: {src} عُدّل "
                   f"{_iso(mtime)} وآخر سجل {_iso(last_stamp)} — "
                   "تغيير غير مسجل يحجب «تم» حتى يُسجَّل")
            stale_sources.append(msg); blockers.append(msg)
        if newer_res:
            msg = (f"نتائج أقدم من المصدر: {src} عُدّل {_iso(mtime)} "
                   f"وختم النتائج {_iso(stamp)} — النتائج لا تغطي "
                   "الكود الحالي، أعد الاختبارات قبل «تم»")
            stale_sources.append(msg); blockers.append(msg)

    # بصمات محتوى المصادر/النتائج (02): إلزامية متى فُحصت مصادر،
    # وتعطيلها هو تعطيل المصادر الصريح نفسه المعلن في evidence.
    if source_paths:
        man_blockers, man_evidence = _check_source_manifest(
            results_path, txt_path, source_paths)
        blockers += man_blockers
        stale_sources += man_blockers
    else:
        man_evidence = {"manifest_path": _manifest_path(results_path),
                        "manifest_checked": False,
                        "manifest_present": os.path.isfile(
                            _manifest_path(results_path)),
                        "sources_hash_matched": [],
                        "sources_hash_mismatched": []}

    evidence = {
        "source_manifest": man_evidence,
        "txt_path": str(txt_path) if txt_path else None,
        "txt_checked": bool(txt_path),
        "txt_suites": len(txt_rows), "txt_total": txt_total,
        "txt_failing": [f["suite"] for f in txt_failing],
        "state_path": str(state_path) if state_path else None,
        "state_checked": bool(state_path),
        "state_latest_regression": state_latest,
        "state_newer_than_last_log": bool(
            state_path and os.path.isfile(state_path) and last_stamp
            and (_mtime_dt(state_path) - last_stamp)
            .total_seconds() > grace_s),
        "sources_checked": [str(s) for s in source_paths or []],
        "sources": source_rows,
        "last_log_at": _iso(last_stamp),
        "results_stamp": _iso(stamp),
        "results_newer_than_last_log": bool(
            stamp and last_stamp
            and (stamp - last_stamp).total_seconds() > grace_s),
        "actual_passed": actual_passed, "actual_total": actual_total,
        "recorded_regression": recorded,
        "unrecorded_regressions": regressions,
        "stale_sources": stale_sources,
    }
    return blockers, evidence, txt_failing


def _resolve_disk_paths(path, results_path, results_txt_path,
                        state_path, source_paths):
    """«auto» = الافتراضي الحقيقي الصارم؛ None/[] تعطيل صريح معلن."""
    if results_txt_path == "auto":
        base, ext = os.path.splitext(str(results_path))
        txt = base + ".txt" if ext.lower() == ".json" \
            else str(results_path) + ".txt"
    else:
        txt = results_txt_path
    is_default = os.path.abspath(str(path)) == os.path.abspath(DEFAULT_LOG) \
        or os.path.abspath(str(results_path)) == \
        os.path.abspath(DEFAULT_RESULTS)
    if state_path == "auto":
        if is_default:
            state = DEFAULT_STATE
        else:
            log_dir = os.path.dirname(os.path.abspath(str(path)))
            state = next((c for c in (os.path.join(log_dir, "STATE.json"),
                                      os.path.join(log_dir, "أساس-R",
                                                   "STATE.json"))
                          if os.path.isfile(c)), None)
    else:
        state = state_path
    if source_paths == "auto":
        sources = [os.path.join(HERE, s) for s in CANONICAL_SOURCES] \
            if is_default else []
    else:
        sources = list(source_paths or [])
    return txt, state, sources


def done_gate_checked(item, path=DEFAULT_LOG,
                      results_path=DEFAULT_RESULTS,
                      max_age_hours=24.0, now=None,
                      results_txt_path="auto", state_path="auto",
                      source_paths="auto", grace_s=2.0):
    """بوابة «تم» 02 كاملة: سجل + Q7 إن وُجد تغيير جودة + أحدث
    نتائج فعلية على القرص (json+txt) مقارنةً بـCHANGELOG/STATE
    وحداثة المصدر — لا فشل/تراجع حديث غير مسجل ولا مصدر أحدث
    من آخر سجل يمر. «auto» صارم في المسار الحقيقي؛ تعطيل
    STATE/المصادر صريح فقط (None/[]) ويُعلن في disk_evidence."""
    base = log02.done_gate(item, path)
    reasons = list(base["reasons"])
    entries = log02.read_log(path)
    if any(e.get("بند") == str(item) and e.get("نوع") == "تغيير-جودة"
           for e in entries):
        reasons += [f"Q7: {b}" for b in quality_gate(item, path)["blockers"]]
    rows, res_blockers, age_h = load_results(results_path, max_age_hours,
                                             now=now)
    reasons += res_blockers
    txt_path, state, sources = _resolve_disk_paths(
        path, results_path, results_txt_path, state_path, source_paths)
    disk_blockers, evidence, txt_failing = check_disk_evidence(
        entries, rows, results_path, txt_path, state, sources,
        max_age_hours=max_age_hours, now=now, grace_s=grace_s)
    reasons += disk_blockers
    failing = _failing_suites(rows)
    seen = {f["suite"] for f in failing}
    failing += [f for f in txt_failing if f["suite"] not in seen]
    unrecorded, contradicted, recorded_open = [], [], []
    for f in failing:
        status = _recorded_status(entries, f["suite"])
        if status is None:
            unrecorded.append(f)
            reasons.append(
                f"فشل غير مسجل في السجل: {f['suite']} "
                f"(exit={f['exit']}) فاشلة في النتائج الحديثة ولا "
                "تسمية لها في حقول فشل CHANGELOG — «تم» محجوب (02)")
        elif status == "fixed":
            contradicted.append(f)
            reasons.append(
                f"تناقض سجل/نتائج: {f['suite']} مسجلة «وُجد وأُصلح» "
                f"وما تزال فاشلة فعلًا (exit={f['exit']}) — «تم» محجوب")
        else:
            recorded_open.append(f)
            reasons.append(
                f"فشل مفتوح مسجل وما يزال فاشلًا فعلًا: {f['suite']} "
                f"(exit={f['exit']}) — «تم» محجوب حتى إغلاق ببرهان")
    return {"item": str(item), "allowed": not reasons, "reasons": reasons,
            "base_gate": base, "results_suites": len(rows),
            "results_age_hours": age_h, "failing": failing,
            "unrecorded_failures": unrecorded,
            "contradicted_failures": contradicted,
            "recorded_open_failures": recorded_open,
            "unrecorded_regressions":
                evidence["unrecorded_regressions"],
            "stale_sources": evidence["stale_sources"],
            "disk_evidence": evidence,
            "applied": False, "publish": False}


def assert_done_checked(item, **kw):
    gate = done_gate_checked(item, **kw)
    if not gate["allowed"]:
        raise DoneBlocked02(f"«تم» محجوب للبند {item!r}: "
                            + "؛ ".join(gate["reasons"]))
    return gate


def handle_request(payload, path=DEFAULT_LOG,
                   results_path=DEFAULT_RESULTS,
                   results_txt_path="auto", state_path="auto",
                   source_paths="auto"):
    """HTTP بسطر ربط: {action: quality-record|quality-gate|done-gate}.
    مسارات الأدلة من ربط الخادم لا من الحمولة (لا تجاوز بطلب)."""
    try:
        if not isinstance(payload, dict):
            raise ValueError("الحمولة كائن JSON")
        for k in payload:
            if str(k).strip().lower() in FORBIDDEN_KEYS:
                raise ValueError(f"مفتاح مرفوض صراحة: {k!r}")
        action = payload.get("action")
        if action == "quality-record":
            allowed = {"item", "what", "why", "metric", "before", "after",
                       "benchmark_before", "benchmark_after", "proof_ref",
                       "proof_sha256", "proof_command", "proof_result",
                       "open_failure", "closes"}
            entry = record_quality(
                path=path,
                **{k: v for k, v in payload.items() if k in allowed})
            return {"ok": True, "status": 200, "entry": entry}
        if action == "quality-gate":
            gate = quality_gate(payload.get("item", ""), path)
            return {"ok": gate["allowed"],
                    "status": 200 if gate["allowed"] else 422, "gate": gate}
        if action == "done-gate":
            gate = done_gate_checked(
                payload.get("item", ""), path=path,
                results_path=results_path,
                max_age_hours=float(payload.get("max_age_hours", 24.0)),
                results_txt_path=results_txt_path,
                state_path=state_path, source_paths=source_paths)
            return {"ok": gate["allowed"],
                    "status": 200 if gate["allowed"] else 422, "gate": gate}
        raise ValueError(f"action مجهول {action!r}؛ المسموح "
                         "quality-record/quality-gate/done-gate")
    except (ValueError, DoneBlocked02) as e:
        return {"ok": False, "status": 400, "error": str(e)}


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="بوابة Q7 مفروضة + بوابة تم 02 بنتائج فعلية")
    ap.add_argument("--log", default=DEFAULT_LOG)
    ap.add_argument("--results", default=DEFAULT_RESULTS)
    ap.add_argument("--results-txt", default="auto",
                    help="نتائج txt الشقيقة؛ auto=بجانب json")
    ap.add_argument("--state-path", default="auto",
                    help="STATE للمقارنة؛ auto=الحقيقي في المسار الافتراضي")
    ap.add_argument("--source", action="append", default=None,
                    help="مصدر قانوني لفحص الحداثة (يكرر)؛ "
                         "غيابه=القانونية في المسار الافتراضي")
    ap.add_argument("--max-age-hours", type=float, default=24.0)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("quality-record")
    r.add_argument("payload", help="JSON أو @ملف")
    g = sub.add_parser("quality-gate"); g.add_argument("item")
    d = sub.add_parser("done-gate"); d.add_argument("item")
    rq = sub.add_parser("regression-quality")
    rq.add_argument("--state", default=DEFAULT_STATE)
    rq.add_argument("--proof", default=DEFAULT_REGRESSION_PROOF)
    rq.add_argument("--append", action="store_true",
                    help="ألحق الأهل فعلًا؛ بدونه تصنيف فقط")
    cb = sub.add_parser("clip-benchmark")
    cb.add_argument("--clip", default=DEFAULT_CLIP)
    cb.add_argument("--project", default=DEFAULT_PROJECT)
    cb.add_argument("--out-dir", default=DEFAULT_BENCH_OUT)
    cb.add_argument("--proof", default=DEFAULT_CLIP_PROOF)
    cb.add_argument("--append", action="store_true",
                    help="سجّل سطر جودة ببرهان؛ بدونه قياس فقط")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "quality-record":
            raw = a.payload
            if raw.startswith("@"):
                with open(raw[1:], encoding="utf-8") as f:
                    raw = f.read()
            out = handle_request({"action": "quality-record",
                                  **json.loads(raw)},
                                 path=a.log, results_path=a.results)
            print(json.dumps(out, ensure_ascii=False, indent=1))
            return 0 if out["ok"] else 1
        if a.cmd == "regression-quality":
            if a.append:
                out = append_regression_quality(a.state, a.log,
                                                a.proof)
            else:
                audit = classify_regression_log(a.state)
                out = {k: audit[k] for k in
                       ("total", "counts", "clip_benchmark_entries",
                        "state_sha256")}
                out["eligible_indices"] = [
                    r["index"] for r in audit["rows"]
                    if r["category"] == "eligible"]
            print(json.dumps(out, ensure_ascii=False, indent=1))
            return 0
        if a.cmd == "clip-benchmark":
            out = run_clip_benchmark(a.clip, a.project, a.out_dir,
                                     a.proof, path=a.log,
                                     append=a.append)
            slim = {k: out.get(k) for k in
                    ("kind", "clip", "clip_sha256", "export_final",
                     "export_ok", "sign_off_blocked",
                     "q_integration_conflicts", "comparison",
                     "recorded_sequence", "skipped_already_recorded",
                     "proof_path", "proof_sha256")}
            slim["before"] = {k: out["before"].get(k) for k in
                              ("width", "height", "fps", "duration_s",
                               "proof_score", "lufs",
                               "true_peak_dbtp", "black_seconds",
                               "freeze_seconds", "silence_seconds",
                               "frames_pixel")}
            slim["after"] = {k: out["after"].get(k) for k in
                             ("width", "height", "fps", "duration_s",
                              "proof_score", "lufs", "true_peak_dbtp",
                              "black_seconds", "freeze_seconds",
                              "silence_seconds", "frames_pixel")}
            print(json.dumps(slim, ensure_ascii=False, indent=1))
            return 0 if out["comparison"]["ok"] else 1
        if a.cmd == "quality-gate":
            gate = quality_gate(a.item, a.log)
        else:
            gate = done_gate_checked(
                a.item, path=a.log, results_path=a.results,
                max_age_hours=a.max_age_hours,
                results_txt_path=a.results_txt,
                state_path=a.state_path,
                source_paths=a.source if a.source else "auto")
        print(json.dumps(gate, ensure_ascii=False, indent=1))
        return 0 if gate["allowed"] else 1
    except (ValueError, DoneBlocked02, OSError) as e:
        print(json.dumps({"ok": False, "خطأ": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
