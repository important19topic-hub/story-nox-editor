#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Prompt12: واجهة اعتماد جماعي للهاتف + مصادقة معتمِد محلية.

تثبت: الجاهز فقط في الصفحة والدفعة، فرض غير الجاهز/المجهول رفض كامل،
بلا رمز/رمز خاطئ/بلا إعداد = رفض صفر اعتماد، رمز صحيح = اعتماد دفعة
واحدة بتأكيد واحد + سجل تدقيق JSONL على القرص يبقى، والاعتماد مسجل
فقط لا ينفذ نشرًا. الرمز في الاختبار مولّد عشوائيًا ويُحقن بالبيئة أو
بملف خارج المشروع — لا سر مكتوب في الكود.

وتثبت أيضًا الربط الفعلي بالخادم القانوني (برنامج.py make_server على
منفذ مؤقت، HTTP حقيقي): GET/POST /phone-approval بالجاهز فقط من مصدر
عناصر خادمي (STORY_NOX_APPROVAL_ITEMS_FILE أو الافتراضي بجانب مخرجات
الحالة)، مصادقة fail-closed، فرض غير جاهز رفض كامل، رمز صحيح اعتماد
دفعة واحدة + تدقيق، غياب/فساد المصدر 503 بلا اعتماد، JSON/form فاسد
لا يسقط الخادم، وسلوك /api/batch-approval القائم دون تغيير.

