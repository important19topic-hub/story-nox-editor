#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تحسين مكتبة أ — Prompt01..04. تشغيل: python3 اختبارات-تحسين-أ.py"""
import copy
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "عينات")


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


model = load("model_t", "نموذج-متعدد-المسارات.py")
conn = load("conn_t", "طبقة-موصلات.py")
ilog = load("ilog_t", "سجل-تكرارات.py")

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"✓ {name}")
    else:
        failed += 1
        print(f"✗ {name} {detail}")


C, T = model.Clip, model.Track
proj = model.Project.load(os.path.join(SAMPLES, "مشروع-5كليبات-3مسارات.json"))

# --- Prompt04: 5 كليبات / 3 مسارات / تداخل / z-order / حذف لا يكسر
check("5 كليبات على 3 مسارات",
      len(proj.timeline.tracks) == 3
      and sum(len(t.clips) for t in proj.timeline.tracks) == 5)
check("تداخل داخل المسار يُكشف (0.5ث)",
      proj.timeline.tracks[0].overlaps() == [("أساس-1", "أساس-2", 0.5)])
check("clips_at مرتب بـz تصاعديًا",
      [c.id for _, c in proj.timeline.clips_at(1.5)] == ["أساس-1", "نغمة", "أحمر"])
check("مدة التايملاين = آخر نهاية (5.5)", proj.timeline.duration == 5.5)
p2 = copy.deepcopy(proj)
check("حذف كليب لا يكسر البنية",
      p2.timeline.remove_clip("أحمر") and not p2.validate()
      and len(p2.timeline.tracks) == 3)
check("حذف مسار كامل لا يكسر", p2.timeline.remove_track("تراكب")
      and not p2.validate())
check("حذف غير موجود يرجع False بلا استثناء",
      p2.timeline.remove_clip("وهمي") is False)
# تعادل z حتمي
tie = model.Timeline(tracks=[T("ب", "video", 5), T("أ", "video", 5)])
check("تعادل z-order حسم حتمي بترتيب الإدراج",
      [t.id for t in tie.sorted_tracks()] == ["ب", "أ"])
# تحقق صارم
bad = model.Project("x", model.Timeline(tracks=[
    T("ص", "audio", 0, clips=[C("v", "video", "f.mp4", duration=1)])]))
check("كليب فيديو على مسار صوت يُرفض", bool(bad.validate()))
dup = model.Project("x", model.Timeline(tracks=[
    T("أ", "video", 0, clips=[C("نفس", "video", "f.mp4", duration=1)]),
    T("ب", "video", 1, clips=[C("نفس", "video", "f.mp4", duration=1)])]))
check("معرّف مكرر عبر المسارات يُرفض", bool(dup.validate()))

# --- Prompt01: JSON round-trip دقيق + ترحيل القديم + رندر موجود ومقاس
with tempfile.TemporaryDirectory() as td:
    path = os.path.join(td, "p.json")
    proj.save(path)
    check("JSON round-trip دقيق", model.Project.load(path).to_dict() == proj.to_dict())
    with open(path, encoding="utf-8") as _json_file:
        raw = json.load(_json_file)
    raw["timeline"]["tracks"][0]["clips"][0]["حقل-غريب"] = 1
    try:
        model.Project.from_dict(raw)
        check("حقل غريب يُرفض", False)
    except ValueError:
        check("حقل غريب يُرفض", True)
legacy = {"name": "قديم", "clips": [
    {"path": "a.mp4", "start": 0, "end": 4, "role": "main"},
    {"path": "b.mp4", "start": 1, "end": 3, "role": "main"},
    {"path": "c.jpg", "start": 0, "end": 2, "role": "broll"},
    {"path": "v.wav", "start": 0, "end": 6, "role": "voice"}]}
mig = model.من_المشروع_القديم(legacy)
check("ترحيل مشروع النواة المسطّح بلا فقد",
      not mig.validate() and len(mig.timeline.tracks) == 3
      and mig.timeline.tracks[0].clips[1].timeline_start == 4.0)
render_out = os.path.join(SAMPLES, "رندر-متعدد-المسارات.mp4")
with open(os.path.join(SAMPLES, "proof-الرندر.json"), encoding="utf-8") as _json_file:
    proof = json.load(_json_file)
