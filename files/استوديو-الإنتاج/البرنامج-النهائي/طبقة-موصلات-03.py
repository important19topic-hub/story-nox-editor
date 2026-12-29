#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prompt 03 — طبقة موصلات أدوات/خدمات (MCP-equivalent) محلية مجانية.

واجهة موصل صريحة لكل موصل: اسم + طريقة مصادقة + مخطط إدخال + مخطط
إخراج + نمط فشل معلن + كلفة معلنة. السجل (Registry) هو نقطة الاستدعاء
الوحيدة من المحرر: التسجيل والتبديل يحدثان داخل هذه الطبقة فقط، فلا
يتغير أي كود خارجها عند استبدال موصل بآخر بنفس الاسم والمخططين.

الموصلات الحقيقية المدمجة (كلها مجانية محلية، بلا مصادقة وبلا شبكة):
ffprobe المحلي يفحص ملف وسائط ويعيد بياناته الوصفية وبصمة SHA-256
وحجمه والمهلة المطبقة وfps كل مسار (مسار الاستلام
استلام-وتجهيز-فيديو.py يستدعيه عبر هذه الطبقة لا مباشرة، ويقترح
B-roll من مكتبة الملحقات بحالة pending_approval بلا استيراد ولا
إدراج)؛ وموصّلا مكتبة
الملحقات الداخلية (library-search-local / library-import-local) يبحثان في
مكتبة ملحقات Story Nox الموثقة الترخيص ويستوردان أصلًا واحدًا معتمدًا
إلى مجلد مشروع محدد بنسخ وبصمة SHA-256 بعد تحقق الترخيص الموثق في
فهارس المكتبة — الاستيراد ملف فقط بحالة بانتظار اعتماد، بلا أي إدراج
آلي في التايملاين، وغير الموثق/المحظور/خارج المكتبة يُرفض صراحة.

سياسة الكلفة (صريحة، لا صامتة): أي موصل كلفته ليست "free_local" محظور
الاستدعاء افتراضيًا؛ لا يُستدعى إلا بإذن صريح (PaidPermission) يسمّي
الكلفة حرفيًا كما أعلنها الموصل ويسمّي من أذن. إذن لا يسمّي الكلفة
بالضبط = رفض منظم paid_blocked، ولا يُنفَّذ الموصل أصلًا.

نمط الفشل المعلن: invoke لا يرفع استثناءً أبدًا ولا يُسقط المحرر؛ كل
فشل يعود قاموسًا منظمًا {ok: False, connector, error: {code, message,
declared_failure_mode}} بأحد الرموز: unknown_connector / invalid_input /
paid_blocked / connector_failed / connector_exception / timeout /
output_schema_violation.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field

FREE_LOCAL = "free_local"

_TYPE_MAP = {"str": str, "int": int, "float": (int, float),
             "bool": bool, "list": list, "dict": dict}


@dataclass(frozen=True)
class ConnectorSpec:
    """عقد الموصل الصريح — كل حقل إلزامي عدا الكلفة (افتراضها مجاني محلي)."""
    name: str
    auth_method: str            # مثال: none_local_binary / api_key_env / oauth
    input_schema: dict          # {حقل: {"type": "str", "required": True}}
    output_schema: dict
    failure_mode: str           # وصف معلن لكيف يفشل وكيف يُحتوى
    cost: str = FREE_LOCAL      # free_local أو وصف كلفة حرفي للمدفوع

    def __post_init__(self):
        for attr in ("name", "auth_method", "failure_mode", "cost"):
            if not str(getattr(self, attr) or "").strip():
                raise ValueError(f"ConnectorSpec.{attr} إلزامي غير فارغ")
        for attr in ("input_schema", "output_schema"):
            if not isinstance(getattr(self, attr), dict):
                raise ValueError(f"ConnectorSpec.{attr} يجب أن يكون dict")

    @property
    def is_paid(self) -> bool:
        return self.cost != FREE_LOCAL

    def describe(self) -> dict:
        return {"name": self.name, "auth_method": self.auth_method,
                "input_schema": self.input_schema,
                "output_schema": self.output_schema,
                "failure_mode": self.failure_mode, "cost": self.cost,
                "paid": self.is_paid}


