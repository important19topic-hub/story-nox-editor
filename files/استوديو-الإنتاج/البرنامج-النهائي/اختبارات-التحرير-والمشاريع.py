#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تحرير الكليبات وتعدد المشاريع: HTTP فعلي على نسخ مؤقتة.

ينسخ عينة/مشروع-صغير.json إلى مجلد مؤقت داخل البرنامج-النهائي/
(مشروعان أ/ب) فلا تُمسّ العينة الأصلية، ثم: سحب(move)/قص بداية ونهاية/
ترتيب/حذف/undo/redo/حفظ ذرّي+نسخة .bak/إعادة تحميل من القرص/قائمة
مشاريع وتبديل وإنشاء (فارغ ونسخة)/عزل ملاحظات وناتج كل مشروع/رفض
المجهول وقفل التنفيذ الواحد. ينظّف المؤقت ويكتب النتائج JSON بجانبه.
التشغيل: python3 اختبارات-التحرير-والمشاريع.py"""
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "مؤقت-اختبار-التحرير")
spec = importlib.util.spec_from_file_location(
    "final_program_edit", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_edit"] = prog
spec.loader.exec_module(prog)

passed = failed = 0
results = []


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    results.append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def http(base, path, body=None):
    req = urllib.request.Request(
        base + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
        method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def jhttp(base, path, body=None):
    code, raw = http(base, path, body)
    return code, json.loads(raw)


def clip(tl, clip_id):
    return next(c for t in tl["tracks"] for c in t["clips"] if c["id"] == clip_id)


def disk_clip(path, clip_id):
    with open(path, encoding="utf-8") as _json_file:
        data = json.load(_json_file)
    for tr in data["timeline"]["tracks"]:
        for c in tr["clips"]:
            if c["id"] == clip_id:
                return data, c
    return data, None


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    with open(os.path.join(HERE, "عينة", "مشروع-صغير.json"),
                            encoding="utf-8") as _json_file:
        sample = json.load(_json_file)
    path_a = os.path.join(TMP, "مشروع-أ.json")
    path_b = os.path.join(TMP, "مشروع-ب.json")
    a = dict(sample, name="مشروع-أ")
    b = json.loads(json.dumps(sample))
    b["name"] = "مشروع-ب"
    for p, d in ((path_a, a), (path_b, b)):
        with open(p, "w", encoding="utf-8") as _f2_file:
            json.dump(d, _f2_file, ensure_ascii=False)
    out = os.path.join(TMP, "ناتج")
    state = prog.UiState(path_a, out)
    server = prog.make_server(state, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        code, raw = http(base, "/")
        html = raw.decode()
        check("واجهة: شريط مشاريع + سحب/قص/تراجع في نفس الصفحة",
              code == 200 and 'id="projSel"' in html and "attachDrag" in html
              and "قص بداية الكليب" in html and "قص نهاية الكليب" in html
              and 'id="bUndo"' in html and 'id="bNewProj"' in html)
        code, pl = jhttp(base, "/api/projects")
        check("قائمة مشاريع: أ/ب والنشط أ",
              code == 200 and len(pl["projects"]) == 2
              and pl["active"] == path_a, pl)
        code, tl = jhttp(base, "/api/timeline")
        c2 = clip(tl, "ك2")
        check("timeline: حقول تحرير (track/source_in) وقائمة مشاريع",
              c2["track_id"] == "كابشن" and c2["source_in"] == 0
              and len(tl["projects"]) == 2 and tl["can_undo"] is False)

        # ---- سحب (move) + حفظ على القرص + نسخة احتياطية
        code, r = jhttp(base, "/api/edit",
                        {"op": "move", "clip_id": "باب", "start": 0.6})
        _, dc = disk_clip(path_a, "باب")
        check("سحب باب 0.3←0.6 محفوظ في الملف + .bak موجود",
              code == 200 and r["start"] == 0.6 and dc["timeline_start"] == 0.6
              and os.path.isfile(path_a + ".bak"), r)
        # ---- قص بداية: start/source_in/duration معًا
        code, r = jhttp(base, "/api/edit", {"op": "trim", "clip_id": "خام-1",
                                            "edge": "start", "delta": 0.5})
        _, dc = disk_clip(path_a, "خام-1")
        check("قص بداية خام-1 +0.5: start/source_in=0.5 والمدة 3.5",
              code == 200 and dc["timeline_start"] == 0.5
              and dc["source_in"] == 0.5 and dc["duration"] == 3.5
              and dc["source_out"] == 4.0, dc)
        # ---- قص نهاية
        code, r = jhttp(base, "/api/edit", {"op": "trim", "clip_id": "ك2",
                                            "edge": "end", "delta": -0.4})
        check("قص نهاية ك2 -0.4: المدة 1.3",
              code == 200 and r["duration"] == 1.3, r)
        # ---- قص مفرط يُلجم عند الحد الأدنى ثم undo/redo
        code, r = jhttp(base, "/api/edit", {"op": "trim", "clip_id": "ك2",
                                            "edge": "end", "delta": -5})
        check("قص مفرط يُلجم عند 0.1ث", code == 200 and r["duration"] == 0.1, r)
        code, r = jhttp(base, "/api/edit", {"op": "undo"})
        check("undo يعيد مدة ك2 إلى 1.3 على القرص",
              code == 200 and disk_clip(path_a, "ك2")[1]["duration"] == 1.3
              and r["can_redo"] is True)
        code, r = jhttp(base, "/api/edit", {"op": "redo"})
        check("redo يعيد القص إلى 0.1",
              code == 200 and disk_clip(path_a, "ك2")[1]["duration"] == 0.1)
        jhttp(base, "/api/edit", {"op": "undo"})      # رجوع إلى 1.3 للترتيب
        # ---- ترتيب داخل المسار (ripple متلاصق)
        code, r = jhttp(base, "/api/edit", {"op": "reorder", "clip_id": "ك2",
                                            "to_index": 0})
        _, d2 = disk_clip(path_a, "ك2")
        _, d1 = disk_clip(path_a, "ك1")
        check("ترتيب: ك2 قبل ك1 متلاصقين من 0.2 بلا تداخل",
              code == 200 and r["order"] == ["ك2", "ك1"]
              and d2["timeline_start"] == 0.2 and d1["timeline_start"] == 1.5,
              (d1, d2))
        # ---- حذف + undo
        code, r = jhttp(base, "/api/edit", {"op": "delete", "clip_id": "باب"})
        check("حذف باب محفوظ", code == 200
              and disk_clip(path_a, "باب")[1] is None)
        jhttp(base, "/api/edit", {"op": "undo"})
        check("undo يعيد باب عند 0.6",
              disk_clip(path_a, "باب")[1]["timeline_start"] == 0.6)
        # ---- رفض صريح بلا مساس بالملف
        with open(path_a, "rb") as _f2_file:
            before = hashlib.sha256(_f2_file.read()).hexdigest()
        code, _ = jhttp(base, "/api/edit",
                        {"op": "move", "clip_id": "مجهول", "start": 1})
        code2, _ = jhttp(base, "/api/edit",
                         {"op": "reorder", "track_id": "كابشن",
                          "order": ["ك1"]})
        code3, _ = jhttp(base, "/api/edit", {"op": "قفز", "clip_id": "ك1"})
        with open(path_a, "rb") as _f2_file:
            after = hashlib.sha256(_f2_file.read()).hexdigest()
        check("تحرير مجهول/ترتيب ناقص/عملية مجهولة: 400 والملف لم يتغير",
              (code, code2, code3) == (400, 400, 400) and before == after,
              (code, code2, code3))
        # ---- قفل التنفيذ الواحد يشمل التحرير
        state.lock.acquire()
        try:
            code, _ = jhttp(base, "/api/edit",
                            {"op": "move", "clip_id": "باب", "start": 0.7})
        finally:
            state.lock.release()
        check("أثناء تنفيذ آخر: التحرير 409", code == 409, code)

        # ---- إعادة تحميل كاملة من القرص تثبت بقاء التعديلات
        fresh = prog.UiState(path_a, out)
        ftl = fresh.timeline()
        check("إعادة تحميل UiState جديد: كل التعديلات باقية + مخطط موحّد",
              ftl["schema"] == "story-nox-unified/2"
              and clip(ftl, "باب")["start"] == 0.6
              and clip(ftl, "خام-1")["source_in"] == 0.5
              and clip(ftl, "ك2")["start"] == 0.2
              and clip(ftl, "ك1")["start"] == 1.5
              and ftl["validation_errors"] == [], ftl["validation_errors"])

        # ---- تبديل لمشروع ب: أصلٌ لم يُمسّ، ناتج وملاحظات معزولة
        code, r = jhttp(base, "/api/projects/switch", {"path": path_b})
        tl_b = r["timeline"]
        check("تبديل إلى ب: قيمه الأصلية وناتجه الخاص",
              code == 200 and tl_b["name"] == "مشروع-ب"
              and clip(tl_b, "ك2")["start"] == 2.1
              and tl_b["out_dir"] == os.path.join(out, "مشاريع", "مشروع-ب")
              and tl_b["can_undo"] is False, tl_b.get("out_dir"))
        jhttp(base, "/api/notes", {"time": 1, "text": "ملاحظة ب فقط"})
        code, r = jhttp(base, "/api/edit",
                        {"op": "move", "clip_id": "باب", "start": 1.1})
        check("تحرير في ب لا يمسّ أ",
              code == 200 and disk_clip(path_b, "باب")[1]["timeline_start"] == 1.1
              and disk_clip(path_a, "باب")[1]["timeline_start"] == 0.6)
        code, r = jhttp(base, "/api/projects/switch", {"path": path_a})
        code_n, notes_a = jhttp(base, "/api/notes")
        check("عودة إلى أ من القرص: تعديلاته باقية وملاحظة ب ليست عنده",
              code == 200 and clip(r["timeline"], "ك2")["start"] == 0.2
              and not any(n["text"] == "ملاحظة ب فقط" for n in notes_a))
        code, _ = jhttp(base, "/api/projects/switch",
                        {"path": "/etc/passwd"})
        check("تبديل لمسار خارج القائمة يُرفض 400", code == 400, code)

        # ---- إنشاء: فارغ ثم نسخة، وتكرار الاسم يُرفض
        code, r = jhttp(base, "/api/projects",
                        {"name": "مشروع-ج", "template": "blank"})
        path_c = os.path.join(TMP, "مشروع-ج.json")
        check("إنشاء فارغ ج وفُتح نشطًا بمخطط موحّد صالح",
              code == 201 and os.path.isfile(path_c)
              and r["timeline"]["name"] == "مشروع-ج"
              and r["timeline"]["validation_errors"] == [], r)
        code, _ = jhttp(base, "/api/projects",
                        {"name": "مشروع-ج", "template": "blank"})
        check("إنشاء باسم مكرر يُرفض 400", code == 400, code)
        jhttp(base, "/api/projects/switch", {"path": path_a})
        code, r = jhttp(base, "/api/projects",
                        {"name": "نسخة-أ", "template": "copy"})
        check("إنشاء نسخة من أ تحمل تعديلاته واسمها الجديد",
              code == 201 and r["timeline"]["name"] == "نسخة-أ"
              and clip(r["timeline"], "ك2")["start"] == 0.2, r)
        code, pl = jhttp(base, "/api/projects")
        check("القائمة الآن 4 مشاريع والنشط نسخة-أ",
              len(pl["projects"]) == 4
              and pl["active"] == os.path.join(TMP, "نسخة-أ.json"), pl)
        # حذف آخر كليب في ج يُرفض (مشروع بلا كليب غير صالح)
        jhttp(base, "/api/projects/switch", {"path": path_c})
        code, _ = jhttp(base, "/api/edit", {"op": "delete", "clip_id": "ك1"})
        check("حذف آخر كليب يُرفض ويبقى الكليب",
              code == 400 and disk_clip(path_c, "ك1")[1] is not None, code)
    finally:
        server.shutdown()
        server.server_close()
        shutil.rmtree(TMP, ignore_errors=True)
    summary = {"passed": passed, "failed": failed, "results": results}
    with open(os.path.join(HERE, "نتائج-اختبارات-التحرير.json"), "w",
              encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"\nالتحرير والمشاريع: {passed} ناجح، {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
