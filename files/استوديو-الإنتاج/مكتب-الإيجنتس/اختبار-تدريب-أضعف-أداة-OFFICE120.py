#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OFFICE120: تدريب أضعف أداة OFFICE119 بجولتين بذور J ورفض دون
المعيار، وقياس مكرر مزدوج 12 مرة قبل/بعد بلا انخفاض ضجيجي."""
import copy, importlib.util, pathlib, sys
BASE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "team11", BASE.parent / "البرنامج-النهائي/مشغل-فريق-11.py")
team = importlib.util.module_from_spec(spec); spec.loader.exec_module(team)
fails = []
def check(name, cond, detail=""):
    print(("✓ " if cond else "✗ ") + name + ("" if cond else f" | {detail}"))
    if not cond: fails.append(name)
r = team.run_toolctl120_office120(); ds = r["deliveries"]
src = open(team.PROGRAM_PATH, encoding="utf-8").read()
prev = team._toolctl120_prev()
check("أحد عشر بالترتيب وسلسلة متصلة تنتهي عند ناظر",
      [d["agent_id"] for d in ds] == team.CHAIN11_ORDER
      and all(ds[i]["receiver"] == ds[i+1]["sender"] for i in range(10))
      and ds[-1]["receiver"] == "ناظر نوكس — المدير المشرف")
check("الأداة المدرَّبة هي أضعف أداة OFFICE119 الحالية لكل إيجنت",
      all(d["payload"]["result"]["trained_tool"] == prev[d["agent_id"]]["weakest_tool"]
          == d["payload"]["result"]["weakest_tool_before_office119"] for d in ds))
check("تدريب جولتان ببذرة J وتسامح أشد: أولى مرفوضة بسبب وموضع وثانية داخله",
      all(d["payload"]["result"]["training"]["seed"] == f"OFFICE120-{d['agent_id']}-tools-J"
          and d["payload"]["result"]["training"]["round1"]["verdict"] == "rejected_returned"
          and d["payload"]["result"]["training"]["round1"]["reason"]
          and d["payload"]["result"]["training"]["round1"]["position"]
          and d["payload"]["result"]["training"]["round1"]["error"] > d["payload"]["result"]["training"]["tolerance_train"]
          and d["payload"]["result"]["training"]["round2"]["error"] <= d["payload"]["result"]["training"]["tolerance_train"]
          for d in ds))
check("65 أداة مصدرها حرفيًا في برنامج.py",
      sum(len(d["payload"]["result"]["tools"]) for d in ds) == 65
      and all(row["source_token"] in src for d in ds for row in d["payload"]["result"]["tools"]))
check("قياس مكرر 12 مرة مزدوج بمتوسط وانحراف وخطأ معياري لكل أداة",
      all(row["repeats"] == 12 and row["paired_common_random_numbers"]
          and row["score_sd_post"] >= 0 and row["score_sem_post"] >= 0
          and row["success"] for d in ds for row in d["payload"]["result"]["tools"]))
check("لا انخفاض ضجيجي: غير المدرَّبة قبل=بعد حرفيًا والمدرَّبة تحسنت",
      all(row["score_delta_paired"] == 0 for d in ds
          for row in d["payload"]["result"]["tools"] if not row["trained_weakest"])
      and all(d["payload"]["result"]["trained_delta_paired"] > 0
              and d["payload"]["result"]["weighted_delta_paired"] >= 0 for d in ds))
check("مقارنة قبل/بعد مزدوجة ومقابل OFFICE119 المفرد لكل أداة ومتوسط",
      all(abs(row["score_delta_paired"] - round(row["control_score"] - row["score_baseline_repeated"], 2)) < 0.011
          and abs(row["score_delta_vs_office119"] - round(row["control_score"] - row["score_before_office119"], 2)) < 0.011
          for d in ds for row in d["payload"]["result"]["tools"]))
check("متوسط مرجح أساس/بعد محسوب بالأوزان المعلنة",
      all(abs(d["payload"]["result"]["weighted_average"] - round(
          sum(x["control_score"]*x["weight"] for x in d["payload"]["result"]["tools"])
          / sum(x["weight"] for x in d["payload"]["result"]["tools"]), 2)) < 0.011
          for d in ds) and "3 لبوابة" in r["weight_reason"])
check("أضعف أداة الآن هي الأدنى وتمرينها التالي ببذرة OFFICE121",
      all(d["payload"]["result"]["weakest_score"] == min(x["control_score"] for x in d["payload"]["result"]["tools"])
          and "OFFICE121" in d["payload"]["result"]["next_exercise"] for d in ds))
check("معايير مجمدة ببصمة وبذور J جديدة",
      all(d["payload"]["result"]["criteria_frozen_before_run"]
          and len(d["payload"]["result"]["criteria_fingerprint_sha256"]) == 64
          and d["payload"]["sample_seed"] == "OFFICE120-tools-J-20261222" for d in ds))
check("بوابة محتجزة heldout-J معلقة بلا تطبيق ولا إعادة استخدام",
      all(d["payload"]["heldout_gate"]["status"] == "held_pending_human_approval"
          and not d["payload"]["heldout_gate"]["applied"]
          and not d["payload"]["heldout_gate"]["reuse_for_judgment"]
          and "heldout-J" in d["payload"]["heldout_gate"]["seed"] for d in ds))
check("بصمات SHA-256 كاملة للحمولة والمدخلات والمخرجات",
      all(d["fingerprint_sha256"] == team._sha256_full(d["payload"])
          and len(d["inputs_fingerprint_sha256"]) == 64
          and len(d["outputs_fingerprint_sha256"]) == 64 for d in ds))
check("قص/B-roll/نشر pending صفر مطبق/مدرج/منشور",
      all(not row["applied"] and row["inserted"] == 0 and not row["published"]
          for d in ds for row in d["payload"]["result"]["tools"])
      and [d["agent_id"] for d in ds if d["verdict"] == "pending_human_approval"]
          == ["editor-01", "broll-07", "publisher-10"]
      and r["publish"] == "blocked_no_explicit_permission")
check("رفض مزروع لكل بوابة أُرجع لصاحبه ثم قُبل",
      r["rejection_proven_all_11"]
      and all(v["below_standard"]["verdict"] == "rejected_returned"
              and v["after_fix"]["verdict"] == "accepted"
              for v in r["rejection_proofs"].values()))
check("تدقيق ناظر 11 ناجحة 0 مرجعة 0 تعارض وكشف 3/3",
      r["audit"]["metrics"]["handoffs_successful"] == 11
      and not r["audit"]["returned"] and r["drills"]["all_detected"])
check("تقارير الأحد عشر بالصيغة الثابتة ودرجة التحكم",
      len(r["reports"]) == 11 and all(
          all(x in rep for x in ("سوّيت:", "قاعد أسوي الآن:", "الخطوة الجاية:",
              "أحتاج اعتمادك:", "درجتي:", "حدودي:", "متوسطي المرجح", "←"))
          for rep in r["reports"]))
check("درجات رسمية ثابتة L1 و0 مهام حقيقية بلا رفع",
      r["grades_before"] == r["grades_after"] == team.CHAIN11_GRADES
      and all(d["payload"]["level"] == "L1"
              and d["payload"]["real_tasks_reviewed"] == 0
              and not d["self_approved"] for d in ds))
bad = copy.deepcopy(ds[0]); bad["self_approved"] = True
check("اعتماد ذاتي يُرجع لصاحبه",
      team.supervisor_review_toolctl(bad)["verdict"] == "rejected_returned")
print(f"\nOFFICE120: {'PASS' if not fails else 'FAIL ' + str(fails)} ({18-len(fails)}/18)")
sys.exit(1 if fails else 0)
