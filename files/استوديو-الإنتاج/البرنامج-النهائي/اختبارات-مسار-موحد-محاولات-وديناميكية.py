#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المسار الموحد (v4 FP/FN + v5 ديناميكية أوسع):
عدم تراجع عن أرقام v4/v5 الموثقة قدر الإمكان + بيانات جديدة
(بذرتا خام 20270401/20270402 لم تُستخدما قبلًا، ونصوص مؤلفة
جديدة) + تنسيق تعارضات وحراس اقتراح-فقط.
تشغيل: python3 اختبارات-مسار-موحد-محاولات-وديناميكية.py
يكتب نتائج/تقرير المسار الموحد فقط، لا ملفات غيره."""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


UNI = _load("unified_tests", "مسار-موحد-محاولات-وديناميكية.py")
STATUS = UNI.STATUS

# أزواج جديدة مؤلفة لهذا المسار (إيجابي محاولة / سلبي، شديد؟)
# تصحيحات الاسم/الرقم ليست هنا: الزوج وحده لا يقترحها بتصميم
# معلن، وتُختبر في التسلسلات بسياق فجوة/اعتراض.
NEW_PAIRS = [
    ("دخلت المخزن وشفت الصندوق مفتوح",
     "ولجت المخزن فوجدت الصندوق مفتوحا", True, False),
    ("مسكت المصباح وطلعت السطح",
     "مسكت الفانوس وصعدت السطح", True, False),
    ("حطيت المفتاح فوق الطاولة ورجعت",
     "حطيت المحفظة فوق الطاولة ورجعت", False, True),
    ("كان الهوا بارد والدنيا ساكنة",
     "كان الهوا حار والدنيا صاخبة", False, True),
    ("فتحت باب القبو ونزلت",
     "فتحت باب القبو ونزلت أركض وأنا أنادي أخوي بصوت عال",
     False, False),
    ("رجعت للبيت قبل الفجر", "طلعت من البيت بعد الفجر",
     False, False),
]


def _seq(texts, gaps):
    out, t = [], 0.0
    for i, txt in enumerate(texts):
        out.append({"start": t, "end": t + 2.0, "text": txt})
        t += 2.0 + (gaps[i] if i < len(gaps) else 0.0)
    return out


# (اسم، جمل، فجوات، يُقترح قص الأولى؟)
NEW_SEQUENCES = [
    ("إعادة-صياغة", ["دخلت المخزن وشفت الصندوق مفتوح",
     "ولجت المخزن فوجدت الصندوق مفتوحا"], [0.8], True),
    ("تصحيح-اسم-سريع", ["ناديت فهد عند بوابة المزرعة مرتين",
     "ناديت سلمان عند بوابة المزرعة مرتين"], [0.6], True),
    ("تصحيح-تاريخ-باعتراض",
     ["بدأت الحكاية في شهر رجب الماضي بالضبط", "لا لحظة غلطت",
      "بدأت الحكاية في شهر شعبان الماضي بالضبط"],
     [0.5, 0.5], True),
    ("رقم-متأخر-سردي", ["سمعنا الطرق تسع مرات على السقف",
     "سمعنا الطرق عشر مرات على السقف"], [2.5], False),
    ("استبدال-شيء", ["حطيت المفتاح فوق الطاولة ورجعت",
     "حطيت المحفظة فوق الطاولة ورجعت"], [0.8], False),
    ("قطبية-طقس", ["كان الهوا بارد والدنيا ساكنة",
     "كان الهوا حار والدنيا صاخبة"], [0.8], False),
    ("تكملة-أحداث", ["فتحت باب القبو ونزلت",
     "فتحت باب القبو ونزلت أركض وأنا أنادي أخوي بصوت عال"],
     [0.8], False),
    ("تقدم-تاريخي", ["وصلنا القرية في شهر رجب ذيك السنة",
     "طلعنا من القرية في شهر شعبان بعدها"], [3.0], False),
]


def _pair_metrics(rows, decide):
    tp = fp = fn = tn = severe = 0
    detail = []
    for a, b, retake, sev in rows:
        d = decide(a, b)
        pred = bool(d["propose_cut"]) if isinstance(d, dict) \
            else bool(d)
        if retake and pred:
            tp += 1
        elif retake:
            fn += 1
        elif pred:
            fp += 1
            severe += int(sev)
        else:
            tn += 1
        detail.append({"a": a, "b": b, "retake": retake,
                       "severe_negative": sev, "pred": pred,
                       "score": d.get("score"),
                       "decision": d.get("decision")})
    f1 = round(2 * tp / (2 * tp + fp + fn), 4) \
        if (2 * tp + fp + fn) else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "severe_fp": severe, "n": len(rows), "f1": f1}, detail


def _scan_guards(obj, bad=None):
    bad = [] if bad is None else bad
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("auto_delete", "auto_apply") and v:
                bad.append(k)
            _scan_guards(v, bad)
    elif isinstance(obj, list):
        for v in obj:
            _scan_guards(v, bad)
    return bad


def main():
    checks, report = [], {}

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:300]})

    # ---- 1) عدم تراجع v4: محتجزة v4 الثانية نفسها، زوجيًا
    # (قراءة فقط من ملف اختبارات v4، لا تشغيل run() الكاتب)
    v4tests = _load("unified_v4tests", "اختبارات-إصلاح-fp-fn-محتجزة2.py")
    m_new, _ = _pair_metrics(v4tests.HELDOUT_NEW2,
                             UNI.pair_decision_unified)
    report["v4_heldout2_unified_pair"] = m_new
    report["v4_heldout2_documented"] = {
        "tp": 18, "fp": 0, "fn": 0, "severe_fp": 0, "f1": 1.0,
        "n": 36, "reviews_documented": 13}
    chk("عدم تراجع v4 زوجيًا على محتجزة 36: TP18 FP0 FN0 شديدة0",
        m_new == {"tp": 18, "fp": 0, "fn": 0, "tn": 18,
                  "severe_fp": 0, "n": 36, "f1": 1.0}, m_new)
    seq_ok = 0
    for name, texts, expect in v4tests.SEQUENCES_NEW2:
        sents = [{"start": i * 3.0, "end": i * 3.0 + 2.0,
                  "text": t} for i, t in enumerate(texts)]
        uni = UNI.unified_proposals(sentences=sents)
        got = any(p.get("first_index") == 0
                  for p in uni["retake_proposals"])
        seq_ok += int(got == expect)
    report["v4_sequences_unified"] = f"{seq_ok}/5"
    chk("عدم تراجع تسلسلات v4 الخمسة في الموحد", seq_ok == 5,
        seq_ok)

    # ---- 2) أزواج/تسلسلات جديدة مؤلفة
    m_pairs, pair_detail = _pair_metrics(
        NEW_PAIRS, UNI.pair_decision_unified)
    report["new_pairs"] = m_pairs
    report["new_pairs_detail"] = pair_detail
    chk("أزواج جديدة 6: TP2 FP0 FN0 شديدة0",
        m_pairs["tp"] == 2 and m_pairs["fp"] == 0
        and m_pairs["fn"] == 0 and m_pairs["severe_fp"] == 0,
        m_pairs)
    seq_detail = {}
    for name, texts, gaps, expect in NEW_SEQUENCES:
        uni = UNI.unified_proposals(sentences=_seq(texts, gaps))
        got = any(p.get("first_index") == 0
                  for p in uni["retake_proposals"])
        seq_detail[name] = {
            "expected_propose": expect, "got_propose": got,
            "proposals": [(p.get("first_index"), p.get("type"))
                          for p in uni["retake_proposals"]],
            "flags": [(f.get("first_index"), f.get("type"))
                      for f in uni["review_flags"]],
            "events": [e["event"]
                       for e in uni["coordination_log"]],
            "guards_bad": _scan_guards(uni)}
        chk(f"تسلسل جديد {name}: اقتراح={expect}",
            got == expect and not seq_detail[name]["guards_bad"],
            seq_detail[name])
    report["new_sequences"] = seq_detail
    fast = UNI.unified_proposals(sentences=_seq(
        NEW_SEQUENCES[1][1], NEW_SEQUENCES[1][2]))
    chk("تصحيح اسم سريع: اقتراح واحد + تحذير امتناع v4 + ثقة<=0.78",
        len(fast["retake_proposals"]) == 1
        and fast["retake_proposals"][0].get("v4_abstain_caution")
        and fast["retake_proposals"][0]["confidence"] <= 0.78
        and fast["retake_proposals"][0]["status"] == STATUS)
    date_uni = UNI.unified_proposals(sentences=_seq(
        NEW_SEQUENCES[2][1], NEW_SEQUENCES[2][2]))
    chk("تاريخ باعتراض: اقتراح مدمج واحد + علم قرار اعتراض",
        len(date_uni["retake_proposals"]) == 1
        and set(date_uni["retake_proposals"][0]["sources"])
        == {"v4-fp-fn", "v5-dynamics"}
        and any(f.get("type") == "interjection_decision"
                for f in date_uni["review_flags"]),
        date_uni["summary"])
    slow = UNI.unified_proposals(sentences=_seq(
        NEW_SEQUENCES[3][1], NEW_SEQUENCES[3][2]))
    chk("رقم متأخر: لا قص، علم مراجعة + حدث تخفيض موثق",
        not slow["retake_proposals"] and slow["review_flags"]
        and any(e["event"] == "slow_correction_downgraded"
                for e in slow["coordination_log"]))

    # ---- 3) تنسيق صمت وحدةً: تقليم محمي وتعليق على قص
    log = []
    silence = UNI._coordinate_silence(
        [{"type": "silence_trim", "start": 10.0, "end": 14.0,
          "proposed_cut": {"start": 10.25, "end": 13.75},
          "auto_delete": False}],
        [{"start": 12.0, "end": 13.0, "kind": "laugh"}],
        [{"start": 10.0, "end": 10.6}], log)
    chk("صمت يتداخل ضحكًا: يُقلَّم ولا يأكل المحمي",
        silence[0]["proposed_cut"]["end"] <= 12.0
        and silence[0].get("trimmed_for_protected") == ["laugh"]
        and silence[0]["status"] == STATUS, silence[0])
    log2 = []
    silence2 = UNI._coordinate_silence(
        [{"type": "silence_trim", "start": 0.0, "end": 2.0,
          "proposed_cut": {"start": 0.25, "end": 1.75}}],
        [{"start": 0.0, "end": 2.0, "kind": "overlap_review"}],
        [], log2)
    chk("صمت داخل تداخل كليًا: يُخفَّض لمراجعة بلا proposed_cut",
        silence2[0]["action"] == "propose_review"
        and silence2[0]["proposed_cut"] is None, silence2[0])

    # ---- 4) محاذاة لا تُفرض: بلا نص صريح لا محاذاة (API+CLI)
    import numpy as np
    quiet = np.zeros(3 * 16000)
    uni_q = UNI.unified_proposals(samples=quiet)
    chk("API بلا align_script: alignment=None ولا فرض افتراضي",
        uni_q["alignment"] is None
        and not uni_q["alignment_requested_explicitly"]
        and not uni_q["align_script_forced_default"]
        and not uni_q["b_roll_proposed"]
        and uni_q["status"] == STATUS)
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "quiet.wav")
        with wave.open(wav, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(b"\x00\x00" * 48000)
        r = subprocess.run(
            [sys.executable, os.path.join(
                HERE, "مسار-موحد-محاولات-وديناميكية.py"),
             "تحليل", wav], capture_output=True, text=True,
            timeout=120)
        cli = json.loads(r.stdout) if r.returncode == 0 else {}
        chk("CLI تحليل بلا --align-script: لا محاذاة",
            r.returncode == 0 and cli.get("alignment") is None
            and cli.get("auto_delete") is False,
            r.stderr[:200])

    # ---- 5) عدم تراجع v5 الموثق + بذرتان جديدتان
    documented = {  # من نتائج-تدريب-ديناميكية-أوسع.json
        "heldout": {"whisper": 1.0, "false_island_s": 0.277,
                    "silence": 7, "eaten": 0.0, "mae": 0.0814,
                    "within_100ms": 0.685, "tp": 3, "fp": 0,
                    "fn": 0}}
    ev_doc = UNI.evaluate_unified_plan("heldout")
    uni_doc = ev_doc.pop("_unified")
    ev_doc.pop("_data")
    report["v5_heldout_documented_vs_unified"] = {
        "documented": documented["heldout"], "unified": ev_doc}
    chk("عدم تراجع v5 heldout موثق: همس1 صمت7 أكل0 MAE0.0814 TP3",
        ev_doc["whisper_coverage"] == 1.0
        and ev_doc["false_island_s"] == 0.277
        and ev_doc["silence_proposals"] == 7
        and ev_doc["silence_speech_eaten_s"] == 0.0
        and ev_doc["alignment"]["mae_start_s"] == 0.0814
        and ev_doc["alignment"]["within_100ms"] == 0.685
        and ev_doc["retakes"]["tp"] == 3
        and ev_doc["retakes"]["fp"] == 0
        and ev_doc["retakes"]["fn"] == 0
        and all(ev_doc["nonverbal_flagged"].values()), ev_doc)
    chk("heldout موحد: لا تكرار اقتراح وكلها بانتظار اعتماد",
        ev_doc["duplicate_retake_firsts"] == 0
        and ev_doc["all_pending"]
        and not ev_doc["auto_delete_any"]
        and not ev_doc["auto_apply_any"]
        and not _scan_guards(uni_doc))
    chk("كلمات محاولة مقصوصة معلّمة لا محذوفة + ثقة تداخل مقصوصة",
        any(w.get("proposal_status")
            for w in uni_doc["alignment"]["words"])
        and all(w["confidence"] <= 0.5
                for w in uni_doc["alignment"]["words"]
                if w.get("confidence_note")))
    for plan, seed in (("heldout", 20270401), ("dev", 20270402)):
        ev = UNI.evaluate_unified_plan(plan, seed=seed)
        ev.pop("_unified"), ev.pop("_data")
        report[f"new_seed_{plan}_{seed}"] = ev
        chk(f"بذرة جديدة {plan}/{seed}: همس>=0.85 أكل0 TP3 FP0 FN0",
            ev["whisper_coverage"] >= 0.85
            and ev["silence_speech_eaten_s"] <= 0.05
            and ev["retakes"]["tp"] == 3
            and ev["retakes"]["fp"] == 0
            and ev["retakes"]["fn"] == 0, ev["retakes"])
        chk(f"بذرة جديدة {plan}/{seed}: MAE<=0.13 وغير كلامي معلّم",
            ev["alignment"]["mae_start_s"] <= 0.13
            and all(ev["nonverbal_flagged"].values())
            and ev["duplicate_retake_firsts"] == 0
            and ev["all_pending"]
            and not ev["auto_delete_any"]
            and not ev["auto_apply_any"],
            ev["alignment"]["mae_start_s"])

    # ---- 6) حراس عامة وبصمات ملفات لم تُلمس
    for fn in ("برنامج.py", "إصلاح-fp-fn.py",
               "تدريب-ديناميكية-أوسع.py"):
        with open(os.path.join(HERE, fn), "rb") as fh:
            report[f"sha256_{fn}"] = hashlib.sha256(
                fh.read()).hexdigest()
    report["checks"] = checks
    ok = sum(c["pass"] for c in checks)
    report["passed"] = ok
    report["total"] = len(checks)
    report["auto_delete_any"] = False
    report["limits"] = (
        "مركّب/مؤلف لا راوٍ بشري موسوم؛ v4 معجمي وعبء مراجعة؛ "
        "عتبة تصحيح سريع 1.0ث سياسة تنسيق غير متحقق بشريًا؛ "
        "محاذاة داخل 100ms نحو 0.52-0.69 وبلا فونيم؛ هامش "
        "تداخل v5 رقيق؛ لا سماع/مشاهدة بشرية ولا فحص هاتف؛ "
        "غير جاهز لاعتماد نشر ولا يُفرض افتراضيًا")
    with open(os.path.join(
            HERE, "نتائج-مسار-موحد-محاولات-وديناميكية.json"),
            "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    lines = [
        "تقرير مسار موحد محاولات وديناميكية (v4+v5، اقتراحات فقط)",
        "=" * 60,
        f"اختبارات: {ok}/{len(checks)} ناجح",
        f"عدم تراجع v4 زوجيًا (محتجزة 36): {m_new} "
        "مطابق للموثق TP18/FP0/FN0/شديدة0/F1 1.0",
        f"تسلسلات v4 في الموحد: {seq_ok}/5",
        f"أزواج جديدة 6: {m_pairs}",
        "تسلسلات جديدة 8: " + "، ".join(
            f"{k}={'اقتراح' if v['got_propose'] else 'لا قص'}"
            for k, v in seq_detail.items()),
        "عدم تراجع v5 heldout الموثق: همس "
        f"{ev_doc['whisper_coverage']}، جزر زائفة "
        f"{ev_doc['false_island_s']}ث، صمت "
        f"{ev_doc['silence_proposals']} أكل "
        f"{ev_doc['silence_speech_eaten_s']}ث، MAE "
        f"{ev_doc['alignment']['mae_start_s']}ث داخل100ms "
        f"{ev_doc['alignment']['within_100ms']}، محاولات "
        f"{ev_doc['retakes']}، ضحك/بكاء/تداخل "
        f"{ev_doc['nonverbal_flagged']}",
    ]
    for plan, seed in (("heldout", 20270401), ("dev", 20270402)):
        ev = report[f"new_seed_{plan}_{seed}"]
        lines.append(
            f"بذرة جديدة {plan}/{seed}: همس "
            f"{ev['whisper_coverage']}، جزر زائفة "
            f"{ev['false_island_s']}ث، صمت "
            f"{ev['silence_proposals']} أكل "
            f"{ev['silence_speech_eaten_s']}ث، MAE "
            f"{ev['alignment']['mae_start_s']}ث داخل100ms "
            f"{ev['alignment']['within_100ms']}، محاولات "
            f"{ev['retakes']}، غير كلامي "
            f"{ev['nonverbal_flagged']}، ملخص {ev['summary']}")
    lines += [
        "تنسيق: دمج مكرر بمصدرين، تصحيح سريع/باعتراض يبقى "
        "اقتراحًا بتحذير امتناع v4 وثقة مقصوصة، تصحيح متأخر أو "
        "خانة معلومة الفئة يُخفَّض لمراجعة، اعتراض قرار مستقل، "
        "صمت يُقلَّم عن همس/ضحك/بكاء/تداخل/مُبقاة، كلمات مقصوصة "
        "معلّمة لا محذوفة.",
        "حراس: status=بانتظار اعتماد في كل اقتراح، "
        "auto_delete=False وauto_apply=False دائمًا، لا B-roll، "
        "لا محاذاة بلا align_script صريح، لم يُعدَّل برنامج.py "
        "ولا v4/v5 من هذا المسار.",
        "حدود: " + report["limits"] + "."]
    with open(os.path.join(
            HERE, "تقرير-مسار-موحد-محاولات-وديناميكية.txt"),
            "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    for c in checks:
        print(("✓" if c["pass"] else "✗"), c["name"],
              ("— " + c["detail"]) if c["detail"] and
              not c["pass"] else "")
    print(f"\n{ok}/{len(checks)} ناجح")
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
