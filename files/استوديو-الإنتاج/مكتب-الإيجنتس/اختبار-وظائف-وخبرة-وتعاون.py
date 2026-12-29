# -*- coding: utf-8 -*-
"""اختبار OFFICE99: وظيفة←إيجنت واحد، خبرة الأحد عشر، إشراف ناظر نوكس،
أسماء وتقارير ثابتة، معيار احتراف، بلا اعتماد ذاتي.
يفشل exit 1 عند أي كسر، مع حالات سلبية مُدخلة عمدًا."""
import hashlib, importlib.util, json, pathlib, sys
BASE = pathlib.Path(__file__).resolve().parent
STUDIO = BASE.parent
fails = []
def check(name, ok, detail=""):
    print(("✓ " if ok else "✗ ") + name + (f" — {detail}" if detail and not ok else ""))
    if not ok: fails.append(name)

reg = json.loads((BASE / "سجل-الأدوار.json").read_text(encoding="utf-8"))
roles = reg["roles"]; by_id = {r["id"]: r for r in roles}
funcs = reg.get("functions") or []
check("11 دورًا بمعرّفات فريدة", len(roles) == 11 and len(by_id) == 11)
NAMES = {"manager-00": "ناظر نوكس", "producer-01": "مرتّب نوكس",
         "writer-02": "حكّاء نوكس", "editor-01": "محرر نوكس",
         "motion-04": "محرّك نوكس", "audio-05": "صدى نوكس",
         "caption-06": "خطّاط نوكس", "broll-07": "لاقط نوكس",
         "color-08": "ملوّن نوكس", "qc-09": "فاحص نوكس",
         "publisher-10": "ناشر نوكس"}
check("أسماء الأحد عشر مربوطة بمعرّفاتها الصحيحة",
      all(by_id[k].get("display_name") == v for k, v in NAMES.items()))
check("ناظر نوكس مشرف وحيد على العشرة",
      reg.get("supervisor", {}).get("agent_id") == "manager-00"
      and len(reg["supervisor"]["supervises"]) == 10
      and all(r.get("supervisor") == "manager-00" for r in roles
              if r["id"] != "manager-00"))
# وظائف: مسؤول واحد، لا تداخل، تسليم ببصمة، اعتماد بشري في مكانه
ids = [f["id"] for f in funcs]
check("19 وظيفة بمعرّفات فريدة", len(funcs) == 19 and len(set(ids)) == 19, str(ids))
check("كل وظيفة مسؤول واحد معلن موجود",
      all(f.get("owner") in by_id for f in funcs))
check("لا وظيفة بلا مسؤول ولا مسؤول مكرر داخل الوظيفة",
      all(isinstance(f["owner"], str) for f in funcs))
required = {"intake","acceptance","transcript","cut_proposal","clean_version",
  "hook","intro","caption","audio","graphics_broll","motion","color",
  "quality_proof","review","youtube_output","short_tiktok","cover","publish"}
check("وظائف خط خام الشريك كلها مغطاة", required <= set(ids),
      str(required - set(ids)))
check("كل وظيفة مدخلات/مخرجات/بوابة/تسليم ببصمة/مستلم",
      all(f.get("inputs") and f.get("outputs") and f.get("acceptance_gate")
          and "sha256" in f.get("handoff_fingerprint", "")
          and f.get("handoff_to") for f in funcs))
pending = {f["id"] for f in funcs if f["approval"] == "pending_human_approval"}
check("القص وB-roll والنشر فقط باعتماد بشري معلق",
      pending == {"cut_proposal", "graphics_broll", "publish"}, str(pending))
check("المدير لا يملك إلا الإشراف والتنسيق",
      [f["id"] for f in funcs if f["owner"] == "manager-00"] == ["coordination"])
check("لا اعتماد ذاتي في السجل",
      "لا اعتماد ذاتي" in reg["supervisor"]["limits"]
      and all(r["limits"]["human_approval_required"] is True for r in roles))
# بطاقة/playbook: اسم+احتراف+تقرير+بوابة
for r in roles:
    for key in ("card", "playbook"):
        t = (BASE / r[key]).read_text(encoding="utf-8")
        check(f"{r['id']} {key}: اسم واحتراف وتقرير",
              r["display_name"] in t and "لا تسليم أول نتيجة" in t
              and "سوّيت" in t and "قاعد أسوي الآن" in t
              and "بوابة وظيفتي" in t)
