#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
حدود-توسع-prompt04.py — Prompt 04: حد توسع مقاس برقم لا ادعاء.

قياس فعلي على النموذج القائم كما هو (بلا لمس برنامج.py):
  UnifiedProject (دمج-موحد/أ/مخطط-موحد.py) + Timeline/Track/Clip
  (تحسين-مكتبة/أ) + load_project/timeline_view/UiState.edit من
  برنامج.py نفسه محمّلًا قراءةً وتنفيذًا في مجلد مؤقت.

مشاريع مركبة متدرجة (افتراضي 50/200/1000/2500/5000 كليب على
4/8/16/24/32 مسارًا، مزيج فيديو/كابشن/صوت/صورة ومنحنيات غراف
لـ10% من الكليبات) ويُقاس لكل حجم (وسيط تكرارات):
  تحميل: load_project كاملًا (JSON+from_dict+استشارة قواعد منزل)
         وتفكيكه from_dict/validate/to_dict.
  حفظ:   UnifiedProject.save (validate + JSON indent=2 ذرّي).
  عرض:   timeline_view + تسلسل JSON لحمولة الواجهة.
  تحرير: UiState.edit move حقيقي — دورة كاملة كما في الواجهة:
         لقطة before + validate + نسخة .bak + save + autosave
         كامل + دفع تاريخ undo دائم + timeline_view في الرد.
         يُقاس بتاريخ فارغ وبعد امتلاء التاريخ (49 لقطة سابقة،
         سقف UNDO_CAP=50) لأن كل تحرير يعيد كتابة ملف تاريخ يحمل
         حتى 50 نسخة كاملة من المشروع — مرشح الحد الحقيقي.
  ذاكرة: tracemalloc ذروة (load+timeline_view) وRSS قبل/بعد فتح
         UiState بتاريخ ممتلئ، وحجم JSON/التاريخ بالبايت.
  مكونات: زمن كتابة التاريخ وحده وautosave وحده وحفظ مضغوط
         (بلا indent) — لتبرير اقتراح الرفع برقم لا رأي.

الحد العملي = أكبر حجم مقاس يجتاز ميزانيات معلنة (تحرير ≤100ms
تفاعلي، تحميل ≤1000ms) والحجم التالي المقاس يفشل؛ نقطة العبور
بينهما تقدير استيفاء log-log معلّم كتقدير لا قياس.

تاريخ delta نُفّذ في البرنامج (PersistentHistory دلتا + dumps-ثم-
كتابة): دورة التحرير المستقرة المقاسة هي نفسها دورة delta المنفذة،
وحقول edit_projected_* تحملها كما هي (لا إسقاط بعد التنفيذ)؛
كتابة التاريخ الكامل تبقى مقاسة مرجعًا لكلفة الصيغة القديمة.
ملف التاريخ المزروع هنا بصيغة اللقطات القديمة عمدًا: فتحه يقيس
هجرة مرة واحدة، وأول تحرير يحوّل الملف لدلتا صغيرة.
undo/redo يُقاسان أيضًا دورة كاملة عبر UiState.edit بعد التحرير
المستقر (وسيط 3 أزواج undo ثم redo تعيد الحالة نفسها) بنفس
ميزانية ≤100ms التفاعلية للمقارنة، لا كبوابة في practical_limit.
إصلاحات مقاسة لاحقة: autosave canonical مضغوط+sort_keys بدل
indent=2، وlist_projects يتخطى *.history.json والمسجلة، وundo
بلا إعادة بناء الهدف/deepcopy مزدوج — الأرقام قبل/بعد في تقرير
الجولة، وبقاء >100ms عند 2000 كليب حد مقاس معلن لا ادعاء عبور.

