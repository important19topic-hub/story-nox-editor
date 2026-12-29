#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة التحرير المتقدم (أ): split/إضافة من ملف/نص كابشن/نقل
بين المسارات/undo-redo دائم — على نسخة مؤقتة من عينة/مشروع-عينة.json
عبر UiState القائم في البرنامج-النهائي/برنامج.py نفسه (محاكاة الدمج
الموصوف في دمج.txt حرفيًا: apply_edit_op ثم _commit القائم)، مع
فحص تراجع عن العمليات القائمة move/trim/reorder/delete/undo/redo.
لا يُعدَّل برنامج.py ولا العينة؛ يُتحقق ببصمة قبل/بعد.
التشغيل: python3 اختبارات-تحرير-متقدم.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
FINAL = os.path.join(STUDIO, "البرنامج-النهائي", "برنامج.py")
SAMPLE = os.path.join(HERE, "عينة")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


adv = load("adv_edit", os.path.join(HERE, "وحدة-تحرير-متقدم.py"))
prog = load("final_program_adv", FINAL)

passed = failed = 0
results = []


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    results.append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


def clip_of(project, clip_id):
    f = project.timeline.find_clip(clip_id)
    return f[1] if f else None


def track_of(project, clip_id):
    f = project.timeline.find_clip(clip_id)
    return f[0].id if f else None


# --- محاكاة الدمج كما في دمج.txt: عملية جديدة تمر على _commit القائم ---
def edit_new(state, hist, body):
    before = state.project.to_dict()
    try:
        detail = adv.apply_edit_op(state.project, body,
                                   base_dir=state.base_dir)
    except ValueError:
        state._restore(before)          # نفس استعادة UiState.edit القائمة
        raise
    out = state._commit(before, body["op"], detail)
    hist.push(before, after=state.project.to_dict())
    return out


def undo_persistent(state, hist):
    target = hist.undo_step(state.project.to_dict())
    if target is None:
        raise ValueError("لا شيء للتراجع عنه")
    state._restore(target)
    state._save_atomic()
    return target


def redo_persistent(state, hist):
    target = hist.redo_step(state.project.to_dict())
    if target is None:
        raise ValueError("لا شيء لإعادته")
    state._restore(target)
    state._save_atomic()
    return target


def raises(fn):
    try:
        fn()
        return False
    except ValueError:
        return True


