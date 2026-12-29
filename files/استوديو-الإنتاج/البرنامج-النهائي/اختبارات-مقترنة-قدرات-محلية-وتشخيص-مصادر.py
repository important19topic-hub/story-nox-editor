#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: قدرات-محلية.py + تشخيص-مصادر.py
+ تحرير-دقيق-وحفظ.py + وحدة-تحرير-متقدم.py + مميزات-تحرير.py
(أكبر وحدات كانت مقترنة بفحص توكنات/لون فقط؛ هنا سلوك تحرير فعلي).

مساس بالبيانات: مشروع لقطات في مجلد مؤقت (حفظ ذري/.bak/revision/
undo/رفض حذف آخر لقطة/ملف تالف يُحفظ في .bak لا يضيع)، ملاحظات
مرتبة ورفض فارغ/سالب، بروكسي/proof لمفقود، ومصادر تشخيص بقائمة
بيضاء ترفض المجهول. لا لمس لبيانات المشروع الحقيقية.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def raises(fn, exc=Exception):
    try:
        fn()
    except exc:
        return True
    except Exception:
        return False
    return False


cap = load("paired_local_caps", "قدرات-محلية.py")
dia = load("paired_diagnostic", "تشخيص-مصادر.py")
check("استيراد الوحدتين وواجهتهما",
      all(hasattr(cap, f) for f in ("ClipProject", "Notes", "ensure_proxy",
                                    "run_proof", "library_search"))
      and all(hasattr(dia, f) for f in ("sources_list", "build_timeline",
                                        "Notes")))

dp = cap.default_project()
check("قدرات: مشروع افتراضي صالح بثلاث لقطات",
      len(dp["clips"]) == 3 and dp["width"] == 720 and dp["height"] == 1280)
check("قدرات: proof لملف مفقود حكم فاشل صريح لا نجاح",
      cap.run_proof("/tmp/nope-xyz-123.mp4")["verdict"] == "fail")
check("قدرات: بروكسي لمصدر مفقود يفشل صراحة",
      raises(lambda: cap.ensure_proxy("/tmp/nope-xyz-123.mp4"),
             FileNotFoundError))
hits = cap.library_search("باب")
check("قدرات: بحث مكتبة يرجع نتائج مطابقة فقط",
      isinstance(hits, list)
      and all("باب" in h["name"] or "باب" in h["path"] for h in hits),
      f"hits={len(hits)}")

srcs = dia.sources_list()
check("تشخيص: قائمة بيضاء بأربعة مصادر معلنة",
      [s["id"] for s in srcs] == ["sample", "script", "cards", "transcript"],
      str([s["id"] for s in srcs]))
check("تشخيص: مصدر مجهول مرفوض في التايملاين والروبريك والجودة",
      raises(lambda: dia.build_timeline("bogus-xyz"), ValueError)
      and raises(lambda: dia.measure_rubric("bogus-xyz"), ValueError)
      and raises(lambda: dia.measure_quality("bogus-xyz"), ValueError))

