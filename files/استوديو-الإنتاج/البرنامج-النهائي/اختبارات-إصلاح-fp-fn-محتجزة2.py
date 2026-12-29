#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات-إصلاح-fp-fn-محتجزة2.py — بوابة محتجزة ثانية جديدة.

السياق بصدق: محتجزة أولى (36 زوجًا) فشل عليها المرشّح الأول
(FN زاد) فصارت بيانات تطوير، وصُححت عيوب بنيوية عامة ظهرت
فيها وفي تراجع بوابة v3. البيانات أدناه صياغات وألفاظ جديدة
أُنشئت بعد تجميد المرشّح المصحح ومعاييره (CRITERIA في
إصلاح-fp-fn.py)، ولم تُستخدم في ضبطه. بصمة المعايير+البيانات+
ملف الإصلاح تُحسب قبل أي نتيجة. إن فشل معيار لا يُفرض
الإصلاح ولا يُضبط على هذه البيانات.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(key, filename):
    path = os.path.join(HERE, filename)
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


FIX = _load("fp_fn_fix2", "إصلاح-fp-fn.py")
V3 = FIX._v3()

HELDOUT_NEW2 = [
    ("رجعت الشقة ولقيت الباب مقفلا",
     "عدت الشقة فوجدت الباب مسكرا", True, False),
    ("سمعت دقا على الشباك في الليل",
     "وصلني خبط على النافذة بالليل", True, False),
    ("حملت المصباح ونزلت الدرج",
     "حملت الفانوس وهبطت السلم", True, False),
    ("قعدت على الفراش جنب الباب",
     "جلست على السرير قرب الباب", True, False),
    ("شفت وميضا يلمع خلف الستارة",
     "لمحت بريقا يتوهج ورا الستارة", True, False),
    ("ناديت الحارس عند البوابة فما جاوب",
     "ناديت الحارس عند الباب فلم يجب", True, False),
    ("فتحت الخزانة وشفت",
     "فتحت الدولاب وشفت ثوبا قديما معلقا", True, False),
    ("مشيت وحدي صوب الوادي قبل الفجر",
     "لا لحظة توجهت وحدي نحو الوادي قبل الفجر", True, False),
    ("حاولت أشغل المصباح فما اشتغل",
     "حاولت تشغيل السراج فلم يعمل", True, False),
    ("وقفت أمام الشباك وطالعت الشارع",
     "وقفت قدام النافذة ونظرت إلى الطريق", True, False),
    ("صحيت بدري على صوت الأذان",
     "استيقظت مبكرا على صوت الأذان", True, False),
    ("فتحت الشنطة ولقيت المحفظة",
     "فتحت الحقيبة فوجدت المحفظة", True, False),
    ("توجهت نحو السطح وحدي بعد العشاء",
     "مشيت صوب السطح وحدي بعد العشاء", True, False),
    ("سمعت صياحا من الحوش بالليل",
     "وصلني صراخ من الفناء في الليل", True, False),
    ("سقطت الصورة من الجدار على الأرض",
     "طاحت الصورة من الحائط على التراب", True, False),
    ("كان الممر مظلما والبيت هادئا",
     "كان البيت هادئا والممر مظلما", True, False),
    ("جريت هاربا صوب السيارة",
     "ركضت أهرب نحو العربية", True, False),
    ("رجعت الغرفة ولقيت الكتاب مفتوحا",
     "عدت الحجرة فوجدت الكتاب مفتوحا", True, False),
    # سلبيات شديدة جديدة الألفاظ
    ("وجدت ظرفا أصفر تحت الوسادة",
     "وجدت علبة صفراء تحت الوسادة", False, True),
    ("فتحت الدرج ولقيت ساعة قديمة",
     "فتحت الدرج ولقيت نظارة قديمة", False, True),
    ("أمسكت الحبل ووقفت عند البير",
     "أمسكت العصا ووقفت عند البير", False, True),
    ("كان الجو غائما والمطر غزيرا",
     "كان الجو صافيا والشمس مشرقة", False, True),
    ("نزل الضباب على القرية بالليل",
     "طلع القمر على القرية بالليل", False, True),
    ("نادتني عمتي من المطبخ",
     "نادتني خالتي من المطبخ", False, True),
    ("نمت في الخيمة ذيك الليلة",
     "نمت في المخزن ذيك الليلة", False, True),
    ("طرق الباب مرتين ورا بعض",
     "طرق الباب خمس مرات ورا بعض", False, True),
    ("دخلت الغرفة قبل الفجر",
     "ما دخلت الغرفة قبل الفجر", False, True),
    ("كان باب الحوش مفتوحا طول الليل",
     "كان باب الحوش مقفلا طول الليل", False, True),
    ("سافرنا يوم الاثنين قبل المغرب",
     "سافرنا يوم الثلاثاء قبل المغرب", False, True),
    ("هو اللي ناداني من السطح",
     "هي اللي نادتني من السطح", False, True),
    ("كان يبكي عند الباب",
     "كان يضحك عند الباب", False, True),
    # سلبيات غير شديدة
    ("وصلت البير ووقفت عنده",
     "وصلت البير ثم نزلت الدرج وركضت صوب الحوش", False, False),
    ("فتحت باب المجلس ودخلت",
     "فتحت باب المجلس ودخلت أنادي أمي وأركض صوب المطبخ",
     False, False),
    ("هل نادى أحد اسمي قبل شوي",
     "نادى أحد اسمي قبل شوي ثم سكت الصوت فجأة", False, False),
    ("حكيت له القصة",
     "أعدتها عليه وحكيت له القصة مرة ثانية", False, False),
    ("مشيت في الشارع ووقفت عند السوق",
     "مشيت في الشارع ثم دخلت المسجد وسمعت صراخا من برا",
     False, False),
]

