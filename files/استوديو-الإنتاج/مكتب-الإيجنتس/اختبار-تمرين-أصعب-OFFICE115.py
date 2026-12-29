#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OFFICE115: تمرين أصعب جديد للأحد عشر ببذور F وعتبات أشد مجمدة،
سلسلة مبصومة تنتهي عند ناظر، رفض مزروع لكل بوابة يُرجع ويُصلح؛
بلا رفع درجة/مستوى وبلا قص/B-roll/نشر فعلي."""
import copy, importlib.util, pathlib, sys
BASE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "team11", BASE.parent / "البرنامج-النهائي/مشغل-فريق-11.py")
team = importlib.util.module_from_spec(spec); spec.loader.exec_module(team)
fails = []
def check(name, cond, detail=""):
    print(("✓ " if cond else "✗ ") + name + ("" if cond else f" | {detail}"))
    if not cond: fails.append(name)

r = team.run_hard15_office115()
ds = r["deliveries"]
check("أحد عشر بالترتيب ناظر←…←ناشر←ناظر وسلسلة متصلة",
      [d["agent_id"] for d in ds] == team.CHAIN11_ORDER
      and all(ds[i]["receiver"] == ds[i + 1]["sender"] for i in range(10))
      and ds[-1]["receiver"] == "ناظر نوكس — المدير المشرف")
check("كل تسليم مرسل/مستلم/مستلم-منه بالاسم والوظيفة وبوابة أشد OFFICE115",
      all(" — " in d["sender"] and " — " in d["receiver"]
          and " — " in d["received_from"] and d["inputs"] and d["outputs"]
          and d["gate"].startswith("بوابة قبول OFFICE115") for d in ds))
check("بصمات SHA-256 كاملة للحمولة والمدخلات والمخرجات",
      all(d["fingerprint_sha256"] == team._sha256_full(d["payload"])
          and len(d["fingerprint_sha256"]) == 64
          and len(d["inputs_fingerprint_sha256"]) == 64
          and len(d["outputs_fingerprint_sha256"]) == 64 for d in ds))
check("عينة/بذرة جديدة تمامًا OFFICE115-sample-F في كل حمولة",
      all(d["payload"]["sample_seed"] == "OFFICE115-sample-F-20261222"
          for d in ds))
check("كل تمرين جولتان: أولى مرفوضة بسبب وموضع وثانية فحوصها 5/5",
      all(len(d["payload"]["attempts"]) == 2
          and d["payload"]["attempts"][0]["verdict"] == "rejected"
          and d["payload"]["attempts"][0]["reason"]
          and d["payload"]["attempts"][0].get("position")
          and len(d["payload"]["checks"]) == 5
          and all(d["payload"]["checks"].values()) for d in ds))
seeds = [d["payload"]["heldout_gate"]["seed"] for d in ds]
check("بذور محتجزة جديدة فريدة OFFICE115-heldout-F ومعايير مجمدة قبل القياس",
      len(set(seeds)) == 11
      and all(s.startswith("OFFICE115-") and "heldout-F" in s for s in seeds)
      and all(d["payload"]["heldout_gate"]["criteria_frozen_before_run"]
              and len(d["payload"]["heldout_gate"]
                      ["criteria_fingerprint_sha256"]) == 64
              and d["payload"]["heldout_gate"]["gate_checks_passed"]
              and d["payload"]["heldout_gate"]["status"]
              == "held_pending_human_approval"
              and d["payload"]["heldout_gate"]["applied"] is False
              and d["payload"]["heldout_gate"]["reuse_for_judgment"] is False
              for d in ds))
check("تدقيق ناظر 11 ناجحة 0 مرجعة 0 تعارض وكشف ناقص/معدّل/متعارض 3/3",
      r["audit"]["metrics"]["handoffs_successful"] == 11
      and r["audit"]["metrics"]["handoffs_returned"] == 0
      and r["audit"]["metrics"]["conflicts"] == 0
      and r["drills"]["all_detected"] is True)
check("رفض مزروع دون المعيار لكل بوابة من الأحد عشر يُرجع لصاحبه ثم يُقبل بعد إصلاح",
      r["rejection_proven_all_11"] is True
      and len(r["rejection_proofs"]) == 11
      and all(v["below_standard"]["verdict"] == "rejected_returned"
              and v["below_standard"]["returned_to"]
              and v["below_standard"]["problems"]
              and v["below_standard"]["position"]
              and v["below_standard"]["self_approved"] is False
              and v["after_fix"]["verdict"] == "accepted"
              for v in r["rejection_proofs"].values()))
pending = [d["agent_id"] for d in ds
           if d["verdict"] == "pending_human_approval"]
check("قص/B-roll/نشر فقط pending وصفر مطبق/مدرج/منشور والناشر عند حزمة وحالة إذن",
      pending == ["editor-01", "broll-07", "publisher-10"]
      and ds[3]["payload"]["result"]["deleted"] == 0
      and ds[7]["payload"]["result"]["inserted"] == 0
      and ds[10]["payload"]["result"]["published"] is False
      and "إذن نشر غير ممنوح" in ds[10]["payload"]["result"]["permission_state"])
check("درجات رسمية ثابتة ومستوى L1 ومهام حقيقية 0 بلا رفع",
      r["grades_before"] == r["grades_after"]
      and all(d["score_before"] == d["score_after"]
              and d["payload"]["level"] == "L1"
              and d["payload"]["real_tasks_reviewed"] == 0
              and d["payload"]["applied"] is False
              and d["payload"]["self_approved"] is False for d in ds))
check("تقارير أحد عشر بالصيغة الثابتة وملخص ناظر مجمع",
      len(r["reports"]) == 11 and all(
          all(k in t for k in ("سوّيت:", "قاعد أسوي الآن:", "الخطوة الجاية:",
                               "أحتاج اعتمادك:", "درجتي:", "حدودي:"))
          for t in r["reports"])
      and r["supervisor_summary"].startswith("[ناظر نوكس — المدير المشرف]"))
check("حد صادق: معالجات كودية لا LLM ولا اعتماد ذاتي ولا نشر",
      r["execution"]["llm_agents_running"] is False
      and r["self_approved"] is False
      and r["publish"] == "blocked_no_explicit_permission")
bad = copy.deepcopy(ds); bad[0]["self_approved"] = True
check("اعتماد ذاتي يُرجع لصاحبه",
      any("اعتماد ذاتي" in p for x in team.supervisor_audit_chain(
          bad, expected=team.CHAIN11_ORDER, chain=team.CHAIN15)["returned"]
          for p in x["problems"]))
print(f"\nOFFICE115: {'FAIL' if fails else 'PASS'} ({13-len(fails)}/13)")
sys.exit(1 if fails else 0)
