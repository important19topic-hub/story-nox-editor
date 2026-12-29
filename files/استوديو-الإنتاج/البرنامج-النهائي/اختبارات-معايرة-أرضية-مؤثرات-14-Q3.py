#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات معايرة أرضية مؤثرات 14 وفجوة Q3 على خلطات مولّدة معلومة.

تتحقق أن المعايرة مقترح applied=False بلا تغيير أي افتراضي، وأن
تعارض الأرضية -38 مع الفجوة القصوى 18 مقاس حرفيًا، وأن الأرضية
الفعالة المقترحة (-34 عند حوار -16) تزيل الاقتراحات غير الموجبة،
وأن وكيل الحجب النطاقي يفرّق نوع المؤثر وسياقه عند LUFS نفسه،
وأن stems/Q3 بأدواتهما القائمة يعطيان الأرقام المسجلة.
التشغيل: python3 اختبارات-معايرة-أرضية-مؤثرات-14-Q3.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


calib = load("sfx_floor_calibration", "معايرة-أرضية-مؤثرات-14-Q3.py")
gates = calib.gates

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


# ------------------------------------------------ منطق exact بلا صوت
grid = calib.suggestion_grid()
print("GRID:", json.dumps({
    "nonpositive": grid["current_too_quiet_with_nonpositive_gain"],
    "floor_but_gap_count":
        len(grid["current_reaches_floor_but_gap_still_above_max"]),
    "proposed_floor": grid["proposed_floor_by_dialogue_lufs"],
}, ensure_ascii=False))
check("الأرضية الحالية -38 لم تتغير في بوابات التصدير",
      gates.SFX_AUDIBLE_FLOOR_LUFS == -38.0)
check("تعارض حالي: حوار -16 ومؤثر -36 اقتراحه -2 رغم too_quiet",
      {"dialogue_lufs": -16.0, "sfx_lufs": -36.0, "gap_db": 20.0,
       "suggested_gain_db": -2.0}
      in grid["current_too_quiet_with_nonpositive_gain"],
      str(grid["current_too_quiet_with_nonpositive_gain"]))
check("تعارض حالي: بلوغ -38 يبقي فجوة فوق 18 في حالات الشبكة",
      len(grid["current_reaches_floor_but_gap_still_above_max"]) >= 10,
      str(grid["current_reaches_floor_but_gap_still_above_max"]))
check("مقترح: أرضية فعالة -34 عند -16 و-38 عند -20/-24 و-32 عند -14",
      grid["proposed_floor_by_dialogue_lufs"] == {
          "-24.0": -38.0, "-20.0": -38.0, "-16.0": -34.0,
          "-14.0": -32.0},
      str(grid["proposed_floor_by_dialogue_lufs"]))
check("مقترح: لا too_quiet بكسب غير موجب في الشبكة كلها",
      grid["proposed_too_quiet_with_nonpositive_gain_count"] == 0)
prop = calib.proposed_suggestion(-16.0, -38.0)
check("مقترح: مؤثر -38 تحت حوار -16 رفع +4 نحو -34 وغير مطبق",
      prop["status"] == "too_quiet"
      and prop["suggested_gain_db"] == 4.0
      and prop["resulting_lufs_if_applied"] == -34.0
      and prop["resulting_gap_db_if_applied"] == 18.0
      and prop["applied"] is False and prop["pending_review"] is True,
      str(prop))
prop_far = calib.proposed_suggestion(-16.0, -46.0)
check("مقترح: حد رفع +6 ونقص معلن لا بلوغ كاذب للأرضية",
      prop_far["suggested_gain_db"] == 6.0
      and prop_far["reaches_proposed_floor"] is False
      and prop_far["shortfall_db"] == 6.0, str(prop_far))

