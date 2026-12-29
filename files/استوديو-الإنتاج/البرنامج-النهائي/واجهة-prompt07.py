#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prompt 07 — بنود واجهة ناقصة/جزئية فوق الواجهة القانونية (برنامج.py:8770).

لا خادم جديد ولا مجلد جولة: رقعة HTML واحدة + دوال خادم يستدعيها
برنامج.py. كل بند يُفعَّل ويُختبر على حدة (اختبارات-prompt07-واجهة.py).
لا نشر ولا B-roll بلا اعتماد صريح؛ الاقتراحات عرض فقط.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))

def _load_q24(name, filename):
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(name, os.path.join(HERE, filename))
    _mod = _ilu.module_from_spec(_spec)
    import sys as _sys
    _sys.modules[name] = _mod
    _spec.loader.exec_module(_mod)
    return _mod


_design_q2 = _load_q24("design_tokens_q2", "توكنات-تصميم-Q2.py")
TOKENS = _design_q2.load_design_tokens()
_motion_q4 = _load_q24("motion_config_q4", "إعدادات-موشن-Q4.py")
MOTION_CONFIG = _motion_q4.load_motion_config()
STUDIO = os.path.dirname(HERE)
MEDIA_EXT = {".mp4": "video", ".mov": "video", ".mkv": "video",
             ".webm": "video", ".mp3": "audio", ".wav": "audio",
             ".m4a": "audio", ".ogg": "audio", ".png": "image",
             ".jpg": "image", ".jpeg": "image", ".webp": "image"}


# ---------------------------------------------------------- 4) مصغّرات
def thumbnail_file(clip_source: str, base_dir: str, final_path: str,
                   clip_start: float, source_in: float,
                   out_dir: str) -> str:
    """مصغّرة JPEG لكليب: من مصدره عند source_in، أو من النهائي عند
    موضعه، أو الصورة نفسها. كاش ببصمة (مسار+زمن+حجم)."""
    cand = clip_source if os.path.isabs(clip_source or "") else os.path.join(
        base_dir, clip_source or "")
    src, at = None, 0.0
    if clip_source and os.path.isfile(cand):
        src, at = cand, max(0.0, float(source_in or 0)) + 0.05
    elif os.path.isfile(final_path):
        src, at = final_path, max(0.0, float(clip_start or 0)) + 0.05
    if not src:
        raise ValueError("لا مصدر ولا تصدير نهائي لاستخراج مصغّرة")
    if os.path.splitext(src)[1].lower() in (".png", ".jpg", ".jpeg", ".webp"):
        return src
    key = hashlib.sha256(
        f"{src}|{os.path.getsize(src)}|{at:.3f}".encode()).hexdigest()[:20]
    cache = os.path.join(out_dir, "مصغرات")
    os.makedirs(cache, exist_ok=True)
    dst = os.path.join(cache, key + ".jpg")
    if os.path.isfile(dst) and os.path.getsize(dst) > 0:
        return dst
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{at:.3f}", "-i", src,
         "-frames:v", "1", "-vf", "scale=160:-2", "-q:v", "4",
         "-y", dst + ".tmp.jpg"], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.isfile(dst + ".tmp.jpg"):
        raise ValueError("فشل استخراج المصغّرة: " + r.stderr[-200:])
    os.replace(dst + ".tmp.jpg", dst)
    return dst


# ---------------------------------------------------------- 12) مصادر
def list_sources(roots: list, cap: int = 200) -> list:
    """وسائط محلية تحت جذور مسموحة فقط (استوديو/مشروع/ناتج)."""
    out, seen = [], set()
    for root in roots:
        root = os.path.abspath(root)
        if not os.path.isdir(root):
            continue
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in
                       ("__pycache__", "مصغرات") and not d.startswith(".")]
            for name in sorted(files):
                ext = os.path.splitext(name)[1].lower()
                if ext not in MEDIA_EXT:
                    continue
                path = os.path.join(dirpath, name)
                if path in seen:
                    continue
                seen.add(path)
                out.append({"path": path, "name": name,
                            "kind": MEDIA_EXT[ext],
                            "size": os.path.getsize(path)})
                if len(out) >= cap:
                    return out
    return out


# --------------------------------- 06-01) ملاحظات مكانية على الصورة
def validate_note_xy(x=None, y=None):
    """إحداثي مكاني نسبي اختياري على الصورة: x/y معًا أو لا شيء.

    x=0 الحافة اليسرى الفيزيائية للصورة وx=1 اليمنى، وy=0 الأعلى
    وy=1 الأسفل (اتجاه الصورة نفسه، لا ينعكس مع RTL الواجهة).
    رفض صريح بلا افتراض ولا إلجام: واحد دون الآخر، bool، غير رقم
    (نص/قائمة/None داخل زوج)، NaN/±inf، أو خارج [0,1].
    يعيد None للملاحظة الزمنية الصرفة أو (x, y) float كما أُعطيا."""
    if x is None and y is None:
        return None
    if x is None or y is None:
        raise ValueError("إحداثي الملاحظة المكاني يحتاج x وy معًا "
                         f"(x={x!r}، y={y!r})")
    out = []
    for name, v in (("x", x), ("y", y)):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"إحداثي {name} يجب أن يكون رقمًا في "
                             f"[0,1]، لا {v!r}")
        fv = float(v)
        if not math.isfinite(fv) or not 0.0 <= fv <= 1.0:
            raise ValueError(f"إحداثي {name} خارج [0,1] أو غير "
                             f"منتهٍ: {v!r}")
        out.append(fv)
    return out[0], out[1]


def make_note(time_s, text, x=None, y=None) -> dict:
    """نموذج ملاحظة واحد: {time, text} قائم حرفيًا، و{x, y} يضافان
    فقط عند إحداثي صالح — فالملاحظة بلا إحداثي لا تحمل مفتاحين
    جديدين (توافق خلفي حرفي مع ملاحظات-الواجهة.json القائم)."""
    text = str(text or "").strip()
    if not text:
        raise ValueError("نص الملاحظة فارغ")
    if isinstance(time_s, bool) \
            or not isinstance(time_s, (int, float)) \
            or not math.isfinite(float(time_s)):
        raise ValueError(f"وقت الملاحظة يجب أن يكون رقمًا منتهيًا، "
                         f"لا {time_s!r}")
    note = {"time": round(float(time_s), 2), "text": text}
    xy = validate_note_xy(x, y)
    if xy is not None:
        note["x"], note["y"] = xy
    return note


