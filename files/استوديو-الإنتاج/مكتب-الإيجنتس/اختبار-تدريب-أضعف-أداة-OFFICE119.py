#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OFFICE119: تدريب أضعف أداة لكل إيجنت من OFFICE118 بجولتين ببذور I
ورفض دون المعيار، ثم إعادة قياس كل الأدوات ومقارنة قبل/بعد لكل أداة
ومتوسط مرجح؛ بلا رفع رسمي وبلا قص/B-roll/نشر فعلي."""
import copy, importlib.util, pathlib, sys
BASE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "team11", BASE.parent / "البرنامج-النهائي/مشغل-فريق-11.py")
team = importlib.util.module_from_spec(spec); spec.loader.exec_module(team)
fails = []
def check(name, cond, detail=""):
    print(("✓ " if cond else "✗ ") + name + ("" if cond else f" | {detail}"))
    if not cond: fails.append(name)

r = team.run_toolctl119_office119()
ds = r["deliveries"]
src = open(team.PROGRAM_PATH, encoding="utf-8").read()
check("أحد عشر بالترتيب ناظر←…←ناشر←ناظر وسلسلة متصلة",
      [d["agent_id"] for d in ds] == team.CHAIN11_ORDER
      and all(ds[i]["receiver"] == ds[i + 1]["sender"] for i in range(10))
      and ds[-1]["receiver"] == "ناظر نوكس — المدير المشرف")
check("الأداة المدرَّبة هي أضعف أداة OFFICE118 المعلنة لكل إيجنت",
      all(d["payload"]["result"]["trained_tool"]
          == team.TOOLCTL119_WEAKEST118[d["agent_id"]]
          == d["payload"]["result"]["weakest_tool_before_office118"]
          for d in ds))
check("تدريب جولتان ببذرة I وتسامح أشد: أولى مرفوضة بسبب وموضع وثانية داخله",
      all(d["payload"]["result"]["training"]["seed"]
          == f"OFFICE119-{d['agent_id']}-tools-I"
          and abs(d["payload"]["result"]["training"]["tolerance_train"]
                  - round(d["payload"]["result"]["training"]
                          ["tolerance_measure"] * 0.7, 3)) < 1e-9
          and d["payload"]["result"]["training"]["round1"]["verdict"]
          == "rejected_returned"
          and d["payload"]["result"]["training"]["round1"]["reason"]
          and d["payload"]["result"]["training"]["round1"]["position"]
          and d["payload"]["result"]["training"]["round1"]["error"]
          > d["payload"]["result"]["training"]["tolerance_train"]
          and d["payload"]["result"]["training"]["round2"]["error"]
          <= d["payload"]["result"]["training"]["tolerance_train"]
          for d in ds))
check("65 أداة أعيد قياسها ومصدرها حرفيًا في برنامج.py",
      sum(len(d["payload"]["result"]["tools"]) for d in ds) == 65
      and all(row["source_token"] in src and row["source"]
              for d in ds for row in d["payload"]["result"]["tools"]))
check("كل أداة جولتان في إعادة القياس: أولى مرفوضة وثانية ناجحة",
      all(row["attempt1"]["verdict"] == "rejected_returned"
          and row["attempt1"]["error"] > row["tolerance"]
          and row["success"] and row["errors"]["round2"] <= row["tolerance"]
          and row["rework_rounds"] == 1
          for d in ds for row in d["payload"]["result"]["tools"]))
check("مقارنة قبل/بعد لكل أداة: درجة OFFICE118 ودلتا محسوبة",
      all(row["score_before_office118"] is not None
          and abs(row["score_delta"] - round(
              row["control_score"] - row["score_before_office118"], 2)) < 0.011
          for d in ds for row in d["payload"]["result"]["tools"]))
check("الأداة المدرَّبة تحسنت بعد التدريب عند الأحد عشر",
      all(d["payload"]["result"]["trained_delta"] > 0
          and d["payload"]["result"]["trained_score_after"]
          > d["payload"]["result"]["trained_score_before"] for d in ds))
check("متوسط مرجح قبل/بعد ودلتا محسوبة بالأوزان المعلنة",
      all(abs(d["payload"]["result"]["weighted_average"] - round(
          sum(x["control_score"] * x["weight"]
              for x in d["payload"]["result"]["tools"])
          / sum(x["weight"] for x in d["payload"]["result"]["tools"]), 2))
          < 0.011
          and abs(d["payload"]["result"]["weighted_delta"] - round(
              d["payload"]["result"]["weighted_average"]
              - d["payload"]["result"]
              ["weighted_average_before_office118"], 2)) < 0.011
          for d in ds) and "3 لبوابة" in r["weight_reason"])
check("أضعف أداة الآن هي الأدنى وتمرينها التالي ببذرة OFFICE120",
      all(d["payload"]["result"]["weakest_score"] == min(
          x["control_score"] for x in d["payload"]["result"]["tools"])
          and "OFFICE120" in d["payload"]["result"]["next_exercise"]
          for d in ds))
check("معايير مجمدة ببصمة قبل التشغيل وبذور I جديدة تمامًا",
      all(d["payload"]["result"]["criteria_frozen_before_run"]
          and len(d["payload"]["result"]["criteria_fingerprint_sha256"]) == 64
          and d["payload"]["sample_seed"] == "OFFICE119-tools-I-20261222"
          for d in ds))
check("بوابة محتجزة لكل إيجنت: حكم معلق بلا تطبيق ولا إعادة استخدام",
      all(d["payload"]["heldout_gate"]["status"]
          == "held_pending_human_approval"
          and not d["payload"]["heldout_gate"]["applied"]
          and not d["payload"]["heldout_gate"]["reuse_for_judgment"]
          and "heldout-I" in d["payload"]["heldout_gate"]["seed"]
          for d in ds))
check("بصمات SHA-256 كاملة للحمولة والمدخلات والمخرجات",
      all(d["fingerprint_sha256"] == team._sha256_full(d["payload"])
          and len(d["inputs_fingerprint_sha256"]) == 64
          and len(d["outputs_fingerprint_sha256"]) == 64 for d in ds))
check("قص/B-roll/نشر pending بصفر مطبق/مدرج/منشور",
      all(not row["applied"] and row["inserted"] == 0
          and not row["published"]
          for d in ds for row in d["payload"]["result"]["tools"])
      and [d["agent_id"] for d in ds
           if d["verdict"] == "pending_human_approval"]
      == ["editor-01", "broll-07", "publisher-10"]
      and r["publish"] == "blocked_no_explicit_permission")
check("رفض مزروع دون المعيار لكل بوابة أُرجع لصاحبه ثم قُبل بعد الإصلاح",
      r["rejection_proven_all_11"]
      and all(v["below_standard"]["verdict"] == "rejected_returned"
              and v["after_fix"]["verdict"] == "accepted"
              for v in r["rejection_proofs"].values()))
check("تدقيق ناظر: 11 ناجحة 0 مرجعة 0 تعارض وكشف ناقص/معدّل/متعارض 3/3",
      r["audit"]["metrics"]["handoffs_successful"] == 11
      and not r["audit"]["returned"] and r["drills"]["all_detected"])
check("تقارير الأحد عشر بالصيغة الثابتة مع قبل/بعد ودرجة التحكم",
      len(r["reports"]) == 11
      and all("سوّيت:" in x and "قاعد أسوي الآن:" in x
              and "الخطوة الجاية:" in x and "أحتاج اعتمادك:" in x
              and "درجتي:" in x and "حدودي:" in x
              and "متوسطي المرجح" in x and "←" in x
              for x in r["reports"]))
check("درجات رسمية ثابتة 8.5/8.4 ومستوى L1 و0 مهام حقيقية بلا رفع",
      r["grades_before"] == r["grades_after"] == team.CHAIN11_GRADES
      and all(d["payload"]["level"] == "L1"
              and d["payload"]["real_tasks_reviewed"] == 0
              and not d["self_approved"] for d in ds))
bad = copy.deepcopy(ds[0]); bad["self_approved"] = True
check("اعتماد ذاتي يُرجع لصاحبه",
      team.supervisor_review_toolctl(bad)["verdict"] == "rejected_returned")
print(f"\nOFFICE119: {'PASS' if not fails else 'FAIL ' + str(fails)} "
      f"({18 - len(fails)}/18)")
sys.exit(1 if fails else 0)
