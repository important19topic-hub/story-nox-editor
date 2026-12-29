#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات بوابة Q7 المفروضة + كشف فشل غير مسجل 02.
صريحة: changelog ناقص محجوب، benchmark بتراجع محجوب، فشل غير مسجل
محجوب، وسليم يمر. ملفات مؤقتة فقط؛ لا لمس للسجل/النتائج الحقيقيين
إلا قراءة تحقق صيغة."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gate = load("q7done_gate", "بوابة-Q7-وتم-02-مفروضة.py")
log02 = gate.log02

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


CLIP = hashlib.sha256(b"same-clip").hexdigest()


def bench(bv, av, clip=CLIP, direction="lower"):
    return ({"clip_sha256": clip,
             "metrics": {"banding": {"value": bv, "direction": direction}}},
            {"clip_sha256": clip,
             "metrics": {"banding": {"value": av, "direction": direction}}})


def write_txt(path, rows):
    lines = ["نتائج كل مجموعات اختبارات استوديو-الإنتاج "
             "(تشغيل فعلي بالتتابع)", "=" * 60]
    for r in rows:
        lines.append(f"[{'ناجح' if r['exit'] == 0 else 'فاشل'}] "
                     f"{r['suite']} — خروج {r['exit']}، "
                     f"{r.get('seconds', 0.1)}ث")
        lines += ["    " + ln
                  for ln in str(r.get("tail") or "").splitlines()]
    ok = sum(1 for r in rows if r["exit"] == 0)
    lines.append(f"\nالمجموع: {ok}/{len(rows)} مجموعة ناجحة")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_results(path, rows, age_s=0):
    """json + txt الشقيق كما يكتبهما المشغّل القائم معًا."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False)
    txt = os.path.splitext(path)[0] + ".txt"
    write_txt(txt, rows)
    t = time.time() - age_s
    os.utime(path, (t, t))
    os.utime(txt, (t, t))


with tempfile.TemporaryDirectory() as td:
    log = os.path.join(td, "CHANGELOG.jsonl")
    res = os.path.join(td, "نتائج.json")
    proof = os.path.join(td, "برهان.txt")
    with open(proof, "w", encoding="utf-8") as f:
        f.write("قياس فعلي\n")
    bb, ba = bench(10.0, 4.0)

    # --- سليم يمر: تسجيل جودة كامل ثم بوابتا Q7 و«تم» ---
    entry = gate.record_quality(
        "Q7", "خفض باندينج", "قياس قبل/بعد", "banding", 10.0, 4.0,
        bb, ba, proof, proof_command="python3 اختبار", path=log)
    check("تسجيل جودة سليم أُلحق ببصمة سلسلة",
          entry["تسلسل"] == 1 and len(entry["بصمة"]) == 64
          and entry["برهان_بصمة"]["sha256"]
          == hashlib.sha256("قياس فعلي\n".encode()).hexdigest())
    qg = gate.quality_gate("Q7", log)
    check("Q7 سليم يمر", qg["allowed"] and qg["benchmark"]["same_clip"],
          str(qg["blockers"]))
    write_results(res, [{"suite": "اختبارات-أ.py", "exit": 0,
                         "seconds": 0.1, "tail": "5 ناجح، 0 فاشل"}])
    dg = gate.done_gate_checked("Q7", path=log, results_path=res)
    check("«تم» سليم يمر بنتائج حديثة ناجحة",
          dg["allowed"] and dg["results_suites"] == 1, str(dg["reasons"]))

    # --- changelog ناقص محجوب ---
    qg2 = gate.quality_gate("بند-بلا-سجل", log)
    check("changelog غائب محجوب",
          not qg2["allowed"] and any("بلا changelog" in b
                                     for b in qg2["blockers"]))
    log2 = os.path.join(td, "ناقص.jsonl")
    log02.record("Q7", "حسّنّا", "سبب", before="أحسن", after="أفضل",
                 proof_result="ادعاء", kind="تغيير-جودة", path=log2)
    qg3 = gate.quality_gate("Q7", log2)
    check("changelog ناقص (نص بدل أرقام، بلا benchmark/بصمة) محجوب",
          not qg3["allowed"] and len(qg3["blockers"]) >= 4,
          f"blockers={len(qg3['blockers'])}")
    try:
        gate.record_quality("Q7", "x", "y", "banding", "10", 4.0,
                            bb, ba, proof, path=log)
        check("تسجيل قبل نصي مرفوض قبل الكتابة", False)
    except gate.DoneBlocked02:
        check("تسجيل قبل نصي مرفوض قبل الكتابة",
              len(log02.read_log(log)) == 1)

    # --- benchmark بتراجع / كليب مختلف محجوب ---
    rb, ra = bench(4.0, 10.0)  # lower: صعود = تراجع
    try:
        gate.record_quality("Q7", "تراجع", "سبب", "banding", 4.0, 10.0,
                            rb, ra, proof, path=log)
        check("benchmark بتراجع محجوب عند التسجيل", False)
    except gate.DoneBlocked02 as e:
        check("benchmark بتراجع محجوب عند التسجيل",
              "تراجع" in str(e) and len(log02.read_log(log)) == 1)
    cb, ca = bench(10.0, 4.0)
    ca["clip_sha256"] = hashlib.sha256(b"other").hexdigest()
    try:
        gate.record_quality("Q7", "كليب آخر", "سبب", "banding", 10.0, 4.0,
                            cb, ca, proof, path=log)
        check("benchmark على كليب مختلف محجوب", False)
    except gate.DoneBlocked02 as e:
        check("benchmark على كليب مختلف محجوب", "كليبان مختلفان" in str(e))
    mb, ma = bench(9.0, 4.0)  # أرقام سجل 10/4 لا تطابق القياس 9/4
    try:
        gate.record_quality("Q7", "أرقام منفصلة", "سبب", "banding",
                            10.0, 4.0, mb, ma, proof, path=log)
        check("رقما changelog غير مربوطين بالقياس محجوبان", False)
    except gate.DoneBlocked02 as e:
        check("رقما changelog غير مربوطين بالقياس محجوبان",
              "لا يطابقان القياس" in str(e))

    # --- برهان ببصمة: غائب/مزوّر/تغيّر بعد التسجيل ---
    try:
        gate.record_quality("Q7", "بلا برهان", "سبب", "banding", 10.0, 4.0,
                            bb, ba, os.path.join(td, "مفقود.txt"), path=log)
        check("برهان مفقود محجوب", False)
    except gate.DoneBlocked02:
        check("برهان مفقود محجوب", len(log02.read_log(log)) == 1)
    try:
        gate.record_quality("Q7", "بصمة مزورة", "سبب", "banding", 10.0, 4.0,
                            bb, ba, proof, proof_sha256="0" * 64, path=log)
        check("بصمة برهان مزورة محجوبة", False)
    except gate.DoneBlocked02 as e:
        check("بصمة برهان مزورة محجوبة", "لا يطابق" in str(e))
    with open(proof, "a", encoding="utf-8") as f:
        f.write("تعديل لاحق\n")
    qg4 = gate.quality_gate("Q7", log)
    check("تغيّر ملف البرهان بعد التسجيل يحجب Q7",
          not qg4["allowed"] and any("لا يطابق" in b
                                     for b in qg4["blockers"]))
    with open(proof, "w", encoding="utf-8") as f:
        f.write("قياس فعلي\n")
    check("إعادة البرهان لأصله تفتح Q7",
          gate.quality_gate("Q7", log)["allowed"])

    # --- فشل غير مسجل محجوب (قلب Prompt 02) ---
    write_results(res, [
        {"suite": "اختبارات-أ.py", "exit": 0, "seconds": 0.1,
         "tail": "5 ناجح، 0 فاشل"},
        {"suite": "البرنامج-النهائي/اختبارات-ب.py", "exit": 1,
         "seconds": 0.2, "tail": "3 ناجح، 2 فاشل"}])
    dg2 = gate.done_gate_checked("Q7", path=log, results_path=res)
    check("فشل غير مسجل محجوب",
          not dg2["allowed"] and len(dg2["unrecorded_failures"]) == 1
          and any("فشل غير مسجل" in r for r in dg2["reasons"]),
          str(dg2["reasons"]))
    try:
        gate.assert_done_checked("Q7", path=log, results_path=res)
        check("assert_done_checked يرفع عند فشل غير مسجل", False)
    except gate.DoneBlocked02:
        check("assert_done_checked يرفع عند فشل غير مسجل", True)

    # مسجل «أُصلح» وما يزال فاشلًا = تناقض محجوب
    log02.record("Q7", "إصلاح ب", "سبب", before=2, after=0,
                 proof_result="ادعاء إصلاح", kind="إصلاح-فشل",
                 failure_found="اختبارات-ب.py كانت فاشلة وأُصلحت",
                 path=log)
    dg3 = gate.done_gate_checked("Q7", path=log, results_path=res)
    check("مسجل كمُصلح وما يزال فاشلًا فعلًا محجوب",
          not dg3["allowed"] and len(dg3["contradicted_failures"]) == 1
          and not dg3["unrecorded_failures"], str(dg3["reasons"]))
    # نتائج حديثة ناجحة بعد الإصلاح تفتح «تم»
    write_results(res, [{"suite": "اختبارات-ب.py", "exit": 0,
                         "seconds": 0.2, "tail": "5 ناجح، 0 فاشل"}])
    check("بعد نجاح فعلي حديث يمر «تم»",
          gate.done_gate_checked("Q7", path=log, results_path=res)["allowed"])

    # فشل مفتوح مسجل لبند آخر يحجب أيضًا + ذيل فاشل بخروج 0
    log02.record("بند-آخر", "فشل معروف", "سبب", before=1, after=1,
                 proof_result="x", kind="فشل-مفتوح",
                 open_failure="اختبارات-ج.py فاشلة مفتوحة", path=log)
    write_results(res, [{"suite": "اختبارات-ج.py", "exit": 0,
                         "seconds": 0.1, "tail": "1 ناجح، 3 فاشل"}])
    dg4 = gate.done_gate_checked("Q7", path=log, results_path=res)
    check("ذيل «3 فاشل» بخروج 0 يُكشف وفشل مفتوح مسجل يحجب",
          not dg4["allowed"] and len(dg4["recorded_open_failures"]) == 1,
          str(dg4["reasons"]))

    # --- نتائج غائبة/قديمة/فارغة تحجب ---
    dg5 = gate.done_gate_checked("Q7", path=log,
                                 results_path=os.path.join(td, "لا.json"))
    check("نتائج غائبة تحجب «تم»", not dg5["allowed"]
          and any("غائبة" in r for r in dg5["reasons"]))
    write_results(res, [{"suite": "اختبارات-أ.py", "exit": 0,
                         "seconds": 0.1, "tail": "تمام"}], age_s=48 * 3600)
    dg6 = gate.done_gate_checked("Q7", path=log, results_path=res)
    check("نتائج قديمة (>24س) تحجب «تم»", not dg6["allowed"]
          and any("قديمة" in r for r in dg6["reasons"])
          and dg6["results_age_hours"] > 47)
    write_results(res, [])
    check("نتائج فارغة تحجب «تم»",
          not gate.done_gate_checked("Q7", path=log,
                                     results_path=res)["allowed"])

    # --- عبث بالسجل يكسر السلسلة ويحجب البوابتين ---
    lines = open(log, encoding="utf-8").read().splitlines()
    tampered = json.loads(lines[0])
    tampered["بعد"] = 0.0
    lines[0] = json.dumps(tampered, ensure_ascii=False)
    with open(log, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    write_results(res, [{"suite": "اختبارات-أ.py", "exit": 0,
                         "seconds": 0.1, "tail": "تمام"}])
    check("عبث برقم بعد في السجل يحجب Q7 و«تم»",
          not gate.quality_gate("Q7", log)["allowed"]
          and not gate.done_gate_checked("Q7", path=log,
                                         results_path=res)["allowed"])

    # --- واجهات: handle_request + CLI + محظورات ---
    out = gate.handle_request({"action": "done-gate", "item": "Q7",
                               "publish": True}, path=log, results_path=res)
    check("مفتاح publish مرفوض صراحة", not out["ok"] and out["status"] == 400)
    r = subprocess.run([sys.executable,
                        os.path.join(HERE, "بوابة-Q7-وتم-02-مفروضة.py"),
                        "--log", log, "--results", res,
                        "quality-gate", "Q7"],
                       capture_output=True, text=True)
    check("CLI quality-gate على سجل معبوث يخرج 1",
          r.returncode == 1 and '"allowed": false' in r.stdout)

# --- قراءة فقط: صيغة النتائج الحقيقية القائمة تُقرأ كما هي ---
rows, blockers, age = gate.load_results(gate.DEFAULT_RESULTS,
                                        max_age_hours=10 ** 9)
check("نتائج-كل-الاختبارات.json الحقيقية تُقرأ (قراءة فقط)",
      len(rows) >= 1 and all(isinstance(x["exit"], int) for x in rows),
      f"suites={len(rows)} failing={len(gate._failing_suites(rows))} "
      f"age_h={age}")


# --- توليد جودة regression من STATE: تصنيف صارم بلا اختراع كليب ---
with tempfile.TemporaryDirectory() as td:
    state = os.path.join(td, "STATE.json")
    log = os.path.join(td, "CHANGELOG.jsonl")
    proof = os.path.join(td, "برهان.json")
    fixture = {"regression_log_F": [
        {"step": "بلا زوج", "result": "19/19"},
        {"round": "ناقص رقمي", "before": "19/19",
         "after": "19/19 في 90.0ث"},
        {"round": "زمن صعد", "before": "19/19 في 100.0ث",
         "after": "19/19 في 110.0ث"},
        {"round": "مجموعات نزلت", "before": "19/19 في 100.0ث",
         "after": "18/19 في 90.0ث"},
        {"round": "أهل", "before": "19/19 في 100.0ث",
         "after": "19/19 في 90.0ث"},
    ]}
    with open(state, "w", encoding="utf-8") as f:
        json.dump(fixture, f, ensure_ascii=False)
    audit = gate.classify_regression_log(state)
    check("تصنيف regression: 1 أهل و2 متراجع و1 ناقص و1 بلا زوج",
          audit["total"] == 5 and audit["counts"] == {
              "no_before_after_pair": 1, "incomplete_numeric": 1,
              "regression_in_metric": 2, "eligible": 1}
          and audit["clip_benchmark_entries"] == 0,
          str(audit["counts"]))
    out = gate.append_regression_quality(state, log, proof)
    entries = log02.read_log(log)
    check("أُلحق الأهل فقط بسلسلة سليمة وهوية corpus لا كليب مخترع",
          out["appended_sequences"] == [1] and len(entries) == 1
          and not log02.verify_chain(entries)
          and entries[0]["benchmark"]["before"]["clip_id"]
          == "regression-corpus:19-suites"
          and entries[0]["قبل"] == 100.0 and entries[0]["بعد"] == 90.0
          and "ليس كليب فيديو" in entries[0]["ماذا"])
    check("Q7 يمر على سطر regression الحقيقي ببرهان بصمته مطابقة",
          gate.quality_gate("Q7", log)["allowed"]
          and entries[0]["برهان_بصمة"]["sha256"]
          == hashlib.sha256(open(proof, "rb").read()).hexdigest())
    res = os.path.join(td, "نتائج.json")
    write_results(res, [{"suite": "اختبارات-أ.py", "exit": 0,
                         "seconds": 0.1, "tail": "تمام"}])
    dg = gate.done_gate_checked("Q7", path=log, results_path=res)
    check("«تم» يبقى محجوبًا: لا benchmark كليب وجودة فيديو unverified",
          not dg["allowed"] and any("unverified" in r
                                    for r in dg["reasons"]),
          str(dg["reasons"]))
    out2 = gate.append_regression_quality(state, log, proof)
    check("إعادة التوليد idempotent بلا سطر مكرر وبلا استبدال البرهان",
          out2["appended_sequences"] == []
          and out2["skipped_already_recorded"] == [5]
          and len(log02.read_log(log)) == 1
          and out2["proof_sha256"] == out["proof_sha256"])
    snap = read_json(proof)
    check("لقطة البرهان توثق كل السجلات وتصنيفها وبصمة مصدرها",
          snap["total"] == 5 and len(snap["rows"]) == 5
          and snap["source_state_sha256_at_extraction"]
          == hashlib.sha256(open(state, "rb").read()).hexdigest())

# قراءة فقط: STATE الحقيقي يُصنَّف كاملًا بلا كتابة ولا أرقام مفروضة
real = gate.classify_regression_log(gate.DEFAULT_STATE)
check("STATE الحقيقي: مجموع التصنيفات = الكل ولا هوية كليب فيه",
      sum(real["counts"].values()) == real["total"] >= 1
      and real["clip_benchmark_entries"] == 0,
      f"total={real['total']} counts={real['counts']}")


# --- benchmark نفس الكليب قبل/بعد مسار الجودة الفعلي ---
with tempfile.TemporaryDirectory() as td:
    log = os.path.join(td, "CHANGELOG.jsonl")
    proof = os.path.join(td, "برهان-benchmark.json")
    out_dir = os.path.join(td, "ناتج")
    seed_proof = os.path.join(td, "برهان-بذرة.json")
    with open(seed_proof, "w", encoding="utf-8") as f:
        json.dump({"seed": True}, f)
    b0, a0 = bench(10.0, 9.0)
    gate.record_quality(
        "Q7", "سطر regression بذرة", "محاكاة حد Q7TEAM11CONN03",
        "banding", 10.0, 9.0, b0, a0, seed_proof,
        open_failure=f"{gate.CLIP_BENCH_CLOSES} في STATE؛ جودة "
                     "الفيديو unverified و«تم» محجوب حتى benchmark "
                     "كليب فعلي قبل/بعد", path=log)
    clip_sha = hashlib.sha256(
        open(gate.DEFAULT_CLIP, "rb").read()).hexdigest()
    out = gate.run_clip_benchmark(out_dir=out_dir, proof_path=proof,
                                  path=log, append=True)
    check("benchmark نفس الكليب: هوية sha للمصدر ومقارنة بلا تراجع",
          out["comparison"]["ok"] and out["comparison"]["same_clip"]
          and out["clip_sha256"] == clip_sha
          and out["benchmark_before"]["clip_sha256"] == clip_sha
          and out["benchmark_after"]["clip_sha256"] == clip_sha,
          f"rows={len(out['comparison']['rows'])}")
    bb, aa = out["before"], out["after"]
    check("قياسات حرفية قبل/بعد: أبعاد/fps/مدة/proof/LUFS/ذروة/بكسل",
          (bb["width"], bb["height"], bb["fps"], bb["duration_s"])
          == (aa["width"], aa["height"], aa["fps"], aa["duration_s"])
          == (720, 1280, 24.0, 4.0)
          and bb["proof_score"] == aa["proof_score"] == 10.0
          and bb["lufs"] is not None and aa["lufs"] is not None
          and bb["true_peak_dbtp"] is not None
          and aa["true_peak_dbtp"] <= bb["true_peak_dbtp"]
          and bb["black_seconds"] == aa["black_seconds"] == 0.0
          and bb["freeze_seconds"] == aa["freeze_seconds"] == 0.0
          and bb["silence_seconds"] == aa["silence_seconds"] == 0.0
          and len(bb["frames_pixel"]) == len(aa["frames_pixel"]) == 3,
          f"LUFS {bb['lufs']}->{aa['lufs']} peak "
          f"{bb['true_peak_dbtp']}->{aa['true_peak_dbtp']}")
    entries = log02.read_log(log)
    last = entries[-1]
    check("سُجّل سطر جودة واحد ببرهان مبصوم وأغلق فشل benchmark القديم",
          out["recorded_sequence"] == 2 and len(entries) == 2
          and not log02.verify_chain(entries)
          and gate.CLIP_BENCH_TAG in last["ماذا"]
          and last["يغلق"] == gate.CLIP_BENCH_CLOSES
          and last["برهان_بصمة"]["sha256"]
          == hashlib.sha256(open(proof, "rb").read()).hexdigest()
          and gate.quality_gate("Q7", log)["allowed"])
    snap = read_json(proof)
    check("لقطة برهان benchmark توثق قبل/بعد والتعارضات والحد الدلالي",
          snap["kind"] == "Q7-same-clip-benchmark"
          and snap["comparison"]["ok"]
          and snap["before"]["proof_score"] == 10.0
          and "لا خام راوٍ" in snap["semantic_limit"])
    res = os.path.join(td, "نتائج.json")
    write_results(res, [{"suite": "اختبارات-أ.py", "exit": 0,
                         "seconds": 0.1, "tail": "تمام"}])
    dg = gate.done_gate_checked("Q7", path=log, results_path=res)
    check("done-gate لا يُفتح زورًا: sign_off/P1 حد مسمى باقٍ",
          not dg["allowed"]
          and any("benchmark الكليب منجز" in r for r in dg["reasons"])
          and any("P1" in r for r in dg["reasons"])
          and not any("حتى benchmark كليب فعلي" in r
                      for r in dg["reasons"]),
          str(dg["reasons"])[:300])
    out2 = gate.run_clip_benchmark(out_dir=out_dir, proof_path=proof,
                                   path=log, append=True)
    check("إعادة benchmark idempotent: لا سطر مكرر ولا استبدال برهان",
          out2["skipped_already_recorded"]
          and out2["recorded_sequence"] is None
          and len(log02.read_log(log)) == 2
          and out2["proof_sha256"] == out["proof_sha256"]
          and out2["comparison"]["ok"])
    try:
        gate.measure_clip(os.path.join(td, "غائب.mp4"), td)
        check("قياس كليب غائب يرفض صريحًا", False)
    except ValueError:
        check("قياس كليب غائب يرفض صريحًا", True)
    try:
        gate._bench_metrics({"lufs": None, "true_peak_dbtp": -3.0,
                             "path": "x"})
        check("مقاييس بلا LUFS ترفض لا تُخترع", False)
    except ValueError:
        check("مقاييس بلا LUFS ترفض لا تُخترع", True)

# --- مقارنة أحدث نتائج على القرص بالسجل/STATE وحداثة المصدر ---
# حدّ 02/Q7: فشل لم يُسجَّل أصلًا لا يُرى إلا بمقارنة نتائج حديثة:
# txt الشقيق وSTATE والمصدر الأحدث من آخر سجل أدلة إلزامية.
from datetime import datetime, timedelta, timezone
RIYADH = timezone(timedelta(hours=3))


def disk_fixture(td, rows=None, state_after=None, log_at=None,
                 source_age_s=3600):
    rows = rows if rows is not None else [
        {"suite": "اختبارات-أ.py", "exit": 0, "seconds": 0.1,
         "tail": "5 ناجح، 0 فاشل"},
        {"suite": "اختبارات-ب.py", "exit": 0, "seconds": 0.1,
         "tail": "3 ناجح، 0 فاشل"}]
    log = os.path.join(td, "CHANGELOG.jsonl")
    res = os.path.join(td, "نتائج-كل-الاختبارات.json")
    state = os.path.join(td, "STATE.json")
    src = os.path.join(td, "برنامج.py")
    with open(src, "w", encoding="utf-8") as f:
        f.write("# مصدر قانوني للاختبار\n")
    t = time.time() - source_age_s
    os.utime(src, (t, t))
    write_results(res, rows)
    with open(state, "w", encoding="utf-8") as f:
        json.dump({"regression_log_F": [
            {"round": "جولة-سابقة",
             "before": "verify 5/5 والمجموعات 2/2 في 1.0ث EXIT=0",
             "after": state_after or
             "verify 5/5 والمجموعات 2/2 في 0.9ث EXIT=0"}]},
            f, ensure_ascii=False)
    log02.record("02", "تسليم مطابق", "سبب", before=2, after=2,
                 proof_result="2/2 ناجحة", path=log, at=log_at)
    write_manifest(res, src)
    return log, res, state, src


def write_manifest(res, src, changed=()):
    """manifest كما يكتبه المشغّل: بصمات مصدر قبل/بعد وبصمتا النتائج."""
    def sha(p):
        return hashlib.sha256(open(p, "rb").read()).hexdigest()
    name = os.path.basename(src)
    man = {"generated_at": datetime.now(RIYADH).isoformat(),
           "suites_total": 2, "suites_passed": 2,
           "results_json_sha256": sha(res),
           "results_txt_sha256": sha(os.path.splitext(res)[0] + ".txt"),
           "sources_before": {name: sha(src)},
           "sources_after": {name: sha(src)},
           "sources_changed_during_run": list(changed)}
    with open(os.path.splitext(res)[0] + ".manifest.json", "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False)
    return man


def disk_gate(log, res, state, src):
    return gate.done_gate_checked(
        "02", path=log, results_path=res, state_path=state,
        source_paths=[src])


with tempfile.TemporaryDirectory() as td:
    log, res, state, src = disk_fixture(td)
    dg = disk_gate(log, res, state, src)
    check("سجل مطابق للقرص يمر: json+txt+STATE+مصدر أقدم من السجل",
          dg["allowed"] and dg["disk_evidence"]["txt_checked"]
          and dg["disk_evidence"]["state_checked"]
          and dg["disk_evidence"]["sources_checked"] == [src]
          and dg["disk_evidence"]["actual_passed"] == 2
          and dg["disk_evidence"]["recorded_regression"]
          and not dg["unrecorded_regressions"]
          and not dg["stale_sources"], str(dg["reasons"]))
    dg_off = gate.done_gate_checked(
        "02", path=log, results_path=res, state_path=None,
        source_paths=[])
    check("تعطيل STATE/المصادر صريح ومعلن لا صامت",
          dg_off["allowed"]
          and dg_off["disk_evidence"]["state_checked"] is False
          and dg_off["disk_evidence"]["sources_checked"] == [])

    # فشل في txt وحده (json نظيف) = غير مسجل مكشوف لا مخفي
    txt = os.path.splitext(res)[0] + ".txt"
    write_txt(txt, [
        {"suite": "اختبارات-أ.py", "exit": 0, "tail": "تمام"},
        {"suite": "اختبارات-ب.py", "exit": 1, "tail": "2 فاشل"}])
    dg = disk_gate(log, res, state, src)
    check("فشل txt وحده غير مسجل محجوب ومسمى",
          not dg["allowed"]
          and [f["suite"] for f in dg["unrecorded_failures"]]
          == ["اختبارات-ب.py"]
          and any("فشل غير مسجل" in r for r in dg["reasons"])
          and any("متباعد" in r for r in dg["reasons"]),
          str(dg["reasons"]))
    # txt غائب / فاسد يحجب ولو json سليم
    os.remove(txt)
    dg = disk_gate(log, res, state, src)
    check("txt غائب يحجب رغم json سليم",
          not dg["allowed"] and any("txt غائبة" in r
                                    for r in dg["reasons"]))
    with open(txt, "w", encoding="utf-8") as f:
        f.write("هراء بلا أسطر مجموعات ولا مجموع\n")
    dg = disk_gate(log, res, state, src)
    check("txt فاسد/ناقص يحجب صراحة",
          not dg["allowed"] and any("txt" in r for r in dg["reasons"]))
    write_results(res, [
        {"suite": "اختبارات-أ.py", "exit": 0, "seconds": 0.1,
         "tail": "تمام"},
        {"suite": "اختبارات-ب.py", "exit": 0, "seconds": 0.1,
         "tail": "تمام"}])
    write_manifest(res, src)  # كما يعيد المشغّل توثيق تشغيل جديد
    check("إعادة txt المطابق تفتح البوابة",
          disk_gate(log, res, state, src)["allowed"])

    # STATE فاسد/غائب صراحة يحجب؛ آخر regression فاشل غير مسجل يحجب
    with open(state, "w", encoding="utf-8") as f:
        f.write("{ليس json")
    dg = disk_gate(log, res, state, src)
    check("STATE فاسد يحجب لا يُتجاوز",
          not dg["allowed"] and any("STATE فاسد" in r
                                    for r in dg["reasons"]))
    dg = disk_gate(log, res, os.path.join(td, "لا-STATE.json"), src)
    check("STATE غائب صراحة يحجب",
          not dg["allowed"] and any("STATE غائب" in r
                                    for r in dg["reasons"]))

with tempfile.TemporaryDirectory() as td:
    log, res, state, src = disk_fixture(
        td, state_after="verify 5/5 والمجموعات 1/2 في 0.9ث EXIT=1")
    dg = disk_gate(log, res, state, src)
    check("آخر regression في STATE فاشل غير مسجل محجوب",
          not dg["allowed"]
          and any("STATE فاشل" in r and "غير مسمى" in r
                  for r in dg["reasons"]), str(dg["reasons"]))

with tempfile.TemporaryDirectory() as td:
    # تراجع: المسجل 2/2 والفعلي مجموعة واحدة ناجحة (اختفت مجموعة)
    log, res, state, src = disk_fixture(td, rows=[
        {"suite": "اختبارات-أ.py", "exit": 0, "seconds": 0.1,
         "tail": "تمام"}])
    dg = disk_gate(log, res, state, src)
    check("تراجع/نقص مجموعات عن المسجل في STATE غير مسجل محجوب",
          not dg["allowed"] and dg["unrecorded_regressions"]
          and any("تراجع/نقص غير مسجل" in r for r in dg["reasons"]),
          str(dg["reasons"]))

with tempfile.TemporaryDirectory() as td:
    # مصدر أحدث من آخر سجل (والنتائج أحدث منه): تغيير غير مسجل
    log, res, state, src = disk_fixture(
        td, log_at=datetime.now(RIYADH) - timedelta(hours=2),
        source_age_s=3600)
    dg = disk_gate(log, res, state, src)
    check("مصدر أحدث من آخر سجل محجوب ومسمى",
          not dg["allowed"]
          and any("مصدر أحدث من آخر سجل" in r for r in dg["reasons"])
          and dg["stale_sources"], str(dg["reasons"]))

with tempfile.TemporaryDirectory() as td:
    # مصدر أقدم من السجل لكن أحدث من النتائج: لا تغطية للكود الحالي
    log, res, state, src = disk_fixture(td, source_age_s=60)
    old = time.time() - 3600
    os.utime(res, (old, old))
    os.utime(os.path.splitext(res)[0] + ".txt", (old, old))
    dg = disk_gate(log, res, state, src)
    check("نتائج أقدم من المصدر تحجب (لا تغطي الكود الحالي)",
          not dg["allowed"]
          and any("نتائج أقدم من المصدر" in r for r in dg["reasons"])
          and not any("مصدر أحدث من آخر سجل" in r
                      for r in dg["reasons"]), str(dg["reasons"]))
    dg = disk_gate(log, res, state, os.path.join(td, "غائب.py"))
    check("مصدر قانوني غائب يحجب صراحة",
          not dg["allowed"] and any("مصدر قانوني غائب" in r
                                    for r in dg["reasons"]))

with tempfile.TemporaryDirectory() as td:
    # بند 02: بصمة محتوى لا mtime — تعديل مصدر مع ضبط وقته للخلف
    log, res, state, src = disk_fixture(td)
    dg = disk_gate(log, res, state, src)
    check("manifest مطابق: بصمة المصدر موثقة في الأدلة",
          dg["allowed"]
          and dg["disk_evidence"]["source_manifest"]
          ["sources_hash_matched"] == [src]
          and dg["disk_evidence"]["source_manifest"]
          ["manifest_checked"], str(dg["reasons"]))
    with open(src, "a", encoding="utf-8") as f:
        f.write("# تعديل بعد النتائج\n")
    old = time.time() - 7200
    os.utime(src, (old, old))  # إخفاء التعديل بضبط mtime للخلف
    dg = disk_gate(log, res, state, src)
    check("مصدر عُدّل وضُبط mtime للخلف: البصمة تكشفه وتحجب",
          not dg["allowed"]
          and any("بصمة المصدر الحالية تخالف manifest" in r
                  for r in dg["reasons"])
          and not any("مصدر أحدث من آخر سجل" in r
                      for r in dg["reasons"]), str(dg["reasons"]))

with tempfile.TemporaryDirectory() as td:
    log, res, state, src = disk_fixture(td)
    os.remove(os.path.splitext(res)[0] + ".manifest.json")
    dg = disk_gate(log, res, state, src)
    check("manifest غائب يحجب (mtime وحده لا يكفي)",
          not dg["allowed"]
          and any("manifest بصمات المصادر غائب" in r
                  for r in dg["reasons"]), str(dg["reasons"]))
    write_manifest(res, src, changed=["برنامج.py"])
    dg = disk_gate(log, res, state, src)
    check("مصدر تغيّر أثناء التشغيل محجوب",
          not dg["allowed"]
          and any("تغيّرت أثناء تشغيل الاختبارات" in r
                  for r in dg["reasons"]), str(dg["reasons"]))
    write_manifest(res, src)
    with open(res, "a", encoding="utf-8") as f:
        f.write("\n")  # عبث بالنتائج بعد توثيقها
    dg = disk_gate(log, res, state, src)
    check("نتائج عُدّلت بعد manifest محجوبة بالبصمة",
          not dg["allowed"]
          and any("بصمة نتائج json لا تطابق manifest" in r
                  for r in dg["reasons"]), str(dg["reasons"]))

# قراءة فقط: txt الحقيقي يطابق json الحقيقي مجموعةً وخروجًا ومجموعًا
txt_rows, txt_total, txt_blockers = gate.parse_results_txt(
    gate.DEFAULT_RESULTS_TXT)
json_rows, _, _ = gate.load_results(gate.DEFAULT_RESULTS,
                                    max_age_hours=10 ** 9)
check("نتائج txt الحقيقية تطابق json الحقيقي (قراءة فقط)",
      not txt_blockers and len(txt_rows) == len(json_rows) >= 1
      and {r["suite"]: r["exit"] for r in txt_rows}
      == {r["suite"]: r["exit"] for r in json_rows}
      and txt_total == (sum(1 for r in json_rows if r["exit"] == 0),
                        len(json_rows)),
      f"txt={len(txt_rows)} json={len(json_rows)} total={txt_total}")


print(f"\nبوابة Q7 وتم 02 مفروضة: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
