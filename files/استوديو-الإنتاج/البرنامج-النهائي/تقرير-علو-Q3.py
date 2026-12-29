#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تقرير علو Q3 — بوابة قبول واحدة مرفقة بكل تصدير (Story Nox)
================================================================
المصدر: مكتبة البرومبتات Prompt Q3 + تدقيق Q و01–16 (قسم Q3):
«لا تقرير loudness مرفق تلقائيًا بكل تصدير (LUFS+true peak+نسبة
حوار/سرير) كبوابة قبول واحدة؛ نسبة الحوار/السرير غير مقاسة كرقم
مستقل، وتمركز الحوار ستيريو غير مفحوص آليًا.»

ما تضيفه هذه الوحدة فوق القائم (audio.py يطبّع، proof يقيس LUFS/ذروة،
بوابات-تصدير-08-14-15 تقيس LUFS الناتج وفجوة مؤثرات من كليبات):
 1) حكم قبول واحد blocked/pass يجمع أربعة فحوص مقاسة فعليًا بـffmpeg:
    integrated LUFS للناتج، true peak للناتج، نسبة حوار/سرير كرقم
    مستقل (LUFS الحوار − LUFS السرير من مساريهما)، وتمركز الحوار
    ستيريو (توازن L/R + طاقة side/mid من PCM مفكوك).
 2) تقرير مرفق يُكتب بجانب الناتج (.txt + .json) افتراضيًا.
 3) كل عتبة ثابت مسمّى قابل للإعداد (Q3Config) بمصدره المعلن،
    لا أرقام سحرية داخل منطق الحكم.

حدّ صادق معلن: نسبة الحوار/السرير وتمركز الحوار لا يمكن قياسهما من
المكس النهائي وحده بلا فصل مصادر؛ لذا تطلب الوحدة مسار حوار (stem)
ومسار سرير صراحة. غياب أيٍّ منهما = blocked صريح لا افتراض صامت،
إلا إذا أعلن المستدعي bed_absent=True (مشروع بلا سرير أصلًا) فتُسجَّل
النسبة not_applicable معلنة ولا تُخترع قيمة.