# خبرة: 7 عناصر × 11، مستوى بدليل، بوابة محتجزة ببذرة جديدة مجمدة
matrix = json.loads((BASE / "خبرة/مصفوفة-المهارات.json").read_text(encoding="utf-8"))
agents = matrix["agents"]
check("مصفوفة خبرة 11 إيجنت", len(agents) == 11)
seeds = []
for a in agents:
    p = BASE / "خبرة" / f"{a['role_number']}-{a['agent_id']}.txt"
    t = p.read_text(encoding="utf-8") if p.is_file() else ""
    seven = all(f"{i})" in t for i in range(1, 8))
    check(f"خبرة {a['agent_id']}: عناصر سبعة كاملة", seven)
    check(f"خبرة {a['agent_id']}: مهارات مطابقة لوظائفه",
          a["functions"] == by_id[a["agent_id"]]["functions"]
          and len(a["subskills"]) >= 4)
    check(f"خبرة {a['agent_id']}: مستوى بدليل غير مثبت احترافيًا",
          a["level"] == "L1" and "غير مثبت" in a["level_label_ar"]
          and bool(a["evidence"]) and a["real_tasks_reviewed"] == 0)
    g = a["heldout_gate"]; seeds.append(g["seed"])
    crit = f"{a['agent_id']}|{a['acceptance_criteria']}|seed={g['seed']}|frozen-before-run"
    check(f"خبرة {a['agent_id']}: بوابة محتجزة معايير مجمدة ببصمة",
          g["criteria_frozen_before_run"] is True
          and hashlib.sha256(crit.encode()).hexdigest()
          == g["criteria_fingerprint_sha256"]
          and g["status"] == "not_run_next_exercise")
    check(f"خبرة {a['agent_id']}: لا ترقية بلا مراجعة بشرية وهاتف",
          "مراجعة بشرية" in a["promotion_blocked_without"]
          and any("هاتف" in x for x in a["promotion_blocked_without"]))
check("بذور محتجزة جديدة وفريدة", len(set(seeds)) == 11
      and all(s.startswith("EXP99-") for s in seeds))
# خطة تعاون وتنظيم
plan = (BASE / "خطة-التعاون-والإشراف.txt").read_text(encoding="utf-8")
check("خطة تعاون: بروتوكول ومراجعة ومؤشرات",
      all(k in plan for k in ("بطاقة مهمة واحدة", "ستايل واحد",
          "Ask for an edit", "لا افتراضات خفية", "لا اعتماد ذاتي",
          "مراجعة بعد كل مهمة", "مؤشرات تعاون")))
org = (BASE / "خطة-تنظيم-عمل-Muse.txt").read_text(encoding="utf-8")
check("خطة تنظيم عمل Muse كاملة",
      all(k in org for k in ("لوحة مهام واحدة", "لا بناءان متوازيان",
          "آخر توجيه", "أدلة حرفية", "المضغوط معًا", "توقيت الرياض",
          "بلا استخدام اسم المستخدم")))
# مشغّل الفريق: مراجعة مشرف وتقارير وتسليمات بأسماء
spec = importlib.util.spec_from_file_location(
    "team11", STUDIO / "البرنامج-النهائي/مشغل-فريق-11.py")
team = importlib.util.module_from_spec(spec); spec.loader.exec_module(team)
check("أسماء المشغّل مطابقة للسجل",
      all(team.AGENT_NAMES[k][0] == v for k, v in NAMES.items()))
rep = team.agent_report("editor-01", "اقتراح قص", "انتظار اعتماد",
                        "نسخة نظيفة", True, "قص باعتماد بشري", 10.0, "عينة")
check("صيغة تقرير ثابتة كاملة",
      all(k in rep for k in ("[محرر نوكس — الإيجنت المحرر]", "سوّيت:",
          "قاعد أسوي الآن:", "الخطوة الجاية:", "أحتاج اعتمادك: نعم",
          "درجتي: 10.0/10", "حدودي:")))
