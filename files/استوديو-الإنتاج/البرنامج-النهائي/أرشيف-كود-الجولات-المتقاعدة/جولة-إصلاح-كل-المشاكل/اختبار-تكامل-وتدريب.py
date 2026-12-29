#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تكامل الدمج في برنامج.py نفسه + تدريب الإيجنت المحرر (محرر نوكس)."""
import importlib.util, json, os, shutil, subprocess, sys

STUDIO = os.path.expanduser("~/workspace/goals/story-nox-2/files/استوديو-الإنتاج")
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")
ROUND = os.path.join(STUDIO, "جولة-إصلاح-كل-المشاكل")
WORK = os.path.join(ROUND, "تكامل-وتدريب")
shutil.rmtree(WORK, ignore_errors=True); os.makedirs(WORK)
spec = importlib.util.spec_from_file_location("prog", os.path.join(FINAL, "برنامج.py"))
prog = importlib.util.module_from_spec(spec); sys.modules["prog"] = prog
spec.loader.exec_module(prog)
checks = []
def chk(name, ok, detail=""):
    checks.append({"check": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(("✓" if ok else "✗"), name, detail)

# 1) تحرير متقدم عبر UiState المدمج + undo دائم بعد إعادة تشغيل
src = os.path.join(ROUND, "أ", "عينة")
work1 = os.path.join(WORK, "تحرير"); shutil.copytree(src, work1)
proj = os.path.join(work1, "مشروع-عينة.json")
st = prog.UiState(proj, os.path.join(WORK, "ناتج1"), work1)
r = st.edit({"op": "split", "clip_id": "خام-1", "at": 1.5}); chk("split", r["ok"], r.get("new_clip_id") or r)
r = st.edit({"op": "caption_text", "clip_id": "ك1", "text": "لا تفتح **الباب** الليلة"})
chk("caption_text", r["ok"])
r = st.edit({"op": "add_clip", "source": "صوت-مضاف.wav"}); chk("add_clip من ملف", r["ok"], r.get("track_id"))
added = r.get("clip_id") or r.get("id")
# نقل المضاف بين المسارات إن وجد مسار صوت آخر غيره: أنشئ عبر move_track لتراكب يرفض صوتًا؛ جرّب رفضًا صريحًا
try:
    st.edit({"op": "move_track", "clip_id": added, "track_id": "تراكب", "start": 0})
    chk("move_track غير متوافق يُرفض", False)
except ValueError as e:
    chk("move_track غير متوافق يُرفض", True, e)
r = st.edit({"op": "move_track", "clip_id": "ك2", "track_id": "كابشن", "start": 2.1}) \
    if False else None
# نقل حقيقي: كليب فيديو مقسوم إلى تراكب
tl = st.timeline(); ids = [c["id"] for t in tl["tracks"] for c in t["clips"]]
split_id = [i for i in ids if i.startswith("خام-1") and i != "خام-1"][0]
r = st.edit({"op": "move_track", "clip_id": split_id, "track_id": "تراكب", "start": 1.5})
chk("move_track بين المسارات", r["ok"], split_id)
chk("ملف تاريخ دائم", os.path.isfile(proj + ".history.json"))
st2 = prog.UiState(proj, os.path.join(WORK, "ناتج1"), work1)  # إعادة تشغيل
chk("can_undo بعد إعادة تشغيل", st2.timeline()["can_undo"])
r = st2.edit({"op": "undo"}); chk("undo دائم بعد إعادة تشغيل", r["ok"])
st3 = prog.UiState(proj, os.path.join(WORK, "ناتج1"), work1)
chk("can_redo بعد إعادة ثانية", st3.timeline()["can_redo"])
r = st3.edit({"op": "redo"}); chk("redo دائم", r["ok"])
chk("HTML فيه split/سحب", "bSplit" in prog.HTML and "attachDragX" in prog.HTML
    and "lane.dataset.trackId" in prog.HTML)

# 2) فحص قبلي: فحص CLI على الفخ يبلّغ ويخرج 1
trap_src = os.path.join(ROUND, "ب", "عينة")
r = subprocess.run([sys.executable, os.path.join(FINAL, "برنامج.py"), "فحص",
                    os.path.join(trap_src, "مشروع-فخ-sfx.json")],
                   capture_output=True, text=True)
view = json.loads(r.stdout)
chk("فحص يرصد فخ SFX ويخرج 1", r.returncode == 1
    and view["preflight"].get("narration_drop_risk"), view["preflight"])

# 3) تدريب محرر نوكس: مشروع الفخ + تحرير كابشن + تصدير طبقي بمحاذاة صوتية
work2 = os.path.join(WORK, "تدريب-المحرر"); os.makedirs(work2)
for f in ("خام-عينة.mp4", "هبة-هواء.wav", "مشروع-فخ-sfx.json"):
    shutil.copyfile(os.path.join(trap_src, f), os.path.join(work2, f))
tproj = os.path.join(work2, "مشروع-فخ-sfx.json")
st = prog.UiState(tproj, os.path.join(WORK, "ناتج-تدريب"), work2)
st.edit({"op": "split", "clip_id": "ك1", "at": 3.3})
st.edit({"op": "caption_text", "clip_id": "ك1", "text": "الطرقة جت من"})
ids = [c["id"] for t in st.timeline()["tracks"] for c in t["clips"]]
st.edit({"op": "caption_text",
         "clip_id": [i for i in ids if i.startswith("ك1") and i != "ك1"][0],
         "text": "داخل البيت **يناديني**"})
script = os.path.join(work2, "سكربت.txt")
open(script, "w", encoding="utf-8").write(
    "الطرقة جت من داخل البيت وسمعت اسمي يناديني")
out = os.path.join(WORK, "ناتج-تدريب")
summary = prog.export_project_file(
    tproj, out, work2, align_script_path=script, layered_captions=True,
    obstacles_path=None, preflight_mode="fix")
chk("تصدير التدريب ok", summary["ok"], summary.get("proof"))
chk("فحص قبلي أصلح الفخ", bool(summary["preflight"].get("added_audio_clips")),
    summary["preflight"].get("added_audio_clips"))
chk("محاذاة صوتية مستخدمة",
    summary["word_caption"]["timing"] == "energy_silence_dp",
    summary["word_caption"]["timing"])
lay = summary["layered_caption"]
chk("ماستر بلا كابشن موجود", os.path.isfile(lay["master_no_caption"]))
chk("جانبيات كابشن", all(os.path.isfile(p) for p in lay["sidecars"].values())
    if isinstance(lay["sidecars"], dict) else bool(lay["sidecars"]))
final = summary["final"]
chk("نهائي موجود", os.path.isfile(final), final)
# سرد مسموع في النهائي (RMS نافذة 1-3ث)
r = subprocess.run(["ffmpeg", "-v", "info", "-ss", "1", "-t", "2", "-i", final,
                    "-af", "volumedetect", "-f", "null", "-"],
                   capture_output=True, text=True)
mean = [l for l in r.stderr.splitlines() if "mean_volume" in l]
chk("سرد مسموع لا صمت", mean and float(mean[0].split(":")[1].split("dB")[0]) > -40, mean)
# جودة Q على النهائي: Q6/Q7 لا تفشلان بعيبيهما القديمين
q = prog.quality_mod().measure_quality(final, expect_caption=True)
gates = {g["id"]: g["pass"] for g in q["gates"]}
chk("Q6 ناجحة (لا عقاب غياب زوم)", gates.get("Q6"), gates)
chk("Q7 ناجحة (محتوى هامش لا يُتهم)", gates.get("Q7"), gates)
sample = os.path.join(ROUND, "عينة-نهائية-بعد-الإصلاح.mp4")
shutil.copyfile(final, sample)
score = round(4 + 2*summary["ok"] + 1.5*gates.get("Q6", False)
              + 1.5*gates.get("Q7", False)
              + 1.0*bool(summary["preflight"].get("added_audio_clips")), 1)
report = {"checks": checks, "passed": sum(c["ok"] for c in checks),
          "total": len(checks), "proof": summary.get("proof"),
          "preflight": summary["preflight"], "quality_gates": gates,
          "layered": {k: str(v) for k, v in lay.items()},
          "editor_score_10": min(score, 8.5),
          "sample": sample,
          "limits": "خام تركيبي لا راوٍ حقيقي؛ لا سماع بشري ولا فحص هاتف؛ "
                    "سحب المؤشر لم يُختبر بصريًا (لا متصفح)؛ عوائق كابشن "
                    "صريحة فقط بلا كشف وجه تلقائي"}
json.dump(report, open(os.path.join(ROUND, "نتائج-تكامل-وتدريب.json"), "w",
                       encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"\nالمجموع {report['passed']}/{report['total']} — تقييم المحرر "
      f"{report['editor_score_10']}/10 — عينة {sample}")
sys.exit(0 if report["passed"] == report["total"] else 1)
