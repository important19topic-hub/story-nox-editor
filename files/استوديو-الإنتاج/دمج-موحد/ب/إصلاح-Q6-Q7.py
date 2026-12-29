#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
إصلاح-Q6-Q7.py — وحدة ج (جولة إصلاح كل المشاكل): إصلاح منطق بوابتي Q6/Q7
دون تعديل الملفات الأصلية. تُدمج لاحقًا في دمج-موحد/ب/جودة-Q1-Q7.py
(مواضع الدمج الدقيقة في دمج.txt بجانب هذا الملف).

العيبان الموثقان (حالة-بناء-برنامج-المونتاج.txt، تحديث الدمج الختامي):
  Q6 يعاقب انعدام الزوم: في مهمة محرر نوكس (بلا زوم مقصود) كان
     median_rate=0.0 وjerk=2.305 ناجحين، لكن sign_consistency=0.5
     فشلت: 6 معدلات غير صفرية متفرقة من 66 زوجًا (ضجيج مقدّر عند
     القطع/حركة الراوي) قُسمت اتجاهاتها فبدت «زومًا متذبذبًا».
     وأيضًا فريم مسطح/قصير => pairs<3 وsign=0 => فشل بلا أي زوم.
  Q7 يخلط محتوى آخر 5% بالكابشن: bottom_margin_edge = حواف كل ما في
     95%..100% من الارتفاع (طاولة/جسد الراوي) بعتبة <=0.05؛ في مهمة
     المحرر 0.0711 فشلت رغم caption_score=9.49 وحضور كابشن 1.0 داخل
     منطقته (62%..90%). المحتوى المشهدي في الهامش ليس كابشنًا منزلقًا.

الإصلاح — مبدأ واحد: البوابة تحاكم القصد المعلن + الضرر الواثق،
لا غياب عنصر لم يُطلب ولا محتوى مشهد خارج منطقة الكابشن.

Q6 (gate_q6):
  expect_zoom=True   زوم مطلوب: يجب حضوره فعلًا — وسيط |معدل| في
                     0.4..10 %/ث، أو مقطع متصل >=3 أزواج بنفس الاتجاه
                     ووسيط معدله في النطاق (زوم خطاف قصير داخل طويل)،
                     مع اتساق اتجاه >=0.7 وjerk<=8 وأزواج>=3.
                     غيابه هنا فشل حقيقي مقصود ويُرصد.
  expect_zoom=False/None (الافتراضي، لم يُطلب/غير معلن):
                     الغياب لا يُعاقب أبدًا (وسيط صفر، أزواج قليلة،
                     إشارات ضجيج متفرقة). يُعاقب فقط زوم ضار واثق:
                     حضور واثق (حصة غير الصفري >=0.5 أو |وسيط|>=0.4)
                     مع |وسيط|>10 أو jerk>8 أو اتساق<0.7 بمعدل معتبر.
                     بهذا يبقى مقطع البرهان Q6-فاشل (قفزات مقياس:
                     وسيط 24، اتساق 0.6، jerk 45.4) فاشلًا حتى بلا طلب،
                     وينجح Q6-ناجح (دفع سلس وسيط 6) في الحالين.

Q7 (gate_q7): قياس من فريمات رمادية مباشرة، بفصل ثلاث مناطق:
  منطقة كابشن (عمودي 62%..90%، أفقي 72%..94%): الحضور والدرجة منها فقط.
  هامش سفلي 95%..100% (والهامش العلوي 0%..8%): حواف محتواه معلومة
  فقط (content_edge) لا تدخل الحكم. الحكم على «تسرّب كابشن» فقط:
    أ) نطاق كابشن معلن caption_band=(top,bottom) كسور من الارتفاع:
       إن امتد داخل الهامش السفلي (>0.95) فشل معلن؛ إن كان داخل
       الآمن فالهامش محتوى صرف ولا يُفحص بكسلًا أصلًا. هذا هو المسار
       الصحيح من البرنامج (المشروع يعرف موضع كابشنه).
    ب) بلا إعلان: كشف تسرّب نصي — بكسلات ضربات نص رفيعة ساطعة
       (>180 وبجانبها داكن <100 ضمن 3px يمينًا ويسارًا) داخل الهامش،
       تُحسب فشلًا فقط إن كانت متقطعة زمنيًا (تشغيل/إطفاء >=2 انتقال)
       أو الكابشن غائب من منطقته أصلًا (أي النص نزل للهامش). محتوى
       مشهدي ساطع واسع/ثابت في الهامش لا يُعاقب.
  درجة الكابشن تُحسب من منطقته فقط (حضور حواف + سطوع)، لا من درجة
  الروبريك التي تخصم على حواف الهامش (margins في قياس-روبريك).