# سلبي: تسليم ناقص ودون المعيار ومتعارض يُرجع ولا يُمرر
bad = team.supervisor_review([
    {"agent_id": "motion-04", "sender": "محرّك نوكس — الموشن",
     "receiver": "صدى نوكس", "fingerprint": "abc", "gate": "بوابة",
     "score": 4.0, "position": "فريم 120", "verdict": "pass"},
    {"agent_id": "caption-06", "sender": "", "receiver": "لاقط نوكس",
     "fingerprint": "", "gate": "", "score": 9.0, "verdict": "pass",
     "conflict": "كابشن فوق الوجه"},
    {"agent_id": "publisher-10", "sender": "ناشر نوكس — الناشر",
     "receiver": "المستخدم", "fingerprint": "def", "gate": "بوابة نشر",
     "score": 10.0, "verdict": "pending_human_approval",
     "approval_point": {"id": "publish_package"}}])
check("ناظر نوكس يرفض دون المعيار ويرجعه بسبب وفريم",
      bad["metrics"]["handoffs_returned"] == 2
      and any("فريم 120" in p for r in bad["returned"] for p in r["problems"])
      and all(r["passed_through"] is False for r in bad["returned"]))
check("تصعيد بوابة الاعتماد البشري للمستخدم بلا اعتماد ذاتي",
      len(bad["escalations"]) == 1
      and bad["escalations"][0]["escalated_to"] == "human_user"
      and bad["self_approved"] is False and bad["final_approval"] is None)

# OFFICE101: تطبيق فعلي موثق، جولتا مراجعة، مرجع ستايل واحد، درجات صادقة
ledger = json.loads((BASE / "سجل-تشغيل-المكتب-على-عينة.json").read_text(encoding="utf-8"))
report = (BASE / "تقرير-تشغيل-المكتب-على-عينة.txt").read_text(encoding="utf-8")
check("OFFICE111 سجل 11 تسليمًا 8 pass و3 معلقة",
      len(ledger["handoffs"]) == 11
      and [h["status"] for h in ledger["handoffs"]].count("pass") == 8
      and ledger["sign_off"]["pending_approval_points"]
      == ["cut_proposal", "broll_proposal", "publish_package"])
check("OFFICE111 كل إيجنت جولتا مراجعة ضد مرجع ستايل واحد",
      all(h["delivery"]["output"]["professional_review"]["review_rounds"] == 2
          and h["delivery"]["output"]["professional_review"]["style_reference"]
          == "story-nox-vertical-horror-9x16-v1" for h in ledger["handoffs"]))
grades = [h["delivery"]["output"]["professional_review"]["grade"]
          for h in ledger["handoffs"]]
check("OFFICE111 درجات ≥6 وبسقف 8.5 لا 10 خام وتقارب 8.4/8.5",
      all(6 <= g <= 8.5 for g in grades) and set(grades) == {8.4, 8.5}, str(grades))
check("OFFICE111 مراجعات محتوى 30→33 وجولات 22",
      ledger["collaboration_metrics"]["after_office111"]["revisions"] >= 33
      and ledger["collaboration_metrics"]["after_office111"]["review_rounds"] == 22
      and ledger["collaboration_metrics"]["before_office111"]["revisions"] == 30)
check("OFFICE111 تقارير الأحد عشر بصيغة ثابتة وملخص ناظر واحد",
      len(ledger["agent_reports"]) == 11
      and all("سوّيت:" in r and "درجتي:" in r and "حدودي:" in r
              for r in ledger["agent_reports"])
      and report.count("ملخص واحد مجمّع") == 1)
check("OFFICE111 خبرة محدثة بدليل بلا ترقية مستوى",
      all(a.get("last_sample_run", {}).get("id") == "OFFICE111-2026-12-22"
          and a["level"] == "L1" and a["real_tasks_reviewed"] == 0
          for a in agents)
      and all("16) دليل تشغيل OFFICE111" in
              (BASE / "خبرة" / f"{a['role_number']}-{a['agent_id']}.txt")
              .read_text(encoding="utf-8") for a in agents))
noscore = team.supervisor_review([{"agent_id": "audio-05", "sender": "صدى نوكس",
    "receiver": "خطّاط نوكس", "fingerprint": "x", "gate": "بوابة",
    "verdict": "pass", "position": "فريم 24"}])
check("OFFICE111 تسليم بلا درجة يرجع بسبب وفريم",
      noscore["metrics"]["handoffs_returned"] == 1
      and any("فريم 24" in p for p in noscore["returned"][0]["problems"]))
check("OFFICE111 خطاف منقح لا يكشف الجملة كاملة",
      ledger["handoffs"][2]["delivery"]["output"]["role_result"]["hook"]
      == "لا تفتح الباب")
