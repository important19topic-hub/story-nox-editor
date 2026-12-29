import importlib.util, pathlib, sys
p = pathlib.Path(__file__).with_name("طبقة-نظام-البرومبتات.py")
spec = importlib.util.spec_from_file_location("layer", p)
m = importlib.util.module_from_spec(spec); sys.modules["layer"] = m; spec.loader.exec_module(m)

checks = []
def ck(name, cond): checks.append((name, bool(cond)))

ck("16 برومبتًا مرقمة بلا فجوات", [x[0] for x in m.PROMPTS] == list(range(1, 17)))
ck("16 إيجنت بأدوار فريدة", len(m.AGENTS) == 16 and len({a[0] for a in m.AGENTS}) == 16)
ck("Playbook عشر خطوات بإثبات", len(m.PLAYBOOK) == 10 and all(s and pr for s, pr in m.PLAYBOOK))
ck("10 Skills", len(m.SKILLS) == 10)
ck("وصف وظيفي كامل", all(m.JOB_DESCRIPTION.values()))
ck("Ask for an edit صالح", m.EditRequest("قص هنا", 12.5).validate())
ck("Ask فارغ مرفوض", not m.EditRequest("  ").validate())
pa = m.PhoneApproval(items=["أ", "ب", "ج"])
ck("موافقة هاتف للجاهز فقط", pa.approve_all({"أ", "ج"}) == ["أ", "ج"])
kg = m.keep_going(lambda r: r * 2, lambda v: v >= 6)
ck("Keep going يقف عند المعيار", kg["done"] and kg["rounds"] == 3)
kg2 = m.keep_going(lambda r: r, lambda v: v > 99, max_rounds=3)
ck("Keep going حد الجولات", not kg2["done"] and kg2["rounds"] == 3)
ck("مؤثرات خافتة مكشوفة", m.feedback_sfx_too_low(-16, -40)["too_low"])
ck("مؤثرات مقبولة", not m.feedback_sfx_too_low(-16, -28)["too_low"])
ck("ظلمة مكشوفة", m.feedback_dark(0.05)["dark"] and not m.feedback_dark(0.4)["dark"])
pick = m.pick_from_twenty([f"ميزة{i}" for i in range(1, 21)],
                          [f"واجهة{i}" for i in range(1, 21)], [1, 20, -3])
ck("اختيار من العشرين", pick == {"features": ["ميزة1", "ميزة20"], "ui": ["واجهة3"]})
try:
    m.pick_from_twenty(["أ"], ["ب"], [5]); ck("اختيار خارجي مرفوض", False)
except ValueError:
    ck("اختيار خارجي مرفوض", True)
reg = m.registry()
ck("سجل كامل", len(reg["prompts"]) == 16 and len(reg["agents"]) == 16)

failed = [n for n, ok in checks if not ok]
print(f"{len(checks)-len(failed)}/{len(checks)} ناجح")
if failed: print("فشل:", failed); raise SystemExit(1)
