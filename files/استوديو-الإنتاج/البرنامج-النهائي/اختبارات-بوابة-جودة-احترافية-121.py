#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QUALITY121: بوابة أسلوب المستخدم — نسخة مرفوضة تُرفض، أسلوبه يقبل
باعتماد بشري، وبذور محتجزة K جديدة بمخالفات مزروعة تُكشف كلها."""
import importlib.util, json, pathlib, random, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "q121", HERE / "بوابة-جودة-احترافية-121.py")
q = importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
fails = []
def check(name, cond, detail=""):
    print(("✓ " if cond else "✗ ") + name + ("" if cond else f" | {detail}"))
    if not cond: fails.append(name)

clean = {"kind": "short", "duration_s": 41.6,
         "hook": {"text": "تسعة طلاب ولا واحد رجع", "at_s": 0},
         "first_surprise_s": 9.0, "shock_words": ["جبل الموت", "سكين"],
         "captions": [
             {"start": 0, "end": 2.5, "text": "تسعة طلاب ولا واحد رجع", "red_words": []},
             {"start": 12, "end": 13.5, "text": "جبل الموت", "red_words": []},
             {"start": 25, "end": 26.5, "text": "سكين", "red_words": ["سكين"]}],
         "effects": {"zoom": [{"at": 12, "word": "جبل الموت", "speed_pct_s": 6},
                              {"at": 25, "word": "سكين", "speed_pct_s": 8}],
                     "shake": [{"at": 25, "word": "سكين"}]},
         "silences": [{"start": 13.5, "end": 13.8, "intentional_pause": True}],
         "audio": {"speech": [{"start": 0, "end": 13.5}, {"start": 14, "end": 41}],
                   "hits": [{"at": 13.7, "in_pause": True,
                             "escalation_before_s": 1.2, "gap_before_s": 0.2}]},
         "background": {"blur": True, "isolation": True, "blurs": [
             {"purpose": "subject-separation", "target": "background",
              "start": 0, "end": 41.6, "sigma": 18,
              "reason": "إخفاء الباب والضوء المشتتين خلف الراوي"}]}}
r = q.audit(clean)
check("أسلوب المستخدم (نسخة3) يقبل باعتماد بشري لا نشر",
      r["verdict"] == "accepted_pending_human_review" and r["score"] >= 8.5
      and r["human_approval_required"] and not r["published"]
      and not r["applied"], r)

bad = json.loads(json.dumps(clean))
bad["effects"].update({"progress_bar": True, "flash_count": 4,
                       "continuous_pan": True, "vignette": True,
                       "blue_tint": True})
bad["captions"] = [{"start": i * 6, "end": i * 6 + 5,
                    "text": "كلام عادي طويل هنا الآن جدا",
                    "red_words": ["كلام", "عادي"]} for i in range(6)]
bad["silences"] = [{"start": 20, "end": 21.43}]
bad["freeze_gaps"] = [{"start": 20, "end": 20.8}]
bad["audio"].update({"music": True, "continuous_air": True,
                     "hits": [{"at": 5, "in_pause": False}]})
bad["background"] = {"blur": False, "isolation": False}
r = q.audit(bad)
rules = {v["rule"] for v in r["violations"]}
check("النسخة المزخرفة المرفوضة «سئ جدا» تُرفض وترجع لأصحابها",
      r["verdict"] == "rejected_returned_to_owners" and r["reject_count"] >= 8
      and {"no-progress-bar", "no-flash", "caption-density", "silence-max",
           "hit-in-pause", "no-music", "background-blur"} <= rules
      and len(r["fixes_by_owner"]) >= 4, rules)
check("كل مخالفة بصاحب وموضع/سبب وإصلاح وبلا تطبيق آلي",
      all(v["owner"] and v["fix"] and not v["applied"]
          and v["status"] == "pending_human_approval"
          for v in r["violations"]))

# بوابة محتجزة: بذور K جديدة، مخالفة مزروعة واحدة لكل خطة
planters = [
    ("no-progress-bar", lambda p: p["effects"].update(progress_bar=True)),
    ("no-flash", lambda p: p["effects"].update(flash_count=2)),
    ("hook-max-words", lambda p: p["hook"].update(text="واحد اثنان ثلاثة أربعة خمسة ستة سبعة ثمانية")),
    ("red-one-word", lambda p: p["captions"][2].update(red_words=["سكين", "جبل"])),
    ("silence-max", lambda p: p.update(silences=[{"start": 30, "end": 31.2}])),
    ("hit-in-pause", lambda p: p["audio"].update(
        hits=[{"at": 20, "in_pause": False, "escalation_before_s": 1,
               "gap_before_s": 0.2}])),
    ("zoom-shock-only", lambda p: p["effects"].update(
        zoom=[{"at": 18, "word": "عادي", "speed_pct_s": 5}])),
    ("no-music", lambda p: p["audio"].update(music=True)),
    ("blur-purpose-required", lambda p: p["background"].update(blurs=[])),
    ("blur-subject-forbidden", lambda p: p["background"]["blurs"][0].update(target="subject")),
    ("blur-sigma-range", lambda p: p["background"]["blurs"][0].update(sigma=60)),
    ("blur-reason-required", lambda p: p["background"]["blurs"][0].update(reason="")),
]
detected = 0
for i, (rule, plant) in enumerate(planters):
    rng = random.Random(f"QUALITY121-heldout-K-{i}-20261223")
    p = json.loads(json.dumps(clean))
    p["duration_s"] = round(rng.uniform(38, 55), 1)
    plant(p)
    if rule in {v["rule"] for v in q.audit(p)["violations"]}:
        detected += 1
check(f"بوابة محتجزة بذور K: كشف {detected}/{len(planters)} مخالفة مزروعة",
      detected == len(planters))
check("معايير مجمدة ببصمة SHA-256",
      len(q.criteria_fingerprint()) == 64)

with tempfile.TemporaryDirectory() as td:
    f = pathlib.Path(td) / "plan.json"
    f.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
    ok = subprocess.run([sys.executable, str(HERE / "برنامج.py"),
                         "جودة-احترافية", "audit", str(f)],
                        capture_output=True, text=True)
    f.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
    no = subprocess.run([sys.executable, str(HERE / "برنامج.py"),
                         "جودة-احترافية", "audit", str(f)],
                        capture_output=True, text=True)
check("CLI القانوني: نظيف خروج 0 ومزخرف خروج 1",
      ok.returncode == 0 and no.returncode == 1
      and "QUALITY121" in ok.stdout, (ok.returncode, no.returncode))
print(f"QUALITY121: {6 - len(fails)}/6" if not fails else f"فشل: {fails}")
sys.exit(1 if fails else 0)
