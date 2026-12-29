#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة دمج جودة Q7 — benchmark على نفس الكليب + تقرير تعارضات Q1–Q6
=====================================================================
المصدر: مكتبة البرومبتات Prompt Q7 + تدقيق Q و01–16 (بند Q7 جزئي):
«لا changelog مؤرخ واحد بأرقام قبل/بعد لكل تغيير جودة، ومقارنة
benchmark ضد نسخة سابقة على نفس الكليب ليست خطوة مفروضة، وتكامل
Q1–Q6 معًا في تصدير واحد بتقرير تعارضات لم يُوثق كبند مستقل.»
(سجل 02 غطّى سلسلة changelog؛ هذه الوحدة تفرض حزمة الدمج كاملة.)

القاعدة حرفيًا من المكتبة: كل تغيير جودة مدمج له اختباره الخاص
ناجحًا + regression كامل ناجح + changelog مؤرخ بأرقام قبل/بعد +
برهان مرفق + benchmark ضد النسخة السابقة على *نفس* الكليب (لا هدف
مجرد) + تقرير تعارضات تكامل Q1–Q6. أي نقص = حجب صريح بقائمة
blockers، لا «تم» صامت. الوحدة لا تدمج ولا تنشر ولا تعتمد ذاتيًا:
merge_allowed حكم بوابة فقط، وapplied/publish=False دائمًا.

حد صادق: المقاييس والخطة معلنة من المستدعي (لا إعادة قياس فيديو
هنا)؛ البوابة تتحقق من اكتمال الحزمة واتساقها وتراجع الأرقام،
وصدق القياس نفسه مسؤولية وحدات Q1–Q6 واختباراتها. برهان يشير
لملف داخل المشروع تُتحقق بصمته فعليًا؛ مرجع خارجي وtolerance
معلن كبيران يبقيان على مسؤولية المستدعي/المنسق.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

FORBIDDEN_KEYS = ("publish", "نشر", "delete", "حذف", "paid", "مدفوع",
                  "auto_apply", "auto_delete", "self_approve", "اعتماد_ذاتي",
                  "command", "shell")
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ].*)?$")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(float(v))


def benchmark_compare(before, after):
    """مقارنة قبل/بعد على نفس الكليب حصرًا.

    before/after: {clip_id أو clip_sha256, metrics:{اسم:{value,
    direction:'higher'|'lower', tolerance?}}}. اختلاف الكليب أو مقياس
    مفقود/بلا اتجاه = محجوب معلن، وتراجع فوق التسامح = regression.
    """
    blockers, rows = [], []
    if not isinstance(before, dict) or not isinstance(after, dict):
        return {"ok": False, "blockers": ["benchmark: before/after كائنان مطلوبان"],
                "rows": []}
    # هوية قابلة للمقارنة: sha مع sha أو id مع id؛ خلطهما كان يمر
    # بمجرد تساوي النص، وsha مشوّه الشكل لا يثبت هوية أصلًا.
    bid = aid = None
    for side, obj in (("before", before), ("after", after)):
        sha = obj.get("clip_sha256")
        if sha is not None and not SHA256_RE.match(str(sha)):
            blockers.append(f"benchmark[{side}]: clip_sha256 بصمة 64 hex مطلوبة")
    if before.get("clip_sha256") and after.get("clip_sha256"):
        bid, aid = before["clip_sha256"], after["clip_sha256"]
    elif before.get("clip_id") and after.get("clip_id"):
        bid, aid = before["clip_id"], after["clip_id"]
    if not bid or not aid:
        blockers.append("benchmark: هوية كليب قابلة للمقارنة مطلوبة "
                        "(clip_sha256 في الطرفين أو clip_id في الطرفين)")
    elif str(bid) != str(aid):
        blockers.append(f"benchmark: كليبان مختلفان ({bid} ≠ {aid}) — المقارنة على نفس الكليب فقط")
    bm, am = before.get("metrics"), after.get("metrics")
    if not isinstance(bm, dict) or not bm or not isinstance(am, dict) or not am:
        blockers.append("benchmark: metrics غير فارغة مطلوبة في الطرفين")
        bm, am = bm or {}, am or {}
    for name in sorted(set(bm) | set(am)):
        b, a = bm.get(name), am.get(name)
        if not isinstance(b, dict) or not isinstance(a, dict) \
                or not _num(b.get("value")) or not _num(a.get("value")):
            blockers.append(f"benchmark[{name}]: قيمة رقمية مطلوبة قبل وبعد")
            continue
        if b.get("direction") and a.get("direction") \
                and b["direction"] != a["direction"]:
            blockers.append(f"benchmark[{name}]: direction متعارض قبل/بعد "
                            f"({b['direction']} ≠ {a['direction']})")
            continue
        direction = a.get("direction") or b.get("direction")
        if direction not in ("higher", "lower"):
            blockers.append(f"benchmark[{name}]: direction higher/lower إلزامي")
            continue
        if "tolerance" in a and "tolerance" in b \
                and a["tolerance"] != b["tolerance"]:
            blockers.append(f"benchmark[{name}]: tolerance متعارض قبل/بعد "
                            f"({b['tolerance']} ≠ {a['tolerance']})")
            continue
        tol = a.get("tolerance", b.get("tolerance", 0.0))
        if not _num(tol) or float(tol) < 0:
            blockers.append(f"benchmark[{name}]: tolerance رقم ≥0")
            continue
        delta = float(a["value"]) - float(b["value"])
        worse = -delta if direction == "higher" else delta
        verdict = ("regression" if worse > float(tol)
                   else "improved" if worse < -float(tol) else "neutral")
        if verdict == "regression":
            blockers.append(
                f"benchmark[{name}]: تراجع {b['value']}←{a['value']} "
                f"(اتجاه {direction}، تسامح {tol})")
        rows.append({"metric": name, "before": float(b["value"]),
                     "after": float(a["value"]), "delta": round(delta, 6),
                     "direction": direction, "tolerance": float(tol),
                     "verdict": verdict})
    return {"ok": not blockers, "same_clip": bool(bid) and str(bid) == str(aid),
            "clip": str(bid) if bid else None, "rows": rows,
            "blockers": blockers}