check("الرندر الفعلي مطابق للمدة المتوقعة",
      os.path.isfile(render_out)
      and abs(proof["actual_duration_s"] - proof["expected_duration_s"]) < 0.35)
# مصدر مفقود يفشل قبل أي ناتج جزئي
broken = copy.deepcopy(proj)
broken.timeline.tracks[0].clips[0].source = "مفقود-تمامًا.mp4"
with tempfile.TemporaryDirectory() as td:
    out = os.path.join(td, "x.mp4")
    try:
        model.render(broken, out, base_dir=SAMPLES)
        check("مصدر مفقود يفشل بلا ناتج جزئي", False)
    except FileNotFoundError:
        check("مصدر مفقود يفشل بلا ناتج جزئي", not os.path.exists(out))

# --- Prompt03: واجهة موحدة، موصل حقيقي، فشل لا يكسر، تبديل بلا تغيير مستدعي
reg = conn.default_registry()
desc = reg.describe_all()
check("كل موصل يعلن name/auth/input/output/failure",
      all(d["name"] and d["auth"] and d["input_schema"]
          and d["output_schema"] and d["failure_modes"]
          for d in desc.values()))
r = reg.execute("probe", {"path": render_out})
check("موصل حقيقي (ffprobe) ينفذ ويرجع مدة",
      r.ok and abs(r.output["duration_s"] - 5.5) < 0.35)
r = reg.execute("probe", {"path": "/لا/يوجد.mp4"})
check("فشل موصل منظم مع fallback، لا استثناء",
      not r.ok and r.failure_mode == "missing_input" and bool(r.fallback))
r = reg.execute("probe", {"wrong": 1})
check("مدخل ناقص يُرفض قبل التنفيذ", not r.ok and r.failure_mode == "invalid_input")
r = reg.execute("video_generation", {"role": "video_generation"})
check("مدفوع بلا إذن محظور عبر بوابة القائم",
      not r.ok and r.failure_mode == "blocked_no_permission" and bool(r.fallback))
r = reg.execute("دور-وهمي", {})
check("دور بلا موصل يرجع fallback لا يكسر", not r.ok and r.failure_mode == "no_connector")


class AltProbe(conn.Connector):
    """تنفيذ بديل لنفس الدور: يثبت التبديل دون تغيير المستدعي."""
    name = "alt_probe"
    auth = "local"
    input_schema = {"path": "str"}
    output_schema = {"duration_s": "number"}
    failure_modes = ("invalid_input", "connector_error")
    fallback = "ffprobe"

    def _run(self, payload):
        return {"duration_s": 5.5}


reg.register("probe", AltProbe())
r = reg.execute("probe", {"path": render_out})
check("تبديل التنفيذ خلف نفس الدور بلا تغيير المستدعي",
      r.ok and r.connector == "alt_probe")


class Boom(conn.Connector):
    name = "boom"
    input_schema = {}
    output_schema = {}
    failure_modes = ("connector_error",)

    def _run(self, payload):
        raise RuntimeError("انفجار مقصود")


check("استثناء داخلي يتحول لنتيجة فشل منظمة",
      not Boom().execute({}).ok)

# --- Prompt02: سجل تكرارات يحتفظ بالفشل ويقارن
log = ilog.IterationLog(os.path.join(SAMPLES, "سجل-التكرارات.jsonl"))
s = log.summary()
check("السجل يحتفظ بتكرار فاشل وناجح", s["iterations"] == 2
      and s["passed"] == 1 and s["failed"] == 1)
cmp_ = log.compare(1, 2)
check("المقارنة تظهر انقلاب معيار المدة",
      cmp_["flipped"].get("duration_s") == {"from": False, "to": True})
with tempfile.TemporaryDirectory() as td:
    lg = ilog.IterationLog(os.path.join(td, "log.jsonl"))
    e = lg.record("رندر-فشل", "", ilog.Criteria(), failure="ffmpeg exit 1")
    check("فشل رندر يُسجَّل صراحة", not e["ok"] and e["checks"][0]["criterion"] == "render")
    e = lg.record("مفقود", os.path.join(td, "لا.mp4"), ilog.Criteria())
    check("ناتج مفقود يفشل معيار الوجود", not e["ok"])

print(f"\nالنتيجة: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