الوحدة معزولة: لا تعدّل صوتًا ولا تطبّع ولا تنشر؛ قياس وحكم وتقرير فقط.
"""
from __future__ import annotations

import argparse
import array
import json
import math
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field

# ------------------------------------------------------------------ ثوابت
# مصادر القيم الافتراضية معلنة بجانب كل ثابت؛ كلها قابلة للتجاوز عبر
# Q3Config أو وسائط CLI، ويُسجَّل ما استُخدم فعلًا داخل التقرير.
TARGET_INTEGRATED_LUFS = -16.0     # قائم: audio.TARGET_LUFS / proof lufs_target
LUFS_TOLERANCE_DB = 2.0            # مقترح Q3: قبول داخل الهدف ±2 (أضيق من تحذير 08 ±3)
TRUE_PEAK_CEILING_DBTP = -1.5      # قائم: audio.TRUE_PEAK (أشد من فشل proof عند -1)
DIALOGUE_TO_BED_MIN_DB = 12.0      # قائم: audio.SFX_BELOW_VOICE_DB — السرير أخفض بهذا على الأقل
CENTER_BALANCE_MAX_DB = 1.5        # مقترح Q3: أقصى فرق RMS بين L/R للحوار المتمركز
CENTER_SIDE_TO_MID_MAX_DB = -12.0  # مقترح Q3: طاقة side أخفض من mid بهذا على الأقل
SILENT_BELOW_LUFS = -50.0          # قائم: بوابات-08 LUFS_SILENT_BELOW / proof
REPORT_SUFFIX = ".تقرير-علو-Q3"    # يُلحق بجذع اسم الناتج: <name>.تقرير-علو-Q3.txt/.json
CENTER_DECODE_SAMPLE_RATE = 48000   # قائم: صوت التصدير 48kHz (Q1)
CENTER_DECODE_MAX_S = 600.0         # حد فك PCM للتمركز (10د) — يُعلن في التقرير إن قُصّ


@dataclass
class Q3Config:
    target_integrated_lufs: float = TARGET_INTEGRATED_LUFS
    lufs_tolerance_db: float = LUFS_TOLERANCE_DB
    true_peak_ceiling_dbtp: float = TRUE_PEAK_CEILING_DBTP
    dialogue_to_bed_min_db: float = DIALOGUE_TO_BED_MIN_DB
    center_balance_max_db: float = CENTER_BALANCE_MAX_DB
    center_side_to_mid_max_db: float = CENTER_SIDE_TO_MID_MAX_DB
    silent_below_lufs: float = SILENT_BELOW_LUFS

    def validate(self):
        ranges = {
            "target_integrated_lufs": (-40.0, -6.0),
            "lufs_tolerance_db": (0.1, 6.0),
            "true_peak_ceiling_dbtp": (-9.0, -0.3),
            "dialogue_to_bed_min_db": (0.0, 30.0),
            "center_balance_max_db": (0.1, 6.0),
            "center_side_to_mid_max_db": (-40.0, 0.0),
            "silent_below_lufs": (-80.0, -30.0),
        }
        for name, (lo, hi) in ranges.items():
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, float)) \
                    or not math.isfinite(v) or not lo <= v <= hi:
                raise ValueError(f"إعداد Q3 {name} خارج النطاق الآمن [{lo}, {hi}]: {v!r}")
        return self


# ------------------------------------------------------------------ قياس
def _require_file(path, label):
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"{label} غير موجود: {path}")
    if os.path.getsize(path) == 0:
        raise ValueError(f"{label} فارغ (0 بايت): {path}")


def measure_loudness(path):
    """integrated LUFS + true peak فعليًا عبر ffmpeg loudnorm print.

    يعيد dict أو None إن تعذّر القياس (صمت تام/بلا مسار صوت) — المستدعي
    يحوّل None إلى blocked صريح، لا إلى صفر مفترض."""
    _require_file(path, "ملف قياس العلو")
    r = subprocess.run(
        ["ffmpeg", "-nostdin", "-i", path, "-vn",
         "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return None
    try:
        j = json.loads(m.group(0))
        lufs, tp = float(j["input_i"]), float(j["input_tp"])
    except (ValueError, KeyError):
        return None
    if not (math.isfinite(lufs) and math.isfinite(tp)):
        return None
    return {"integrated_lufs": round(lufs, 2), "true_peak_dbtp": round(tp, 2)}


def measure_stereo_centering(path):
    """تمركز ستيريو من PCM مفكوك فعليًا: توازن L/R وطاقة side/mid.

    حوار متمركز (mono في ستيريو) => balance≈0 وside≈0. حوار منحرف
    لقناة واحدة => |balance| كبير وside≈mid. مسار أحادي أصلًا يُعلن
    mono ويُعدّ متمركزًا عند وضعه في المنتصف — يُسجَّل ذلك صراحة."""
    _require_file(path, "مسار الحوار")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=channels", "-of", "csv=p=0", path],
        capture_output=True, text=True)
    try:
        channels = int(probe.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        return None
    if channels < 1:
        return None
    if channels == 1:
        return {"channels": 1, "mono": True, "balance_db": 0.0,
                "side_to_mid_db": None, "decoded_s": None}
    r = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vn",
         "-t", str(CENTER_DECODE_MAX_S), "-ac", "2",
         "-ar", str(CENTER_DECODE_SAMPLE_RATE), "-f", "f32le", "-"],
        capture_output=True)
    if r.returncode != 0 or len(r.stdout) < 8:
        return None
    a = array.array("f")
    a.frombytes(r.stdout[:len(r.stdout) // 8 * 8])
    n = len(a) // 2
    sum_l = sum_r = sum_mid = sum_side = 0.0
    for i in range(n):
        left, right = a[2 * i], a[2 * i + 1]
        mid, side = (left + right) / 2.0, (left - right) / 2.0
        sum_l += left * left
        sum_r += right * right
        sum_mid += mid * mid
        sum_side += side * side
    if sum_l <= 0 or sum_r <= 0 or sum_mid <= 0:
        # قناة صامتة تمامًا = انحراف كامل مقاس، لا تعذّر قياس
        return {"channels": channels, "mono": False,
                "balance_db": None,
                "silent_channel": "right" if sum_l > 0 else "left",
                "side_to_mid_db": 0.0,
                "decoded_s": round(n / CENTER_DECODE_SAMPLE_RATE, 3)}
    balance_db = 10.0 * math.log10(sum_l / sum_r)
    side_to_mid_db = 10.0 * math.log10(sum_side / sum_mid) \
        if sum_side > 0 else -math.inf
    return {"channels": channels, "mono": False,
            "balance_db": round(balance_db, 2),
            "side_to_mid_db": (round(side_to_mid_db, 2)
                               if math.isfinite(side_to_mid_db) else None),
            "side_silent": sum_side == 0,
            "decoded_s": round(n / CENTER_DECODE_SAMPLE_RATE, 3)}


# ------------------------------------------------------------------ حكم
def _check(name, measured, threshold, passed, reason):
    return {"check": name, "measured": measured, "threshold": threshold,
            "pass": bool(passed), "reason": reason}


def evaluate_export(final_path, dialogue_path=None, bed_path=None,
                    bed_absent=False, config=None, write_report=True,
                    report_dir=None):
    """بوابة قبول Q3 واحدة على ناتج فعلي + مساري حوار/سرير.

    يعيد تقرير dict: verdict pass/blocked، checks بأرقامها المقاسة
    وأسبابها، blocks_delivery. يكتب التقرير بجانب الناتج افتراضيًا.
    لا يرفع استثناءً لفشل جودة (الفشل حكم blocked)، لكن ملفًا مفقودًا
    خطأ صريح من المستدعي."""
    cfg = (config or Q3Config()).validate()
    _require_file(final_path, "الناتج النهائي")
    checks, errors = [], []

    final = measure_loudness(final_path)
    if final is None:
        errors.append("تعذّر قياس LUFS/ذروة الناتج (صمت تام أو بلا مسار صوت)")
        checks.append(_check("integrated_lufs", None,
                             cfg.target_integrated_lufs, False,
                             "غير قابل للقياس — محجوب لا مفترض"))
        checks.append(_check("true_peak", None,
                             cfg.true_peak_ceiling_dbtp, False,
                             "غير قابل للقياس — محجوب لا مفترض"))
    else:
        lo = cfg.target_integrated_lufs - cfg.lufs_tolerance_db
        hi = cfg.target_integrated_lufs + cfg.lufs_tolerance_db
        lufs = final["integrated_lufs"]
        checks.append(_check(
            "integrated_lufs", lufs, [lo, hi],
            lo <= lufs <= hi and lufs >= cfg.silent_below_lufs,
            f"{lufs} LUFS مقابل نطاق القبول [{lo}, {hi}] حول الهدف "
            f"{cfg.target_integrated_lufs}"))
        tp = final["true_peak_dbtp"]
        checks.append(_check(
            "true_peak", tp, cfg.true_peak_ceiling_dbtp,
            tp <= cfg.true_peak_ceiling_dbtp,
            f"{tp} dBTP مقابل سقف {cfg.true_peak_ceiling_dbtp} dBTP"))

    # نسبة حوار/سرير كرقم مستقل من مساريهما المقاسين
    dialogue = bed = None
    ratio = None
    if bed_absent and bed_path:
        errors.append("تناقض: bed_absent معلن ومعه مسار سرير — لا حكم صامت")
    if dialogue_path:
        dialogue = measure_loudness(dialogue_path)
    if bed_path:
        bed = measure_loudness(bed_path)
    if bed_absent and not bed_path:
        checks.append(_check(
            "dialogue_to_bed_ratio_db", None, cfg.dialogue_to_bed_min_db,
            True, "not_applicable معلن: المشروع بلا سرير (bed_absent) — "
                  "لم تُخترع نسبة"))
    elif not dialogue_path or not bed_path:
        errors.append("نسبة حوار/سرير تحتاج مسار حوار ومسار سرير صراحة "
                      "(لا تُقاس من المكس وحده)")
        checks.append(_check(
            "dialogue_to_bed_ratio_db", None, cfg.dialogue_to_bed_min_db,
            False, "مسار ناقص — محجوب لا مفترض"))
    elif dialogue is None or bed is None:
        errors.append("تعذّر قياس LUFS الحوار أو السرير من مساره")
        checks.append(_check(
            "dialogue_to_bed_ratio_db", None, cfg.dialogue_to_bed_min_db,
            False, "قياس مسار تعذّر — محجوب لا مفترض"))
    else:
        ratio = round(dialogue["integrated_lufs"] - bed["integrated_lufs"], 2)
        checks.append(_check(
            "dialogue_to_bed_ratio_db", ratio, cfg.dialogue_to_bed_min_db,
            ratio >= cfg.dialogue_to_bed_min_db,
            f"حوار {dialogue['integrated_lufs']} − سرير "
            f"{bed['integrated_lufs']} = {ratio} dB مقابل حد أدنى "
            f"{cfg.dialogue_to_bed_min_db} dB"))

    # تمركز الحوار ستيريو آليًا
    centering = None
    if not dialogue_path:
        errors.append("فحص تمركز الحوار يحتاج مسار حوار صراحة")
        checks.append(_check("dialogue_centering", None, None, False,
                             "مسار حوار ناقص — محجوب لا مفترض"))
    else:
        centering = measure_stereo_centering(dialogue_path)
        if centering is None:
            errors.append("تعذّر فك PCM مسار الحوار لفحص التمركز")
            checks.append(_check("dialogue_centering", None, None, False,
                                 "تعذّر القياس — محجوب لا مفترض"))
        elif centering["mono"]:
            checks.append(_check(
                "dialogue_centering", centering, None, True,
                "مسار حوار أحادي معلن — متمركز عند وضعه في المنتصف"))
        else:
            balance = centering["balance_db"]
            side = centering["side_to_mid_db"]
            side_ok = centering.get("side_silent") or (
                side is not None and side <= cfg.center_side_to_mid_max_db)
            passed = balance is not None \
                and abs(balance) <= cfg.center_balance_max_db and side_ok
            checks.append(_check(
                "dialogue_centering", centering,
                {"balance_max_db": cfg.center_balance_max_db,
                 "side_to_mid_max_db": cfg.center_side_to_mid_max_db},
                passed,
                f"توازن L/R ‏{balance if balance is not None else 'قناة صامتة تمامًا (' + str(centering.get('silent_channel')) + ')'} dB (حد ±{cfg.center_balance_max_db}) "
                f"وside/mid ‏{side} dB (حد {cfg.center_side_to_mid_max_db})"))

    blocked = bool(errors) or not all(c["pass"] for c in checks)
    report = {
        "gate": "Q3-loudness",
        "verdict": "blocked" if blocked else "pass",
        "blocks_delivery": blocked,
        "final_path": os.path.abspath(final_path),
        "dialogue_path": os.path.abspath(dialogue_path) if dialogue_path else None,
        "bed_path": os.path.abspath(bed_path) if bed_path else None,
        "bed_absent_declared": bool(bed_absent),
        "config_used": asdict(cfg),
        "measured": {"final": final, "dialogue": dialogue, "bed": bed,
                     "dialogue_to_bed_ratio_db": ratio,
                     "dialogue_centering": centering},
        "checks": checks,
        "errors": errors,
        "limits": ["النسبة والتمركز من مسارين معلنين لا فصل مصادر من المكس",
                   "قياس loudnorm على ملف فعلي؛ لا سماع بشري ولا فحص هاتف"],
    }
    if write_report:
        out_dir = report_dir or os.path.dirname(os.path.abspath(final_path))
        stem = os.path.splitext(os.path.basename(final_path))[0]
        txt_path = os.path.join(out_dir, stem + REPORT_SUFFIX + ".txt")
        json_path = os.path.join(out_dir, stem + REPORT_SUFFIX + ".json")
        try:
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(render_report(report))
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2,
                          default=str)
            report["report_paths"] = [txt_path, json_path]
        except OSError as e:
            report["errors"].append(f"تعذّرت كتابة تقرير Q3 بجانب الناتج: {e}")
            report["verdict"] = "blocked"
            report["blocks_delivery"] = True
            report["report_paths"] = []
    return report


def render_report(r):
    m = r["measured"]
    lines = ["تقرير علو Q3 — بوابة قبول التصدير (Story Nox)",
             f"الناتج: {r['final_path']}",
             f"الحكم: {r['verdict']} | يحجب التسليم: {r['blocks_delivery']}",
             f"إعدادات مستخدمة: {json.dumps(r['config_used'], ensure_ascii=False)}",
             f"مقاس الناتج: {m['final']}",
             f"مقاس الحوار: {m['dialogue']} | مقاس السرير: {m['bed']}",
             f"نسبة حوار/سرير: {m['dialogue_to_bed_ratio_db']} dB",
             f"تمركز الحوار: {m['dialogue_centering']}"]
    for c in r["checks"]:
        lines.append(f"- [{'ناجح' if c['pass'] else 'محجوب'}] {c['check']}: "
                     f"مقاس={c['measured']} حد={c['threshold']} — {c['reason']}")
    for e in r["errors"]:
        lines.append(f"خطأ صريح: {e}")
    for lim in r["limits"]:
        lines.append(f"حد صادق: {lim}")
    return "\n".join(lines) + "\n"


# ------------------------------------------------- ربط مسار التصدير القانوني
# عتبات مقترحة معلنة بانتظار تأكيد المستخدم — لا تُقدَّم أي قيمة هنا
# بوصفها مؤكدة نيابة عنه، حتى المأخوذة من ثوابت قائمة في المشروع.
THRESHOLDS_STATUS = "proposed_unconfirmed_awaiting_user_confirmation"
THRESHOLD_SOURCES = {
    "target_integrated_lufs": "قائم في المشروع (audio.TARGET_LUFS) — مقترح لـQ3 بانتظار تأكيد المستخدم",
    "lufs_tolerance_db": "مقترح Q3 (±2 أضيق من تحذير 08 ±3) — بانتظار تأكيد المستخدم",
    "true_peak_ceiling_dbtp": "قائم في المشروع (audio.TRUE_PEAK) — مقترح لـQ3 بانتظار تأكيد المستخدم",
    "dialogue_to_bed_min_db": "قائم في المشروع (audio.SFX_BELOW_VOICE_DB) — مقترح لـQ3 بانتظار تأكيد المستخدم",
    "center_balance_max_db": "مقترح Q3 — بانتظار تأكيد المستخدم",
    "center_side_to_mid_max_db": "مقترح Q3 — بانتظار تأكيد المستخدم",
    "silent_below_lufs": "قائم في المشروع (بوابات-08/proof) — مقترح لـQ3 بانتظار تأكيد المستخدم",
}
INTEGRATION_SCHEMA = "story-nox-q3-export-gate/1"


def _icheck(name, status, measured, threshold, reason, na_kind=None):
    """فحص ربط: status pass/fail/not_applicable؛ pass=None عند N/A
    حتى لا يُقرأ غياب الفحص نجاحًا."""
    c = {"check": name, "status": status,
         "pass": True if status == "pass" else
                 False if status == "fail" else None,
         "measured": measured, "threshold": threshold, "reason": reason}
    if na_kind:
        c["not_applicable_kind"] = na_kind
    return c


def _parse_q3_config(config):
    """None -> افتراضي، Q3Config -> كما هو، dict -> حقول Q3Config فقط.
    مفتاح مجهول خطأ صريح لا تجاهل صامت."""
    if config is None:
        return Q3Config().validate()
    if isinstance(config, Q3Config):
        return config.validate()
    if isinstance(config, dict):
        unknown = sorted(set(config) - set(Q3Config.__dataclass_fields__))
        if unknown:
            raise ValueError(
                f"مفاتيح إعداد Q3 مجهولة مرفوضة صراحة: {unknown} "
                f"(المسموح: {sorted(Q3Config.__dataclass_fields__)})")
        return Q3Config(**config).validate()
    raise TypeError(
        f"إعداد Q3 يجب أن يكون None أو Q3Config أو dict: "
        f"{type(config).__name__}")


def run_q3_export_gate(final_path, dialogue_path=None, bed_path=None, *,
                       bed_absent=False, dialogue_absent=False,
                       config=None, require_dialogue_bed=False,
                       report_dir=None):
    """دالة ربط Q3 بمسار التصدير القانوني — يستدعيها المنسق بسطر واحد
    بعد كل تصدير (بنمط بوابات 08/14/15 في export_project_file).

    تقيس فعليًا بـffmpeg (LUFS/ذروة الناتج، ونسبة حوار/سرير وتمركز
    الحوار إن توفر مساراهما)، تكتب تقرير txt+json بجانب الناتج،
    وتعيد dict دائمًا ولا ترفع استثناءً أبدًا: أي خطأ (ملف مفقود،
    إعداد باطل، تعذر قياس/كتابة) يعود blocked=True مع نص الخطأ
    الأصلي حرفيًا في errors/reasons، فلا يختفي خلف استثناء جديد.

    غياب مسار حوار/سرير بلا تصريح غياب: الفحص المعني not_applicable
    معلن (kind=stem_not_provided) لا نجاح صامت — ok تعكس الفحوص
    المقاسة فقط، وfully_verified=False وsign_off_blocked=True حتى
    يتوفر المساران، وverdict=pass_with_not_applicable. تصريح
    bed_absent/dialogue_absent من المستدعي غياب مشروع معلن
    (kind=declared_absent) لا يحجب الاعتماد. require_dialogue_bed=True
    يجعل غياب المسارين بلا تصريح حجبًا كاملًا (blocked) لمن يريد
    قبول Q3 الحرفي قبل أي اعتماد.

    config: None أو Q3Config أو dict بحقول Q3Config (مثلًا من
    export.q3 في المشروع). كل العتبات مقترحة معلنة بانتظار تأكيد
    المستخدم (thresholds_status/threshold_sources في النتيجة)."""
    errors, checks = [], []
    cfg = None
    measured = {"final": None, "dialogue": None, "bed": None,
                "dialogue_to_bed_ratio_db": None,
                "dialogue_centering": None}
    try:
        cfg = _parse_q3_config(config)
    except Exception as e:  # خطأ إعداد صريح محفوظ الأصل، لا قياس بحكم باطل
        errors.append(f"إعداد Q3 باطل: {type(e).__name__}: {e}")
    if bed_absent and bed_path:
        errors.append("تناقض معلن: bed_absent=True ومعه مسار سرير — لا حكم صامت")
    if dialogue_absent and dialogue_path:
        errors.append("تناقض معلن: dialogue_absent=True ومعه مسار حوار — لا حكم صامت")

    if cfg is not None:
        # قياس الناتج فعليًا؛ الاستثناء يُحفظ أصله ويحوَّل حجبًا
        try:
            measured["final"] = measure_loudness(final_path)
        except Exception as e:
            errors.append(f"قياس الناتج: {type(e).__name__}: {e}")
        final = measured["final"]
        if final is None:
            if not any(e.startswith("قياس الناتج") for e in errors):
                errors.append("تعذّر قياس LUFS/ذروة الناتج "
                              "(صمت تام أو بلا مسار صوت)")
            checks.append(_icheck("integrated_lufs", "fail", None,
                                  cfg.target_integrated_lufs,
                                  "غير قابل للقياس — محجوب لا مفترض"))
            checks.append(_icheck("true_peak", "fail", None,
                                  cfg.true_peak_ceiling_dbtp,
                                  "غير قابل للقياس — محجوب لا مفترض"))
        else:
            lo = cfg.target_integrated_lufs - cfg.lufs_tolerance_db
            hi = cfg.target_integrated_lufs + cfg.lufs_tolerance_db
            lufs, tp = final["integrated_lufs"], final["true_peak_dbtp"]
            checks.append(_icheck(
                "integrated_lufs",
                "pass" if lo <= lufs <= hi
                and lufs >= cfg.silent_below_lufs else "fail",
                lufs, [lo, hi],
                f"{lufs} LUFS مقابل نطاق قبول مقترح [{lo}, {hi}] حول "
                f"الهدف {cfg.target_integrated_lufs}"))
            checks.append(_icheck(
                "true_peak",
                "pass" if tp <= cfg.true_peak_ceiling_dbtp else "fail",
                tp, cfg.true_peak_ceiling_dbtp,
                f"{tp} dBTP مقابل سقف مقترح "
                f"{cfg.true_peak_ceiling_dbtp} dBTP"))

        for label, path, key in (("الحوار", dialogue_path, "dialogue"),
                                 ("السرير", bed_path, "bed")):
            if path:
                try:
                    measured[key] = measure_loudness(path)
                except Exception as e:
                    errors.append(f"قياس {label}: {type(e).__name__}: {e}")

        # نسبة حوار/سرير: مقاسة من مسارين، أو N/A معلن بنوعه
        dlg, bed = measured["dialogue"], measured["bed"]
        if dialogue_absent or bed_absent:
            absent = "الحوار" if dialogue_absent else "السرير"
            checks.append(_icheck(
                "dialogue_to_bed_ratio_db", "not_applicable", None,
                cfg.dialogue_to_bed_min_db,
                f"not_applicable معلن: {absent} غائب بتصريح المستدعي — "
                "لم تُخترع نسبة", na_kind="declared_absent"))
        elif not dialogue_path or not bed_path:
            missing = "حوار" if not dialogue_path else "سرير"
            checks.append(_icheck(
                "dialogue_to_bed_ratio_db", "not_applicable", None,
                cfg.dialogue_to_bed_min_db,
                f"not_applicable معلن: مسار {missing} غير مقدم لمسار "
                "التصدير — النسبة لا تُقاس من المكس وحده ولم تُخترع؛ "
                "الاعتماد الكامل محجوب حتى يقدم المساران",
                na_kind="stem_not_provided"))
        elif dlg is None or bed is None:
            checks.append(_icheck(
                "dialogue_to_bed_ratio_db", "fail", None,
                cfg.dialogue_to_bed_min_db,
                "تعذّر قياس LUFS الحوار أو السرير من مساره — محجوب"))
        else:
            ratio = round(dlg["integrated_lufs"] - bed["integrated_lufs"], 2)
            measured["dialogue_to_bed_ratio_db"] = ratio
            checks.append(_icheck(
                "dialogue_to_bed_ratio_db",
                "pass" if ratio >= cfg.dialogue_to_bed_min_db else "fail",
                ratio, cfg.dialogue_to_bed_min_db,
                f"حوار {dlg['integrated_lufs']} − سرير "
                f"{bed['integrated_lufs']} = {ratio} dB مقابل حد أدنى "
                f"مقترح {cfg.dialogue_to_bed_min_db} dB"))

        # تمركز الحوار ستيريو
        if dialogue_absent:
            checks.append(_icheck(
                "dialogue_centering", "not_applicable", None, None,
                "not_applicable معلن: لا حوار بتصريح المستدعي",
                na_kind="declared_absent"))
        elif not dialogue_path:
            checks.append(_icheck(
                "dialogue_centering", "not_applicable", None, None,
                "not_applicable معلن: مسار حوار غير مقدم لمسار التصدير "
                "— التمركز غير مفحوص والاعتماد الكامل محجوب حتى يقدم",
                na_kind="stem_not_provided"))
        else:
            centering = None
            try:
                centering = measure_stereo_centering(dialogue_path)
            except Exception as e:
                errors.append(f"قياس تمركز الحوار: "
                              f"{type(e).__name__}: {e}")
            measured["dialogue_centering"] = centering
            if centering is None:
                checks.append(_icheck(
                    "dialogue_centering", "fail", None, None,
                    "تعذّر فك PCM مسار الحوار — محجوب لا مفترض"))
            elif centering["mono"]:
                checks.append(_icheck(
                    "dialogue_centering", "pass", centering, None,
                    "مسار حوار أحادي معلن — متمركز عند وضعه في المنتصف"))
            else:
                balance, side = (centering["balance_db"],
                                 centering["side_to_mid_db"])
                side_ok = centering.get("side_silent") or (
                    side is not None
                    and side <= cfg.center_side_to_mid_max_db)
                passed = balance is not None \
                    and abs(balance) <= cfg.center_balance_max_db and side_ok
                checks.append(_icheck(
                    "dialogue_centering", "pass" if passed else "fail",
                    centering,
                    {"balance_max_db": cfg.center_balance_max_db,
                     "side_to_mid_max_db": cfg.center_side_to_mid_max_db},
                    f"توازن L/R ‏{balance if balance is not None else 'قناة صامتة تمامًا (' + str(centering.get('silent_channel')) + ')'} dB "
                    f"(حد مقترح ±{cfg.center_balance_max_db}) وside/mid "
                    f"‏{side} dB (حد مقترح {cfg.center_side_to_mid_max_db})"))

    not_applicable = [{"check": c["check"], "kind": c["not_applicable_kind"],
                       "reason": c["reason"]}
                      for c in checks if c["status"] == "not_applicable"]
    unverified = any(n["kind"] == "stem_not_provided"
                     for n in not_applicable)
    failed = [c for c in checks if c["status"] == "fail"]
    blocked = bool(errors or failed
                   or (require_dialogue_bed and unverified))
    reasons = list(errors) + [f"{c['check']}: {c['reason']}"
                              for c in failed]
    if require_dialogue_bed and unverified:
        reasons.append("require_dialogue_bed معلن: غياب مسار حوار/سرير "
                       "بلا تصريح غياب يحجب القبول كاملًا")
    reasons += [f"not_applicable[{n['kind']}] {n['check']}: {n['reason']}"
                for n in not_applicable]
    if not blocked and not not_applicable:
        reasons = ["كل فحوص Q3 المقاسة داخل العتبات المقترحة المعلنة "
                   "(بانتظار تأكيد المستخدم، ليست مؤكدة نيابة عنه)"]
    result = {
        "schema": INTEGRATION_SCHEMA,
        "gate": "Q3-loudness",
        "ok": not blocked,
        "blocked": blocked,
        "verdict": "blocked" if blocked else
                   "pass_with_not_applicable" if not_applicable else "pass",
        "blocks_delivery": blocked,
        "sign_off_blocked": bool(blocked or unverified),
        "fully_verified": bool(not blocked and not unverified),
        "reasons": reasons,
        "errors": errors,
        "not_applicable": not_applicable,
        "final_path": os.path.abspath(final_path) if final_path else None,
        "dialogue_path": os.path.abspath(dialogue_path)
        if dialogue_path else None,
        "bed_path": os.path.abspath(bed_path) if bed_path else None,
        "bed_absent_declared": bool(bed_absent),
        "dialogue_absent_declared": bool(dialogue_absent),
        "require_dialogue_bed": bool(require_dialogue_bed),
        "config_used": asdict(cfg) if cfg is not None else None,
        "thresholds_status": THRESHOLDS_STATUS,
        "threshold_sources": dict(THRESHOLD_SOURCES),
        "measured": measured,
        "checks": checks,
        "report_paths": [],
        "limits": ["النسبة والتمركز من مسارين معلنين لا فصل مصادر من المكس؛ "
                   "غيابهما not_applicable معلن يحجب الاعتماد الكامل",
                   "كل العتبات مقترحة معلنة بانتظار تأكيد المستخدم",
                   "قياس ffmpeg على ملف فعلي؛ لا سماع بشري ولا فحص هاتف"],
    }
    # تقرير بجانب الناتج دائمًا (حتى عند الحجب/الخطأ إن وجد المجلد)
    try:
        out_dir = report_dir or (os.path.dirname(
            os.path.abspath(final_path)) if final_path else None)
        if not out_dir or not os.path.isdir(out_dir):
            raise OSError(f"مجلد تقرير Q3 غير موجود: {out_dir}")
        stem = os.path.splitext(os.path.basename(str(final_path)))[0]
        txt_path = os.path.join(out_dir, stem + REPORT_SUFFIX + ".txt")
        json_path = os.path.join(out_dir, stem + REPORT_SUFFIX + ".json")
        result["report_paths"] = [txt_path, json_path]
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(render_integration_report(result))
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2, default=str)
    except Exception as e:  # تعذر التقرير حجب صريح بأصل الخطأ، لا رفع
        result["report_paths"] = [p for p in result["report_paths"]
                                  if os.path.isfile(p)]
        result["errors"].append(
            f"تعذّرت كتابة تقرير Q3 بجانب الناتج: "
            f"{type(e).__name__}: {e}")
        result["reasons"].append(result["errors"][-1])
        result["ok"] = False
        result["blocked"] = True
        result["verdict"] = "blocked"
        result["blocks_delivery"] = True
        result["sign_off_blocked"] = True
        result["fully_verified"] = False
    return result


def render_integration_report(r):
    lines = ["تقرير علو Q3 — بوابة ربط مسار التصدير (Story Nox)",
             f"الناتج: {r['final_path']}",
             f"الحكم: {r['verdict']} | ok={r['ok']} blocked={r['blocked']} "
             f"| اعتماد كامل محجوب: {r['sign_off_blocked']} "
             f"| متحقق كاملًا: {r['fully_verified']}",
             f"العتبات: {r['thresholds_status']} — مقترحة معلنة بانتظار "
             "تأكيد المستخدم، ليست مؤكدة نيابة عنه",
             f"إعدادات مستخدمة: {json.dumps(r['config_used'], ensure_ascii=False)}",
             f"مقاس: {json.dumps(r['measured'], ensure_ascii=False, default=str)}"]
    for c in r["checks"]:
        lines.append(f"- [{c['status']}] {c['check']}: مقاس={c['measured']} "
                     f"حد={c['threshold']} — {c['reason']}")
    for reason in r["reasons"]:
        lines.append(f"سبب: {reason}")
    for lim in r["limits"]:
        lines.append(f"حد صادق: {lim}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="بوابة علو Q3 على ناتج فعلي")
    p.add_argument("final")
    p.add_argument("--dialogue")
    p.add_argument("--bed")
    p.add_argument("--bed-absent", action="store_true")
    p.add_argument("--target-lufs", type=float)
    p.add_argument("--no-report", action="store_true")
    a = p.parse_args(argv)
    cfg = Q3Config()
    if a.target_lufs is not None:
        cfg.target_integrated_lufs = a.target_lufs
    try:
        rep = evaluate_export(a.final, a.dialogue, a.bed,
                              bed_absent=a.bed_absent, config=cfg,
                              write_report=not a.no_report)
    except (FileNotFoundError, ValueError) as e:
        print(f"خطأ صريح: {e}", file=sys.stderr)
        return 2
    print(render_report(rep), end="")
    return 0 if rep["verdict"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