with tempfile.TemporaryDirectory() as td:
    # ملاحظات القدرات
    notes = cap.Notes(os.path.join(td, "notes.json"))
    check("ملاحظات: فارغة ابتداءً", notes.list() == [])
    n2 = notes.add(5.0, "ثانية")
    n1 = notes.add(1.0, "أولى", clip_id="c1")
    check("ملاحظات: مرتبة زمنيًا ومحفوظة على القرص",
          [n["text"] for n in notes.list()] == ["أولى", "ثانية"]
          and os.path.isfile(os.path.join(td, "notes.json")))
    check("ملاحظات: نص فارغ وتوقيت سالب مرفوضان",
          raises(lambda: notes.add(1, "  "), ValueError)
          and raises(lambda: notes.add(-1, "x"), ValueError))
    notes.delete(n1["id"])
    check("ملاحظات: حذف بالمعرّف يبقي الباقي",
          [n["id"] for n in notes.list()] == [n2["id"]])

    # ملاحظات التشخيص (مسار مؤقت صريح، لا الافتراضي)
    dnotes = dia.Notes(os.path.join(td, "dnotes.json"))
    dn = dnotes.add(2.5, "تشخيصية")
    check("تشخيص: ملاحظة تُحفظ وتُحذف بمعرّفها",
          dnotes.list()[0]["id"] == dn["id"]
          and dnotes.delete(dn["id"]) == [])
    check("تشخيص: ملاحظة فارغة مرفوضة",
          raises(lambda: dnotes.add(0, ""), ValueError))

    # مشروع لقطات
    ppath = os.path.join(td, "project.json")
    proj = cap.ClipProject(ppath)
    got = proj.get()
    check("مشروع: إنشاء وحفظ تلقائي بمواضع تايملاين محسوبة",
          os.path.isfile(ppath) and len(got["clips"]) == 3
          and got["clips"][0]["timeline_start"] == 0
          and got["total_duration"] > 0, f"total={got['total_duration']}")
    rev0 = got["revision"]
    first_id = got["clips"][0]["id"]
    moved = proj.move(first_id, 2)
    check("مشروع: نقل لقطة يزيد revision ويحفظ .bak",
          moved["clips"][-1]["id"] == first_id
          and moved["revision"] == rev0 + 1
          and os.path.isfile(ppath + ".bak"))
    check("مشروع: نقل لموضع خارج النطاق مرفوض",
          raises(lambda: proj.move(first_id, 99), ValueError))
    check("مشروع: لقطة مجهولة مرفوضة",
          raises(lambda: proj.move("nope-xyz", 0), ValueError))
    undone = proj.undo()
    check("مشروع: undo يعيد الترتيب السابق",
          undone["clips"][0]["id"] == first_id)
    check("مشروع: إضافة لقطة بلا مصدر أو حدود مقلوبة مرفوضة",
          raises(lambda: proj.add({"src": "", "start": 0, "end": 1}),
                 ValueError)
          and raises(lambda: proj.add(
              {"src": "x.mp4", "start": 2, "end": 1}), ValueError))
    check("مشروع: تلوين/انتقال مجهول مرفوض",
          raises(lambda: proj.add(
              {"src": "x.mp4", "start": 0, "end": 1, "color": "bogus"}),
              ValueError))
    # حذف حتى الأخيرة ثم رفض إفراغ المشروع
    for cid in [c["id"] for c in proj.get()["clips"][1:]]:
        proj.delete(cid)
    last_id = proj.get()["clips"][0]["id"]
    check("مشروع: حذف آخر لقطة مرفوض (لا مشروع فارغ)",
          raises(lambda: proj.delete(last_id), ValueError)
          and len(proj.get()["clips"]) == 1)
    with open(ppath, encoding="utf-8") as f:
        on_disk = json.load(f)
    check("مشروع: الحالة على القرص تطابق الذاكرة",
          len(on_disk["clips"]) == 1
          and on_disk["clips"][0]["id"] == last_id)

    # ملف تالف: يُستبدل بافتراضي لكن الأصل يبقى في .bak
    corrupt = os.path.join(td, "corrupt.json")
    with open(corrupt, "w", encoding="utf-8") as f:
        f.write("{ليس json")
    recovered = cap.ClipProject(corrupt)
    with open(corrupt + ".bak", encoding="utf-8") as f:
        bak_text = f.read()
    check("مشروع: ملف تالف لا يضيع — الأصل محفوظ في .bak",
          len(recovered.get()["clips"]) == 3 and "ليس json" in bak_text)