# OFFICE101: تمارين أضعف ثلاثة بالدليل، درجات قبل/بعد، بوابات محتجزة
by_id = {h["agent_id"]: h for h in ledger["handoffs"]}
def rr(aid):
    return by_id[aid]["delivery"]["output"]["role_result"]
def grade(aid):
    return by_id[aid]["delivery"]["output"]["professional_review"]["grade"]
check("OFFICE111 لاقط ثابت 8.4 قص عمودي وتوقيت ومدة ومنطقة محفوظة وصفر مدرج",
      grade("broll-07") == 8.4
      and all(x["duration_s"] >= x["timing"]["window_s"]
              and x["crop_plan"]["upscale_factor"] <= 1.0
              and x["placement"]["caption_band_reserved"] is True
              for x in rr("broll-07")["proposals"]) and rr("broll-07")["broll_included"] == []
      and all(x["crop_plan"]["covers_720x1280"]
              and x["timing"]["keyword"] == "الباب"
              and x["approved"] is False
              for x in rr("broll-07")["proposals"]))
check("OFFICE111 ملوّن ثابت 8.4 سكوبس 4 فريمات ومعاينة لوك بلا تطبيق",
      grade("color-08") == 8.4 and len(rr("color-08")["frames"]) == 4
      and rr("color-08")["grade_applied"] is False
      and rr("color-08")["look_preview"]["range_p5_p95"]
      > rr("color-08")["range_before"] + 5
      and rr("color-08")["look_attempts"][0]["accepted_numeric"] is False)
check("OFFICE111 صدى ثابت 8.4 طاقة وقفة وducking ومغلف ضربة بلا تطبيق",
      grade("audio-05") == 8.4 and rr("audio-05")["mix_applied"] is False
      and rr("audio-05")["hit_proposal"]["in_pause"] is True
      and rr("audio-05")["hit_proposal"]["over_speech"] is False
      and abs(rr("audio-05")["gain_preview"]["lufs"] + 16) <= 0.5)
check("OFFICE111 لا ترقية مستوى ولا مهام حقيقية رغم رفع الدرجات",
      all(a["level"] == "L1" and a["real_tasks_reviewed"] == 0
          for a in agents)
      and ledger["sign_off"]["status"] == "ready_for_human_approval")

check("OFFICE111 محرّك ثابت 8.4 كي فريم ◆ صعود قمة سرعة واحدة وعينات بالأمان",
      grade("motion-04") == 8.4
      and len(rr("motion-04")["keyframes"]) == 3
      and all(k["marker"] == "◆" for k in rr("motion-04")["keyframes"])
      and rr("motion-04")["motion_measure"]["velocity_peaks"] == 1
      and rr("motion-04")["motion_attempts"][0]["accepted_numeric"] is False
      and rr("motion-04")["motion_applied"] is False)
check("OFFICE111 ناشر ثابت 8.4 حزمة محققة وغلاف كلمتين وصفر نشر",
      grade("publisher-10") == 8.4
      and rr("publisher-10")["publish_executed"] is False
      and rr("publisher-10")["package"]["validation"]["forbidden_hits"] == []
      and rr("publisher-10")["package"]["validation"]["part_number"] is False
      and rr("publisher-10")["package"]["cover_layout"]["inside_safe"] is True
      and len(rr("publisher-10")["package"]["cover_text"].split()) == 2)
check("OFFICE111 درجات قبل/بعد مشاركو السلسلة فقط ارتفعوا 8.4→8.5",
      all(ledger["collaboration_metrics"]["before_office111"]["grades"][k] == 8.4
          and ledger["collaboration_metrics"]["after_office111"]["grades"][k] == 8.5
          for k in ("writer-02", "editor-01", "qc-09"))
      and all(ledger["collaboration_metrics"]["before_office111"]["grades"][k]
              == ledger["collaboration_metrics"]["after_office111"]["grades"][k]
              for k in ("manager-00", "producer-01",
                        "motion-04", "audio-05", "caption-06",
                        "broll-07", "color-08", "publisher-10")))
check("OFFICE111 خطّاط ثابت 8.4 فونت مقاس وتوقيت كلمات وCPS وكلمة حمراء واحدة",
      grade("caption-06") == 8.4 and rr("caption-06")["caption_applied"] is False
      and rr("caption-06")["font"]["license"] == "OFL"
      and rr("caption-06")["caption_attempts"][0]["accepted_numeric"] is False
      and rr("caption-06")["caption_attempts"][0]["stale_after_revised_s"][0] == 1.1
      and all(c["box"][0] >= 36 and c["box"][2] <= 684 and c["cps"] <= 17
              for c in rr("caption-06")["cards"])
      and sum(1 for c in rr("caption-06")["cards"] if c["red_word"]) == 1)
