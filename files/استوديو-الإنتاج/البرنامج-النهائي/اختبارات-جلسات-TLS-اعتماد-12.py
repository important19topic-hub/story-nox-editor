#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات بند 12: جلسات اعتماد قصيرة + TLS اختياري (HTTP/HTTPS حقيقي).

تثبت على خادم برنامج.py القانوني (make_server، منفذ مؤقت 0):
- الافتراضي HTTP على 127.0.0.1 فقط وبلا TLS، والاعتماد بالرمز كما كان.
- دخول بجلسة بعد رمز صحيح فقط: كوكي HttpOnly SameSite=Strict مقيدة
  المسار بانتهاء معلن، اعتماد بالكوكي بلا رمز (auth_method=session
  في التدقيق)، اسم آخر/Origin غريب مرفوضان، خروج يُبطل فورًا،
  وانتهاء العمر القصير يرفض 401 ويمسح الكوكي — صفر اعتماد عند أي
  فشل، ولا رمز ولا خام جلسة في الصفحات أو سجل التدقيق.
- TLS بشهادة/مفتاح يزودهما المشغّل صراحة (وسائط أو env): نقص/غياب/
  فساد/عدم تطابق = رفض صريح قبل فتح المنفذ بلا سقوط لHTTP؛ وشهادة
  اختبار محلية مؤقتة ذاتية التوقيع (openssl، SAN 127.0.0.1) تثبت
  HTTPS حقيقيًا وكوكي Secure ورفض HTTP العادي على المنفذ نفسه.
- CLI الواجهة يرفض --tls-cert بلا مفتاح وعمر جلسة خارج 60–1800.