def load_notes_file(notes_path: str) -> list:
    """قراءة ملف الملاحظات نفسه الذي يقرأه GET /api/notes.

    غياب الملف = لا ملاحظات بعد. ملف موجود تالف/ليس قائمة يُرفض
    صراحة هنا حتى لا يدهسه الحفظ التالي بصمت."""
    if not os.path.isfile(notes_path):
        return []
    try:
        with open(notes_path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError(f"ملف الملاحظات غير مقروء: {e}") from e
    if not isinstance(data, list):
        raise ValueError("ملف الملاحظات ليس قائمة — رُفض دهسه")
    return data


def add_note_to_file(notes_path: str, time_s, text,
                     x=None, y=None) -> dict:
    """إضافة ملاحظة (مكانية أو زمنية) وحفظ ذرّي بنفس صيغة القائم:
    قائمة JSON في ملاحظات-الواجهة.json، tmp ثم os.replace.
    التحقق كامل قبل أي كتابة، فالرفض لا يغيّر الملف."""
    note = make_note(time_s, text, x, y)
    notes = load_notes_file(notes_path) + [note]
    parent = os.path.dirname(os.path.abspath(notes_path))
    os.makedirs(parent, exist_ok=True)
    tmp = notes_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(notes, f, ensure_ascii=False, indent=1)
    os.replace(tmp, notes_path)
    return note


# ------------------------------------------- 18/19) مراجعة وregression
def parse_checklist(md_path: str) -> list:
    """بنود R10 من ملفها نفسه (مصدر واحد)، بمجموعاتها."""
    items, group = [], ""
    with open(md_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("## "):
                group = line[3:].strip()
            elif line.startswith("- [ ]"):
                items.append({"id": f"c{len(items)+1}", "group": group,
                              "text": line[5:].strip()})
    return items


def _riyadh_tz():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("Asia/Riyadh")
    except Exception:
        return timezone(timedelta(hours=3), "Asia/Riyadh")


def _iso_riyadh(ts: float) -> str:
    return datetime.fromtimestamp(ts, _riyadh_tz()).isoformat(
        timespec="seconds")


def _parse_iso(value):
    """ISO صريح فقط؛ أي صيغة أخرى = None معلن لا تاريخ مخترع."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=_riyadh_tz())
    return dt


def _source_meta(path: str, read_ts: float) -> dict:
    meta = {"path": path, "exists": os.path.isfile(path),
            "mtime": None, "age_seconds": None, "size": None,
            "status": "missing", "error": None}
    if not meta["exists"]:
        meta["error"] = f"المصدر غائب: {path}"
        return meta
    st = os.stat(path)
    meta.update(mtime=_iso_riyadh(st.st_mtime),
                age_seconds=max(0.0, round(read_ts - st.st_mtime, 1)),
                size=st.st_size, status="ok")
    return meta


def _load_json_source(path: str, label: str):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise ValueError(f"{label} غير مقروء: {e}") from e
    except ValueError as e:
        raise ValueError(f"{label} تالف (JSON غير صالح): {e}") from e


def _normalize_regression_entry(entry: dict, index: int) -> dict:
    """قيود regression_log_F غير متجانسة تاريخيًا (step/result أو
    round/item + before/after): تطبيع عرض فقط، القيم حرفية كما هي،
    والزمن الغائب يبقى None معلنًا لا يُستنتج من تاريخ المصدر."""
    at = entry.get("at") or entry.get("when") or entry.get("date")
    return {
        "index": index,
        "label": (entry.get("round") or entry.get("item")
                  or entry.get("step") or entry.get("scope")),
        "at": at if isinstance(at, str) and at.strip() else None,
        "at_recorded": bool(isinstance(at, str) and at.strip()),
        "before": entry.get("before"),
        "after": entry.get("after"),
        "result": entry.get("result"),
        "targeted": entry.get("targeted") or entry.get("unit"),
    }


def regression_dashboard(state_path: str, proof_path: str,
                         changelog_path: str | None = None,
                         results_path: str | None = None) -> dict:
    """07-19: لوحة «ما تغيّر منذ آخر regression» بقراءة حية عند كل
    طلب (بلا كاش ولا نسخة مضمّنة) من STATE.json وCHANGELOG.jsonl
    وبرهان R2 ونتائج-كل-الاختبارات.json القائمة.

    تعرض آخر regression قبل/بعد وزمنه كما سُجّل (أو «غير مسجل»
    صراحة)، وبنود done/blocked/pending، وتاريخ كل مصدر (generated_at
    وmtime وعمره عند القراءة) فتأخّر تحديث أي مصدر ظاهر لا مخفي.
    غياب/فساد أي مصدر = ok=False وخطأ مسمّى في errors وقسمه None،
    بلا أي رقم مخترع وبلا ابتلاع صامت كما كان برهان R2 سابقًا."""
    state_dir = os.path.dirname(os.path.abspath(state_path))
    root = (os.path.dirname(state_dir)
            if os.path.basename(state_dir) == "أساس-R" else state_dir)
    changelog_path = changelog_path or os.path.join(root, "CHANGELOG.jsonl")
    results_path = results_path or os.path.join(
        root, "نتائج-كل-الاختبارات.json")
    read_ts = time.time()
    paths = {"state": state_path, "changelog": changelog_path,
             "proof": proof_path, "results": results_path}
    out = {"ok": True, "live": True, "read_at": _iso_riyadh(read_ts),
           "state_generated_at": None, "entries": [], "items": [],
           "counts": None, "blocked_items": [], "pending_items": [],
           "last_regression": None, "changelog": None,
           "test_results": None, "verify": None,
           "sources": {k: _source_meta(p, read_ts)
                       for k, p in paths.items()},
           "errors": [],
           "note": "قراءة حية عند كل طلب بلا كاش من STATE.json "
                   "وCHANGELOG.jsonl وبرهان R2 ونتائج الاختبارات؛ "
                   "تاريخ كل مصدر معروض فأي تأخر تحديث ظاهر"}

    def fail(key: str, message: str) -> None:
        out["ok"] = False
        out["sources"][key]["status"] = (
            "missing" if not out["sources"][key]["exists"] else "error")
        out["sources"][key]["error"] = message
        out["errors"].append({"source": key, "error": message})

    # --- STATE.json: بنود + سجل regression
    try:
        if not out["sources"]["state"]["exists"]:
            raise ValueError(f"STATE.json غائب: {state_path}")
        state = _load_json_source(state_path, "STATE.json")
        if not isinstance(state, dict):
            raise ValueError("STATE.json ليس كائن JSON")
        generated = state.get("generated_at")
        if not isinstance(generated, str) or not generated.strip():
            raise ValueError("STATE.json بلا generated_at صريح")
        items = state.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError("STATE.json بلا قائمة items")
        counts = {"done": 0, "blocked": 0, "pending": 0}
        norm_items = []
        for it in items:
            if not isinstance(it, dict) or not it.get("id") \
                    or it.get("status") not in counts:
                raise ValueError(
                    f"بند STATE غير صالح (id/status): {it!r:.120}")
            counts[it["status"]] += 1
            norm_items.append({"id": it["id"], "status": it["status"],
                               "title": it.get("title")})
        entries = state.get("regression_log_F")
        if not isinstance(entries, list) or not entries \
                or not all(isinstance(e, dict) for e in entries):
            raise ValueError("STATE.json بلا regression_log_F صالح")
        out["state_generated_at"] = generated
        out["entries"] = entries
        out["items"] = norm_items
        out["counts"] = {**counts, "total": len(norm_items)}
        out["blocked_items"] = [i for i in norm_items
                                if i["status"] == "blocked"]
        out["pending_items"] = [i for i in norm_items
                                if i["status"] == "pending"]
        out["last_regression"] = _normalize_regression_entry(
            entries[-1], len(entries) - 1)
    except ValueError as e:
        fail("state", str(e))

    # --- CHANGELOG.jsonl: كل سطر JSON صالح أو رفض كامل معلن
    try:
        if not out["sources"]["changelog"]["exists"]:
            raise ValueError(f"CHANGELOG.jsonl غائب: {changelog_path}")
        records = []
        with open(changelog_path, encoding="utf-8") as f:
            for lineno, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except ValueError as e:
                    raise ValueError(
                        f"CHANGELOG.jsonl تالف عند السطر {lineno}: {e}"
                    ) from e
                if not isinstance(rec, dict):
                    raise ValueError(
                        f"CHANGELOG.jsonl سطر {lineno} ليس كائنًا")
                records.append(rec)
        if not records:
            raise ValueError("CHANGELOG.jsonl فارغ: لا قيود")
        recent = [{"seq": r.get("تسلسل"), "at": r.get("وقت_الرياض"),
                   "item": r.get("بند"), "kind": r.get("نوع"),
                   "what": r.get("ماذا")} for r in records[-5:]]
        last = out["last_regression"] or {}
        last_dt = _parse_iso(last.get("at"))
        if last_dt is not None:
            since = [r for r in records
                     if (_parse_iso(r.get("وقت_الرياض")) or last_dt)
                     > last_dt]
            since_count, basis = len(since), (
                f"قيود CHANGELOG بعد زمن آخر regression "
                f"المسجل ({last['at']})")
        else:
            since_count, basis = None, (
                "زمن آخر regression غير مسجل في قيده: لا فرق "
                "زمني مخترع، تُعرض أحدث قيود CHANGELOG كما هي")
        out["changelog"] = {"count": len(records), "last": recent[-1],
                            "recent": recent,
                            "since_last_regression": since_count,
                            "since_basis": basis}
    except (OSError, ValueError) as e:
        fail("changelog", str(e) if isinstance(e, ValueError)
             else f"CHANGELOG.jsonl غير مقروء: {e}")

    # --- برهان R2 verify: غيابه/فساده معلن لا صامت
    try:
        if not out["sources"]["proof"]["exists"]:
            raise ValueError(f"برهان R2 غائب: {proof_path}")
        proof = _load_json_source(proof_path, "برهان R2")
        if not isinstance(proof, dict) \
                or not isinstance(proof.get("ok"), bool) \
                or not isinstance(proof.get("checks"), list):
            raise ValueError("برهان R2 بلا ok/checks صالحين")
        out["verify"] = {"ok": proof["ok"],
                         "suites": proof.get("suites"),
                         "checks": proof["checks"],
                         "checks_passed": sum(
                             1 for c in proof["checks"]
                             if isinstance(c, dict) and c.get("ok")),
                         "checks_total": len(proof["checks"])}
    except ValueError as e:
        fail("proof", str(e))

    # --- نتائج الاختبارات القائمة (لا تشغيل جديد هنا)
    try:
        if not out["sources"]["results"]["exists"]:
            raise ValueError(
                f"نتائج الاختبارات غائبة: {results_path}")
        results = _load_json_source(results_path, "نتائج الاختبارات")
        if not isinstance(results, list) or not results:
            raise ValueError("نتائج الاختبارات ليست قائمة غير فارغة")
        failed, total_seconds = [], 0.0
        for r in results:
            if not isinstance(r, dict) or not r.get("suite") \
                    or isinstance(r.get("exit"), bool) \
                    or not isinstance(r.get("exit"), int) \
                    or isinstance(r.get("seconds"), bool) \
                    or not isinstance(r.get("seconds"), (int, float)) \
                    or not math.isfinite(float(r["seconds"])):
                raise ValueError(
                    f"قيد نتائج اختبارات غير صالح: {r!r:.120}")
            total_seconds += float(r["seconds"])
            if r["exit"] != 0:
                failed.append({"suite": r["suite"], "exit": r["exit"]})
        out["test_results"] = {
            "suites_total": len(results),
            "suites_passed": len(results) - len(failed),
            "failed": failed,
            "total_seconds": round(total_seconds, 1)}
    except ValueError as e:
        fail("results", str(e))

    if out["errors"]:
        out["error"] = "؛ ".join(e["error"] for e in out["errors"])
    return out


# --------------------------------- 5) undo/redo إنشاء مشروع + تصدير
MUTATION_CAP = 50          # سقف معلن: قيود undo+redo معًا
MUTATIONS_SCHEMA = "story-nox-mutations/1"


class MutationHistory:
    """تاريخ دائم موحّد لإنشاء المشاريع والتصدير (07-05).

    يُحفظ ذرّيًا (tmp+fsync+os.replace) في history_path بجانب
    المشروع، ببصمة sha256 على الحمولة القانونية: أي تعديل خارجي
    يُكشف عند التحميل فيُعزل الملف كما هو (لا يُدهس ولا يُحذف)
    ويُعلن warning في state() ويبدأ تاريخ فارغ. السقف MUTATION_CAP
    قيدًا (undo+redo): الأقدم يُسقط وتُزال لقطاته هو فقط إن لم
    تعد مرجوعة. ملف مشروع منشأ لا يُحذف أبدًا؛ وتراجع أول تصدير
    (لا نهائي قبله) ينقل النهائي المنشأ إلى snapshot_dir محفوظًا
    بدل حذفه، والإعادة تستعيده من لقطة «بعد».
    بلا history_path يبقى تاريخ جلسة (توافق وحدات قديمة) معلنًا
    persistent=False في state().
    """

    def __init__(self, snapshot_dir: str, history_path: str | None = None,
                 cap: int = MUTATION_CAP):
        import threading as _th
        self.snapshot_dir = os.path.abspath(snapshot_dir)
        self.history_path = (os.path.abspath(history_path)
                             if history_path else None)
        self.cap = max(1, int(cap))
        self._lock = _th.RLock()
        self._undo: list = []
        self._redo: list = []
        self._seq = 0
        self.warning = None
        if self.history_path:
            self._load()

    # -- دوام: بصمة + ذرّي + عزل عند التلاعب
    @staticmethod
    def _fingerprint(payload: dict) -> str:
        canon = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(canon).hexdigest()

    def _payload(self) -> dict:
        return {"schema": MUTATIONS_SCHEMA, "cap": self.cap,
                "seq": self._seq, "undo": self._undo, "redo": self._redo}

    def _persist(self) -> None:
        if not self.history_path:
            return
        payload = self._payload()
        doc = {**payload, "fingerprint": self._fingerprint(payload)}
        parent = os.path.dirname(self.history_path)
        os.makedirs(parent, exist_ok=True)
        tmp = self.history_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.history_path)

    @staticmethod
    def _valid_entry(e) -> bool:
        if not isinstance(e, dict) or not isinstance(e.get("label"), str):
            return False
        if e.get("type") == "create_project":
            return all(isinstance(e.get(k), str)
                       for k in ("previous", "created"))
        if e.get("type") == "export":
            return (isinstance(e.get("final_path"), str)
                    and isinstance(e.get("after"), str)
                    and isinstance(e.get("after_sha"), str)
                    and (e.get("before") is None
                         or isinstance(e.get("before"), str)))
        return False

    def _load(self) -> None:
        if not os.path.isfile(self.history_path):
            return
        try:
            with open(self.history_path, encoding="utf-8") as f:
                doc = json.load(f)
            if not isinstance(doc, dict) \
                    or doc.get("schema") != MUTATIONS_SCHEMA:
                raise ValueError("مخطط غير معروف")
            payload = {k: doc.get(k)
                       for k in ("schema", "cap", "seq", "undo", "redo")}
            if doc.get("fingerprint") != self._fingerprint(payload):
                raise ValueError("بصمة لا تطابق الحمولة (تعديل خارجي؟)")
            if not isinstance(payload["undo"], list) \
                    or not isinstance(payload["redo"], list) \
                    or not all(self._valid_entry(e)
                               for e in payload["undo"] + payload["redo"]):
                raise ValueError("قيود غير صالحة")
            self._undo, self._redo = payload["undo"], payload["redo"]
            self._seq = int(payload["seq"] or 0)
            self._trim()
        except (OSError, ValueError, TypeError) as e:
            stamp = int(time.time() * 1000)
            quarantined = f"{self.history_path}.معزول-{stamp}"
            try:
                os.replace(self.history_path, quarantined)
            except OSError:
                quarantined = self.history_path + " (تعذر العزل)"
            self._undo, self._redo, self._seq = [], [], 0
            self.warning = (f"سجل تراجع الإنشاء/التصدير غير موثوق "
                            f"({e}) — عُزل كما هو في {quarantined} "
                            f"وبدأ تاريخ فارغ؛ لم يُحذف شيء")

    def _trim(self) -> None:
        """سقف معلن: إسقاط الأقدم من undo ثم redo، ولقطاته فقط."""
        dropped = []
        while len(self._undo) + len(self._redo) > self.cap:
            dropped.append(self._undo.pop(0) if self._undo
                           else self._redo.pop(0))
        if not dropped:
            return
        kept = {e.get(k) for e in self._undo + self._redo
                for k in ("before", "after")}
        for e in dropped:
            for k in ("before", "after"):
                snap = e.get(k)
                if snap and snap not in kept and os.path.isfile(snap) \
                        and os.path.dirname(os.path.abspath(snap)) \
                        == self.snapshot_dir:
                    try:
                        os.remove(snap)   # لقطة أنشأناها نحن فقط
                    except OSError:
                        pass

    # -- لقطات ملف النهائي
    def _snapshot(self, path: str) -> str | None:
        if not os.path.isfile(path):
            return None
        os.makedirs(self.snapshot_dir, exist_ok=True)
        self._seq += 1
        dst = os.path.join(
            self.snapshot_dir,
            f"لقطة-{int(time.time()*1000)}-{self._seq}.mp4")
        shutil.copyfile(path, dst)
        return dst

    @staticmethod
    def _sha(path: str | None) -> str | None:
        if not path or not os.path.isfile(path):
            return None
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()

    def _restore(self, snapshot: str | None, final_path: str):
        """استعادة لقطة، أو نقل المنشأ محفوظًا إن لم يوجد قبل.
        يعيد مسار المحفوظ أو None؛ لا حذف لملف منشأ أبدًا."""
        if snapshot is None:            # لم يوجد نهائي قبل التصدير
            if not os.path.isfile(final_path):
                return None
            os.makedirs(self.snapshot_dir, exist_ok=True)
            self._seq += 1
            kept = os.path.join(
                self.snapshot_dir,
                f"منشأ-متراجع-عنه-{int(time.time()*1000)}-{self._seq}.mp4")
            os.replace(final_path, kept)
            return kept
        os.makedirs(os.path.dirname(os.path.abspath(final_path)),
                    exist_ok=True)
        tmp = final_path + ".p07-restore.tmp"
        shutil.copyfile(snapshot, tmp)
        os.replace(tmp, final_path)
        return None

    # -- تسجيل
    def record_create(self, previous_path: str,
                      created_path: str) -> dict:
        with self._lock:
            entry = {"type": "create_project",
                     "previous": os.path.abspath(previous_path),
                     "created": os.path.abspath(created_path),
                     "label": "إنشاء مشروع "
                              + os.path.basename(created_path),
                     "at": time.time()}
            self._undo.append(entry)
            self._redo.clear()
            self._trim()
            self._persist()
            return entry

    def begin_export(self, final_path: str) -> dict:
        """قبل بدء التصدير: لقطة النهائي الحالي (أو غيابه)."""
        with self._lock:
            final_path = os.path.abspath(final_path)
            snap = self._snapshot(final_path)
            return {"final_path": final_path, "before": snap,
                    "before_sha": self._sha(snap)}

    def finish_export(self, token: dict) -> dict:
        """بعد نجاح التصدير: لقطة النهائي الجديد ودفع قيد تراجع."""
        with self._lock:
            snap = self._snapshot(token["final_path"])
            if snap is None:
                raise ValueError("اكتمل التصدير بلا ملف نهائي — لا قيد تراجع")
            entry = {"type": "export", "final_path": token["final_path"],
                     "before": token.get("before"),
                     "before_sha": token.get("before_sha"),
                     "after": snap, "after_sha": self._sha(snap),
                     "label": "تصدير " + os.path.basename(token["final_path"]),
                     "at": time.time()}
            self._undo.append(entry)
            self._redo.clear()
            self._trim()
            self._persist()
            return entry

    def cancel_export(self, token: dict) -> None:
        """تصدير فاشل: تُزال لقطة «قبل» التي أنشأناها نحن فقط."""
        snap = (token or {}).get("before")
        if snap and os.path.isfile(snap) \
                and os.path.dirname(os.path.abspath(snap)) \
                == self.snapshot_dir:
            os.remove(snap)

    # -- تراجع/إعادة
    def state(self) -> dict:
        return {"can_undo": bool(self._undo),
                "can_redo": bool(self._redo),
                "undo_label": self._undo[-1]["label"] if self._undo else None,
                "redo_label": self._redo[-1]["label"] if self._redo else None,
                "undo_count": len(self._undo),
                "redo_count": len(self._redo),
                "cap": self.cap,
                "persistent": bool(self.history_path),
                "history_path": self.history_path,
                "warning": self.warning,
                "note": "تاريخ دائم بجانب المشروع بسقف معلن؛ تراجع "
                        "الإنشاء يعيد تفعيل السابق ولا يحذف ملف "
                        "المنشأ؛ تراجع التصدير يستعيد لقطة ما قبله "
                        "وينقل المنشأ محفوظًا إن لم يوجد قبل"}

    def _apply(self, entry: dict, direction: str, switch_fn,
               force: bool) -> dict:
        if entry["type"] == "create_project":
            target = entry["previous"] if direction == "undo" \
                else entry["created"]
            result = {"action": "switch_project", "path": target}
            if switch_fn is not None:
                result["switch"] = switch_fn(target)
            return result
        expect = entry["after_sha"] if direction == "undo" \
            else entry["before_sha"]
        current = self._sha(entry["final_path"])
        if not force and current != expect:
            raise ValueError(
                "النهائي تغيّر بعد هذا التصدير/التراجع — رُفض "
                "حتى لا يُدهس تغيير خارجي (force صريح يتجاوز)")
        snap = entry["before"] if direction == "undo" else entry["after"]
        kept = self._restore(snap, entry["final_path"])
        return {"action": "restore_final",
                "final_path": entry["final_path"],
                "final_exists": os.path.isfile(entry["final_path"]),
                "preserved_created": kept}

    def _step(self, direction: str, switch_fn, force: bool) -> dict:
        with self._lock:
            src = self._undo if direction == "undo" else self._redo
            dst = self._redo if direction == "undo" else self._undo
            if not src:
                raise ValueError(
                    "لا إنشاء/تصدير للتراجع عنه" if direction == "undo"
                    else "لا إنشاء/تصدير لإعادته")
            entry = src[-1]             # نظرة فقط حتى ينجح التطبيق
            result = self._apply(entry, direction, switch_fn, force)
            src.pop()
            dst.append(entry)
            try:
                self._persist()
            except Exception:
                dst.pop()
                src.append(entry)
                try:                    # عكس التطبيق قدر الإمكان
                    self._apply(entry,
                                "redo" if direction == "undo" else "undo",
                                switch_fn, True)
                except Exception:
                    pass
                raise
            key = "undone" if direction == "undo" else "redone"
            return {"ok": True, key: entry["label"], **result,
                    **self.state()}

    def undo(self, switch_fn=None, force: bool = False) -> dict:
        return self._step("undo", switch_fn, force)

    def redo(self, switch_fn=None, force: bool = False) -> dict:
        return self._step("redo", switch_fn, force)


# --------------------------------- فهرس التايملاين (بحث/تصفية)
def _norm_search(text) -> str:
    """تطبيع بحث عربي: تشكيل/تطويل يُزال، همزات/ة/ى تُوحّد."""
    t = str(text or "").lower()
    t = re.sub(r"[\u064b-\u0652\u0640*]", "", t)
    for a, b in (("إ", "ا"), ("أ", "ا"), ("آ", "ا"),
                 ("ة", "ه"), ("ى", "ي"), ("ؤ", "و"), ("ئ", "ي")):
        t = t.replace(a, b)
    return t.strip()


def timeline_index(view: dict, q: str = "", kind: str = "",
                   track: str = "", limit=500) -> dict:
    """فهرس عناصر التايملاين من عرض timeline_view نفسه.

    عناصر: كليبات كل المسارات (نص الكابشن في text/label) +
    بطاقات طلبات التعديل. تصفية: q نصي مطبّع عربيًا على
    id/label/text/source/مسار/نوع، kind يطابق نوع الكليب أو
    نوع مساره، track معرّف مسار حرفي. حالة Q لا تُخترع:
    q_status=None (غير مقاس هنا؛ القياس /api/quality/clips).
    limit 1..2000 رفضًا صريحًا لا إلجامًا، وtruncated معلن.
    """
    if isinstance(limit, bool):
        raise ValueError("limit يجب أن يكون عددًا صحيحًا 1..2000")
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("limit يجب أن يكون عددًا صحيحًا 1..2000")
    if not 1 <= limit <= 2000:
        raise ValueError("limit خارج 1..2000")
    q, kind, track = str(q or ""), str(kind or ""), str(track or "")
    if len(q) > 200:
        raise ValueError("نص البحث أطول من 200 حرف")
    items, kinds, tracks = [], {}, {}
    for tr in (view or {}).get("tracks") or []:
        tracks[tr.get("id")] = {"id": tr.get("id"),
                                "kind": tr.get("kind"), "count": 0}
        for c in tr.get("clips") or []:
            tracks[tr.get("id")]["count"] += 1
            kinds[c.get("kind")] = kinds.get(c.get("kind"), 0) + 1
            items.append({
                "id": c.get("id"), "kind": c.get("kind"),
                "track_id": tr.get("id"), "track_kind": tr.get("kind"),
                "start": c.get("start"), "end": c.get("end"),
                "duration": c.get("duration"),
                "label": c.get("label") or "",
                "text": c.get("text") or "",
                "source": c.get("source") or "",
                "q_status": None})
    for card in (view or {}).get("cards") or []:
        if card.get("kind") != "edit_request":
            continue
        kinds["edit_request"] = kinds.get("edit_request", 0) + 1
        items.append({
            "id": card.get("id"), "kind": "edit_request",
            "track_id": None, "track_kind": None,
            "start": card.get("start"), "end": card.get("end"),
            "duration": 0, "label": card.get("label") or "",
            "text": card.get("label") or "", "source": "",
            "status": card.get("status"), "q_status": None})
    items.sort(key=lambda x: (x["start"] or 0, str(x["track_id"] or ""),
                              str(x["id"] or "")))
    nq = _norm_search(q)
    matched = [x for x in items
               if (not kind or kind in (x["kind"], x["track_kind"]))
               and (not track or track == x["track_id"])
               and (not nq or nq in _norm_search(" ".join(
                   str(x.get(k) or "") for k in
                   ("id", "label", "text", "source", "track_id",
                    "kind", "track_kind"))))]
    return {"items": matched[:limit], "total": len(matched),
            "returned": min(len(matched), limit),
            "truncated": len(matched) > limit, "limit": limit,
            "query": {"q": q, "kind": kind, "track": track},
            "facets": {"kinds": [{"kind": k, "count": v} for k, v
                                 in sorted(kinds.items(),
                                           key=lambda kv: str(kv[0]))],
                       "tracks": list(tracks.values())},
            "note": "q_status غير مقاس في الفهرس (لا اختراع)؛ "
                    "قياس Q من /api/quality/clips"}


# --------------------------------------- 7) شارات Q لكل كليب منفردًا
_Q_CLIP_CACHE: dict = {}


def _load_quality_v2():
    import importlib.util
    path = os.path.join(HERE, "تحسين-كابشن-محاذاة.py")
    spec = importlib.util.spec_from_file_location(
        "p07_quality_v2", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def probe_media(path: str) -> dict:
    """مدة/fps/فريمات متوقعة من ffprobe (للبندين 7 و10)."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,avg_frame_rate,nb_frames",
         "-show_entries", "format=duration", "-of", "json", path],
        capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError("ffprobe فشل: " + r.stderr[-200:])
    d = json.loads(r.stdout or "{}")
    st = (d.get("streams") or [{}])[0]
    dur = float((d.get("format") or {}).get("duration") or 0)
    num, _, den = str(st.get("avg_frame_rate") or "0/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    nb = st.get("nb_frames")
    total = int(nb) if str(nb or "").isdigit() else int(round(dur * fps))
    return {"duration": dur, "fps": fps, "total_frames": total,
            "width": st.get("width"), "height": st.get("height")}


Q1_ORIGINAL_SOURCE = "original_final_ffprobe_packets"


def _q1_blocked(reason: str) -> ValueError:
    return ValueError(
        "Q1 محجوب صراحة — الأصل غائب/فاسد ولا شارات Q مخترعة: "
        + reason)


def _finite_positive(value, what: str) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise _q1_blocked(f"{what} غير رقمي في ffprobe: {value!r}")
    if not math.isfinite(num) or num <= 0:
        raise _q1_blocked(f"{what} غير صالح في ffprobe: {value!r}")
    return num


def probe_original_q1(final_path: str) -> dict:
    """بيانات النهائي الأصلي الفعلية لـQ1: ffprobe حجم/مدة/مسارات.

    لا استخراج ولا إعادة ترميز هنا. غياب الأصل أو فساده (ffprobe
    فاشل/JSON تالف/لا مسار فيديو/مدة أو حجم أو مقاس أو fps غير
    صالح) رفض صريح ValueError قبل أي قياس أو شارة.
    """
    if not final_path or not os.path.isfile(final_path):
        raise _q1_blocked(
            "لا تصدير نهائي بعد — صدّر أولًا لقياس Q لكل كليب "
            f"(الأصل غائب: {final_path!r})")
    size = os.path.getsize(final_path)
    if size <= 0:
        raise _q1_blocked(f"الأصل فارغ الحجم: {final_path!r}")
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size,bit_rate:stream=index,codec_type,"
         "codec_name,width,height,avg_frame_rate,r_frame_rate,"
         "bit_rate,sample_rate,channels",
         "-of", "json", final_path],
        capture_output=True, text=True)
    if r.returncode != 0:
        raise _q1_blocked("ffprobe فشل على الأصل: "
                          + (r.stderr or "")[-200:])
    try:
        d = json.loads(r.stdout or "{}")
    except ValueError as e:
        raise _q1_blocked(f"مخرجات ffprobe للأصل تالفة: {e}")
    fmt = d.get("format") or {}
    streams = d.get("streams") or []
    if not isinstance(streams, list) or not streams:
        raise _q1_blocked("لا مسارات في الأصل حسب ffprobe")
    duration = _finite_positive(fmt.get("duration"), "مدة الأصل")
    fmt_size = fmt.get("size")
    if fmt_size is not None:
        fmt_size = int(_finite_positive(fmt_size, "حجم الأصل"))
        if fmt_size != size:
            raise _q1_blocked(
                f"حجم ffprobe ({fmt_size}) يخالف حجم الملف الفعلي "
                f"({size}) — أصل فاسد/متغيّر أثناء القياس")
    video = next((s for s in streams
                  if s.get("codec_type") == "video"), None)
    if video is None:
        raise _q1_blocked("لا مسار فيديو في الأصل حسب ffprobe")
    width = int(_finite_positive(video.get("width"), "عرض الأصل"))
    height = int(_finite_positive(video.get("height"), "ارتفاع الأصل"))
    rate = str(video.get("avg_frame_rate")
               or video.get("r_frame_rate") or "")
    num, _, den = rate.partition("/")
    try:
        fps = float(num) / float(den or 1)
    except (TypeError, ValueError, ZeroDivisionError):
        raise _q1_blocked(f"fps الأصل غير صالح في ffprobe: {rate!r}")
    fps = round(_finite_positive(fps, "fps الأصل"), 3)
    audio = next((s for s in streams
                  if s.get("codec_type") == "audio"), None)
    stream_rows = []
    for s in streams:
        row = {"index": s.get("index"),
               "codec_type": s.get("codec_type"),
               "codec_name": s.get("codec_name")}
        for k in ("width", "height", "sample_rate", "channels"):
            if s.get(k) is not None:
                try:
                    row[k] = int(s[k])
                except (TypeError, ValueError):
                    row[k] = s[k]
        if s.get("bit_rate") is not None:
            try:
                row["bit_rate_kbps"] = round(
                    float(s["bit_rate"]) / 1000, 3)
            except (TypeError, ValueError):
                pass
        stream_rows.append(row)
    return {"source": Q1_ORIGINAL_SOURCE,
            "path": os.path.abspath(final_path),
            "size_bytes": size,
            "duration_s": round(duration, 3),
            "container_bitrate_kbps": round(
                size * 8 / duration / 1000),
            "format_bit_rate_kbps": (
                round(float(fmt["bit_rate"]) / 1000, 3)
                if str(fmt.get("bit_rate") or "").replace(
                    ".", "", 1).isdigit() else None),
            "width": width, "height": height, "fps": fps,
            "has_audio": audio is not None,
            "audio_rate": (int(audio["sample_rate"])
                           if audio and str(
                               audio.get("sample_rate") or ""
                           ).isdigit() else None),
            "streams": stream_rows}