check("OFFICE111 صدى ducking محاولة مرفوضة ثم مقبولة وخفض وقفة ≥9dB",
      rr("audio-05")["duck_attempts"][0]["accepted_numeric"] is False
      and rr("audio-05")["duck_preview"]["pause_drop_db"] >= 9
      and abs(rr("audio-05")["duck_preview"]["lufs"] + 16) <= 0.5
      and rr("audio-05")["hit_proposal"]["envelope"]["fits_pause"] is True
      and rr("audio-05")["hit_proposal"]["envelope"]["asset_included"] is False)


check("OFFICE111 لاقط مرشحات قص مقاسة ومركزي مرفوض وsubclip داخل المدة",
      rr("broll-07")["crop_attempts"][0]["accepted_numeric"] is False
      and rr("broll-07")["crop_attempts"][0]["discard_width_pct"] == 68.4
      and all(len(x["crop_candidates"]) == 3
              and x["subclip"]["out_s"] <= x["duration_s"]
              and x["approved"] is False for x in rr("broll-07")["proposals"])
      and rr("broll-07")["broll_included"] == [])
check("OFFICE111 ملوّن موازنة جزئية تخفض الانتشار والأزرق مهيمن بلا تطبيق",
      rr("color-08")["wb_attempts"][0]["accepted_numeric"] is False
      and rr("color-08")["wb_preview"]["channel_spread"]
      <= rr("color-08")["channel_spread_before"] * 0.6
      and rr("color-08")["wb_preview"]["channel_means"]["b"]
      > rr("color-08")["wb_preview"]["channel_means"]["g"]
      and rr("color-08")["grade_applied"] is False)
check("OFFICE111 ناشر غلاف مقاس 140 مرفوض و120 بهامش وحدود منصات وصفر نشر",
      rr("publisher-10")["cover_attempts"][0]["accepted_numeric"] is False
      and rr("publisher-10")["package"]["cover_layout"]["side_margin_px"] >= 64
      and rr("publisher-10")["package"]["validation"]["platform_limits_ok"] is True
      and rr("publisher-10")["publish_executed"] is False)

check("OFFICE111 محرر 8.4→8.5 نقاط قص داخل وقفات بهوامش ومدة نظيفة معاينة بلا تطبيق",
      grade("editor-01") == 8.5 and rr("editor-01")["cut_applied"] is False
      and rr("editor-01")["cut_attempts"][0]["accepted_numeric"] is False
      and rr("editor-01")["timing_measure"]["words_clipped"] == 0
      and rr("editor-01")["timing_measure"]["clean_preview_s"] == 3.76
      and all(c["handle_before_s"] >= 0.04 and c["handle_after_s"] >= 0.04
              and c["status"] == "pending_human_approval"
              for c in rr("editor-01")["timing_measure"]["cut_points"]))
check("OFFICE111 محرّك زوم ◆ مقاس المعدل وسريع مرفوض وصندوق مكبّر بالأمان بلا تطبيق",
      rr("motion-04")["zoom_attempts"][0]["accepted_numeric"] is False
      and rr("motion-04")["zoom_attempts"][0]["peak_rate_pct_s"] > 12
      and rr("motion-04")["zoom_measure"]["peak_rate_pct_s"] <= 12
      and rr("motion-04")["zoom_measure"]["monotonic"] is True
      and len(rr("motion-04")["zoom_keyframes"]) == 3
      and all(k["marker"] == "◆" for k in rr("motion-04")["zoom_keyframes"])
      and rr("motion-04")["zoomed_box"][0] >= 36
      and rr("motion-04")["zoomed_box"][2] <= 684
      and rr("motion-04")["motion_applied"] is False)

check("OFFICE111 صدى ducking فجائي مرفوض وميل 60ms يخفض الانقطاع ≥50% بلا تطبيق",
      rr("audio-05")["ramp_attempts"][0]["accepted_numeric"] is False
      and rr("audio-05")["ramp_attempts"][0]["exit_max_delta"] == 0.044
      and rr("audio-05")["ramp_preview"]["discontinuity_reduction_pct"] >= 50
      and rr("audio-05")["ramp_preview"]["exit_max_delta"] <= 0.025
      and rr("audio-05")["ramp_preview"]["pause_drop_db"] >= 9
      and abs(rr("audio-05")["ramp_preview"]["lufs"] + 16) <= 0.5
      and rr("audio-05")["ramp_preview"]["applied"] is False
      and rr("audio-05")["mix_applied"] is False)
