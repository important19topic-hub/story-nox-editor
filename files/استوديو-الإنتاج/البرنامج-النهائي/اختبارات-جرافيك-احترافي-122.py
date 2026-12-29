#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GRAPHICS122: عنوان عربي RTL، easing سلس، بطاقات من الكلمات، غراف
Fusion، تصنيف مهارات Claude، وبوابة محتجزة بذور L جديدة."""
import importlib.util, json, pathlib, random, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("g122", HERE / "جرافيك-احترافي-122.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
fails = []
def check(name, cond, detail=""):
    print(("✓ " if cond else "✗ ") + name + ("" if cond else f" | {detail}"))
    if not cond: fails.append(name)

t = g.plan_arabic_title("تسعة طلاب ولا واحد رجع", shock_word="رجع")
check("عنوان عربي RTL كلمات كاملة بلا تقسيم حروف وأحمر واحد",
      t["direction"] == "rtl" and not t["letter_split"]
      and t["red_words"] == ["رجع"] and not t["problems"]
      and t["words"][0]["x_center_ratio"] > t["words"][-1]["x_center_ratio"]
      and t["contrast_ratio"] >= 4.5, t)
t2 = g.plan_arabic_title("واحد اثنان ثلاثة أربعة خمسة ستة سبعة ثمانية",
                         fg="#777777", bg="#888888")
check("عنوان طويل ضعيف التباين يُرفض بمشكلتين",
      len(t2["problems"]) >= 2, t2["problems"])

qs = [g.curve_quality(n) for n in g.EASINGS]
check("كل easing المعلن سلس رتيب يستقر بلا قفز سرعة",
      all(q["smooth"] and q["monotonic"] and q["settles"] for q in qs), qs)
k = g.keyframe_plan(12, 13.5, 1.0, 1.09, "expo-out", shock_word="جبل الموت")
check("كي فريم زوم عند كلمة صدمة بسرعة ≤12%/ث بلا مشاكل",
      not k["problems"] and k["speed_pct_s"] <= 12, k)
k2 = g.keyframe_plan(12, 12.4, 1.0, 1.2, "expo-out")
check("زوم سريع بلا كلمة صدمة يُرفض", len(k2["problems"]) >= 2, k2)

cards = g.plan_scene_cards([
    {"text": "لا تفتح الباب", "start": 0, "end": 3},
    {"text": "وناداني بصوت أمي", "start": 3, "end": 6},
    {"text": "قطع الخيمة بسكين", "start": 6, "end": 9}])
check("بطاقات من الكلمات باستعارة وستايل واحد وانتقال دلالي بلا وميض",
      cards["card_count"] == 3
      and cards["cards"][0]["metaphor"] == "باب يُفتح ببطء"
      and all(c["style"] == cards["style"] for c in cards["cards"])
      and cards["cards"][1]["transition_in"]["type"] in ("whip", "zoom-into-card")
      and not cards["cards"][1]["transition_in"]["flash"]
      and all(c["status"] == "pending_human_approval" for c in cards["cards"]),
      cards)

nodes = [{"id": "src", "type": "input", "owner": "لاقط نوكس"},
         {"id": "title", "type": "text", "owner": "خطّاط نوكس"},
         {"id": "out", "type": "output", "owner": "محرّك نوكس"}]
gv = g.validate_node_graph(nodes, [["src", "title"], ["title", "out"]])
check("غراف Fusion سليم DAG بمخرج واحد ومالك لكل عقدة", gv["valid"], gv)
gb = g.validate_node_graph(nodes + [{"id": "x", "type": "fx"}],
                           [["src", "title"], ["title", "src"]])
check("غراف بدورة وعقدة يتيمة وبلا مالك يُرفض",
      not gb["valid"] and len(gb["problems"]) >= 3, gb)

check("مهارة موشن نصية تُضاف لمحرّك نوكس بلا تثبيت ولا تشغيل",
      (lambda c: c["added"] and c["agent_key"] == "motion"
       and not c["installed"] and not c["executed"])(
          g.classify_skill("05-seamless-transitions-easing.skill")))
check("مهارة كابشن عربي لخطّاط نوكس",
      g.classify_skill("03-arabic-kinetic-typography.skill")["agent_key"] == "caption")
check("ثري دي وسكربتات وموسيقى مستمرة تُستبعد بسبب معلن",
      not g.classify_skill("3d-motion.skill", True)["added"]
      and not g.classify_skill("hyperframes.skill", True)["added"]
      and not g.classify_skill("licensed-music-research.skill")["added"]
      and not g.classify_skill("yt-seo.skill")["relevant"])

clean = {"duration_s": 41.6, "styles": ["story-nox-vertical-horror-9x16-v1"],
         "title": {"text": "تسعة طلاب ولا واحد رجع", "shock_word": "رجع"},
         "keyframes": [{"start_s": 12, "end_s": 13.5, "from_scale": 1.0,
                        "to_scale": 1.09, "easing": "expo-out",
                        "shock_word": "جبل الموت"}],
         "transitions": [{"type": "whip", "duration_s": 0.45}],
         "node_graph": {"nodes": nodes,
                        "edges": [["src", "title"], ["title", "out"]]},
         "cards": [1, 2, 3], "effects": {}}
r = g.audit_graphics(clean)
check("خطة جرافيك بأسلوب المستخدم تُقبل باعتماد بشري لا نشر",
      r["verdict"] == "accepted_pending_human_review"
      and r["human_approval_required"] and not r["applied"]
      and not r["published"], r)

# بوابة محتجزة: بذور L جديدة، مخالفة مزروعة واحدة لكل خطة
planters = [
    ("no-progress-bar", lambda p: p["effects"].update(progress_bar=True)),
    ("no-flash", lambda p: p["effects"].update(flash_count=3)),
    ("no-letter-split", lambda p: p["effects"].update(letter_split=True)),
    ("one-style", lambda p: p.update(styles=["a", "b"])),
    ("arabic-title", lambda p: p["title"].update(
        text="واحد اثنان ثلاثة أربعة خمسة ستة سبعة ثمانية")),
    ("keyframe-smooth", lambda p: p["keyframes"][0].update(
        end_s=12.3, to_scale=1.25, shock_word=None)),
    ("semantic-transition", lambda p: p["transitions"].append(
        {"type": "spin-3d", "duration_s": 0.5})),
    ("fusion-graph", lambda p: p["node_graph"].update(
        edges=[["src", "title"], ["title", "src"]])),
]
detected = 0
for i, (rule, plant) in enumerate(planters):
    rng = random.Random(f"GRAPHICS122-heldout-L-{i}-20261223")
    p = json.loads(json.dumps(clean))
    p["duration_s"] = round(rng.uniform(38, 55), 1)
    plant(p)
    if rule in {v["rule"] for v in g.audit_graphics(p)["problems"]}:
        detected += 1
check(f"بوابة محتجزة بذور L: كشف {detected}/{len(planters)} مخالفة مزروعة",
      detected == len(planters), detected)

# CLI عبر برنامج.py القانوني
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                 encoding="utf-8") as f:
    json.dump(clean, f, ensure_ascii=False); path = f.name
out = subprocess.run([sys.executable, str(HERE / "برنامج.py"),
                      "جرافيك-احترافي", "audit", path],
                     capture_output=True, text=True, timeout=120)
ok = out.returncode == 0 and "accepted_pending_human_review" in out.stdout
check("أمر جرافيك-احترافي audit في البرنامج القانوني يعمل", ok,
      out.stdout[-300:] + out.stderr[-300:])

print(f"GRAPHICS122: {14-len(fails)}/14" if not fails else f"فشل: {fails}")
sys.exit(1 if fails else 0)
