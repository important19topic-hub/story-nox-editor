#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات دمج-موحد/أ + Q7: نتيجة كل تشغيل تُقارن بالسابق،
وأي تراجع (ناجح أقل/فشل أكثر) يُسجَّل في سجل البرهان ويُفشل التشغيل."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


schema = _load("dmj_schema_t", "مخطط-موحد.py")
conv = _load("dmj_conv_t", "محولات.py")
capmod = _load("dmj_cap_t", "كابشن-هرمي.py")
p1216 = _load("dmj_p1216_t", "برومبتات-12-16.py")
hier, STUDIO = schema.hier, schema.STUDIO

RESULTS = os.path.join(HERE, "نتائج-اختبارات.json")
LEDGER = os.path.join(HERE, "سجل-برهان.jsonl")
passed = failed = 0
failures = []


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"✓ {name}")
    else:
        failed += 1
        failures.append(f"{name}: {detail}")
        print(f"✗ {name} {detail}")


def raises(fn, exc=Exception):
    try:
        fn()
        return False
    except exc:
        return True


def sample_project():
    tl = hier.Timeline(width=720, height=1280, fps=24, tracks=[
        hier.Track("رئيسي", "video", 0, [hier.Clip(
            id="خ1", kind="video", source="x.mp4", duration=4.0,
            source_out=4.0)]),
        hier.Track("كابشن", "caption", 20, [
            hier.Clip(id="ك1", kind="text", text="لا تفتح **الباب**",
                      timeline_start=0.0, duration=2.0),
            hier.Clip(id="ك2", kind="text", text="**الطرقة** لا ترد",
                      timeline_start=2.0, duration=2.0)])])
    return schema.UnifiedProject(name="اختبار", timeline=tl)


# ---------------------------------------------------------- مخطط موحّد
p = sample_project()
check("مخطط موحّد صالح", p.validate() == [], str(p.validate()))
rt = schema.UnifiedProject.from_dict(json.loads(json.dumps(p.to_dict())))
check("round-trip بلا فقد", rt.to_dict() == p.to_dict())
check("حقل مجهول مرفوض لا مبتَلع",
      raises(lambda: schema.UnifiedProject.from_dict(
          {**p.to_dict(), "حقل_غريب": 1}), ValueError))
pub = sample_project()
pub.export = {"targets": ["youtube"]}
check("نشر بلا موافقة صريحة مرفوض",
      any("publish_permission" in e for e in pub.validate()))
pub.approvals = {"publish_permission": True}
check("نشر بموافقة صريحة مقبول", pub.validate() == [], str(pub.validate()))
ov = sample_project()
ov.timeline.tracks[1].clips[1].timeline_start = 1.0
check("كابشن متداخل مرفوض", any("متداخل" in e for e in ov.validate()))
check("طبقة 16 كاملة", schema.prompt_layer_summary() ==
      {"prompts": 16, "agents": 16, "playbook_steps": 10, "skills": 10,
       "job": "إيجنت محرر فيديو"}, str(schema.prompt_layer_summary()))

# ---------------------------------------------------------- محولات قديمة حقيقية
cases = [
    ("hierarchical-1", "تحسين-مكتبة/أ/عينات/مشروع-5كليبات-3مسارات.json"),
    ("editor-cards", "عينة-المحرر/مشروع-عينة.json"),
    ("training-src", "مشاريع/تدريب-الإيجنت.json"),
    ("scenes-text", "قوالب/قالب-قصة.json"),
    ("scenes-graphic", "تحسين-مكتبة/ب/عينات/مشروع-جرافيك-متحرك.json"),
    ("house-spec", "خارطة-بناء/ج/عينات/مشروع-جديد/مشروع.json"),
]
for kind, rel in cases:
    r = conv.convert_file(os.path.join(STUDIO, rel))
    check(f"محول {kind} من ملف فعلي", r["kind"] == kind, r["kind"])
    check(f"{kind}: الأصل محفوظ في provenance",
          "legacy" in r["project"].provenance)
