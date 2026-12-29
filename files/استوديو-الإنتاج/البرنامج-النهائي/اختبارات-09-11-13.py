#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات معزولة 09/11/13 (عامل ج): روبريك بمراجع مسماة وحجب تحت 6،
مشغّل فريق كودي بتسليم وحجب اعتماد، keep-going محدود بسجل برهان.
لا لمس برنامج.py ولا STATE ولا حالة البناء ولا اللقطة المجمدة."""
import importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PASS = FAIL = 0

def check(name, cond, extra=""):
    global PASS, FAIL
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""))
    PASS, FAIL = PASS + bool(cond), FAIL + (not cond)

def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

GOOD_MOVES = [{"kind": "push_in", "motive": "تصعيد", "easing": "ease_inout_sine",
               "amplitude": 0.12, "duration_s": 3.0}]
GOOD_SCENES = [
    {"name": "أ", "screen_dir": "يمين", "light_dir": "يسار", "palette": (20, 20, 30),
     "subject_x": 0.5, "style": "داكن", "shock_words": 1,
     "exit_velocity": 0.3, "entry_velocity": 0.3},
    {"name": "ب", "screen_dir": "يمين", "light_dir": "يسار", "palette": (25, 22, 34),
     "subject_x": 0.55, "style": "داكن", "shock_words": 0,
     "exit_velocity": 0.3, "entry_velocity": 0.32}]
HUMAN_OK = {"تكوين": 8, "نص_وقراءة": 8, "صوت_ومزامنة": 8, "وحدة_ستايل": 8}

def main():
    r09 = load("rubric09", "روبريك-موشن-09.py")
    t11 = load("team11", "مشغل-فريق-11.py")
    k13 = load("keep13", "استمرار-محدود-13.py")
    tmp = tempfile.mkdtemp(prefix="p09-11-13-")

    # ---- 09 روبريك ----
    doc = r09.rubric_document()
    check("09 مراجع مسماة 8 حرفيًا", doc["references_total"] == 8)
    check("09 كل معيار له مرجع مسمى",
          all(v["references"] for v in doc["criteria"].values())
          and len(doc["criteria"]) == 6)
    names = {r["name"] for r in r09.PROFESSIONAL_REFERENCES}
    check("09 أسماء مهنية حقيقية مسماة",
          {"Saul Bass", "Buck", "Imaginary Forces"} <= names, str(sorted(names)))
    check("09 إعلان لا ادعاء اطلاع", "لا يُدَّعى اطلاع" in doc["references_disclaimer"])
    good = r09.score_shot({"name": "جيدة", "moves": GOOD_MOVES,
                           "scenes": GOOD_SCENES, "human_scores": HUMAN_OK})
    check("09 لقطة جيدة درجة >=8 وغير محجوبة",
          good["score_1_10"] >= 8 and not good["ship_blocked"],
          f"score={good['score_1_10']} detail={good['detail']}")
    bad = r09.score_shot({"name": "سيئة",
                          "moves": [{"kind": "pan_left", "motive": "عبث",
                                     "easing": "linear", "amplitude": 0.9,
                                     "duration_s": 0.1}],
                          "scenes": [GOOD_SCENES[0],
                                     dict(GOOD_SCENES[1], screen_dir="يسار",
                                          style="آخر", shock_words=3,
                                          entry_velocity=1.4)],
                          "human_scores": {k: 3 for k in HUMAN_OK}})
    check("09 لقطة سيئة تحت 6 محجوبة إعادة",
          bad["score_1_10"] < 6 and bad["ship_blocked"] and bad["verdict"] == "إعادة",
          f"score={bad['score_1_10']} detail={bad['detail']}")
    check("09 قياس linear بلا مبرر ظاهر في الملاحظات",
          any("linear" in n for n in bad["measurement_notes"]))
    prov = r09.score_shot({"name": "مؤقتة", "moves": GOOD_MOVES, "scenes": GOOD_SCENES})
    check("09 بلا حكم بشري مؤقتة ومحجوبة لا مخترعة",
          prov["provisional"] and prov["ship_blocked"]
          and len(prov["missing_human"]) == 4)
    gate = r09.gate_shots([{"name": "جيدة", "moves": GOOD_MOVES,
                            "scenes": GOOD_SCENES, "human_scores": HUMAN_OK},
                           {"name": "سيئة", "moves": [], "scenes": [],
                            "human_scores": {k: 2 for k in HUMAN_OK}}])
    check("09 بوابة تحجب الشحن كله بلقطة تحت 6",
          gate["ship_allowed"] is False and gate["redo"] == ["سيئة"])
    try:
        r09.score_shot({"name": "x", "human_scores": {"تكوين": 11}})
        check("09 درجة بشرية خارج 1-10 مرفوضة", False)
    except ValueError:
        check("09 درجة بشرية خارج 1-10 مرفوضة", True)

    # ---- 09 أدلة موشن مقاسة فعليًا (مشروع/تصدير قائم) ----
    studio = os.path.dirname(HERE)
    with open(os.path.join(studio, "مشاريع",
                           "مشروع-تايملاين-قابل-للتحرير.json"),
              encoding="utf-8") as f:
        timeline = json.load(f)
    with open(os.path.join(studio, "عينة-المحرر", "مشروع-عينة.json"),
              encoding="utf-8") as f:
        cards_proj = json.load(f)
    composite = dict(timeline, cards=cards_proj["cards"], moves=GOOD_MOVES)
    ev = r09.measure_motion_evidence(
        project=composite,
        export_path=os.path.join(studio, "عينات-المراحل", "موشن-داخلي.mp4"),
        source_label="عينة مركبة قائمة: تايملاين+بطاقات+موشن-داخلي")
    m = ev["metrics"]
    check("09 أدلة مركبة: قطع/تغير بصري من التصدير فعليًا",
          m["duration_s"] == 6.0 and m["cuts_count"] == 1
          and m["cut_rate_per_min"] == 10.0
          and m["visual_change_mean"] > 0
          and m["visual_change_p95"] > m["visual_change_median"]
          and ev["metrics_source"]["visual_change_mean"] == "export"
          and len(ev["source"]["export_sha256"]) == 64,
          str(m))
    check("09 أدلة مركبة: زوم/كابشن من المشروع فعليًا بمصدر معلن",
          m["zoom_samples"] == 1 and abs(m["zoom_max_peak_pct_s"] - 6.28) < 0.01
          and m["caption_entries"] == 2 and m["caption_first_entry_s"] == 0.0
          and m["caption_mean_duration_s"] == 2.0
          and m["caption_max_chars_per_sec"] == 9.5
          and ev["metrics_source"]["zoom_max_peak_pct_s"] == "project"
          and ev["metrics_source"]["caption_entries"] == "project")
    check("09 انتقالات معلنة بلا مدة: عدد مقاس ومدة null لا مخترعة",
          m["transition_count"] == 3
          and m["transition_mean_duration_s"] is None
          and m["transition_max_duration_s"] is None
          and any("بلا مدة" in n for n in ev["notes"]))
    check("09 أدلة ليست حكمًا بشريًا معلنًا",
          ev["human_judgment"] is False
          and "ليست حكمًا بصريًا بشريًا" in ev["disclaimer"])
    ev_card = r09.score_shot({"name": "مركبة", "motion_evidence": ev})
    check("09 أدلة بلا بشر: مقاس بسقف 8 والحجب البشري باقٍ كاملًا",
          ev_card["detail"] == {"حركة_وكاميرا": 8.0, "استمرارية": 8.0}
          and ev_card["provisional"] and ev_card["ship_blocked"]
          and len(ev_card["missing_human"]) == 4
          and ev_card["verdict"] == "مؤقت_بانتظار_حكم_بشري",
          f"{ev_card['score_1_10']} {ev_card['detail']}")
    ev_full = r09.score_shot({"name": "مركبة", "motion_evidence": ev,
                              "human_scores": HUMAN_OK})
    check("09 أدلة+بشر كامل: غير محجوبة ولا درجة فوق سقف الأدلة",
          not ev_full["ship_blocked"] and ev_full["score_1_10"] == 8.0)
    partial = r09.score_shot({"name": "جزئي", "motion_evidence": ev,
                              "human_scores": {"تكوين": 9, "وحدة_ستايل": 9}})
    check("09 أدلة لا تملأ معيارًا بشريًا ناقصًا",
          partial["ship_blocked"] and len(partial["missing_human"]) == 2
          and "نص_وقراءة" not in partial["detail"])
    ev_gate = r09.gate_shots([
        {"name": "كاملة", "motion_evidence": ev, "human_scores": HUMAN_OK},
        {"name": "مؤقتة", "motion_evidence": ev}])
    check("09 بوابة: مؤقتة بالأدلة تحجب الشحن كله",
          ev_gate["ship_allowed"] is False
          and ev_gate["ship_blocked_shots"] == ["مؤقتة"])
    # خصومات عتبات معلنة على المقاس فقط، وتحت 6 يبقى إعادة
    extreme = json.loads(json.dumps(ev))
    extreme["metrics"].update({
        "duration_s": 20.0, "cuts_count": 20, "cut_rate_per_min": 60.0,
        "zoom_max_peak_pct_s": 30.0, "transition_count": 4,
        "transition_mean_duration_s": 1.0,
        "transition_max_duration_s": 2.0})
    pen = r09.evidence_penalties(extreme)
    check("09 خصومات مقاسة معلنة: زوم سريع وقطع كثيف وانتقال طويل",
          pen["motion_penalty"] == 2.0 and pen["continuity_penalty"] == 2.5,
          str(pen))
    extreme_card = r09.score_shot(
        {"name": "متطرفة", "motion_evidence": extreme,
         "human_scores": {k: 5 for k in HUMAN_OK}})
    check("09 أدلة متطرفة+بشر ضعيف تحت 6 إعادة محجوبة",
          extreme_card["score_1_10"] < 6 and extreme_card["ship_blocked"]
          and extreme_card["verdict"] == "إعادة",
          f"{extreme_card['score_1_10']} {extreme_card['detail']}")
    # مشروع فقط: كي فريمات+text_delay، بصري null معلن لا مخترع
    proj_only = r09.measure_motion_evidence(project={
        "name": "مشاهد وكي فريمات",
        "scenes": [{"duration": 3.0, "text_delay": 0.5},
                   {"duration": 3.0, "text_delay": 1.0}],
        "keyframes": [{"t": 0, "scale": 1.0}, {"t": 3, "scale": 1.12}]})
    check("09 مشروع فقط: زوم كي فريم وتأخير نص مقاسان وبصري null",
          proj_only["metrics"]["zoom_samples"] == 1
          and abs(proj_only["metrics"]["zoom_mean_abs_pct_s"] - 3.78) < 0.01
          and proj_only["detail"]["project"]["scene_text_delays_s"]
          == [0.5, 1.0]
          and proj_only["metrics"]["visual_change_mean"] is None
          and proj_only["metrics"]["caption_entries"] == 0)
    # تصدير فقط قائم: قطع متعددة وزوم مقدّر بأزواج مقبولة معلنة
    expo_only = r09.measure_motion_evidence(
        export_path=os.path.join(studio, "عينة-الاستوديو.mp4"))
    check("09 تصدير فقط: قطع/انتقالات/زوم من البكسل وكابشن null",
          expo_only["metrics"]["cuts_count"] >= 3
          and expo_only["metrics"]["transition_max_duration_s"] is not None
          and expo_only["detail"]["export"]["zoom_estimate"]
              ["accepted_pairs"] >= 1
          and expo_only["metrics"]["caption_entries"] == 0
          and expo_only["metrics"]["caption_first_entry_s"] is None,
          str(expo_only["metrics"]))
    check("09 وثيقة الروبريك تعلن الأدلة وحجب البشر بلا تغيير",
          doc["measured_evidence"]["human_block_unchanged"] is True
          and doc["measured_evidence"]["feeds_criteria"]
          == ["حركة_وكاميرا", "استمرارية"]
          and len(doc["measured_evidence"]["metrics"]) == 18)
    # رفض صريح: أدلة فاسدة/ناقصة/غير متسقة/مدّعية حكمًا
    def corrupt(mutate):
        bad_ev = json.loads(json.dumps(ev))
        mutate(bad_ev)
        return bad_ev
    for label, bad_ev in [
            ("مقياس ناقص", corrupt(lambda e: e["metrics"].pop("duration_s"))),
            ("مقياس مجهول", corrupt(
                lambda e: e["metrics"].update({"درجة_ذوق": 9}))),
            ("قيمة NaN", corrupt(
                lambda e: e["metrics"].update(
                    {"zoom_max_peak_pct_s": float("nan")}))),
            ("عدد bool", corrupt(
                lambda e: e["metrics"].update({"cuts_count": True}))),
            ("معدل قطع غير متسق", corrupt(
                lambda e: e["metrics"].update({"cut_rate_per_min": 99.0}))),
            ("ادعاء حكم بشري", corrupt(
                lambda e: e.update({"human_judgment": True}))),
            ("حكم مضمّن", corrupt(lambda e: e.update({"verdict": "اعتماد"}))),
            ("بلا مصدر", corrupt(lambda e: e["source"].update({"label": " "}))),
            ("كابشن متناقض", corrupt(
                lambda e: e["metrics"].update({"caption_entries": 0})))]:
        try:
            r09.score_shot({"name": "فاسدة", "motion_evidence": bad_ev})
            check(f"09 أدلة {label} مرفوضة صراحة", False)
        except ValueError:
            check(f"09 أدلة {label} مرفوضة صراحة", True)
    # رفض صريح: قياس من مدخل فاسد/ناقص
    for label, fn in [
            ("بلا أي مصدر", lambda: r09.measure_motion_evidence()),
            ("مشروع فارغ", lambda: r09.measure_motion_evidence(project={})),
            ("كليب بلا مدة", lambda: r09.measure_motion_evidence(
                project={"clips": [{"src": "x.mp4"}]})),
            ("بطاقة مقلوبة", lambda: r09.measure_motion_evidence(
                project={"cards": [{"start": 2, "end": 1,
                                    "caption": "x"}]})),
            ("زوم بلا سعة", lambda: r09.measure_motion_evidence(
                project={"moves": [{"kind": "push_in",
                                    "duration_s": 2.0}]})),
            ("تصدير مفقود", lambda: r09.measure_motion_evidence(
                export_path=os.path.join(studio, "لا-يوجد-09.mp4"))),
            ("تصدير ليس فيديو", lambda: r09.measure_motion_evidence(
                export_path=os.path.join(
                    studio, "مشاريع", "مشروع-تايملاين-قابل-للتحرير.json")))]:
        try:
            fn()
            check(f"09 قياس {label} مرفوض صراحة", False)
        except ValueError:
            check(f"09 قياس {label} مرفوض صراحة", True)

    # ---- 11 مشغّل فريق ----
    roles = t11.load_roles()
    check("11 أدوار المكتب القائم 11 من playbooks", len(roles) == 11,
          str(sorted(roles)))
    sample = t11.run_sample_task()
    check("11 عينة دورين محرر+QA بتسليمين",
          [h["role"] for h in sample["handoffs"]] == ["03", "09"]
          and all(h["delivery"] for h in sample["handoffs"]))
    check("11 بصمة تسليم المحرر = مدخل QA حرفيًا",
          sample["handoffs"][0]["delivery"]["output_fingerprint"]
          == sample["handoffs"][1]["handoff_in"]["input_fingerprint"])
    check("11 QA قاس فعليًا 3/3", sample["handoffs"][1]["delivery"]["output"]
          == {"checks": {"clips>=2": True, "total_matches": True,
                         "all_positive": True}, "passed": 3, "of": 3})
    check("11 نجاح = جاهز لاعتماد بشري فقط لا اعتماد ذاتي ولا نشر",
          sample["sign_off"]["status"] == "ready_for_human_approval"
          and sample["final_approval"] is None
          and sample["publish"] == "blocked_no_explicit_permission")
    ledger_path = os.path.join(tmp, "سجل-تسليم-11.json")
    fp = t11.write_ledger(sample, ledger_path)
    with open(ledger_path, encoding="utf-8") as f:
        saved = json.load(f)
    check("11 سجل تسليم JSON مكتوب ببرهان وبصمة ملف",
          len(fp) == 16 and saved["sign_off"]["status"] == "ready_for_human_approval"
          and all(h["delivery"]["evidence"] for h in saved["handoffs"]))
    missing = t11.run_team_task({"title": "نقص", "input": {}},
                                ["03", "09"], {"03": lambda h: {"output": 1,
                                                                "evidence": "برهان"}})
    check("11 نقص تسليم QA يحجب الاعتماد آليًا",
          missing["sign_off"]["status"] == "blocked"
          and any("09" in r for r in missing["sign_off"]["reasons"]))
    no_ev = t11.run_team_task({"title": "بلا برهان", "input": {}}, ["03", "09"],
                              {"03": lambda h: {"output": 1},
                               "09": lambda h: {"output": 2, "evidence": "x",
                                                "verdict": "pass"}})
    check("11 تسليم بلا برهان يحجب", no_ev["sign_off"]["status"] == "blocked")
    bad_fp = t11.run_team_task({"title": "بصمة", "input": {}}, ["03", "09"],
                               {"03": lambda h: {"output": 1, "evidence": "x",
                                                 "output_fingerprint": "0" * 16},
                                "09": lambda h: {"output": 2, "evidence": "x",
                                                 "verdict": "pass"}})
    check("11 بصمة غير مطابقة تحجب", bad_fp["sign_off"]["status"] == "blocked")
    qa_fail = t11.run_team_task({"title": "رفض", "input": {}}, ["03", "09"],
                                {"03": lambda h: {"output": 1, "evidence": "x"},
                                 "09": lambda h: {"output": 2, "evidence": "x",
                                                  "verdict": "fail"}})
    check("11 حكم QA رافض يحجب", qa_fail["sign_off"]["status"] == "blocked")
    for label, assign in [("دور واحد", ["03"]), ("ناشر", ["03", "10"]),
                          ("مجهول", ["03", "99"]), ("مكرر", ["03", "03"])]:
        try:
            t11.run_team_task({"title": "x", "input": {}}, assign, {})
            check(f"11 تعيين {label} مرفوض", False)
        except t11.TeamError:
            check(f"11 تعيين {label} مرفوض", True)
    prop = sample["proposed_missing_role"]
    check("11 دور مقترح مفقود واحد بمخرجاته غير مفعّل",
          prop["status"] == "proposed_not_active"
          and len(prop["checks"]) == 4 and len(prop["outputs"]) == 3)

    # ---- 11 ربط سجل مكتب الإيجنتس فعليًا ----
    reg = t11.load_office_registry()
    check("11 سجل المكتب 11 دورًا 00..10 بمعرّفات فريدة",
          sorted(reg) == [f"{i:02d}" for i in range(11)]
          and len({r["agent_id"] for r in reg.values()}) == 11
          and reg["03"]["agent_id"] == "editor-01"
          and reg["09"]["agent_id"] == "qc-09",
          str([reg[k]["agent_id"] for k in sorted(reg)]))
    check("11 كل دور بطاقة+playbook مقروءان مبصومان بحدود وبوابة",
          all(r["card_text"].strip() and r["playbook_text"].strip()
              and len(r["card_fingerprint"]) == 16
              and len(r["playbook_fingerprint"]) == 16
              and all(r["limits"].values()) and r["handoff_gate"]
              and r["agent_id"] in r["card_text"]
              for r in reg.values()))
    seen_ctx = {}
    def ctx_handler(h):
        seen_ctx[h["to_role"]] = h["role_context"]
        return {"output": {"role": h["to_role"]}, "evidence": "سياق مقروء",
                "verdict": "pass"}
    ctx_run = t11.run_team_task({"title": "سياق", "input": {}},
                                ["03", "09"],
                                {"03": ctx_handler, "09": ctx_handler})
    check("11 نصا البطاقة والplaybook يصلان معالج كل دور فعليًا",
          "editor-01" in seen_ctx["03"]["card_text"]
          and seen_ctx["03"]["playbook_text"].strip()
          and "qc-09" in seen_ctx["09"]["card_text"]
          and seen_ctx["09"]["playbook_text"].strip())
    check("11 السجل يبصم البطاقات ولا يدعي إيجنتس LLM مشغَّلين",
          ctx_run["execution"]["llm_agents_running"] is False
          and ctx_run["execution"]["kind"]
          == "deterministic_code_handlers_not_llm_agents"
          and ctx_run["office_registry"]["roles_total"] == 11
          and ctx_run["assignments"][0]["card_fingerprint"]
          == reg["03"]["card_fingerprint"]
          and ctx_run["paid"] == "blocked"
          and ctx_run["broll"] == "blocked_without_approval"
          and ctx_run["auto_delete"] is False)
    qa_called = []
    halted = t11.run_team_task(
        {"title": "وقف", "input": {}}, ["03", "09"],
        {"03": lambda h: {"output": 1, "evidence": "x", "verdict": "fail"},
         "09": lambda h: qa_called.append(1) or
         {"output": 2, "evidence": "x", "verdict": "pass"}})
    check("11 فشل خطوة يوقف ما بعدها ويحجب (لا تسليم فوق فشل)",
          halted["sign_off"]["status"] == "blocked" and not qa_called
          and halted["handoffs"][1]["delivery"] is None
          and any("لم يُنفذ" in p for p in halted["handoffs"][1]["problems"]))
    office_copy = os.path.join(tmp, "مكتب-منسوخ")
    shutil.copytree(t11.OFFICE_DIR, office_copy,
                    ignore=shutil.ignore_patterns("*.mp4", "مهمة-*"))
    reg_path = os.path.join(office_copy, "سجل-الأدوار.json")
    with open(reg_path, encoding="utf-8") as f:
        mutated = json.load(f)
    mutated["roles"][3]["limits"]["no_publish"] = False
    with open(reg_path, "w", encoding="utf-8") as f:
        json.dump(mutated, f, ensure_ascii=False)
    try:
        t11.load_office_registry(office_copy)
        check("11 سجل بحد نشر معطّل مرفوض صراحة", False)
    except t11.TeamError as e:
        check("11 سجل بحد نشر معطّل مرفوض صراحة", "no_publish" in str(e))
    try:
        t11.load_office_registry(tmp)
        check("11 مكتب بلا سجل أدوار مرفوض", False)
    except t11.TeamError:
        check("11 مكتب بلا سجل أدوار مرفوض", True)

    # ---- 11 محرر←QA فعليًا عبر CLI برنامج.py على عينة مركبة ----
    office = t11.run_office_sample_task()
    ed, qa = office["handoffs"]
    check("11 عينة مكتب: editor-01 ثم qc-09 بلا مشاكل",
          [h["agent_id"] for h in office["handoffs"]]
          == ["editor-01", "qc-09"]
          and not ed["problems"] and not qa["problems"],
          f"{ed['problems']} {qa['problems']}")
    check("11 محرر نفذ preset+plan CLI حقيقيين خروج 0",
          [c["exit_code"] for c in ed["delivery"]["output"]["cli"]] == [0, 0]
          and "preset" in ed["delivery"]["output"]["cli"][0]["command"]
          and "plan" in ed["delivery"]["output"]["cli"][1]["command"]
          and all(ed["delivery"]["output"]["checks"].values())
          and ed["delivery"]["output"]["plan"]["words_covered"] == 6
          and ed["delivery"]["output"]["plan"]["scenes"] >= 1,
          str(ed["delivery"]["output"]["plan"]))
    check("11 QA نفذ proof CLI حقيقيًا ناجحًا درجة >=6 فحوص 5/5",
          qa["delivery"]["output"]["cli"][0]["exit_code"] == 0
          and "proof" in qa["delivery"]["output"]["cli"][0]["command"]
          and qa["delivery"]["output"]["passed"] == 5
          and qa["delivery"]["output"]["of"] == 5
          and qa["delivery"]["output"]["proof"]["verdict"] == "pass"
          and qa["delivery"]["output"]["proof"]["score_1_10"] >= 6,
          str(qa["delivery"]["output"]["proof"]))
    check("11 بصمة تسليم المحرر = مدخل QA في عينة المكتب",
          ed["delivery"]["output_fingerprint"]
          == qa["handoff_in"]["input_fingerprint"]
          and qa["handoff_in"]["role_card_fingerprint"]
          == reg["09"]["card_fingerprint"])
    check("11 عينة مكتب نجاحها اعتماد بشري فقط بلا نشر/ذاتي",
          office["sign_off"]["status"] == "ready_for_human_approval"
          and office["final_approval"] is None
          and office["publish"] == "blocked_no_explicit_permission")
    broken = t11.run_office_sample_task(video_path=t11.SAMPLE_TRANSCRIPT)
    check("11 proof فاشل على مدخل غير فيديو يحجب الاعتماد",
          broken["sign_off"]["status"] == "blocked"
          and broken["handoffs"][1]["delivery"]["verdict"] == "fail"
          and broken["final_approval"] is None,
          str(broken["sign_off"]["reasons"]))

    # ---- 11 فريق كامل 00..10 (إكمال بند 11) ----
    full = t11.run_full_office_sample_task()
    fh = full["handoffs"]
    check("11 كامل: الأدوار الأحد عشر بترتيب 00..10 ومعرّفاتها",
          [h["role"] for h in fh] == [f"{i:02d}" for i in range(11)]
          and [h["agent_id"] for h in fh]
          == ["manager-00", "producer-01", "writer-02", "editor-01",
              "motion-04", "audio-05", "caption-06", "broll-07",
              "color-08", "qc-09", "publisher-10"]
          and full["full_office"]["order"] == [h["role"] for h in fh],
          str([(h["role"], h["status"]) for h in fh]))
    check("11 كامل: 8 pass و3 معلقة قص/B-roll/نشر بلا مشاكل",
          [h["status"] for h in fh]
          == ["pass", "pass", "pass", "pending_human_approval", "pass",
              "pass", "pass", "pending_human_approval", "pass", "pass",
              "pending_human_approval"]
          and not any(h["problems"] for h in fh)
          and full["sign_off"]["pending_approval_points"]
          == ["cut_proposal", "broll_proposal", "publish_package"]
          and [p["role"] for p in full["human_approval_points"]]
          == ["03", "07", "10"]
          and all(p["status"] == "pending_human_approval"
                  for p in full["human_approval_points"]))
    check("11 كامل: بصمة مخرج كل دور = مدخل التالي حرفيًا وحدود مفعلة",
          all(fh[i]["delivery"]["output_fingerprint"]
              == fh[i + 1]["handoff_in"]["input_fingerprint"]
              for i in range(10))
          and all(h["limits"] and all(h["limits"].values()) for h in fh)
          and all(h["delivery"]["evidence"] for h in fh))
    check("11 كامل: كل فحوص الأدوار ناجحة بأعدادها",
          all(all(h["delivery"]["output"]["checks"].values()) for h in fh),
          str({h["role"]: h["delivery"]["output"]["checks"] for h in fh
               if not all(h["delivery"]["output"]["checks"].values())}))
    cli_roles = [h["role"] for h in fh if h["delivery"]["output"]["cli"]]
    # OFFICE99: ناظر نوكس إشراف فقط وحكّاء نوكس خطاف بلا CLI قص؛
    # الاستلام لمرتّب نوكس والمحاولات لمحرر نوكس — CLI لثمانية أدوار تنفيذية
    check("11 كامل: CLI حقيقي خروج 0 لثمانية أدوار تنفيذية والمشرف والكاتب والناشر بلا CLI تنفيذي",
          cli_roles == ["01", "03", "04", "05", "06", "07", "08", "09"]
          and all(c["exit_code"] == 0 for h in fh
                  for c in h["delivery"]["output"]["cli"])
          and fh[10]["delivery"]["output"]["cli"] == [])
    pub_out = fh[10]["delivery"]["output"]["role_result"]
    broll_out = fh[7]["delivery"]["output"]["role_result"]
    check("11 كامل: صفر نشر/B-roll مدرج/حذف/اعتماد ذاتي",
          full["sign_off"]["status"] == "ready_for_human_approval"
          and full["final_approval"] is None
          and full["publish"] == "blocked_no_explicit_permission"
          and full["auto_delete"] is False
          and pub_out["publish_executed"] is False
          and pub_out["package"]["broll_included"] == []
          and broll_out["broll_included"] == []
          and len(broll_out["proposals"]) >= 1
          and all(p["license_verified"] and not p["approved"]
                  and not p["auto_insert"] for p in broll_out["proposals"])
          and fh[3]["delivery"]["output"]["role_result"]["cut_applied"]
          is False)
    check("11 كامل: قياسات صوت/تلوين/QC حقيقية بلا تطبيق مدّعى",
          fh[5]["delivery"]["output"]["role_result"]["measured"]["silent"]
          is False
          and fh[5]["delivery"]["output"]["role_result"]["mix_applied"]
          is False
          and fh[8]["delivery"]["output"]["role_result"]["grade_applied"]
          is False
          and fh[9]["delivery"]["output"]["role_result"]["proof"]["verdict"]
          == "pass"
          and fh[9]["delivery"]["output"]["role_result"]["passed"] == 10)
    full_path = os.path.join(tmp, "سجل-فريق-كامل-11.json")
    full_fp = t11.write_ledger(full, full_path)
    with open(full_path, encoding="utf-8") as f:
        full_saved = json.load(f)
    check("11 كامل: سجل JSON مكتوب 11 تسليمًا ببصمة ملف",
          len(full_fp) == 16 and len(full_saved["handoffs"]) == 11
          and full_saved["sign_off"]["pending_approval_points"]
          == ["cut_proposal", "broll_proposal", "publish_package"])
    full_broken = t11.run_full_office_sample_task(
        video_path=t11.SAMPLE_TRANSCRIPT)
    # OFFICE99: فشل الاستلام عند مرتّب نوكس (01) لا المشرف (00)
    check("11 كامل مكسور: فشل الاستلام عند المنتج يحجب ويوقف الباقي not_run",
          full_broken["sign_off"]["status"] == "blocked"
          and full_broken["handoffs"][0]["status"] == "pass"
          and full_broken["handoffs"][1]["status"] == "failed"
          and all(h["status"] == "not_run" and h["delivery"] is None
                  for h in full_broken["handoffs"][2:])
          and full_broken["final_approval"] is None,
          str(full_broken["sign_off"]["reasons"][:2]))

    # ---- 11 معلّق/blocked/حدود/ادعاءات محظورة (وحدة) ----
    pend = t11.run_team_task(
        {"title": "معلق", "input": {}}, ["03", "09"],
        {"03": lambda h: {"output": {"cut_applied": False},
                          "evidence": "قص مقترح",
                          "verdict": "pending_human_approval",
                          "approval_point": {
                              "id": "cut_proposal",
                              "status": "pending_human_approval"}},
         "09": lambda h: {"output": 2, "evidence": "فحص",
                          "verdict": "pass"}})
    check("11 معلّق لا يوقف التالي ولا يُحتسب اعتمادًا",
          pend["sign_off"]["status"] == "ready_for_human_approval"
          and pend["sign_off"]["pending_approval_points"] == ["cut_proposal"]
          and pend["handoffs"][1]["status"] == "pass"
          and pend["final_approval"] is None)
    self_appr = t11.run_team_task(
        {"title": "ذاتي", "input": {}}, ["03", "09"],
        {"03": lambda h: {"output": 1, "evidence": "x",
                          "verdict": "pending_human_approval",
                          "approval_point": {"id": "cut_proposal",
                                             "status": "approved"}},
         "09": lambda h: {"output": 2, "evidence": "x", "verdict": "pass"}})
    check("11 اعتماد ذاتي في نقطة معلقة يحجب ويوقف",
          self_appr["sign_off"]["status"] == "blocked"
          and self_appr["handoffs"][1]["status"] == "not_run")
    blocked = t11.run_team_task(
        {"title": "محجوب", "input": {}}, ["07", "09"],
        {"07": lambda h: {"output": {"broll_included": []},
                          "evidence": "بحث مكتبة", "verdict": "blocked",
                          "blocked_reason": "لا مقترح مرخص مطابق"},
         "09": lambda h: {"output": 2, "evidence": "x", "verdict": "pass"}})
    check("11 blocked بسبب مسمى يحجب ويوقف بلا نجاح مخترع",
          blocked["sign_off"]["status"] == "blocked"
          and blocked["handoffs"][0]["status"] == "blocked"
          and any("لا مقترح مرخص" in r
                  for r in blocked["sign_off"]["reasons"])
          and blocked["handoffs"][1]["status"] == "not_run")
    for label, out in [("نشر منفذ", {"publish_executed": True}),
                       ("B-roll مدرج", {"broll_included": ["x.mp4"]}),
                       ("حذف آلي", {"auto_delete": True})]:
        claim = t11.run_team_task(
            {"title": label, "input": {}}, ["03", "09"],
            {"03": lambda h, _o=out: {"output": _o, "evidence": "x",
                                      "verdict": "pass"},
             "09": lambda h: {"output": 2, "evidence": "x",
                              "verdict": "pass"}})
        check(f"11 ادعاء {label} في التسليم يحجب",
              claim["sign_off"]["status"] == "blocked"
              and any("ادعاء محظور" in r
                      for r in claim["sign_off"]["reasons"]))
    disabled_roles = json.loads(json.dumps(
        {k: {kk: vv for kk, vv in v.items()
             if kk not in ("card_text", "playbook_text")}
         for k, v in reg.items()}))
    disabled_roles["03"]["limits"]["no_publish"] = False
    try:
        t11.run_team_task({"title": "حد معطل", "input": {}}, ["03", "09"],
                          {}, roles=disabled_roles)
        check("11 حد معطّل في دور معيّن مرفوض قبل التنفيذ", False)
    except t11.TeamError as e:
        check("11 حد معطّل في دور معيّن مرفوض قبل التنفيذ",
              "no_publish" in str(e))
    for label, assign in [("مدير افتراضيًا", ["00", "09"]),
                          ("ناشر افتراضيًا", ["03", "10"])]:
        try:
            t11.run_team_task({"title": "x", "input": {}}, assign, {})
            check(f"11 تعيين {label} مرفوض بلا allow_gate_roles", False)
        except t11.TeamError:
            check(f"11 تعيين {label} مرفوض بلا allow_gate_roles", True)

    # ---- 13 keep-going ----
    demo_ledger = os.path.join(tmp, "سجل-13.jsonl")
    demo = k13.run_demo(ledger_path=demo_ledger)
    check("13 برهان فعلي: معايير في الجولة 3/5",
          demo["stopped_by"] == "criteria" and demo["success"] is True
          and demo["rounds_run"] == 3,
          f"rounds={demo['rounds_run']} {demo['announcement']}")
    check("13 كل جولة أمر ومخرجات وبصمة 16",
          all(r["command"] and r["output"] and len(r["output_fingerprint"]) == 16
              for r in demo["rounds"])
          and [r["output"]["square"] for r in demo["rounds"]] == [16, 25, 36])
    with open(demo_ledger, encoding="utf-8") as f:
        lines = f.read().strip().splitlines()
    check("13 سجل برهان JSONL سطر واحد كامل",
          len(lines) == 1 and json.loads(lines[0])["rounds_run"] == 3)
    limited = k13.keep_going_bounded(
        lambda n, prev: {"command": f"محاولة {n}", "output": {"n": n}},
        lambda o: False, max_rounds=2, label="حد-فقط")
    check("13 حد الجولات يوقف بلا نجاح وإعلان صريح",
          limited["stopped_by"] == "round-limit" and limited["success"] is False
          and limited["rounds_run"] == 2
          and "وقفها حد الجولات" in limited["announcement"]
          and "ليست نجاحًا" in limited["announcement"])
    def boom(n, prev):
        raise RuntimeError("عطل مقصود")
    err = k13.keep_going_bounded(boom, lambda o: True, max_rounds=3, label="خطأ")
    check("13 خطأ خطوة وقوف صريح مسجل لا نجاح",
          err["stopped_by"] == "error" and err["success"] is False
          and "عطل مقصود" in err["rounds"][0]["error"])
    for label, kw in [("حد صفر", dict(max_rounds=0)),
                      ("حد 21", dict(max_rounds=21)),
                      ("حد bool", dict(max_rounds=True))]:
        try:
            k13.keep_going_bounded(lambda n, p: 1, lambda o: True, **kw)
            check(f"13 {label} مرفوض", False)
        except ValueError:
            check(f"13 {label} مرفوض", True)
    try:
        k13.keep_going_bounded(None, lambda o: True)
        check("13 بلا خطوة مرفوض", False)
    except ValueError:
        check("13 بلا خطوة مرفوض", True)

    print(f"\n{PASS}/{PASS + FAIL} ناجح")
    return 1 if FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