def _probe_original_packets(final_path: str) -> list:
    """حزم الأصل (pts/حجم/مسار) من ffprobe بلا فك ترميز/إعادة ترميز."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "packet=stream_index,pts_time,dts_time,size",
         "-of", "csv=p=0", final_path],
        capture_output=True, text=True)
    if r.returncode != 0:
        raise _q1_blocked("ffprobe حزم الأصل فشل: "
                          + (r.stderr or "")[-200:])
    packets = []
    for line in (r.stdout or "").splitlines():
        parts = line.strip().split(",")
        if len(parts) != 4:
            continue
        idx, pts, dts, size = parts
        try:
            at = float(pts) if pts not in ("", "N/A") else float(dts)
            nbytes = int(size)
            stream_index = int(idx)
        except (TypeError, ValueError):
            continue
        if math.isfinite(at) and nbytes > 0:
            packets.append((at, nbytes, stream_index))
    if not packets:
        raise _q1_blocked("لا حزم قابلة للقياس في الأصل حسب ffprobe")
    return packets


def _q1_window_from_original(original: dict, packets: list,
                             start: float, dur: float) -> dict:
    """بت ريت نافذة الكليب من حزم الأصل نفسه: مجموع بايتات الحزم
    التي pts لها في [start, start+dur) ×8 ÷ مدة النافذة. لا مقطع
    مستخرج ولا ترميز crf16 في هذا الرقم إطلاقًا."""
    end = start + dur
    by_stream: dict = {}
    total = count = 0
    for at, nbytes, stream_index in packets:
        if start <= at < end:
            total += nbytes
            count += 1
            by_stream[stream_index] = by_stream.get(stream_index, 0) \
                + nbytes
    info = {"source": Q1_ORIGINAL_SOURCE,
            "method": "ffprobe packet bytes in clip window of "
                      "original final (pts in [start,start+duration)) "
                      "*8/window_duration; extracted segment "
                      "re-encode NOT used for Q1 bitrate",
            "original_path": original["path"],
            "original_size_bytes": original["size_bytes"],
            "original_duration_s": original["duration_s"],
            "original_container_bitrate_kbps":
                original["container_bitrate_kbps"],
            "streams": original["streams"],
            "window_start_s": round(start, 3),
            "window_duration_s": round(dur, 3),
            "packet_bytes": total, "packet_count": count,
            "packet_bytes_by_stream": {
                str(k): v for k, v in sorted(by_stream.items())},
            "bitrate_kbps": (round(total * 8 / dur / 1000)
                             if total > 0 and dur > 0 else None),
            "blocked": total <= 0}
    if total <= 0:
        info["block_reason"] = (
            "لا حزم أصل في نافذة الكليب — Q1 محجوب صراحة "
            "بلا بت ريت مخترع من مقطع مستخرج")
    return info


def _q1_threshold_pass(metric: str, value, threshold) -> bool:
    """إعادة تقييم بند Q1 واحد بقيمة الأصل مقابل عتبته المعلنة."""
    text = str(threshold or "").strip()
    if value is None:
        return False
    if text.startswith(">="):
        try:
            return float(value) >= float(text[2:].split()[0])
        except (TypeError, ValueError, IndexError):
            return False
    if ".." in text:
        lo, _, hi = text.partition("..")
        try:
            return float(lo) <= float(value) <= float(hi.split()[0])
        except (TypeError, ValueError, IndexError):
            return False
    return False


def _apply_original_q1(gates: list, original: dict,
                       q1_window: dict):
    """استبدال مقاس/fps/بت ريت Q1 بقيم الأصل فقط؛ حدة/سواد Q1
    وبوابات Q2-Q7 تبقى حرفيًا كما قاسها measure_fn على النافذة."""
    out, q1_gate = [], None
    for g in gates or []:
        if g.get("id") != "Q1":
            out.append(g)
            continue
        gate = dict(g)
        acceptance = [dict(a) for a in g.get("acceptance") or []]
        values = {"width": original["width"],
                  "height": original["height"],
                  "fps": original["fps"],
                  "bitrate_kbps": q1_window["bitrate_kbps"]}
        seen = set()
        for a in acceptance:
            metric = a.get("metric")
            if metric in values:
                seen.add(metric)
                a["segment_value_discarded"] = a.get("value")
                a["value"] = values[metric]
                a["source"] = Q1_ORIGINAL_SOURCE
                a["pass"] = _q1_threshold_pass(
                    metric, values[metric], a.get("threshold"))
        # بند بت ريت غائب من قياس النافذة = لا حكم Q1 موثوق؛ يُحجب
        # صراحة ببند فاشل معلن بدل تمرير pass المقطع المستخرج.
        if "bitrate_kbps" not in seen:
            min_kbps = round(original["width"] * original["height"]
                             * max(original["fps"], 1) * 0.006 / 1000)
            acceptance.append({
                "metric": "bitrate_kbps",
                "value": q1_window["bitrate_kbps"],
                "threshold": f">={min_kbps}",
                "pass": bool(q1_window["bitrate_kbps"] is not None
                             and q1_window["bitrate_kbps"] >= min_kbps),
                "source": Q1_ORIGINAL_SOURCE,
                "note": "بند غائب من قياس المقطع؛ قيس من الأصل "
                        "بعتبة Q1 القائمة 0.006 بت/بكسل/فريم"})
        gate["acceptance"] = acceptance
        if acceptance:
            passed = sum(1 for a in acceptance if a.get("pass"))
            gate["pass"] = passed == len(acceptance)
            gate["score"] = round(10 * passed / len(acceptance), 2)
        else:
            gate["pass"] = False
            gate["score"] = 0
        measured = dict(g.get("measured") or {})
        measured.update({
            "duration": original["duration_s"],
            "size": original["size_bytes"],
            "width": original["width"],
            "height": original["height"],
            "fps": original["fps"],
            "bitrate_kbps": q1_window["bitrate_kbps"],
            "has_audio": original["has_audio"],
            "audio_rate": original["audio_rate"],
            "measurement_source": Q1_ORIGINAL_SOURCE})
        gate["measured"] = measured
        gate["measurement_source"] = Q1_ORIGINAL_SOURCE
        gate["blocked"] = bool(q1_window["blocked"])
        if q1_window["blocked"]:
            gate["block_reason"] = q1_window["block_reason"]
        q1_gate = gate
        out.append(gate)
    if q1_gate is None:
        q1_gate = {"id": "Q1", "name": "جودة تصدير", "pass": False,
                   "score": 0, "acceptance": [],
                   "measurement_source": Q1_ORIGINAL_SOURCE,
                   "blocked": True,
                   "block_reason": "لا بوابة Q1 في قياس النافذة — "
                                   "محجوبة صراحة بلا اختراع"}
        out.insert(0, q1_gate)
    return out, q1_gate


def measure_clips_quality(final_path: str, clips: list,
                          expect_caption: bool = True,
                          measure_fn=None, min_duration: float = 0.5,
                          max_clips: int = 60,
                          use_cache: bool = True) -> dict:
    """Q1-Q7 لكل كليب منفردًا: قياس نافذة الكليب الزمنية في النهائي.

    كل نافذة تُستخرج مقطعًا مستقلًا (قص دقيق، إعادة ترميز crf16
    بنفس المقاس/fps والصوت) ويُقاس بنفس measure_quality_improved_v2
    المستعمل للنهائي كله — فالشارات تختلف فعلًا من كليب لآخر.
    إصلاح 07-07: مقاس/fps/بت ريت Q1 لا تؤخذ من المقطع المستخرج
    أبدًا؛ تُقاس من النهائي الأصلي نفسه (ffprobe: حجم/مدة/مسارات
    + بايتات حزم نافذة الكليب) مع إعلان المصدر في كل كليب، وغياب
    الأصل أو فساده رفض صريح قبل أي شارة. حدة/سواد Q1 وبقية
    Q2-Q7 كما هي من قياس النافذة. كليب أقصر من min_duration يُعلن
    insufficient_duration بلا بوابات مخترعة.
    clips: [{id,start,duration|end,kind?,track_kind?}]
    """
    # الأصل أولًا: غياب/فساد = حجب صريح قبل استخراج/قياس أي كليب
    original = probe_original_q1(final_path)
    packets = _probe_original_packets(final_path)
    clips = list(clips or [])
    if len(clips) > max_clips:
        raise ValueError(
            f"{len(clips)} كليبًا فوق سقف القياس المنفرد {max_clips} "
            "— قسّم القياس صراحة بدل قص صامت")
    info = {"duration": original["duration_s"],
            "fps": original["fps"],
            "width": original["width"], "height": original["height"]}
    if measure_fn is None:
        measure_fn = _load_quality_v2().measure_quality_improved_v2
    stamp = (os.path.abspath(final_path), os.path.getsize(final_path),
             round(os.path.getmtime(final_path), 3))
    out = {}
    with tempfile.TemporaryDirectory(prefix="p07-qclips-") as tmp:
        for i, c in enumerate(clips):
            cid = str(c.get("id") or f"clip-{i}")
            start = max(0.0, float(c.get("start") or 0))
            dur = c.get("duration")
            if dur is None and c.get("end") is not None:
                dur = float(c["end"]) - start
            dur = float(dur or 0)
            dur = min(dur, max(0.0, info["duration"] - start))
            window = {"start": round(start, 3),
                      "duration": round(dur, 3),
                      "kind": c.get("kind"), "track_kind": c.get("track_kind")}
            if dur < min_duration:
                out[cid] = {"status": "insufficient_duration",
                            "window": window, "gates": [],
                            "note": f"نافذة {dur:.2f}ث أقصر من "
                                    f"{min_duration}ث — لا قياس Q موثوق"}
                continue
            key = (stamp, cid, window["start"], window["duration"],
                   bool(expect_caption), Q1_ORIGINAL_SOURCE)
            if use_cache and key in _Q_CLIP_CACHE:
                out[cid] = _Q_CLIP_CACHE[key]
                continue
            seg = os.path.join(tmp, f"seg-{i}.mp4")
            r = subprocess.run(
                ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}",
                 "-i", final_path, "-t", f"{dur:.3f}",
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                 "-c:a", "aac", "-b:a", "192k", "-y", seg],
                capture_output=True, text=True)
            if r.returncode != 0 or not os.path.isfile(seg):
                out[cid] = {"status": "extract_failed", "window": window,
                            "gates": [], "error": r.stderr[-200:]}
                continue
            rep = measure_fn(seg, expect_caption=bool(expect_caption),
                             intent={"dark_horror": True,
                                     "caption_mode": "sparse"})
            # 07-07: Q1 مقاس/fps/بت ريت من الأصل وحزم نافذته فقط؛
            # قيمة المقطع المستخرج crf16 تُهمل ولا تحكم الشارة.
            q1_window = _q1_window_from_original(
                original, packets, start, dur)
            raw_gates, _q1_gate = _apply_original_q1(
                rep.get("gates") or [], original, q1_window)
            gates = []
            for g in raw_gates:
                row = {"id": g["id"], "name": g.get("name"),
                       "pass": bool(g["pass"]),
                       "score": g.get("score")}
                if g["id"] == "Q1":
                    row.update({
                        "measurement_source": Q1_ORIGINAL_SOURCE,
                        "bitrate_kbps": q1_window["bitrate_kbps"],
                        "blocked": bool(g.get("blocked")),
                        "acceptance": g.get("acceptance") or []})
                    if g.get("block_reason"):
                        row["block_reason"] = g["block_reason"]
                gates.append(row)
            entry = {"status": "measured", "window": window,
                     "q1": q1_window,
                     "gates": gates,
                     "passed": [g["id"] for g in gates if g["pass"]],
                     "failed": [g["id"] for g in gates if not g["pass"]],
                     "overall_pass": bool(gates)
                     and all(g["pass"] for g in gates),
                     "rubric_overall": rep.get("rubric_overall",
                                               rep.get("overall"))}
            out[cid] = entry
            if use_cache:
                _Q_CLIP_CACHE[key] = entry
    return {"method": "per_clip_window_in_final",
            "final": os.path.abspath(final_path),
            "final_duration": info["duration"],
            "q1_measurement": {
                "source": Q1_ORIGINAL_SOURCE,
                "original": original,
                "note": "Q1 مقاس/fps/بت ريت من النهائي الأصلي "
                        "(ffprobe حجم/مدة/مسارات + بايتات حزم "
                        "نافذة كل كليب)؛ ترميز المقطع المستخرج "
                        "crf16 لا يدخل بت ريت Q1 إطلاقًا"},
            "measured_count": sum(1 for v in out.values()
                                  if v["status"] == "measured"),
            "clips": out,
            "note": "قياس نافذة كل كليب في النهائي منفردًا بنفس بوابات "
                    "Q1-Q7؛ Q1 من الأصل الفعلي (ffprobe/حزم النافذة) "
                    "لا من ترميز المقطع المستخرج"}


# --------------------------------- 10) تقدم تصدير بقياس فريمات فعلي
class FrameProgress:
    """محلّل مخرجات ffmpeg -progress: فريمات مرندرة فعلًا لا تقدير زمني.

    النسبة = frames_done/total_frames بسقف 99 حتى اكتمال العملية
    بنجاح، فلا 100 كاذبة. total_frames متوقع من مدة×fps المشروع.
    """

    def __init__(self, total_frames: int):
        self.total_frames = max(0, int(total_frames or 0))
        self.frames_done = 0
        self.fps = None
        self.speed = None
        self.out_time_s = None
        self.done = False
        self._block: dict = {}

    def feed_line(self, line: str) -> dict | None:
        line = (line or "").strip()
        if "=" not in line:
            return None
        key, _, val = line.partition("=")
        self._block[key.strip()] = val.strip()
        if key.strip() != "progress":
            return None
        b, self._block = self._block, {}
        try:
            self.frames_done = max(self.frames_done,
                                   int(float(b.get("frame") or 0)))
        except ValueError:
            pass
        for attr, k in (("fps", "fps"), ("speed", "speed")):
            try:
                setattr(self, attr,
                        float(str(b.get(k) or "").rstrip("x")) or None)
            except ValueError:
                pass
        try:
            self.out_time_s = int(b.get("out_time_us")
                                  or b.get("out_time_ms") or 0) / 1e6
        except ValueError:
            pass
        self.done = b.get("progress") == "end"
        return self.snapshot()

    def snapshot(self, finished_ok: bool = False) -> dict:
        pct = None
        if self.total_frames:
            pct = min(99, int(self.frames_done * 100
                              / self.total_frames))
        if finished_ok:
            pct = 100
        eta = None
        if self.fps and self.total_frames \
                and self.frames_done < self.total_frames:
            eta = round((self.total_frames - self.frames_done)
                        / self.fps, 1)
        return {"measured": True, "frames_done": self.frames_done,
                "total_frames": self.total_frames or None,
                "percent": pct, "fps": self.fps, "speed": self.speed,
                "out_time_s": self.out_time_s, "eta_s": eta,
                "state": "done" if (self.done or finished_ok)
                else "running"}


def run_ffmpeg_progress(cmd: list, total_frames: int,
                        on_progress=None, timeout=None) -> dict:
    """تشغيل ffmpeg مع -progress pipe:1 وبث لقطات فريمات فعلية.

    يُحقن -progress/-nostats إن غابا. الفشل يرفع RuntimeError بذيل
    stderr، ولا تُعلن 100 إلا بعد خروج 0.
    """
    cmd = list(cmd)
    if "-progress" not in cmd:
        cmd = cmd[:1] + ["-nostats", "-progress", "pipe:1"] + cmd[1:]
    prog = FrameProgress(total_frames)
    with tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                stderr=err, text=True)
        try:
            for line in proc.stdout:
                snap = prog.feed_line(line)
                if snap and on_progress:
                    on_progress(snap)
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise
        if proc.returncode != 0:
            err.seek(0)
            tail = err.read().decode("utf-8", "replace")[-500:]
            raise RuntimeError(
                f"ffmpeg فشل ({proc.returncode}): {tail}")
    snap = prog.snapshot(finished_ok=True)
    if on_progress:
        on_progress(snap)
    return snap


# ------------------------------------------------- رقعة HTML (تُبنى بالبنود)
_CSS = """
#p07{margin-top:__DT_PX:spacing.ui_p07_gap_px__}.p07grid{display:grid;grid-template-columns:1fr 1fr;gap:__DT_PX:spacing.ui_p07_gap_px__}
@media(max-width:__DT_PX:spacing.ui_p07_breakpoint_px__){.p07grid{grid-template-columns:1fr}}
#thumbStrip{display:flex;gap:__DT_PX:spacing.ui_gap_px__;overflow-x:auto;padding:__DT_PX:spacing.ui_thumb_strip_padding_v_px__ 0}
#thumbStrip figure{margin:0;text-align:center;font-size:__DT_PX:fonts.ui_thumb_px__;color:__DT:colors.ui_muted__}
#thumbStrip img{width:__DT_PX:spacing.ui_thumb_width_px__;height:__DT_PX:spacing.ui_thumb_height_px__;object-fit:cover;border-radius:__DT_PX:radii.ui_card_px__;
 border:__DT_PX:spacing.ui_border_width_px__ solid __DT:ui.border__;cursor:pointer;background:__DT:ui.black__}