# ------------------------------------------------ خلطات مولّدة مقاسة
with tempfile.TemporaryDirectory(prefix="calib-test-") as td:
    result = calib.run_calibration(out_dir=td, quick=True)
    print("CALIB-FINDINGS:", json.dumps(result["findings"],
                                        ensure_ascii=False))
    rows = {(r["kind"], r["context"], r["target_sfx_lufs"]): r
            for r in result["mix_rows"]}
    for key in (("noise", "overlap", -38.0), ("noise", "overlap", -34.0),
                ("thump", "overlap", -38.0), ("tick", "overlap", -38.0),
                ("noise", "pause", -38.0)):
        r = rows[key]
        print("MIX:", json.dumps({
            "kind": r["kind"], "context": r["context"],
            "target": r["target_sfx_lufs"],
            "measured": r["measured_sfx_lufs"], "gap": r["gap_db"],
            "band_snr": r["masking_proxy"]["band_snr_db_median"],
            "increment":
                r["masking_proxy"]["band_energy_increment_db_median"],
            "current": r["current_suggestion"]["status"],
            "current_gain":
                r["current_suggestion"]["suggested_gain_db"],
            "proposed_gain":
                r["proposed_suggestion"]["suggested_gain_db"],
        }, ensure_ascii=False))
    check("معايرة applied=False وعتباتها مقترحة غير مؤكدة",
          result["applied"] is False
          and result["proposal"]["applied"] is False
          and result["thresholds_status"]
          == "proposed_unconfirmed_awaiting_user_confirmation")
    check("حوار مولّد مقاس قرب -16 ومؤثرات قرب أهدافها المعلنة",
          abs(result["signals"]["dialogue_measured"]["lufs"] + 16.0)
          <= 0.15
          and all(abs(r["measured_sfx_lufs"] - r["target_sfx_lufs"])
                  <= 0.15 for r in result["mix_rows"]),
          str(result["signals"]["dialogue_measured"]))
    check("كل اقتراحات الخلطات applied=False حاليًا ومقترحًا",
          all(r["applied"] is False
              and r["current_suggestion"]["applied"] is False
              and r["proposed_suggestion"]["applied"] is False
              for r in result["mix_rows"]))
    inc = lambda kind, ctx, lvl: rows[(kind, ctx, lvl)][
        "masking_proxy"]["band_energy_increment_db_median"]
    check("عند -38 فوق الحوار: thump/noise زيادة نطاق <0.5dB وtick >3dB",
          inc("thump", "overlap", -38.0) < 0.5
          and inc("noise", "overlap", -38.0) < 0.5
          and inc("tick", "overlap", -38.0) > 3.0,
          f"thump={inc('thump', 'overlap', -38.0)} "
          f"noise={inc('noise', 'overlap', -38.0)} "
          f"tick={inc('tick', 'overlap', -38.0)}")
    check("عند -34 المقترحة فوق الحوار: noise ما يزال <0.5dB زيادة نطاق",
          inc("noise", "overlap", -34.0) < 0.5
          and inc("noise", "overlap", -34.0)
          > inc("noise", "overlap", -38.0),
          f"-38={inc('noise', 'overlap', -38.0)} "
          f"-34={inc('noise', 'overlap', -34.0)}")
    check("في وقفة الراوي: noise عند -38 فوق نغمة الغرفة بأكثر من 10dB نطاقيًا",
          rows[("noise", "pause", -38.0)]["masking_proxy"][
              "band_snr_db_median"] > 10.0,
          str(rows[("noise", "pause", -38.0)]["masking_proxy"]))
    check("وكيل الحجب رتيب مع مستوى المؤثر لكل نوع فوق الحوار",
          all(rows[(kind, "overlap", -42.0)]["masking_proxy"][
                  "band_snr_db_median"]
              < rows[(kind, "overlap", -38.0)]["masking_proxy"][
                  "band_snr_db_median"]
              < rows[(kind, "overlap", -34.0)]["masking_proxy"][
                  "band_snr_db_median"]
              < rows[(kind, "overlap", -30.0)]["masking_proxy"][
                  "band_snr_db_median"]
              for kind in ("thump", "noise", "tick")))

    print("STEMS:", json.dumps(result["stem_rows"],
                                ensure_ascii=False, default=str))
    s6, s30 = result["stem_rows"]
    check("stems: LUFS مؤثر 0.4ث لا يتخفف من 6ث إلى 30ث (بوابات loudnorm)",
          abs(s6["stem_sfx_lufs"] - s30["stem_sfx_lufs"]) <= 0.5
          and abs(s6["stem_sfx_lufs"] - s6["per_clip_sfx_lufs"]) <= 2.5,
          f"clip={s6['per_clip_sfx_lufs']} stem6={s6['stem_sfx_lufs']} "
          f"stem30={s30['stem_sfx_lufs']}")
    check("stems: اقتراح stem الحالي سالب الكسب رغم too_quiet وغير مطبق",
          s6["stem_suggestion"]["status"] == "too_quiet"
          and s6["stem_suggestion"]["suggested_gain_db"] < 0
          and s6["stem_suggestion"]["applied"] is False,
          str(s6["stem_suggestion"]))

    print("Q3-BED:", json.dumps(
        [{k: r[k] for k in ("target_gap_db", "ratio_db", "q3_verdict",
                            "q3_ratio_check_pass",
                            "final_minus_dialogue_db")}
         for r in result["q3_bed_gap_rows"]], ensure_ascii=False))
    q3_by_gap = {r["target_gap_db"]: r for r in result["q3_bed_gap_rows"]}
    check("Q3: فحص النسبة يقلب عند 12 (9 محجوب و12 ناجح)",
          q3_by_gap[9.0]["q3_ratio_check_pass"] is False
          and q3_by_gap[9.0]["q3_verdict"] == "blocked"
          and q3_by_gap[12.0]["q3_ratio_check_pass"] is True
          and q3_by_gap[12.0]["q3_verdict"] == "pass",
          str(q3_by_gap))
    check("Q3 وحده لا أرضية سماع: فجوة 30 تجتازه و14 يحكمها too_quiet",
          q3_by_gap[30.0]["q3_verdict"] == "pass"
          and q3_by_gap[30.0]["gate14_suggestion_for_same_bed"][
              "status"] == "too_quiet",
          str(q3_by_gap[30.0]))
    center = {r["target_balance_db"]: r["measured"]
              for r in result["q3_centering_rows"]}
    print("Q3-CENTER:", json.dumps(center, ensure_ascii=False))
    check("تمركز Q3: توازن 1.5 يعطي side/mid أشد من -12 و4.46 يعطي -12",
          abs(center[1.5]["balance_db"] - 1.5) <= 0.05
          and center[1.5]["side_to_mid_db"] < -18.0
          and abs(center[4.46]["side_to_mid_db"] + 12.0) <= 0.2,
          str(center))

    txt_path, json_path = result["report_paths"]
    saved = read_json(json_path)
    check("تقرير معايرة مكتوب txt+json والمحفوظ applied=False",
          os.path.isfile(txt_path) and os.path.isfile(json_path)
          and saved["applied"] is False
          and saved["proposal"][
              "effective_floor_at_dialogue_minus16_lufs"] == -34.0
          and "applied=False" in open(txt_path, encoding="utf-8").read())

print(f"\nالنتيجة: {passed}/{passed + failed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