وتثبت الملء التلقائي من خط الإنتاج: write_phone_approval_items يكتب
الجاهز فقط بعد البوابات (بجانب الناتج وملف البيئة وجذر الخادم)،
المحجوب/المجهول/غائب النهائي يستبدل الجاهز القديم بغير جاهز بأسباب
مسماة، عناصر المشغّل محفوظة، الفاسد القائم لا يُستبدل صامتًا، وفشل
الكتابة يحجب الاعتماد الكامل — اعتماد مسجل فقط، لا نشر أبدًا.
"""
import importlib.util
import io
import json
import os
import secrets
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from urllib.parse import urlencode

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "batch12", os.path.join(HERE, "اعتماد-جماعي-12.py"))
bm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bm)

FAIL = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name
          + ("" if cond else f" :: {detail}"))
    if not cond:
        FAIL.append(name)


ITEMS = [
    {"id": "ready-1", "title": "قصة جاهزة أولى", "ready": True},
    {"id": "ready-2", "title": "<script>x</script>جاهزة ثانية",
     "ready": True},
    {"id": "draft-1", "title": "مسودة سرية غير جاهزة", "ready": False},
    {"id": "draft-2", "title": "بلا حالة جاهزية"},
]
TOKEN = secrets.token_hex(24)  # رمز اختبار مولّد، ليس سرًا حقيقيًا
WRONG = secrets.token_hex(24)


def fresh_gate(td, **kw):
    return bm.phone_gate(os.path.join(td, "audit.jsonl"), **kw)


def form(token=None, **kw):
    f = {"approver": "معتمِد الاختبار", "confirm": "1"}
    if token is not None:
        f["token"] = token
    f.update(kw)
    return f


def http_tests():
    """HTTP حقيقي على خادم برنامج.py القانوني (منفذ مؤقت 0).

    مصدر العناصر ملف JSON خادمي عبر STORY_NOX_APPROVAL_ITEMS_FILE ثم
    الافتراضي بجانب مخرجات الحالة؛ رمز الاختبار عشوائي بالبيئة فقط.
    """
    spec_prog = importlib.util.spec_from_file_location(
        "final_program_phone12", os.path.join(HERE, "برنامج.py"))
    prog = importlib.util.module_from_spec(spec_prog)
    sys.modules["final_program_phone12"] = prog
    spec_prog.loader.exec_module(prog)

    env_keys = (bm.TOKEN_ENV, bm.TOKEN_FILE_ENV,
                prog.PHONE_APPROVAL_ITEMS_ENV)
    saved = {k: os.environ.get(k) for k in env_keys}
    td = tempfile.mkdtemp(prefix="phone12-http-")
    srv = None
    try:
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
        os.environ.pop(bm.TOKEN_ENV, None)       # بلا إعداد رمز أولًا
        os.environ.pop(bm.TOKEN_FILE_ENV, None)
        srv = prog.make_server(state, port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        audit_path = os.path.join(out_dir, prog.PHONE_APPROVAL_AUDIT_NAME)

        def req(method, path, data=None, ctype=None):
            headers = {"Content-Type": ctype} if ctype else {}
            r = urllib.request.Request(base + path, data=data,
                                       headers=headers, method=method)
            try:
                with urllib.request.urlopen(r, timeout=30) as resp:
                    return (resp.status,
                            {k.lower(): v for k, v in resp.headers.items()},
                            resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                return (e.code,
                        {k.lower(): v for k, v in e.headers.items()},
                        e.read().decode("utf-8"))

        def post_form(fields):
            return req("POST", "/phone-approval",
                       urlencode(fields).encode(),
                       "application/x-www-form-urlencoded")

        def audit():
            if not os.path.isfile(audit_path):
                return []
            with open(audit_path, encoding="utf-8") as f:
                return [json.loads(x) for x in f if x.strip()]

        def approved():
            return [a for a in audit() if a["event"] == "batch_approved"]

        # ---------- GET: صفحة هاتف عربية RTL بالجاهز فقط + رؤوس أمان ----------
        code, hdr, body = req("GET", "/phone-approval")
        check("HTTP GET /phone-approval: 200 RTL الجاهز فقط",
              code == 200 and 'lang="ar" dir="rtl"' in body
              and "قصة جاهزة أولى" in body and "draft-1" not in body
              and "draft-2" not in body
              and "مسودة سرية غير جاهزة" not in body, (code, body[:200]))
        check("HTTP GET: رؤوس أمان no-store/CSP/nosniff/frame DENY",
              hdr.get("cache-control") == "no-store"
              and "default-src 'none'" in hdr.get(
                  "content-security-policy", "")
              and hdr.get("x-content-type-options") == "nosniff"
              and hdr.get("x-frame-options") == "DENY", hdr)

        # ---------- بلا إعداد رمز: POST 401 صفر اعتماد ----------
        code, _, body = post_form(form(TOKEN))
        check("HTTP POST بلا إعداد رمز: 401 صفر اعتماد",
              code == 401 and approved() == []
              and "فشل مصادقة" in body, (code, audit()))

        # ---------- رمز بالبيئة: بلا رمز/خاطئ 401 صفر ----------
        os.environ[bm.TOKEN_ENV] = TOKEN
        code, _, _ = post_form(form())
        check("HTTP POST بلا رمز: 401 صفر اعتماد",
              code == 401 and approved() == [], code)
        code, _, body = post_form(form(WRONG))
        check("HTTP POST رمز خاطئ: 401 صفر اعتماد ولا رمز في الرد",
              code == 401 and approved() == [] and WRONG not in body
              and TOKEN not in body, code)

        # ---------- فرض غير جاهز/مجهول برمز صحيح: رفض كامل ----------
        code, _, body = post_form(
            form(TOKEN, requested_ids="ready-1,draft-1"))
        check("HTTP فرض غير جاهز: 400 رفض كامل صفر اعتماد",
              code == 400 and approved() == []
              and "رفض صريح" in body, (code, body[:200]))
        code, _, _ = post_form(form(TOKEN, requested_ids="ghost-9"))
        check("HTTP فرض مجهول: 400 رفض كامل صفر اعتماد",
              code == 400 and approved() == [], code)

        # ---------- JSON/form فاسد: رفض صريح والخادم حي ----------
        code, _, _ = req("POST", "/phone-approval",
                         json.dumps({"approver": "معتمِد", "confirm": "1",
                                     "token": TOKEN}).encode(),
                         "application/json")
        check("HTTP POST JSON على مسار الهاتف: 400 صفر اعتماد",
              code == 400 and approved() == [], code)
        code, _, _ = req("POST", "/phone-approval", b"\xff\xfe%%%",
                         "application/x-www-form-urlencoded")
        check("HTTP form فاسد: 401 (بلا رمز) صفر اعتماد",
              code == 401 and approved() == [], code)
        code, _, body = req("GET", "/api/health")
        check("الخادم حي بعد كل رفض وJSON/form فاسد",
              code == 200 and json.loads(body)["ok"], code)

        # ---------- رمز صحيح: اعتماد دفعة واحدة + تدقيق، لا نشر ----------
        # items محقونة في النموذج تُتجاهل: المصدر خادمي حصرًا
        code, hdr, body = post_form(form(
            TOKEN, items=json.dumps(
                [{"id": "evil-1", "title": "محقون", "ready": True}])))
        check("HTTP رمز صحيح: 200 اعتماد مسجل لا نشر ولا رمز في الرد",
              code == 200 and "اعتُمدت الدفعة الجاهزة كلها" in body
              and "لا نشر تلقائي" in body and TOKEN not in body
              and hdr.get("cache-control") == "no-store", (code, body[:200]))
        ap = approved()
        check("HTTP التدقيق JSONL: اعتماد واحد بالجاهز فقط، بلا محقون/رمز",
              len(ap) == 1
              and ap[0]["what"]["approved_ids"] == ["ready-1", "ready-2"]
              and ap[0]["who"] == "معتمِد الاختبار"
              and "evil-1" not in open(audit_path, encoding="utf-8").read()
              and TOKEN not in open(audit_path, encoding="utf-8").read(),
              audit())
        refused = [a for a in audit() if a["event"] == "batch_refused"]
        check("HTTP كل الرفض مسجل تدقيقًا (6: إعداد/بلا/خاطئ/فرض×2/فاسد)",
              len(refused) == 6, audit())

        # ---------- /api/batch-approval القائم دون تغيير سلوك ----------
        code, _, body = req(
            "POST", "/api/batch-approval/present",
            json.dumps({"items": ITEMS}).encode(), "application/json")
        d = json.loads(body)
        check("HTTP /api/batch-approval/present قائم: الجاهز فقط",
              code == 200 and d["ready_ids"] == ["ready-1", "ready-2"]
              and d["excluded_not_ready_ids"] == ["draft-1", "draft-2"], d)
        code, _, _ = req("POST", "/api/batch-approval/approve",
                         "{json فاسد".encode(), "application/json")
        check("HTTP JSON فاسد على المسار القائم: 400 والخادم حي",
              code == 400
              and req("GET", "/api/health")[0] == 200, code)

        # ---------- مصدر عناصر غائب/فاسد: 503 fail-closed بلا اعتماد ----------
        os.environ[prog.PHONE_APPROVAL_ITEMS_ENV] = os.path.join(
            td, "غائب.json")
        code, hdr, body = req("GET", "/phone-approval")
        check("HTTP مصدر غائب GET: 503 خطأ صريح بلا عناصر/نموذج",
              code == 503 and "مصدر عناصر الاعتماد غير متاح" in body
              and "قصة جاهزة أولى" not in body and "<form" not in body
              and hdr.get("cache-control") == "no-store", (code, body[:200]))
        code, _, _ = post_form(form(TOKEN))
        check("HTTP مصدر غائب POST برمز صحيح: 503 بلا اعتماد جديد",
              code == 503 and len(approved()) == 1, code)
        with open(items_file, "w", encoding="utf-8") as f:
            f.write("{ليس JSON")
        os.environ[prog.PHONE_APPROVAL_ITEMS_ENV] = items_file
        code, _, body = req("GET", "/phone-approval")
        check("HTTP مصدر فاسد GET: 503 خطأ صريح fail-closed",
              code == 503 and "فاسد" in body, (code, body[:200]))
        code, _, _ = post_form(form(TOKEN))
        check("HTTP مصدر فاسد POST برمز صحيح: 503 بلا اعتماد جديد",
              code == 503 and len(approved()) == 1, code)

        # ---------- الافتراضي بجانب مخرجات الحالة عند غياب env ----------
        os.environ.pop(prog.PHONE_APPROVAL_ITEMS_ENV, None)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, prog.PHONE_APPROVAL_ITEMS_NAME),
                  "w", encoding="utf-8") as f:
            json.dump([{"id": "def-1", "title": "جاهزة افتراضية",
                        "ready": True}], f, ensure_ascii=False)
        code, _, body = req("GET", "/phone-approval")
        check("HTTP مصدر افتراضي بجانب مخرجات الحالة: يعرض جاهزه",
              code == 200 and "جاهزة افتراضية" in body, (code, body[:200]))

        # ---------- طريقة أخرى: 405 والخادم حي ----------
        code, hdr, _ = req("DELETE", "/phone-approval")
        check("HTTP DELETE /phone-approval: 405 Allow GET, POST وحي بعده",
              code == 405 and hdr.get("allow") == "GET, POST"
              and req("GET", "/phone-approval")[0] == 200, (code, hdr))
        code, hdr, body = req("HEAD", "/phone-approval")
        check("HTTP HEAD /phone-approval: 200 رؤوس أمان بلا جسم",
              code == 200 and body == ""
              and hdr.get("cache-control") == "no-store", (code, hdr))
        # نموذج متجاوز الحد: 413 صفر اعتماد جديد والخادم حي
        import http.client
        conn = http.client.HTTPConnection(
            "127.0.0.1", srv.server_address[1], timeout=30)
        conn.putrequest("POST", "/phone-approval")
        conn.putheader("Content-Type",
                       "application/x-www-form-urlencoded")
        conn.putheader("Content-Length", "999999")
        conn.endheaders(b"confirm=1")
        resp = conn.getresponse()
        resp.read()
        conn.close()
        check("HTTP نموذج متجاوز الحجم: 413 بلا اعتماد جديد وحي بعده",
              resp.status == 413 and len(approved()) == 1
              and req("GET", "/api/health")[0] == 200, resp.status)
    finally:
        if srv is not None:
            srv.shutdown()
            srv.server_close()
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(td, ignore_errors=True)

def pipeline_tests():
    """ملء تلقائي من خط الإنتاج: الجاهز فقط، إبطال القديم، fail-closed.

    يثبت build/write في الوحدة وكاتب برنامج.py وربطه ببوابات ما بعد
    التصدير (فرع غياب النهائي فعليًا) ومصدر HTTP الافتراضي، بلا نشر.
    """
    spec_prog = importlib.util.spec_from_file_location(
        "final_program_phone12_auto", os.path.join(HERE, "برنامج.py"))
    prog = importlib.util.module_from_spec(spec_prog)
    sys.modules["final_program_phone12_auto"] = prog
    spec_prog.loader.exec_module(prog)
    saved = {k: os.environ.get(k) for k in
             (bm.TOKEN_ENV, bm.TOKEN_FILE_ENV,
              prog.PHONE_APPROVAL_ITEMS_ENV)}
    td = tempfile.mkdtemp(prefix="phone12-auto-")
    try:
        out_dir = os.path.join(td, "ناتج")
        root_dir = os.path.join(td, "جذر")
        os.makedirs(out_dir); os.makedirs(root_dir)
        final = os.path.join(out_dir, "نهائي.mp4")
        with open(final, "wb") as f:
            f.write(b"fake-final-bytes")
        project = os.path.join(td, "قصة.json")
        items_path = os.path.join(out_dir, prog.PHONE_APPROVAL_ITEMS_NAME)
        root_items = os.path.join(root_dir, prog.PHONE_APPROVAL_ITEMS_NAME)

        def read_items(path):
            with open(path, encoding="utf-8") as f:
                return json.load(f)["items"]

        def summary(**kw):
            base = {"ok": True, "sign_off_blocked": False,
                    "project": "قصة الاختبار",
                    "proof": {"verdict": "pass"}}
            base.update(kw)
            return base

        # عنصر مشغّل يدوي قائم يجب أن يبقى كما هو بعد الملء التلقائي
        with open(items_path, "w", encoding="utf-8") as f:
            json.dump({"items": [{"id": "manual-1", "title": "يدوي",
                                  "ready": True}]}, f,
                      ensure_ascii=False)
        os.environ.pop(prog.PHONE_APPROVAL_ITEMS_ENV, None)
        s = summary()
        rep = prog.write_phone_approval_items(
            s, project, out_dir, final, extra_dirs=(root_dir,))
        items = read_items(items_path)
        auto = [i for i in items if i.get("source") == "pipeline_auto"]
        check("ملء تلقائي جاهز: عنصر ready=True وحيد + يدوي محفوظ + جذر",
              rep["written"] and rep["ready"] and len(auto) == 1
              and auto[0]["ready"] is True
              and auto[0]["publish"] is False
              and any(i["id"] == "manual-1" and i["ready"] is True
                      for i in items)
              and read_items(root_items)[0]["id"] == auto[0]["id"]
              and s["phone_approval_items"] is rep, (rep, items))
        check("ملء تلقائي: لا ملفات مؤقتة متبقية بعد الكتابة الذرية",
              not [n for n in os.listdir(out_dir)
                   if n.endswith(".tmp")], os.listdir(out_dir))
        ready_id = auto[0]["id"]

        # تصدير محجوب لاحق يبطل الجاهز القديم بغير جاهز بأسباب مسماة
        s2 = summary(ok=False, sign_off_blocked=True,
                     delivery_blocked=["حجب مقاس"])
        rep2 = prog.write_phone_approval_items(
            s2, project, out_dir, final, extra_dirs=(root_dir,))
        items2 = read_items(items_path)
        auto2 = [i for i in items2 if i.get("source") == "pipeline_auto"]
        check("محجوب: يستبدل الجاهز القديم بغير جاهز ولا يبقى ready قديم",
              rep2["written"] and not rep2["ready"] and len(auto2) == 1
              and auto2[0]["ready"] is False
              and auto2[0]["blocked_reasons"]
              and not any(i["id"] == ready_id and i["ready"] is True
                          for i in items2)
              and any(i["id"] == "manual-1" for i in items2),
              (rep2, items2))
        page = bm.render_phone_html(items2)
        check("محجوب: صفحة الهاتف لا تعرض العنصر المحجوب ولا عنوانه",
              "قصة الاختبار" not in page and "يدوي" in page, page[:400])

        # مجهول/ناقص = غير جاهز دائمًا (fail-closed) لكل شرط على حدة
        cases = [
            ("ok مجهول", summary(ok=None), final),
            ("sign_off مجهول", summary(sign_off_blocked=None), final),
            ("proof فاشل", summary(proof={"verdict": "fail"}), final),
            ("نهائي غائب", summary(), os.path.join(out_dir, "غائب.mp4")),
            ("تسليم محجوب", summary(delivery_blocked=["x"]), final),
        ]
        for label, sm, fin in cases:
            r = prog.write_phone_approval_items(sm, project, out_dir, fin)
            check(f"fail-closed: {label} عنصر غير جاهز بأسباب",
                  r["written"] and not r["ready"]
                  and r["blocked_reasons"], r)

        # ملف قائم فاسد: لا استبدال صامت، خطأ صريح وحجب اعتماد كامل
        with open(items_path, "w", encoding="utf-8") as f:
            f.write("{فاسد")
        s3 = summary()
        rep3 = prog.write_phone_approval_items(s3, project, out_dir, final)
        with open(items_path, encoding="utf-8") as f:
            kept = f.read()
        check("فاسد قائم: لا يُستبدل + written=False + sign_off محجوب",
              not rep3["written"] and kept == "{فاسد"
              and s3["sign_off_blocked"] is True
              and s3["delivery_blocked"], (rep3, kept))

        # ملف البيئة مصدر إضافي يُملأ أيضًا (مصدر واجهة الهاتف نفسه)
        env_items = os.path.join(td, "عناصر-بيئة.json")
        os.environ[prog.PHONE_APPROVAL_ITEMS_ENV] = env_items
        os.remove(items_path)
        rep4 = prog.write_phone_approval_items(
            summary(), project, out_dir, final)
        check("ملف البيئة: يُملأ تلقائيًا بالجاهز نفسه",
              rep4["written"] and rep4["ready"]
              and read_items(env_items)[0]["ready"] is True, rep4)
        os.environ.pop(prog.PHONE_APPROVAL_ITEMS_ENV, None)

        # ربط البوابات فعليًا: غياب النهائي في _apply يكتب غير جاهز
        # ويبطل جاهزًا سابقًا، ويقلب ok عند flip_ok (مسار export)
        s5 = {"ok": True}
        prog._apply_post_export_gates(
            s5, project, out_dir, td, None, flip_ok=True,
            approval_items_dirs=(root_dir,))
        items5 = read_items(items_path)
        check("بوابات بلا نهائي: ملء تلقائي غير جاهز + ok مقلوب + جذر",
              s5["ok"] is False and s5["sign_off_blocked"] is True
              and s5["phone_approval_items"]["written"]
              and not s5["phone_approval_items"]["ready"]
              and items5[0]["ready"] is False
              and read_items(root_items)[0]["ready"] is False,
              (s5.get("phone_approval_items"), items5))

        # مصدر ربط: مسارا run/export يمران بالكاتب عبر البوابات
        with open(os.path.join(HERE, "برنامج.py"), encoding="utf-8") as f:
            src = f.read()
        check("ربط مصدر: _apply يكتب في فرعيه والخادم يمرر root_out",
              src.count("write_phone_approval_items(") >= 3
              and src.count("approval_items_dirs=(state.root_out,)") == 2
              and "تشغيل/تصدير جديد جارٍ أو لم يكتمل" in src)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(td, ignore_errors=True)


def main():
    saved = {k: os.environ.get(k) for k in (bm.TOKEN_ENV, bm.TOKEN_FILE_ENV)}
    try:
        # ---------- الصفحة: عربية RTL متجاوبة، الجاهز فقط ----------
        page = bm.render_phone_html(ITEMS)
        check("صفحة: lang=ar dir=rtl + viewport للهاتف",
              'lang="ar" dir="rtl"' in page
              and 'name="viewport"' in page
              and "width=device-width" in page)
        check("صفحة: الجاهز فقط ظاهر، غير الجاهز غائب بمعرّفه وعنوانه",
              "قصة جاهزة أولى" in page and "draft-1" not in page
              and "draft-2" not in page
              and "مسودة سرية غير جاهزة" not in page
              and "مستبعد 2 عنصر غير جاهز" in page)
        check("صفحة: تأكيد واحد (زر واحد) + حقل رمز كلمة مرور",
              page.count("<button") == 1
              and 'type="password"' in page
              and 'name="confirm" value="1"' in page)
        check("صفحة: تهريب HTML لعناوين العناصر",
              "<script>x</script>" not in page and "&lt;script&gt;" in page)
        check("صفحة: لا رمز فيها إطلاقًا", TOKEN not in page)

        # ---------- بلا إعداد رمز: fail-closed صفر اعتماد ----------
        os.environ.pop(bm.TOKEN_ENV, None)
        os.environ.pop(bm.TOKEN_FILE_ENV, None)
        with tempfile.TemporaryDirectory() as td:
            gate = fresh_gate(td)
            status, r = bm.handle_phone_approval(gate, ITEMS, form(TOKEN))
            check("بلا إعداد رمز: رفض 401 صفر اعتماد",
                  status == 401 and not r["ok"] and r["approved_ids"] == []
                  and r["error"]["code"] == "auth_unconfigured", r)

        # ---------- رمز من البيئة: بلا رمز / خاطئ = رفض صفر ----------
        os.environ[bm.TOKEN_ENV] = TOKEN
        with tempfile.TemporaryDirectory() as td:
            gate = fresh_gate(td)
            s1, r1 = bm.handle_phone_approval(gate, ITEMS, form())
            check("بلا رمز: رفض 401 صفر اعتماد",
                  s1 == 401 and not r1["ok"] and r1["approved_ids"] == []
                  and r1["error"]["code"] == "auth_failed", r1)
            s2, r2 = bm.handle_phone_approval(gate, ITEMS, form(WRONG))
            check("رمز خاطئ: رفض 401 صفر اعتماد",
                  s2 == 401 and not r2["ok"] and r2["approved_ids"] == []
                  and r2["error"]["code"] == "auth_failed", r2)
            audit = gate.read_audit()
            check("رفضا المصادقة مسجلان تدقيقًا بلا أي اعتماد",
                  len(audit) == 2
                  and all(a["event"] == "batch_refused" for a in audit)
                  and TOKEN not in json.dumps(audit)
                  and WRONG not in json.dumps(audit), audit)

            # ---------- فرض غير جاهز/مجهول رغم رمز صحيح: رفض كامل ----------
            s3, r3 = bm.handle_phone_approval(
                gate, ITEMS, form(TOKEN, requested_ids="ready-1,draft-1"))
            check("فرض غير جاهز: رفض كامل صفر اعتماد يسمّي المرفوض",
                  s3 == 400 and not r3["ok"] and r3["approved_ids"] == []
                  and r3["error"]["code"] == "not_ready_forced"
                  and "draft-1" in r3["error"]["message"], r3)
            s4, r4 = bm.handle_phone_approval(
                gate, ITEMS, form(TOKEN, requested_ids=["ghost-9"]))
            check("فرض مجهول: رفض كامل صفر اعتماد",
                  s4 == 400 and not r4["ok"] and r4["approved_ids"] == []
                  and r4["error"]["code"] == "not_ready_forced", r4)

            # ---------- رمز صحيح + تأكيد واحد: دفعة واحدة + سجل يبقى ----------
            s5, r5 = bm.handle_phone_approval(gate, ITEMS, form(TOKEN))
            check("رمز صحيح: اعتماد الجاهز فقط دفعة واحدة بتأكيد واحد",
                  s5 == 200 and r5["ok"]
                  and r5["approved_ids"] == ["ready-1", "ready-2"]
                  and r5["approved_count"] == 2
                  and r5["excluded_not_ready_ids"] == ["draft-1", "draft-2"],
                  r5)
            check("الاعتماد مسجل فقط: لا نشر في النتيجة ولا التدقيق",
                  "publish" not in json.dumps(r5).lower()
                  and "لا نشر" in r5["audit"]["what"]["note"], r5)
            # سجل JSONL على القرص يبقى ويُقرأ من بوابة جديدة
            audit_path = gate.audit_path
            reread = bm.phone_gate(audit_path).read_audit()
            approved = [a for a in reread if a["event"] == "batch_approved"]
            check("سجل تدقيق JSONL قائم على القرص يبقى (ماذا/متى/من)",
                  os.path.isfile(audit_path) and len(approved) == 1
                  and approved[0]["what"]["approved_ids"]
                  == ["ready-1", "ready-2"]
                  and approved[0]["who"] == "معتمِد الاختبار"
                  and "+03:00" in approved[0]["when"]
                  and TOKEN not in open(audit_path, encoding="utf-8").read(),
                  reread)
            check("لا اعتماد في السجل ضمّ غير جاهز أبدًا",
                  all(not (set(a["what"].get("approved_ids", []))
                           & {"draft-1", "draft-2"}) for a in reread))

            # بلا تأكيد صريح حتى مع رمز صحيح = رفض
            s6, r6 = bm.handle_phone_approval(
                gate, ITEMS, form(TOKEN, confirm=""))
            check("بلا تأكيد صريح: رفض صفر اعتماد",
                  s6 == 400 and not r6["ok"] and r6["approved_ids"] == []
                  and r6["error"]["code"] == "confirm_required", r6)

        # ---------- رمز من ملف خارج المشروع؛ داخل المشروع مرفوض ----------
        os.environ.pop(bm.TOKEN_ENV, None)
        with tempfile.TemporaryDirectory() as td:
            token_file = os.path.join(td, "approver-token.txt")
            with open(token_file, "w", encoding="utf-8") as f:
                f.write(TOKEN + "\n")
            gate = fresh_gate(td, token_file=token_file)
            s, r = bm.handle_phone_approval(gate, ITEMS, form(TOKEN))
            check("رمز من ملف خارج المشروع: اعتماد الدفعة",
                  s == 200 and r["ok"]
                  and r["approved_ids"] == ["ready-1", "ready-2"], r)
            inside = os.path.join(HERE, "اعتماد-جماعي-12.py")
            gate_in = fresh_gate(td, token_file=inside)
            s, r = bm.handle_phone_approval(gate_in, ITEMS, form(TOKEN))
            check("ملف رمز داخل المشروع: غير مُعدّ، رفض صفر اعتماد",
                  s == 401 and not r["ok"] and r["approved_ids"] == []
                  and r["error"]["code"] == "auth_unconfigured", r)

        # ---------- WSGI محلي: GET يعرض الجاهز، POST مصادَق ----------
        os.environ[bm.TOKEN_ENV] = TOKEN
        with tempfile.TemporaryDirectory() as td:
            app = bm.make_phone_wsgi_app(fresh_gate(td), lambda: ITEMS)

            def call(method, body=b""):
                seen = {}
                env = {"REQUEST_METHOD": method,
                       "CONTENT_LENGTH": str(len(body)),
                       "wsgi.input": io.BytesIO(body)}
                out = b"".join(app(env, lambda st, hd: seen.update(
                    status=st, headers=dict(hd))))
                return seen, out.decode("utf-8")

            seen, body = call("GET")
            check("WSGI GET: 200 صفحة الجاهز فقط + ترويسات أمان",
                  seen["status"].startswith("200")
                  and "قصة جاهزة أولى" in body and "draft-1" not in body
                  and seen["headers"].get("Cache-Control") == "no-store"
                  and "Content-Security-Policy" in seen["headers"])
            seen, body = call("POST", urlencode(
                {"approver": "معتمِد", "confirm": "1"}).encode())
            check("WSGI POST بلا رمز: 401 صفر اعتماد",
                  seen["status"].startswith("401")
                  and "فشل مصادقة" in body)
            seen, body = call("POST", urlencode(
                {"approver": "معتمِد", "confirm": "1",
                 "token": TOKEN}).encode())
            check("WSGI POST رمز صحيح: 200 اعتماد مسجل لا نشر",
                  seen["status"].startswith("200")
                  and "اعتُمدت الدفعة الجاهزة كلها" in body
                  and "لا نشر تلقائي" in body and TOKEN not in body)
            seen, _ = call("DELETE")
            check("WSGI طريقة أخرى: 405", seen["status"].startswith("405"))

        # ---------- توافق: البوابة القديمة بلا require_auth كما هي ----------
        os.environ.pop(bm.TOKEN_ENV, None)
        with tempfile.TemporaryDirectory() as td:
            legacy = bm.BatchApprovalGate(os.path.join(td, "a.jsonl"))
            r = legacy.approve(ITEMS, approver="معتمِد", confirm=True)
            check("توافق برنامج.py: approve القديم دون رمز ما زال يعمل",
                  r["ok"] and r["approved_ids"] == ["ready-1", "ready-2"], r)
            try:
                bm.handle_phone_approval(legacy, ITEMS, form(TOKEN))
                raised = False
            except ValueError:
                raised = True
            check("واجهة الهاتف ترفض بوابة بلا مصادقة مفروضة", raised)

        # ---------- ملء تلقائي من خط الإنتاج (الجاهز فقط) ----------
        pipeline_tests()

        # ---------- الربط الفعلي: HTTP على خادم برنامج.py القانوني ----------
        http_tests()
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
