#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات معزولة Prompt 03 (موصلات) + 12 (اعتماد جماعي) + ربط الخادم.

كل وحدة تُختبر وحدها: نجاح حقيقي + فشل منظم لا يُسقط المحرر + حظر مدفوع
بلا إذن يسمّي الكلفة + تبديل داخل الطبقة + رفض فرض غير جاهز + سجل تدقيق
على القرص (ماذا/متى/من). ثم ربط برنامج.py: CLI وHTTP على خادم محلي
بمنفذ مؤقت (لا متصفح مستخدم).
"""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import urllib.request
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))


def load(key, fname):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


cm = load("t_connectors03", "طبقة-موصلات-03.py")
bm = load("t_batch12", "اعتماد-جماعي-12.py")

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        print(f"FAIL {name} :: {detail}")


with tempfile.TemporaryDirectory() as td:
    # وسائط حقيقية مولدة محليًا لموصل ffprobe الحقيقي
    media = os.path.join(td, "عينة.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi",
         "-i", "testsrc=size=320x240:rate=10:duration=1",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
         "-shortest", "-c:v", "libx264", "-c:a", "aac", media],
        check=True)

    # ---------- 03: نجاح حقيقي نهاية-لنهاية ----------
    reg = cm.default_registry()
    desc = reg.describe_all()
    check("03 وصف صريح: اسم/مصادقة/مخططان/فشل/كلفة",
          [d["name"] for d in desc] == ["ffprobe-local",
                                        "library-import-local",
                                        "library-search-local"]
          and all(d["cost"] == "free_local" and d["paid"] is False
                  and d["auth_method"] and d["failure_mode"]
                  and d["input_schema"] and d["output_schema"]
                  for d in desc)
          and desc[0]["name"] == "ffprobe-local"
          and desc[0]["auth_method"] == "none_local_binary"
          and "path" in desc[0]["input_schema"]
          and "streams" in desc[0]["output_schema"]
          and bool(desc[0]["failure_mode"])
          and desc[0]["cost"] == "free_local" and desc[0]["paid"] is False,
          desc)
    r = reg.invoke("ffprobe-local", {"path": media})
    check("03 ffprobe حقيقي ينجح على ملف حقيقي",
          r["ok"] and r["result"]["duration_s"] > 0.5
          and any(s["codec_type"] == "video"
                  and s["width"] == 320 for s in r["result"]["streams"])
          and any(s["codec_type"] == "audio"
                  for s in r["result"]["streams"]), r)

    # ---------- 03: فشل منظم لا يُسقط المحرر ----------
    r = reg.invoke("ffprobe-local", {"path": os.path.join(td, "غائب.mp4")})
    check("03 ملف غائب = فشل منظم file_missing بلا استثناء",
          not r["ok"] and r["error"]["code"] == "file_missing"
          and r["error"]["declared_failure_mode"], r)
    bad = os.path.join(td, "تالف.mp4")
    with open(bad, "wb") as f:
        f.write(b"not media at all" * 10)
    r = reg.invoke("ffprobe-local", {"path": bad})
    check("03 ملف تالف = فشل منظم probe_failed",
          not r["ok"] and r["error"]["code"] == "probe_failed", r)
    r = reg.invoke("ffprobe-local", {})
    check("03 إدخال ناقص = invalid_input",
          not r["ok"] and r["error"]["code"] == "invalid_input", r)
    r = reg.invoke("موصل-مجهول", {"path": media})
    check("03 موصل مجهول = unknown_connector منظم",
          not r["ok"] and r["error"]["code"] == "unknown_connector", r)
    reg2 = cm.ConnectorRegistry()
    reg2.register(cm.ConnectorSpec(
        name="منفجر", auth_method="none_local_binary",
        input_schema={}, output_schema={"x": {"type": "int",
                                              "required": True}},
        failure_mode="استثناء داخلي يُحتوى منظمًا"),
        lambda p: (_ for _ in ()).throw(RuntimeError("boom")))
    r = reg2.invoke("منفجر", {})
    check("03 استثناء موصل يُحتوى ولا يُسقط المحرر",
          not r["ok"] and r["error"]["code"] == "connector_exception", r)
    reg2.register(cm.ConnectorSpec(
        name="مخالف-إخراج", auth_method="none_local_binary",
        input_schema={}, output_schema={"x": {"type": "int",
                                              "required": True}},
        failure_mode="إخراج مخالف يُرفض منظمًا"),
        lambda p: {"x": "نص"})
    r = reg2.invoke("مخالف-إخراج", {})
    check("03 إخراج مخالف للمخطط = output_schema_violation",
          not r["ok"]
          and r["error"]["code"] == "output_schema_violation", r)
    reg3 = cm.ConnectorRegistry()
    reg3.register(cm.FFPROBE_SPEC,
                  cm.make_ffprobe_invoke("/nonexistent/ffprobe"))
    r = reg3.invoke("ffprobe-local", {"path": media})
    check("03 ثنائي غائب = binary_missing منظم",
          not r["ok"] and r["error"]["code"] == "binary_missing", r)

    # ---------- 03: تبديل بلا تغيير خارج الطبقة ----------
    caller = lambda registry: registry.invoke(  # كود مستدعٍ ثابت حرفيًا
        "ffprobe-local", {"path": media})
    before = caller(reg)
    reg.swap(cm.FFPROBE_SPEC, lambda p: {
        "path": p["path"], "format_name": "بديل-اختباري",
        "duration_s": 1.0, "streams": [], "sha256": "0" * 64,
        "size_bytes": 1, "timeout_s": 30.0})
    after = caller(reg)
    check("03 تبديل المحوّل بنفس الاسم: المستدعي نفسه بلا أي تغيير",
          before["ok"] and after["ok"]
          and after["result"]["format_name"] == "بديل-اختباري",
          (before, after))
    try:
        reg.register(cm.FFPROBE_SPEC, lambda p: {})
        dup = False
    except ValueError:
        dup = True
    check("03 تسجيل مكرر بلا replace يُرفض صراحة", dup)

    # ---------- 03: حظر مدفوع بلا إذن يسمّي الكلفة ----------
    calls = []
    paid_spec = cm.ConnectorSpec(
        name="خدمة-مدفوعة-وهمية", auth_method="api_key_env",
        input_schema={}, output_schema={"x": {"type": "int",
                                              "required": True}},
        failure_mode="مدفوع: محظور بلا إذن يسمّي الكلفة",
        cost="5 USD per call")
    reg4 = cm.ConnectorRegistry()
    reg4.register(paid_spec, lambda p: calls.append(1) or {"x": 1})
    r = reg4.invoke("خدمة-مدفوعة-وهمية", {})
    check("03 مدفوع بلا إذن = paid_blocked ولم يُنفَّذ",
          not r["ok"] and r["error"]["code"] == "paid_blocked"
          and "5 USD per call" in r["error"]["message"] and not calls, r)
    r = reg4.invoke("خدمة-مدفوعة-وهمية", {},
                    permission=cm.PaidPermission(
                        cost_named="رخيص", approved_by="المستخدم"))
    check("03 إذن لا يسمّي الكلفة حرفيًا = paid_blocked ولم يُنفَّذ",
          not r["ok"] and r["error"]["code"] == "paid_blocked"
          and not calls, r)
    r = reg4.invoke("خدمة-مدفوعة-وهمية", {},
                    permission=cm.PaidPermission(
                        cost_named="5 USD per call", approved_by=""))
    check("03 إذن بلا مسمّي من أذن = paid_blocked",
          not r["ok"] and r["error"]["code"] == "paid_blocked"
          and not calls, r)
    r = reg4.invoke("خدمة-مدفوعة-وهمية", {},
                    permission=cm.PaidPermission(
                        cost_named="5 USD per call",
                        approved_by="المستخدم صراحة"))
    check("03 إذن صريح يسمّي الكلفة ومن أذن = يُنفَّذ (وهمي، لا مدفوع فعلي)",
          r["ok"] and calls == [1], r)

    # ---------- 03 مكتبة: بحث حقيقي بترخيص موثق ----------
    lib_reg = cm.default_registry()
    r = lib_reg.invoke("library-search-local", {"limit": 500})
    assets = r["result"]["assets"] if r["ok"] else []
    documented = [a for a in assets if a["documented"]]
    undocumented = [a for a in assets if not a["documented"]]
    check("مكتبة بحث: قائمة حقيقية كاملة بترخيص كل أصل موثق",
          r["ok"] and r["result"]["total_matched"] == 184
          and len(documented) == 179
          and all(a["license"] and a["importable"] for a in documented)
          and len(r["result"]["index_files"]) == 3, r["result"].keys()
          if r["ok"] else r)
    check("مكتبة بحث: غير الموثق ظاهر صراحة وغير قابل للاستيراد",
          len(undocumented) == 5
          and all(a["license"] is None and not a["importable"]
                  and a["refusal_reason"] == "license_undocumented"
                  for a in undocumented), undocumented)
    r = lib_reg.invoke("library-search-local",
                       {"query": "door-knock-04"})
    check("مكتبة بحث نصي: أصل حقيقي بترخيصه ومصدره من الفهرس",
          r["ok"] and r["result"]["total_matched"] == 1
          and r["result"]["assets"][0]["license"] == "Public domain"
          and r["result"]["assets"][0]["index_file"] == "فهرس-الصوت.txt", r)
    r = lib_reg.invoke("library-search-local",
                       {"category": "03-الصور-وB-roll",
                        "documented_only": True, "limit": 500})
    check("مكتبة بحث فئة B-roll: كلها موثقة Pexels قابلة للاستيراد",
          r["ok"] and r["result"]["total_matched"] == 29
          and all("Pexels" in a["license"] and a["importable"]
                  for a in r["result"]["assets"]), r["result"]["total_matched"]
          if r["ok"] else r)

    # ---------- 03 مكتبة: استيراد حقيقي نهاية-لنهاية ----------
    proj = os.path.join(td, "مشروع-مكتبة")
    os.mkdir(proj)
    real_asset = "01-الصوت/ui/ui-click-01.ogg"
    src = os.path.join(r_lib_root := lib_reg.invoke(
        "library-search-local", {"limit": 1})["result"]["library_root"],
        real_asset)
    with open(src, "rb") as fh:
        src_sha = hashlib.sha256(fh.read()).hexdigest()
    r = lib_reg.invoke("library-import-local",
                       {"asset": real_asset, "project_dir": proj,
                        "approved_by": "المستخدم صراحة"})
    dest = os.path.join(proj, "ui-click-01.ogg")
    with open(dest, "rb") as fh:
        dest_sha = hashlib.sha256(fh.read()).hexdigest()
    manifest = {}
    if r["ok"] and os.path.isfile(r["result"]["manifest_path"]):
        with open(r["result"]["manifest_path"], encoding="utf-8") as fh:
            manifest = json.load(fh)
    check("مكتبة استيراد حقيقي: نسخ + SHA-256 مطابق للمصدر + ترخيص موثق",
          r["ok"] and r["result"]["sha256"] == src_sha == dest_sha
          and r["result"]["license"] == "CC0 1.0"
          and r["result"]["already_present"] is False
          and manifest.get("sha256") == src_sha
          and manifest.get("license") == "CC0 1.0", r)
    check("مكتبة استيراد: ملف فقط بانتظار اعتماد، صفر إدراج تايملاين",
          r["ok"] and r["result"]["status"] == "pending_approval"
          and r["result"]["timeline_inserted"] is False
          and manifest.get("status") == "pending_approval"
          and manifest.get("timeline_inserted") is False, r)
    r2 = lib_reg.invoke("library-import-local",
                        {"asset": real_asset, "project_dir": proj,
                         "approved_by": "المستخدم صراحة"})
    check("مكتبة إعادة استيراد نفس الأصل: already_present بلا كتابة فوقه",
          r2["ok"] and r2["result"]["already_present"] is True
          and r2["result"]["sha256"] == src_sha, r2)

    # ---------- 03 مكتبة: رفض صريح قبل أي نسخ ----------
    def import_refused(name, payload, code, registry=None):
        rr = (registry or lib_reg).invoke("library-import-local", payload)
        check(name, not rr["ok"] and rr["error"]["code"] == code, rr)
        return rr

    import_refused(
        "مكتبة رفض: بلا معتمِد مسمّى = approval_required",
        {"asset": real_asset, "project_dir": proj}, "approval_required")
    import_refused(
        "مكتبة رفض: path traversal بـ«..»",
        {"asset": "../البرنامج-النهائي/برنامج.py", "project_dir": proj,
         "approved_by": "المستخدم"}, "path_traversal")
    outside = os.path.join(td, "خارجي.ogg")
    with open(outside, "wb") as fh:
        fh.write(b"outside")
    import_refused(
        "مكتبة رفض: مسار مطلق خارج المكتبة",
        {"asset": outside, "project_dir": proj,
         "approved_by": "المستخدم"}, "path_outside_library")
    import_refused(
        "مكتبة رفض: أصل حقيقي غير موثق الترخيص (قالب نصوص)",
        {"asset": "04-النصوص-والفونتات/قوالب-النصوص/قالب-وصف-يوتيوب.txt",
         "project_dir": proj, "approved_by": "المستخدم"},
        "license_undocumented")
    check("مكتبة رفض غير الموثق: لم يُنسخ أي ملف للوجهة",
          not os.path.exists(os.path.join(proj, "قالب-وصف-يوتيوب.txt")))
    import_refused(
        "مكتبة رفض: أصل غائب داخل المكتبة",
        {"asset": "01-الصوت/ui/غائب-تمامًا.ogg", "project_dir": proj,
         "approved_by": "المستخدم"}, "asset_missing")
    import_refused(
        "مكتبة رفض: مجلد مشروع غائب لا يُنشأ صامتًا",
        {"asset": real_asset,
         "project_dir": os.path.join(td, "مشروع-غائب"),
         "approved_by": "المستخدم"}, "project_dir_missing")
    import_refused(
        "مكتبة رفض: وجهة داخل المكتبة نفسها",
        {"asset": real_asset, "project_dir": r_lib_root,
         "approved_by": "المستخدم"}, "destination_inside_library")
    proj_conflict = os.path.join(td, "مشروع-تعارض")
    os.mkdir(proj_conflict)
    with open(os.path.join(proj_conflict, "ui-click-01.ogg"), "wb") as fh:
        fh.write(b"different content, do not overwrite")
    import_refused(
        "مكتبة رفض: ملف مختلف بنفس الاسم لا يُكتب فوقه",
        {"asset": real_asset, "project_dir": proj_conflict,
         "approved_by": "المستخدم"}, "destination_conflict")
    with open(os.path.join(proj_conflict, "ui-click-01.ogg"), "rb") as fh:
        check("مكتبة تعارض: محتوى الوجهة الأصلي سليم حرفيًا",
              fh.read() == b"different content, do not overwrite")

    # مكتبة اصطناعية: ترخيص محظور/غير مسموح + رابط رمزي يخرج من المكتبة
    fake_lib = os.path.join(td, "مكتبة-اصطناعية")
    os.makedirs(os.path.join(fake_lib, "01-الصوت"))
    os.makedirs(os.path.join(fake_lib, "05-التراخيص-والمصادر"))
    for fn, body in (("محظور.ogg", b"blocked"), ("غامض.ogg", b"vague")):
        with open(os.path.join(fake_lib, "01-الصوت", fn), "wb") as fh:
            fh.write(body)
    os.symlink(outside, os.path.join(fake_lib, "01-الصوت", "رابط.ogg"))
    with open(os.path.join(fake_lib, "05-التراخيص-والمصادر",
                           "فهرس-الصوت.txt"), "w", encoding="utf-8") as fh:
        fh.write("- الاسم: 01-الصوت/محظور.ogg\n"
                 "  المصدر: جهة مدفوعة\n"
                 "  الترخيص: All rights reserved — ترخيص مدفوع\n"
                 "- الاسم: 01-الصوت/غامض.ogg\n"
                 "  المصدر: مجهول\n"
                 "  الترخيص: اسأل صاحب العمل أولًا\n"
                 "- الاسم: 01-الصوت/رابط.ogg\n"
                 "  المصدر: رابط رمزي\n"
                 "  الترخيص: CC0 1.0\n")
    fake_reg = cm.ConnectorRegistry()
    fake_reg.register(cm.LIBRARY_SEARCH_SPEC,
                      cm.make_library_search_invoke(fake_lib))
    fake_reg.register(cm.LIBRARY_IMPORT_SPEC,
                      cm.make_library_import_invoke(fake_lib))
    r = fake_reg.invoke("library-search-local", {"limit": 50})
    by_asset = {a["asset"]: a for a in r["result"]["assets"]}
    check("مكتبة اصطناعية بحث: المحظور والغامض موثقان لكن غير قابلين",
          r["ok"]
          and by_asset["01-الصوت/محظور.ogg"]["refusal_reason"]
          == "license_blocked"
          and by_asset["01-الصوت/غامض.ogg"]["refusal_reason"]
          == "license_not_allowed"
          and not by_asset["01-الصوت/محظور.ogg"]["importable"], r)
    import_refused(
        "مكتبة رفض: ترخيص محظور/مدفوع موثق = license_blocked",
        {"asset": "01-الصوت/محظور.ogg", "project_dir": proj,
         "approved_by": "المستخدم"}, "license_blocked", fake_reg)
    import_refused(
        "مكتبة رفض: ترخيص خارج قائمة السماح = license_not_allowed",
        {"asset": "01-الصوت/غامض.ogg", "project_dir": proj,
         "approved_by": "المستخدم"}, "license_not_allowed", fake_reg)
    import_refused(
        "مكتبة رفض: رابط رمزي داخل المكتبة يشير خارجها",
        {"asset": "01-الصوت/رابط.ogg", "project_dir": proj,
         "approved_by": "المستخدم"}, "path_outside_library", fake_reg)
    check("مكتبة رفض المحظور/الغامض/الرابط: صفر ملفات منسوخة",
          not any(os.path.exists(os.path.join(proj, fn)) for fn in
                  ("محظور.ogg", "غامض.ogg", "رابط.ogg")))
    missing_reg = cm.ConnectorRegistry()
    missing_reg.register(cm.LIBRARY_SEARCH_SPEC,
                         cm.make_library_search_invoke(
                             os.path.join(td, "مكتبة-غائبة")))
    r = missing_reg.invoke("library-search-local", {})
    check("مكتبة غائبة = library_missing منظم بلا استثناء",
          not r["ok"] and r["error"]["code"] == "library_missing", r)

    # ---------- 03 نهاية-لنهاية: مسار الاستلام الفعلي عبر الطبقة ----------
    im = load("t_intake03", "استلام-وتجهيز-فيديو.py")
    sample = os.path.join(HERE, "عينة", "خام-صغير.mp4")
    with open(sample, "rb") as fh:
        sample_sha = hashlib.sha256(fh.read()).hexdigest()
    r = cm.default_registry().invoke(
        "ffprobe-local", {"path": sample, "timeout_s": 7.5})
    check("03 عينة قائمة: بصمة وحجم ومهلة مطبقة وfps في العقد",
          r["ok"] and r["result"]["sha256"] == sample_sha
          and r["result"]["size_bytes"] == os.path.getsize(sample)
          and r["result"]["timeout_s"] == 7.5
          and any(s["codec_type"] == "video" and s["fps"] > 0
                  for s in r["result"]["streams"])
          and "sha256" in cm.FFPROBE_SPEC.output_schema, r)
    bad_timeouts = [cm.default_registry().invoke(
        "ffprobe-local", {"path": sample, "timeout_s": t})
        for t in (0, -1, 601)]
    check("03 مهلة خارج (0,600] = invalid_timeout منظم ثلاث مرات",
          all(not x["ok"]
              and x["error"]["code"] == "invalid_timeout"
              for x in bad_timeouts), bad_timeouts)
    r = cm.default_registry().invoke(
        "ffprobe-local", {"path": sample, "timeout_s": 0.0001})
    check("03 مهلة حقيقية منتهية على العينة = timeout منظم",
          not r["ok"] and r["error"]["code"] == "timeout", r)
    ok, reasons, info = im.validate_raw(sample, "long", timeout_s=9.0)
    check("استلام validate_raw عبر ffprobe-local: إيصال وبصمة مطابقة",
          ok and info["sha256"] == sample_sha
          and info["connector"] == {"name": "ffprobe-local", "ok": True,
                                    "cost": "free_local",
                                    "timeout_s": 9.0,
                                    "sha256": sample_sha}
          and info["width"] == 720 and info["fps"] > 0,
          (reasons, info))
    intake_root = os.path.join(td, "استلام-موصلات")
    r = im.intake(sample, "long", "قصة موصلات", root=intake_root)
    man = r.get("manifest") or {}
    broll = (man.get("connectors") or {}).get("broll_proposals") or {}
    folder_files = {fn for _, _, fns in os.walk(r.get("folder") or td)
                    for fn in fns}
    check("استلام intake: مانيفست بإيصال موصل وبصمة نسخة أصل موثقة",
          r["ok"] and man["original_sha256_verified"] is True
          and man["connectors"]["probe"]["name"] == "ffprobe-local"
          and man["connectors"]["probe"]["sha256"] == sample_sha, man)
    check("استلام B-roll: اقتراحات موثقة pending_approval بلا إدراج/استيراد",
          broll.get("ok") is True
          and broll.get("status") == "pending_approval"
          and broll.get("timeline_inserted") is False
          and broll.get("imported") is False
          and broll.get("total_matched") == 29
          and 1 <= len(broll.get("proposals") or []) <= 5
          and all("Pexels" in p["license"] and p["importable"]
                  for p in broll["proposals"])
          and not any(os.path.basename(p["asset"]) in folder_files
                      for p in broll["proposals"]), broll)
    paid_calls = []
    paid_reg = cm.ConnectorRegistry()
    paid_reg.register(cm.ConnectorSpec(
        name="ffprobe-local", auth_method="api_key_env",
        input_schema=cm.FFPROBE_SPEC.input_schema,
        output_schema=cm.FFPROBE_SPEC.output_schema,
        failure_mode="مدفوع وهمي للاختبار", cost="9 USD per call"),
        lambda p: paid_calls.append(p) or {})
    paid_reg.register(cm.ConnectorSpec(
        name="library-search-local", auth_method="api_key_env",
        input_schema=cm.LIBRARY_SEARCH_SPEC.input_schema,
        output_schema=cm.LIBRARY_SEARCH_SPEC.output_schema,
        failure_mode="مدفوع وهمي للاختبار", cost="9 USD per call"),
        lambda p: paid_calls.append(p) or {})
    ok, reasons, info = im.validate_raw(sample, "long", registry=paid_reg)
    broll_paid = im.broll_proposals(registry=paid_reg)
    check("استلام مدفوع: paid_blocked في الفحص والاقتراح وصفر تنفيذ",
          not ok and any("paid_blocked" in x for x in reasons)
          and info["connector"]["error"]["code"] == "paid_blocked"
          and broll_paid["ok"] is False
          and broll_paid["error"]["code"] == "paid_blocked"
          and broll_paid["status"] == "pending_approval"
          and not paid_calls, (reasons, info, broll_paid))
    corrupt = os.path.join(td, "خام-تالف.mp4")
    with open(corrupt, "wb") as fh:
        fh.write(b"not media" * 100)
    ok, reasons, info = im.validate_raw(corrupt, "long")
    check("استلام ملف تالف: رفض منظم probe_failed بلا استثناء",
          not ok and any("probe_failed" in x for x in reasons)
          and info["connector"]["error"]["code"] == "probe_failed",
          (reasons, info))

    # ---------- 12: عرض الجاهز فقط ----------
    audit = os.path.join(td, "تدقيق", "سجل.jsonl")
    gate = bm.BatchApprovalGate(audit)
    items = [{"id": "أ", "ready": True, "title": "جاهز 1"},
             {"id": "ب", "ready": False, "title": "غير جاهز"},
             {"id": "ج", "ready": True, "title": "جاهز 2"},
             {"id": "د", "title": "بلا ready"},
             {"id": "هـ", "ready": "yes", "title": "ready نصي لا يكفي"}]
    pres = gate.present(items)
    check("12 العرض: الجاهز فقط كدفعة واحدة وغير الجاهز مستبعد مذكور",
          pres["ready_ids"] == ["أ", "ج"] and pres["ready_count"] == 2
          and pres["excluded_not_ready_ids"] == ["ب", "د", "هـ"], pres)
    check("12 العرض وحده لا يكتب تدقيق اعتماد",
          gate.read_audit() == [])

    # ---------- 12: رفض فرض غير جاهز ----------
    r = gate.approve(items, approver="المستخدم", confirm=True,
                     requested_ids=["أ", "ب"])
    check("12 فرض غير جاهز يُرفض كاملًا برسالة صريحة تسمّيه، صفر اعتماد",
          not r["ok"] and r["approved_ids"] == []
          and r["error"]["code"] == "not_ready_forced"
          and "ب" in r["error"]["message"], r)
    r = gate.approve(items, approver="المستخدم", confirm=True,
                     requested_ids=["مجهول"])
    check("12 فرض معرّف مجهول يُرفض كاملًا أيضًا",
          not r["ok"] and r["error"]["code"] == "not_ready_forced", r)
    r = gate.approve(items, approver="المستخدم", confirm=False)
    check("12 بلا تأكيد صريح = رفض منظم",
          not r["ok"] and r["error"]["code"] == "confirm_required", r)
    r = gate.approve(items, approver="", confirm=True)
    check("12 بلا معتمِد مسمّى = رفض منظم",
          not r["ok"] and r["error"]["code"] == "approver_required", r)
    r = gate.approve([{"id": "x", "ready": False}],
                     approver="المستخدم", confirm=True)
    check("12 دفعة بلا جاهز = رفض، غير الجاهز لا يُعتمد أبدًا",
          not r["ok"] and r["error"]["code"] == "no_ready_items"
          and r["approved_ids"] == [], r)
    try:
        gate.present([{"id": "أ", "ready": True},
                      {"id": "أ", "ready": True}])
        dup = False
    except ValueError:
        dup = True
    check("12 معرّفات مكررة تُرفض", dup)

    # ---------- 12: تأكيد واحد + سجل تدقيق على القرص ----------
    r = gate.approve(items, approver="المستخدم", confirm=True)
    check("12 تأكيد واحد يعتمد الدفعة الجاهزة كلها فقط",
          r["ok"] and r["approved_ids"] == ["أ", "ج"]
          and r["excluded_not_ready_ids"] == ["ب", "د", "هـ"], r)
    check("12 سجل التدقيق موجود على القرص فعلًا",
          os.path.isfile(audit) and os.path.getsize(audit) > 0)
    entries = gate.read_audit()
    approved = [e for e in entries if e["event"] == "batch_approved"]
    refused = [e for e in entries if e["event"] == "batch_refused"]
    check("12 تدقيق: ماذا/متى/من لكل اعتماد ورفض",
          len(approved) == 1 and len(refused) == 5
          and approved[0]["what"]["approved_ids"] == ["أ", "ج"]
          and approved[0]["who"] == "المستخدم"
          and "T" in approved[0]["when"]
          and approved[0]["when"].endswith("+03:00")
          and all(e["what"] and e["when"] and e["who"] for e in entries),
          entries)
    check("12 لا اعتماد في السجل ضمّ غير جاهز أبدًا",
          all(set(e["what"].get("approved_ids") or []) <= {"أ", "ج"}
              for e in entries), entries)

    # ---------- ربط برنامج.py: CLI ----------
    prog = os.path.join(HERE, "برنامج.py")
    out = subprocess.run([sys.executable, prog, "موصل", media],
                         capture_output=True, text=True)
    cli = json.loads(out.stdout)
    check("ربط CLI موصل: ffprobe حقيقي عبر برنامج.py",
          out.returncode == 0 and cli["ok"]
          and cli["result"]["duration_s"] > 0.5, out.stdout[:400])
    out = subprocess.run([sys.executable, prog, "connector"],
                         capture_output=True, text=True)
    cli = json.loads(out.stdout)
    check("ربط CLI connector: قائمة بكلفة free_local معلنة",
          out.returncode == 0
          and [c["name"] for c in cli["connectors"]]
          == ["ffprobe-local", "library-import-local",
              "library-search-local"]
          and all(c["cost"] == "free_local" for c in cli["connectors"]),
          out.stdout[:400])
    items_path = os.path.join(td, "عناصر.json")
    with open(items_path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)
    out = subprocess.run([sys.executable, prog, "اعتماد-جماعي", items_path],
                         capture_output=True, text=True)
    cli = json.loads(out.stdout)
    check("ربط CLI اعتماد-جماعي بلا تأكيد = عرض الجاهز فقط",
          out.returncode == 0 and cli["ready_ids"] == ["أ", "ج"],
          out.stdout[:400])
    out = subprocess.run(
        [sys.executable, prog, "batch-approve", items_path,
         "--approver", "المستخدم", "--confirm"],
        capture_output=True, text=True)
    cli = json.loads(out.stdout)
    check("ربط CLI اعتماد بتأكيد واحد + تدقيق بجانب الملف",
          out.returncode == 0 and cli["approved_ids"] == ["أ", "ج"]
          and os.path.isfile(cli["audit_path"]), out.stdout[:400])

    # ---------- ربط الخادم القانوني HTTP (منفذ مؤقت، لا متصفح) ----------
    prog_mod = load("t_program03_12", "برنامج.py")
    state = prog_mod.UiState(prog_mod.DEFAULT_PROJECT, td)
    server = prog_mod.make_server(state, 0)
    port = server.server_address[1]
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()
    try:
        def http(method, path, body=None):
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}{path}", method=method,
                data=(json.dumps(body).encode() if body is not None
                      else None),
                headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    return resp.status, json.loads(resp.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read())

        code, body = http("GET", "/api/connectors")
        check("خادم GET /api/connectors: وصف صريح",
              code == 200
              and [c["name"] for c in body["connectors"]]
              == ["ffprobe-local", "library-import-local",
                  "library-search-local"], body)
        code, body = http("POST", "/api/connectors/invoke",
                          {"name": "library-search-local",
                           "payload": {"query": "door-knock-04"}})
        check("خادم invoke مكتبة بحث: أصل حقيقي بترخيصه عبر القانوني",
              code == 200 and body["ok"]
              and body["result"]["assets"][0]["license"]
              == "Public domain", body)
        http_proj = os.path.join(td, "مشروع-http")
        os.mkdir(http_proj)
        code, body = http("POST", "/api/connectors/invoke",
                          {"name": "library-import-local",
                           "payload": {"asset": real_asset,
                                       "project_dir": http_proj,
                                       "approved_by": "المستخدم صراحة"}})
        check("خادم invoke مكتبة استيراد: ملف منسوخ بانتظار اعتماد",
              code == 200 and body["ok"]
              and body["result"]["sha256"] == src_sha
              and body["result"]["status"] == "pending_approval"
              and body["result"]["timeline_inserted"] is False
              and os.path.isfile(os.path.join(http_proj,
                                              "ui-click-01.ogg")), body)
        code, body = http("POST", "/api/connectors/invoke",
                          {"name": "library-import-local",
                           "payload": {"asset": "../برنامج.py",
                                       "project_dir": http_proj,
                                       "approved_by": "المستخدم"}})
        check("خادم invoke مكتبة traversal: 400 رفض صريح",
              code == 400
              and body["error"]["code"] == "path_traversal", body)
        code, body = http("POST", "/api/connectors/invoke",
                          {"name": "ffprobe-local",
                           "payload": {"path": media}})
        check("خادم POST invoke: نجاح حقيقي",
              code == 200 and body["ok"]
              and body["result"]["duration_s"] > 0.5, body)
        code, body = http("POST", "/api/connectors/invoke",
                          {"name": "ffprobe-local",
                           "payload": {"path": "/غائب.mp4"}})
        check("خادم POST invoke فاشل: 400 منظم والخادم حي بعده",
              code == 400 and body["error"]["code"] == "file_missing", body)
        code, body = http("GET", "/api/health")
        check("خادم ما زال حيًا بعد فشل موصل", code == 200 and body["ok"],
              body)
        code, body = http("POST", "/api/batch-approval/present",
                          {"items": items})
        check("خادم present: الجاهز فقط",
              code == 200 and body["ready_ids"] == ["أ", "ج"]
              and body["excluded_not_ready_ids"] == ["ب", "د", "هـ"], body)
        code, body = http("POST", "/api/batch-approval/approve",
                          {"items": items, "approver": "المستخدم",
                           "confirm": True, "requested_ids": ["أ", "ب"]})
        check("خادم approve فرض غير جاهز: 400 رفض صريح صفر اعتماد",
              code == 400 and body["approved_ids"] == []
              and body["error"]["code"] == "not_ready_forced", body)
        code, body = http("POST", "/api/batch-approval/approve",
                          {"items": items, "approver": "المستخدم",
                           "confirm": True})
        srv_audit = os.path.join(td, "سجل-اعتماد-جماعي-12.jsonl")
        check("خادم approve تأكيد واحد: الدفعة كلها + تدقيق على القرص",
              code == 200 and body["approved_ids"] == ["أ", "ج"]
              and os.path.isfile(srv_audit), body)
    finally:
        server.shutdown()
        server.server_close()

print(f"\nالمجموع: {passed}/{passed + failed} ناجح")
sys.exit(0 if failed == 0 else 1)