# ============================================================ تحرير دقيق/متقدم/مميزات
# مشروع duck-typing صغير بنفس حقول النموذج الحقيقي (لا برنامج.py ولا بيانات حقيقية)
class _C:
    def __init__(self, **kw):
        self.__dict__.update(dict(id="A", kind="video", source="a.mp4",
                                  timeline_start=0.0, source_in=0.0,
                                  source_out=4.0, duration=4.0, text="",
                                  opacity=1.0, gain_db=0.0, scale=1.0))
        self.__dict__.update(kw)

    @property
    def length(self):
        return (self.duration if self.duration is not None
                else self.source_out - self.source_in)

    @property
    def timeline_end(self):
        return self.timeline_start + self.length


class _T:
    def __init__(self, tid, kind, clips):
        self.id, self.kind, self.clips = tid, kind, clips

    def overlaps(self):
        cs = sorted(self.clips, key=lambda c: c.timeline_start)
        return [(a.id, b.id, round(a.timeline_end - b.timeline_start, 6))
                for a, b in zip(cs, cs[1:]) if a.timeline_end > b.timeline_start]


class _TL:
    def __init__(self, tracks):
        self.tracks, self.fps = tracks, 24

    def find_clip(self, cid):
        for t in self.tracks:
            for c in t.clips:
                if c.id == cid:
                    return t, c
        return None

    def sorted_tracks(self):
        return self.tracks


class _P:
    def __init__(self, tracks):
        self.timeline = _TL(tracks)


def _proj():
    return _P([
        _T("V", "video", [_C(id="A", timeline_start=0, source_in=2,
                             source_out=6, duration=4),
                          _C(id="B", source="b.mp4", timeline_start=4,
                             source_in=0, source_out=3, duration=3),
                          _C(id="C", source="c.mp4", timeline_start=7,
                             source_in=5, source_out=8, duration=3)]),
        _T("V2", "video", []),
        _T("S", "audio", [_C(id="s1", kind="audio", source="s.wav",
                             timeline_start=0, source_out=10, duration=10)]),
        _T("T", "caption", [_C(id="t1", kind="text", source="",
                               timeline_start=0, source_out=None,
                               duration=4, text="أول كلمة ثانية"),
                            _C(id="t2", kind="text", source="",
                               timeline_start=4, source_out=None,
                               duration=3, text="ثان")])])


fine = load("paired_fine", "تحرير-دقيق-وحفظ.py")
adv = load("paired_adv", "وحدة-تحرير-متقدم.py")
feat = load("paired_feat", "مميزات-تحرير.py")
check("تحرير-دقيق/متقدم/مميزات: استيراد وواجهات معلنة",
      all(hasattr(fine, n) for n in ("ripple_trim", "roll_trim", "slip_trim",
                                     "slide_trim", "timeline_integrity",
                                     "validate_project_dict", "AutosaveManager",
                                     "check_project_file"))
      and all(hasattr(adv, n) for n in ("split_clip", "edit_caption_text",
                                        "move_clip_to_track", "PersistentHistory"))
      and all(hasattr(feat, n) for n in ("build_chapters", "captions_from",
                                         "youtube_chapters_text")))

p = _proj()
r = fine.ripple_trim(p, "A", "end", 1.0)
clips = p.timeline.tracks[0].clips
check("ripple: يطيل A ويزيح B/C بلا تداخل والمدة الكلية +1",
      r["applied_delta"] == 1.0 and r["shifted_count"] == 2
      and [(c.id, c.timeline_start, c.duration) for c in clips]
      == [("A", 0, 5.0), ("B", 5.0, 3), ("C", 8.0, 3)]
      and r["timeline_duration_after"] == 11.0 and r["overlaps_after"] == 0)
p = _proj()
r = fine.roll_trim(p, "A", "end", 0.5)
clips = p.timeline.tracks[0].clips
check("roll: نقطة القطع تتحرك والمدة الكلية ثابتة وsource_in التالي يتبع",
      r["edit_point_before"] == 4.0 and r["edit_point_after"] == 4.5
      and r["timeline_duration_after"] == 10.0
      and clips[1].timeline_start == 4.5 and clips[1].source_in == 0.5
      and clips[1].duration == 2.5)
