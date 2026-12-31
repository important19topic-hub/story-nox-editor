#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الخطوة 1 — تجميد عقد story-nox-unified/2: ذهاب وعودة بلا فقد."""
import importlib.util, json, os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
fails = []
def check(name, cond, detail=""):
    print(("[ناجح] " if cond else "[فاشل] ") + name + (f" — {detail}" if detail else ""))
    if not cond: fails.append(name)

spec = importlib.util.spec_from_file_location(
    "schema_step1", os.path.join(HERE, "دمج-موحد", "أ", "مخطط-موحد.py"))
schema = importlib.util.module_from_spec(spec); sys.modules["schema_step1"] = schema
spec.loader.exec_module(schema)
hier = schema.hier

# 1) العقد مجمّد: قيمة المخطط والحقول العليا حرفيًا
check("schema مجمّد story-nox-unified/2", schema.SCHEMA == "story-nox-unified/2", schema.SCHEMA)
check("FIELDS مجمّدة 13 حقلًا بالترتيب",
      schema.FIELDS == ("schema", "name", "timeline", "style", "captions",
                        "audio", "export", "notes", "broll", "house_spec",
                        "edit_requests", "approvals", "provenance"),
      str(schema.FIELDS))

# 2) مشروع كامل بكل الحقول غير افتراضية ومسارات/كليبات بأنواعها
proj = schema.UnifiedProject(
    name="قصة-اختبار-العقد",
    timeline=hier.Timeline(width=1080, height=1920, fps=30, tracks=[
        hier.Track(id="فيديو-رئيسي", kind="video", z_order=0, clips=[
            hier.Clip(id="c1", kind="video", source="خام/سلطان.mp4",
                      timeline_start=0.0, source_in=2.0, source_out=17.5,
                      opacity=0.95, gain_db=-1.5, scale=0.9),
            hier.Clip(id="c2", kind="image", source="صور/باب.png",
                      timeline_start=15.5, duration=3.25, scale=0.5)]),
        hier.Track(id="صوت", kind="audio", z_order=0, muted=False, clips=[
            hier.Clip(id="a1", kind="audio", source="صوت/راوٍ.wav",
                      timeline_start=0.5, source_in=0.0, source_out=20.0,
                      gain_db=2.0)]),
        hier.Track(id="كابشن", kind="caption", z_order=10, hidden=False, clips=[
            hier.Clip(id="t1", kind="text", timeline_start=1.0, duration=2.0,
                      text="من كان يناديني؟")]),
    ]),
    style="horror_cold",
    captions={"font": "Cairo", "size": 54, "color": "#FFFFFF"},
    audio={"lufs": -16.0, "true_peak": -1.5, "sample_rate": 48000},
    export={"targets": ["draft"], "width": 1080, "height": 1920},
    notes=[{"time": 1.0, "text": "ملاحظة أولى"}, {"time": 5.5, "text": "ملاحظة ثانية"}],
    broll=[{"path": "broll/باب.mp4", "license": "CC0", "status": "pending_approval"}],
    house_spec={"graph_curves": {"c1": {"scale": {"points": [[0, 1.0], [2, 1.1]]}}},
                "transitions": [{"clip_id": "c2", "name": "قطع", "duration_s": 0.2}],
                "track_locks": ["صوت"], "caption_y_ratio": 0.82},
    edit_requests=[{"text": "قص الصمت", "status": "open"}],
    approvals={"publish_permission": False},
    provenance={"kind": "اختبار", "warnings": []},
)
check("المشروع الكامل صالح validate", proj.validate() == [], str(proj.validate()))

# 3) ذهاب وعودة بلا فقد: dict -> save -> load -> dict مطابق حرفيًا
original = proj.to_dict()
with tempfile.TemporaryDirectory() as td:
    path = os.path.join(td, "project.json")
    proj.save(path)
    with open(path, encoding="utf-8") as f:
        on_disk = json.load(f)
    check("الملف على القرص = to_dict حرفيًا", on_disk == original)
    loaded = schema.UnifiedProject.load(path)
    check("بعد load: to_dict مطابق بلا فقد أي حقل",
          loaded.to_dict() == original,
          "" if loaded.to_dict() == original else
          f"مفاتيح مختلفة: {sorted(set(loaded.to_dict()) ^ set(original))}")
    check("house_spec المتداخل محفوظ كاملًا",
          loaded.house_spec == original["house_spec"])
    check("كليبات بأنواعها محفوظة",
          [c.kind for t in loaded.timeline.tracks for c in t.clips]
          == ["video", "image", "audio", "text"])

# 4) حقل مجهول يُرفض صراحة على كل مستوى (لا ابتلاع صامت)
for label, mutate in [
    ("مشروع", lambda d: d.update({"حقل_جديد": 1})),
    ("timeline", lambda d: d["timeline"].update({"حقل_جديد": 1})),
    ("track", lambda d: d["timeline"]["tracks"][0].update({"حقل_جديد": 1})),
    ("clip", lambda d: d["timeline"]["tracks"][0]["clips"][0].update({"effects": []})),
]:
    bad = json.loads(json.dumps(original)); mutate(bad)
    try:
        schema.UnifiedProject.from_dict(bad); rejected = False
    except ValueError:
        rejected = True
    check(f"حقل مجهول على مستوى {label} يُرفض", rejected)

# 5) load_project معرّفة مرة واحدة في برنامج.py (الميتة محذوفة)
with open(os.path.join(HERE, "البرنامج-النهائي", "برنامج.py"), encoding="utf-8") as f:
    src = f.read()
count = len(re.findall(r"^def load_project\(", src, flags=re.M))
check("load_project معرّفة مرة واحدة", count == 1, f"العدد={count}")
check("النسخة الباقية تستشير قواعد المنزل",
      "consult_project" in src and "HOUSE_LAST_CONSULT" in src)

# 6) وثيقة العقد موجودة وتسمي المخطط
contract = os.path.join(HERE, "عقد-المشروع-الموحد.txt")
check("وثيقة العقد موجودة", os.path.isfile(contract)
      and "story-nox-unified/2" in open(contract, encoding="utf-8").read())

print("المجموع:", "الكل ناجح" if not fails else f"{len(fails)} فاشل: {fails}")
sys.exit(1 if fails else 0)
