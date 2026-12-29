#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prompt 12 — اعتماد جماعي: الجاهز فقط كدفعة واحدة، بتأكيد واحد.

السياسة المعلنة صراحة (لا صامتة أبدًا):
- العرض (present) يعرض العناصر الجاهزة فقط (ready is True حرفيًا) كدفعة
  واحدة؛ غير الجاهز مستبعد دائمًا ويُذكر معرّفه في excluded_not_ready_ids
  ولا يدخل الدفعة بأي شكل.
- تأكيد واحد (confirm=True) يعتمد الدفعة الجاهزة كلها دفعة واحدة.
- محاولة فرض عنصر غير جاهز (أو معرّف مجهول) عبر requested_ids تُرفض
  كاملة برسالة صريحة تسمّي المعرّفات المرفوضة؛ لا اعتماد جزئي ولا
  إدخال صامت، ولا يُعتمد أي عنصر في تلك المحاولة.
- بلا تأكيد صريح أو بلا معتمِد مسمّى أو بدفعة جاهزة فارغة: رفض منظم.
- الاعتماد هنا لا يعني نشرًا ولا حذفًا ولا تطبيقًا آليًا؛ هو قرار اعتماد
  مسجل فقط، والتنفيذ اللاحق يبقى خطوة منفصلة بإذنها.

سجل التدقيق: كل اعتماد وكل رفض يُلحق سطر JSONL على القرص فيه ماذا
(what: المعرّفات المعتمدة/المرفوضة والدفعة) ومتى (when: ISO بتوقيت
الرياض) ومن (who: المعتمِد) — محفوظ على القرص لا في الذاكرة فقط.

واجهة الهاتف (Prompt 12 مكتملًا): صفحة HTML عربية RTL متجاوبة تعرض
الجاهز فقط كدفعة واحدة وزر تأكيد واحدًا، خلف مصادقة معتمِد محلية:
الرمز المتوقع يُقرأ وقت الاعتماد من متغير البيئة
STORY_NOX_APPROVER_TOKEN أو من ملف خارج مجلد المشروع يشير إليه
STORY_NOX_APPROVER_TOKEN_FILE (أو token_file صريح) — لا سر مكتوب في
الكود أبدًا، والمقارنة ثابتة الزمن (hmac.compare_digest)، وفشل
المصادقة أو غياب إعدادها = رفض كامل بصفر اعتماد (fail-closed).
الرمز لا يُكتب في الصفحة ولا في سجل التدقيق ولا في أي رد.
الاعتماد مسجل فقط؛ لا نشر ولا تنفيذ تلقائي أبدًا من هذه الواجهة.
بوابة الهاتف (phone_gate / require_auth=True) تفرض المصادقة دائمًا؛
البوابة القديمة بلا require_auth تبقى كما هي لتوافق برنامج.py القائم.

جلسات اعتماد قصيرة العمر (اختيارية، بند 12): بعد رمز معتمِد صحيح
واسم معتمِد في POST /phone-approval/login تُنشأ جلسة في الذاكرة فقط
(ApprovalSessionStore) بعمر معلن (افتراضيًا 600 ثانية، حد أقصى 1800)
وتُسلَّم كوكي HttpOnly SameSite=Strict مقيدة المسار بـ/phone-approval
(وSecure عند TLS). الخادم يحفظ بصمة SHA-256 للجلسة فقط، فلا سر جلسة
في الكود ولا التدقيق ولا الردود عدا ترويسة Set-Cookie نفسها. الجلسة
مرتبطة باسم المعتمِد الذي سجّل الدخول، وتنتهي تلقائيًا، وتُبطل فورًا
بـPOST /phone-approval/logout، وتسقط كلها عند إعادة تشغيل الخادم
(fail-closed). الاعتماد بالجلسة يمر بالبوابة والتدقيق نفسيهما
(auth_method=session) ومسجل فقط بلا نشر. إعداد المشغّل للعمر عبر
STORY_NOX_APPROVAL_SESSION_TTL_SECONDS (60–1800) أو وسيط صريح؛ قيمة
فاسدة/خارج الحد رفض صريح لا افتراضي صامت.

