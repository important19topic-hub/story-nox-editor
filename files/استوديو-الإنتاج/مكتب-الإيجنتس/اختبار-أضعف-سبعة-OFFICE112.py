#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات OFFICE112: أضعف سبعة — سلسلة مبصومة وتمرين وبوابة جديدة."""
import copy, hashlib, importlib.util, json, pathlib, sys
BASE = pathlib.Path(__file__).resolve().parent
STUDIO = BASE.parent
spec = importlib.util.spec_from_file_location(
    "team11", STUDIO / "البرنامج-النهائي/مشغل-فريق-11.py")
team = importlib.util.module_from_spec(spec); spec.loader.exec_module(team)
fails = []
def check(name, cond, detail=""):
    print(("✓ " if cond else "✗ ") + name + ("" if cond else f" | {detail}"))
    if not cond: fails.append(name)

r = team.run_weak7_office112()
ds = r["deliveries"]
check("سبعة بالترتيب المعلن", [d["agent_id"] for d in ds] == team.WEAK7_ORDER)
check("كل تسليم مرسل/مستلم/بوابة بالاسم والوظيفة",
      all(" — " in d["sender"] and " — " in d["receiver"] and d["gate"]
          and " — " in d["received_from"] for d in ds))
check("بصمات SHA-256 كاملة مطابقة للحمولة",
      all(len(d["fingerprint_sha256"]) == 64 and
          d["fingerprint_sha256"] == team._sha256_full(d["payload"])
          for d in ds))
check("تدقيق ناظر: 7 ناجحة 0 مرجعة 0 تعارض",
      r["audit"]["metrics"]["handoffs_successful"] == 7
      and r["audit"]["metrics"]["handoffs_returned"] == 0
      and r["audit"]["metrics"]["conflicts"] == 0
      and r["audit"]["self_approved"] is False)
check("كشف ناقص/معدّل/متعارض 3/3", r["drills"]["all_detected"] is True,
      str(r["drills"]))
check("كل تمرين جولتان: أولى مرفوضة وثانية مقاسة فحوصها كاملة",
      all(len(d["payload"]["attempts"]) == 2
          and d["payload"]["attempts"][0]["verdict"] == "rejected"
          and all(d["payload"]["checks"].values()) for d in ds))
check("عينة مركبة موسومة لا خام حقيقي وبلا تطبيق/اعتماد ذاتي",
      all("مركبة" in d["payload"]["sample"]
          and d["payload"]["applied"] is False
          and d["payload"]["self_approved"] is False for d in ds))
seeds = [d["payload"]["heldout_gate"]["seed"] for d in ds]
check("بذور بوابات جديدة فريدة OFFICE112-heldout-C",
      len(set(seeds)) == 7
      and all(s.startswith("OFFICE112-") and "heldout-C" in s for s in seeds))
check("معايير مجمدة ببصمة قبل التشغيل وحكم معلق بلا إعادة استخدام",
      all(d["payload"]["heldout_gate"]["criteria_frozen_before_run"] is True
          and len(d["payload"]["heldout_gate"]
                  ["criteria_fingerprint_sha256"]) == 64
          and d["payload"]["heldout_gate"]["status"]
              == "held_pending_human_approval"
          and d["payload"]["heldout_gate"]["applied"] is False
          and d["payload"]["heldout_gate"]["reuse_for_judgment"] is False
          for d in ds))
check("درجات ثابتة 8.4 قبل/بعد بلا رفع بلا مراجعة بشرية",
      r["grades_before"] == r["grades_after"]
      and set(r["grades_after"].values()) == {8.4})
check("B-roll ونشر pending وصفر مدرج/منفذ",
      [d["verdict"] for d in ds].count("pending_human_approval") == 2
      and ds[4]["payload"]["result"]["inserted"] == 0
      and ds[6]["payload"]["result"]["published"] is False)
check("تقارير سبعة بالصيغة الثابتة",
      len(r["reports"]) == 7 and all(
          all(k in t for k in ("سوّيت:", "قاعد أسوي الآن:", "الخطوة الجاية:",
                               "أحتاج اعتمادك:", "درجتي: 8.4/10", "حدودي:"))
          for t in r["reports"]))
# سلبيات مباشرة على المدقق
bad = copy.deepcopy(ds); bad[0]["self_approved"] = True
check("اعتماد ذاتي يُرجع لصاحبه",
      any("اعتماد ذاتي" in p for x in
          team.supervisor_audit_chain(bad)["returned"] for p in x["problems"]))
bad2 = copy.deepcopy(ds); bad2[1]["score_after"] = 4.0
check("دون المعيار يُرجع بسبب وموضع",
      any("دون المعيار" in p for x in
          team.supervisor_audit_chain(bad2)["returned"] for p in x["problems"]))
print(f"\nOFFICE112: {'FAIL' if fails else 'PASS'} ({14-len(fails)}/14)")
sys.exit(1 if fails else 0)