.waveLane{position:absolute;inset:0;width:100%;height:100%;opacity:__DT:ui.wave_lane_alpha__;
 pointer-events:none}
.clip .qbadges{font-size:__DT_PX:fonts.ui_badge_px__;background:__DT_RGBA:ui.black|@ui.black_overlay_alpha__;border-radius:__DT_PX:radii.ui_badge_px__;
 padding:0 __DT_PX:spacing.ui_badge_padding_h_px__;margin-inline-start:__DT_PX:spacing.ui_badge_margin_px__}
.notePin{position:absolute;top:0;width:__DT_PX:spacing.ui_note_pin_px__;height:__DT_PX:spacing.ui_note_pin_px__;border-radius:50%;
 background:__DT:colors.ui_accent__;border:__DT_PX:spacing.ui_border_width_strong_px__ solid __DT:colors.ui_bg__;z-index:__DT:ui.note_pin_z_index__;cursor:pointer;
 transform:translateX(50%)}
/* 06-01: دبوس مكاني فوق المعاينة — left/top فيزيائيان (x=0 يسار
   الصورة) فلا ينعكس الموضع مع RTL؛ direction:ltr على الدبوس فقط */
.spatialPin{position:absolute;width:__DT_PX:spacing.ui_note_pin_px__;height:__DT_PX:spacing.ui_note_pin_px__;border-radius:50%;
 background:__DT:colors.ui_accent__;border:__DT_PX:spacing.ui_border_width_strong_px__ solid __DT:colors.ui_bg__;z-index:__DT:ui.spatial_pin_z_index__;cursor:pointer;
 transform:translate(-50%,-50%);direction:ltr;padding:0}
