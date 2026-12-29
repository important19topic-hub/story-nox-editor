#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ربط Q3 بمسار التصدير: run_q3_export_gate قياس فعلي،
سليم مقبول، منحرف محجوب، غياب حوار/سرير not_applicable معلن لا
نجاح صامت، وأخطاء تعود dict محجوبًا بأصلها بلا رفع استثناء."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "q3", os.path.join(HERE, "تقرير-علو-Q3.py"))
q3 = importlib.util.module_from_spec(spec)
sys.modules["q3"] = q3
spec.loader.exec_module(q3)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def sine(path, freq, amp, pan="center", dur=3):
    expr = (f"{amp}*sin(2*PI*{freq}*t)|{amp}*sin(2*PI*{freq}*t)"
            if pan == "center" else f"{amp}*sin(2*PI*{freq}*t)|0")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
                    "-i", f"aevalsrc={expr}:s=48000:d={dur}",
                    "-c:a", "pcm_s16le", path], check=True)


def mix(path, a, b):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", a,
                    "-i", b, "-filter_complex", "amix=inputs=2:normalize=0",
                    "-c:a", "pcm_s16le", path], check=True)


with tempfile.TemporaryDirectory() as td:
    dlg = os.path.join(td, "حوار.wav"); sine(dlg, 220, 0.16)
    bed = os.path.join(td, "سرير.wav"); sine(bed, 110, 0.02)
    final = os.path.join(td, "ناتج.wav"); mix(final, dlg, bed)

    # 1) سليم بمسارين: مقبول كاملًا وتقرير بجانب الناتج
    r = q3.run_q3_export_gate(final, dlg, bed)
    print("Q3-INT-OK:", json.dumps(
        {k: r[k] for k in ("ok", "blocked", "verdict", "fully_verified",
                           "sign_off_blocked", "measured")},
        ensure_ascii=False))
    check("سليم: ok وغير محجوب ومتحقق كاملًا",
          r["ok"] is True and r["blocked"] is False
          and r["verdict"] == "pass" and r["fully_verified"] is True
          and r["sign_off_blocked"] is False and r["not_applicable"] == [],
          f"{r['verdict']} reasons={r['reasons']}")
    check("سليم: قياس فعلي LUFS/نسبة داخل المقترح",
          abs(r["measured"]["final"]["integrated_lufs"] + 16.0) <= 2.0
          and r["measured"]["dialogue_to_bed_ratio_db"] >= 12.0,
          str(r["measured"]))
    txt, js = r["report_paths"]
    check("سليم: تقرير txt+json بجانب الناتج بعتبات مقترحة معلنة",
          os.path.dirname(txt) == td and os.path.isfile(txt)
          and os.path.isfile(js)
          and "proposed_unconfirmed" in open(txt, encoding="utf-8").read()
          and read_json(js)["ok"] is True
          and r["thresholds_status"].startswith("proposed_unconfirmed")
          and "بانتظار تأكيد المستخدم" in
          r["threshold_sources"]["lufs_tolerance_db"], f"{txt} | {js}")

    # 2) منحرف: حوار يسار فقط محجوب بسبب صريح
    dlg_pan = os.path.join(td, "حوار-منحرف.wav")
    sine(dlg_pan, 220, 0.22, pan="left")
    final_pan = os.path.join(td, "ناتج-منحرف.wav"); mix(final_pan, dlg_pan, bed)
    r = q3.run_q3_export_gate(final_pan, dlg_pan, bed)
    print("Q3-INT-PAN:", json.dumps(
        {k: r[k] for k in ("ok", "blocked", "verdict", "reasons")},
        ensure_ascii=False))
    check("منحرف: محجوب بفحص تمركز فاشل وسبب مذكور",
          r["ok"] is False and r["blocked"] is True
          and r["verdict"] == "blocked" and r["sign_off_blocked"] is True
          and any(c["check"] == "dialogue_centering"
                  and c["status"] == "fail" for c in r["checks"])
          and any("dialogue_centering" in x for x in r["reasons"]),
          str(r["reasons"]))
    # منحرف علوًا: هدف مقترح بعيد عبر إعداد dict يحجب السليم نفسه
    r = q3.run_q3_export_gate(final, dlg, bed,
                              config={"target_integrated_lufs": -23.0})
    check("إعداد dict يغيّر الحكم ويُسجَّل مستخدمًا",
          r["blocked"] is True
          and r["config_used"]["target_integrated_lufs"] == -23.0,
          str(r["reasons"]))

    # 3) غياب حوار/سرير بلا تصريح: not_applicable معلن لا نجاح صامت
    r = q3.run_q3_export_gate(final)
    print("Q3-INT-NA:", json.dumps(
        {k: r[k] for k in ("ok", "blocked", "verdict", "fully_verified",
                           "sign_off_blocked", "not_applicable")},
        ensure_ascii=False))
    check("بلا مسارين: LUFS/ذروة مقاسة ونسبة/تمركز not_applicable معلن",
          r["measured"]["final"] is not None
          and {n["check"] for n in r["not_applicable"]}
          == {"dialogue_to_bed_ratio_db", "dialogue_centering"}
          and all(n["kind"] == "stem_not_provided"
                  for n in r["not_applicable"])
          and all(c["pass"] is None for c in r["checks"]
                  if c["status"] == "not_applicable"),
          str(r["not_applicable"]))
    check("بلا مسارين: لا نجاح صامت — حكم مميز واعتماد كامل محجوب",
          r["verdict"] == "pass_with_not_applicable"
          and r["fully_verified"] is False
          and r["sign_off_blocked"] is True
          and any(x.startswith("not_applicable[stem_not_provided]")
                  for x in r["reasons"])
          and "not_applicable" in open(r["report_paths"][0],
                                       encoding="utf-8").read(),
          f"ok={r['ok']} blocked={r['blocked']} reasons={r['reasons']}")
    r = q3.run_q3_export_gate(final, require_dialogue_bed=True)
    check("require_dialogue_bed: غياب المسارين حجب كامل صريح",
          r["ok"] is False and r["blocked"] is True
          and any("require_dialogue_bed" in x for x in r["reasons"]),
          str(r["reasons"]))
    # تصريح غياب سرير مشروع: N/A معلن لا يحجب الاعتماد
    r = q3.run_q3_export_gate(final, dlg, bed_absent=True)
    check("bed_absent مصرح: نسبة N/A declared_absent وتمركز مقاس",
          r["ok"] is True and r["fully_verified"] is True
          and r["sign_off_blocked"] is False
          and r["not_applicable"][0]["kind"] == "declared_absent"
          and r["measured"]["dialogue_centering"] is not None,
          f"{r['verdict']} {r['not_applicable']}")

    # 4) أخطاء تعود dict محجوبًا بأصلها، بلا رفع استثناء
    r = q3.run_q3_export_gate(os.path.join(td, "غير-موجود.mp4"))
    check("ناتج مفقود: blocked بأصل FileNotFoundError وتقرير مكتوب",
          r["ok"] is False and r["blocked"] is True
          and any("FileNotFoundError" in e and "غير-موجود" in e
                  for e in r["errors"])
          and len(r["report_paths"]) == 2
          and all(os.path.isfile(p) for p in r["report_paths"]),
          str(r["errors"]))
    r = q3.run_q3_export_gate(final, dlg, bed,
                              config={"مفتاح_مجهول": 1})
    check("إعداد مجهول: blocked صريح لا تجاهل صامت",
          r["blocked"] is True and r["config_used"] is None
          and any("مجهولة" in e for e in r["errors"]), str(r["errors"]))
    r = q3.run_q3_export_gate(final, dlg, bed,
                              config={"true_peak_ceiling_dbtp": 0.5})
    check("إعداد خارج النطاق الآمن: blocked بأصل ValueError",
          r["blocked"] is True
          and any("ValueError" in e for e in r["errors"]), str(r["errors"]))

print(f"Q3-INT: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