check("OFFICE111 خطّاط تباين أحمر بلا لوحة مرفوض ولوحة ≥4.5 بارتفاع كامل بلا تطبيق",
      rr("caption-06")["readability_attempts"][0]["accepted_numeric"] is False
      and rr("caption-06")["readability_attempts"][0]["red_contrast"] < 4.5
      and rr("caption-06")["readability_preview"]["red_contrast"] >= 4.5
      and rr("caption-06")["readability_preview"]["white_contrast"] >= 4.5
      and all(c["plate_box"][0] >= 36 and c["plate_box"][2] <= 684
              and c["plate_box"][3] <= 1180
              and c["plate_box"][3] - c["plate_box"][1] >= 118
              for c in rr("caption-06")["cards"])
      and rr("caption-06")["readability_preview"]["applied"] is False
      and rr("caption-06")["caption_applied"] is False)

check("OFFICE111 لاقط إضاءة زمنية 3 نقاط وفريم واحد مرفوض وشريط كابشن بلوحة وصفر مدرج",
      rr("broll-07")["temporal_attempts"][0]["accepted_numeric"] is False
      and rr("broll-07")["temporal_attempts"][0]["spreads"] == [7.0, 7.8]
      and all(len(x["temporal_measure"]) == 3
              and all(20 <= m["luma_mean"] <= 65 for m in x["temporal_measure"])
              and x["temporal_spread"] <= 10
              and x["caption_band_max_luma"] <= 75
              and x["caption_plate_required"] is True
              and x["approved"] is False for x in rr("broll-07")["proposals"])
      and rr("broll-07")["broll_included"] == [])
check("OFFICE111 ملوّن صبغة مغسولة مرفوضة ونهائية انحراف ≤10 وتشبع ≥0.40 واتساق زمني بلا تطبيق",
      rr("color-08")["hue_attempts"][0]["accepted_numeric"] is False
      and rr("color-08")["hue_attempts"][0]["hue_shift_deg"] == 15.1
      and rr("color-08")["hue_preview"]["hue_shift_deg"] == 4.0
      and rr("color-08")["hue_preview"]["saturation"] >= 0.40
      and rr("color-08")["hue_preview"]["applied"] is False
      and len(rr("color-08")["hue_temporal"]) == 4
      and rr("color-08")["hue_temporal_spread"] <= 5
      and rr("color-08")["grade_applied"] is False)
check("OFFICE111 ناشر غلاف خارج سكة الواجهة وتباين لوحة وعنوان Shorts بهاشتاق وصفر نشر",
      rr("publisher-10")["rail_attempts"][0]["accepted_numeric"] is False
      and rr("publisher-10")["rail_attempts"][0]["box_x2"] == 670
      and rr("publisher-10")["package"]["cover_layout"]["box"][2] == 598
      and rr("publisher-10")["package"]["cover_layout"]["plate_red_contrast"] >= 4.5
      and rr("publisher-10")["package"]["cover_layout"]["downscale_360_font_px"] >= 40
      and "#" in rr("publisher-10")["package"]["shorts_title_candidate"]
      and rr("publisher-10")["publish_executed"] is False)

check("OFFICE111 مرساة محرر مبصومة 24fps دلتا ضمن فريم وpending بلا تطبيق",
      rr("editor-01")["timing_anchor"]["keyword"] == "الباب"
      and rr("editor-01")["timing_anchor"]["pause_s"] == [1.9, 2.2]
      and rr("editor-01")["timing_anchor"]["cut_point_s"] == 2.05
      and all(abs(v["delta_ms"]) <= 1000 / 24
              for v in rr("editor-01")["timing_anchor"]["frames"].values())
      and rr("editor-01")["timing_anchor"]["applied"] is False
      and rr("editor-01")["cut_applied"] is False)