p = _proj()
r = fine.slip_trim(p, "A", 10.0, source_duration=8.0)
a = p.timeline.tracks[0].clips[0]
check("slip: يُلجم عند نهاية المصدر ولا يحرّك موضع/مدة التايملاين",
      r["applied_delta"] == 2.0 and r["clamped"] is True
      and a.timeline_start == 0 and a.duration == 4
      and a.source_in == 4.0 and a.source_out == 8.0)
p = _proj()
r = fine.slide_trim(p, "B", 0.5)
clips = p.timeline.tracks[0].clips
check("slide: B يتحرك بمحتواه والسابق يطول والتالي يقصر من رأسه",
      clips[1].timeline_start == 4.5 and clips[1].duration == 3
      and clips[0].duration == 4.5 and clips[2].timeline_start == 7.5
      and clips[2].source_in == 5.5 and r["overlaps_after"] == 0)
check("تحرير دقيق: كليب مجهول وedge مجهولة وdelta غير رقمية مرفوضة",
      raises(lambda: fine.ripple_trim(_proj(), "ZZ", "end", 1.0), ValueError)
      and raises(lambda: fine.ripple_trim(_proj(), "A", "وسط", 1.0), ValueError)
      and raises(lambda: fine.slip_trim(_proj(), "A", "كثير"), ValueError))
p = _proj()
check("سلامة التايملاين: سليم ok وتداخل مصنوع يُكشف بالثواني",
      fine.timeline_integrity(p)["ok"] is True
      and fine.timeline_integrity(p)["timeline_duration"] == 10.0)
p.timeline.tracks[0].clips[1].timeline_start = 3
bad = fine.timeline_integrity(p)
check("سلامة التايملاين: تداخل A×B ثانية واحدة لا يمر",
      bad["ok"] is False and bad["overlap_pairs"] == 1
      and bad["overlaps"]["V"][0]["seconds"] == 1.0)
errs = fine.validate_project_dict(
    {"timeline": {"tracks": [{"clips": [
        {"id": "x", "timeline_start": -1, "duration": 0}, {"id": "x"}]}]}})
check("تحقق dict مشروع: بداية سالبة ومدة صفرية ومعرّف مكرر كلها تُسمى",
      len(errs) == 3 and fine.validate_project_dict({}) != []
      and fine.validate_project_dict({"timeline": {"tracks": [
          {"clips": [{"id": "c", "timeline_start": 0, "duration": 1}]}]}}) == [])

with tempfile.TemporaryDirectory() as td:
    proj_path = os.path.join(td, "proj.json")
    doc = {"schema": "story-nox-unified/2", "name": "ن",
           "timeline": {"tracks": [{"id": "V", "kind": "video", "clips": [
               {"id": "c0", "kind": "video", "timeline_start": 0,
                "source_in": 0, "source_out": 1, "duration": 1}]}]}}
    am = fine.AutosaveManager(proj_path, interval_s=60, keep=2)
    saved = am.save_now(doc)
    listing = am.list_snapshots()
    check("حفظ تلقائي: نسخة ببصمة تُدرج سليمة والاسترداد تقريري بلا restore",
          saved["ok"] is True and listing["valid_count"] == 1
          and am.recover()["ok"] is True
          and am.recover()["restored"] is False
          and not os.path.exists(proj_path))
    rec = am.recover(restore=True)
    check("حفظ تلقائي: restore فعلي يكتب الهدف ويتحقق من بصمته",
          rec["restored"] is True
          and fine.check_project_file(proj_path)["ok"] is True
          and read_json(proj_path)["name"] == "ن")
    corrupt = os.path.join(td, "corrupt.json")
    open(corrupt, "w", encoding="utf-8").write("{مقطوع")
    check("فحص ملف مشروع: JSON مقطوع ومفقود فشل صريح لا ok",
          fine.check_project_file(corrupt)["ok"] is False
          and fine.check_project_file(os.path.join(td, "لا.json"))["ok"] is False)