core_flat = {"name": "نواة", "style": "warm", "clips": [
    {"path": "a.mp4", "start": 0, "end": 3, "role": "main"},
    {"path": "v.wav", "start": 0, "end": 3, "role": "voice"}],
    "export": {"targets": ["draft"]}}
r = conv.convert(core_flat)
check("محول core-flat يحفظ الستايل والمسارات",
      r["kind"] == "core-flat" and r["project"].style == "warm"
      and len(r["project"].timeline.tracks) == 2 and not r["errors"],
      str(r["errors"]))
cards = conv.convert_file(os.path.join(STUDIO, "عينة-المحرر/مشروع-عينة.json"))
check("بطاقات المحرر صارت كابشن مبرز الكلمة",
      any("**الباب**" in c.text for c in cards["project"].caption_clips()))
check("مخطط مجهول خطأ صريح",
      raises(lambda: conv.convert({"غريب": 1}), ValueError))
house = conv.convert_file(os.path.join(
    STUDIO, "خارطة-بناء/ج/عينات/مشروع-جديد/مشروع.json"))
check("قواعد منزل بلا كليبات: تحذير واعتراض تحقق لا اختراع",
      bool(house["warnings"]) and bool(house["errors"]))

# ---------------------------------------------------------- كابشن هرمي ASS
ass = capmod.build_ass(sample_project())
check("ASS: فونت عربي أصيل ومنطقة آمنة",
      any(f in ass for f in ("Noto Kufi Arabic", "Almarai", "Cairo",
                             "Tajawal"))
      and "PlayResX: 720" in ass)
# CI بلا fc-query: غياب fontconfig لا يُسقط خطوط المكتبة الموجودة
_old_path = os.environ.get("PATH", "")
os.environ["PATH"] = ""
try:
    _resolved = capmod.resolve_font()
    check("حل الخط بلا fc-query (PATH فارغ) ينجح من المكتبة",
          _resolved.family in ("Noto Kufi Arabic", "Almarai", "Cairo",
                               "Tajawal"),
          _resolved.family)
except Exception as e:
    check("حل الخط بلا fc-query (PATH فارغ) ينجح من المكتبة", False, repr(e))
finally:
    os.environ["PATH"] = _old_path
check("ASS: إبراز صدمة التوكن #FF4040 وكاراوكي", "\\c&H4040FF&" in ass and "\\kf" in ass)
check("ASS: حدثان بتوقيت الكليبات", ass.count("Dialogue:") == 2
      and "0:00:02.00" in ass)
evil = sample_project()
evil.timeline.tracks[1].clips[0].text = "نص {\\pos(0,0)} خبيث"
check("ASS: أقواس النص لا تتسرب أوامرًا",
      "\\pos" not in capmod.build_ass(evil).split("Dialogue:")[1]
      .replace("\\\\pos", ""))
empty = sample_project()
empty.timeline.tracks = empty.timeline.tracks[:1]
check("ASS بلا كابشن خطأ صريح",
      raises(lambda: capmod.build_ass(empty), ValueError))

# ---------------------------------------------------------- برومبتات 12-16
proj = sample_project()
res = p1216.phone_approval(proj, ["كابشن", "صوت", "نشر"], {"كابشن", "صوت"})
check("12: الجاهز فقط يُعتمد والباقي معلّق",
      res["approved"] == ["كابشن", "صوت"] and res["pending"] == ["نشر"])
check("12: إذن النشر لا يُستنتج من اعتماد غيره",
      res["publish_permission"] is False)
res2 = p1216.phone_approval(proj, ["نشر"], {"نشر"})
check("12: بند نشر جاهز معتمد يمنح الإذن صراحة",
      res2["publish_permission"] is True)
kg = p1216.keep_going_bounded(lambda n: {"n": n}, lambda r: r["n"] >= 2,
                              max_rounds=5)
check("13: وقوف بالمعيار قبل الحدّ",
      kg["done"] and kg["rounds"] == 2 and kg["stopped_by"] == "criteria")
kg2 = p1216.keep_going_bounded(lambda n: {"n": n}, lambda r: False,
                               max_rounds=3)
check("13: حدّ جولات صلب عند غياب التحقق",
      not kg2["done"] and kg2["rounds"] == 3
      and kg2["stopped_by"] == "round-limit")