check("OFFICE111 محرّك استقرار ◆ عند المرساة وإزاحة 2.88 فريم مرفوضة",
      rr("motion-04")["timing_chain"]["anchor_fingerprint"]
      == rr("editor-01")["timing_anchor"]["fingerprint"]
      and rr("motion-04")["timing_chain"]["settle_s"] == 1.3
      and rr("motion-04")["timing_chain"]["settle_delta_ms"] == 0.0
      and rr("motion-04")["chain_attempts"][0]["delta_frames"] == 2.88
      and rr("motion-04")["chain_attempts"][0]["accepted_numeric"] is False
      and rr("motion-04")["motion_applied"] is False)
check("OFFICE111 صدى ضربة عند نقطة قص المرساة وعبث مرفوض وبوابة محتجزة",
      rr("audio-05")["timing_chain"]["hit_at_s"] == 2.05
      and rr("audio-05")["timing_chain"]["hit_delta_ms"] == 0.0
      and rr("audio-05")["timing_chain"]["duck_window_s"] == [1.9, 2.2]
      and rr("audio-05")["chain_attempts"][0]["fingerprint_match"] is False
      and rr("audio-05")["chain_attempts"][0]["accepted_numeric"] is False
      and rr("audio-05")["chain_gate"]["status"] == "held_pending_human_approval"
      and rr("audio-05")["chain_gate"]["applied"] is False
      and rr("audio-05")["mix_applied"] is False)

check("OFFICE111 مرساة خطّاط بصرية مبصومة لوحة وتباين وpending بلا تطبيق",
      rr("caption-06")["visual_anchor"]["plate_box"] == [197, 1040, 523, 1158]
      and rr("caption-06")["visual_anchor"]["card_window_s"] == [0.2, 2.2]
      and rr("caption-06")["visual_anchor"]["red_contrast"] == 4.59
      and rr("caption-06")["visual_anchor"]["applied"] is False
      and rr("caption-06")["caption_applied"] is False)
check("OFFICE111 لاقط لوحة 55% مرفوضة 4.47 و65% تباين 4.81 وعبث مرفوض وصفر مدرج",
      rr("broll-07")["visual_chain"]["anchor_fingerprint"]
      == rr("caption-06")["visual_anchor"]["fingerprint"]
      and rr("broll-07")["visual_chain"]["plate_alpha_required"] == 0.65
      and rr("broll-07")["visual_chain"]["proposals"][0]["red_contrast_55_min"] == 4.47
      and rr("broll-07")["visual_chain"]["proposals"][0]["red_contrast_min"] == 4.81
      and rr("broll-07")["chain_attempts"][0]["fingerprint_match"] is False
      and rr("broll-07")["chain_attempts"][0]["accepted_numeric"] is False
      and rr("broll-07")["broll_included"] == [])
check("OFFICE111 ملوّن تباين مرساة بعد اللوك 5.54 وعبث مرفوض وبوابة محتجزة",
      rr("color-08")["visual_chain_gate"]["after_look"]["red_contrast"] == 5.54
      and rr("color-08")["visual_chain_gate"]["after_look"]["white_contrast"] == 18.81
      and rr("color-08")["visual_chain_gate"]["broll_red_contrast_min"] == 4.81
      and rr("color-08")["chain_attempts"][0]["fingerprint_match"] is False
      and rr("color-08")["visual_chain_gate"]["status"] == "held_pending_human_approval"
      and rr("color-08")["visual_chain_gate"]["applied"] is False
      and rr("color-08")["grade_applied"] is False)


check("OFFICE111 مرساة مرتّب تسليم مبصومة مدة وفريمات وبوابات pending وعبث مرفوض",
      grade("producer-01") == 8.4
      and rr("producer-01")["delivery_anchor"]["duration_s"] == 4.0
      and rr("producer-01")["delivery_anchor"]["frames"] == 96
      and rr("producer-01")["delivery_anchor"]["pending_gates"]
      == ["cut_proposal", "broll_proposal", "publish_package"]
      and rr("producer-01")["delivery_anchor"]["real_raw_verified"] is False
      and rr("producer-01")["delivery_anchor"]["applied"] is False
      and rr("producer-01")["chain_attempts"][0]["fingerprint_match"] is False
      and rr("producer-01")["chain_attempts"][0]["accepted_numeric"] is False)