p = _proj()
d = adv.split_clip(p, "A", 1.5)
clips = p.timeline.tracks[0].clips
check("split: شطران متلاصقان ومصدر الثاني يكمل الأول بلا فجوة",
      d["new_clip_id"] == "A-ب" and clips[0].duration == 1.5
      and clips[1].timeline_start == 1.5 and clips[1].source_in == 3.5
      and clips[1].source_out == 6 and clips[2].id == "B")
check("split: قص عند الحافة أو خارج الكليب مرفوض",
      raises(lambda: adv.split_clip(_proj(), "A", 0.05), ValueError)
      and raises(lambda: adv.split_clip(_proj(), "A", 99), ValueError))
p = _proj()
d = adv.split_clip(p, "t1", 2.0)
texts = [c.text for c in p.timeline.tracks[3].clips]
check("split كابشن: النص يُقسم بالكلمات تناسبيًا لا يُخترع",
      d["text_split"] is True and texts[:2] == ["أول كلمة", "ثانية"])
p = _proj()
d = adv.edit_caption_text(p, "t1", "  **صدمة** جديدة ")
check("تحرير كابشن: تجريد طرفين وإبراز يبقى والتوقيت لا يُمس",
      d["text"] == "**صدمة** جديدة" and d["start"] == 0 and d["duration"] == 4
      and raises(lambda: adv.edit_caption_text(_proj(), "A", "نص"), ValueError)
      and raises(lambda: adv.edit_caption_text(_proj(), "t1", "  "), ValueError))
p = _proj()
d = adv.move_clip_to_track(p, "B", "V2", start=1.0)
check("نقل بين مسارات: متوافق ينتقل وغير متوافق/نفس المسار مرفوض",
      d["track_id"] == "V2" and d["overlaps"] == []
      and [c.id for c in p.timeline.tracks[1].clips] == ["B"]
      and raises(lambda: adv.move_clip_to_track(_proj(), "B", "S"), ValueError)
      and raises(lambda: adv.move_clip_to_track(_proj(), "B", "V"), ValueError))
with tempfile.TemporaryDirectory() as td:
    pp = os.path.join(td, "proj.json")
    h = adv.PersistentHistory(pp, cap=2)
    h.push({"v": 1}, {"v": 2})
    h2 = adv.PersistentHistory(pp, cap=2)
    check("تاريخ دائم: يبقى بعد إعادة الفتح وبصمته تكشف الحالة الغريبة",
          h2.can_undo and h2.matches({"v": 2}) is True
          and h2.matches({"v": 99}) is False
          and h2.undo_step({"v": 2}) == {"v": 1}
          and h2.redo_step({"v": 1}) == {"v": 2})

caps = [{"start": 0, "end": 4, "text": "بداية القصة"},
        {"start": 15, "end": 19, "text": "حدث ثان"},
        {"start": 30, "end": 34, "text": "نهاية"}]
ch = feat.build_chapters(caps, duration=40)
check("فصول: أولها عند صفر وحدود عند الصمت الطويل بلا تحذير",
      [c["start"] for c in ch["chapters"]] == [0.0, 15.0, 30.0]
      and ch["warnings"] == []
      and feat.youtube_chapters_text(ch).splitlines()[0] == "00:00 بداية القصة")
check("فصول: بلا كابشن خطأ صريح وكابشن المشروع dict يُستخرج مرتبًا",
      raises(lambda: feat.build_chapters([]), ValueError)
      and feat.captions_from({"timeline": {"tracks": [
          {"kind": "caption", "clips": [
              {"kind": "text", "text": "**ثان**", "timeline_start": 5,
               "duration": 2},
              {"kind": "text", "text": "أول", "timeline_start": 0,
               "duration": 2}]}]}}) == [
          {"start": 0.0, "end": 2.0, "text": "أول", "raw": "أول"},
          {"start": 5.0, "end": 7.0, "text": "ثان", "raw": "**ثان**"}])

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