.spatialPin.pending{background:transparent;border-style:dashed}
#toast{position:fixed;bottom:__DT_PX:spacing.ui_toast_offset_px__;inset-inline-start:__DT_PX:spacing.ui_toast_offset_px__;z-index:__DT:ui.toast_z_index__;
 background:__DT:ui.error_bg__;color:__DT:ui.white__;border:__DT_PX:spacing.ui_border_width_px__ solid __DT:ui.error_border__;border-radius:__DT_PX:radii.ui_toast_px__;
 padding:__DT_PX:spacing.ui_toast_padding_px__;display:none;max-width:__DT:ui.toast_max_width_vw__vw;font-size:__DT_PX:fonts.ui_body_px__}
#saveState{font-size:__DT_PX:fonts.ui_small_px__;color:__DT:ui.success__}#saveState.dirty{color:__DT:colors.ui_accent__}
#hoverPrev{position:fixed;z-index:__DT:ui.hover_preview_z_index__;width:__DT_PX:spacing.ui_hover_width_px__;aspect-ratio:9/16;
 object-fit:cover;border-radius:__DT_PX:radii.ui_card_px__;border:__DT_PX:spacing.ui_border_width_strong_px__ solid __DT:colors.ui_accent__;display:none;
 pointer-events:none;background:__DT:ui.black__}
progress{width:100%;height:__DT_PX:spacing.ui_progress_height_px__}
.p07list{font-size:__DT_PX:fonts.ui_body_px__}.p07list .row{display:flex;gap:__DT_PX:spacing.ui_gap_px__;align-items:center;
 justify-content:space-between}
input[type=text].ltr,select.ltr{direction:ltr;text-align:left}
.track b{text-align:right}#notes,#caps,#cards,.p07list{direction:rtl}
#tlIdxList{max-height:__DT_PX:spacing.ui_timeline_index_max_height_px__;overflow:auto}#tlIdxList .row{cursor:pointer;text-align:right;width:100%}
#graphSvg{direction:ltr}.num{direction:ltr;unicode-bidi:embed}
body.light{background:__DT:ui.light_bg__;color:__DT:ui.light_text__}
body.light .card{background:__DT:ui.white__;border-color:__DT:ui.light_border__;color:__DT:ui.light_text__}
body.light input,body.light select{background:__DT:ui.white__;color:__DT:ui.light_text__}
"""

_PANELS = """
<div id="p07"><div class="p07grid">
 <div class="card"><b>مصغّرات الكليبات</b><div id="thumbStrip">
  <small>تُحمَّل من مصادر الكليبات…</small></div></div>
 <div class="card"><b>الملاحظات على التايملاين</b>
  <div class="bar"><button id="bNoteUndo" class="alt">تراجع ملاحظة</button>
  <button id="bNotePlace" class="alt">تحديد موضع على الصورة</button>
  <small>الدبابيس الصفراء فوق المسارات قابلة للنقر؛ الحذف من القائمة
  وقابل للتراجع. <span id="notePlaceInfo">لملاحظة مكانية: فعّل التحديد
  ثم انقر على المعاينة، واكتب النص واضغط «إضافة».</span></small></div>
  <div id="notePinsInfo" class="p07list"></div></div>
 <div class="card"><b>جودة Q1-Q7 على الكليبات + روبريك</b>
  <div class="bar"><button id="bQBadges" class="alt">قياس Q وإظهار الشارات</button>
  <button id="bRubric" class="alt">غراف الروبريك</button>
  <small id="qSummary">شارات Q لكل كليب منفردًا من نافذته في النهائي؛ إن غاب الربط الخادمي تظهر شارات النهائي كله معلنةً.</small></div>
  <canvas id="rubricGraph" width="__DT:spacing.ui_rubric_width_px__" height="__DT:spacing.ui_rubric_height_px__"
   style="width:100%;height:__DT_PX:spacing.ui_rubric_height_px__;background:__DT:colors.ui_panel__;border-radius:__DT_PX:radii.ui_card_px__"></canvas>
  <small id="rubricTip">مرّر فوق الغراف: سواد/حركة/إضاءة لكل فريم عينة.</small></div>
 <div class="card"><b>تقدم التصدير</b>
  <div class="bar"><button id="bExportJob">تصدير مع تقدم</button>
  <small id="exportStage">لا تصدير جارٍ</small></div>
  <progress id="exportProg" max="100" value="0"></progress>
  <small id="exportProgNote">إن أرسل الخادم فريمات مقاسة تظهر فريم X/Y
  ونسبة فعلية؛ وإلا نسبة مرحلية تقديرية معلنة، و100 عند الاكتمال فقط.</small>
  <div class="bar"><button id="bMutUndo" class="alt" disabled>تراجع إنشاء/تصدير</button>
  <button id="bMutRedo" class="alt" disabled>إعادة إنشاء/تصدير</button>
  <small id="mutState">لا إنشاء مشروع/تصدير قابل للتراجع بعد؛ التاريخ دائم بجانب المشروع وتراجع الإنشاء
  يعيد المشروع السابق ولا يحذف ملف المنشأ.</small></div></div>
 <div class="card" dir="rtl"><b>فهرس التايملاين</b>
  <div class="bar"><input id="tlIdxQ" style="flex:1"
   placeholder="بحث في العناصر/نص الكابشن…">
  <select id="tlIdxKind"><option value="">كل الأنواع</option></select>
  <select id="tlIdxTrack"><option value="">كل المسارات</option></select>
  <small id="tlIdxCount">يُحمَّل…</small></div>
  <div id="tlIdxList" class="p07list"></div>
  <small>نقر عنصر ينقل المؤشر إلى بدايته ويحدده. حالة Q لا تُعرض
  هنا بلا قياس؛ قياسها من شارات Q لكل كليب.</small></div>
 <div class="card"><b>مصادر الوسائط</b>
  <div class="bar"><select id="srcSel" class="ltr" style="flex:1"></select>
  <button id="bSrcAdd" class="alt">إضافة المختار كليبًا</button>
  <button id="bSrcRefresh" class="alt">تحديث القائمة</button></div>
  <small id="srcInfo">وسائط الاستوديو/المشروع المحلية فقط.</small></div>
 <div class="card"><b>الحفظ والتنزيل</b>
  <div class="bar"><span id="saveState">محفوظ ✓ (كل تحرير يُحفظ ذرّيًا)</span>
  <a id="dlExport" href="/media/final.mp4?download=1" download
   style="color:__DT:colors.ui_accent__;display:none">تنزيل التصدير النهائي ⬇</a>
  <small id="dlInfo"></small></div>
  <small>مرّر فوق التايملاين لمعاينة فريم فورية من النهائي.</small></div>
 <div class="card"><b>قائمة المراجعة البشرية (R10)</b>
  <div id="reviewList" class="p07list">تُحمَّل…</div>
  <div class="bar"><input id="reviewerName" placeholder="اسم المراجع (للسجل)">
  <button id="bReviewSave" class="alt">حفظ المراجعة</button>
  <small id="reviewState">«جاهز للنشر» مقفل حتى اكتمال كل البنود،
  والنشر نفسه بإذن صريح منفصل دائمًا.</small></div></div>
 <div class="card"><b>ما تغيّر منذ آخر regression</b>
  <div id="regressionDash" class="p07list">يُحمَّل…</div>
  <button id="bRegression" class="alt">تحديث Regression</button></div>
 <div class="card"><b>اقتراحات B-roll (بالترخيص)</b>
  <div class="bar"><input id="brollSentence" style="flex:1"
   placeholder="جملة من القصة، مثل: سمعت صرير الباب">
  <button id="bBroll" class="alt">اقترح B-roll باعتماد</button></div>
  <small>اقتراح فقط: لا إدراج إلا بتفعيل اعتماد صريح لكل أصل ثم تأكيد.</small>
  <div id="brollList" class="p07list"></div></div>
 <div class="card"><b>مكتبة وقدرات محلية (F4)</b>
  <div class="bar"><input id="libsearch" style="flex:1"
   placeholder="بحث مكتبة B-roll/الصور بالاسم، مثل: باب">
  <a href="/api/feedback.txt" download style="color:__DT:colors.ui_accent__">سجل فيدباك ⬇</a></div>
  <div id="libresults" class="p07list"></div>
  <div class="bar"><span>قوالب جاهزة:</span><span id="templates"></span></div>
  <div class="bar"><select id="diagSel"></select>
  <button id="bDiag" class="alt">تايملاين تشخيصي للمصدر</button>
  <small id="diagInfo">مصادر تشخيص بقائمة بيضاء على عقد timeline@1.</small></div>
  <small id="visualState">الحالة البصرية تُحمَّل…</small>
  <div class="bar"><input id="capsearch" style="flex:1"
   placeholder="بحث نصي في الكابشن…">
  <button id="bTheme" class="alt" aria-pressed="false">داكن الآن — بدّل لفاتح</button></div></div>
