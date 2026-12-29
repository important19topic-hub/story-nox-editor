#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات معزولة Prompt 10: مشروع تالٍ يقرأ القواعد فعلًا، مخالفة
تُحجب/تُحذّر برسالة، غياب الملف يفشل بوضوح، خطاف ما بعد الرندر يقترح
بلا اعتماد آلي ولا لمس لملف القواعد. كل شيء في مجلد مؤقت + نسخة من
ملف القواعد الحقيقي؛ لا لمس للأصل ولا STATE ولا حالة البناء."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import hashlib, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
REAL_RULES = os.path.join(STUDIO, "تحسين-مكتبة", "ج", "قواعد-منزل.json")
PASS = FAIL = 0

def check(name, cond, extra=""):
    global PASS, FAIL
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""))
    PASS, FAIL = PASS + bool(cond), FAIL + (not cond)

def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

def project(spec):
    return {"name": "مشروع-تالٍ-اختبار", "house_spec": spec,
            "timeline": {"tracks": [
                {"kind": "video", "clips": [
                    {"id": "v1", "kind": "video", "text": ""}]},
                {"kind": "caption", "clips": [
                    {"id": "c1", "kind": "text", "text": "بداية"}]}]},
            "approvals": {}}

def main():
    tmp = tempfile.mkdtemp(prefix="house10-")
    rules_copy = os.path.join(tmp, "قواعد-منزل.json")
    shutil.copyfile(REAL_RULES, rules_copy)
    os.environ["STORY_NOX_HOUSE_RULES_PATH"] = rules_copy
    h = load_mod("house10_test", os.path.join(HERE, "قواعد-منزل-10.py"))
    real = read_json(REAL_RULES)

    # 1) مشروع تالٍ يقرأ القواعد فعلًا: نسخة/عدد/هاش من الملف نفسه
    ok_spec = {"transition_s": 0.2, "graphics_clear_of_face": True}
    rep = h.consult_project(project(ok_spec), phase="open")
    check("استشارة فعلية: consulted + نسخة الملف الحقيقية",
          rep["consulted"] and rep["rules_version"] == real["نسخة"]
          and rep["rules_count"] == len(real["قواعد"]),
          f"version={rep['rules_version']} count={rep['rules_count']}")
    check("هاش القواعد مطابق للملف المقروء",
          rep["rules_sha256"] == hashlib.sha256(
              open(rules_copy, "rb").read()).hexdigest())
    check("مشروع ملتزم: لا مخالفات ولا حجب",
          rep["violations"] == [] and not rep["blocked"],
          f"warnings={[w['id'] for w in rep['warnings']]}")

    # 2) العتبة من الملف لا من الكود: تعديل نسخة الاختبار يغيّر الحكم
    data = read_json(rules_copy)
    for r in data["قواعد"]:
        if r["id"] == "R01":
            r["فحص"] = "transition_s<=0.1"
    json.dump(data, open(rules_copy, "w", encoding="utf-8"),
              ensure_ascii=False)
    rep2 = h.consult_project(project(ok_spec), phase="pre_render")
    check("تغيير عتبة الملف (0.6←0.1) يجعل 0.2 مخالفة R01 محجوبة",
          rep2["blocked"] and rep2["blocking_ids"] == ["R01"],
          rep2["violations"][0]["تفصيل"] if rep2["violations"] else "")
    shutil.copyfile(REAL_RULES, rules_copy)   # استرجاع النسخة الحقيقية

    # 3) مخالفات مسماة تُحجب قبل الرندر برسالة صريحة
    bad = {"transition_s": 2.0, "graphics_over_face": True}
    try:
        h.enforce(project(bad), phase="pre_render")
        check("حجب قبل الرندر", False, "لم يُرفع استثناء")
    except h.HouseViolationError as e:
        msg = str(e)
        check("حجب قبل الرندر برسالة R01+R02",
              "R01" in msg and "R02" in msg and "حجب قواعد المنزل" in msg,
              msg.replace("\n", " / "))
    # صناديق متداخلة هندسيًا تحجب أيضًا بلا إعلان صريح
    boxes = {"transition_s": 0.2, "face_box": [0.3, 0.1, 0.7, 0.5],
             "graphics_boxes": [[0.4, 0.4, 0.9, 0.6]]}
    repb = h.consult_project(project(boxes), phase="pre_render")
    check("تداخل صندوق جرافيك مع وجه الراوي = R02 محجوبة",
          repb["blocked"] and "R02" in repb["blocking_ids"])

    # 4) عند الفتح: تحذير صريح لا حجب، وغير المعلن لا يمر صامتًا
    repo = h.consult_project(project({}), phase="open")
    wids = [w["id"] for w in repo["warnings"]]
    check("فتح بلا إعلانات: تحذيرات R01/R02/R05 صريحة وبلا حجب",
          not repo["blocked"] and {"R01", "R02", "R05"} <= set(wids),
          f"warnings={wids}")

    # 5) فحص بصري/صوتي قبل التسليم يحجب التسليم
    repd = h.consult_project(project(ok_spec), phase="pre_delivery",
                             delivery={"proof_verdict": "pass",
                                       "visual_check": True,
                                       "audio_check": False})
    check("تسليم بلا فحص صوتي = R05 محجوب",
          repd["blocked"] and repd["blocking_ids"] == ["R05"],
          repd["violations"][0]["تفصيل"])
    repd2 = h.consult_project(project(ok_spec), phase="pre_delivery",
                              delivery={"proof_verdict": "pass",
                                        "visual_check": True,
                                        "audio_check": True})
    check("تسليم مفحوص بصريًا وصوتيًا وproof pass = لا حجب",
          not repd2["blocked"] and repd2["violations"] == [])

    # 6) غياب الملف يفشل بوضوح لا صمتًا ولا إعادة إنشاء
    missing = os.path.join(tmp, "غير-موجود.json")
    try:
        h.consult_project(project(ok_spec), phase="open",
                          explicit_path=missing)
        check("غياب ملف القواعد يفشل", False, "مرّ صامتًا")
    except h.HouseRulesError as e:
        check("غياب ملف القواعد يفشل بوضوح ولا يُنشأ بديل",
              "مفقودة" in str(e) and not os.path.exists(missing), str(e))
    corrupt = os.path.join(tmp, "فاسد.json")
    open(corrupt, "w").write("{ليس json")
    try:
        h.load_rules(corrupt)
        check("ملف فاسد يفشل", False)
    except h.HouseRulesError as e:
        check("ملف قواعد فاسد يفشل بوضوح", "فاسدة" in str(e) or
              "غير مقروءة" in str(e), str(e))

    # 7) خطاف ما بعد الرندر: اقتراح pending بلا اعتماد ولا لمس للقواعد
    before = hashlib.sha256(open(rules_copy, "rb").read()).hexdigest()
    hook = h.post_render_hook(
        project({**ok_spec, "caption_y_ratio": 0.35}),
        {"export": "نهائي.mp4", "proof_verdict": "pass",
         "duration_s": 12.5})
    after = hashlib.sha256(open(rules_copy, "rb").read()).hexdigest()
    check("خطاف ما بعد الرندر يقترح أنماطًا pending_review",
          len(hook["proposed"]) >= 3 and all(
              p["status"] == "pending_review" and not p["auto_adopted"]
              for p in hook["proposed"]),
          f"proposed={[p['pattern'] for p in hook['proposed']]}")
    check("لا اعتماد آلي: ملف القواعد لم يُمس (هاش ثابت)",
          before == after == hook["rules_sha256"])
    hook2 = h.post_render_hook(
        project({**ok_spec, "caption_y_ratio": 0.35}),
        {"export": "نهائي.mp4", "proof_verdict": "pass",
         "duration_s": 12.5})
    check("تكرار نفس النمط المعلّق لا يكرر الاقتراح",
          hook2["proposed"] == [])

    # 8) ربط برنامج.py القانوني: فتح مشروع تالٍ يستشير، وغياب الملف
    #    يفشل عند الفتح، ومخالفة تحجب run_project_file قبل أي رندر
    prog = load_mod("final_prog_house10", os.path.join(HERE, "برنامج.py"))
    sample = os.path.join(STUDIO, "دمج-موحد", "أ", "عينة",
                          "مشروع-موحد-عينة.json")
    proj, kind, _ = prog.load_project(sample)
    check("برنامج.py load_project يستشير القواعد عند الفتح",
          prog.HOUSE_LAST_CONSULT and
          prog.HOUSE_LAST_CONSULT["consulted"] and
          prog.HOUSE_LAST_CONSULT["rules_version"] == real["نسخة"],
          f"project={proj.name} kind={kind}")
    os.environ["STORY_NOX_HOUSE_RULES_PATH"] = missing
    try:
        prog.load_project(sample)
        check("فتح بلا ملف قواعد يفشل في برنامج.py", False)
    except Exception as e:
        check("فتح بلا ملف قواعد يفشل بوضوح في برنامج.py",
              "قواعد المنزل" in str(e) and "مفقودة" in str(e),
              type(e).__name__)
    os.environ["STORY_NOX_HOUSE_RULES_PATH"] = rules_copy
    bad_proj = read_json(sample)
    bad_proj.setdefault("house_spec", {}).update(
        {"transition_s": 3.0, "graphics_over_face": True})
    bad_path = os.path.join(tmp, "مشروع-مخالف.json")
    json.dump(bad_proj, open(bad_path, "w", encoding="utf-8"),
              ensure_ascii=False)
    out_dir = os.path.join(tmp, "ناتج")
    try:
        # base_dir لمجلد العينة حتى يجد Q5 مصدره فيصل الحجب لقواعد
        # المنزل نفسها (بلا ذلك يحجب Q5 أولًا لمصدر مفقود في tmp)
        prog.run_project_file(bad_path, out_dir,
                              base_dir=os.path.dirname(sample))
        check("run_project_file يحجب المخالف قبل الرندر", False)
    except Exception as e:
        rendered = os.path.isdir(out_dir) and any(
            f.endswith(".mp4") for _, _, fs in os.walk(out_dir)
            for f in fs)
        check("run_project_file يحجب المخالف قبل أي رندر",
              "حجب قواعد المنزل" in str(e) and not rendered,
              str(e).replace("\n", " / ")[:160])

    # 9) Prompt10 mining: استخراج من fixtures بشكل الصادرات الفعلية
    #    (قيم منقولة من عينة/ناتج: proof/Q3/Q5/Q6/تكامل/موحد/Q2)
    mine_dir = os.path.join(tmp, "صادرات"); os.makedirs(mine_dir)
    def w(name, obj):
        path = os.path.join(mine_dir, name)
        if isinstance(obj, str):
            open(path, "w", encoding="utf-8").write(obj)
        else:
            json.dump(obj, open(path, "w", encoding="utf-8"),
                      ensure_ascii=False)
        return path
    proof = {"ملف": "نهائي-بكابشن.mp4", "verdict": "pass",
             "درجة_من_10": 10.0, "مدة_ثانية": 4.0,
             "فيديو": {"codec": "h264", "مقاس": "720x1280", "fps": 24.0},
             "علو": {"LUFS": -15.45, "ذروة_dBTP": -11.21, "LRA": 0.1}}
    paths = [w("أ-proof.json", proof),
             w("ب-proof.json", {**proof, "حجم_بايت": 236292}),
             w("ج-proof.json", {**proof, "حجم_بايت": 236368}),
             w("نسخة-مطابقة-proof.json", proof),   # محتوى مكرر حرفيًا
             w("نهائي.تقرير-علو-Q3.json",
               {"schema": "story-nox-q3-export-gate/1",
                "gate": "Q3-loudness", "verdict": "pass_with_not_applicable",
                "fully_verified": False,
                "measured": {"final": {"integrated_lufs": -15.45,
                                       "true_peak_dbtp": -11.21}},
                "not_applicable": [{"check": "dialogue_to_bed_ratio_db",
                                    "kind": "stem_not_provided"}]}),
             w("تقرير-الخط-الموحد.json",
               {"schema": "story-nox-unified/2", "pipeline_ok": True,
                "caption_y": {"caption_y_ratio": 0.82, "saved": False},
                "captions": {"font_family": "Noto Kufi Arabic",
                             "caption_style": "karaoke"},
                "gates": {"mean_luma": 0.2185,
                          "proof": {"lufs": -15.45, "pass": True}}}),
             w("سجل-انتقالات-Q5.json",
               {"gate": "Q5-transitions-conform", "verdict": "pass",
                "decisions": [{"cut_id": "ق1", "transition": "dissolve",
                               "duration_s": 0.3}],
                "fps_conform": {"timeline_fps": 24}}),
             w("سجل-زوم-Q6.json",
               {"version": "zoom-camera-q6/1", "ok": True, "moves": [],
                "config": {"max_scale_rate_pct_per_sec": 10.0}}),
             w("تقرير-تكامل-Q1-Q6.json",
               {"schema": "story-nox-q-integration/1",
                "sign_off_blocked": True,
                "dimensions": {"Q5_transitions": {"verdict": "pass"},
                               "Q3_loudness": {
                                   "verdict": "pass_with_not_applicable"}}}),
             w("تدقيق-آخر-5-تصديرات-Q2.txt",
               "تدقيق Q2 — آخر 5 تصديرات فعلية\nالأبعاد 720x1280\n"
               "FAIL Fontname \"Noto Kufi Arabic\" ≠ Almarai\n"
               "FAIL MarginV 205 ≠ 180\nصندوق الكابشن غائب\n"),
             w("فاسد-proof.json", "{ليس json"),
             w("ناقص-تقرير-علو-Q3.json",
               {"schema": "story-nox-q3-export-gate/1",
                "gate": "Q3-loudness", "verdict": "pass"}),
             w("مجهول.json", {"شيء": 1}),
             os.path.join(mine_dir, "غير-موجود-proof.json")]
    rules_before = hashlib.sha256(open(rules_copy, "rb").read()).hexdigest()
    block_before = h.consult_project(project(bad), phase="pre_render")
    mined = h.mine_export_reports(paths)          # عتبة افتراضية 3 معلنة
    by_pat = {(p["pattern"], json.dumps(p["value"], ensure_ascii=False)): p
              for p in mined["proposals"]}
    check("mining: عتبة معلنة ومصادر معدودة بلا ادعاء 40 فيديو",
          mined["min_repeat"] == 3 and mined["sources_scanned"] == len(paths)
          and "40" in mined["note"], f"scanned={mined['sources_scanned']} "
          f"distinct={mined['sources_distinct']}")
    check("mining: المكرر حرفيًا مصدر واحد (distinct لا يضخم العدّ)",
          mined["sources_distinct"] == 9,
          f"distinct={mined['sources_distinct']} kinds={mined['sources_by_kind']}")
    dim = by_pat.get(("export_dimensions", '"720x1280"'))
    check("mining: نمط متكرر بمصدره وعدّته وقيمته (أبعاد ×4 متميزة)",
          dim and dim["count"] == 4 and len(dim["sources"]) == 5
          and set(dim["source_kinds"]) == {"proof", "q2_audit"},
          json.dumps(dim, ensure_ascii=False)[:200] if dim else "غائب")
    lufs = by_pat.get(("export_lufs", "-15.45"))
    check("mining: LUFS -15.45 من proof+Q3+موحد (5 متميزة)",
          lufs and lufs["count"] == 5 and set(lufs["source_kinds"]) ==
          {"proof", "q3_loudness", "unified_report"},
          f"count={lufs['count'] if lufs else None}")
    check("mining: كل اقتراح pending_review فقط وبلا اعتماد آلي",
          mined["proposals"] and not mined["auto_adopted"] and all(
              p["status"] == "pending_review" and not p["auto_adopted"]
              and p["count"] >= 3 and p["sources"]
              for p in mined["proposals"]),
          f"proposals={len(mined['proposals'])}")
    below = {(p["pattern"], json.dumps(p["value"], ensure_ascii=False))
             for p in mined["below_threshold"]}
    check("mining: دون العتبة معلن لا اقتراح (Q5/Q6/تكامل مرة واحدة)",
          ("q5_transition", '"dissolve"') in below
          and ("q6_max_scale_rate_pct_per_sec", "10.0") in below
          and ("q2_audit_fail", '"Fontname"') in below
          and all(p["count"] < 3 for p in mined["below_threshold"]),
          f"below={len(mined['below_threshold'])}")
    reasons = " | ".join(r["reason"] for r in mined["rejected"])
    check("mining: فاسد/ناقص/مجهول/مفقود يُرفض صراحة بأسباب",
          len(mined["rejected"]) == 4 and "JSON فاسد" in reasons
          and "Q3 بلا" in reasons and "شكل غير معروف" in reasons
          and "غير موجود" in reasons, reasons)
    try:
        h.mine_export_reports(paths, min_repeat=1)
        check("mining: عتبة 1 مرفوضة", False)
    except h.HouseRulesError as e:
        check("mining: عتبة تكرار <2 ترفض صراحة", "عتبة" in str(e), str(e))
    # كتابة الاقتراحات: ملف معلّق فقط، بلا تكرار، والقواعد لا تُمس
    prop_path = os.path.join(tmp, "اقتراحات-للمراجعة.jsonl")
    m1 = h.mine_export_reports(paths, proposals_path=prop_path)
    m2 = h.mine_export_reports(paths, proposals_path=prop_path)
    lines = [json.loads(x) for x in open(prop_path, encoding="utf-8")]
    check("mining: كتابة pending فقط مرة واحدة بلا تكرار معلّق",
          len(m1["written"]) == len(mined["proposals"])
          and m2["written"] == [] and len(lines) == len(m1["written"])
          and all(x["status"] == "pending_review" for x in lines),
          f"written={len(m1['written'])} lines={len(lines)}")
    rules_after = hashlib.sha256(open(rules_copy, "rb").read()).hexdigest()
    block_after = h.consult_project(project(bad), phase="pre_render")
    check("mining: ملف القواعد لم يُمس وحجب R01/R02 القائم لم يتغير",
          rules_before == rules_after == mined["rules_sha256"]
          and block_before["blocking_ids"] == block_after["blocking_ids"]
          == ["R01", "R02"] and block_after["blocked"])
    found = h.discover_export_reports(mine_dir)
    check("mining: اكتشاف الصادرات المعروفة بالاسم في مجلد",
          len(found) >= 8 and all(os.path.isfile(x) for x in found),
          f"found={len(found)}")


    # 10) تصنيف مصدر صريح + عدّاد تغطية الأربعين بلا تخمين
    fin = {"finished_reviewed": True, "reviewed_by": "مراجع بشري مسمى"}
    check("تصنيف: إعلان منجز + مراجع مسمى = finished_reviewed",
          h.classify_source("/مشروع/نهائي-proof.json", data=fin)
          ["source_class"] == "finished_reviewed")
    check("تصنيف: ادعاء منجز بلا مراجع مسمى يُنزَّل internal_sample",
          h.classify_source("/مشروع/نهائي-proof.json",
                            data={"finished_reviewed": True})
          ["source_class"] == "internal_sample")
    check("تصنيف: بلا إعلان مراجعة = internal_sample لا منجز",
          h.classify_source("/مشروع/عينة-proof.json", data={"verdict": "pass"})
          ["source_class"] == "internal_sample")
    check("تصنيف: مسار اختبار ينزّل حتى ادعاء المنجز إلى test_fixture",
          h.classify_source("/tmp/house10-x/نهائي-proof.json", data=fin)
          ["source_class"] == "test_fixture"
          and h.classify_source("/مشروع/اختبارات-proof.json", data=fin)
          ["source_class"] == "test_fixture"
          and h.classify_source("/مشروع/نهائي-proof.json",
                                data={**fin, "test_fixture": True})
          ["source_class"] == "test_fixture")
    cov = h.source_coverage(["finished_reviewed"] * 2
                            + ["internal_sample"] * 3
                            + ["test_fixture"] * 5)
    check("تغطية: 2 من 40 فقط، والداخلي/الاختبار لا يُحتسبان",
          cov["finished_reviewed"] == 2
          and cov["target_finished_reviewed"] == 40
          and cov["internal_sample"] == 3 and cov["test_fixture"] == 5
          and cov["remaining_to_target"] == 38
          and not cov["target_met"], str(cov))
    check("تصنيف اقتراح مختلط = أضعف مصدر داعم",
          h._weakest_source_class(
              ["finished_reviewed", "internal_sample"])
          == "internal_sample"
          and h._weakest_source_class(
              ["finished_reviewed", "test_fixture"]) == "test_fixture")
    # fixtures التنقيب أعلاه كلها في tmp: صفر منجز/داخلي، 9 اختبار
    mcov = mined["coverage"]
    check("mining: تغطية صريحة 0/40 منجز و9 test_fixture لا تُحتسب",
          mcov["finished_reviewed"] == 0
          and mcov["internal_sample"] == 0
          and mcov["test_fixture"] == 9
          and mcov["remaining_to_target"] == 40
          and not mcov["target_met"]
          and "0 من 40" in mined["note"], str(mcov))
    check("mining: كل اقتراح مصنف test_fixture بتفصيل مصادره",
          mined["proposals"] and all(
              p["source_class"] == "test_fixture"
              and p["source_classes"]["test_fixture"] == p["count"]
              and p["source_classes"]["finished_reviewed"] == 0
              and len(p["sources_classified"]) == p["count"]
              and p["coverage"] == mcov
              and p["status"] == "pending_review"
              for p in mined["proposals"]))
    check("mining: مصادر متميزة مصنفة كلها بأساس معلن",
          len(mined["sources_classified"]) == 9 and all(
              s["source_class"] == "test_fixture" and s["basis"]
              for s in mined["sources_classified"]))
    check("خطاف: اقتراحات مشروع اختبار مصنفة test_fixture",
          hook["source_class"] == "test_fixture"
          and all(p["source_class"] == "test_fixture"
                  for p in hook["proposed"])
          and hook["coverage_this_source_only"]["finished_reviewed"] == 0)

    # 06-18: اعتماد بشري مسمى فقط، ثم القاعدة في الفحص التالي بلا كود
    try:
        h.approve_proposal("transition_s", "", explicit_path=rules_copy)
        check("06-18 اعتماد بلا معتمِد مرفوض", False)
    except h.HouseRulesError:
        check("06-18 اعتماد بلا معتمِد مرفوض", True)
    ap = h.approve_proposal("transition_s", "المستخدم",
                            explicit_path=rules_copy)
    after = h.load_rules(rules_copy)
    check("06-18 قاعدة معتمدة تظهر في التحميل التالي",
          ap["auto_adopted"] is False and any(
              r.get("id") == ap["approved"] and
              r.get("approved_by") == "المستخدم"
              for r in after["rules"]))
    check("اعتماد مسمى يحفظ تصنيف مصدر الاقتراح بلا ترقية",
          any(r.get("id") == ap["approved"]
              and r.get("source_class") == "test_fixture"
              for r in after["rules"]))
    try:
        h.approve_proposal("transition_s", "المستخدم",
                           explicit_path=rules_copy)
        check("06-18 لا اعتماد مكرر لغير pending", False)
    except h.HouseRulesError:
        check("06-18 لا اعتماد مكرر لغير pending", True)

    print(f"\n{PASS} ناجح، {FAIL} فاشل")
    return 1 if FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