الملء التلقائي من خط الإنتاج (build_pipeline_item/write_pipeline_item):
التصدير/التشغيل القانوني يكتب عنصر مشروعه في ملف العناصر نفسه بعد
بوابات ما بعد التصدير، فلا يكتبه المشغّل يدويًا. الجاهز فقط:
ready=True حصرًا عند نهائي موجود على القرص وok=True صراحة و
sign_off_blocked=False صراحة وبلا delivery_blocked وproof ناجح إن
حضر؛ أي مجهول/ناقص = غير جاهز بأسباب مسماة (fail-closed)، فيحل
العنصر الجديد محل عنصر المشروع التلقائي السابق دائمًا حتى لا يبقى
جاهز قديم بعد تصدير محجوب. عناصر المشغّل/المشاريع الأخرى تُحفظ
كما هي، وملف قائم فاسد لا يُستبدل صامتًا (خطأ صريح والقراءة تبقى
503 fail-closed). الكتابة ذرّية، والاعتماد بعدها مسجل فقط بلا نشر.
"""
from __future__ import annotations

import hashlib
import hmac
import html as _html
import json
import os
import secrets
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from http.cookies import SimpleCookie
from urllib.parse import parse_qs

RIYADH = timezone(timedelta(hours=3), name="Asia/Riyadh")

TOKEN_ENV = "STORY_NOX_APPROVER_TOKEN"
TOKEN_FILE_ENV = "STORY_NOX_APPROVER_TOKEN_FILE"
_MIN_TOKEN_LEN = 16
_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))


def _now_iso() -> str:
    return datetime.now(RIYADH).isoformat(timespec="seconds")


def _split(items):
    """يفصل الجاهز (ready is True حرفيًا) عن غيره؛ يرفض معرّفات مكررة/ناقصة."""
    if not isinstance(items, list):
        raise ValueError("items يجب أن تكون قائمة")
    seen, ready, not_ready = set(), [], []
    for it in items:
        if not isinstance(it, dict) or not str(it.get("id") or "").strip():
            raise ValueError("كل عنصر يحتاج id غير فارغ")
        iid = str(it["id"])
        if iid in seen:
            raise ValueError(f"معرّف مكرر: {iid}")
        seen.add(iid)
        (ready if it.get("ready") is True else not_ready).append(it)
    return ready, not_ready


def _batch_id(ready_ids) -> str:
    return hashlib.sha256(
        json.dumps(sorted(ready_ids), ensure_ascii=False).encode()
    ).hexdigest()[:16]


def _expected_token(token_file=None):
    """الرمز المتوقع من البيئة أو ملف خارج المشروع؛ None = غير مُعدّ.

    لا يُقرأ أي سر من الكود، وملف داخل مجلد المشروع مرفوض كمصدر
    (حتى لا يُحفظ السر مع المشروع)، والرمز القصير جدًا غير مُعدّ.
    """
    env_token = os.environ.get(TOKEN_ENV, "")
    if env_token.strip():
        token = env_token.strip()
        return token if len(token) >= _MIN_TOKEN_LEN else None
    path = token_file or os.environ.get(TOKEN_FILE_ENV, "")
    if not str(path or "").strip():
        return None
    real = os.path.realpath(os.path.expanduser(str(path).strip()))
    if real == _PROJECT_DIR or real.startswith(_PROJECT_DIR + os.sep):
        return None
    try:
        with open(real, encoding="utf-8") as f:
            token = f.read().strip()
    except OSError:
        return None
    return token if len(token) >= _MIN_TOKEN_LEN else None


def _token_ok(provided, token_file=None) -> str:
    """'ok' | 'unconfigured' | 'mismatch' — مقارنة ثابتة الزمن."""
    expected = _expected_token(token_file)
    if expected is None:
        return "unconfigured"
    given = str(provided or "")
    if not given:
        return "mismatch"
    return ("ok" if hmac.compare_digest(given.encode("utf-8"),
                                         expected.encode("utf-8"))
            else "mismatch")


# ==================================================== جلسات اعتماد قصيرة
SESSION_COOKIE_NAME = "story_nox_approval_session"
SESSION_TTL_ENV = "STORY_NOX_APPROVAL_SESSION_TTL_SECONDS"
SESSION_TTL_DEFAULT = 600          # 10 دقائق معلنة في صفحة الدخول
SESSION_TTL_MIN_OPERATOR = 60      # حد إعداد المشغّل (env/CLI)
SESSION_TTL_MAX = 1800             # 30 دقيقة سقفًا صلبًا لأي مصدر
_SESSION_MAX_ACTIVE = 32           # سقف جلسات حية؛ الأقدم يُبطل عند تجاوزه


def session_ttl_from_env():
    """عمر الجلسة من env المشغّل؛ غيابه = الافتراضي، فساده = رفض صريح."""
    raw = os.environ.get(SESSION_TTL_ENV, "").strip()
    if not raw:
        return SESSION_TTL_DEFAULT
    try:
        ttl = int(raw)
    except ValueError:
        raise ValueError(
            f"{SESSION_TTL_ENV} يجب أن يكون عدد ثوانٍ صحيحًا "
            f"({SESSION_TTL_MIN_OPERATOR}–{SESSION_TTL_MAX})؛ "
            "رفض صريح بلا افتراضي صامت") from None
    if not SESSION_TTL_MIN_OPERATOR <= ttl <= SESSION_TTL_MAX:
        raise ValueError(
            f"{SESSION_TTL_ENV}={ttl} خارج الحد المسموح "
            f"({SESSION_TTL_MIN_OPERATOR}–{SESSION_TTL_MAX} ثانية)؛ "
            "رفض صريح بلا تقليم صامت")
    return ttl


def _session_digest(raw: str) -> str:
    return hashlib.sha256(str(raw).encode("utf-8")).hexdigest()


class ApprovalSessionStore:
    """جلسات اعتماد في الذاكرة فقط: بصمة SHA-256 لا الخام أبدًا.

    ttl_seconds برمجيًا 1–1800 (الحد الأدنى الصغير للاختبار/التضمين؛
    إعداد المشغّل عبر env/CLI محروس بـ60–1800 في session_ttl_from_env
    وبرنامج.py). الانتهاء بساعة monotonic فلا يمدّده تغيير ساعة
    النظام، والانتهاء المعلن للمستخدم ISO بتوقيت الرياض. إعادة
    تشغيل الخادم تسقط كل الجلسات (fail-closed). clock قابلة للحقن
    للاختبار الحتمي للانتهاء.
    """

    def __init__(self, ttl_seconds: int = SESSION_TTL_DEFAULT, *,
                 clock=time.monotonic):
        if isinstance(ttl_seconds, bool) \
                or not isinstance(ttl_seconds, int) \
                or not 1 <= ttl_seconds <= SESSION_TTL_MAX:
            raise ValueError(
                f"عمر جلسة الاعتماد يجب أن يكون 1–{SESSION_TTL_MAX} "
                f"ثانية (المُعطى: {ttl_seconds!r})؛ رفض صريح")
        self.ttl_seconds = ttl_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._sessions = {}        # digest -> {approver, expires_mono,
        #                                       expires_at (ISO رياض)}

    def _purge_locked(self, now):
        dead = [d for d, s in self._sessions.items()
                if s["expires_mono"] <= now]
        for d in dead:
            del self._sessions[d]
        return dead

    def create(self, approver: str) -> dict:
        """ينشئ جلسة لمعتمِد مسمّى؛ الخام يُعاد مرة واحدة للكوكي فقط."""
        who = str(approver or "").strip()
        if not who:
            raise ValueError("جلسة الاعتماد تحتاج معتمِدًا مسمّى")
        raw = secrets.token_urlsafe(32)     # 256 بت عشوائية
        now = self._clock()
        expires_at = (datetime.now(RIYADH)
                      + timedelta(seconds=self.ttl_seconds)
                      ).isoformat(timespec="seconds")
        with self._lock:
            self._purge_locked(now)
            while len(self._sessions) >= _SESSION_MAX_ACTIVE:
                oldest = min(self._sessions,
                             key=lambda d: self._sessions[d]
                             ["expires_mono"])
                del self._sessions[oldest]   # إبطال الأقدم عند السقف
            self._sessions[_session_digest(raw)] = {
                "approver": who,
                "expires_mono": now + self.ttl_seconds,
                "expires_at": expires_at}
        return {"raw": raw, "approver": who,
                "expires_at": expires_at,
                "ttl_seconds": self.ttl_seconds}

    def validate(self, raw):
        """('ok', info) | ('expired', None) | ('invalid', None).

        المنتهية لا تعود صالحة أبدًا وتبقى شاهدًا حتى التنقية عند
        إنشاء/عدّ لاحق، حتى يبقى تمييز «منتهية» عن «غير صالحة» ثابتًا
        عبر تحققات متتالية في الطلب نفسه. المعلومات المعادة بلا أي
        سر (الاسم والانتهاء المعلن فقط).
        """
        if not str(raw or ""):
            return "invalid", None
        digest = _session_digest(raw)
        now = self._clock()
        with self._lock:
            sess = self._sessions.get(digest)
            if sess is None:
                return "invalid", None
            if sess["expires_mono"] <= now:
                return "expired", None
            return "ok", {"approver": sess["approver"],
                          "expires_at": sess["expires_at"],
                          "ttl_seconds": self.ttl_seconds}

    def revoke(self, raw) -> bool:
        """إبطال فوري (خروج)؛ True إن كانت جلسة حية فعلًا."""
        if not str(raw or ""):
            return False
        with self._lock:
            return self._sessions.pop(_session_digest(raw),
                                      None) is not None

    def active_count(self) -> int:
        with self._lock:
            self._purge_locked(self._clock())
            return len(self._sessions)


def session_cookie_header(raw: str, ttl_seconds: int, *,
                          secure: bool = False) -> str:
    """Set-Cookie: HttpOnly SameSite=Strict مقيدة المسار، Secure عند TLS."""
    parts = [f"{SESSION_COOKIE_NAME}={raw}",
             "Path=/phone-approval",
             f"Max-Age={int(ttl_seconds)}",
             "HttpOnly", "SameSite=Strict"]
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def clear_session_cookie_header(*, secure: bool = False) -> str:
    parts = [f"{SESSION_COOKIE_NAME}=", "Path=/phone-approval",
             "Max-Age=0", "HttpOnly", "SameSite=Strict"]
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def session_raw_from_cookie_header(cookie_header):
    """خام الجلسة من ترويسة Cookie أو None؛ فاسدة = None (fail-closed)."""
    if not str(cookie_header or "").strip():
        return None
    jar = SimpleCookie()
    try:
        jar.load(str(cookie_header))
    except Exception:
        return None
    morsel = jar.get(SESSION_COOKIE_NAME)
    value = morsel.value if morsel is not None else ""
    return value or None


class BatchApprovalGate:
    """بوابة اعتماد جماعي بسجل تدقيق JSONL على القرص.

    require_auth=True (واجهة الهاتف) يفرض رمز المعتمِد في كل اعتماد؛
    الافتراضي False يبقي سلوك برنامج.py القائم دون تغيير.
    """

    def __init__(self, audit_path: str, *, require_auth: bool = False,
                 token_file=None):
        if not str(audit_path or "").strip():
            raise ValueError("audit_path إلزامي: سجل التدقيق على القرص")
        self.audit_path = audit_path
        self.require_auth = require_auth is True
        self.token_file = token_file

    # ------------------------------------------------------------- عرض
    def present(self, items) -> dict:
        """يعرض الجاهز فقط كدفعة واحدة؛ غير الجاهز مستبعد ومذكور بمعرّفه."""
        ready, not_ready = _split(items)
        ready_ids = [str(it["id"]) for it in ready]
        return {"batch_id": _batch_id(ready_ids),
                "ready_items": ready,
                "ready_ids": ready_ids,
                "ready_count": len(ready),
                "excluded_not_ready_ids": [str(it["id"]) for it in not_ready],
                "policy": ("الدفعة تضم الجاهز فقط؛ غير الجاهز مستبعد دائمًا "
                           "وفرضه مرفوض كاملًا برسالة صريحة")}

    # ------------------------------------------------------------- تدقيق
    def _audit(self, event: str, what: dict, who: str) -> dict:
        entry = {"event": event, "what": what,
                 "when": _now_iso(), "who": who}
        parent = os.path.dirname(os.path.abspath(self.audit_path))
        os.makedirs(parent, exist_ok=True)
        with open(self.audit_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def read_audit(self) -> list:
        if not os.path.isfile(self.audit_path):
            return []
        out = []
        with open(self.audit_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    # ------------------------------------------------------------- اعتماد
    def approve(self, items, *, approver: str, confirm: bool = False,
                requested_ids=None, approver_token=None,
                _session_approver=None, _auth_failure=None) -> dict:
        """تأكيد واحد يعتمد الدفعة الجاهزة كلها؛ فرض غير جاهز يُرفض كاملًا.

        عند require_auth: المصادقة أولًا، وفشلها/غياب إعدادها رفض
        كامل بصفر اعتماد قبل أي فحص آخر؛ الرمز لا يدخل التدقيق أبدًا.
        _session_approver داخلي حصرًا لمعالج الهاتف بعد تحققه من جلسة
        حية في ApprovalSessionStore (لا يُمرَّر من جسم طلب أبدًا) ويجب
        أن يطابق المعتمِد المسمّى؛ _auth_failure=(code, message) داخلي
        لتسجيل رفض جلسة منتهية/غير صالحة في التدقيق نفسه بصفر اعتماد.
        """
        who = str(approver or "").strip()
        ready, not_ready = _split(items)
        ready_ids = [str(it["id"]) for it in ready]
        not_ready_ids = [str(it["id"]) for it in not_ready]
        batch = _batch_id(ready_ids)
        auth_method = ("session" if _session_approver
                       else "token" if self.require_auth else "legacy")

        def refuse(code, message, extra=None):
            what = {"batch_id": batch, "ready_ids": ready_ids,
                    "excluded_not_ready_ids": not_ready_ids,
                    "auth_method": auth_method,
                    "code": code, **(extra or {})}
            entry = self._audit("batch_refused", what, who or "(بلا معتمِد)")
            return {"ok": False, "approved_ids": [],
                    "excluded_not_ready_ids": not_ready_ids,
                    "error": {"code": code, "message": message},
                    "audit": entry}

        if self.require_auth:
            if _auth_failure is not None:
                code, message = _auth_failure
                return refuse(code, message)
            if _session_approver:
                if str(_session_approver).strip() != who or not who:
                    return refuse(
                        "session_approver_mismatch",
                        "جلسة الاعتماد مرتبطة بمعتمِد آخر؛ لا اعتماد "
                        "إطلاقًا (صفر عنصر) — سجّل الدخول باسمك أو "
                        "أدخل رمز المعتمِد")
            else:
                auth = _token_ok(approver_token, self.token_file)
                if auth != "ok":
                    return refuse(
                        "auth_unconfigured" if auth == "unconfigured"
                        else "auth_failed",
                        "فشل مصادقة المعتمِد: لا اعتماد إطلاقًا (صفر عنصر)؛ "
                        + ("رمز المعتمِد غير مُعدّ في البيئة/ملف خارج "
                           "المشروع" if auth == "unconfigured"
                           else "الرمز المُدخل غير صحيح أو مفقود"))
        if not who:
            return refuse("approver_required",
                          "الاعتماد يحتاج معتمِدًا مسمّى (من)؛ رُفض كاملًا")
        if requested_ids is not None:
            requested = [str(r) for r in requested_ids]
            forced = [r for r in requested if r not in ready_ids]
            if forced:
                return refuse(
                    "not_ready_forced",
                    "رفض صريح: لا يُعتمد غير الجاهز ولا المجهول أبدًا، "
                    f"والمعرّفات المرفوضة: {forced}؛ لم يُعتمد أي عنصر "
                    "في هذه المحاولة (لا اعتماد جزئي ولا إدخال صامت)",
                    {"forced_ids": forced})
        if confirm is not True:
            return refuse("confirm_required",
                          "الاعتماد يحتاج تأكيدًا واحدًا صريحًا "
                          "(confirm=True) للدفعة كلها؛ رُفض كاملًا")
        if not ready_ids:
            return refuse("no_ready_items",
                          "لا عناصر جاهزة في الدفعة؛ غير الجاهز مستبعد "
                          "دائمًا فلا شيء يُعتمد")
        what = {"batch_id": batch, "approved_ids": ready_ids,
                "excluded_not_ready_ids": not_ready_ids,
                "auth_method": auth_method,
                "note": "اعتماد مسجل فقط؛ لا نشر ولا حذف ولا تطبيق آلي"}
        entry = self._audit("batch_approved", what, who)
        return {"ok": True, "batch_id": batch,
                "approved_ids": ready_ids,
                "approved_count": len(ready_ids),
                "excluded_not_ready_ids": not_ready_ids,
                "audit": entry}


# ================================================= الملء التلقائي من الخط
PIPELINE_SOURCE = "pipeline_auto"


def build_pipeline_item(*, project_key: str, title: str, final_name: str,
                        final_exists: bool, ok, sign_off_blocked,
                        delivery_blocked=None, proof_verdict=None,
                        fingerprint: str = "") -> dict:
    """عنصر اعتماد واحد من نتيجة خط الإنتاج؛ الجاهز فقط بشروط صريحة.

    ready=True حصرًا إذا: النهائي موجود على القرص، وok is True، و
    sign_off_blocked is False (المجهول None ليس جاهزًا)، ولا
    delivery_blocked، وproof_verdict إما غائب أو "pass". غير ذلك
    ready=False مع blocked_reasons مسماة، فيُستبعد من الدفعة دائمًا
    ولا يُعتمد أبدًا. المعرّف يربط المشروع ببصمة الناتج الحالي حتى
    لا يغطي اعتماد قديم ناتجًا جديدًا.
    """
    reasons = []
    if final_exists is not True:
        reasons.append("لا ناتج نهائي على القرص")
    if ok is not True:
        reasons.append("نتيجة الخط/التصدير ليست ok=True صراحة")
    if sign_off_blocked is not False:
        reasons.append("الاعتماد الكامل محجوب أو غير مؤكد "
                       "(sign_off_blocked ليس False صراحة)")
    blocked = [str(x) for x in (delivery_blocked or []) if str(x).strip()]
    if blocked:
        reasons.append(f"تسليم محجوب: {'؛ '.join(blocked)}")
    if proof_verdict is not None and proof_verdict != "pass":
        reasons.append(f"proof ليس pass ({proof_verdict})")
    ready = not reasons
    digest = hashlib.sha256(
        json.dumps([str(project_key), str(final_name),
                    str(fingerprint)], ensure_ascii=False).encode()
    ).hexdigest()[:12]
    meta = (f"الناتج {final_name} — "
            + ("جاهز لاعتماد مسجل فقط؛ لا نشر تلقائي أبدًا"
               if ready else "غير جاهز ومستبعد من الدفعة دائمًا"))
    return {"id": f"pipeline-{digest}",
            "title": str(title or final_name),
            "meta": meta,
            "ready": ready,
            "source": PIPELINE_SOURCE,
            "project": str(project_key),
            "final": str(final_name),
            "fingerprint": str(fingerprint),
            "generated_at": _now_iso(),
            "blocked_reasons": reasons,
            "publish": False,
            "note": "اعتماد مسجل فقط؛ لا نشر ولا حذف ولا تطبيق آلي"}


def _merge_pipeline_item(existing, item) -> list:
    """يستبدل عنصر المشروع التلقائي السابق فقط ويحفظ الباقي كما هو."""
    kept = [it for it in existing
            if not (isinstance(it, dict)
                    and it.get("source") == PIPELINE_SOURCE
                    and it.get("project") == item["project"])
            and not (isinstance(it, dict)
                     and str(it.get("id")) == item["id"])]
    return kept + [item]


def write_pipeline_item(item, paths) -> dict:
    """يكتب العنصر ذرّيًا في كل ملف عناصر مستهدف (دمج لا مسح شامل).

    ملف غائب يُنشأ؛ ملف قائم فاسد/غير قائمة/عناصره فاسدة لا يُستبدل
    صامتًا: خطأ صريح لذلك المسار وتبقى قراءته fail-closed. أي فشل
    في أي مستهدف يجعل written=False حتى يحجب المستدعي الاعتماد
    الكامل بدل بقاء جاهز قديم في مصدر تقرأه واجهة الهاتف.
    """
    _split([item])                      # العنصر نفسه صالح بنيويًا أولًا
    results, seen = [], set()
    for raw in paths or []:
        path = os.path.abspath(os.path.expanduser(str(raw)))
        if path in seen:
            continue
        seen.add(path)
        entry = {"path": path, "written": False}
        try:
            existing = []
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                existing = data.get("items") if isinstance(data, dict) \
                    else data
                if not isinstance(existing, list):
                    raise ValueError("المتوقع قائمة عناصر أو "
                                     '{"items": [...]}')
                _split(existing)        # فاسد قائم: لا استبدال صامت
            merged = _merge_pipeline_item(existing, item)
            ready, not_ready = _split(merged)
            parent = os.path.dirname(path) or "."
            os.makedirs(parent, exist_ok=True)
            fd, tmp = _mkstemp_same_dir(parent)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump({"items": merged}, f,
                              ensure_ascii=False, indent=1)
                    f.write("\n")
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, path)
            except BaseException:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
            entry.update({"written": True,
                          "ready_ids": [str(it["id"]) for it in ready],
                          "not_ready_ids": [str(it["id"])
                                            for it in not_ready]})
        except Exception as e:          # صريح في التقرير، لا صمت
            entry["error"] = (f"تعذرت كتابة عناصر الاعتماد في "
                              f"{os.path.basename(path)}: {e} — "
                              "لا اعتماد من مصدر قديم/فاسد "
                              "(fail-closed)")
        results.append(entry)
    return {"written": bool(results)
            and all(r["written"] for r in results),
            "item_id": item["id"], "ready": item["ready"] is True,
            "blocked_reasons": list(item.get("blocked_reasons") or []),
            "paths": results, "publish": False,
            "note": "عناصر مكتوبة تلقائيًا من خط الإنتاج؛ الاعتماد "
                    "مسجل فقط ولا نشر أبدًا"}


def _mkstemp_same_dir(parent):
    return tempfile.mkstemp(dir=parent, prefix=".عناصر-اعتماد-",
                            suffix=".tmp")


# ============================================================ واجهة الهاتف
def phone_gate(audit_path: str, *, token_file=None) -> BatchApprovalGate:
    """بوابة الهاتف: مصادقة المعتمِد مفروضة دائمًا (fail-closed)."""
    return BatchApprovalGate(audit_path, require_auth=True,
                             token_file=token_file)


_PHONE_CSS = (
    "*{box-sizing:border-box}body{margin:0;font-family:system-ui,"
    "'Segoe UI',Tahoma,sans-serif;background:#111;color:#f5f5f5;"
    "line-height:1.7}main{max-width:560px;margin:0 auto;padding:16px}"
    "h1{font-size:1.35rem;margin:8px 0}.card{background:#1c1c1c;"
    "border:1px solid #333;border-radius:14px;padding:14px;margin:10px 0}"
    ".meta{color:#bbb;font-size:.9rem}label{display:block;margin:14px 0 6px}"
    "input{width:100%;min-height:52px;font-size:1.05rem;padding:10px;"
    "border-radius:10px;border:1px solid #444;background:#0b0b0b;color:#fff}"
    "button{width:100%;min-height:60px;margin-top:18px;font-size:1.15rem;"
    "font-weight:700;border:0;border-radius:12px;background:#c62828;"
    "color:#fff;touch-action:manipulation}button:disabled{background:#444;"
    "color:#999}.ok{color:#7bd88a}.err{color:#ff8a80}"
    "@media (max-width:480px){main{padding:12px}h1{font-size:1.2rem}}"
)


def _ttl_label(ttl_seconds: int) -> str:
    ttl = int(ttl_seconds)
    return f"{ttl // 60} دقائق" if ttl % 60 == 0 else f"{ttl} ثانية"


def render_phone_html(items, *, message: str = "", ok=None,
                      session=None,
                      session_ttl_seconds: int = SESSION_TTL_DEFAULT
                      ) -> str:
    """صفحة هاتف عربية RTL متجاوبة: الجاهز فقط كدفعة، تأكيد واحد.

    غير الجاهز لا يظهر بمعرّفه ولا عنوانه إطلاقًا (عدد المستبعد فقط)،
    وكل نص عنصر مُهرَّب HTML، ولا رمز ولا سر في الصفحة أبدًا.
    session={approver, expires_at} من جلسة حية متحقق منها خادميًا:
    تعرض الانتهاء المعلن وتستغني عن حقل الرمز مع زر خروج يُبطلها؛
    بلا جلسة يبقى النموذج القائم (اسم + رمز + تأكيد واحد) ورابط
    دخول بجلسة قصيرة العمر.
    """
    ready, not_ready = _split(items)
    view = {"batch_id": _batch_id([str(it["id"]) for it in ready]),
            "ready_items": ready, "ready_count": len(ready),
            "excluded_not_ready_ids": [str(it["id"]) for it in not_ready]}
    cards = []
    for it in view["ready_items"]:
        title = _html.escape(str(it.get("title") or it["id"]))
        meta = _html.escape(str(it.get("meta") or ""))
        cards.append(
            f'<section class="card"><strong>{title}</strong>'
            + (f'<div class="meta">{meta}</div>' if meta else "")
            + "</section>")
    excluded = len(view["excluded_not_ready_ids"])
    note = (f'<p class="meta">مستبعد {excluded} عنصر غير جاهز — '
            "لا يدخل الدفعة ولا يُعتمد أبدًا.</p>" if excluded else "")
    banner = ""
    if message:
        cls = "ok" if ok else "err"
        banner = f'<p class="{cls}" role="status">{_html.escape(message)}</p>'
    disabled = "" if view["ready_count"] else " disabled"
    empty = ('<p class="err">لا عناصر جاهزة — لا شيء يُعتمد.</p>'
             if not view["ready_count"] else "")
    if session:
        who = _html.escape(str(session.get("approver") or ""), quote=True)
        expires = _html.escape(str(session.get("expires_at") or ""))
        auth_form = (
            f'<p class="ok" role="status">جلسة معتمِد نشطة باسم {who} '
            f"حتى {expires} بتوقيت الرياض — اعتماد بلا إعادة إدخال "
            "الرمز حتى انتهائها، وتسقط عند إعادة تشغيل الخادم.</p>"
            '<form method="post" action="/phone-approval">'
            '<label for="approver">اسم المعتمِد</label>'
            f'<input id="approver" name="approver" value="{who}" '
            'autocomplete="name" required>'
            '<input type="hidden" name="confirm" value="1">'
            f'<button type="submit"{disabled}>'
            "تأكيد واحد: اعتماد الدفعة الجاهزة كلها</button></form>"
            '<form method="post" action="/phone-approval/logout">'
            '<button type="submit">خروج وإبطال الجلسة فورًا</button>'
            "</form>")
    else:
        auth_form = (
            '<form method="post" action="/phone-approval">'
            '<label for="approver">اسم المعتمِد</label>'
            '<input id="approver" name="approver" autocomplete="name" '
            'required>'
            '<label for="token">رمز المعتمِد</label>'
            '<input id="token" name="token" type="password" '
            'autocomplete="current-password" required>'
            '<input type="hidden" name="confirm" value="1">'
            f'<button type="submit"{disabled}>'
            "تأكيد واحد: اعتماد الدفعة الجاهزة كلها</button></form>"
            '<p class="meta"><a href="/phone-approval/login">'
            f"دخول بجلسة اعتماد قصيرة ({_ttl_label(session_ttl_seconds)})"
            "</a> بدل إدخال الرمز في كل اعتماد.</p>")
    return (
        '<!DOCTYPE html><html lang="ar" dir="rtl"><head>'
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>اعتماد جماعي — Story Nox</title>"
        f"<style>{_PHONE_CSS}</style></head><body><main>"
        "<h1>اعتماد الدفعة الجاهزة</h1>"
        f'<p class="meta">الدفعة {view["batch_id"]} — '
        f'{view["ready_count"]} عنصر جاهز فقط. الاعتماد مسجل فقط؛ '
        "لا نشر تلقائي أبدًا.</p>"
        + banner + "".join(cards) + note + empty + auth_form
        + "</main></body></html>")


def render_phone_login_html(*, message: str = "", ok=None,
                            session_ttl_seconds: int = SESSION_TTL_DEFAULT,
                            secure_transport: bool = False) -> str:
    """صفحة دخول الجلسة: اسم + رمز صحيح = كوكي قصيرة العمر معلنة.

    بلا عناصر ولا اعتماد هنا؛ الاعتماد يبقى في صفحة الدفعة بتأكيد
    واحد. secure_transport=False تعلن صراحة أن النقل غير مشفر
    (loopback فقط افتراضيًا) وأن TLS اختياري بشهادة المشغّل.
    """
    banner = ""
    if message:
        cls = "ok" if ok else "err"
        banner = f'<p class="{cls}" role="status">{_html.escape(message)}</p>'
    transport = ("النقل مشفر TLS بشهادة زودها المشغّل."
                 if secure_transport else
                 "تنبيه: النقل غير مشفر حاليًا (الخادم على loopback "
                 "فقط افتراضيًا)؛ فعّل TLS بشهادة/مفتاح المشغّل قبل أي "
                 "وصول من خارج الجهاز.")
    return (
        '<!DOCTYPE html><html lang="ar" dir="rtl"><head>'
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>دخول جلسة اعتماد — Story Nox</title>"
        f"<style>{_PHONE_CSS}</style></head><body><main>"
        "<h1>دخول جلسة اعتماد قصيرة</h1>"
        f'<p class="meta">جلسة {_ttl_label(session_ttl_seconds)} بعد '
        "رمز المعتمِد الصحيح، بكوكي HttpOnly SameSite=Strict، تنتهي "
        "تلقائيًا وتُبطل بالخروج وتسقط عند إعادة تشغيل الخادم. "
        f"{transport} الاعتماد مسجل فقط؛ لا نشر تلقائي أبدًا.</p>"
        + banner
        + '<form method="post" action="/phone-approval/login">'
        '<label for="approver">اسم المعتمِد</label>'
        '<input id="approver" name="approver" autocomplete="name" required>'
        '<label for="token">رمز المعتمِد</label>'
        '<input id="token" name="token" type="password" '
        'autocomplete="current-password" required>'
        '<button type="submit">دخول بجلسة قصيرة</button></form>'
        '<p class="meta"><a href="/phone-approval">عودة لصفحة '
        "الاعتماد</a></p>"
        "</main></body></html>")


def handle_phone_approval(gate: BatchApprovalGate, items, form: dict,
                          *, session_store=None, session_raw=None):
    """معالج POST نقي قابل للاختبار: (status, result_dict).

    form: approver / token / confirm ("1" فقط) / requested_ids اختيارية
    (قائمة أو نص مفصول بفواصل). المصادقة: رمز مُدخل صحيح، أو — عند
    غياب الرمز — جلسة حية من session_store بخام الكوكي session_raw
    مرتبطة باسم المعتمِد نفسه. جلسة منتهية/غير صالحة/لاسم آخر =
    رفض 401/400 كامل بصفر اعتماد مسجل في التدقيق. أي فرض غير
    جاهز/مجهول أو فشل مصادقة = رفض كامل عبر البوابة نفسها.
    """
    if not isinstance(gate, BatchApprovalGate) or not gate.require_auth:
        raise ValueError("واجهة الهاتف تتطلب بوابة require_auth=True")
    form = form or {}
    raw_req = form.get("requested_ids")
    if isinstance(raw_req, str):
        requested = [r.strip() for r in raw_req.split(",") if r.strip()]
        requested = requested or None
    elif raw_req:
        requested = [str(r) for r in raw_req]
    else:
        requested = None
    approver = str(form.get("approver") or "")
    token = form.get("token")
    session_approver = None
    auth_failure = None
    if not str(token or "") and session_store is not None and session_raw:
        state, info = session_store.validate(session_raw)
        if state == "ok":
            session_approver = info["approver"]
            approver = approver or session_approver
        elif state == "expired":
            auth_failure = (
                "session_expired",
                "انتهت جلسة الاعتماد القصيرة؛ لا اعتماد إطلاقًا "
                "(صفر عنصر) — سجّل الدخول من جديد أو أدخل رمز "
                "المعتمِد")
        else:
            auth_failure = (
                "session_invalid",
                "جلسة الاعتماد غير صالحة أو مُبطلة؛ لا اعتماد "
                "إطلاقًا (صفر عنصر) — سجّل الدخول من جديد أو أدخل "
                "رمز المعتمِد")
    result = gate.approve(
        items, approver=approver,
        confirm=(form.get("confirm") == "1" or form.get("confirm") is True),
        requested_ids=requested,
        approver_token=token,
        _session_approver=session_approver,
        _auth_failure=auth_failure)
    if result["ok"]:
        return 200, result
    code = result["error"]["code"]
    return (401 if code in ("auth_failed", "auth_unconfigured",
                            "session_expired", "session_invalid",
                            "session_approver_mismatch")
            else 400), result


def handle_phone_login(gate: BatchApprovalGate, session_store, form: dict):
    """دخول جلسة: (status, result)؛ الخام في result['raw'] عند النجاح فقط.

    رمز صحيح + معتمِد مسمّى حصرًا؛ غير ذلك 401/400 بلا جلسة. يُدقَّق
    الإنشاء والرفض (session_created/session_refused) بلا رمز ولا خام
    جلسة ولا بصمتها في السجل أبدًا.
    """
    if not isinstance(gate, BatchApprovalGate) or not gate.require_auth:
        raise ValueError("واجهة الهاتف تتطلب بوابة require_auth=True")
    if not isinstance(session_store, ApprovalSessionStore):
        raise ValueError("دخول الجلسة يتطلب ApprovalSessionStore")
    form = form or {}
    who = str(form.get("approver") or "").strip()
    auth = _token_ok(form.get("token"), gate.token_file)
    if auth != "ok" or not who:
        code = ("auth_unconfigured" if auth == "unconfigured"
                else "auth_failed" if auth != "ok"
                else "approver_required")
        message = ("رمز المعتمِد غير مُعدّ في البيئة/ملف خارج المشروع؛ "
                   "لا جلسة إطلاقًا (fail-closed)"
                   if code == "auth_unconfigured" else
                   "فشل مصادقة المعتمِد: لا جلسة إطلاقًا"
                   if code == "auth_failed" else
                   "جلسة الاعتماد تحتاج معتمِدًا مسمّى؛ لا جلسة")
        gate._audit("session_refused", {"code": code}, who or "(بلا معتمِد)")
        return (400 if code == "approver_required" else 401), {
            "ok": False, "error": {"code": code, "message": message}}
    created = session_store.create(who)
    gate._audit("session_created",
                {"expires_at": created["expires_at"],
                 "ttl_seconds": created["ttl_seconds"],
                 "auth_method": "token",
                 "note": "جلسة قصيرة في الذاكرة فقط؛ اعتماد مسجل فقط "
                         "ولا نشر أبدًا"}, who)
    return 200, {"ok": True, **created}


def handle_phone_logout(gate: BatchApprovalGate, session_store,
                        session_raw):
    """خروج: إبطال فوري للجلسة المقدمة إن وجدت؛ دائمًا 200 بلا اعتماد.

    يُدقَّق الإبطال الفعلي فقط (session_revoked) بلا أي سر؛ خروج بلا
    جلسة/بجلسة منتهية لا يخلق سجلًا مضللًا.
    """
    if not isinstance(gate, BatchApprovalGate) or not gate.require_auth:
        raise ValueError("واجهة الهاتف تتطلب بوابة require_auth=True")
    if not isinstance(session_store, ApprovalSessionStore):
        raise ValueError("خروج الجلسة يتطلب ApprovalSessionStore")
    state, info = session_store.validate(session_raw)
    revoked = session_store.revoke(session_raw)
    if revoked and info:
        gate._audit("session_revoked", {"auth_method": "session"},
                    info["approver"])
    return 200, {"ok": True, "revoked": revoked,
                 "was": state}


_SECURITY_HEADERS = [
    ("Content-Type", "text/html; charset=utf-8"),
    ("Cache-Control", "no-store"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("X-Frame-Options", "DENY"),
    ("Content-Security-Policy",
     "default-src 'none'; style-src 'unsafe-inline'; "
     "form-action 'self'; frame-ancestors 'none'; base-uri 'none'"),
]


def make_phone_wsgi_app(gate: BatchApprovalGate, items_provider, *,
                        session_store=None, secure_cookie: bool = False):
    """تطبيق WSGI محلي: GET يعرض الجاهز فقط، POST تأكيد واحد مصادَق.

    المسارات /phone-approval و/phone-approval/login و
    /phone-approval/logout (PATH_INFO؛ غيابه = صفحة الاعتماد لتوافق
    الاستدعاء القائم). جلسة قصيرة اختيارية كما في الخادم القانوني:
    كوكي HttpOnly SameSite=Strict (Secure عند secure_cookie أي TLS
    عند المضيف). items_provider() تُستدعى كل طلب. لا نشر هنا أبدًا:
    النجاح اعتماد مسجل في سجل التدقيق فقط.
    """
    if not isinstance(gate, BatchApprovalGate) or not gate.require_auth:
        raise ValueError("واجهة الهاتف تتطلب بوابة require_auth=True")
    store = session_store or ApprovalSessionStore(session_ttl_from_env())

    def app(environ, start_response):
        method = str(environ.get("REQUEST_METHOD") or "GET").upper()
        path = str(environ.get("PATH_INFO") or "/phone-approval")
        session_raw = session_raw_from_cookie_header(
            environ.get("HTTP_COOKIE"))
        state, info = store.validate(session_raw)
        session = info if state == "ok" else None

        def respond(status, body, extra=()):
            start_response(
                f"{status} {'OK' if status == 200 else 'Refused'}",
                list(_SECURITY_HEADERS) + list(extra))
            return [body.encode("utf-8")]

        if path not in ("/phone-approval", "/phone-approval/login",
                        "/phone-approval/logout"):
            return respond(404, render_phone_html(
                items_provider(), message="غير موجود؛ لم يُعتمد أي عنصر.",
                ok=False, session=session,
                session_ttl_seconds=store.ttl_seconds))
        if method == "GET":
            if path == "/phone-approval/login":
                return respond(200, render_phone_login_html(
                    session_ttl_seconds=store.ttl_seconds,
                    secure_transport=secure_cookie))
            if path == "/phone-approval/logout":
                return respond(405, render_phone_html(
                    items_provider(),
                    message="الخروج بـPOST فقط؛ لم تُبطل الجلسة.",
                    ok=False, session=session,
                    session_ttl_seconds=store.ttl_seconds),
                    [("Allow", "POST")])
            return respond(200, render_phone_html(
                items_provider(), session=session,
                session_ttl_seconds=store.ttl_seconds))
        if method != "POST":
            return respond(405, render_phone_html(
                items_provider(), message="طريقة غير مسموحة.",
                ok=False, session=session,
                session_ttl_seconds=store.ttl_seconds),
                [("Allow", "GET, POST")])
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        raw = environ["wsgi.input"].read(max(0, min(length, 65536)))
        parsed = parse_qs(raw.decode("utf-8", "replace"),
                          keep_blank_values=True)
        form = {k: v[0] for k, v in parsed.items()}
        if path == "/phone-approval/login":
            status, result = handle_phone_login(gate, store, form)
            if not result["ok"]:
                return respond(status, render_phone_login_html(
                    message=result["error"]["message"], ok=False,
                    session_ttl_seconds=store.ttl_seconds,
                    secure_transport=secure_cookie))
            new_session = {"approver": result["approver"],
                           "expires_at": result["expires_at"]}
            return respond(200, render_phone_html(
                items_provider(),
                message=(f"بدأت جلسة اعتماد قصيرة حتى "
                         f"{result['expires_at']} بتوقيت الرياض."),
                ok=True, session=new_session,
                session_ttl_seconds=store.ttl_seconds),
                [("Set-Cookie", session_cookie_header(
                    result["raw"], store.ttl_seconds,
                    secure=secure_cookie))])
        if path == "/phone-approval/logout":
            status, _result = handle_phone_logout(gate, store, session_raw)
            return respond(status, render_phone_html(
                items_provider(),
                message="خرجت وأُبطلت الجلسة فورًا؛ لم يُعتمد أي عنصر.",
                ok=True, session=None,
                session_ttl_seconds=store.ttl_seconds),
                [("Set-Cookie", clear_session_cookie_header(
                    secure=secure_cookie))])
        items = items_provider()
        status, result = handle_phone_approval(
            gate, items, form, session_store=store,
            session_raw=session_raw)
        if result["ok"]:
            msg = (f"اعتُمدت الدفعة الجاهزة كلها "
                   f"({result['approved_count']} عنصر) وسُجلت في سجل "
                   "التدقيق. لا نشر تلقائي.")
        else:
            msg = result["error"]["message"]
        extra = []
        if state in ("expired", "invalid") and session_raw \
                and not str(form.get("token") or ""):
            extra.append(("Set-Cookie", clear_session_cookie_header(
                secure=secure_cookie)))
            session = None
        return respond(status, render_phone_html(
            items, message=msg, ok=result["ok"], session=session,
            session_ttl_seconds=store.ttl_seconds), extra)

    app.session_store = store
    return app