@dataclass(frozen=True)
class PaidPermission:
    """إذن صريح لموصل مدفوع: يسمّي الكلفة حرفيًا ويسمّي من أذن."""
    cost_named: str
    approved_by: str


class ConnectorError(Exception):
    """فشل متوقع من داخل موصل، برمز منظم — يُحتوى ولا ينتشر."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _validate(schema: dict, payload, label: str) -> str | None:
    if not isinstance(payload, dict):
        return f"{label} يجب أن يكون dict"
    for fname, rule in schema.items():
        rule = rule or {}
        if fname not in payload or payload[fname] is None:
            if rule.get("required"):
                return f"{label}: حقل إلزامي مفقود: {fname}"
            continue
        tname = rule.get("type")
        if tname in _TYPE_MAP:
            val = payload[fname]
            if tname == "int" and isinstance(val, bool):
                return f"{label}: {fname} يجب أن يكون int لا bool"
            if not isinstance(val, _TYPE_MAP[tname]):
                return (f"{label}: {fname} يجب أن يكون {tname} "
                        f"لا {type(val).__name__}")
    return None


@dataclass
class ConnectorRegistry:
    """سجل الموصلات: تسجيل/تبديل/استدعاء. الاستدعاء لا يرفع أبدًا."""
    _connectors: dict = field(default_factory=dict)

    def register(self, spec: ConnectorSpec, invoke_fn, *,
                 replace: bool = False) -> dict:
        if not callable(invoke_fn):
            raise ValueError("invoke_fn يجب أن يكون قابلًا للاستدعاء")
        if spec.name in self._connectors and not replace:
            raise ValueError(
                f"موصل مسجل أصلًا: {spec.name} — للتبديل مرّر replace=True")
        swapped = spec.name in self._connectors
        self._connectors[spec.name] = (spec, invoke_fn)
        return {"registered": spec.name, "swapped": swapped,
                "cost": spec.cost, "paid": spec.is_paid}

    def swap(self, spec: ConnectorSpec, invoke_fn) -> dict:
        """تبديل محوّل بآخر بنفس الاسم — داخل الطبقة فقط، بلا لمس خارجها."""
        return self.register(spec, invoke_fn, replace=True)

    def describe_all(self) -> list:
        return [spec.describe()
                for spec, _ in sorted(self._connectors.values(),
                                      key=lambda kv: kv[0].name)]

    def _fail(self, name, code, message, spec=None) -> dict:
        return {"ok": False, "connector": name,
                "error": {"code": code, "message": message,
                          "declared_failure_mode":
                              spec.failure_mode if spec else None}}

    def invoke(self, name: str, payload: dict, *,
               permission: PaidPermission | None = None) -> dict:
        entry = self._connectors.get(name)
        if entry is None:
            return self._fail(name, "unknown_connector",
                              f"موصل غير مسجل: {name}")
        spec, fn = entry
        if spec.is_paid:
            if (permission is None
                    or permission.cost_named != spec.cost
                    or not str(permission.approved_by or "").strip()):
                return self._fail(
                    name, "paid_blocked",
                    f"موصل مدفوع محظور بلا إذن صريح يسمّي الكلفة حرفيًا "
                    f"«{spec.cost}» ويسمّي من أذن؛ لم يُنفَّذ الموصل", spec)
        err = _validate(spec.input_schema, payload, "إدخال")
        if err:
            return self._fail(name, "invalid_input", err, spec)
        try:
            result = fn(dict(payload))
        except ConnectorError as e:
            return self._fail(name, e.code, e.message, spec)
        except subprocess.TimeoutExpired:
            return self._fail(name, "timeout",
                              "انتهت مهلة الموصل؛ المحرر لم يسقط", spec)
        except Exception as e:  # احتواء كامل: فشل موصل لا يُسقط المحرر
            return self._fail(name, "connector_exception",
                              f"{type(e).__name__}: {e}", spec)
        err = _validate(spec.output_schema, result, "إخراج")
        if err:
            return self._fail(name, "output_schema_violation", err, spec)
        return {"ok": True, "connector": name, "result": result}


# ------------------------------------------------ الموصل الحقيقي: ffprobe
FFPROBE_SPEC = ConnectorSpec(
    name="ffprobe-local",
    auth_method="none_local_binary",
    input_schema={"path": {"type": "str", "required": True},
                  "timeout_s": {"type": "float", "required": False}},
    output_schema={"path": {"type": "str", "required": True},
                   "format_name": {"type": "str", "required": True},
                   "duration_s": {"type": "float", "required": True},
                   "streams": {"type": "list", "required": True},
                   "sha256": {"type": "str", "required": True},
                   "size_bytes": {"type": "int", "required": True},
                   "timeout_s": {"type": "float", "required": True}},
    failure_mode=("ثنائي ffprobe غائب أو ملف غير موجود أو ملف لا يُفحص أو "
                  "مهلة منتهية أو مهلة خارج (0,600] ثانية: كلها تعود "
                  "فشلًا منظمًا برمز (binary_missing/file_missing/"
                  "probe_failed/timeout/invalid_timeout) ولا ترفع "
                  "استثناءً للمحرر؛ النجاح يحمل بصمة SHA-256 للملف "
                  "المفحوص وحجمه والمهلة المطبقة وfps كل مسار"),
    cost=FREE_LOCAL)


def _stream_fps(stream: dict) -> float:
    """fps من avg_frame_rate ثم r_frame_rate؛ 0.0 عند تعذر الحساب."""
    raw = stream.get("avg_frame_rate") or stream.get("r_frame_rate") or "0/1"
    try:
        num, den = str(raw).split("/")
        return float(num) / float(den) if float(den) else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0


def make_ffprobe_invoke(binary: str = "ffprobe"):
    """مصنع محوّل ffprobe — تبديل الثنائي/المسار يبقى داخل الطبقة."""
    def _invoke(payload: dict) -> dict:
        path = payload["path"]
        raw_timeout = payload.get("timeout_s")
        timeout = 30.0 if raw_timeout is None else float(raw_timeout)
        if not (0.0 < timeout <= 600.0):   # يشمل NaN/inf أيضًا
            raise ConnectorError(
                "invalid_timeout",
                f"مهلة ffprobe يجب أن تكون في (0,600] ثانية: {raw_timeout!r}")
        exe = shutil.which(binary) if os.sep not in binary else (
            binary if os.path.isfile(binary) else None)
        if not exe:
            raise ConnectorError("binary_missing",
                                 f"ثنائي ffprobe غير موجود: {binary}")
        if not os.path.isfile(path):
            raise ConnectorError("file_missing",
                                 f"ملف غير موجود: {path}")
        proc = subprocess.run(
            [exe, "-v", "error", "-show_format", "-show_streams",
             "-of", "json", path],
            capture_output=True, text=True, timeout=timeout)
        if proc.returncode != 0:
            raise ConnectorError(
                "probe_failed",
                f"ffprobe فشل (خروج {proc.returncode}): "
                f"{(proc.stderr or '').strip()[:300]}")
        try:
            data = json.loads(proc.stdout or "{}")
        except json.JSONDecodeError as e:
            raise ConnectorError("probe_failed",
                                 f"إخراج ffprobe ليس JSON: {e}")
        fmt = data.get("format") or {}
        streams = []
        for s in data.get("streams") or []:
            streams.append({
                "codec_type": s.get("codec_type"),
                "codec_name": s.get("codec_name"),
                "width": s.get("width"), "height": s.get("height"),
                "fps": _stream_fps(s),
                "sample_rate": s.get("sample_rate"),
                "channels": s.get("channels")})
        try:
            duration = float(fmt.get("duration"))
        except (TypeError, ValueError):
            duration = 0.0
        return {"path": path,
                "format_name": str(fmt.get("format_name") or ""),
                "duration_s": duration, "streams": streams,
                "sha256": _sha256_file(path),
                "size_bytes": os.path.getsize(path),
                "timeout_s": timeout}
    return _invoke


# --------------------------------------- موصّلا مكتبة الملحقات الداخلية
# المكتبة القانونية بجانب استوديو الإنتاج:
#   <files>/مكتبة-ملحقات-Story-Nox/ وتراخيصها موثقة في
#   05-التراخيص-والمصادر/*.txt (فهرس صوت + فهرس B-roll/موشن + فهرس فونتات؛
#   الفهرس الرئيسي نسخة مجمعة منها فلا يُقرأ معها حتى لا يتضاعف التوثيق).
# الترخيص لا يُفترض من وجود الملف: أصل بلا سطر موثق في الفهارس =
# documented=False واستيراده مرفوض، وترخيص خارج قائمة السماح الصريحة
# أدناه أو فيه عبارة حظر صريحة = مرفوض أيضًا، وكل ذلك قبل أي نسخ.
_LIBRARY_DIRNAME = "مكتبة-ملحقات-Story-Nox"
_LICENSE_DIRNAME = "05-التراخيص-والمصادر"
_MAIN_INDEX = "الفهرس-الرئيسي.txt"
_BIDI_RE = re.compile(r"[‎‏‪-‮⁦-⁩﻿]")
# قائمة سماح صريحة: ما ليس فيها لا يُستورد مهما بدا بريئًا.
_LICENSE_ALLOWED = (
    "cc0", "public domain", "ملك عام", "الملك العام",
    "رخصة pexels", "pexels license",
    "sil ofl", "ofl 1.1", "open font license",
    "أُنشئ خصيصًا لمكتبة story nox", "حقوقه للقناة",
)
# عبارات حظر صريحة تتقدم على السماح (ضيقة عمدًا: رخصة Pexels الموثقة
# تمنع بيع الملف منفردًا/الشعار فقط، فلا تُحظر بعبارات منع عامة).
_LICENSE_BLOCKED = (
    "all rights reserved", "جميع الحقوق محفوظة",
    "editorial use only", "استخدام تحريري فقط",
    "non-commercial", "noncommercial", "غير تجاري",
    "مدفوع", "paid license", "ترخيص مدفوع",
)


def _default_library_root() -> str:
    env = os.environ.get("STORY_NOX_LIBRARY_ROOT", "").strip()
    if env:
        return env
    here = os.path.dirname(os.path.abspath(__file__))
    # البرنامج-النهائي/ -> استوديو-الإنتاج/ -> files/ (فيه المكتبة)
    return os.path.join(os.path.dirname(os.path.dirname(here)),
                        _LIBRARY_DIRNAME)


def _license_verdict(license_text: str) -> tuple[bool, str | None]:
    """(مسموح؟، سبب الرفض) — الحظر الصريح أولًا ثم قائمة السماح."""
    low = (license_text or "").strip().lower()
    if not low:
        return False, "license_undocumented"
    for phrase in _LICENSE_BLOCKED:
        if phrase in low:
            return False, "license_blocked"
    for phrase in _LICENSE_ALLOWED:
        if phrase in low:
            return True, None
    return False, "license_not_allowed"


def _clean_index_line(line: str) -> str:
    return _BIDI_RE.sub("", line).strip()


def _parse_license_indexes(root: str) -> tuple[dict, list]:
    """يقرأ فهارس الترخيص الجزئية -> ({مسار نسبي: سجل ترخيص}, [ملفات فهرس]).

    صيغ موثقة فعليًا في المكتبة: صوت «- الاسم: 01-الصوت/...»؛
    B-roll/موشن «N. الاسم: ملف» + «المكان: مجلد»؛ فونتات «■ عائلة» +
    «الأوزان (...): اسم (وزن), ...» وملفاتها المرافقة المذكورة صراحة في
    الفهرس (OFL.txt وMETADATA.pb ومعاينة-RTL.png داخل مجلد العائلة).
    """
    lic_dir = os.path.join(root, _LICENSE_DIRNAME)
    if not os.path.isdir(lic_dir):
        raise ConnectorError(
            "library_index_missing",
            f"مجلد فهارس الترخيص غير موجود: {lic_dir} — لا تحقق ترخيص "
            f"ممكن، فلا بحث موثق ولا استيراد")
    index_files = sorted(
        f for f in os.listdir(lic_dir)
        if f.endswith(".txt") and f != _MAIN_INDEX
        and os.path.isfile(os.path.join(lic_dir, f)))
    if not index_files and os.path.isfile(os.path.join(lic_dir, _MAIN_INDEX)):
        index_files = [_MAIN_INDEX]
    if not index_files:
        raise ConnectorError(
            "library_index_missing",
            f"لا ملفات فهرس ترخيص في {lic_dir} — لا تحقق ترخيص ممكن")
    records: dict[str, dict] = {}
    for fname in index_files:
        with open(os.path.join(lic_dir, fname), encoding="utf-8",
                  errors="replace") as fh:
            lines = [_clean_index_line(ln) for ln in fh]
        entry: dict | None = None
        family: dict | None = None

        def flush_entry():
            if not entry or not entry.get("name"):
                return
            name = entry["name"]
            rel = name if "/" in name else (
                f"{entry['place']}/{name}" if entry.get("place") else name)
            records[rel.replace(os.sep, "/")] = {
                "license": entry.get("license", ""),
                "source": entry.get("source", ""),
                "url": entry.get("url", ""),
                "function": entry.get("function", ""),
                "index_file": fname}

        def flush_family():
            if not family or not family.get("name"):
                return
            base = f"04-النصوص-والفونتات/{family['name']}"
            names = [f"{w}.ttf" for w in family.get("weights", [])]
            # مرافقات مذكورة صراحة في فهرس الفونتات داخل مجلد كل عائلة
            names += ["OFL.txt", "METADATA.pb", "معاينة-RTL.png"]
            for fn in names:
                records[f"{base}/{fn}"] = {
                    "license": family.get("license", ""),
                    "source": family.get("source", ""),
                    "url": family.get("url", ""),
                    "function": "فونت عربي أصلي (عائلة موثقة في الفهرس)",
                    "index_file": fname}

        for line in lines:
            m = re.match(r"^(?:-\s*)?(?:\d+\.\s*)?الاسم:\s*(.+)$", line)
            if m:
                flush_entry()
                entry = {"name": m.group(1).strip()}
                continue
            m = re.match(r"^■\s*(.+)$", line)
            if m:
                flush_entry(); entry = None
                flush_family()
                family = {"name": m.group(1).strip(), "weights": []}
                continue
            target = entry if entry is not None else family
            if target is None or ":" not in line:
                continue
            key, _, value = line.partition(":")
            key, value = key.strip(), value.strip()
            if key == "المكان" and entry is not None:
                entry["place"] = value
            elif key == "الوظيفة" and entry is not None:
                entry["function"] = value
            elif key.startswith("الأوزان") and family is not None:
                family["weights"] = [
                    w.strip() for w in
                    re.findall(r"([A-Za-z0-9][A-Za-z0-9\-]*)\s*\(\d+\)",
                               value)]
            elif key == "المصدر":
                # فونتات: «Google Fonts | الرابط: ... | مستودع الترخيص: ...»
                target["source"] = value.split("|")[0].strip()
                url = re.search(r"الرابط:\s*(\S+)", value)
                if url:
                    target["url"] = url.group(1)
            elif key == "الرابط":
                target["url"] = value
            elif key == "الترخيص":
                # صوت: «CC0 1.0 | تاريخ التنزيل: ...» — الترخيص قبل |
                target["license"] = value.split("|")[0].strip()
        flush_entry()
        flush_family()
    return records, index_files


def _library_assets(root: str) -> tuple[list, list]:
    """كل ملفات الأصول (عدا فهارس الترخيص وREADME) مع حالة توثيقها."""
    if not os.path.isdir(root):
        raise ConnectorError("library_missing",
                             f"مجلد مكتبة الملحقات غير موجود: {root}")
    records, index_files = _parse_license_indexes(root)
    assets = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames
                             if not d.startswith(".")
                             and d != _LICENSE_DIRNAME)
        for fn in sorted(filenames):
            if fn.startswith("."):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if "/" not in rel:      # README-دليل-الاستخدام.md ليس أصلًا
                continue
            rec = records.get(rel)
            allowed, reason = _license_verdict(
                rec["license"] if rec else "")
            assets.append({
                "asset": rel,
                "category": rel.split("/")[0],
                "size_bytes": os.path.getsize(full),
                "documented": rec is not None,
                "license": rec["license"] if rec else None,
                "source": rec["source"] if rec else None,
                "url": rec["url"] if rec else None,
                "function": rec["function"] if rec else None,
                "index_file": rec["index_file"] if rec else None,
                "importable": bool(rec) and allowed,
                "refusal_reason": None if (rec and allowed) else (
                    reason or "license_undocumented")})
    assets.sort(key=lambda a: a["asset"])
    return assets, index_files


LIBRARY_SEARCH_SPEC = ConnectorSpec(
    name="library-search-local",
    auth_method="none_local_filesystem",
    input_schema={"query": {"type": "str", "required": False},
                  "category": {"type": "str", "required": False},
                  "documented_only": {"type": "bool", "required": False},
                  "limit": {"type": "int", "required": False}},
    output_schema={"library_root": {"type": "str", "required": True},
                   "index_files": {"type": "list", "required": True},
                   "total_matched": {"type": "int", "required": True},
                   "assets": {"type": "list", "required": True}},
    failure_mode=("مكتبة غائبة أو فهارس ترخيص غائبة: فشل منظم برمز "
                  "(library_missing/library_index_missing)؛ أصل بلا سطر "
                  "ترخيص موثق يظهر documented=False وغير قابل للاستيراد، "
                  "ولا يُرفع استثناء للمحرر"),
    cost=FREE_LOCAL)


def make_library_search_invoke(library_root: str | None = None):
    """بحث/قائمة أصول المكتبة بترخيصها الموثق — قراءة فقط، بلا شبكة."""
    def _invoke(payload: dict) -> dict:
        root = os.path.abspath(library_root or _default_library_root())
        assets, index_files = _library_assets(root)
        query = str(payload.get("query") or "").strip().lower()
        category = str(payload.get("category") or "").strip()
        if query:
            assets = [a for a in assets if query in " ".join(
                str(a[k] or "") for k in
                ("asset", "license", "source", "function")).lower()]
        if category:
            assets = [a for a in assets if a["category"] == category]
        if payload.get("documented_only"):
            assets = [a for a in assets if a["documented"]]
        limit = payload.get("limit") or 50
        limit = max(1, min(int(limit), 500))
        return {"library_root": root, "index_files": index_files,
                "total_matched": len(assets), "assets": assets[:limit]}
    return _invoke


LIBRARY_IMPORT_SPEC = ConnectorSpec(
    name="library-import-local",
    auth_method="none_local_filesystem",
    input_schema={"asset": {"type": "str", "required": True},
                  "project_dir": {"type": "str", "required": True},
                  "approved_by": {"type": "str", "required": False}},
    output_schema={"asset": {"type": "str", "required": True},
                   "imported_path": {"type": "str", "required": True},
                   "sha256": {"type": "str", "required": True},
                   "size_bytes": {"type": "int", "required": True},
                   "license": {"type": "str", "required": True},
                   "status": {"type": "str", "required": True},
                   "timeline_inserted": {"type": "bool", "required": True},
                   "already_present": {"type": "bool", "required": True},
                   "manifest_path": {"type": "str", "required": True}},
    failure_mode=("رفض صريح منظم قبل أي نسخ برمز: approval_required (بلا "
                  "معتمِد مسمّى) / path_traversal أو path_outside_library "
                  "(خارج المكتبة أو رابط رمزي يخرج منها) / asset_missing / "
                  "license_undocumented أو license_blocked أو "
                  "license_not_allowed (ترخيص غير موثق أو محظور أو خارج "
                  "قائمة السماح) / project_dir_missing / "
                  "destination_inside_library / destination_conflict (ملف "
                  "مختلف بنفس الاسم لا يُكتب فوقه أبدًا) / copy_failed؛ "
                  "النجاح نسخ ملف واحد + بصمة SHA-256 + بيان مصدر، بحالة "
                  "pending_approval وبلا إدراج في التايملاين"),
    cost=FREE_LOCAL)


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def make_library_import_invoke(library_root: str | None = None):
    """استيراد أصل واحد معتمد: تحقق ترخيص موثق قبل النسخ، ملف فقط."""
    def _invoke(payload: dict) -> dict:
        approved_by = str(payload.get("approved_by") or "").strip()
        if not approved_by:
            raise ConnectorError(
                "approval_required",
                "استيراد أصل من المكتبة يحتاج اعتمادًا صريحًا يسمّي من "
                "اعتمد (approved_by)؛ لم يُنسخ شيء")
        root = os.path.realpath(library_root or _default_library_root())
        if not os.path.isdir(root):
            raise ConnectorError("library_missing",
                                 f"مجلد مكتبة الملحقات غير موجود: {root}")
        raw = str(payload["asset"]).strip()
        if not raw or "\x00" in raw:
            raise ConnectorError("path_traversal", "مسار أصل فارغ أو غير صالح")
        parts = raw.replace("\\", "/").split("/")
        if ".." in parts:
            raise ConnectorError(
                "path_traversal",
                f"مسار أصل فيه «..» مرفوض صراحة: {raw}")
        candidate = raw if os.path.isabs(raw) else os.path.join(root, raw)
        # realpath يكشف الروابط الرمزية التي تخرج من المكتبة أيضًا
        resolved = os.path.realpath(candidate)
        if os.path.commonpath([resolved, root]) != root or resolved == root:
            raise ConnectorError(
                "path_outside_library",
                f"الأصل خارج مكتبة الملحقات مرفوض: {raw}")
        rel = os.path.relpath(resolved, root).replace(os.sep, "/")
        if rel.split("/")[0] == _LICENSE_DIRNAME or "/" not in rel:
            raise ConnectorError(
                "license_undocumented",
                f"«{rel}» ملف فهرس/دليل لا أصل قابل للاستيراد")
        if not os.path.isfile(resolved):
            raise ConnectorError("asset_missing",
                                 f"أصل غير موجود في المكتبة: {rel}")
        # تحقق الترخيص الموثق قبل أي نسخ — من فهارس المكتبة نفسها
        records, _ = _parse_license_indexes(root)
        rec = records.get(rel)
        if rec is None:
            raise ConnectorError(
                "license_undocumented",
                f"«{rel}» بلا سطر ترخيص موثق في فهارس المكتبة؛ "
                f"الاستيراد مرفوض ولم يُنسخ شيء")
        allowed, reason = _license_verdict(rec["license"])
        if not allowed:
            raise ConnectorError(
                reason,
                f"ترخيص «{rel}» الموثق «{rec['license']}» "
                f"{'محظور صراحة' if reason == 'license_blocked' else 'خارج قائمة السماح'}"
                f"؛ الاستيراد مرفوض ولم يُنسخ شيء")
        project_dir = os.path.realpath(str(payload["project_dir"]))
        if not os.path.isdir(project_dir):
            raise ConnectorError(
                "project_dir_missing",
                f"مجلد المشروع غير موجود: {payload['project_dir']} — "
                f"حدّد مجلد مشروع قائمًا؛ لم يُنشأ ولم يُنسخ شيء")
        if os.path.commonpath([project_dir, root]) == root:
            raise ConnectorError(
                "destination_inside_library",
                "وجهة الاستيراد داخل المكتبة نفسها مرفوضة حتى لا تتلوث "
                "المكتبة أو يُنسخ الأصل فوق مصدره")
        dest = os.path.join(project_dir, os.path.basename(rel))
        src_sha = _sha256_file(resolved)
        already = False
        if os.path.exists(dest):
            if os.path.isfile(dest) and _sha256_file(dest) == src_sha:
                already = True     # نفس المحتوى: لا كتابة فوقه
            else:
                raise ConnectorError(
                    "destination_conflict",
                    f"يوجد ملف مختلف بنفس الاسم في مجلد المشروع: {dest} "
                    f"— لا يُكتب فوقه أبدًا؛ لم يُنسخ شيء")
        if not already:
            h = hashlib.sha256()
            try:
                with open(resolved, "rb") as src, open(dest, "xb") as dst:
                    for chunk in iter(lambda: src.read(1024 * 1024), b""):
                        h.update(chunk)
                        dst.write(chunk)
            except OSError as e:
                if os.path.isfile(dest):
                    os.remove(dest)
                raise ConnectorError("copy_failed",
                                     f"فشل نسخ «{rel}»: {e}")
            if h.hexdigest() != src_sha or _sha256_file(dest) != src_sha:
                os.remove(dest)
                raise ConnectorError(
                    "copy_failed",
                    f"بصمة النسخة لا تطابق المصدر لـ«{rel}»؛ حُذفت النسخة")
        manifest_path = dest + ".library-import.json"
        if not os.path.exists(manifest_path):
            manifest = {
                "asset": rel, "library_root": root,
                "license": rec["license"], "source": rec["source"],
                "url": rec["url"], "index_file": rec["index_file"],
                "sha256": src_sha, "size_bytes": os.path.getsize(dest),
                "approved_by": approved_by,
                "status": "pending_approval", "timeline_inserted": False,
                "note": "ملف مستورد فقط؛ إدراجه في التايملاين يحتاج "
                        "اعتمادًا صريحًا لاحقًا، لا إدراج آلي"}
            with open(manifest_path, "x", encoding="utf-8") as fh:
                json.dump(manifest, fh, ensure_ascii=False, indent=2)
        return {"asset": rel, "imported_path": dest, "sha256": src_sha,
                "size_bytes": os.path.getsize(dest),
                "license": rec["license"], "source": rec["source"],
                "url": rec["url"], "index_file": rec["index_file"],
                "approved_by": approved_by, "status": "pending_approval",
                "timeline_inserted": False, "already_present": already,
                "manifest_path": manifest_path}
    return _invoke


def default_registry() -> ConnectorRegistry:
    """السجل الافتراضي: ffprobe + موصّلا المكتبة الداخلية، كلها مجانية
    محلية فقط، لا مدفوع ولا شبكة ولا اعتماد على أداة خارجية."""
    reg = ConnectorRegistry()
    reg.register(FFPROBE_SPEC, make_ffprobe_invoke())
    reg.register(LIBRARY_SEARCH_SPEC, make_library_search_invoke())
    reg.register(LIBRARY_IMPORT_SPEC, make_library_import_invoke())
    return reg


# اقتراح موصل لاحق (توجيه التحسين الذاتي في Prompt 03) — اقتراح فقط،
# لا تسجيل ولا استدعاء ولا مدفوع بلا إذن صريح يسمّي الكلفة:
# مزرعة رندر سحابية: تخفف بطء الرندر الطويل على جهاز بلا GPU، لكنها
# مدفوعة غالبًا فمحظورة حتى إذن صريح يسمّي كلفتها. (اقتراح مكتبة الأصول
# المحلية نُفّذ أعلاه: library-search-local / library-import-local.)
