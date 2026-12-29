#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
طبقة موصلات تنفيذية — تحسين Prompt03 على البناء القائم
=========================================================
القائم (موصلات.py) بوابة قرار ممتازة: حالة وroles وحظر مدفوع وبديل محلي،
لكن بلا واجهة تنفيذ موحدة (name/auth/input/output/failure) ولا موصل حقيقي
يُنفَّذ عبرها. هذه الطبقة تضيف الواجهة فوقه دون تعديله:

- كل موصل يعرّف: name, auth, input_schema, output_schema, failure_modes.
- execute() لا يرمي للمستدعي أبدًا (عدا KeyboardInterrupt): يرجع نتيجة
  منظمة ok/error + fallback مقترح، ففشل موصل لا يكسر خط المعالجة.
- موصل حقيقي مجاني: فحص وسائط بـffprobe المحلي. ومحول للموصلات المدفوعة
  القائمة يمر عبر بوابة موصلات.py نفسها (محظور بلا إذن صريح لكل استدعاء).
- التبديل: أي تنفيذ يطابق الواجهة يُسجَّل مكان آخر دون تغيير المستدعي.
لا شبكة، لا أسرار، لا استهلاك مدفوع في هذه الوحدة.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import time
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))


def _load_legacy():
    spec = importlib.util.spec_from_file_location(
        "موصلات_قائمة", os.path.join(STUDIO, "موصلات.py"))
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.modules["موصلات_قائمة"] = mod
    spec.loader.exec_module(mod)
    return mod


@dataclass
class ConnectorResult:
    ok: bool
    connector: str
    output: dict = field(default_factory=dict)
    error: str = ""
    failure_mode: str = ""        # من failure_modes المعلنة للموصل
    fallback: str = ""            # البديل المحلي المقترح عند الفشل
    elapsed_s: float = 0.0

    def to_dict(self) -> dict:
        return vars(self)


class Connector:
    """الواجهة الموحدة. التنفيذات ترث وتعرّف الحقول و_run فقط."""
    name: str = ""
    auth: str = "none"            # none | local | explicit_permission_per_call
    input_schema: dict = {}
    output_schema: dict = {}
    failure_modes: tuple = ()
    fallback: str = "تنفيذ محلي داخل الاستوديو"
    timeout_s: float = 60.0

    def describe(self) -> dict:
        return {"name": self.name, "auth": self.auth,
                "input_schema": self.input_schema,
                "output_schema": self.output_schema,
                "failure_modes": list(self.failure_modes),
                "fallback": self.fallback, "timeout_s": self.timeout_s}

    def _validate_input(self, payload) -> str:
        if not isinstance(payload, dict):
            return "المدخل يجب أن يكون كائنًا"
        for key, kind in self.input_schema.items():
            required = not kind.endswith("?")
            kind = kind.rstrip("?")
            if key not in payload:
                if required:
                    return f"مدخل إلزامي ناقص: {key}"
                continue
            ok = {"str": isinstance(payload[key], str),
                  "number": isinstance(payload[key], (int, float))
                            and not isinstance(payload[key], bool),
                  "bool": isinstance(payload[key], bool),
                  "dict": isinstance(payload[key], dict),
                  "list": isinstance(payload[key], list)}.get(kind, True)
            if not ok:
                return f"مدخل {key} نوعه يجب أن يكون {kind}"
        return ""

    def _run(self, payload: dict) -> dict:
        raise NotImplementedError

    def execute(self, payload: dict) -> ConnectorResult:
        """نقطة التنفيذ الوحيدة للمستدعي: فشل منظم، لا استثناء ينتشر."""
        t0 = time.monotonic()
        err = self._validate_input(payload)
        if err:
            return ConnectorResult(False, self.name, error=err,
                                   failure_mode="invalid_input",
                                   fallback=self.fallback,
                                   elapsed_s=round(time.monotonic() - t0, 3))
        try:
            out = self._run(payload)
            if not isinstance(out, dict):
                raise TypeError("مخرج الموصل يجب أن يكون كائنًا")
            return ConnectorResult(True, self.name, output=out,
                                   elapsed_s=round(time.monotonic() - t0, 3))
        except subprocess.TimeoutExpired:
            mode, msg = "timeout", f"تجاوز مهلة {self.timeout_s}ث"
        except FileNotFoundError as e:
            mode, msg = "missing_input", str(e)
        except PermissionError as e:      # بوابة المدفوع القائمة ترمي هذا
            mode, msg = "blocked_no_permission", str(e)
        except Exception as e:            # فشل موصل لا يكسر المستدعي أبدًا
            mode, msg = "connector_error", f"{type(e).__name__}: {e}"
        return ConnectorResult(False, self.name, error=msg, failure_mode=mode,
                               fallback=self.fallback,
                               elapsed_s=round(time.monotonic() - t0, 3))


