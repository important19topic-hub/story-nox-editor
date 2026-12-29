#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات OFFICE113: سلسلة الأحد عشر كاملة مبصومة + تمرين كل إيجنت
بجولتين وبوابة محتجزة جديدة؛ قص/B-roll/نشر pending؛ بلا رفع درجة."""
import copy, importlib.util, json, pathlib, sys
BASE = pathlib.Path(__file__).resolve().parent
STUDIO = BASE.parent
spec = importlib.util.spec_from_file_location(
    "team11", STUDIO / "البرنامج-النهائي/مشغل-فريق-11.py")
team = importlib.util.module_from_spec(spec); spec.loader.exec_module(team)
fails = []
def check(name, cond, detail=""):
    print(("✓ " if cond else "✗ ") + name + ("" if cond else f" | {detail}"))
    if not cond: fails.append(name)

r = team.run_chain11_office113()
ds = r["deliveries"]
check("أحد عشر بالترتيب المعلن ناظر←ناشر",
      [d["agent_id"] for d in ds] == team.CHAIN11_ORDER and len(ds) == 11)
check("كل تسليم مرسل/مستلم/مستلم-منه بالاسم والوظيفة ومدخلات/مخرجات/بوابة",
      all(" — " in d["sender"] and " — " in d["receiver"]
          and " — " in d["received_from"] and d["inputs"] and d["outputs"]
          and d["gate"] for d in ds))
check("سلسلة متصلة: مستلم كل حلقة مرسل التالية وآخرها المستخدم",
      all(ds[i]["receiver"] == ds[i + 1]["sender"] for i in range(10))
      and ds[-1]["receiver"].startswith("المستخدم"))
check("بصمات SHA-256 كاملة مطابقة للحمولة",
      all(len(d["fingerprint_sha256"]) == 64
          and d["fingerprint_sha256"] == team._sha256_full(d["payload"])
          for d in ds))
check("تدقيق ناظر: 11 ناجحة 0 مرجعة 0 تعارض 3 تصعيدات",
      r["audit"]["metrics"]["handoffs_successful"] == 11
      and r["audit"]["metrics"]["handoffs_returned"] == 0
      and r["audit"]["metrics"]["conflicts"] == 0
      and r["audit"]["metrics"]["escalations"] == 3
      and r["audit"]["self_approved"] is False)
check("كشف ناقص/معدّل/متعارض 3/3 وإرجاع لصاحبه",
      r["drills"]["all_detected"] is True, str(r["drills"]))
check("كل تمرين جولتان: أولى مرفوضة بسبب وثانية فحوصها كاملة",
      all(len(d["payload"]["attempts"]) == 2
          and d["payload"]["attempts"][0]["verdict"] == "rejected"
          and d["payload"]["attempts"][0]["reason"]
          and all(d["payload"]["checks"].values()) for d in ds))
check("جاهزية تمرين ارتفعت والدرجة الرسمية ثابتة بلا رفع",
      all(d["payload"]["readiness"]["round2_readiness"]
          > d["payload"]["readiness"]["round1_readiness"]
          and d["score_before"] == d["score_after"] for d in ds)
      and r["grades_before"] == r["grades_after"])
check("عينة مركبة موسومة وبلا تطبيق/اعتماد ذاتي ومستوى L1",
      all("مركبة" in d["payload"]["sample"]
          and d["payload"]["applied"] is False
          and d["payload"]["self_approved"] is False
          and d["payload"]["level"] == "L1"
          and d["payload"]["real_tasks_reviewed"] == 0 for d in ds))
seeds = [d["payload"]["heldout_gate"]["seed"] for d in ds]
check("بذور بوابات جديدة فريدة OFFICE113-heldout-D",
      len(set(seeds)) == 11
      and all(s.startswith("OFFICE113-") and "heldout-D" in s for s in seeds))
check("معايير مجمدة ببصمة قبل التشغيل وحكم معلق بلا إعادة استخدام",
      all(d["payload"]["heldout_gate"]["criteria_frozen_before_run"] is True
          and len(d["payload"]["heldout_gate"]
                  ["criteria_fingerprint_sha256"]) == 64
          and d["payload"]["heldout_gate"]["status"]
              == "held_pending_human_approval"
          and d["payload"]["heldout_gate"]["applied"] is False
          and d["payload"]["heldout_gate"]["reuse_for_judgment"] is False
          for d in ds))
pending = [d["agent_id"] for d in ds
           if d["verdict"] == "pending_human_approval"]
check("قص وB-roll ونشر فقط pending وصفر مطبق/مدرج/منشور",
      pending == ["editor-01", "broll-07", "publisher-10"]
      and ds[3]["payload"]["result"]["deleted"] == 0
      and ds[7]["payload"]["result"]["inserted"] == 0
      and ds[10]["payload"]["result"]["published"] is False, str(pending))
check("تقارير أحد عشر بالصيغة الثابتة وملخص ناظر مجمع",
      len(r["reports"]) == 11 and all(
          all(k in t for k in ("سوّيت:", "قاعد أسوي الآن:", "الخطوة الجاية:",
                               "أحتاج اعتمادك:"))
          for t in r["reports"])
      and r["supervisor_summary"].startswith("[ناظر نوكس — المدير المشرف]"))
check("حد صادق: معالجات كودية لا LLM",
      r["execution"]["llm_agents_running"] is False
      and "حتمية" in r["execution"]["note"])
# سلبيات مباشرة على المدقق
bad = copy.deepcopy(ds); bad[0]["self_approved"] = True
check("اعتماد ذاتي يُرجع لصاحبه",
      any("اعتماد ذاتي" in p for x in team.supervisor_audit_chain(
          bad, expected=team.CHAIN11_ORDER, chain=team.CHAIN11)["returned"]
          for p in x["problems"]))
bad2 = copy.deepcopy(ds); bad2[1]["score_after"] = 4.0
check("دون المعيار يُرجع بسبب وموضع",
      any("دون المعيار" in p for x in team.supervisor_audit_chain(
          bad2, expected=team.CHAIN11_ORDER, chain=team.CHAIN11)["returned"]
          for p in x["problems"]))
bad3 = copy.deepcopy(ds); del bad3[2]["gate"]
check("تسليم ناقص البوابة يُرجع لصاحبه",
      any("ناقص" in p for x in team.supervisor_audit_chain(
          bad3, expected=team.CHAIN11_ORDER, chain=team.CHAIN11)["returned"]
          for p in x["problems"]))
print(f"\nOFFICE113: {'FAIL' if fails else 'PASS'} ({17-len(fails)}/17)")
sys.exit(1 if fails else 0)
