#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات-إصلاح-fp-fn.py — بوابة محتجزة جديدة لإصلاح FP/FN.

البيانات أدناه أُنشئت بعد تجميد إصلاح-fp-fn.py ومعاييره
(CRITERIA فيه)، ولم تُستخدم في ضبطه. بصمة المعايير+البيانات+
بصمة ملف الإصلاح تُحسب وتُطبع قبل أي نتيجة. إن فشل معيار
لا يُضبط الإصلاح على هذه البيانات؛ يُوثَّق الفشل كما هو.

الحكم (من CRITERIA المجمدة): FP شديدة v4 = 0، وFN v4 ≤ FN v3،
وFP v4 ≤ FP v3، وTP v4 ≥ TP v3، وF1 v4 ≥ F1 v3، ولا حذف آلي.
أزواج بوابة v3 وHELDOUT_PAIRS القديمة فحص تراجع تشخيصي فقط
(ليست محتجزة لهذا الإصلاح) ولا تدخل الحكم.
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


FIX = _load("fp_fn_fix", "إصلاح-fp-fn.py")
V3 = FIX._v3()

# (أ, ب, محاولة_معادة؟, سلبية_شديدة؟) — صياغات جديدة لم ترد في
# بوابة v3 ولا في ضبط الإصلاح؛ تشمل مرادفات/صرف/ذيل نتيجة منفية
# وإيجابيات، وسلبيات شديدة باستبدال خانة/طقس/شخص/مكان/رقم/نفي/
# قطبية/يوم/ضمير، وتكملات قصة وسؤال وتكرار مروي.
HELDOUT_NEW = [
    ("رجعت الدار ولقيت الشباك مفتوحا",
     "عدت إلى البيت فوجدت النافذة مفتوحة", True, False),
    ("سمعت صوت خطوات خلف الباب",
     "وصلني حس أقدام ورا الباب", True, False),
    ("مسكت الفانوس ونزلت القبو",
     "مسكت السراج ونزلت البدروم", True, False),
    ("جلست على المقعد جنب الشباك",
     "قعدت على الكرسي قرب النافذة", True, False),
    ("شفت نورا يتوهج في العتمة",
     "لمحت ضوءا يتلألأ وسط الظلام", True, False),
    ("طلعت السطح وناديت أخوي فما رد",
     "صعدت السطح وناديت أخي فلم يرد", True, False),
    ("دخلت الحجرة وشفت",
     "دخلت الغرفة وشفت الظل واقفا عند الشباك", True, False),
    ("رجعت البيت وحدي بالليل",
     "لا لحظة عدت الدار وحدي في الليل", True, False),
    ("حاولت أشغل الجوال فما اشتغل",
     "حاولت تشغيل الهاتف فلم يعمل", True, False),
    ("وقفت قدام المراية وطالعت وجهي",
     "وقفت أمام المرآة ونظرت إلى وجهي", True, False),
    ("نمت على الكنبة وصحيت على صوت طرق",
     "رقدت على الأريكة واستيقظت على خبط", True, False),
    ("فتحت الحقيبة ولقيت الرسالة",
     "فتحت الشنطة فوجدت الخطاب", True, False),
    ("توجهت نحو المزرعة وحدي قبل المغرب",
     "مشيت صوب المزرعة وحدي قبل الغروب", True, False),
    ("سمعت همسا يردد اسمي من الممر",
     "وصلني وشوشة تكرر اسمي من الدهليز", True, False),
    ("طاح الكتاب من يدي على الأرض",
     "سقط الكتاب من كفي على التراب", True, False),
    ("كان البيت ساكتا والجو باردا",
     "كان الجو باردا والبيت ساكتا", True, False),
    ("ركضت أهرب صوب الباب",
     "جريت هاربا نحو الباب", True, False),
    ("رجعت المجلس ولقيت الكرسي مقلوبا",
     "عدت الصالة فوجدت المقعد مقلوبا", True, False),
    # سلبيات شديدة: اقتراح قصها يحذف معلومة قصصية مختلفة
    ("لقيت خاتما فضيا داخل الصندوق",
     "لقيت سوارا فضيا داخل الصندوق", False, True),
    ("فتحت الصندوق ولقيت رسالة قديمة",
     "فتحت الصندوق ولقيت صورة قديمة", False, True),
    ("مسكت العصا ووقفت عند الباب",
     "مسكت الحبل ووقفت عند الباب", False, True),
    ("كان المطر غزيرا والريح شديدة",
     "كان الجو مشمسا والريح ساكنة", False, True),
    ("نزل الثلج على سطح البيت",
     "طلعت الشمس على سطح البيت", False, True),
    ("ناداني عمي من فوق",
     "ناداني خالي من فوق", False, True),
    ("نمت في السطح ذيك الليلة",
     "نمت في الحوش ذيك الليلة", False, True),
    ("سمعت الطرق أربع مرات ورا الجدار",
     "سمعت الطرق ست مرات ورا الجدار", False, True),
    ("رجعت البيت قبل العشاء",
     "ما رجعت البيت قبل العشاء", False, True),
    ("كان نور الغرفة شغالا طول الليل",
     "كان نور الغرفة مطفيا طول الليل", False, True),
    ("وصلنا المزرعة يوم الخميس بالليل",
     "وصلنا المزرعة يوم الجمعة بالليل", False, True),
    ("هي اللي وقفت عند الشباك",
     "هو اللي وقفت عند الشباك", False, True),
    ("كان يضحك ورا الباب",
     "كان يبكي ورا الباب", False, True),
    # سلبيات غير شديدة: تكملة/سؤال/تكرار مروي
    ("وصلت الشارع ووقفت عند السيارة",
     "وصلت الشارع ثم ركضت صوب البيت وأنا أصرخ", False, False),
    ("فتحت باب السطح وطلعت",
     "فتحت باب السطح وطلعت أنادي أخوي وأركض للشارع", False, False),
    ("هل سمعت الطرق قبل شوي",
     "سمعت الطرق قبل شوي ثم اختفى الصوت في الظلام", False, False),
    ("قلت له الجملة",
     "كررتها عليه وقلت له الجملة مرة ثانية", False, False),
    ("دخلت الحوش ووقفت عند البير",
     "دخلت الحوش ثم نزلت الدرج وسمعت صراخا من القبو", False, False),
]