class LocalProbeConnector(Connector):
    """موصل حقيقي مجاني: فحص ملف وسائط بـffprobe المحلي."""
    name = "local_ffprobe"
    auth = "local"
    input_schema = {"path": "str"}
    output_schema = {"duration_s": "number", "streams": "list"}
    failure_modes = ("invalid_input", "missing_input", "timeout", "connector_error")
    fallback = "قراءة المدة من بيانات المشروع المحفوظة"

    def _run(self, payload):
        path = payload["path"]
        if not os.path.isfile(path):
            raise FileNotFoundError(f"ملف غير موجود: {path}")
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration:stream=codec_type,codec_name,width,height",
             "-of", "json", path],
            capture_output=True, text=True, timeout=self.timeout_s)
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip()[:300] or "ffprobe فشل")
        data = json.loads(r.stdout)
        return {"duration_s": float(data["format"]["duration"]),
                "streams": data.get("streams", [])}


class LegacyPaidConnector(Connector):
    """محول موصل مدفوع قائم (runway/vidiq/...) عبر بوابة موصلات.py نفسها.
    بلا إذن صريح لهذا الاستدعاء يرجع blocked_no_permission + البديل المحلي،
    ولا يُنفَّذ أي اتصال فعلي هنا إطلاقًا — التنفيذ الخارجي بأدوات Muse
    بعد اجتياز البوابة، كما هو مقرر في البناء القائم."""
    auth = "explicit_permission_per_call"
    input_schema = {"role": "str", "explicit_permission": "bool?"}
    output_schema = {"allowed": "bool", "connector": "str"}
    failure_modes = ("invalid_input", "blocked_no_permission", "connector_error")

    def __init__(self, connector_id: str):
        self.connector_id = connector_id
        self.name = f"legacy:{connector_id}"
        legacy = _load_legacy()
        try:
            self.fallback = legacy.get(connector_id).get("local_fallback", self.fallback)
        except Exception:
            pass

    def _run(self, payload):
        legacy = _load_legacy()
        c = legacy.guard(self.connector_id,
                         explicit_permission=bool(payload.get("explicit_permission")))
        return {"allowed": True, "connector": c["id"], "paid": bool(c.get("paid")),
                "note": "اجتاز البوابة فقط؛ التنفيذ الخارجي خارج هذه الطبقة"}


class Registry:
    """سجل تبديل: المستدعي ينادي بالدور، والتنفيذ يُستبدل دون لمسه."""
    def __init__(self):
        self._by_role: dict[str, Connector] = {}

    def register(self, role: str, connector: Connector) -> None:
        if not connector.name:
            raise ValueError("موصل بلا name")
        self._by_role[role] = connector

    def describe_all(self) -> dict:
        return {role: c.describe() for role, c in self._by_role.items()}

    def execute(self, role: str, payload: dict) -> ConnectorResult:
        c = self._by_role.get(role)
        if c is None:
            return ConnectorResult(False, f"role:{role}",
                                   error=f"لا موصل مسجل للدور {role}",
                                   failure_mode="no_connector",
                                   fallback="تنفيذ محلي داخل الاستوديو")
        return c.execute(payload)


def default_registry() -> Registry:
    reg = Registry()
    reg.register("probe", LocalProbeConnector())
    reg.register("video_generation", LegacyPaidConnector("runway"))
    reg.register("transcription", LegacyPaidConnector("descript"))
    return reg
