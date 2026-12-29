#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات حدود توسع Prompt 04: بانٍ صالح بالمخطط القائم، قياس فعلي
لتحميل/حفظ/تحرير UiState بتاريخ فارغ وممتلئ، ومنطق الحد العملي.
الأحجام صغيرة هنا للسرعة؛ القياس الكامل المتدرج بأمر الوحدة نفسها.
تشغيل: python3 اختبارات-حدود-توسع-prompt04.py"""
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "scale", os.path.join(HERE, "حدود-توسع-prompt04.py"))
scale = importlib.util.module_from_spec(spec)
sys.modules["scale"] = scale
spec.loader.exec_module(scale)

results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'✓' if cond else '✗'} {name} {detail}")


# 1) الباني: عدد كليبات/مسارات مضبوط وصالح بتحقق المخطط القائم
for n_clips, n_tracks in ((10, 3), (50, 4), (200, 8)):
    data = scale.build_project_dict(n_clips, n_tracks)
    tracks = data["timeline"]["tracks"]
    total = sum(len(t["clips"]) for t in tracks)
    schema = scale.program().runner().schema
    errors = schema.UnifiedProject.from_dict(data).validate()
    check(f"باني {n_clips} كليب/{n_tracks} مسار صالح",
          total == n_clips and len(tracks) == n_tracks and not errors,
          f"total={total} errors={errors[:2]}")

# 2) سقف التاريخ المفترض في القياس = القائم فعليًا
check("UNDO_CAP مطابق لوحدة التحرير القائمة",
      scale.UNDO_CAP == scale.history_mod().UNDO_CAP,
      f"{scale.UNDO_CAP} مقابل {scale.history_mod().UNDO_CAP}")

# 3) قياس فعلي صغير: كل المقاييس موجودة وموجبة والتاريخ أثقل من المشروع
with tempfile.TemporaryDirectory(prefix="prompt04-test-") as tmp:
    row = scale.measure_size(50, 4, os.path.join(tmp, "s50"))
keys = ("load_project_ms", "save_ms", "timeline_view_json_ms",
        "edit_empty_history_ms", "edit_steady_ms",
        "undo_steady_ms", "redo_steady_ms",
        "history_full_write_ms", "history_full_write_via_dumps_ms",
        "delta_write_ms", "edit_projected_delta_history_ms",
        "edit_projected_dumps_fix_ms", "open_with_full_history_ms",
        "load_view_tracemalloc_peak_mb", "json_bytes_indent2",
        "history_file_bytes_full", "timeline_payload_bytes")
check("كل مقاييس القياس موجودة وموجبة",
      all(isinstance(row[k], (int, float)) and row[k] > 0 for k in keys),
      str({k: row[k] for k in keys}))
check("ملف التاريخ الممتلئ أضعاف حجم المشروع الواحد",
      row["history_file_bytes_full"] > 10 * row["json_bytes_compact"],
      f"history={row['history_file_bytes_full']} "
      f"project_compact={row['json_bytes_compact']}")
check("delta منفذة: المستقر عند 50 كليبًا ضمن ميزانية 100ms",
      row["edit_projected_delta_history_ms"] == row["edit_steady_ms"]
      and row["edit_steady_ms"] <= scale.BUDGETS["edit_steady_ms"],
      f"steady={row['edit_steady_ms']}ms "
      f"budget={scale.BUDGETS['edit_steady_ms']}ms")
check("JSON مضغوط أصغر من indent2",
      row["json_bytes_compact"] < row["json_bytes_indent2"],
      f"{row['json_bytes_compact']} < {row['json_bytes_indent2']}")

# 4) منطق الحد العملي على صفوف اصطناعية معروفة العبور
rows = [
    {"clips": 100, "edit_steady_ms": 50.0, "load_project_ms": 10.0,
     "timeline_view_json_ms": 5.0},
    {"clips": 400, "edit_steady_ms": 200.0, "load_project_ms": 40.0,
     "timeline_view_json_ms": 20.0},
]
lim = scale.practical_limit(rows)
check("حد عملي: آخر ناجح وأول فاشل وعبور بينهما",
      lim["largest_measured_passing_clips"] == 100
      and lim["first_measured_failing_clips"] == 400
      and 100 < lim["edit_budget_crossing_clips_estimate"] < 400
      and lim["failing_metrics"][400] == {"edit_steady_ms": 200.0},
      str(lim))

check("undo/redo مستقر عند 50 كليبًا ضمن ميزانية 100ms",
      row["undo_steady_ms"] <= scale.BUDGETS["edit_steady_ms"]
      and row["redo_steady_ms"] <= scale.BUDGETS["edit_steady_ms"],
      f"undo={row['undo_steady_ms']}ms redo={row['redo_steady_ms']}ms")

# 5) إصلاحات العنق المقاس: canonical مضغوط، list_projects، هدف undo
import json as _json
prog = scale.program()
fine = prog.fine_edit_mod()
data200 = scale.build_project_dict(200, 8)
raw = fine._canonical_bytes(data200)
check("autosave canonical مضغوط سطر واحد ويُقرأ كما هو",
      raw.count(b"\n") == 1 and _json.loads(raw) == data200
      and len(raw) < len(_json.dumps(
          data200, ensure_ascii=False, indent=2, sort_keys=True)),
      f"compact={len(raw)}B")
with tempfile.TemporaryDirectory(prefix="prompt04-fix-") as td:
    pp = os.path.join(td, "مشروع.json")
    am = fine.AutosaveManager(pp)
    first = am.save_now(data200, reason="test")
    second = am.save_now(data200, reason="test")
    check("autosave: تكرار بلا تغيير يُتخطى بالبصمة كما قبل",
          not first["skipped"] and second["skipped"]
          and first["sha256"] == second["sha256"],
          f"{first['file']} -> skipped={second['skipped']}")
    with open(pp, "w", encoding="utf-8") as f:
        _json.dump(scale.build_project_dict(50, 4), f,
                   ensure_ascii=False, indent=2)
    # ملف تاريخ مزيف بمخطط موحد: لا يُدرج مشروعًا أبدًا
    fake = scale.build_project_dict(10, 3)
    fake["name"] = "مزيف-تاريخ"
    with open(os.path.join(td, "مزيف.history.json"), "w",
              encoding="utf-8") as f:
        _json.dump(fake, f, ensure_ascii=False)
    kw = dict(base_dir=td, projects_dir=td,
              diag_notes_path=os.path.join(td, "تشخيص.json"),
              legacy_notes_path=os.path.join(td, "قديم.json"),
              legacy_project_path=os.path.join(td, "قديم-مشروع.json"))
    st = prog.UiState(pp, os.path.join(td, "ناتج"), **kw)
    listed = st.list_projects()
    check("list_projects: *.history.json لا يُدرج والنشط مرة واحدة",
          all(not p["file"].endswith(".history.json") for p in listed)
          and [p["path"] for p in listed].count(
              os.path.abspath(pp)) == 1,
          str([p["file"] for p in listed]))
    # undo/redo فعلي بعد الإصلاحات يطابق الحالة قبل/بعد حرفيًا
    snap0 = st.project.to_dict()
    st.edit({"op": "move", "clip_id": "كليب-49", "start": 90000.0})
    snap1 = st.project.to_dict()
    st.edit({"op": "undo"})
    ok_undo = st.project.to_dict() == snap0
    st.edit({"op": "redo"})
    check("UiState undo/redo بعد إصلاح الهدف يطابق اللقطات",
          ok_undo and st.project.to_dict() == snap1)

# undo_step/redo_step بهدف peek جاهز = بلا هدف، وبصمة أخيرة صحيحة
adv = scale.history_mod()
with tempfile.TemporaryDirectory(prefix="prompt04-hist-") as td:
    pp = os.path.join(td, "مشروع.json")
    h = adv.PersistentHistory(pp, cap=50)
    a = {"name": "أ", "v": [1, 2, 3]}
    b = {"name": "ب", "v": [1, 9, 3]}
    h.push(a, b)
    target = h.peek_undo(b)
    got = h.undo_step(b, target=target)
    ok = got == a and h.last_hash == adv._hash_dict(a) and h.can_redo
    target = h.peek_redo(a)
    got = h.redo_step(a, target=target)
    check("undo/redo_step بهدف peek: حالة وبصمة مطابقتان",
          ok and got == b and h.last_hash == adv._hash_dict(b)
          and h.matches(b))

# 6) عبور 2000: تسلسل canonical واحد للحفظ الرئيسي+autosave،
# validate مرة، timeline بلا إعادة — والعقود كما هي
check("canonical check_circular=False بايتات مطابقة للصيغة القائمة",
      fine._canonical_bytes(data200) == (_json.dumps(
          data200, ensure_ascii=False, sort_keys=True) + "\n"
      ).encode("utf-8"))
_cyc = {}
_cyc["self"] = _cyc
try:
    fine._canonical_bytes(_cyc)
    _cyc_ok = False
except ValueError:
    _cyc_ok = True
check("canonical دورة ترفع ValueError كما قبل", _cyc_ok)
with tempfile.TemporaryDirectory(prefix="prompt04-save-") as td:
    pp = os.path.join(td, "مشروع.json")
    with open(pp, "w", encoding="utf-8") as f:
        _json.dump(data200, f, ensure_ascii=False, indent=2)
    kw = dict(base_dir=td, projects_dir=td,
              diag_notes_path=os.path.join(td, "تشخيص.json"),
              legacy_notes_path=os.path.join(td, "قديم.json"),
              legacy_project_path=os.path.join(td, "قديم-مشروع.json"))
    st = prog.UiState(pp, os.path.join(td, "ناتج"), **kw)
    before_bytes = open(pp, "rb").read()
    snap0 = st.project.to_dict()
    r = st.edit({"op": "move", "clip_id": "كليب-199", "start": 90000.0})
    main_bytes = open(pp, "rb").read()
    snap1 = st.project.to_dict()
    check("حفظ رئيسي canonical سطر واحد يُقرأ = حالة المشروع",
          main_bytes.count(b"\n") == 1
          and _json.loads(main_bytes) == snap1
          and main_bytes == fine._canonical_bytes(snap1))
    check(".bak = بايتات الملف قبل التحرير حرفيًا",
          open(pp + ".bak", "rb").read() == before_bytes)
    am = fine.AutosaveManager(pp)
    listing = am.list_snapshots(verify=True)
    latest = listing["snapshots"][0] if listing["snapshots"] else {}
    check("لقطة autosave = بايتات الحفظ الرئيسي وبصمتها سليمة",
          latest.get("ok") is True
          and open(latest["path"], "rb").read() == main_bytes,
          str({k: latest.get(k) for k in ("ok", "file", "sha256")}))
    check("رد التحرير timeline validation_errors فارغة بلا إعادة تحقق",
          r["timeline"]["validation_errors"] == []
          and prog.timeline_view(st.project)["validation_errors"] == []
          and prog.timeline_view(
              st.project, validation_errors=["x"])["validation_errors"]
          == ["x"])
    st.edit({"op": "undo"})
    check("undo بعد الحفظ المضغوط يعيد الحالة والملف حرفيًا",
          st.project.to_dict() == snap0
          and _json.loads(open(pp, "rb").read()) == snap0)
    st.edit({"op": "redo"})
    check("redo يعيد حالة ما بعد التحرير والملف حرفيًا",
          st.project.to_dict() == snap1
          and open(pp, "rb").read() == main_bytes)
    # _save_atomic بلا payload: تحقق كامل قبل لمس .bak/الملف
    bak_before = open(pp + ".bak", "rb").read()
    st.project.name = "  "
    try:
        st._save_atomic()
        _rej = False
    except ValueError:
        _rej = True
    st.project.name = snap1["name"]
    check("_save_atomic غير صالح يرفض ولا يلمس الملف/.bak",
          _rej and open(pp, "rb").read() == main_bytes
          and open(pp + ".bak", "rb").read() == bak_before)
    # save_now بمسار موثوق: payload جاهز + dedup بالبصمة كما قبل
    payload = fine._canonical_bytes(snap1)
    again = am.save_now(snap1, reason="test", _payload=payload,
                        _prevalidated=True)
    check("autosave _payload/_prevalidated dedup يطابق البصمة القائمة",
          again["skipped"] and again["sha256"] == latest["sha256"])
    try:
        am.save_now(snap1, _payload="ليس بايتات", _prevalidated=True)
        _bad = False
    except ValueError:
        _bad = True
    check("autosave _payload غير بايتات يُرفض صراحة", _bad)

print(f"\n{sum(results)}/{len(results)} ناجح")
sys.exit(0 if all(results) else 1)