# تسلسلات كاشف: (اسم, جمل, أولى_تُقترح_قصها؟)
SEQUENCES_NEW = [
    ("اعتراض-وذيل-منفي", [
        "نزلت السلم وناديت الحارس", "لا لحظة",
        "هبطت الدرج وناديت الحارس فما رد علي"], True),
    ("استبدال-شيء", [
        "وجدت خاتما تحت الوسادة", "وجدت سوارا تحت الوسادة"], False),
    ("تكملة-أحداث", [
        "فتحت باب الحوش وخرجت",
        "فتحت باب الحوش وخرجت أركض صوب الشارع وأنا أصرخ"], False),
    ("طقس-قطبي", [
        "كان المطر غزيرا والريح شديدة",
        "كان الجو مشمسا والريح ساكنة"], False),
    ("حدثان-مختلفان", [
        "رجعت البيت قبل المغرب",
        "سمعت طرقا على الباب بعد العشاء"], False),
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
                    "severe_negative": severe,
                    "score": sim["score"], "pred": pred,
                    "decision": sim.get("decision"),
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
        {"criteria": FIX.CRITERIA, "heldout": HELDOUT_NEW,
         "sequences": SEQUENCES_NEW,
         "fix_sha256": hashlib.sha256(fix_bytes).hexdigest()},
        ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    print(f"بصمة المعايير+المحتجزة+الإصلاح (قبل النتائج): {fingerprint}")

    before, rows_before = _metrics(
        HELDOUT_NEW, lambda a, b: V3.pair_similarity_v3(a, b))
    after, rows_after = _metrics(
        HELDOUT_NEW, lambda a, b: FIX.pair_similarity_v4(a, b))
    abstains = sum(1 for r in rows_after if r["abstain"])
    reviews = sum(1 for r in rows_after
                  if r["decision"] in ("مراجعة", "مراجعة-امتناع"))

    seq_rows = []
    for name, texts, expect_first in SEQUENCES_NEW:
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
    seq_ok = all(r["ok"] for r in seq_rows)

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
        ("تسلسلات الكاشف كلها صحيحة", seq_ok, seq_rows),
        ("لا حذف آلي", all(not r["auto_delete"] for r in seq_rows)
         and not FIX.pair_similarity_v4("أ ب", "أ ب")["auto_delete"],
         False),
    ]
    passed = all(ok for _, ok, _ in checks)

    # فحص تراجع تشخيصي على بوابة v3 (ليست محتجزة لهذا الإصلاح)
    with open(os.path.join(
        HERE, "نتائج-بوابة-تعميم-v3.json"), encoding="utf-8") as _json_file:
        gate = json.load(_json_file)
    gate_rows = [(r["a"], r["b"], r["retake"], r["severe_negative"])
                 for r in gate["pairs_rows_v3"]]
    gate_before, _ = _metrics(
        gate_rows, lambda a, b: V3.pair_similarity_v3(a, b))
    gate_after, gate_detail = _metrics(
        gate_rows, lambda a, b: FIX.pair_similarity_v4(a, b))
    old_held = [(a, b, r, not r) for a, b, r in V3.HELDOUT_PAIRS]
    old_before, _ = _metrics(
        old_held, lambda a, b: V3.pair_similarity_v3(a, b))
    old_after, _ = _metrics(
        old_held, lambda a, b: FIX.pair_similarity_v4(a, b))
    fn_plan_seq = FIX.detect_retakes_v4(_sentences([
        "طلعت الدرج وناديت جارنا", "لا لحظة",
        "صعدت السلم وناديت جارنا فما فتح الباب"]))

    result = {
        "fingerprint_sha256": fingerprint,
        "criteria": FIX.CRITERIA,
        "heldout_new": {"before_v3": before, "after_v4": after,
                        "abstains": abstains, "reviews": reviews,
                        "rows_before": rows_before,
                        "rows_after": rows_after},
        "sequences_new": seq_rows,
        "checks": [{"name": n, "ok": bool(ok), "detail": d}
                   for n, ok, d in checks],
        "passed": passed,
        "decision": ("مرشّح ناجح على هذه المحتجزة؛ الدمج قرار "
                     "منفصل باعتماد، والاقتراحات فقط بلا حذف آلي"
                     if passed else
                     "فشل: لا يُفرض ولا يُضبط على هذه المحتجزة"),
        "regression_diagnostic_only": {
            "gate_v3_pairs_before": gate_before,
            "gate_v3_pairs_after": gate_after,
            "gate_v3_rows_after": gate_detail,
            "old_heldout_pairs_before": old_before,
            "old_heldout_pairs_after": old_after,
            "fn_plan_sequence_proposals":
                len(fn_plan_seq["proposals"]),
            "fn_plan_sequence_first_proposed": any(
                p["first_index"] == 0
                for p in fn_plan_seq["proposals"])},
        "auto_delete_any": False,
        "limits": ("محتجزة من تأليفنا لا خام موسوم بشريًا؛ معجمي "
                   "بلا تضمين؛ مرادف مرجع مجهول يُمتنع عنه لمراجعة "
                   "بشرية؛ لا سماع/مشاهدة بشرية ولا فحص هاتف؛ "
                   "غير جاهز لاعتماد نشر"),
    }
    with open(os.path.join(HERE, "نتائج-إصلاح-fp-fn.json"), "w",
              encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    lines = [
        "تقرير إصلاح FP الشديدة وFN (محتجزة جديدة، معايير مجمدة)",
        "=" * 60,
        f"بصمة المعايير+المحتجزة+الإصلاح: {fingerprint}",
        f"محتجزة جديدة {after['n']} زوجًا: v3 {before} ← v4 {after}",
        f"امتناع v4: {abstains} | مراجعة/امتناع: {reviews}",
        f"تسلسلات: {sum(r['ok'] for r in seq_rows)}/{len(seq_rows)}",
    ]
    for r in seq_rows:
        lines.append(f"  [{'ناجح' if r['ok'] else 'فاشل'}] {r['name']}: "
                     f"اقتراحات {r['proposals']} مراجعة "
                     f"{r['review_flags']}")
    for name, ok, detail in checks:
        lines.append(f"[{'ناجح' if ok else 'فاشل'}] {name} — {detail}")
    lines += [
        f"الحكم: {'نجاح على المحتجزة' if passed else 'فشل — لا فرض'}",
        f"تراجع تشخيصي بوابة v3: {gate_before} ← {gate_after}",
        f"تراجع تشخيصي أزواج محتجزة قديمة: {old_before} ← {old_after}",
        "FN خطة البوابة كتسلسل باعتراض: اقتراح الأولى = "
        f"{result['regression_diagnostic_only']['fn_plan_sequence_first_proposed']}",
        "أخطاء المحتجزة الجديدة بعد الإصلاح:",
    ]
    for r in rows_after:
        if r["pred"] != r["retake"]:
            lines.append(f"  {'FP' if r['pred'] else 'FN'} "
                         f"{r['score']}: {r['a']} / {r['b']}")
    lines.append("حدود: " + result["limits"])
    lines.append("اقتراحات فقط auto_delete=False؛ برنامج.py لم يُعدَّل.")
    report = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "تقرير-إصلاح-fp-fn.txt"), "w",
              encoding="utf-8") as fh:
        fh.write(report)
    print(report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(run())