hash_final_before = md5(FINAL)
hash_sample_before = md5(os.path.join(SAMPLE, "مشروع-عينة.json"))
tmp = tempfile.mkdtemp(prefix="adv-edit-")
try:
    work = os.path.join(tmp, "عمل")
    shutil.copytree(SAMPLE, work)
    # مسار كابشن ثانٍ بكليب متداخل زمنيًا مع ك1 لاختبار رفض validate
    ppath = os.path.join(work, "مشروع-عينة.json")
    data = read_json(ppath)
    data["timeline"]["tracks"].append(
        {"id": "كابشن-2", "kind": "caption", "z_order": 21, "muted": False,
         "hidden": False, "clips": [
             {"id": "ك3", "kind": "text", "source": "", "timeline_start": 0.5,
              "source_in": 0.0, "source_out": None, "duration": 1.0,
              "text": "نص متداخل", "opacity": 1.0, "gain_db": 0.0,
              "scale": 1.0}]})
    json.dump(data, open(ppath, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    state = prog.UiState(ppath, os.path.join(tmp, "ناتج"), base_dir=work)
    hist = adv.PersistentHistory(ppath)
    check("عينة صالحة عند الفتح", state.project.validate() == [],
          state.project.validate())
    check("تاريخ دائم فارغ ابتداءً", not hist.can_undo and not hist.can_redo)

    # ---------------------------------------------------------- ffprobe
    info = adv.probe_media(os.path.join(work, "مقطع-مضاف.mp4"))
    check("ffprobe: فيديو مضاف مدته 2ث", info["kind"] == "video"
          and abs(info["duration"] - 2.0) < 0.05 and info["has_audio"], info)
    info_a = adv.probe_media(os.path.join(work, "صوت-مضاف.wav"))
    check("ffprobe: صوت مضاف 1.5ث", info_a["kind"] == "audio"
          and abs(info_a["duration"] - 1.5) < 0.05, info_a)
    info_i = adv.probe_media(os.path.join(work, "صورة-مضافة.png"))
    check("ffprobe: صورة بلا مدة", info_i["kind"] == "image"
          and info_i["duration"] is None, info_i)
    check("ffprobe: ملف غائب يُرفض",
          raises(lambda: adv.probe_media(os.path.join(work, "لا-يوجد.mp4"))))
    fake = os.path.join(work, "زائف.mp4")
    open(fake, "w").write("ليس فيديو")
    check("ffprobe: ملف زائف يُرفض", raises(lambda: adv.probe_media(fake)))

    # ---------------------------------------------------------- split
    out = edit_new(state, hist, {"op": "split", "clip_id": "خام-1", "at": 1.5})
    a, b = clip_of(state.project, "خام-1"), clip_of(state.project, "خام-1-ب")
    check("split فيديو: شطران متلاصقان 1.5+2.5",
          a and b and a.duration == 1.5 and b.duration == 2.5
          and b.timeline_start == 1.5, out)
    check("split فيديو: مصدر متصل source_in/out",
          a.source_out == 1.5 and b.source_in == 1.5 and b.source_out == 4.0)
    check("split: حُفظ على القرص",
          clip_of(prog.load_project(ppath)[0], "خام-1-ب") is not None)
    check("split عند حافة يُرفض",
          raises(lambda: edit_new(state, hist,
                                  {"op": "split", "clip_id": "خام-1",
                                   "at": 0.05})))
    check("split خارج الكليب يُرفض وبقي المشروع كما كان",
          raises(lambda: edit_new(state, hist,
                                  {"op": "split", "clip_id": "خام-1",
                                   "at": 9.0}))
          and clip_of(state.project, "خام-1").duration == 1.5)
    out = edit_new(state, hist, {"op": "split", "clip_id": "ك1", "at": 1.05})
    k1, k1b = clip_of(state.project, "ك1"), clip_of(state.project, "ك1-ب")
    check("split كابشن: نص مقسوم بالكلمات تناسبيًا",
          k1.text == "لا تفتح" and k1b.text == "**الباب** أبدًا"
          and abs(k1.duration + k1b.duration - 1.7) < 0.001, out)

    # ------------------------------------------------- إضافة كليب من ملف
    out = edit_new(state, hist, {"op": "add_clip", "source": "مقطع-مضاف.mp4",
                                 "track_id": "تراكب", "start": 0.0})
    added = clip_of(state.project, "مقطع-مضاف")
    check("add_clip فيديو: أُضيف بمدة ffprobe على تراكب",
          added and added.duration == 2.0 and added.source_out == 2.0
          and track_of(state.project, "مقطع-مضاف") == "تراكب", out)
    out = edit_new(state, hist, {"op": "add_clip", "source": "صوت-مضاف.wav"})
    check("add_clip صوت: اختار مسار صوت تلقائيًا بمدة 1.5",
          track_of(state.project, "صوت-مضاف") == "صوت"
          and clip_of(state.project, "صوت-مضاف").duration == 1.5, out)
    out = edit_new(state, hist, {"op": "add_clip", "source": "صورة-مضافة.png",
                                 "track_id": "تراكب", "duration": 1.2})
    img = clip_of(state.project, "صورة-مضافة")
    check("add_clip صورة: مدة عرض معطاة وإلحاق بعد آخر كليب",
          img and img.kind == "image" and img.duration == 1.2
          and img.timeline_start == 2.0, out)
    check("add_clip ملف غائب يُرفض",
          raises(lambda: edit_new(state, hist,
                                  {"op": "add_clip", "source": "غائب.mp4"})))
    check("add_clip مدة تتجاوز الملف تُرفض",
          raises(lambda: edit_new(state, hist,
                                  {"op": "add_clip",
                                   "source": "مقطع-مضاف.mp4",
                                   "duration": 99})))
    check("add_clip نوع مخالف للمسار يُرفض (صوت على فيديو)",
          raises(lambda: edit_new(state, hist,
                                  {"op": "add_clip", "source": "صوت-مضاف.wav",
                                   "track_id": "رئيسي", "clip_id": "صوت-خاطئ"}))
          and clip_of(state.project, "صوت-خاطئ") is None)

    # ------------------------------------------------- تحرير نص كابشن
    out = edit_new(state, hist, {"op": "caption_text", "clip_id": "ك2",
                                 "text": "  **الطرقة** تعرف اسمك أنت  "})
    check("caption_text: حُرّر وجُرّد وحُفظ",
          clip_of(state.project, "ك2").text == "**الطرقة** تعرف اسمك أنت"
          and clip_of(prog.load_project(ppath)[0], "ك2").text
          == "**الطرقة** تعرف اسمك أنت", out)
    check("caption_text فارغ يُرفض",
          raises(lambda: edit_new(state, hist,
                                  {"op": "caption_text", "clip_id": "ك2",
                                   "text": "   "})))
    check("caption_text على كليب فيديو يُرفض",
          raises(lambda: edit_new(state, hist,
                                  {"op": "caption_text", "clip_id": "خام-1",
                                   "text": "نص"})))

    # ------------------------------------------------- نقل بين المسارات
    out = edit_new(state, hist, {"op": "move_track", "clip_id": "مقطع-مضاف",
                                 "track_id": "رئيسي", "start": 4.0})
    check("move_track: فيديو من تراكب إلى رئيسي عند 4ث",
          track_of(state.project, "مقطع-مضاف") == "رئيسي"
          and clip_of(state.project, "مقطع-مضاف").timeline_start == 4.0, out)
    check("move_track لنفس المسار يُرفض",
          raises(lambda: edit_new(state, hist,
                                  {"op": "move_track", "clip_id": "مقطع-مضاف",
                                   "track_id": "رئيسي"})))
    check("move_track غير متوافق يُرفض (كابشن إلى فيديو)",
          raises(lambda: edit_new(state, hist,
                                  {"op": "move_track", "clip_id": "ك2",
                                   "track_id": "رئيسي"}))
          and track_of(state.project, "ك2") == "كابشن")
    check("move_track كابشن متداخل يرفضه validate في _commit ويُستعاد",
          raises(lambda: edit_new(state, hist,
                                  {"op": "move_track", "clip_id": "ك3",
                                   "track_id": "كابشن"}))
          and track_of(state.project, "ك3") == "كابشن-2")
    check("مشروع صالح بعد كل العمليات الجديدة",
          state.project.validate() == [], state.project.validate())

    # --------------------------------------- undo/redo دائم + إعادة تشغيل
    check("تاريخ دائم: ملف جانبي موجود وبصمة تطابق الحالة",
          os.path.isfile(hist.path) and hist.can_undo
          and hist.matches(state.project.to_dict()))
    n_undo = len(hist.undo)
    # «إعادة تشغيل»: كائنات جديدة كليًا من القرص فقط
    state2 = prog.UiState(ppath, os.path.join(tmp, "ناتج"), base_dir=work)
    hist2 = adv.PersistentHistory(ppath)
    check("بعد إعادة التشغيل: undo متاح بنفس العمق",
          hist2.can_undo and len(hist2.undo) == n_undo
          and hist2.matches(state2.project.to_dict()))
    undo_persistent(state2, hist2)      # يتراجع عن move_track
    check("undo بعد إعادة التشغيل: رجع الكليب لتراكب وحُفظ",
          track_of(state2.project, "مقطع-مضاف") == "تراكب"
          and track_of(prog.load_project(ppath)[0], "مقطع-مضاف") == "تراكب")
    state3 = prog.UiState(ppath, os.path.join(tmp, "ناتج"), base_dir=work)
    hist3 = adv.PersistentHistory(ppath)
    check("redo يبقى بعد إعادة تشغيل ثانية", hist3.can_redo)
    redo_persistent(state3, hist3)
    check("redo بعد إعادة التشغيل: عاد النقل لرئيسي",
          track_of(state3.project, "مقطع-مضاف") == "رئيسي")
    undo_persistent(state3, hist3)
    edit_new(state3, hist3, {"op": "caption_text", "clip_id": "ك2",
                             "text": "نص بعد تراجع"})
    check("تحرير جديد يمسح redo الدائم", not hist3.can_redo
          and not adv.PersistentHistory(ppath).can_redo)
    check("بصمة تكشف تعديلًا خارجيًا",
          not hist3.matches({**state3.project.to_dict(), "name": "خارجي"}))

    # تاريخ تالف: يُنقل جانبًا ولا يُبتلع
    bad_path = os.path.join(tmp, "تالف.json")
    json.dump({"x": 1}, open(bad_path, "w"))
    open(bad_path + ".history.json", "w").write("{ليس json")
    bad_hist = adv.PersistentHistory(bad_path)
    check("تاريخ تالف: تحذير + نقل جانبًا + بداية فارغة",
          bad_hist.warning is not None and not bad_hist.can_undo
          and any(f.startswith("تالف.json.history.json.bad-")
                  for f in os.listdir(tmp)), bad_hist.warning)
    # سقف اللقطات
    cap_hist = adv.PersistentHistory(os.path.join(tmp, "سقف.json"), cap=3)
    for i in range(5):
        cap_hist.push({"n": i}, after={"n": i + 1})
    check("سقف undo الدائم يحترم cap", len(cap_hist.undo) == 3
          and cap_hist.undo[0] == {"n": 2})

    # --------------------------------------- لا تراجع عن القائم (regression)
    r = state3.edit({"op": "move", "clip_id": "خام-1-ب", "start": 1.6})
    check("قائم move يعمل", r["ok"]
          and clip_of(state3.project, "خام-1-ب").timeline_start == 1.6)
    r = state3.edit({"op": "trim", "clip_id": "خام-1-ب", "edge": "end",
                     "delta": -0.5})
    check("قائم trim يعمل", r["ok"]
          and clip_of(state3.project, "خام-1-ب").duration == 2.0)
    r = state3.edit({"op": "delete", "clip_id": "ك3"})
    check("قائم delete يعمل", r["ok"]
          and clip_of(state3.project, "ك3") is None)
    r = state3.edit({"op": "undo"})
    check("قائم undo بالذاكرة يعمل كما كان", r["ok"]
          and clip_of(state3.project, "ك3") is not None)
    r = state3.edit({"op": "redo"})
    check("قائم redo بالذاكرة يعمل كما كان", r["ok"]
          and clip_of(state3.project, "ك3") is None)
    check("عملية مجهولة تُرفض في الموزّع الجديد",
          raises(lambda: adv.apply_edit_op(state3.project, {"op": "؟؟"})))

    # ------------------------------------------------- مقتطف الواجهة
    snip = adv.HTML_JS_SNIPPET
    check("مقتطف JS: عمليات split/add_clip/caption_text/move_track",
          all(s in snip for s in ("op:'split'", "op:'add_clip'",
                                  "op:'caption_text'", "op:'move_track'",
                                  "laneAtPoint", "attachDragX")))
    node = shutil.which("node")
    if node:
        import re
        js = re.search(r"<script>(.*)</script>", snip, re.S).group(1)
        js_path = os.path.join(tmp, "snippet.js")
        open(js_path, "w", encoding="utf-8").write(js)
        proc = subprocess.run([node, "--check", js_path],
                              capture_output=True, text=True)
        check("مقتطف JS: صياغة سليمة (node --check)",
              proc.returncode == 0, proc.stderr[:200])
    snip_file = open(os.path.join(HERE, "واجهة-سحب-بين-المسارات.html"),
                     encoding="utf-8").read()
    check("ملف المقتطف مطابق لثابت الوحدة", snip_file.strip() == snip.strip())

    check("برنامج.py الأصلي لم يُمسّ", md5(FINAL) == hash_final_before)
    check("عينة المشروع لم تُمسّ",
          md5(os.path.join(SAMPLE, "مشروع-عينة.json")) == hash_sample_before)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{passed}/{passed + failed} ناجحة")
json.dump({"passed": passed, "failed": failed, "results": results},
          open(os.path.join(HERE, "نتائج-اختبارات.json"), "w",
               encoding="utf-8"), ensure_ascii=False, indent=1)
sys.exit(1 if failed else 0)