حد صريح: لا هاتف حقيقي ولا شبكة خارجية هنا؛ الربط loopback دائمًا
ووصول الهاتف عبر نفق/وكيل المشغّل unverified. الاعتماد مسجل فقط
بلا نشر في كل المسارات.
"""
import http.client
import importlib.util
import io
import json
import os
import secrets
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


bm = _load("batch12_sessions_tls", "اعتماد-جماعي-12.py")
prog = _load("final_program_sessions_tls", "برنامج.py")

FAIL = []
TOKEN = secrets.token_hex(24)
WRONG = secrets.token_hex(24)
ITEMS = [
    {"id": "ready-1", "title": "قصة جاهزة أولى", "ready": True},
    {"id": "draft-1", "title": "مسودة غير جاهزة", "ready": False},
]
APPROVER = "معتمِد الجلسة"


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + ("" if cond else f" :: {detail}"))
    if not cond:
        FAIL.append(name)


def make_state(td):
    shutil.copy(os.path.join(HERE, "عينة", "مشروع-صغير.json"),
                os.path.join(td, "مشروع-صغير.json"))
    out_dir = os.path.join(td, "ناتج")
    state = prog.UiState(
        os.path.join(td, "مشروع-صغير.json"), out_dir, base_dir=td,
        diag_notes_path=os.path.join(td, "diag-notes.json"),
        legacy_notes_path=os.path.join(td, "legacy-notes.json"),
        legacy_project_path=os.path.join(td, "legacy-project.json"))
    items_file = os.path.join(td, "عناصر.json")
    with open(items_file, "w", encoding="utf-8") as f:
        json.dump(ITEMS, f, ensure_ascii=False)
    os.environ[prog.PHONE_APPROVAL_ITEMS_ENV] = items_file
    os.environ[bm.TOKEN_ENV] = TOKEN
    os.environ.pop(bm.TOKEN_FILE_ENV, None)
    return state, out_dir


def request(base, method, path, fields=None, cookie=None, origin=None,
            ctx=None):
    headers = {}
    data = None
    if fields is not None:
        data = urlencode(fields).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if cookie:
        headers["Cookie"] = cookie
    if origin:
        headers["Origin"] = origin
    req = urllib.request.Request(base + path, data=data, headers=headers,
                                 method=method)
    try:
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            return (resp.status,
                    {k.lower(): v for k, v in resp.headers.items()},
                    resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return (e.code, {k.lower(): v for k, v in e.headers.items()},
                e.read().decode("utf-8"))


def cookie_pair(set_cookie):
    return (set_cookie or "").split(";")[0].strip()


def audit_events(out_dir):
    path = os.path.join(out_dir, prog.PHONE_APPROVAL_AUDIT_NAME)
    if not os.path.isfile(path):
        return [], ""
    text = open(path, encoding="utf-8").read()
    return [json.loads(x) for x in text.splitlines() if x.strip()], text


def store_tests():
    # مخزن الجلسات: بصمة فقط، انتهاء بساعة محقونة، إبطال فوري
    now = [1000.0]
    store = bm.ApprovalSessionStore(60, clock=lambda: now[0])
    created = store.create(APPROVER)
    raw = created["raw"]
    check("مخزن: جلسة صالحة باسمها وانتهاء معلن +03:00",
          store.validate(raw)[0] == "ok"
          and store.validate(raw)[1]["approver"] == APPROVER
          and "+03:00" in created["expires_at"])
    check("مخزن: الخام غير محفوظ (بصمة SHA-256 فقط)",
          raw not in repr(store._sessions)
          and bm._session_digest(raw) in store._sessions)
    now[0] += 61
    check("مخزن: بعد العمر منتهية ثابتًا ولا تعود صالحة",
          store.validate(raw) == ("expired", None)
          and store.validate(raw) == ("expired", None)
          and store.active_count() == 0)
    created2 = store.create(APPROVER)
    check("مخزن: إبطال فوري ثم غير صالحة",
          store.revoke(created2["raw"]) is True
          and store.validate(created2["raw"])[0] == "invalid"
          and store.revoke(created2["raw"]) is False)
    for bad in (0, -5, 1801, "600", True):
        try:
            bm.ApprovalSessionStore(bad)
            raised = False
        except ValueError:
            raised = True
        check(f"مخزن: عمر فاسد {bad!r} رفض صريح", raised)
    # env المشغّل: افتراضي/صالح/فاسد/خارج الحد
    saved = os.environ.get(bm.SESSION_TTL_ENV)
    try:
        os.environ.pop(bm.SESSION_TTL_ENV, None)
        check("env عمر الجلسة: غائب = 600 افتراضيًا",
              bm.session_ttl_from_env() == 600)
        os.environ[bm.SESSION_TTL_ENV] = "900"
        check("env عمر الجلسة: 900 مقبول", bm.session_ttl_from_env() == 900)
        for bad in ("abc", "30", "3600"):
            os.environ[bm.SESSION_TTL_ENV] = bad
            try:
                bm.session_ttl_from_env()
                raised = False
            except ValueError:
                raised = True
            check(f"env عمر الجلسة: {bad} رفض صريح", raised)
    finally:
        if saved is None:
            os.environ.pop(bm.SESSION_TTL_ENV, None)
        else:
            os.environ[bm.SESSION_TTL_ENV] = saved
    hdr = bm.session_cookie_header("RAWVALUE", 600)
    check("كوكي: HttpOnly SameSite=Strict Path مقيد Max-Age بلا Secure",
          "HttpOnly" in hdr and "SameSite=Strict" in hdr
          and "Path=/phone-approval" in hdr and "Max-Age=600" in hdr
          and "Secure" not in hdr)
    check("كوكي TLS: Secure مضافة",
          bm.session_cookie_header("RAWVALUE", 600, secure=True)
          .endswith("; Secure"))
    check("كوكي: قراءة الخام وفاسدة = None",
          bm.session_raw_from_cookie_header(
              f"a=1; {bm.SESSION_COOKIE_NAME}=xyz") == "xyz"
          and bm.session_raw_from_cookie_header(";;;") is None
          and bm.session_raw_from_cookie_header(None) is None)


def http_session_tests(td):
    state, out_dir = make_state(td)
    srv = prog.make_server(state, port=0, session_ttl_seconds=3)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        check("افتراضي: loopback فقط وبلا TLS وعمر جلسة كما أُعطي",
              srv.server_address[0] == "127.0.0.1"
              and srv.tls_enabled is False
              and srv.approval_session_ttl == 3)
        code, _, body = request(base, "GET", "/")
        check("واجهة قائمة: تايملاين وGlass3D كما هي (smoke)",
              code == 200 and '"timeline"' in body
              and "--rz-glass" in body and "__GLASS_3D_MOTION__" in body,
              code)
        code, _, body = request(base, "GET", "/phone-approval/login")
        check("GET دخول: عمر معلن وتنبيه نقل غير مشفر loopback",
              code == 200 and "3 ثانية" in body
              and "النقل غير مشفر" in body and TOKEN not in body, code)
        # رمز خاطئ: لا جلسة ولا كوكي
        code, hdr, body = request(base, "POST", "/phone-approval/login",
                                  {"approver": APPROVER, "token": WRONG})
        check("دخول برمز خاطئ: 401 بلا كوكي جلسة وبلا سر في الرد",
              code == 401 and bm.SESSION_COOKIE_NAME not in hdr.get(
                  "set-cookie", "") and WRONG not in body
              and TOKEN not in body, code)
        # بلا اسم: 400 بلا جلسة
        code, hdr, _ = request(base, "POST", "/phone-approval/login",
                               {"approver": "", "token": TOKEN})
        check("دخول بلا معتمِد مسمّى: 400 بلا كوكي",
              code == 400 and bm.SESSION_COOKIE_NAME not in hdr.get(
                  "set-cookie", ""), code)
        # دخول صحيح: كوكي بالسمات، صفحة جلسة بانتهاء معلن وبلا حقل رمز
        code, hdr, body = request(base, "POST", "/phone-approval/login",
                                  {"approver": APPROVER, "token": TOKEN})
        set_cookie = hdr.get("set-cookie", "")
        pair = cookie_pair(set_cookie)
        raw = pair.split("=", 1)[1] if "=" in pair else ""
        check("دخول صحيح: 200 كوكي HttpOnly SameSite=Strict مقيدة المسار",
              code == 200 and set_cookie.startswith(
                  bm.SESSION_COOKIE_NAME + "=")
              and "HttpOnly" in set_cookie
              and "SameSite=Strict" in set_cookie
              and "Path=/phone-approval" in set_cookie
              and "Max-Age=3" in set_cookie
              and "Secure" not in set_cookie, (code, set_cookie[:40]))
        check("صفحة الجلسة: انتهاء معلن بالرياض وبلا حقل رمز/سر",
              "جلسة معتمِد نشطة" in body and "+03:00" in body
              and 'name="token"' not in body and TOKEN not in body
              and raw not in body)
        # اعتماد بالكوكي بلا رمز
        code, _, body = request(
            base, "POST", "/phone-approval",
            {"approver": APPROVER, "confirm": "1"}, cookie=pair)
        events, audit_text = audit_events(out_dir)
        approved = [a for a in events if a["event"] == "batch_approved"]
        check("اعتماد بالجلسة بلا رمز: 200 مسجل auth_method=session",
              code == 200 and len(approved) == 1
              and approved[0]["what"]["approved_ids"] == ["ready-1"]
              and approved[0]["what"]["auth_method"] == "session"
              and "لا نشر" in body, (code, len(approved)))
        check("تدقيق الجلسة: created مسجل وبلا رمز/خام جلسة",
              any(a["event"] == "session_created" for a in events)
              and TOKEN not in audit_text and raw not in audit_text)
        # اسم آخر مع الجلسة: رفض صفر اعتماد جديد
        code, _, _ = request(
            base, "POST", "/phone-approval",
            {"approver": "شخص آخر", "confirm": "1"}, cookie=pair)
        events, _ = audit_events(out_dir)
        check("جلسة باسم آخر: 401 صفر اعتماد جديد",
              code == 401 and len(
                  [a for a in events
                   if a["event"] == "batch_approved"]) == 1, code)
        # Origin غريب مع الجلسة: 403 صفر اعتماد جديد
        code, _, _ = request(
            base, "POST", "/phone-approval",
            {"approver": APPROVER, "confirm": "1"}, cookie=pair,
            origin="http://evil.example")
        events, _ = audit_events(out_dir)
        check("Origin غريب مع جلسة: 403 صفر اعتماد جديد",
              code == 403 and len(
                  [a for a in events
                   if a["event"] == "batch_approved"]) == 1, code)
        # GET بالكوكي يعرض الجلسة؛ خروج يُبطل فورًا ويمسح الكوكي
        code, _, body = request(base, "GET", "/phone-approval",
                                cookie=pair)
        check("GET بالكوكي: جلسة نشطة معروضة بلا حقل رمز",
              code == 200 and "جلسة معتمِد نشطة" in body
              and 'name="token"' not in body, code)
        code, hdr, body = request(base, "POST", "/phone-approval/logout",
                                  {}, cookie=pair)
        check("خروج: 200 مسح كوكي Max-Age=0 وبلا اعتماد",
              code == 200 and "Max-Age=0" in hdr.get("set-cookie", "")
              and "أُبطلت الجلسة" in body, code)
        code, hdr, body = request(
            base, "POST", "/phone-approval",
            {"approver": APPROVER, "confirm": "1"}, cookie=pair)
        events, audit_text = audit_events(out_dir)
        check("بعد الخروج: الكوكي ميتة 401 صفر اعتماد جديد + تدقيق إبطال",
              code == 401 and "غير صالحة أو مُبطلة" in body
              and len([a for a in events
                       if a["event"] == "batch_approved"]) == 1
              and any(a["event"] == "session_revoked" for a in events)
              and raw not in audit_text, code)
        # انتهاء العمر: دخول جديد ثم انتظار تجاوز 3 ثوانٍ
        code, hdr, _ = request(base, "POST", "/phone-approval/login",
                               {"approver": APPROVER, "token": TOKEN})
        pair2 = cookie_pair(hdr.get("set-cookie", ""))
        check("دخول ثانٍ قبل اختبار الانتهاء: كوكي جديدة مختلفة",
              code == 200 and pair2 and pair2 != pair, code)
        time.sleep(3.4)
        code, hdr, body = request(
            base, "POST", "/phone-approval",
            {"approver": APPROVER, "confirm": "1"}, cookie=pair2)
        events, _ = audit_events(out_dir)
        check("جلسة منتهية: 401 صريح + مسح كوكي + صفر اعتماد جديد",
              code == 401 and "انتهت جلسة الاعتماد" in body
              and "Max-Age=0" in hdr.get("set-cookie", "")
              and len([a for a in events
                       if a["event"] == "batch_approved"]) == 1, code)
        code, _, body = request(base, "GET", "/phone-approval",
                                cookie=pair2)
        check("GET بكوكي منتهية: نموذج رمز عادي بلا جلسة",
              code == 200 and "جلسة معتمِد نشطة" not in body
              and 'name="token"' in body, code)
        # الاعتماد بالرمز القائم ما زال يعمل بعد كل ذلك
        code, _, _ = request(base, "POST", "/phone-approval",
                             {"approver": APPROVER, "confirm": "1",
                              "token": TOKEN})
        events, _ = audit_events(out_dir)
        check("اعتماد بالرمز بعد الجلسات: قائم auth_method=token",
              code == 200 and [a for a in events
                               if a["event"] == "batch_approved"][-1]
              ["what"]["auth_method"] == "token", code)
        code, hdr, _ = request(base, "GET", "/phone-approval/logout")
        check("GET خروج: 405 Allow POST",
              code == 405 and hdr.get("allow") == "POST", code)
    finally:
        srv.shutdown()
        srv.server_close()


def tls_refusal_tests(td):
    state, _out = make_state(td)
    corrupt = os.path.join(td, "corrupt.pem")
    with open(corrupt, "w", encoding="utf-8") as f:
        f.write("ليست شهادة ولا مفتاحًا\n")
    cases = [
        ("شهادة بلا مفتاح", {"tls_cert": corrupt}),
        ("مفتاح بلا شهادة", {"tls_key": corrupt}),
        ("ملفات غائبة", {"tls_cert": os.path.join(td, "غائبة.pem"),
                          "tls_key": os.path.join(td, "غائب.pem")}),
        ("شهادة/مفتاح فاسدة", {"tls_cert": corrupt, "tls_key": corrupt}),
    ]
    for label, kw in cases:
        try:
            srv = prog.make_server(state, port=0, **kw)
            srv.server_close()
            raised, msg = False, ""
        except ValueError as e:
            raised, msg = True, str(e)
        check(f"TLS {label}: رفض صريح fail-closed بلا خادم",
              raised and "fail-closed" in msg, msg[:80])
    # env: واحد فقط أو فاسد = رفض؛ الوسائط الصريحة تتقدم على env
    saved = {k: os.environ.get(k)
             for k in (prog.TLS_CERT_ENV, prog.TLS_KEY_ENV)}
    try:
        os.environ[prog.TLS_CERT_ENV] = corrupt
        os.environ.pop(prog.TLS_KEY_ENV, None)
        try:
            prog.make_server(state, port=0).server_close()
            raised = False
        except ValueError:
            raised = True
        check("TLS env شهادة وحدها: رفض صريح", raised)
        os.environ[prog.TLS_KEY_ENV] = corrupt
        try:
            prog.make_server(state, port=0).server_close()
            raised = False
        except ValueError:
            raised = True
        check("TLS env فاسدة: رفض صريح بلا HTTP بديل", raised)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    # CLI: رفض صريح برمز خروج 2 وبلا تشغيل خادم
    for label, extra in (("شهادة بلا مفتاح", ["--tls-cert", corrupt]),
                         ("عمر جلسة 10", ["--approval-session-ttl", "10"]),
                         ("عمر جلسة 3600",
                          ["--approval-session-ttl", "3600"])):
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "برنامج.py"), "واجهة",
             "--project", os.path.join(td, "مشروع-صغير.json"),
             "--out", os.path.join(td, "ناتج-cli"), "--port", "0"] + extra,
            capture_output=True, text=True, timeout=60, cwd=HERE)
        check(f"CLI واجهة {label}: خروج 2 ورفض صريح",
              proc.returncode == 2 and "رفض صريح" in proc.stdout,
              (proc.returncode, proc.stdout[:120]))


def _self_signed(td, name):
    cert = os.path.join(td, f"{name}-cert.pem")
    key = os.path.join(td, f"{name}-key.pem")
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
         "-keyout", key, "-out", cert, "-days", "1",
         "-subj", "/CN=127.0.0.1",
         "-addext", "subjectAltName=IP:127.0.0.1"],
        capture_output=True, text=True, timeout=60, check=True)
    return cert, key


def tls_https_tests(td):
    if not shutil.which("openssl"):
        print("SKIP TLS HTTPS: openssl غير متاح لشهادة اختبار محلية")
        return
    state, out_dir = make_state(td)
    cert, key = _self_signed(td, "tls")
    cert2, key2 = _self_signed(td, "tls2")
    # عدم تطابق شهادة/مفتاح = رفض صريح
    try:
        prog.make_server(state, port=0, tls_cert=cert,
                         tls_key=key2).server_close()
        raised = False
    except ValueError:
        raised = True
    check("TLS شهادة/مفتاح غير متطابقين: رفض صريح", raised)
    srv = prog.make_server(state, port=0, tls_cert=cert, tls_key=key,
                           session_ttl_seconds=600)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    base = f"https://127.0.0.1:{port}"
    ctx = ssl.create_default_context(cafile=cert)   # تحقق فعلي بالشهادة
    try:
        check("TLS: خادم loopback وtls_enabled وعمر افتراضي معلن",
              srv.server_address[0] == "127.0.0.1"
              and srv.tls_enabled is True
              and srv.approval_session_ttl == 600)
        code, _, body = request(base, "GET", "/phone-approval/login",
                                ctx=ctx)
        check("HTTPS GET دخول بشهادة مؤقتة محققة: 200 نقل مشفر معلن",
              code == 200 and "النقل مشفر TLS" in body
              and "10 دقائق" in body, code)
        code, hdr, body = request(
            base, "POST", "/phone-approval/login",
            {"approver": APPROVER, "token": TOKEN}, ctx=ctx)
        set_cookie = hdr.get("set-cookie", "")
        pair = cookie_pair(set_cookie)
        raw = pair.split("=", 1)[1] if "=" in pair else ""
        check("HTTPS دخول: كوكي Secure HttpOnly SameSite=Strict",
              code == 200 and "Secure" in set_cookie
              and "HttpOnly" in set_cookie
              and "SameSite=Strict" in set_cookie
              and "Max-Age=600" in set_cookie and TOKEN not in body
              and raw not in body, code)
        code, _, body = request(
            base, "POST", "/phone-approval",
            {"approver": APPROVER, "confirm": "1"}, cookie=pair, ctx=ctx)
        events, audit_text = audit_events(out_dir)
        approved = [a for a in events if a["event"] == "batch_approved"]
        check("HTTPS اعتماد بالجلسة: 200 مسجل فقط بلا نشر/سر في التدقيق",
              code == 200 and len(approved) == 1
              and approved[0]["what"]["auth_method"] == "session"
              and TOKEN not in audit_text and raw not in audit_text,
              code)
        # HTTP عادي على منفذ TLS نفسه لا يخدم الصفحة
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        plain_ok = False
        try:
            conn.request("GET", "/phone-approval")
            resp = conn.getresponse()
            resp.read()
            plain_ok = resp.status == 200
        except Exception:
            plain_ok = False
        finally:
            conn.close()
        check("HTTP عادي على منفذ TLS: لا خدمة (لا سقوط صامت)",
              plain_ok is False)
        code, _, _ = request(base, "GET", "/api/health", ctx=ctx)
        check("HTTPS الخادم حي بعد محاولة HTTP العادي", code == 200, code)
    finally:
        srv.shutdown()
        srv.server_close()
    # TLS من env المشغّل وحده
    saved = {k: os.environ.get(k)
             for k in (prog.TLS_CERT_ENV, prog.TLS_KEY_ENV)}
    try:
        os.environ[prog.TLS_CERT_ENV] = cert
        os.environ[prog.TLS_KEY_ENV] = key
        srv = prog.make_server(state, port=0)
        try:
            check("TLS من env وحده: مفعّل على loopback",
                  srv.tls_enabled is True
                  and srv.server_address[0] == "127.0.0.1")
        finally:
            srv.server_close()
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def wsgi_session_tests(td):
    os.environ[bm.TOKEN_ENV] = TOKEN
    gate = bm.phone_gate(os.path.join(td, "wsgi-audit.jsonl"))
    app = bm.make_phone_wsgi_app(gate, lambda: ITEMS)

    def call(method, path, fields=None, cookie=None):
        body = urlencode(fields).encode() if fields else b""
        seen = {}
        env = {"REQUEST_METHOD": method, "PATH_INFO": path,
               "CONTENT_LENGTH": str(len(body)),
               "wsgi.input": io.BytesIO(body)}
        if cookie:
            env["HTTP_COOKIE"] = cookie
        out = b"".join(app(env, lambda st, hd: seen.update(
            status=st, headers=dict(hd))))
        return seen, out.decode("utf-8")

    seen, _ = call("POST", "/phone-approval/login",
                   {"approver": APPROVER, "token": WRONG})
    check("WSGI دخول خاطئ: 401 بلا كوكي",
          seen["status"].startswith("401")
          and "Set-Cookie" not in seen["headers"], seen["status"])
    seen, body = call("POST", "/phone-approval/login",
                      {"approver": APPROVER, "token": TOKEN})
    pair = cookie_pair(seen["headers"].get("Set-Cookie", ""))
    check("WSGI دخول صحيح: كوكي HttpOnly SameSite=Strict",
          seen["status"].startswith("200") and pair
          and "HttpOnly" in seen["headers"]["Set-Cookie"]
          and "SameSite=Strict" in seen["headers"]["Set-Cookie"]
          and TOKEN not in body, seen["status"])
    seen, body = call("POST", "/phone-approval",
                      {"approver": APPROVER, "confirm": "1"}, cookie=pair)
    check("WSGI اعتماد بالجلسة بلا رمز: 200 مسجل لا نشر",
          seen["status"].startswith("200")
          and "اعتُمدت الدفعة الجاهزة كلها" in body
          and "لا نشر تلقائي" in body, seen["status"])
    seen, _ = call("POST", "/phone-approval/logout", {}, cookie=pair)
    check("WSGI خروج: مسح كوكي",
          seen["status"].startswith("200")
          and "Max-Age=0" in seen["headers"].get("Set-Cookie", ""),
          seen["status"])
    seen, _ = call("POST", "/phone-approval",
                   {"approver": APPROVER, "confirm": "1"}, cookie=pair)
    check("WSGI بعد الخروج: 401 صفر اعتماد",
          seen["status"].startswith("401"), seen["status"])


def main():
    env_keys = (bm.TOKEN_ENV, bm.TOKEN_FILE_ENV, bm.SESSION_TTL_ENV,
                prog.PHONE_APPROVAL_ITEMS_ENV, prog.TLS_CERT_ENV,
                prog.TLS_KEY_ENV)
    saved = {k: os.environ.get(k) for k in env_keys}
    try:
        store_tests()
        with tempfile.TemporaryDirectory() as td:
            http_session_tests(td)
        with tempfile.TemporaryDirectory() as td:
            tls_refusal_tests(td)
        with tempfile.TemporaryDirectory() as td:
            tls_https_tests(td)
        with tempfile.TemporaryDirectory() as td:
            wsgi_session_tests(td)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    print(f"\n{len(FAIL)} FAIL" if FAIL else "\nALL PASS")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
