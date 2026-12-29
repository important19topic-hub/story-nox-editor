#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تقرير علو Q3: عينات مولدة بـffmpeg وقياس فعلي وحالات حجب مقاسة."""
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
    """جيب ستيريو: center قناتان متساويتان، left قناة يسرى فقط."""
    if pan == "center":
        expr = f"{amp}*sin(2*PI*{freq}*t)|{amp}*sin(2*PI*{freq}*t)"
    else:
        expr = f"{amp}*sin(2*PI*{freq}*t)|0"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
                    "-i", f"aevalsrc={expr}:s=48000:d={dur}",
                    "-c:a", "pcm_s16le", path], check=True)


def mix(path, a, b):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", a, "-i", b,
                    "-filter_complex", "amix=inputs=2:normalize=0",
                    "-c:a", "pcm_s16le", path], check=True)


with tempfile.TemporaryDirectory() as td:
    # حالة سليمة: حوار مركزي أقوى من سرير بـ ~18dB، مكس قرب -16 LUFS
    dlg = os.path.join(td, "حوار.wav"); sine(dlg, 220, 0.16)
    bed = os.path.join(td, "سرير.wav"); sine(bed, 110, 0.02)
    final = os.path.join(td, "ناتج.wav"); mix(final, dlg, bed)
    rep = q3.evaluate_export(final, dlg, bed)
    print("Q3-OK measured:", json.dumps(rep["measured"], ensure_ascii=False))
    check("سليم: حكم pass", rep["verdict"] == "pass" and not rep["blocks_delivery"],
          rep["verdict"])
    check("سليم: LUFS داخل النطاق",
          abs(rep["measured"]["final"]["integrated_lufs"] - (-16.0)) <= 2.0,
          str(rep["measured"]["final"]))
    check("سليم: ذروة تحت السقف",
          rep["measured"]["final"]["true_peak_dbtp"] <= -1.5,
          str(rep["measured"]["final"]))
    check("سليم: نسبة حوار/سرير رقم مستقل >= 12",
          rep["measured"]["dialogue_to_bed_ratio_db"] >= 12.0,
          str(rep["measured"]["dialogue_to_bed_ratio_db"]))
    cent = rep["measured"]["dialogue_centering"]
    check("سليم: تمركز مقاس توازن≈0 وside صامت",
          abs(cent["balance_db"]) <= 1.5 and cent.get("side_silent") is True,
          str(cent))
    txt, js = rep["report_paths"]
    check("تقرير مرفق بجانب الناتج txt+json",
          os.path.isfile(txt) and os.path.isfile(js)
          and "نسبة حوار/سرير" in open(txt, encoding="utf-8").read()
          and read_json(js)["verdict"] == "pass",
          f"{txt} | {js}")

    # فشل 1: حوار منحرف يسارًا فقط
    dlg_pan = os.path.join(td, "حوار-منحرف.wav"); sine(dlg_pan, 220, 0.22, pan="left")
    final_pan = os.path.join(td, "ناتج-منحرف.wav"); mix(final_pan, dlg_pan, bed)
    rep = q3.evaluate_export(final_pan, dlg_pan, bed, write_report=False)
    print("Q3-PAN measured:", json.dumps(rep["measured"], ensure_ascii=False))
    c = [x for x in rep["checks"] if x["check"] == "dialogue_centering"][0]
    check("حوار منحرف: محجوب صراحة بفحص التمركز",
          rep["verdict"] == "blocked" and rep["blocks_delivery"] and not c["pass"],
          c["reason"] + " " + str(c["measured"]))

    # فشل 2: سرير طاغٍ (نسبة ~1dB)
    bed_loud = os.path.join(td, "سرير-طاغٍ.wav"); sine(bed_loud, 110, 0.14)
    final_bed = os.path.join(td, "ناتج-سرير.wav"); mix(final_bed, dlg, bed_loud)
    rep = q3.evaluate_export(final_bed, dlg, bed_loud, write_report=False)
    print("Q3-BED measured:", json.dumps(rep["measured"], ensure_ascii=False))
    c = [x for x in rep["checks"] if x["check"] == "dialogue_to_bed_ratio_db"][0]
    check("سرير طاغٍ: محجوب صراحة بنسبة مقاسة",
          rep["verdict"] == "blocked" and not c["pass"]
          and rep["measured"]["dialogue_to_bed_ratio_db"] < 12.0, c["reason"])

    # فشل 3: ذروة عالية (سعة قرب الكليب)
    dlg_hot = os.path.join(td, "حوار-حار.wav"); sine(dlg_hot, 220, 0.95)
    final_hot = os.path.join(td, "ناتج-حار.wav"); mix(final_hot, dlg_hot, bed)
    rep = q3.evaluate_export(final_hot, dlg_hot, bed, write_report=False)
    print("Q3-PEAK measured:", json.dumps(rep["measured"], ensure_ascii=False))
    c = [x for x in rep["checks"] if x["check"] == "true_peak"][0]
    check("ذروة عالية: محجوب صراحة بفحص الذروة",
          rep["verdict"] == "blocked" and not c["pass"]
          and rep["measured"]["final"]["true_peak_dbtp"] > -1.5, c["reason"])

    # غياب مسار سرير بلا إعلان = حجب؛ إعلان bed_absent = not_applicable معلن
    rep = q3.evaluate_export(final, dlg, None, write_report=False)
    check("سرير غائب بلا إعلان: محجوب", rep["verdict"] == "blocked",
          "; ".join(rep["errors"]))
    rep = q3.evaluate_export(final, dlg, None, bed_absent=True, write_report=False)
    c = [x for x in rep["checks"] if x["check"] == "dialogue_to_bed_ratio_db"][0]
    check("bed_absent معلن: نسبة not_applicable بلا اختراع",
          rep["verdict"] == "pass" and c["measured"] is None
          and "not_applicable" in c["reason"], c["reason"])

    # إعداد قابل للتجاوز: هدف أبعد يجعل السليم محجوبًا (ثوابت لا سحرية)
    rep = q3.evaluate_export(final, dlg, bed, write_report=False,
                             config=q3.Q3Config(target_integrated_lufs=-23.0))
    check("تجاوز الهدف بالإعداد يغيّر الحكم",
          rep["verdict"] == "blocked"
          and rep["config_used"]["target_integrated_lufs"] == -23.0,
          str(rep["measured"]["final"]))
    try:
        q3.Q3Config(true_peak_ceiling_dbtp=0.5).validate()
        check("إعداد خارج النطاق الآمن مرفوض", False)
    except ValueError as e:
        check("إعداد خارج النطاق الآمن مرفوض", True, str(e))

print(f"Q3: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