check("13: بلا معيار/حدّ مرفوض",
      raises(lambda: p1216.keep_going_bounded(lambda n: n, None), ValueError)
      and raises(lambda: p1216.keep_going_bounded(
          lambda n: n, lambda r: True, max_rounds=0), ValueError))
fb = p1216.feedback_gates(0.10, -16.0, -40.0)
check("14: مؤثرات خافتة تُكشف", fb["p14_sfx"]["too_low"] is True)
check("15: ظلمة تُكشف", fb["p15_dark"]["dark"] is True)
pick = p1216.pick_next_work([1, -1])
check("16: اختيار من قائمتي 20+20 الفعليتين",
      pick["features_total"] == 20 and pick["ui_total"] == 20
      and len(pick["chosen"]["features"]) == 1
      and len(pick["chosen"]["ui"]) == 1, str(pick))
check("16: اختيار خارج القائمتين خطأ",
      raises(lambda: p1216.pick_next_work([99]), ValueError))

# ------------------------------------------------------------------ Q7
with tempfile.TemporaryDirectory() as td:
    proof = os.path.join(td, "برهان.txt")
    with open(proof, "w", encoding="utf-8") as _f2_file:
        _f2_file.write("برهان")
    ok = p1216.evidence_entry("تغيير", "سبب", proof,
                              {"passed": 10, "failed": 0},
                              {"passed": 12, "failed": 0})
    check("Q7: برهان ببصمة وقبول بلا تراجع",
          ok["accepted"] and len(ok["proof_sha256_16"]) == 16)
    bad = p1216.evidence_entry("تغيير", "سبب", proof,
                               {"passed": 12, "failed": 0},
                               {"passed": 11, "failed": 1})
    check("Q7: تراجع اختبارات يحجب القبول",
          bad["regression"] and not bad["accepted"])
    check("Q7: تغيير بلا برهان مرفوض",
          raises(lambda: p1216.evidence_entry(
              "ت", "س", os.path.join(td, "مفقود"),
              {"passed": 1, "failed": 0}, {"passed": 1, "failed": 0}),
              FileNotFoundError))

# ---------------------------------------------------------- عينة مرندرة فعلية
sample_report = os.path.join(HERE, "عينة", "تقرير-الخط-الموحد.json")
if os.path.isfile(sample_report):
    with open(sample_report, encoding="utf-8") as _json_file:
        rep = json.load(_json_file)
    check("عينة: خط موحّد ناجح وproof pass",
          rep["pipeline_ok"] and rep["gates"]["proof"]["pass"])
    check("عينة: كابشن هرمي مرئي قياسًا",
          rep["burn"]["zone_diff"]["visible"] is True)
    check("عينة: صوت مضمّن عُكس لا أُسقط",
          rep["render"]["embedded_audio_mirrored"] >= 1)
    check("عينة: بوابة جودة ب pass",
          rep["gates"]["quality_gate_b"]["حكم"] == "pass")
else:
    check("عينة مرندرة موجودة", False, "شغّل تشغيل-عينة.py أولًا")

# ---------------------------------------------------------- Q7 لا-تراجع ذاتي
before = {"passed": 0, "failed": 0}
if os.path.isfile(RESULTS):
    with open(RESULTS, encoding="utf-8") as _json_file:
        prev = json.load(_json_file)
    before = {"passed": prev["passed"], "failed": prev["failed"]}
after = {"passed": passed, "failed": failed}
entry = p1216.evidence_entry(
    "تشغيل اختبارات دمج-موحد/أ", "بوابة Q7: برهان لكل تغيير بلا تراجع",
    sample_report, before, after)
p1216.append_evidence(LEDGER, entry)
with open(RESULTS, "w", encoding="utf-8") as f:
    json.dump({**after, "failures": failures,
               "regression_vs_previous": entry["regression"]},
              f, ensure_ascii=False, indent=2)
print(f"\nالنتيجة: {passed} ناجح / {failed} فاشل | "
      f"تراجع مقابل السابق: {entry['regression']}")
sys.exit(1 if failed or entry["regression"] else 0)