</div></div>
<video id="hoverPrev" muted preload="metadata"></video>
<div id="toast" role="alert"></div>
"""

_JS = """
<script>
/*__PROMPT07__*/(function(){
 const $07=id=>document.getElementById(id);
 /* حارس إقلاع: في المتصفح كلها معرفة من الكتلة الرئيسية؛ الحارس
    يمنع موت الكتلة كاملة إن غاب اسم (صنف عيب R7) ولا يغيّر القائم */
 if(typeof TL==='undefined')globalThis.TL=null;
 if(typeof SEL==='undefined')globalThis.SEL=null;
 if(typeof $==='undefined')globalThis.$=id=>document.getElementById(id);
 if(typeof esc==='undefined')globalThis.esc=s=>String(s??'');
 if(typeof api==='undefined')globalThis.api=async()=>{
  throw new Error('api غير متاح')};
 if(typeof show==='undefined')globalThis.show=()=>{};
 if(typeof seek==='undefined')globalThis.seek=()=>{};
 if(typeof load==='undefined')globalThis.load=async()=>{};
 if(typeof editOp==='undefined')globalThis.editOp=async()=>{};
 async function apiRaw(path,body){let r;try{r=await fetch(path,{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify(body||{})})}catch(e){throw new Error(
  'تعذّر الوصول لخادم البرنامج — هذا الملف المصدّر للمعاينة؛'
  +' شغّل برنامج.py وافتح الواجهة منه')}
  let d={};try{d=await r.json()}catch(e){}
  return{status:r.status,data:d}}
 function toast(msg){const t=$07('toast');if(!t)return;
  t.textContent=msg;t.style.display='block';
  clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',__MC_MS:ui_toast__)}
 window.__p07toast=toast;
 /* 3) موجة داخل كل كليب صوت نفسه من قمم مصدره الفعلية
    (/api/waveform?clip_id=) مقصوصة على نافذة الكليب في مصدره؛
    الكليب المشتق يمرّر id كليب الفيديو فيُقرأ صوته المضمّن.
    بلا قمم (لا صوت/لا مصدر) تبقى اللوحة فارغة — لا موجة مدّعاة. */
 const _waveCache={};
 async function waveLanes(){
  const canvases=[...document.querySelectorAll('canvas.waveClip')];
  for(const cv of canvases){
   const id=cv.dataset.clipId;if(!id)continue;
   try{
    if(!_waveCache[id])_waveCache[id]=api(
     '/api/waveform?clip_id='+encodeURIComponent(id));
    const w=await _waveCache[id],peaks=w.peaks||[];
    const x=cv.getContext('2d');x.clearRect(0,0,cv.width,cv.height);
    if(!peaks.length)continue;
    const srcDur=w.duration||0,inS=w.source_in||0,
     clipDur=w.clip_duration||srcDur;
    const a=srcDur?Math.floor(inS/srcDur*peaks.length):0,
     b=srcDur?Math.max(a+1,Math.ceil((inS+clipDur)/srcDur*peaks.length))
             :peaks.length;
    const slice=peaks.slice(a,Math.min(b,peaks.length));
    if(!slice.length)continue;
    x.fillStyle='__DT:ui.wave__';
    const bw=cv.width/slice.length;
    slice.forEach((v,i)=>{const h=Math.max(v*cv.height,1);
     x.fillRect(cv.width-(i+1)*bw,(cv.height-h)/2,Math.max(bw-1,1),h)});
   }catch(e){delete _waveCache[id]}}}
 /* 4) شريط مصغّرات + خلفية مصغّرة على الكليب المرئي */
 function thumbs(){const strip=$07('thumbStrip');if(!strip||!TL)return;
  const clips=TL.tracks.flatMap(t=>t.clips.map(c=>({...c,track_kind:t.kind})))
   .filter(c=>['video','broll','image','graphics'].includes(c.kind)
    ||['video','broll','graphics'].includes(c.track_kind));
  strip.innerHTML=clips.length?'':'<small>لا كليبات مرئية</small>';
  for(const c of clips){const fig=document.createElement('figure');
   const img=document.createElement('img');
   img.src='/api/thumbnail?clip_id='+encodeURIComponent(c.id);
   img.alt=c.id;img.title=c.id+' '+c.start+'ث';
   img.onclick=()=>seek(c.start);
   const cap=document.createElement('figcaption');
   cap.textContent=c.id+' · '+c.start+'ث';
   fig.append(img,cap);strip.appendChild(fig)}
  document.querySelectorAll('.clip').forEach(el=>{
   if(el.classList.contains('audio')||el.classList.contains('caption')
      ||el.classList.contains('text'))return;
   const id=el.dataset&&el.dataset.clipId;if(!id)return;
   const c=clips.find(k=>k.id===id);if(!c)return;
   el.style.backgroundImage='linear-gradient(__DT_RGBA:ui.black|@ui.black_overlay_alpha__,__DT_RGBA:ui.black|@ui.black_overlay_alpha__),'
    +'url(/api/thumbnail?clip_id='+encodeURIComponent(id)+')';
   el.style.backgroundSize='cover';el.style.backgroundPosition='center'})}
 /* 06-01) إحداثي مكاني صالح فقط: رقمان منتهيان في [0,1] معًا؛
    ملاحظة بلا x/y (القائم) ليست مكانية ولا تُرسم على الصورة */
 function validXY(n){return !!n&&typeof n.x==='number'
  &&typeof n.y==='number'&&Number.isFinite(n.x)
  &&Number.isFinite(n.y)&&n.x>=0&&n.x<=1&&n.y>=0&&n.y<=1}
 /* 5) حذف ملاحظة + تراجع (الخادم يحتفظ بلقطات القائمة) */
 async function notesCtl(){try{const ns=await api('/api/notes');
  const box=$07('notePinsInfo');if(!box)return;
  box.innerHTML=ns.length?'':'<small>لا ملاحظات</small>';
  ns.forEach((n,i)=>{const row=document.createElement('div');
   row.className='row';
   const s=document.createElement('span');
   s.textContent=n.time+'ث · '+n.text
    +(validXY(n)?' · موضع ('+n.x+'، '+n.y+')':'');
   s.style.cursor='pointer';
   s.onclick=()=>seek(n.time);
   const b=document.createElement('button');b.className='alt';
   b.textContent='حذف';
   b.onclick=async()=>{try{await api('/api/notes/delete',{index:i});
    await load()}catch(e){toast('خطأ: '+e.message)}};
   row.append(s,b);box.appendChild(row)});
 }catch(e){toast('خطأ ملاحظات: '+e.message)}}
 const bu=$07('bNoteUndo');
 if(bu)bu.onclick=async()=>{try{await api('/api/notes/undo',{});
  await load()}catch(e){toast('خطأ: '+e.message)}};
 /* تزيين بعد كل load قائم دون تعديله */
 const _load=load;
 load=async function(){await _load();waveLanes();thumbs();notesCtl()};
 if(TL){waveLanes();thumbs();notesCtl()}
 /* 5) undo/redo إنشاء مشروع وتصدير (مكدس جلسة موحّد).
    الإنشاء حي كامل عبر /api/projects/switch القائم: التراجع يعيد
    تفعيل السابق والإعادة تفعّل المنشأ، وملف المنشأ لا يُحذف.
    التصدير: محرك اللقطات MutationHistory في هذه الوحدة؛ الاستعادة
    الفعلية للنهائي تحتاج ربط /api/mutations/undo|redo في برنامج.py،
    وغيابه يُعلن ولا يُمثَّل تراجع وهمي */
 const mutUndoStack=[],mutRedoStack=[];
 let serverMut=null;
 function mutState(){const u=$07('bMutUndo'),r=$07('bMutRedo'),
   st=$07('mutState');if(!u||!r||!st)return;
  const m=serverMut||(TL&&TL.mutations)||null;
  u.disabled=!(m?m.can_undo:mutUndoStack.length);
  r.disabled=!(m?m.can_redo:mutRedoStack.length);
  st.textContent=(m&&m.warning)?('تنبيه: '+m.warning)
   :(m&&m.undo_label)?('آخر قابل للتراجع: '+m.undo_label
     +(m.redo_label?' · قابل للإعادة: '+m.redo_label:'')
     +' · تاريخ '+(m.persistent?'دائم':'جلسة')+' ('
     +(m.undo_count+m.redo_count)+'/'+m.cap+')')
   :'لا إنشاء مشروع/تصدير قابل للتراجع بعد'}
 function syncMut(m){if(m)serverMut=m;mutState()}
 function pushMut(entry){mutUndoStack.push(entry);
  mutRedoStack.length=0;mutState()}
 async function mutStep(dir){
  try{const r=await apiRaw('/api/mutations/'+dir,{});
   if(r.status!==200){toast('خطأ تراجع/إعادة: '
     +((r.data&&r.data.error)||r.status));return}
   syncMut(r.data);SEL=null;
   show((dir==='undo'?'تُراجع عن: ':'أُعيد: ')
    +(r.data.undone||r.data.redone||'')
    +(r.data.action==='switch_project'
      ?' (ملف المنشأ باقٍ في القائمة، لا حذف)':''));
   await load()}
  catch(err){toast('خطأ تراجع/إعادة: '+err.message)}
  mutState()}
 const _loadMut=load;
 load=async function(){await _loadMut();
  syncMut(TL&&TL.mutations);loadTimelineIndex()};
 const bmu=$07('bMutUndo'),bmr=$07('bMutRedo');
 if(bmu)bmu.onclick=()=>mutStep('undo');
 if(bmr)bmr.onclick=()=>mutStep('redo');
 /* LAYOUT30 تصدير كامل: exportOpts تحمل المفاتيح الأحد عشر
    كلها إلى الخادم عند النقر الفعلي (bExport وbExportJob معًا)
    فلا يدهس معالجها المعالج الكامل في برنامج.py: مواصفة مهمة
    Deliver تُستهلك مرة واحدة فقط (تُقرأ ثم تُصفَّر فورًا فلا
    تتكرر في التصدير التالي إلا باختيار جديد من Render Queue)،
    وعشرة مفاتيح opt-in من دوال __rzRefresh*Export القائمة
    (مطفأ/غائب = null حرفيًا فيبقى التصدير الافتراضي كما كان).
    crossfade/مزج المتجاورين داخل مواصفتي qualifier و
    power_window نفسيهما (crossfade_ms) فيصلان معهما. */
 function exportOpts(){
  const spec=window.__rzPendingJobSpec||null;
  window.__rzPendingJobSpec=null;
  const rf=n=>window[n]?window[n]():null;
  return{chunked:$('optChunked').checked,
  word_captions:$('optWordCap').checked,
  chunk_seconds:parseFloat($('optChunkSec').value)||6,
  layered_captions:$('optLayered').checked,
  align_script_path:$('optAlign').value.trim()||null,
  words_path:$('optWords').value.trim()||null,
  render_job_spec:spec,
  color_curves:rf('__rzRefreshCurvesExport'),
  color_wheels:rf('__rzRefreshWheelsExport'),
  qualifier:rf('__rzRefreshQualifierExport'),
  power_window:rf('__rzRefreshPowerWindowExport'),
  fairlight:rf('__rzRefreshFairlightExport'),
  color_node_graph:rf('__rzRefreshColorNodeGraphExport'),
  transform:rf('__rzRefreshTransformExport'),
  photo_develop:rf('__rzRefreshPhotoDevelopExport'),
  fusion:rf('__rzRefreshFusionExport'),
  external_lut:rf('__rzRefreshExternalLutExport')}}
 /* LAYOUT30: إشعار نتيجة التصدير الفعلية (نجاح/فشل بسبب مسمّى)
    لRender Queue فلا تُعلَّم مهمة handed إلا بعد نجاح فعلي */
 function exportResult(ok,err){try{
  if(window.__rzOnExportResult)window.__rzOnExportResult(ok,err||'')}
  catch(_){}}
 const bnp=$('bNewProj');
 if(bnp)bnp.onclick=async()=>{
  const prev=TL?TL.project_path:null;
  try{const r=await api('/api/projects',
    {name:$('newProjName').value,
     template:$('newProjCopy').checked?'copy':'blank'});
   SEL=null;$('newProjName').value='';
   if(prev&&r.created)pushMut({type:'create_project',
    previous:prev,created:r.created,
    label:'إنشاء مشروع '+r.created});
   show('أُنشئ وفُتح: '+r.created
    +' — التراجع/الإعادة من بطاقة تقدم التصدير');
   await load()}catch(e){show('خطأ: '+e.message)}};
 const bexp=$('bExport');
 if(bexp)bexp.onclick=async()=>{bexp.disabled=true;
  show('جارٍ التصدير عبر الخط الموحّد…');
  try{const opts=exportOpts();
   const r=await api('/api/export',opts);
   pushMut({type:'export',label:'تصدير النهائي',options:opts});
   exportResult(true,'');show(r);await load()}
  catch(e){exportResult(false,e.message);
   show('خطأ: '+e.message)}
  bexp.disabled=false};
 mutState();
 /* فهرس التايملاين: بحث/تصفية خادمية، نقر ينقل المؤشر ويحدد */
 function movePlayhead(t){const lanes=$07('tl')
   &&$07('tl').querySelector('.lane');const ph=$07('playhead');
  if(!lanes||!ph||!TL)return;
  const r=lanes.getBoundingClientRect(),
   tr=$07('tl').getBoundingClientRect();
  const frac=Math.min(Math.max(t/Math.max(TL.duration,.1),0),1);
  ph.style.left=((r.left-tr.left)+r.width*(1-frac))+'px'}
 function fillFacet(sel,vals,allLabel,cur){
  sel.innerHTML='';const o=document.createElement('option');
  o.value='';o.textContent=allLabel;sel.appendChild(o);
  for(const v of vals){const op=document.createElement('option');
   op.value=v.value;op.textContent=v.label;sel.appendChild(op)}
  sel.value=vals.some(v=>v.value===cur)?cur:''}
 let tlIdxTimer=null;
 async function loadTimelineIndex(){
  const list=$07('tlIdxList');if(!list)return;
  const q=$07('tlIdxQ').value.trim(),kind=$07('tlIdxKind').value,
   track=$07('tlIdxTrack').value;
  try{const d=await api('/api/timeline-index?q='
    +encodeURIComponent(q)+'&kind='+encodeURIComponent(kind)
    +'&track='+encodeURIComponent(track)+'&limit=500');
   fillFacet($07('tlIdxKind'),
    d.facets.kinds.map(k=>({value:k.kind,
     label:k.kind+' ('+k.count+')'})),'كل الأنواع',kind);
   fillFacet($07('tlIdxTrack'),
    d.facets.tracks.map(t=>({value:t.id,
     label:t.id+' · '+t.kind+' ('+t.count+')'})),'كل المسارات',track);
   $07('tlIdxCount').textContent=d.returned+' من '+d.total+' عنصرًا'
    +(d.truncated?' (مقصوص عند '+d.limit+')':'');
   list.innerHTML=d.items.length?'':'<small>لا عناصر مطابقة</small>';
   for(const it of d.items){const row=document.createElement('button');
    row.type='button';row.className='row alt';
    row.dataset.clipId=it.id;row.dataset.start=it.start;
    row.textContent=it.start+'–'+it.end+'ث · '+it.kind
     +(it.track_id?' · '+it.track_id:'')+' · '
     +(it.text||it.label||it.id);
    row.title='انقل المؤشر إلى '+it.start+'ث';
    row.onclick=()=>{seek(it.start);movePlayhead(it.start);
     const c=clipById(it.id);if(c){SEL=c;
      document.querySelectorAll('.clip.sel')
       .forEach(x=>x.classList.remove('sel'));
      const el=document.querySelector(
       '.clip[data-clip-id="'+CSS.escape(it.id)+'"]');
      if(el)el.classList.add('sel');
      const si=$('selInfo');if(si)si.textContent='المحدد: '+c.id
       +' · '+c.start+'–'+c.end+'ث';
      if(window.__rzAvSelectClip)
       window.__rzAvSelectClip(it.id)}
     show('فهرس: '+it.id+' عند '+it.start+'ث')};
    list.appendChild(row)}}
  catch(e){$07('tlIdxCount').textContent='خطأ فهرس: '+e.message}}
 const tlQ=$07('tlIdxQ');
 if(tlQ)tlQ.oninput=()=>{clearTimeout(tlIdxTimer);
  tlIdxTimer=setTimeout(loadTimelineIndex,250)};
 for(const id of ['tlIdxKind','tlIdxTrack']){
  const el=$07(id);if(el)el.onchange=loadTimelineIndex}
 loadTimelineIndex();
 /* 11) دبابيس ملاحظات فوق التايملاين */
 async function notePins(){try{const ns=await api('/api/notes');
  const tl=$07('tl');if(!tl||!TL)return;
  tl.querySelectorAll('.notePin').forEach(e=>e.remove());
  const dur=Math.max(TL.duration,.1);
  for(const n of ns){const pin=document.createElement('span');
   pin.className='notePin';pin.title=n.time+'ث · '+n.text;
   pin.style.right='calc('+(Math.min(n.time/dur,1)*100)+'% + __DT_PX:spacing.ui_ruler_margin_px__)';
   pin.onclick=ev=>{ev.stopPropagation();seek(n.time);
    show('ملاحظة '+n.time+'ث: '+n.text)};
   tl.appendChild(pin)}}catch(e){}}
 /* 06-01) دبابيس مكانية فوق المعاينة نفسها (#previewWrap القائم):
    left=x% وtop=y% فيزيائيًا فلا ينعكس مع RTL، والملاحظة بلا
    إحداثي لا دبوس لها هنا (دبوسها الزمني فوق التايملاين كما كان) */
 let pendingXY=null,placingXY=false;
 function drawPendingPin(){const wrap=$07('previewWrap');if(!wrap)return;
  wrap.querySelectorAll('.spatialPin.pending')
   .forEach(e=>e.remove());
  if(!pendingXY)return;
  const pin=document.createElement('span');
  pin.className='spatialPin pending';
  pin.style.left=(pendingXY.x*100)+'%';
  pin.style.top=(pendingXY.y*100)+'%';
  pin.title='موضع الملاحظة التالية ('+pendingXY.x+'، '+pendingXY.y+')';
  wrap.appendChild(pin)}
 async function spatialPins(){try{const ns=await api('/api/notes');
  const wrap=$07('previewWrap');if(!wrap)return;
  wrap.querySelectorAll('.spatialPin:not(.pending)')
   .forEach(e=>e.remove());
  for(const n of ns){if(!validXY(n))continue;
   const pin=document.createElement('button');pin.type='button';
   pin.className='spatialPin';
   pin.style.left=(n.x*100)+'%';pin.style.top=(n.y*100)+'%';
   pin.title=n.time+'ث · '+n.text+' · موضع ('+n.x+'، '+n.y+')';
   pin.setAttribute('aria-label',pin.title);
   pin.onclick=ev=>{ev.stopPropagation();seek(n.time);
    show('ملاحظة '+n.time+'ث عند ('+n.x+'، '+n.y+'): '+n.text)};
   wrap.appendChild(pin)}
  drawPendingPin()}catch(e){}}
 /* تحديد الموضع بالنقر: زر يسلّح نقرة واحدة على المعاينة، ثم
    «إضافة» القائم يرسل x/y مع الوقت والنص ويتحقق من رد الخادم:
    إن لم يرجع الإحداثي محفوظًا يُعلن ذلك ولا يُمثَّل نجاح وهمي
    (حفظ الخادم يحتاج تمرير x/y في برنامج.py إلى make_note هنا) */
 const bPlace=$07('bNotePlace');
 if(bPlace)bPlace.onclick=()=>{placingXY=true;
  const info=$07('notePlaceInfo');
  if(info)info.textContent='انقر الآن على موضع الملاحظة في المعاينة…'};
 const pvWrap=$07('previewWrap');
 if(pvWrap)pvWrap.addEventListener('click',ev=>{
  if(!placingXY)return;
  ev.preventDefault();ev.stopPropagation();placingXY=false;
  const r=pvWrap.getBoundingClientRect();
  if(!r.width||!r.height)return toast('المعاينة بلا مقاس — تعذر التحديد');
  const x=Math.round((ev.clientX-r.left)/r.width*10000)/10000;
  const y=Math.round((ev.clientY-r.top)/r.height*10000)/10000;
  if(!validXY({x,y}))return toast('موضع خارج الصورة — لم يُحدد شيء');
  pendingXY={x,y};drawPendingPin();
  const info=$07('notePlaceInfo');
  if(info)info.textContent='الموضع المحدد ('+x+'، '+y
   +') — اكتب نص الملاحظة واضغط «إضافة» لحفظها عنده';
  const nt=$('noteText');if(nt)nt.focus()},true);
 const bNoteOrig=$('bNote');
 if(bNoteOrig){const origNote=bNoteOrig.onclick;
  bNoteOrig.onclick=async ev=>{
   if(!pendingXY)return origNote&&origNote(ev);
   try{const saved=await api('/api/notes',
     {time:Math.round(($('vid').currentTime||0)*100)/100,
      text:$('noteText').value,x:pendingXY.x,y:pendingXY.y});
    if(!validXY(saved)||saved.x!==pendingXY.x
       ||saved.y!==pendingXY.y){
     toast('حُفظت الملاحظة زمنيًا فقط: الخادم لم يحفظ الإحداثي '
      +'('+pendingXY.x+'، '+pendingXY.y+') بعد — يحتاج تمرير x/y '
      +'في برنامج.py؛ الموضع باقٍ محددًا ولم يُدَّعَ حفظه');
     await load();return}
    pendingXY=null;$('noteText').value='';
    const info=$07('notePlaceInfo');
    if(info)info.textContent='حُفظت الملاحظة عند موضعها على الصورة ✓';
    await load()}
   catch(e){show('خطأ: '+e.message)}}}
 /* 7) شارات Q1-Q7 لكل كليب منفردًا من نافذته في النهائي.
    المسار الخادمي /api/quality/clips يستدعي measure_clips_quality
    في هذه الوحدة؛ إن لم يُربط بعد في برنامج.py (404) يظهر بديل
    معلن: شارات النهائي كله + مجمّع نافذة روبريك لكل كليب في العنوان */
 const bq=$07('bQBadges');
 function clipById(id){if(!TL)return null;
  for(const t of TL.tracks)for(const c of t.clips)
   if(c.id===id)return{...c,track_kind:t.kind};
  return null}
 function badge(el,text,title){el.querySelectorAll('.qbadges')
   .forEach(e=>e.remove());
  const s=document.createElement('span');s.className='qbadges';
  s.textContent=text;s.title=title;el.appendChild(s)}
 if(bq)bq.onclick=async()=>{bq.disabled=true;
  try{const r=await apiRaw('/api/quality/clips',{});
   if(r.status===200&&r.data&&r.data.clips){
    const per=r.data.clips;
    $07('qSummary').textContent='Q لكل كليب منفردًا: قيس '
     +r.data.measured_count+' كليبًا من نافذته في النهائي'
     +' | Q1 من الأصل الفعلي (ffprobe/حزم النافذة) لا المقطع المستخرج';
    document.querySelectorAll('.clip').forEach(el=>{
     const id=el.dataset&&el.dataset.clipId;const c=per[id];
     if(!c)return badge(el,'Q؟','لا قياس لهذا الكليب');
     if(c.status!=='measured')
      return badge(el,'Q؟ '+(c.status==='insufficient_duration'
       ?'قصير':'تعذر'),c.note||c.error||c.status);
     badge(el,c.gates.map(g=>g.id+(g.pass?'✓':'✗')).join(' '),
      'نافذة '+c.window.start+'ث +'+c.window.duration+'ث'+String.fromCharCode(10)
      +((c.q1)?'Q1 مصدره الأصل الفعلي: بت ريت '+c.q1.bitrate_kbps
       +'kbps من حزم النافذة ('+c.q1.source+')'+String.fromCharCode(10):'')
      +c.gates.map(g=>g.id+' '+(g.name||'')+' '
       +(g.pass?'ناجح':'فاشل')+' '+(g.score??'')+'/10')
       .join(String.fromCharCode(10)))});
    show(r.data)}
   else{const q=await api('/api/quality',{});
    const gates=q.gates||[];
    let series=[];try{series=(await api('/api/rubric',{})).series||[]}
    catch(e){}
    $07('qSummary').textContent='بديل معلن (لا ربط خادمي '
     +'/api/quality/clips بعد، '+r.status+'): شارات النهائي كله '
     +'ناجح '+(q.passed||[]).join(',')
     +' | فاشل '+((q.failed||[]).join(',')||'لا شيء')
     +' + نافذة روبريك لكل كليب في عنوان شارته';
    document.querySelectorAll('.clip').forEach(el=>{
     const c=clipById(el.dataset&&el.dataset.clipId);
     let win='لا سلسلة روبريك';
     if(c&&series.length){const seg=series.filter(
       m=>m.t>=c.start&&m.t<=c.end);
      if(seg.length){const avg=k=>Math.round(1000*seg.reduce(
        (a,m)=>a+(m[k]||0),0)/seg.length)/1000;
       win='نافذة الكليب '+c.start+'–'+c.end+'ث: سواد '
        +avg('black_ratio')+' حركة '+avg('motion')
        +' إضاءة '+avg('mean_luma')+' ('+seg.length+' عينة)'}}
     badge(el,gates.map(g=>g.id+(g.pass?'✓':'✗')).join(' '),
      win+String.fromCharCode(10)+gates.map(g=>g.id+' '+g.name+' '
       +(g.pass?'ناجح':'فاشل')+' '+(g.score??'')+'/10')
       .join(String.fromCharCode(10)))});
    show(q)}}
  catch(e){toast('خطأ جودة: '+e.message);show('خطأ: '+e.message)}
  bq.disabled=false};
 /* 8) غراف روبريك hoverable */
 let rubricSeries=[];
 const br=$07('bRubric');
 if(br)br.onclick=async()=>{br.disabled=true;
  try{const r=await api('/api/rubric',{});
   rubricSeries=r.series||[];
   const dims=Object.entries(r.dimensions||{})
    .map(([k,v])=>k+' '+(v??'—')).join(' · ');
   $07('rubricTip').textContent='المجموع '+r.overall+'/10 '+r.verdict
    +' | '+dims;
   drawRubric(-1);show({overall:r.overall,verdict:r.verdict,
    dimensions:r.dimensions,measured:r.measured})}
  catch(e){toast('خطأ روبريك: '+e.message);show('خطأ: '+e.message)}
  br.disabled=false};
 function drawRubric(hoverI){const cv=$07('rubricGraph');if(!cv)return;
  const x=cv.getContext('2d');x.clearRect(0,0,cv.width,cv.height);
  const s=rubricSeries;if(!s.length)return;
  const line=(key,color,scale)=>{x.strokeStyle=color;x.beginPath();
   s.forEach((m,i)=>{const px=cv.width-(i/(s.length-1||1))*cv.width;
    const py=cv.height-Math.min((m[key]||0)*scale,1)*(cv.height-__DT:spacing.ui_rubric_plot_inset_px__)-__DT:spacing.ui_rubric_plot_bottom_px__;
    i?x.lineTo(px,py):x.moveTo(px,py)});x.stroke()};
  line('black_ratio','__DT:ui.rubric_black__',1);line('motion','__DT:ui.rubric_motion__',8);
  line('mean_luma','__DT:colors.ui_accent__',1/255);
  if(hoverI>=0&&s[hoverI]){const m=s[hoverI];
   $07('rubricTip').textContent=m.t+'ث · سواد '+m.black_ratio
    +' · حركة '+m.motion+' · إضاءة '+m.mean_luma
    +' · حدة '+m.sharpness_lap_var}}
 const rg=$07('rubricGraph');
 if(rg)rg.addEventListener('mousemove',ev=>{
  if(!rubricSeries.length)return;
  const r=rg.getBoundingClientRect();
  const frac=1-(ev.clientX-r.left)/r.width;
  drawRubric(Math.round(frac*(rubricSeries.length-1)))});
 /* 10) تصدير بخلفية + تقدم: فريمات مقاسة إن أرسلها الخادم
    (frames_done/total_frames من FrameProgress) وإلا تقدير مرحلي معلن */
 const be=$07('bExportJob');
 if(be)be.onclick=async()=>{be.disabled=true;
  const opts=exportOpts();
  try{await api('/api/export/start',opts);
   const poll=setInterval(async()=>{try{
    const p=await api('/api/export/progress');
    let pct=p.percent||0,label=p.stage+' · '+pct+'%';
    if(p.measured&&p.total_frames){
     pct=p.state==='done'?100:Math.min(99,Math.floor(
      100*(p.frames_done||0)/p.total_frames));
     label=p.stage+' · فريم '+(p.frames_done||0)+'/'
      +p.total_frames+' ('+pct+'% قياس فعلي)'
      +(p.fps?' · '+p.fps+' فريم/ث':'')
      +(p.eta_s!=null&&p.state==='running'
        ?' · متبقٍ ~'+p.eta_s+'ث':'')}
    else if(p.state==='running')label+=' (تقديري مرحلي)';
    $07('exportProg').value=pct;
    $07('exportStage').textContent=label
     +(p.elapsed_s!=null?' · '+p.elapsed_s+'ث':'');
    if(p.state==='done'||p.state==='error'){clearInterval(poll);
     be.disabled=false;
     if(p.state==='done'){pushMut({type:'export',
       label:'تصدير النهائي (مع تقدم)',options:opts});
      exportResult(true,'');show(p.result||p);await load()}
     else{exportResult(false,p.error||p.state);
      toast('خطأ تصدير: '+p.error);show('خطأ: '+p.error)}}}
   catch(e){clearInterval(poll);be.disabled=false;
    exportResult(false,e.message);
    toast('خطأ تقدم: '+e.message)}},700)}
  catch(e){be.disabled=false;exportResult(false,e.message);
   toast('خطأ تصدير: '+e.message)}};
 const _load2=load;
 load=async function(){await _load2();notePins();spatialPins()};
 if(TL){notePins();spatialPins()}
 /* 13) تنبيه خطأ مرئي + 14) مؤشر حفظ/غير محفوظ */
 const _show=show;
 show=function(o){_show(o);
  if(typeof o==='string'&&o.startsWith('خطأ'))toast(o)};
 window.addEventListener('error',e=>toast('خطأ واجهة: '+e.message));
 window.addEventListener('unhandledrejection',
  e=>toast('خطأ: '+((e.reason&&e.reason.message)||e.reason)));
 function setSaved(ok,label){const s=$07('saveState');if(!s)return;
  s.textContent=label;s.classList.toggle('dirty',!ok)}
 const _editOp=editOp;
 editOp=async function(body,label){setSaved(false,'جارٍ الحفظ…');
  await _editOp(body,label);
  const out=$('out').textContent||'';
  if(out.startsWith('خطأ'))setSaved(false,'غير محفوظ ✗ — '+label);
  else setSaved(true,'محفوظ ✓ '+new Date().toLocaleTimeString('ar-EG')
   +' — '+label)};
 /* 12) منتقي مصادر */
 async function loadSources(){try{const d=await api('/api/sources');
  const sel=$07('srcSel');if(!sel)return;
  sel.innerHTML=(d.sources||[]).map(s=>'<option value="'
   +esc(s.path)+'">'+esc(s.kind)+' · '+esc(s.name)+' ('
   +Math.round(s.size/1024)+'KB)</option>').join('');
  $07('srcInfo').textContent=(d.sources||[]).length
   +' مصدرًا محليًا متاحًا'}catch(e){toast('خطأ مصادر: '+e.message)}}
 const bs=$07('bSrcRefresh');if(bs)bs.onclick=loadSources;
 const ba=$07('bSrcAdd');
 if(ba)ba.onclick=()=>{const v=$07('srcSel').value;
  if(!v)return toast('اختر مصدرًا أولًا');
  $('addClipPath').value=v;
  editOp({op:'add_clip',source:v,
   track_id:SEL?SEL.track_id:null},'أُضيف مصدر '+v)};
 /* 16) رابط تنزيل يظهر عند وجود نهائي */
 async function dlState(){try{const tl=await api('/api/timeline');
  const a=$07('dlExport');if(!a)return;
  a.style.display=tl.final_exists?'':'none';
  $07('dlInfo').textContent=tl.final_exists
   ?('النهائي: '+(tl.final||'')):'لا تصدير نهائي بعد'}
  catch(e){}}
 /* 15) معاينة hover-scrub من النهائي (Range قائم خادميًا) */
 const tlEl=$07('tl'),hp=$07('hoverPrev');
 if(tlEl&&hp){tlEl.addEventListener('mousemove',ev=>{
   if(!TL||!TL.final_exists)return;
   const lane=tlEl.querySelector('.lane');if(!lane)return;
   const r=lane.getBoundingClientRect();
   const frac=Math.min(Math.max(1-(ev.clientX-r.left)/r.width,0),1);
   if(!hp.src)hp.src='/media/final.mp4';
   hp.currentTime=frac*Math.max(TL.duration,.1);
   hp.style.display='block';
   hp.style.left=Math.min(ev.clientX+__DT:spacing.ui_hover_offset_x_px__,innerWidth-__DT:spacing.ui_hover_edge_margin_px__)+'px';
   hp.style.top=Math.max(ev.clientY-__DT:spacing.ui_hover_offset_y_px__,__DT:spacing.ui_hover_min_top_px__)+'px'});
  tlEl.addEventListener('mouseleave',()=>hp.style.display='none')}
 const _load3=load;
 load=async function(){await _load3();dlState()};
 loadSources();dlState();
 /* 17) تدقيق RTL: مسارات/أرقام LTR معزولة، بقية اللوحات RTL */
 document.querySelectorAll('input[placeholder*="مسار"],#addClipPath,#optWords,#optAlign')
  .forEach(el=>{el.classList.add('ltr');el.setAttribute('dir','ltr')});
 document.querySelectorAll('.card,.track,#notes,#caps,#cards')
  .forEach(el=>el.setAttribute('dir','rtl'));
 /* 18) قائمة مراجعة بشرية */
 let reviewItems=[];
 async function loadReview(){try{const d=await api('/api/review-checklist');
  reviewItems=d.items||[];const saved=new Set(d.saved_checked||[]);
  const box=$07('reviewList');box.innerHTML='';
  let group='';
  for(const it of reviewItems){
   if(it.group!==group){group=it.group;
    const h=document.createElement('div');h.innerHTML='<b>'+esc(group)+'</b>';
    box.appendChild(h)}
   const row=document.createElement('label');row.className='row';
   const cb=document.createElement('input');cb.type='checkbox';
   cb.dataset.id=it.id;cb.checked=saved.has(it.id);
   const s=document.createElement('span');s.textContent=it.text;
   row.append(cb,s);box.appendChild(row)}
  reviewGate(d)}catch(e){toast('خطأ مراجعة: '+e.message)}}
 function reviewGate(d){const el=$07('reviewState');if(!el)return;
  el.textContent=d&&d.ready_to_publish
   ?'اكتملت المراجعة البشرية ✓ — النشر ما يزال بإذن صريح منفصل'
   :'«جاهز للنشر» مقفل: '+(d?d.checked_count:0)+'/'
    +(d?d.total:reviewItems.length)+' بندًا'}
 const brv=$07('bReviewSave');
 if(brv)brv.onclick=async()=>{try{
  const checked=[...document.querySelectorAll(
   '#reviewList input[type=checkbox]:checked')].map(c=>c.dataset.id);
  const d=await api('/api/review-checklist',
   {checked,reviewer:$07('reviewerName').value.trim()});
  reviewGate(d);show(d)}catch(e){toast('خطأ حفظ مراجعة: '+e.message)}};
 /* 19) لوحة regression قبل/بعد: قراءة حية عند الطلب (07-19) */
 async function loadRegression(){const box=$07('regressionDash');
  if(!box)return;
  try{const d=await api('/api/regression');
   const row=(a,b)=>'<div class="row"><span>'+esc(a)
    +'</span><b class="num">'+esc(b)+'</b></div>';
   let h='';
   if(!d.ok)h+=(d.errors||[]).map(e=>'<div class="row"><span>'
    +'⚠ مصدر مرفوض ('+esc(e.source)+')</span><b>'
    +esc(e.error)+'</b></div>').join('');
   h+=row('قُرئ حيًا عند الطلب (الرياض)',d.read_at||'غير معلن');
   const last=d.last_regression;
   if(last){h+=row('آخر regression #'+last.index,
     last.label||'بلا عنوان مسجل');
    h+=row('زمنه',last.at_recorded?last.at:'غير مسجل في قيده');
    if(last.before!=null)h+=row('قبل',last.before);
    if(last.after!=null)h+=row('بعد',last.after);
    if(last.result!=null)h+=row('النتيجة',last.result);
    if(last.targeted)h+=row('مستهدف',last.targeted)}
   else h+=row('آخر regression','غير متاح — انظر خطأ المصدر أعلاه');
   if(d.counts)h+=row('بنود STATE',
    'done '+d.counts.done+' · blocked '+d.counts.blocked
    +' · pending '+d.counts.pending+' / '+d.counts.total);
   (d.blocked_items||[]).forEach(i=>h+=row('blocked',
    i.id+(i.title?' — '+i.title:'')));
   (d.pending_items||[]).forEach(i=>h+=row('pending',
    i.id+(i.title?' — '+i.title:'')));
   if(d.verify)h+=row('برهان R2 verify',
    (d.verify.ok?'ناجح':'فاشل')+' '+d.verify.checks_passed+'/'
    +d.verify.checks_total+' — '+(d.verify.suites||''));
   if(d.test_results)h+=row('نتائج الاختبارات القائمة',
    d.test_results.suites_passed+'/'+d.test_results.suites_total
    +' مجموعة في '+d.test_results.total_seconds+'ث'
    +(d.test_results.failed.length?' · فاشل: '
      +d.test_results.failed.map(f=>f.suite).join('، '):''));
   if(d.changelog){h+=row('CHANGELOG',
     d.changelog.count+' قيدًا · آخره #'
     +(d.changelog.last.seq??'؟')+' '
     +(d.changelog.last.at||'بلا زمن'));
    h+='<small>'+esc(d.changelog.since_basis)
     +(d.changelog.since_last_regression!=null
       ?' = '+d.changelog.since_last_regression:'')+'</small>';
    h+=(d.changelog.recent||[]).map(r=>row(
     'تغيير #'+(r.seq??'؟')+' '+(r.at||''),
     (r.item?r.item+': ':'')+(r.what||''))).join('')}
   h+=row('STATE مولّد',d.state_generated_at||'غير متاح');
   Object.keys(d.sources||{}).forEach(k=>{const s=d.sources[k];
    h+=row('مصدر '+k,s.status==='ok'
     ?'آخر تعديل '+s.mtime+' (قبل '+s.age_seconds+'ث)'
     :'مرفوض: '+(s.error||s.status))});
   h+='<small>'+esc(d.note||'')+'</small>';
   box.innerHTML=h}
  catch(e){box.innerHTML='<div class="row"><span>⚠ تعذّرت قراءة '
   +'لوحة regression</span><b>'+esc(e.message)+'</b></div>';
   toast('خطأ regression: '+e.message)}}
 const brg=$07('bRegression');if(brg)brg.onclick=loadRegression;
 /* 20) B-roll بالترخيص + اعتماد صريح قبل أي إدراج */
 const bb=$07('bBroll');
 if(bb)bb.onclick=async()=>{const sentence=$07('brollSentence').value.trim()
   ||(SEL&&SEL.text)||'';
  if(!sentence)return toast('اكتب جملة أو اختر كليب كابشن');
  bb.disabled=true;
  try{const d=await api('/api/broll-suggest',{sentence});
   const box=$07('brollList');box.innerHTML=
    (d.proposals||[]).length?'':'<small>لا اقتراح موثق الترخيص لهذه الجملة</small>';
   for(const pr of d.proposals||[]){
    const row=document.createElement('div');row.className='row';
    const info=document.createElement('span');
    info.innerHTML='<b>'+esc(pr.asset_name)+'</b> · درجة '+pr.score
     +'<br><small>الترخيص: '+esc(pr.license_text||'غير موثق')
     +' · المصدر: '+esc(pr.source||'؟')+' · الحالة: '
     +esc(pr.status)+'</small>';
    const lab=document.createElement('label');
    const cb=document.createElement('input');cb.type='checkbox';
    lab.append(cb,document.createTextNode(' اعتماد صريح'));
    const btn=document.createElement('button');btn.className='alt';
    btn.textContent='إدراج';btn.disabled=true;
    cb.onchange=()=>btn.disabled=!cb.checked;
    btn.onclick=()=>{if(!cb.checked)return toast('لا إدراج بلا اعتماد صريح');
     if(!confirm('إدراج '+pr.asset_name+' بترخيص '
      +(pr.license_text||'؟')+'؟'))return;
     editOp({op:'add_clip',source:pr.asset_path,track_id:null},
      'أُدرج B-roll معتمد '+pr.asset_name)};
    row.append(info,lab,btn);box.appendChild(row)}}
  catch(e){toast('خطأ B-roll: '+e.message)}
  bb.disabled=false};
 /* F4: مكتبة/قوالب/بصري/تشخيص مصادر — منقولة من الخادمين المتقاعدين */
 async function loadLocalCaps(){
  try{const tp=await api('/api/templates');
   $07('templates').textContent=(tp||[]).join('، ')||'لا قوالب'}catch(e){}
  try{const v=await api('/api/visual');
   $07('visualState').textContent='كاشف الوجه: '+
    JSON.stringify(v.face_detector||v.error||v)}catch(e){}
  try{const d=await api('/api/sources');
   $07('diagSel').innerHTML=(d.diagnostic_sources||[]).map(
    x=>'<option value="'+esc(x.id)+'">'+esc(x.label)+'</option>').join('')}catch(e){}}
 const libIn=$07('libsearch');
 if(libIn)libIn.oninput=async e=>{try{
   const d=await api('/api/library?q='+encodeURIComponent(e.target.value));
   $07('libresults').innerHTML=(d||[]).slice(0,12).map(
    x=>'<div>'+esc(x.name)+' <small>'+esc(x.path)+'</small></div>').join('')
    ||'<small>لا نتائج</small>'}catch(err){toast('خطأ مكتبة: '+err.message)}};
 const bDiag=$07('bDiag');
 if(bDiag)bDiag.onclick=async()=>{try{
   const src=$07('diagSel').value;
   const d=await api('/api/timeline?source='+encodeURIComponent(src));
   $07('diagInfo').textContent=src+': '+d.schema+' • '+d.duration+
    'ث • مسارات '+(d.tracks||[]).length+' • تحقق '+
    (d.validation&&d.validation.ok?'سليم':'أخطاء')}catch(e){
   toast('خطأ تشخيص: '+e.message)}};
 const capIn=$07('capsearch');
 if(capIn)capIn.oninput=e=>{const q=e.target.value;
  document.querySelectorAll('#caps .row').forEach(r=>{
   r.style.display=r.textContent.includes(q)?'':'none'})};
 const bTheme=$07('bTheme');
 function _theme50(){const _L=window.__rzDavinciLayoutLogic;
  const _light=document.body.classList.contains('light');
  const _plan=_L?_L.themePlan(_light)
   :{pressed:_light,label:_light?'فاتح الآن — بدّل لداكن'
     :'داكن الآن — بدّل لفاتح'};
  if(bTheme){bTheme.setAttribute('aria-pressed',
    _plan.pressed?'true':'false');
   bTheme.textContent=_plan.label}
  try{localStorage.setItem('rzTheme50',_light?'light':'dark')}
  catch(_){}}
 try{if(localStorage.getItem('rzTheme50')==='light')
  document.body.classList.add('light')}catch(_){}
 _theme50();
 if(bTheme)bTheme.onclick=()=>{
  document.body.classList.toggle('light');_theme50()};
 loadLocalCaps();
 loadReview();loadRegression();
 window.__p07={waveLanes,thumbs,notesCtl,notePins,spatialPins,
  validXY,drawRubric,
  loadSources,dlState,toast,pushMut,mutStep,mutState,syncMut,
  loadTimelineIndex,movePlayhead,clipById};
})();
</script>
"""



def _render_p07(tokens=None, config=None):
    """Q2/Q4: كل ألوان/مقاسات/مدة toast من design-tokens/motion-config."""
    t = tokens or TOKENS
    c = config or MOTION_CONFIG
    return (_design_q2.fill_placeholders(_CSS_RAW, t),
            _design_q2.fill_placeholders(_PANELS_RAW, t),
            _motion_q4.fill_placeholders(
                _design_q2.fill_placeholders(_JS_RAW, t), c))


_CSS_RAW, _PANELS_RAW, _JS_RAW = _CSS, _PANELS, _JS
_CSS, _PANELS, _JS = _render_p07()


def patch_html(html: str) -> tuple[str, dict]:
    if "__PROMPT07__" in html:
        return html, {"already_patched": True}
    html = html.replace("</style>", _CSS + "</style>", 1)
    html = html.replace("</body>", _PANELS + _JS + "</body>", 1)
    return html, {"already_patched": False, "items": [3, 4, 5, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]}
