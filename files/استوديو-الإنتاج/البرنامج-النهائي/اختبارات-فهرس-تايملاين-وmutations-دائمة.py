#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""07-05 + Timeline Index — HTTP فعلي وإعادة تشغيل خادم فعليًا.

التشغيل: python3 اختبارات-فهرس-تايملاين-وmutations-دائمة.py
لا نشر ولا حذف آلي لملف منشأ: تراجع أول تصدير ينقله محفوظًا.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "final_program_tlidx", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_tlidx"] = prog
spec.loader.exec_module(prog)
p07 = prog.prompt07_mod()

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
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


def serve(state):
    srv = prog.make_server(state, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def main():
    tmp = tempfile.mkdtemp(prefix="tlidx-mut-")
    try:
        for f in ("مشروع-صغير.json", "خام-صغير.mp4", "بطاقة-باب.png"):
            shutil.copy(os.path.join(HERE, "عينة", f),
                        os.path.join(tmp, f))
        proj = os.path.join(tmp, "مشروع-صغير.json")
        out = os.path.join(tmp, "ناتج")
        hist = os.path.join(
            tmp, "سجل-تراجع-إنشاء-وتصدير.mutations.json")

        # ---- خادم 1: إنشاء مشروع + تصدير أول (بلا نهائي قبله)
        state = prog.UiState(proj, out, base_dir=tmp)
        srv, base = serve(state)
        code, html = http(base, "/")
        html = html.decode("utf-8")
        check("لوحة فهرس التايملاين RTL في الواجهة",
              code == 200 and 'id="tlIdxList"' in html
              and 'id="tlIdxQ"' in html and 'id="tlIdxKind"' in html
              and 'id="tlIdxTrack"' in html
              and "/api/timeline-index" in html
              and "movePlayhead(it.start)" in html
              and "seek(it.start)" in html)
        check("أزرار mutations القائمة لم تُكسر",
              'id="bMutUndo"' in html and 'id="bMutRedo"' in html
              and "syncMut" in html)

        # فهرس: كل العناصر + facets
        code, idx = jhttp(base, "/api/timeline-index")
        ids = [i["id"] for i in idx["items"]]
        check("فهرس: كليبات+طلب تعديل مرتبة زمنيًا",
              code == 200 and idx["total"] == 5
              and ids[0] == "خام-1" and "طلب-تعديل" in ids
              and idx["truncated"] is False, str(idx)[:300])
        check("فهرس: facets أنواع/مسارات بعدّ فعلي",
              {k["kind"]: k["count"] for k in idx["facets"]["kinds"]}
              == {"video": 1, "image": 1, "text": 2,
                  "edit_request": 1}
              and {t["id"]: t["count"]
                   for t in idx["facets"]["tracks"]}
              == {"رئيسي": 1, "تراكب": 1, "كابشن": 2},
              str(idx["facets"])[:300])
        check("فهرس: q_status غير مخترع (None معلن)",
              all(i["q_status"] is None for i in idx["items"])
              and "غير مقاس" in idx["note"])
        # بحث نص كابشن + تطبيع عربي (ة/همزة/تشكيل)
        q = urllib.parse.quote("الطرقه")
        code, idx = jhttp(base, f"/api/timeline-index?q={q}")
        check("فهرس: بحث كابشن مطبّع (الطرقه ← الطرقة)",
              [i["id"] for i in idx["items"]] == ["ك2"]
              and idx["items"][0]["start"] == 2.1, str(idx)[:200])
        q = urllib.parse.quote("لا تفتح الباب")
        code, idx = jhttp(base, f"/api/timeline-index?q={q}")
        check("فهرس: بحث يتجاهل ** في نص الكابشن",
              [i["id"] for i in idx["items"]] == ["ك1"])
        code, idx = jhttp(base, "/api/timeline-index?kind=text")
        check("فهرس: تصفية نوع كليب",
              [i["id"] for i in idx["items"]] == ["ك1", "ك2"])
        code, idx = jhttp(base, "/api/timeline-index?kind=caption")
        check("فهرس: تصفية نوع مسار أيضًا",
              [i["id"] for i in idx["items"]] == ["ك1", "ك2"])
        tr = urllib.parse.quote("تراكب")
        code, idx = jhttp(base, f"/api/timeline-index?track={tr}")
        check("فهرس: تصفية مسار حرفي",
              [i["id"] for i in idx["items"]] == ["باب"]
              and idx["items"][0]["track_kind"] == "video")
        code, idx = jhttp(
            base, "/api/timeline-index?kind=text&track="
            + urllib.parse.quote("رئيسي"))
        check("فهرس: تركيب تصفيات بلا نتائج = قائمة فارغة صريحة",
              code == 200 and idx["total"] == 0 and idx["items"] == [])
        code, idx = jhttp(base, "/api/timeline-index?limit=2")
        check("فهرس: limit يقص مع truncated معلن",
              idx["returned"] == 2 and idx["total"] == 5
              and idx["truncated"] is True)
        for bad in ("limit=0", "limit=2001", "limit=abc"):
            code, err = jhttp(base, f"/api/timeline-index?{bad}")
            check(f"فهرس: {bad} رفض 400", code == 400
                  and "limit" in str(err.get("error", "")), str(err))

        # إنشاء مشروع عبر HTTP ثم تصدير مسجل (مشغّل يكتب نهائيًا)
        code, cr = jhttp(base, "/api/projects",
                         {"name": "مشروع-دائم", "template": "blank"})
        created = cr["created"]
        check("إنشاء: mutations دائم معلن في الرد",
              code == 201 and cr["mutations"]["persistent"] is True
              and cr["mutations"]["history_path"] == hist
              and cr["mutations"]["cap"] == p07.MUTATION_CAP
              and os.path.isfile(hist), str(cr.get("mutations")))
        check("سجل بجانب المشروع ولا tmp متبقٍ (ذرّي)",
              os.path.dirname(hist) == tmp
              and not os.path.exists(hist + ".tmp"))
        with open(hist, encoding="utf-8") as f:
            doc = json.load(f)
        payload = {k: doc[k] for k in
                   ("schema", "cap", "seq", "undo", "redo")}
        check("بصمة السجل تطابق حمولته القانونية",
              doc["fingerprint"]
              == p07.MutationHistory._fingerprint(payload))
        jhttp(base, "/api/projects/switch", {"path": proj})
        final = state.final_path
        check("لا نهائي قبل أول تصدير", not os.path.isfile(final))

        def fake_export(_b):
            os.makedirs(os.path.dirname(final), exist_ok=True)
            with open(final, "wb") as f:
                f.write(b"FIRST-EXPORT")
            return {"ok": True}
        state.export_registered(fake_export)
        code, tl = jhttp(base, "/api/timeline")
        check("قبل الإيقاف: قيدا إنشاء+تصدير قابلان للتراجع",
              tl["mutations"]["undo_count"] == 2
              and tl["mutations"]["can_undo"] is True)
        srv.shutdown()
        srv.server_close()

        # ---- خادم 2 (إعادة تشغيل فعلية): التاريخ باقٍ
        state2 = prog.UiState(proj, out, base_dir=tmp)
        srv, base = serve(state2)
        code, tl = jhttp(base, "/api/timeline")
        check("بعد إعادة التشغيل: mutations باقية من القرص",
              tl["mutations"]["undo_count"] == 2
              and "تصدير" in tl["mutations"]["undo_label"],
              str(tl["mutations"])[:300])
        check("سجل mutations لا يظهر كمشروع في القائمة",
              all("mutations" not in p["file"]
                  for p in tl["projects"]))
        code, mu = jhttp(base, "/api/mutations/undo", {})
        kept = mu.get("preserved_created")
        check("تراجع أول تصدير بعد إعادة التشغيل: نقل لا حذف",
              code == 200 and not os.path.isfile(final)
              and kept and os.path.isfile(kept)
              and open(kept, "rb").read() == b"FIRST-EXPORT",
              str(mu)[:300])
        code, mr = jhttp(base, "/api/mutations/redo", {})
        check("إعادة التصدير تستعيد النهائي المنشأ",
              code == 200 and open(final, "rb").read()
              == b"FIRST-EXPORT")
        code, mu = jhttp(base, "/api/mutations/undo", {})
        code, mu = jhttp(base, "/api/mutations/undo", {})
        check("تراجع الإنشاء بعد إعادة التشغيل يعيد السابق",
              code == 200 and mu.get("action") == "switch_project"
              and mu.get("path") == proj
              and os.path.isfile(created), str(mu)[:300])
        code, mr = jhttp(base, "/api/mutations/redo", {})
        check("إعادة الإنشاء تفعّل المنشأ وملفه باقٍ",
              code == 200 and mr.get("path") == created
              and os.path.isfile(created))
        srv.shutdown()
        srv.server_close()

        # ---- تعديل خارجي على السجل: بصمة تكشف + عزل بلا دهس
        with open(hist, encoding="utf-8") as f:
            tampered = json.load(f)
        tampered["undo"] = []
        with open(hist, "w", encoding="utf-8") as f:
            json.dump(tampered, f, ensure_ascii=False)
        state3 = prog.UiState(proj, out, base_dir=tmp)
        srv, base = serve(state3)
        code, tl = jhttp(base, "/api/timeline")
        quarantined = [n for n in os.listdir(tmp)
                       if ".معزول-" in n]
        check("تعديل خارجي: بصمة تكشف وعزل معلن بلا حذف",
              tl["mutations"]["warning"]
              and "بصمة" in tl["mutations"]["warning"]
              and tl["mutations"]["can_undo"] is False
              and len(quarantined) == 1
              and read_json(os.path.join(
                  tmp, quarantined[0]))["undo"]
              == [], str(tl["mutations"])[:300])
        check("ملف المشروع المنشأ باقٍ بعد كل ذلك",
              os.path.isfile(created))
        srv.shutdown()
        srv.server_close()

        # ---- وحدة: سقف معلن يقص الأقدم ولقطاته فقط
        with tempfile.TemporaryDirectory() as td:
            h = p07.MutationHistory(
                os.path.join(td, "لقطات"),
                history_path=os.path.join(td, "سجل.mutations.json"),
                cap=3)
            fin = os.path.join(td, "نهائي.mp4")
            snaps = []
            for i in range(5):
                tok = h.begin_export(fin)
                with open(fin, "wb") as f:
                    f.write(f"V{i}".encode())
                entry = h.finish_export(tok)
                snaps.append(entry["after"])
            st = h.state()
            check("سقف 3: undo مقصوص للأحدث فقط",
                  st["undo_count"] == 3 and st["cap"] == 3)
            check("لقطات الأقدم المسقَط أُزيلت والأحدث باقية",
                  not os.path.exists(snaps[0])
                  and not os.path.exists(snaps[1])
                  and os.path.isfile(snaps[-1])
                  and os.path.isfile(fin))
            h2 = p07.MutationHistory(
                os.path.join(td, "لقطات"),
                history_path=os.path.join(td, "سجل.mutations.json"),
                cap=3)
            check("إعادة فتح الوحدة: نفس القيود من القرص",
                  h2.state()["undo_count"] == 3
                  and h2.state()["undo_label"] == st["undo_label"])
            # جلسة بلا history_path معلنة غير دائمة (توافق)
            h3 = p07.MutationHistory(os.path.join(td, "لقطات3"))
            check("بلا history_path: persistent=False معلن",
                  h3.state()["persistent"] is False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nفهرس+mutations دائمة: {passed} ناجح، {failed} فاشل")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