check("OFFICE111 فاحص 8.4→8.5 مرساة مطابقة دلتا مدة وعبث مرفوض وبوابة QC محتجزة",
      grade("qc-09") == 8.5
      and rr("qc-09")["delivery_chain"]["anchor_fingerprint"]
      == rr("producer-01")["delivery_anchor"]["fingerprint"]
      and rr("qc-09")["delivery_chain"]["fingerprint_match"] is True
      and rr("qc-09")["delivery_chain"]["duration_delta_s"] <= 0.05
      and rr("qc-09")["chain_attempts"][0]["fingerprint_match"] is False
      and rr("qc-09")["qc_gate"]["status"] == "held_pending_human_approval"
      and rr("qc-09")["qc_gate"]["applied"] is False)
check("OFFICE111 ناشر حزمة مطابقة مرساة وبوابة فاحص وعبث مرفوض وبوابة محتجزة وصفر نشر",
      rr("publisher-10")["delivery_chain"]["anchor_fingerprint"]
      == rr("producer-01")["delivery_anchor"]["fingerprint"]
      and rr("publisher-10")["delivery_chain"]["qc_gate_fingerprint"]
      == rr("qc-09")["qc_gate"]["fingerprint"]
      and rr("publisher-10")["delivery_chain"]["package_duration_s"]
      == rr("publisher-10")["delivery_chain"]["anchor_duration_s"]
      and rr("publisher-10")["delivery_chain"]["package_canvas"] == [720, 1280]
      and rr("publisher-10")["chain_attempts"][0]["fingerprint_match"] is False
      and rr("publisher-10")["delivery_chain_gate"]["status"]
      == "held_pending_human_approval"
      and rr("publisher-10")["delivery_chain_gate"]["applied"] is False
      and rr("publisher-10")["publish_executed"] is False)

check("OFFICE111 حكّاء 8.4→8.5 مرساة خطاف SHA-256 كاملة ≤7 بلا حرق/اختراع ومحاولات مرفوضة",
      grade("writer-02") == 8.5
      and rr("writer-02")["hook"] == "لا تفتح الباب"
      and rr("writer-02")["hook_anchor"]["hook_words"] == 3
      and rr("writer-02")["hook_anchor"]["withheld_count"] == 3
      and rr("writer-02")["hook_anchor"]["ending_revealed"] is False
      and rr("writer-02")["hook_anchor"]["events_invented"] is False
      and len(rr("writer-02")["hook_anchor"]["fingerprint_sha256"]) == 64
      and all(x["accepted_numeric"] is False
              for x in rr("writer-02")["hook_attempts"]))
check("OFFICE111 محرر استهلك مرساة الخطاف اقتراح قص pending بلا حذف/تعديل أصل وعبث مرفوض",
      rr("editor-01")["hook_chain"]["anchor_fingerprint_sha256"]
      == rr("writer-02")["hook_anchor"]["fingerprint_sha256"]
      and rr("editor-01")["hook_chain"]["fingerprint_match"] is True
      and rr("editor-01")["hook_chain"]["proposed_cut_s"] == 2.05
      and rr("editor-01")["hook_chain"]["status"] == "pending_human_approval"
      and rr("editor-01")["hook_chain"]["applied"] is False
      and rr("editor-01")["hook_chain"]["auto_delete"] is False
      and rr("editor-01")["hook_chain"]["original_modified"] is False
      and rr("editor-01")["hook_chain_attempts"][0]["fingerprint_match"] is False
      and rr("editor-01")["cut_applied"] is False)
check("OFFICE111 فاحص أغلق سلسلة الخطاف ببوابة محتجزة ببذور جديدة وعبث مرفوض",
      rr("qc-09")["hook_chain_gate"]["anchor_fingerprint_sha256"]
      == rr("writer-02")["hook_anchor"]["fingerprint_sha256"]
      and rr("qc-09")["hook_chain_gate"]["editor_chain_anchor_match"] is True
      and len(set(rr("qc-09")["hook_chain_gate"]["heldout_seeds"])) == 3
      and all(x.startswith("OFFICE111-")
              for x in rr("qc-09")["hook_chain_gate"]["heldout_seeds"])
      and len(rr("qc-09")["hook_chain_gate"]["criteria_fingerprint_sha256"]) == 64
      and rr("qc-09")["hook_chain_gate"]["status"] == "held_pending_human_approval"
      and rr("qc-09")["hook_chain_gate"]["applied"] is False
      and rr("qc-09")["hook_chain_attempts"][0]["fingerprint_match"] is False)

print(f"\nOFFICE99+111: {'FAIL' if fails else 'PASS'} ({len(fails)} فشل)")
sys.exit(1 if fails else 0)