SEQUENCES_NEW2 = [
    ("اعتراض-وذيل-منفي-2", [
        "صعدت الدرج وناديت الحارس", "لا لحظة",
        "طلعت السلم وناديت الحارس فما جاوب علي"], True),
    ("استبدال-شيء-2", [
        "وجدت ظرفا تحت الوسادة", "وجدت علبة تحت الوسادة"], False),
    ("تكملة-أحداث-2", [
        "فتحت باب المجلس ودخلت",
        "فتحت باب المجلس ودخلت أنادي أمي وأركض صوب المطبخ"],
     False),
    ("طقس-قطبي-2", [
        "كان الجو غائما والمطر غزيرا",
        "كان الجو صافيا والشمس مشرقة"], False),
    ("حدثان-مختلفان-2", [
        "رجعت الشقة قبل العشاء",
        "سمعت دقا على الشباك بعد الفجر"], False),
]


def _metrics(rows, score_fn):
    tp = fp = fn = tn = severe_fp = 0
    out = []
    for a, b, retake, severe in rows:
        sim = score_fn(a, b)
        pred = sim["score"] >= FIX.LIKELY and not sim.get("abstain")
        if retake and pred:
            tp += 1
        elif retake:
            fn += 1
        elif pred:
            fp += 1
            severe_fp += int(severe)
        else:
            tn += 1
        out.append({"a": a, "b": b, "retake": retake,
                    "severe_negative": severe, "score": sim["score"],
                    "pred": pred, "decision": sim.get("decision"),
                    "abstain": bool(sim.get("abstain"))})
    f1 = (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0
    return ({"tp": tp, "fp": fp, "fn": fn, "tn": tn,
             "severe_fp": severe_fp, "n": len(rows),
             "f1": round(f1, 4)}, out)


def _sentences(texts):
    return [{"start": i * 3.0, "end": i * 3.0 + 2.0, "text": t}
            for i, t in enumerate(texts)]


def run():
    with open(os.path.join(HERE, "إصلاح-fp-fn.py"),
                     "rb") as _f2_file:
        fix_bytes = _f2_file.read()
    fingerprint = hashlib.sha256(json.dumps(
        {"criteria": FIX.CRITERIA, "heldout2": HELDOUT_NEW2,
         "sequences2": SEQUENCES_NEW2,
         "fix_sha256": hashlib.sha256(fix_bytes).hexdigest()},
        ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    print(f"بصمة المعايير+المحتجزة2+الإصلاح (قبل النتائج): {fingerprint}")

    before, rows_before = _metrics(
        HELDOUT_NEW2, lambda a, b: V3.pair_similarity_v3(a, b))
    after, rows_after = _metrics(
        HELDOUT_NEW2, lambda a, b: FIX.pair_similarity_v4(a, b))
    abstains = sum(1 for r in rows_after if r["abstain"])
    reviews = sum(1 for r in rows_after
                  if r["decision"] in ("مراجعة", "مراجعة-امتناع"))
    seq_rows = []
    for name, texts, expect_first in SEQUENCES_NEW2:
        det = FIX.detect_retakes_v4(_sentences(texts))
        proposed_first = any(p["first_index"] == 0
                             for p in det["proposals"])
        seq_rows.append({
            "name": name, "expect_first_proposed": expect_first,
            "first_proposed": proposed_first,
            "ok": proposed_first == expect_first,
            "proposals": len(det["proposals"]),
            "review_flags": len(det["review_flags"]),
            "auto_delete": det["auto_delete"]})
    checks = [
        ("FP شديدة v4 = 0", after["severe_fp"] == 0, after),
        ("FN v4 <= FN v3", after["fn"] <= before["fn"],
         [before["fn"], after["fn"]]),
        ("FP v4 <= FP v3", after["fp"] <= before["fp"],
         [before["fp"], after["fp"]]),
        ("TP v4 >= TP v3", after["tp"] >= before["tp"],
         [before["tp"], after["tp"]]),
        ("F1 v4 >= F1 v3", after["f1"] >= before["f1"],
         [before["f1"], after["f1"]]),
        ("تسلسلات الكاشف كلها صحيحة",
         all(r["ok"] for r in seq_rows), seq_rows),
        ("لا حذف آلي",
         all(not r["auto_delete"] for r in seq_rows), False),
    ]
    passed = all(ok for _, ok, _ in checks)

    # سياق الجولات السابقة (تطوير/تراجع تشخيصي، لا يدخل الحكم)
    with open(os.path.join(
        HERE, "نتائج-إصلاح-fp-fn-محاولة1-فاشلة.json"),
        encoding="utf-8") as _json_file:
        round1 = json.load(_json_file)
    with open(os.path.join(
        HERE, "نتائج-بوابة-تعميم-v3.json"), encoding="utf-8") as _json_file:
        gate = json.load(_json_file)
    gate_rows = [(r["a"], r["b"], r["retake"], r["severe_negative"])
                 for r in gate["pairs_rows_v3"]]
    gate_before, _ = _metrics(
        gate_rows, lambda a, b: V3.pair_similarity_v3(a, b))
    gate_after, _ = _metrics(
        gate_rows, lambda a, b: FIX.pair_similarity_v4(a, b))
    fn_plan_seq = FIX.detect_retakes_v4(_sentences([
        "طلعت الدرج وناديت جارنا", "لا لحظة",
        "صعدت السلم وناديت جارنا فما فتح الباب"]))

    result = {
        "fingerprint_sha256": fingerprint,
        "criteria": FIX.CRITERIA,
        "heldout_new2": {"before_v3": before, "after_v4": after,
                         "abstains": abstains, "reviews": reviews,
                         "rows_before": rows_before,
                         "rows_after": rows_after},
        "sequences_new2": seq_rows,
        "checks": [{"name": n, "ok": bool(ok), "detail": d}
                   for n, ok, d in checks],
        "passed": passed,
        "decision": ("مرشّح ناجح على المحتجزة الثانية؛ الدمج في "
                     "برنامج.py قرار منفصل باعتماد، واقتراحات فقط"
                     if passed else
                     "فشل: لا يُفرض ولا يُضبط على هذه المحتجزة"),
        "context_not_in_verdict": {
            "round1_heldout_now_development": {
                "before_v3": round1["heldout_new"]["before_v3"],
                "after_first_candidate":
                    round1["heldout_new"]["after_v4"],
                "passed": round1["passed"]},
            "gate_v3_pairs_regression": {
                "before": gate_before, "after": gate_after},
            "fn_plan_sequence_first_proposed": any(
                p["first_index"] == 0
                for p in fn_plan_seq["proposals"])},
        "auto_delete_any": False,
        "limits": ("محتجزة من تأليفنا لا خام موسوم بشريًا؛ معجمي "
                   "بلا تضمين؛ مرادف مرجع مجهول يُمتنع عنه لمراجعة "
                   "بشرية؛ لا سماع/مشاهدة بشرية ولا فحص هاتف؛ "
                   "غير جاهز لاعتماد نشر"),
    }
    with open(os.path.join(HERE, "نتائج-إصلاح-fp-fn-محتجزة2.json"),
              "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    lines = [
        "تقرير إصلاح FP الشديدة وFN — محتجزة ثانية جديدة",
        "=" * 60,
        f"بصمة المعايير+المحتجزة2+الإصلاح: {fingerprint}",
        "جولة أولى فاشلة (صارت تطويرًا): v3 "
        f"{round1['heldout_new']['before_v3']} ← مرشّح أول "
        f"{round1['heldout_new']['after_v4']}",
        f"محتجزة ثانية {after['n']} زوجًا: v3 {before} ← v4 {after}",
        f"امتناع v4: {abstains} | مراجعة/امتناع: {reviews}",
        f"تسلسلات: {sum(r['ok'] for r in seq_rows)}/{len(seq_rows)}",
    ]
    for name, ok, detail in checks:
        lines.append(f"[{'ناجح' if ok else 'فاشل'}] {name} — {detail}")
    lines += [
        f"الحكم: {'نجاح على المحتجزة الثانية' if passed else 'فشل — لا فرض'}",
        f"تراجع تشخيصي بوابة v3: {gate_before} ← {gate_after}",
        "أخطاء المحتجزة الثانية بعد الإصلاح:",
    ]
    for r in rows_after:
        if r["pred"] != r["retake"]:
            lines.append(f"  {'FP' if r['pred'] else 'FN'} "
                         f"{r['score']}: {r['a']} / {r['b']}")
    lines.append("حدود: " + result["limits"])
    lines.append("اقتراحات فقط auto_delete=False؛ برنامج.py لم يُعدَّل.")
    report = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "تقرير-إصلاح-fp-fn-محتجزة2.txt"),
              "w", encoding="utf-8") as fh:
        fh.write(report)
    print(report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(run())
