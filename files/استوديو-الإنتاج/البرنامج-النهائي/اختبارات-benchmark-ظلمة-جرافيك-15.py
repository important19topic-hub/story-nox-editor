#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات benchmark بند 15 «ظلمة + جرافيك معًا» على مشاهد مولّدة موسومة.

تتحقق أن العتبات معلنة قبل التشغيل ومصادرها ثابتة (WCAG وعتبة
الظلمة القائمة 0.18)، وأن القياس يفرّق المقروء من غيره والحجب
ورفع الإضاءة والباندينج على حالات معلومة البناء، وأن كل اقتراح
applied=False بلا فرض افتراضي ولا نشر.
التشغيل: python3 اختبارات-benchmark-ظلمة-جرافيك-15.py"""
import importlib.util
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


bench = load("dark_graphics_benchmark_15", "benchmark-ظلمة-جرافيك-15.py")

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


# ------------------------------------------------ عتبات معلنة قبل التشغيل
check("تباين WCAG معلن: عادي 4.5 وكبير 3.0",
      bench.CONTRAST_NORMAL_MIN == 4.5 and bench.CONTRAST_LARGE_MIN == 3.0)
gates_src = open(os.path.join(HERE, "بوابات-تصدير-08-14-15.py"),
                 encoding="utf-8").read()
m = re.search(r"DARK_LUMA_THRESHOLD\s*=\s*([0-9.]+)", gates_src)
check("عتبة الظلمة نفس قيمة البوابة القائمة لا عتبة جديدة",
      m is not None and float(m.group(1)) == bench.DARK_LUMA_THRESHOLD == 0.18,
      m.group(0) if m else "غير موجودة")
check("THRESHOLDS معلنة قبل التشغيل وapplied=False",
      bench.THRESHOLDS["declared_before_run"] is True
      and bench.THRESHOLDS["applied"] is False)

res = bench.run_benchmark()
print("SCORES:", json.dumps(res["scores"], ensure_ascii=False))
by_name = {r["case"]: r for r in res["cases"]}

check("15 حالة موسومة", len(res["cases"]) == 15, str(len(res["cases"])))
check("benchmark كله ok بلا fp/fn في أي بعد", res["ok"] is True
      and all(s["fp"] == 0 and s["fn"] == 0
              for s in res["scores"].values()))
check("حساب look-pass: judged=13 tp=6 tn=7 مستبعد=2",
      res["scores"]["look_pass_candidate"] ==
      {"judged": 13, "excluded_grey_or_na": 2, "tp": 6, "fp": 0,
       "fn": 0, "tn": 7}, str(res["scores"]["look_pass_candidate"]))
check("منطقة رمادية واحدة مستبعدة من حكم المقروئية",
      res["scores"]["readable_normal"]["excluded_grey_or_na"] == 1)
grey = by_name["تباين-منطقة-رمادية"]["measured"]
check("تباين المنطقة الرمادية قرب عتبة 4.5 فعلًا",
      abs(grey["contrast_worst"] - 4.5) <= bench.CONTRAST_GREY_MARGIN,
      str(grey["contrast_worst"]))

# ------------------------------------------------ مقروئية
check("أبيض على سواد شبه تام: تباين أسوأ > 19",
      by_name["سواد-شبه-تام-بلا-تعتيم"]["measured"]["contrast_worst"] > 19)
check("رمادي داكن على داكن: تباين < 1.5 وغير مقروء",
      by_name["نص-رمادي-داكن-على-داكن"]["measured"]["contrast_worst"] < 1.5
      and not by_name["نص-رمادي-داكن-على-داكن"]["measured"]
      ["readable_normal"])
patch_off = by_name["رقعة-ساطعة-خلف-الكابشن-بلا-تعتيم"]["measured"]
patch_on = by_name["رقعة-ساطعة-مع-تعتيم-قوي"]["measured"]
check("رقعة ساطعة: بلا تعتيم غير مقروء ومع تعتيم مقروء (زوج إصلاح)",
      patch_off["contrast_worst"] < 3.0 and not patch_off["readable_normal"]
      and patch_on["contrast_worst"] > 9.0 and patch_on["readable_normal"],
      f"{patch_off['contrast_worst']} -> {patch_on['contrast_worst']}")
red = by_name["نص-أحمر-متوهج-على-داكن"]["measured"]
check("أحمر متوهج: يفشل العادي 4.5 وينجح الكبير 3.0",
      not red["readable_normal"] and red["readable_large"]
      and 3.0 < red["contrast_worst"] < 4.5, str(red["contrast_worst"]))

# ------------------------------------------------ حجب ورفع إضاءة
check("تعتيم ضخم يحجب 60% من الإطار فيفشل الحجب وحده",
      by_name["تعتيم-ضخم-يحجب-الإطار"]["measured"]["occlusion_frame"] == 0.6
      and not by_name["تعتيم-ضخم-يحجب-الإطار"]["measured"]["occlusion_ok"]
      and by_name["تعتيم-ضخم-يحجب-الإطار"]["measured"]["readable_normal"])
subj_on = by_name["كابشن-فوق-الموضوع"]["measured"]
subj_off = by_name["كابشن-بعيد-عن-الموضوع"]["measured"]
check("كابشن فوق الموضوع يحجب >80% منه وبعيدًا عنه 0% (زوج موضع)",
      subj_on["occlusion_subject"] > 0.8 and not subj_on["occlusion_ok"]
      and subj_off["occlusion_subject"] == 0.0 and subj_off["occlusion_ok"],
      f"{subj_on['occlusion_subject']} / {subj_off['occlusion_subject']}")
lift = by_name["تعتيم-فاتح-يرفع-الظلمة"]["measured"]
check("تعتيم فاتح: مقروء لكنه يرفع الشريط والإطار فوق العتبتين",
      lift["readable_normal"] and not lift["lift_ok"]
      and lift["band_lift"] > bench.BAND_LIFT_MAX
      and lift["frame_lift"] > bench.FRAME_LIFT_MAX,
      f"{lift['band_lift']} / {lift['frame_lift']}")

# ------------------------------------------------ banding وظلمة
verdicts = [r["measured"]["banding_verdict"] for r in res["cases"]]
check("توزيع banding مكشوف: banding=1 clean=7 not_applicable=7",
      verdicts.count("banding") == 1 and verdicts.count("clean") == 7
      and verdicts.count("not_applicable") == 7, str(verdicts))
check("مكمم banding ومذبذب dither نظيف (محلل Q1 نفسه)",
      by_name["تدرج-مكمم-باندينج"]["measured"]["banding_verdict"]
      == "banding"
      and by_name["تدرج-مكمم-مذبذب-dither"]["measured"]["banding_verdict"]
      == "clean")
check("13 مشهدًا مظلمًا و2 غير مظلمين بعتبة 0.18",
      sum(r["measured"]["dark"] for r in res["cases"]) == 13)

# ------------------------------------------------ لا فرض ولا نشر
def all_applied_false(obj):
    if isinstance(obj, dict):
        return obj.get("applied", False) is False and all(
            all_applied_false(v) for v in obj.values())
    if isinstance(obj, list):
        return all(all_applied_false(v) for v in obj)
    return True


check("applied=False في كل عقدة من النتيجة", all_applied_false(res))
check("publish=False واقتراحات الإصلاح غير مطبقة",
      res["publish"] is False and res["proposed_fixes_applied"] is False
      and all(f["applied"] is False for r in res["cases"]
              for f in r["proposed_fixes"]))
check("كل حالة فاشلة لها اقتراح إصلاح ببعدها الفاشل",
      all(r["proposed_fixes"] for r in res["cases"]
          if r["expected"]["look_pass_candidate"] is False))
check("حتمية: تشغيلان متطابقان حرفيًا",
      json.dumps(bench.run_benchmark(), ensure_ascii=False, sort_keys=True)
      == json.dumps(res, ensure_ascii=False, sort_keys=True))

# ------------------------------------------------ مداخل فاسدة صريحة
band = bench._BAND
scene, _ = bench._scene("flat_near_black", np.random.default_rng(1), band)
comp, text_mask, overlay = bench._composite(scene, band, (255, 255, 255))
for name, fn in [
        ("شكل مختلف يُرفض", lambda: bench.measure(
            scene, comp[:10], text_mask, overlay, band)),
        ("NaN يُرفض", lambda: bench.measure(
            scene, np.full_like(comp, np.nan), text_mask, overlay, band)),
        ("قناع نص فارغ يُرفض", lambda: bench.measure(
            scene, comp, np.zeros_like(text_mask), overlay, band)),
        ("شريط خارج الفريم يُرفض", lambda: bench.measure(
            scene, comp, text_mask, overlay, (0, 0, 9999, 10))),
        ("ألفا خارج 0..1 تُرفض", lambda: bench._composite(
            scene, band, (255, 255, 255), (0, 0, 0), 1.5)),
        ("مشهد مجهول يُرفض", lambda: bench._scene(
            "مجهول", np.random.default_rng(1), band))]:
    try:
        fn()
        check(name, False, "لم يُرفع خطأ")
    except ValueError:
        check(name, True)

check("handle_request benchmark يعيد 200",
      bench.handle_request({"action": "benchmark"})["status"] == 200)
check("handle_request يرفض publish وaction مجهولة وحمولة غير كائن",
      bench.handle_request({"action": "benchmark", "publish": True})
      ["status"] == 400
      and bench.handle_request({"action": "apply"})["status"] == 400
      and bench.handle_request("x")["status"] == 400)

print(f"\n{passed}/{passed + failed} ناجح")
sys.exit(1 if failed else 0)