كل بوابة ترجع نفس بنية الأصل: {id,name,pass,score,acceptance[],measured,proof}.
لا اعتماد إلا numpy (كما الأصل). الدوال نقية على مصفوفات/قواميس قياس
لتُختبر صناعيًا، ومحوّل gate_q6 يقبل قاموس estimate_zoom الأصلي كما هو.
"""
from __future__ import annotations

import math

import numpy as np

# عتبات معلنة (نفس أرقام الأصل حيث بقي المعنى)
ZOOM_MIN_PCT_S = 0.4      # أدنى معدل يُعد زومًا حاضرًا مقصودًا
ZOOM_MAX_PCT_S = 10.0     # فوقه دفع عنيف
ZOOM_SIGN_MIN = 0.7
ZOOM_JERK_MAX = 8.0
ZOOM_PAIRS_MIN = 3
ZOOM_CONFIDENT_SHARE = 0.5   # حصة أزواج غير صفرية تجعل الحضور واثقًا
ZOOM_RUN_MIN = 3             # أزواج متصلة بنفس الاتجاه = مقطع زوم قصير
NONZERO_EPS = 0.2            # نفس عتبة الأصل لعدّ المعدل غير صفري

CAPTION_ZONE_VERTICAL = (0.62, 0.90)
CAPTION_ZONE_HORIZONTAL = (0.72, 0.94)
BOTTOM_MARGIN = (0.95, 1.0)  # آخر 5%: واجهة منصة/محتوى، ليست كابشن
TOP_MARGIN = (0.0, 0.08)
EDGE_GRAD = 25.0
CAPTION_EDGE_MIN = 0.004     # نفس عتبة حضور الأصل
CAPTION_PRESENT_MIN = 0.5
CAPTION_SCORE_MIN = 6.0
TEXT_BRIGHT = 180            # ضربة نص ساطعة
TEXT_DARK = 100              # محيط داكن بجانب الضربة (حدّ/ظل)
TEXT_STROKE_REACH = 3        # px: داكن ضمن هذه المسافة يمينًا ويسارًا
SPILL_RATIO_MIN = 0.008      # حصة بكسلات ضربات نص في الهامش تُعد تسرّبًا
SPILL_TRANSITIONS_MIN = 2    # تشغيل/إطفاء: كابشن يأتي ويذهب، لا مشهد ثابت
SPILL_BRIGHT_MAX = 0.40      # فوقها سطوع واسع (محتوى) لا ضربات نص


def _gate(qid, name, checks, measured, proof=None):
    """نفس بنية _gate في جودة-Q1-Q7.py الأصلي حرفيًا."""
    acc = [{"metric": m, "value": v, "threshold": t, "pass": bool(p)}
           for m, v, t, p in checks]
    passed = sum(a["pass"] for a in acc)
    return {"id": qid, "name": name, "pass": passed == len(acc),
            "score": round(10 * passed / len(acc), 2) if acc else 0,
            "acceptance": acc, "measured": measured, "proof": proof or {}}


# ---------------------------------------------------------------- Q6 زوم
def _zoom_stats(zoom):
    rates = [float(r) for r in zoom.get("rates_pct_s", [])]
    nz = [r for r in rates if abs(r) > NONZERO_EPS]
    median = float(zoom.get("median_rate", np.median(rates) if rates else 0.0))
    sign = float(zoom.get("sign_consistency", 0.0))
    jerk = float(zoom.get("jerk", 0.0))
    share = len(nz) / len(rates) if rates else 0.0
    # أطول مقطع متصل بنفس الاتجاه (زوم خطاف قصير داخل فيديو طويل)
    best_run, run = [], []
    for r in rates:
        if abs(r) > NONZERO_EPS and (not run or (r > 0) == (run[0] > 0)):
            run.append(r)
        else:
            run = [r] if abs(r) > NONZERO_EPS else []
        if len(run) > len(best_run):
            best_run = list(run)
    run_median = float(np.median(best_run)) if best_run else 0.0
    run_jerk = float(np.std(np.diff(best_run))) if len(best_run) > 2 else 0.0
    present_sustained = ZOOM_MIN_PCT_S <= abs(median) <= ZOOM_MAX_PCT_S
    present_run = (len(best_run) >= ZOOM_RUN_MIN
                   and ZOOM_MIN_PCT_S <= abs(run_median) <= ZOOM_MAX_PCT_S)
    confident = share >= ZOOM_CONFIDENT_SHARE or abs(median) >= ZOOM_MIN_PCT_S
    harmful = confident and (abs(median) > ZOOM_MAX_PCT_S
                             or jerk > ZOOM_JERK_MAX
                             or (sign < ZOOM_SIGN_MIN
                                 and abs(median) >= ZOOM_MIN_PCT_S))
    return {"rates": rates, "pairs": len(rates), "nonzero": len(nz),
            "nonzero_share": round(share, 3), "median_rate": median,
            "sign_consistency": sign, "jerk": jerk,
            "best_run_len": len(best_run), "best_run_median": round(run_median, 3),
            "best_run_jerk": round(run_jerk, 3),
            "present": bool(present_sustained or present_run),
            "present_sustained": bool(present_sustained),
            "confident": bool(confident), "harmful": bool(harmful)}


def gate_q6(zoom, expect_zoom=None):
    """zoom: قاموس estimate_zoom الأصلي. expect_zoom: True مطلوب /
    False غير مطلوب / None غير معلن (=غير مطلوب، لا عقاب على الغياب)."""
    s = _zoom_stats(zoom)
    measured = {k: s[k] for k in ("pairs", "nonzero", "nonzero_share",
                                  "median_rate", "sign_consistency", "jerk",
                                  "best_run_len", "best_run_median",
                                  "best_run_jerk", "present", "confident")}
    measured["expect_zoom"] = expect_zoom
    measured["rates_pct_s"] = s["rates"]  # توافق: إعادة تغذية measured
    proof = {"rates_pct_s": s["rates"]}
    if expect_zoom:
        # مطلوب: الغياب فشل. النعومة على النطاق الذي حضر فيه الزوم:
        # مستدام => اتساق/jerk كليان؛ مقطع قصير فقط => jerk المقطع.
        if s["present_sustained"]:
            smooth = s["sign_consistency"] >= ZOOM_SIGN_MIN and s["jerk"] <= ZOOM_JERK_MAX
            smooth_val = f"sign={s['sign_consistency']},jerk={s['jerk']}"
        else:
            smooth = s["best_run_jerk"] <= ZOOM_JERK_MAX
            smooth_val = f"run_jerk={s['best_run_jerk']}"
        checks = [
            ("pairs_measured", s["pairs"], f">={ZOOM_PAIRS_MIN}",
             s["pairs"] >= ZOOM_PAIRS_MIN),
            ("zoom_present", s["median_rate"] if s["present_sustained"]
             else s["best_run_median"],
             f"|وسيط| أو |وسيط مقطع>={ZOOM_RUN_MIN}| في "
             f"{ZOOM_MIN_PCT_S}..{ZOOM_MAX_PCT_S} %/ث", s["present"]),
            ("zoom_smooth", smooth_val,
             f"sign>={ZOOM_SIGN_MIN} وjerk<={ZOOM_JERK_MAX}", smooth),
            ("zoom_not_harmful", s["harmful"], "false", not s["harmful"]),
        ]
    else:
        # غير مطلوب/غير معلن: بند واحد حاكم — لا زوم ضار واثق.
        # الغياب والضجيج المتفرق والأزواج القليلة معلومات لا عقاب.
        checks = [
            ("expect_zoom", bool(expect_zoom), "غير مطلوب: الغياب لا يُعاقب", True),
            ("harmful_zoom", s["harmful"],
             "false (ضار واثق فقط: حضور>=0.5 أو |وسيط|>=0.4 مع "
             "|وسيط|>10 أو jerk>8 أو تذبذب بمعدل معتبر)",
             not s["harmful"]),
        ]
    return _gate("Q6", "زوم", checks, measured, proof)


# ---------------------------------------------------------------- Q7 كابشن
def _edge_density(g):
    if g.size == 0 or min(g.shape) < 2:
        return 0.0
    gx = np.abs(np.diff(g.astype(np.float32), axis=1)) > EDGE_GRAD
    gy = np.abs(np.diff(g.astype(np.float32), axis=0)) > EDGE_GRAD
    return float(max(gx.mean(), gy.mean()))


def _thin_text_ratio(band):
    """حصة بكسلات ضربات نص رفيعة ساطعة: >180 وداكن <100 ضمن 3px
    يمينًا ويسارًا. منطقة بيضاء واسعة (طاولة/إضاءة) داخلها ليس رفيعًا."""
    if band.size == 0:
        return 0.0
    bright = band > TEXT_BRIGHT
    dark = band < TEXT_DARK
    if not bright.any():
        return 0.0
    h, w = band.shape
    dark_left = np.zeros_like(dark)
    dark_right = np.zeros_like(dark)
    for d in range(1, TEXT_STROKE_REACH + 1):
        dark_left[:, d:] |= dark[:, :-d]
        dark_right[:, :-d] |= dark[:, d:]
    return float((bright & dark_left & dark_right).mean())


def _band(x, lo, hi, peak_lo, peak_hi):
    """نفس دالة الروبريك الأصلي لدرجة الحضور."""
    if peak_lo <= x <= peak_hi:
        return 10.0
    if x < peak_lo:
        return 0.0 if x <= lo else 10.0 * (x - lo) / (peak_lo - lo)
    return 0.0 if x >= hi else 10.0 * (hi - x) / (hi - peak_hi)


def caption_metrics(gray_frames, vertical=True):
    """قياسات مفصولة المناطق لكل فريم. gray_frames: مصفوفة N×H×W."""
    frames = np.asarray(gray_frames)
    if frames.ndim != 3 or len(frames) == 0:
        raise ValueError("لا فريمات رمادية للقياس")
    h = frames.shape[1]
    za, zb = (CAPTION_ZONE_VERTICAL if vertical else CAPTION_ZONE_HORIZONTAL)
    zone = frames[:, int(h * za):int(h * zb)]
    bottom = frames[:, int(h * BOTTOM_MARGIN[0]):]
    top = frames[:, :max(2, int(h * TOP_MARGIN[1]))]
    per = {"caption_edge": [], "caption_bright": [],
           "bottom_content_edge": [], "bottom_text_ratio": [], "bottom_bright": [],
           "top_content_edge": [], "top_text_ratio": []}
    for i in range(len(frames)):
        per["caption_edge"].append(_edge_density(zone[i]))
        per["caption_bright"].append(float((zone[i] > TEXT_BRIGHT).mean()))
        per["bottom_content_edge"].append(_edge_density(bottom[i]))
        per["bottom_text_ratio"].append(_thin_text_ratio(bottom[i]))
        per["bottom_bright"].append(float((bottom[i] > TEXT_BRIGHT).mean()))
        per["top_content_edge"].append(_edge_density(top[i]))
        per["top_text_ratio"].append(_thin_text_ratio(top[i]))
    med = lambda k: round(float(np.median(per[k])), 4)
    present = float(np.mean([e > CAPTION_EDGE_MIN
                             for e in per["caption_edge"]]))
    # درجة من منطقة الكابشن فقط (لا خصم هوامش محتوى)
    score = round(max(0.0, min(10.0,
                  0.7 * _band(med("caption_edge"), 0.0, 0.35, 0.008, 0.12)
                  + 0.3 * _band(med("caption_bright"), 0.0, 0.6, 0.002, 0.25))), 2)
    spill_flags = [r > SPILL_RATIO_MIN for r in per["bottom_text_ratio"]]
    transitions = sum(1 for a, b in zip(spill_flags, spill_flags[1:]) if a != b)
    top_flags = [r > SPILL_RATIO_MIN for r in per["top_text_ratio"]]
    top_transitions = sum(1 for a, b in zip(top_flags, top_flags[1:]) if a != b)
    return {"frames": len(frames), "caption_score": score,
            "caption_present_ratio": round(present, 3),
            "median_caption_edge": med("caption_edge"),
            "median_caption_bright": med("caption_bright"),
            # معلومة محتوى فقط — لا تدخل الحكم بعد الإصلاح:
            "bottom_content_edge": med("bottom_content_edge"),
            "top_content_edge": med("top_content_edge"),
            "bottom_text_ratio_median": med("bottom_text_ratio"),
            "bottom_text_ratio_max": round(max(per["bottom_text_ratio"]), 4),
            "bottom_bright_median": med("bottom_bright"),
            # سطوع فريمات التسرّب المزعومة نفسها: نص ~0.14، محتوى واسع >0.4
            "bottom_bright_spill_median": round(float(np.median(
                [b for b, r in zip(per["bottom_bright"],
                                   per["bottom_text_ratio"])
                 if r > SPILL_RATIO_MIN])), 4)
            if any(r > SPILL_RATIO_MIN for r in per["bottom_text_ratio"])
            else 0.0,
            "bottom_spill_frame_ratio": round(float(np.mean(spill_flags)), 3),
            "bottom_spill_transitions": transitions,
            "top_text_ratio_median": med("top_text_ratio"),
            "top_spill_transitions": top_transitions}


def gate_q7(gray_frames, vertical=True, expect_caption=True, caption_band=None):
    """caption_band: (top,bottom) كسور ارتفاع معلنة من المشروع أو None.
    بلا إعلان يُستخدم كشف التسرّب النصي المتقطع؛ محتوى الهامش لا يُعاقب."""
    if not expect_caption:
        return _gate("Q7", "كابشن آمن",
                     [("expect_caption", False, "مستبعد", True)],
                     {"expect_caption": False})
    m = caption_metrics(gray_frames, vertical=vertical)
    zone_end = (CAPTION_ZONE_VERTICAL if vertical
                else CAPTION_ZONE_HORIZONTAL)[1]
    if caption_band is not None:
        top_f, bot_f = float(caption_band[0]), float(caption_band[1])
        declared_ok = 0.0 <= top_f < bot_f <= BOTTOM_MARGIN[0]
        spill_check = ("declared_caption_band", [top_f, bot_f],
                       f"داخل الآمن وبأسفل <= {BOTTOM_MARGIN[0]} "
                       f"(منطقة الكابشن تنتهي {zone_end})", declared_ok)
        m["spill_method"] = "declared_band"
    else:
        # تسرّب = ضربات نص في الهامش متقطعة زمنيًا، أو كابشن غائب من
        # منطقته والنص في الهامش (نزل كله). الثابت الواسع محتوى مشهد.
        spill = (m["bottom_text_ratio_median"] > SPILL_RATIO_MIN
                 and m["bottom_bright_spill_median"] <= SPILL_BRIGHT_MAX
                 and (m["bottom_spill_transitions"] >= SPILL_TRANSITIONS_MIN
                      or m["caption_present_ratio"] < CAPTION_PRESENT_MIN))
        top_spill = (m["top_text_ratio_median"] > SPILL_RATIO_MIN
                     and m["top_spill_transitions"] >= SPILL_TRANSITIONS_MIN)
        spill_check = ("caption_spill_bottom_margin",
                       m["bottom_text_ratio_median"],
                       f"لا تسرّب نصي متقطع (>{SPILL_RATIO_MIN} مع "
                       f">={SPILL_TRANSITIONS_MIN} انتقال أو غياب من المنطقة)؛ "
                       "حواف محتوى الهامش معلومة فقط",
                       not (spill or top_spill))
        m["spill_method"] = "thin_text_intermittent"
    checks = [
        ("caption_score", m["caption_score"], f">={CAPTION_SCORE_MIN}",
         m["caption_score"] >= CAPTION_SCORE_MIN),
        ("caption_present_ratio", m["caption_present_ratio"],
         f">={CAPTION_PRESENT_MIN}",
         m["caption_present_ratio"] >= CAPTION_PRESENT_MIN),
        spill_check,
    ]
    return _gate("Q7", "كابشن آمن", checks, m,
                 {"bottom_content_edge_info_only": m["bottom_content_edge"],
                  "top_content_edge_info_only": m["top_content_edge"]})