حدود: مركّب لا مشروع راوٍ حقيقي؛ قرص/ذاكرة هذا الجهاز فقط؛
لا رندر ولا واجهة متصفح (timeline_view خادمي فقط)؛ أزمنة fsync
على قرص افتراضي قد لا تشبه قرص المستخدم.
"""
from __future__ import annotations
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json

import copy
import gc
import importlib.util
import json
import math
import os
import shutil
import statistics
import sys
import tempfile
import time
import tracemalloc

VERSION = "prompt04-scale-limits/1"
HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)

DEFAULT_SIZES = ((10, 3), (25, 4), (50, 4), (200, 8), (1000, 16),
                 (2500, 24), (5000, 32))
BUDGETS = {"edit_steady_ms": 100.0, "load_project_ms": 1000.0,
           "timeline_view_json_ms": 100.0}
UNDO_CAP = 50  # وحدة-تحرير-متقدم.UND0_CAP القائم (يُتحقق منه بالاختبار)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_program = None
_history_mod = None


def program():
    global _program
    if _program is None:
        _program = _load("prompt04_program", os.path.join(HERE, "برنامج.py"))
    return _program


def history_mod():
    global _history_mod
    if _history_mod is None:
        _history_mod = _load("prompt04_history",
                             os.path.join(HERE, "وحدة-تحرير-متقدم.py"))
    return _history_mod


# ------------------------------------------------------------ مشروع مركب
def build_project_dict(n_clips: int, n_tracks: int) -> dict:
    """مشروع موحّد صالح بمزيج واقعي، حتمي تمامًا بلا عشوائية."""
    if n_clips < 1 or n_tracks < 1:
        raise ValueError("n_clips/n_tracks يجب أن يكونا موجبين")
    # توزيع مسارات: فيديو غالب، كابشن، صوت
    kinds = []
    for i in range(n_tracks):
        kinds.append("caption" if i % 4 == 3 else
                     "audio" if i % 4 == 2 else "video")
    tracks = [{"id": f"مسار-{i}", "kind": k, "z_order": i * 10,
               "muted": False, "hidden": False, "clips": []}
              for i, k in enumerate(kinds)]
    cursors = [0.0] * n_tracks
    graph_curves = {}
    for i in range(n_clips):
        ti = i % n_tracks
        kind = kinds[ti]
        start = cursors[ti]
        dur = 2.0
        cursors[ti] = start + dur
        cid = f"كليب-{i}"
        if kind == "caption":
            clip = {"id": cid, "kind": "text", "source": "",
                    "timeline_start": start, "source_in": 0.0,
                    "source_out": None, "duration": dur,
                    "text": f"جملة كابشن رقم {i} من قصة الراوي",
                    "opacity": 1.0, "gain_db": 0.0, "scale": 1.0}
        elif kind == "audio":
            clip = {"id": cid, "kind": "audio",
                    "source": f"صوت/مقطع-{i % 37}.wav",
                    "timeline_start": start, "source_in": float(i % 60),
                    "source_out": float(i % 60) + dur, "duration": dur,
                    "text": "", "opacity": 1.0, "gain_db": -3.0,
                    "scale": 1.0}
        elif i % 20 == 19:
            clip = {"id": cid, "kind": "image",
                    "source": f"صور/بطاقة-{i % 23}.png",
                    "timeline_start": start, "source_in": 0.0,
                    "source_out": None, "duration": dur, "text": "",
                    "opacity": 0.96, "gain_db": 0.0, "scale": 0.62}
        else:
            clip = {"id": cid, "kind": "video",
                    "source": f"خام/لقطة-{i % 41}.mp4",
                    "timeline_start": start, "source_in": float(i % 90),
                    "source_out": float(i % 90) + dur, "duration": dur,
                    "text": "", "opacity": 1.0, "gain_db": 0.0,
                    "scale": 1.0}
        tracks[ti]["clips"].append(clip)
        if i % 10 == 0:
            graph_curves[cid] = {"scale": {
                "property": "scale",
                "points": [{"t": 0.0, "value": 1.0, "interp": "bezier"},
                           {"t": dur, "value": 1.08, "interp": "bezier"}]}}
    return {
        "schema": "story-nox-unified/2", "name": f"قياس-توسع-{n_clips}",
        "timeline": {"width": 720, "height": 1280, "fps": 24,
                     "tracks": tracks},
        "style": "horror_cold", "captions": {"font_scale": 1.0},
        "audio": {}, "export": {"targets": ["draft"]}, "notes": [],
        "broll": [], "house_spec": {"graph_curves": graph_curves},
        "edit_requests": [], "approvals": {},
        "provenance": {"converted_from": "prompt04-benchmark",
                       "warnings": []},
    }


# ------------------------------------------------------------ أدوات قياس
def _median_ms(fn, repeats: int) -> float:
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000.0)
    return round(statistics.median(times), 3)


def _rss_mb() -> float:
    with open("/proc/self/status", encoding="utf-8") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) / 1024.0
    return float("nan")


def _write_json_fsync(path: str, data) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def measure_size(n_clips: int, n_tracks: int, workdir: str) -> dict:
    prog = program()
    schema = prog.runner().schema
    data = build_project_dict(n_clips, n_tracks)
    repeats = 5 if n_clips <= 1000 else 3
    os.makedirs(workdir, exist_ok=True)
    project_path = os.path.join(workdir, "مشروع.json")
    with open(project_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    json_bytes = os.path.getsize(project_path)
    compact = json.dumps(data, ensure_ascii=False).encode("utf-8")

    project = schema.UnifiedProject.from_dict(copy.deepcopy(data))
    errors = project.validate()
    if errors:
        raise ValueError(f"مشروع القياس غير صالح عند {n_clips}: {errors[:3]}")

    out = {"clips": n_clips, "tracks": n_tracks,
           "json_bytes_indent2": json_bytes,
           "json_bytes_compact": len(compact),
           "timeline_duration_s": round(project.timeline.duration, 1)}

    out["from_dict_ms"] = _median_ms(
        lambda: schema.UnifiedProject.from_dict(copy.deepcopy(data)), repeats)
    out["validate_ms"] = _median_ms(project.validate, repeats)
    out["to_dict_ms"] = _median_ms(project.to_dict, repeats)
    out["json_dumps_indent2_ms"] = _median_ms(
        lambda: json.dumps(data, ensure_ascii=False, indent=2), repeats)
    out["json_dumps_compact_ms"] = _median_ms(
        lambda: json.dumps(data, ensure_ascii=False), repeats)
    out["load_project_ms"] = _median_ms(
        lambda: prog.load_project(project_path), repeats)
    out["save_ms"] = _median_ms(lambda: project.save(project_path), repeats)

    def _view_json():
        return json.dumps(prog.timeline_view(project), ensure_ascii=False)
    out["timeline_view_json_ms"] = _median_ms(_view_json, repeats)
    out["timeline_payload_bytes"] = len(_view_json().encode("utf-8"))

    last_id = f"كليب-{n_clips - 1}"
    out["find_clip_last_ms"] = _median_ms(
        lambda: project.timeline.find_clip(last_id), repeats * 4)
    mid_t = project.timeline.duration / 2.0
    out["clips_at_mid_ms"] = _median_ms(
        lambda: project.timeline.clips_at(mid_t), repeats * 4)

    # ذاكرة: ذروة tracemalloc لتحميل + عرض
    gc.collect()
    tracemalloc.start()
    loaded, _, _ = prog.load_project(project_path)
    _ = prog.timeline_view(loaded)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    out["load_view_tracemalloc_peak_mb"] = round(peak / 1e6, 2)
    del loaded

    # تحرير حقيقي عبر UiState: تاريخ فارغ ثم ممتلئ (حالة مستقرة)
    def make_state():
        return prog.UiState(
            project_path, os.path.join(workdir, "ناتج"),
            base_dir=workdir, projects_dir=workdir,
            diag_notes_path=os.path.join(workdir, "تشخيص.json"),
            legacy_notes_path=os.path.join(workdir, "قديم.json"),
            legacy_project_path=os.path.join(workdir, "قديم-مشروع.json"))

    state = make_state()
    starts = [100000.0, 100002.0]
    edit_times = []
    for i in range(3):
        t0 = time.perf_counter()
        state.edit({"op": "move", "clip_id": last_id,
                    "start": starts[i % 2]})
        edit_times.append((time.perf_counter() - t0) * 1000.0)
    out["edit_empty_history_ms"] = round(statistics.median(edit_times), 3)
    del state

    # املأ التاريخ بـ49 لقطة كما بعد 49 تحريرًا، ثم افتح من جديد
    hist = history_mod()
    current = read_json(project_path)
    history_path = project_path + ".history.json"
    _write_json_fsync(history_path, {
        "schema": hist.HISTORY_SCHEMA, "project": project_path,
        "undo": [copy.deepcopy(current) for _ in range(UNDO_CAP - 1)],
        "redo": [], "last_hash": hist._hash_dict(current),
        "cap": UNDO_CAP})
    out["history_file_bytes_full"] = os.path.getsize(history_path)

    gc.collect()
    rss_before = _rss_mb()
    t0 = time.perf_counter()
    state = make_state()
    out["open_with_full_history_ms"] = round(
        (time.perf_counter() - t0) * 1000.0, 3)
    out["rss_delta_full_history_mb"] = round(_rss_mb() - rss_before, 1)

    edit_times = []
    for i in range(3):
        t0 = time.perf_counter()
        state.edit({"op": "move", "clip_id": last_id,
                    "start": starts[(i + 1) % 2]})
        edit_times.append((time.perf_counter() - t0) * 1000.0)
    out["edit_steady_ms"] = round(statistics.median(edit_times), 3)
    # undo/redo دورة كاملة (peek+restore+validate+save+history+
    # timeline) بتاريخ دلتا ممتلئ: 3 أزواج تعيد الحالة نفسها
    undo_times, redo_times = [], []
    for _ in range(3):
        t0 = time.perf_counter()
        state.edit({"op": "undo"})
        undo_times.append((time.perf_counter() - t0) * 1000.0)
        t0 = time.perf_counter()
        state.edit({"op": "redo"})
        redo_times.append((time.perf_counter() - t0) * 1000.0)
    out["undo_steady_ms"] = round(statistics.median(undo_times), 3)
    out["redo_steady_ms"] = round(statistics.median(redo_times), 3)
    # timeline() في رد كل تحرير يستدعي list_projects؛ يتخطى الآن
    # *.history.json والمسجلة فيقرأ بقية *.json فقط
    out["list_projects_ms"] = _median_ms(state.list_projects, repeats)
    del state
    gc.collect()
    # autosave canonical مضغوط+sort_keys كل تحرير (كان indent=2)
    fine = prog.fine_edit_mod()
    out["autosave_canonical_ms"] = _median_ms(
        lambda: fine._canonical_bytes(current), repeats)

    # مكونات للتبرير: كتابة تاريخ ممتلئ وحده، وdelta صغيرة وحدها
    full_history = {"schema": hist.HISTORY_SCHEMA, "project": project_path,
                    "undo": [current] * UNDO_CAP, "redo": [],
                    "last_hash": "x", "cap": UNDO_CAP}
    probe_path = os.path.join(workdir, "مسبار.json")
    out["history_full_write_ms"] = _median_ms(
        lambda: _write_json_fsync(probe_path, full_history), repeats)
    delta = {"op": "move", "clip_id": last_id, "start": 1.0,
             "prev_start": 2.0}
    out["delta_write_ms"] = _median_ms(
        lambda: _write_json_fsync(probe_path, delta), repeats)
    # نفس ملف التاريخ الكامل لكن تسلسل لسلسلة ثم كتابة واحدة + fsync
    # (PersistentHistory._save القائم يستخدم json.dump متدفقًا لملف
    # نصي: كتابات صغيرة كثيرة — الفرق مقاس هنا لا مفترض)
    def _write_via_dumps():
        payload = json.dumps(full_history, ensure_ascii=False)
        tmp = probe_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, probe_path)
    out["history_full_write_via_dumps_ms"] = _median_ms(
        _write_via_dumps, repeats)
    # delta وdumps-ثم-كتابة منفذان فعليًا: المستقر المقاس هو الناتج
    out["edit_projected_delta_history_ms"] = out["edit_steady_ms"]
    out["edit_projected_dumps_fix_ms"] = out["edit_steady_ms"]
    return out


def practical_limit(rows: list[dict], budgets: dict = BUDGETS) -> dict:
    """أكبر حجم مقاس يجتاز الميزانيات + عبور مستوفى معلّم كتقدير."""
    def passes(r):
        return all(r[k] <= v for k, v in budgets.items())
    passing = [r for r in rows if passes(r)]
    failing = [r for r in rows if not passes(r)]
    result = {"budgets": budgets,
              "largest_measured_passing_clips":
                  passing[-1]["clips"] if passing else None,
              "first_measured_failing_clips":
                  failing[0]["clips"] if failing else None,
              "failing_metrics": {
                  r["clips"]: {k: r[k] for k, v in budgets.items()
                               if r[k] > v} for r in failing}}
    # استيفاء log-log لعبور ميزانية التحرير بين آخر ناجح وأول فاشل بها
    key = "edit_steady_ms"
    below = [r for r in rows if r[key] <= budgets[key]]
    above = [r for r in rows if r[key] > budgets[key]]
    if below and above:
        a, b = below[-1], above[0]
        frac = ((math.log(budgets[key]) - math.log(a[key]))
                / (math.log(b[key]) - math.log(a[key])))
        crossing = math.exp(math.log(a["clips"])
                            + frac * (math.log(b["clips"])
                                      - math.log(a["clips"])))
        result["edit_budget_crossing_clips_estimate"] = round(crossing)
        result["crossing_note"] = ("تقدير استيفاء log-log بين نقطتين "
                                   "مقاستين، ليس قياسًا مباشرًا")
    return result


def run_benchmark(sizes=DEFAULT_SIZES) -> dict:
    rows = []
    with tempfile.TemporaryDirectory(prefix="prompt04-") as tmp:
        for n_clips, n_tracks in sizes:
            rows.append(measure_size(
                n_clips, n_tracks, os.path.join(tmp, f"s{n_clips}")))
    return {"version": VERSION, "rows": rows,
            "limit": practical_limit(rows),
            "machine": {"cpus": os.cpu_count(),
                        "python": sys.version.split()[0]}}


def format_report(result: dict) -> str:
    cols = [("clips", "كليب"), ("tracks", "مسار"),
            ("json_bytes_indent2", "JSON بايت"),
            ("load_project_ms", "تحميل ms"), ("save_ms", "حفظ ms"),
            ("timeline_view_json_ms", "عرض ms"),
            ("edit_empty_history_ms", "تحرير فارغ ms"),
            ("edit_steady_ms", "تحرير مستقر ms"),
            ("history_file_bytes_full", "تاريخ بايت"),
            ("load_view_tracemalloc_peak_mb", "ذاكرة MB"),
            ("rss_delta_full_history_mb", "RSS تاريخ MB")]
    lines = ["حدود توسع Prompt 04 — قياس فعلي على النموذج القائم",
             " | ".join(h for _, h in cols)]
    for r in result["rows"]:
        lines.append(" | ".join(str(r[k]) for k, _ in cols))
    lim = result["limit"]
    lines += ["",
              f"ميزانيات: {lim['budgets']}",
              f"أكبر حجم مقاس ناجح: {lim['largest_measured_passing_clips']} "
              f"كليب؛ أول فاشل مقاس: {lim['first_measured_failing_clips']}",
              f"مقاييس فاشلة: {lim['failing_metrics']}"]
    if "edit_budget_crossing_clips_estimate" in lim:
        lines.append(f"عبور ميزانية التحرير ≈"
                     f"{lim['edit_budget_crossing_clips_estimate']} كليب "
                     f"({lim['crossing_note']})")
    for r in result["rows"]:
        lines.append(
            f"[{r['clips']}] مكونات: validate={r['validate_ms']}ms "
            f"to_dict={r['to_dict_ms']}ms from_dict={r['from_dict_ms']}ms "
            f"كتابة-تاريخ-كامل={r['history_full_write_ms']}ms "
            f"عبر-dumps={r['history_full_write_via_dumps_ms']}ms "
            f"delta={r['delta_write_ms']}ms "
            f"تحرير-delta-منفذ={r['edit_projected_delta_history_ms']}ms "
            f"تحرير-dumps-منفذ={r['edit_projected_dumps_fix_ms']}ms "
            f"undo-مستقر={r.get('undo_steady_ms')}ms "
            f"redo-مستقر={r.get('redo_steady_ms')}ms "
            f"فتح-بتاريخ={r['open_with_full_history_ms']}ms "
            f"list_projects={r.get('list_projects_ms')}ms "
            f"canonical-autosave={r.get('autosave_canonical_ms')}ms "
            f"find_last={r['find_clip_last_ms']}ms "
            f"clips_at={r['clips_at_mid_ms']}ms "
            f"حمولة-عرض={r['timeline_payload_bytes']}بايت "
            f"JSON-مضغوط={r['json_bytes_compact']}بايت/"
            f"{r['json_dumps_compact_ms']}ms مقابل indent2="
            f"{r['json_bytes_indent2']}بايت/{r['json_dumps_indent2_ms']}ms")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="قياس حدود توسع Prompt 04")
    p.add_argument("--sizes", default=None,
                   help="مثال 50:4,200:8,1000:16 (افتراضي متدرج كامل)")
    p.add_argument("--json-out", default=None)
    a = p.parse_args()
    sizes = DEFAULT_SIZES
    if a.sizes:
        sizes = tuple(tuple(int(x) for x in part.split(":"))
                      for part in a.sizes.split(","))
    result = run_benchmark(sizes)
    print(format_report(result), end="")
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        print(f"JSON: {a.json_out}")