def integration_conflicts(plan):
    """تعارضات تكامل Q1–Q6 في خطة تصدير واحدة معلنة.

    plan مفاتيح اختيارية لكن ما حضر يُفحص: export{width,height},
    graphics[{name,x,y,w,h (0..1),source_width,source_height}],
    zoom[{scale,center_x,center_y,reason}], motion[{name,easing,
    explicit_linear}], transitions[{name,duration_s,clip_duration_s}],
    safe_margin (0..0.5، افتراضي 0.05 معلن)، loudness_report (حضوره).
    غياب قسم كامل ليس تعارضًا بذاته إلا loudness_report إن أُعلن
    plan['require_loudness_report']=True.
    """
    conflicts = []
    if not isinstance(plan, dict):
        return [{"rule": "plan", "detail": "خطة التكامل يجب أن تكون كائنًا"}]
    safe = plan.get("safe_margin", 0.05)
    if not _num(safe) or not (0 <= float(safe) < 0.5):
        conflicts.append({"rule": "Q2-safe", "detail": "safe_margin يجب أن يكون 0..0.5"})
        safe = 0.05
    safe = float(safe)
    exp = plan.get("export") or {}
    if not isinstance(exp, dict):
        conflicts.append({"rule": "Q1-export", "detail": "export يجب أن يكون كائنًا"})
        exp = {}
    for dim in ("width", "height"):
        if dim in exp and (not _num(exp[dim]) or float(exp[dim]) <= 0):
            conflicts.append({"rule": "Q1-export",
                              "detail": f"export.{dim} رقم موجب مطلوب"})
    # قسم حاضر بنوع مشوّه تعارض معلن، لا تجاهل صامت ولا انهيار
    sections = {}
    for key in ("graphics", "zoom", "motion", "transitions"):
        val = plan.get(key) or []
        if not isinstance(val, list):
            conflicts.append({"rule": "plan",
                              "detail": f"{key} يجب أن يكون قائمة"})
            val = []
        sections[key] = val
    graphics, zooms = sections["graphics"], sections["zoom"]
    for g in graphics:
        if not isinstance(g, dict):
            conflicts.append({"rule": "Q2", "detail": "عنصر جرافيك ليس كائنًا"})
            continue
        name = g.get("name", "graphic")
        x, y = g.get("x"), g.get("y")
        w, h = g.get("w"), g.get("h")
        if not all(_num(v) for v in (x, y, w, h)) \
                or float(w) <= 0 or float(h) <= 0 \
                or not (0 <= float(x) <= 1) or not (0 <= float(y) <= 1):
            # هندسة ناقصة/مشوّهة كانت تُتخطى فتمر الخطة «بلا تعارض»
            conflicts.append({"rule": "Q2-geometry", "detail":
                f"{name}: x/y/w/h أرقام ضمن الإطار وw/h موجبة مطلوبة"})
        if all(_num(v) for v in (x, y, w, h)) \
                and float(w) > 0 and float(h) > 0:
            if x < safe or y < safe or x + w > 1 - safe or y + h > 1 - safe:
                conflicts.append({"rule": "Q2-safe-area", "detail":
                    f"{name}: خارج المنطقة الآمنة (هامش {safe})"})
            # Q6×Q2: الزوم يقصّ الإطار؛ ما يخرج من نافذة القص يتعارض
            for z in zooms:
                if not isinstance(z, dict) or not _num(z.get("scale")):
                    continue
                scale = float(z["scale"])
                if scale <= 1.0:
                    continue
                cx = float(z.get("center_x", 0.5)) if _num(z.get("center_x", 0.5)) else 0.5
                cy = float(z.get("center_y", 0.5)) if _num(z.get("center_y", 0.5)) else 0.5
                half = 0.5 / scale
                if x < cx - half or y < cy - half or x + w > cx + half or y + h > cy + half:
                    conflicts.append({"rule": "Q6-zoom×Q2-safe-area", "detail":
                        f"{name}: زوم ×{scale} حول ({cx},{cy}) يقصّه خارج الإطار"})
        for dim in ("source_width", "source_height"):
            if dim in g and (not _num(g[dim]) or float(g[dim]) <= 0):
                conflicts.append({"rule": "Q1-export×Q2-graphic-upscale",
                                  "detail": f"{name}: {dim} رقم موجب مطلوب"})
        # Q1×Q2: جرافيك مصدره أصغر من هدف التصدير = upscale محظور
        if _num(exp.get("width")) and _num(g.get("source_width")) \
                and float(g["source_width"]) < float(exp["width"]):
            conflicts.append({"rule": "Q1-export×Q2-graphic-upscale", "detail":
                f"{name}: مصدر {g['source_width']}px أصغر من تصدير "
                f"{exp['width']}px — يُرندر SVG أو 2–4x لا يُكبَّر"})
    for z in zooms:
        if not isinstance(z, dict) or not _num(z.get("scale")) \
                or float(z["scale"]) <= 0 \
                or any(k in z and (not _num(z[k])
                                   or not (0 <= float(z[k]) <= 1))
                       for k in ("center_x", "center_y")):
            conflicts.append({"rule": "Q6-zoom-geometry", "detail":
                "زوم: scale رقم موجب ومركز ضمن الإطار مطلوبان"})
            continue
        if not str(z.get("reason") or "").strip():
            conflicts.append({"rule": "Q6-zoom-reason",
                              "detail": "حركة زوم بلا سبب معلن مرفوضة"})
    for m in sections["motion"]:
        if not isinstance(m, dict):
            conflicts.append({"rule": "Q4", "detail": "عنصر موشن ليس كائنًا"})
        elif str(m.get("easing") or "").strip().lower() == "linear" \
                and not m.get("explicit_linear"):
            conflicts.append({"rule": "Q4-linear", "detail":
                f"{m.get('name', 'motion')}: linear محظور افتراضيًا بلا طلب صريح"})
    for t in sections["transitions"]:
        if not isinstance(t, dict) or not _num(t.get("duration_s")) \
                or not _num(t.get("clip_duration_s")) \
                or float(t["duration_s"]) < 0 \
                or float(t["clip_duration_s"]) <= 0:
            conflicts.append({"rule": "Q5-transition", "detail":
                "انتقال: duration_s ≥0 وclip_duration_s موجب مطلوبان"})
        elif float(t["duration_s"]) > float(t["clip_duration_s"]):
            conflicts.append({"rule": "Q5-transition", "detail":
                f"{t.get('name', 'transition')}: مدة الانتقال "
                f"{t['duration_s']}ث أطول من الكليب {t['clip_duration_s']}ث"})
    if plan.get("require_loudness_report") and not plan.get("loudness_report"):
        conflicts.append({"rule": "Q3-loudness-report",
                          "detail": "تقرير علو مرفق مطلوب وغائب من حزمة التكامل"})
    return conflicts


def _test_block(block, label, blockers):
    if not isinstance(block, dict):
        blockers.append(f"{label}: كائن {{passed,total}} مطلوب")
        return
    p, t = block.get("passed"), block.get("total")
    # عدّادات اختبارات أعداد صحيحة: 10.5/10.5 كان يمر «كاملًا»
    if not (isinstance(p, int) and not isinstance(p, bool)) \
            or not (isinstance(t, int) and not isinstance(t, bool)) \
            or t <= 0 or p < 0 or p > t:
        blockers.append(f"{label}: passed/total أعداد صحيحة وtotal>0 مطلوبة")
    elif p != t:
        blockers.append(f"{label}: {p}/{t} — فشل مفتوح يحجب الدمج")


def merge_gate(packet):
    """حزمة دمج تغيير جودة واحد. لا دمج فعلي هنا — حكم بوابة فقط."""
    if not isinstance(packet, dict):
        return {"ok": False, "merge_allowed": False,
                "blockers": ["الحزمة يجب أن تكون كائن JSON"],
                "applied": False, "publish": False}
    bad = sorted(k for k in FORBIDDEN_KEYS if packet.get(k))
    blockers = [f"مفتاح محظور حاضر: {k}" for k in bad]
    if not str(packet.get("change") or "").strip():
        blockers.append("change: وصف التغيير مطلوب")
    _test_block(packet.get("own_test"), "اختبار الوحدة الخاص", blockers)
    _test_block(packet.get("full_regression"), "regression الكامل", blockers)
    ch = packet.get("changelog")
    if not isinstance(ch, dict):
        blockers.append("changelog: إدخال مؤرخ {date,what,why,before,after} مطلوب")
    else:
        date_s = str(ch.get("date") or "")
        try:
            if not DATE_RE.match(date_s):
                raise ValueError
            datetime.date.fromisoformat(date_s[:10])  # 2026-99-99 مرفوض
        except ValueError:
            blockers.append("changelog.date: تاريخ تقويمي حقيقي YYYY-MM-DD مطلوب")
        for f in ("what", "why"):
            if not str(ch.get(f) or "").strip():
                blockers.append(f"changelog.{f}: مطلوب (لا «حسّنّا الصوت» فقط)")
        for f in ("before", "after"):
            if not _num(ch.get(f)):
                blockers.append(f"changelog.{f}: رقم مقاس مطلوب")
    proof = packet.get("proof")
    if not isinstance(proof, dict) or not str(proof.get("ref") or "").strip() \
            or not SHA256_RE.match(str(proof.get("sha256") or "")):
        blockers.append("proof: برهان مرفق {ref, sha256} إلزامي — ادعاء بلا برهان ليس «تم»")
    else:
        # برهان يشير لملف داخل المشروع يُتحقق من بصمته فعليًا؛
        # مرجع خارجي (رابط/كوميت) يبقى معلنًا غير متحقق منه هنا.
        ref_path = os.path.realpath(os.path.join(HERE, str(proof["ref"])))
        if ref_path.startswith(HERE + os.sep) and os.path.isfile(ref_path):
            with open(ref_path, "rb") as fh:
                actual = hashlib.sha256(fh.read()).hexdigest()
            if actual != str(proof["sha256"]).lower():
                blockers.append("proof: sha256 لا يطابق ملف البرهان المحلي "
                                f"{proof['ref']} — برهان غير صالح")
    bench = benchmark_compare(packet.get("benchmark_before"),
                              packet.get("benchmark_after"))
    blockers += bench["blockers"]
    conflicts = integration_conflicts(packet.get("integration_plan"))
    blockers += [f"تعارض تكامل {c['rule']}: {c['detail']}" for c in conflicts]
    return {"ok": not blockers, "merge_allowed": not blockers,
            "change": packet.get("change"), "blockers": blockers,
            "benchmark": bench, "conflicts": conflicts,
            "applied": False, "publish": False,
            "note": "حكم بوابة فقط؛ الدمج والنشر قرار منسق/بشري"}


def handle_request(payload):
    if not isinstance(payload, dict):
        return {"ok": False, "status": 400, "error": "الحمولة كائن JSON"}
    res = merge_gate(payload)
    return {**res, "status": 200 if res["ok"] else 400}


def main(argv=None):
    ap = argparse.ArgumentParser(description="بوابة دمج جودة Q7")
    ap.add_argument("payload", nargs="?", help="JSON حزمة الدمج أو @ملف")
    args = ap.parse_args(argv)
    raw = args.payload
    if not raw:
        print(json.dumps({"ok": False, "error": "مرّر JSON الحزمة أو @ملف"},
                         ensure_ascii=False))
        return 2
    try:
        if raw.startswith("@"):
            with open(raw[1:], encoding="utf-8") as f:
                raw = f.read()
        packet = json.loads(raw)
    except OSError as e:
        print(json.dumps({"ok": False, "error": f"ملف الحزمة تعذر: {e}"},
                         ensure_ascii=False))
        return 2
    except json.JSONDecodeError as e:
        print(json.dumps({"ok": False, "error": f"JSON غير صالح: {e}"},
                         ensure_ascii=False))
        return 2
    res = merge_gate(packet)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
