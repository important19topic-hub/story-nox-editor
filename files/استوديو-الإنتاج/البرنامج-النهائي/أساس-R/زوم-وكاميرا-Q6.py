#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
زوم-وكاميرا-Q6.py — وحدة معزولة لسدّ فجوة Q6 في مكتبة البرومبتات:
«Every zoom, pan, or reframe is motivated by the content and smooth —
never an arbitrary or jarring camera move.»

قبل هذه الوحدة (تدقيق-Q-و01-16.txt): لا سجل سبب لكل حركة زوم/بان،
وسقف معدل زوم %/ث غير مفروض قبل الرندر، وقاعدة Ken Burns الموحدة
غير موثقة/مفحوصة. بل وُجد مسار قائم مخالف فعليًا: دفع push_last/
title_card في معالجة-تجميد-سواد.py (سطر zoompan) خطي
z='1+0.15*on/frames' بلا easing وبلا سجل سبب — محوّل هذه الوحدة
يصفه كما هو فيُرفض، ويعطي تعبيرًا ميسّرًا جاهزًا للاستبدال.

ما تفعله الوحدة (بلا لمس برنامج.py ولا أي وحدة قائمة؛ الدمج عند المنسق):
1. نموذج حركة واحد لكل زوم/بان/إعادة تأطير/Ken Burns:
   {id, kind, start, duration, scale_from, scale_to,
    pan_from:[x,y], pan_to:[x,y] (كسور من الإطار 0..1),
    subject:[x,y] (إلزامي لـKen Burns), easing,
    reason_code, reason_detail, exceptions{...}}
2. سبب صريح إلزامي: reason_code من مفردات مضبوطة (إبراز وجه/تتبع
   حدث/قص عمودي/...) + reason_detail نصي. حركة بلا أيٍّ منهما تُرفض
   قبل الرندر (assert_pre_render يرفع Q6Rejected).
3. easing إلزامي: linear/snap/hold-مع-تغيّر تُرفض إلا باستثناء موثق
   exceptions.easing بنص مبرر. snap = easing فوري أو مدة صفرية مع تغيّر.
4. سقف سرعة قابل للضبط (Q6Config): أقصى معدل مقياس %/ثانية (ذروة
   لحظية لا متوسط: متوسط لوغاريتمي × معامل ذروة المنحنى) وأقصى معدل
   بان % إطار/ثانية. التجاوز يُرفض إلا بطلب أسلوبي صريح موثق:
   exceptions.speed = {stylistic: true, note: "..."}.
5. قاعدة Ken Burns موحدة مفحوصة: دائمًا نحو الموضوع لا بعيدًا عنه —
   scale_to > scale_from ومركز النهاية لا يبتعد عن الموضوع عن مركز
   البداية. العكس مرفوض إلا exceptions.ken_burns_reverse موثق.
6. سجل قابل للقراءة: format_log تقرير عربي لكل حركة (سبب/معدلات/
   حكم/استثناءات مستخدمة) + write_log يكتب .txt و.json.
7. محوّلات ربط بالمسارات القائمة خارج برنامج.py (لا تعدّلها):
   - moves_from_motion_keyframes: كي فريمات تحسين-موشن-وكاش.py
     [{t,x,y,scale,opacity,ease}] (x/y بكسل؛ يلزم width/height).
   - moves_from_graph_curves: منحنيات رندر-غراف-وسرعة.py
     {scale/x/y: {property,points[{t,value,interp}]}} بتقييم فعلي
     من سحب-قص-وغراف.py وذروة سرعة مقاسة بعينات كثيفة.
   - move_from_autoframe_path: مسار مميزات-رؤية.py plan_follow_path
     [{t,cx}] أو autoframe_subjects [{t,cx,cy,...}] — بان تتبع منعم
     بذروة معدل مقاسة من العينات.
   - move_from_push_last: دفع معالجة-تجميد-سواد.py كما هو (خطي →
     يُرفض) أو بالتعبير الميسّر eased_zoompan_expr (يُقبل ضمن السقف).
   - ken_burns_move: بناء حركة Ken Burns صحيحة الاتجاه بالبناء.
   ولكل مسار بوابة validate_*_pre_render ترفع عند الرفض قبل الرندر.

حدود صريحة: الفحص على خطة الحركة المعلنة قبل الرندر، لا قياس
بكسل بعد الرندر؛ حركة تُدخل من مسار لا يمر بالبوابة لا تُكشف هنا
(الدمج في برنامج.py/المسارات قرار المنسق). ذروة bezier العامة بلا
عينات تقدير بمعامل 2.0 معلن في السجل؛ محوّل الغراف يقيسها فعليًا.
لا حكم بصري بشري هنا.
"""
from __future__ import annotations

import json
import math
import os

VERSION = "zoom-camera-q6/1"
HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)          # البرنامج-النهائي/ (المسارات القائمة)

# ------------------------------------------------------------ مفردات السبب
REASON_CODES = {
    "emphasize_face": "إبراز وجه",
    "emphasize_subject": "إبراز موضوع",
    "follow_action": "تتبع حدث",
    "follow_subject": "تتبع موضوع",
    "vertical_crop": "قص عمودي",
    "reframe_composition": "إعادة تأطير تكوين",
    "reveal_context": "كشف سياق",
    "build_tension": "تصعيد توتر",
    "hook": "خطاف افتتاحي",
    "revive_freeze": "إحياء تجميد/سواد",
    "title_card": "بطاقة عنوان",
    "ken_burns_still": "تحريك صورة ثابتة",
    "other": "سبب آخر موثق",
}
_REASON_ALIASES = {v: k for k, v in REASON_CODES.items()}
_REASON_ALIASES.update({
    "إبراز الوجه": "emphasize_face", "تتبع الحدث": "follow_action",
    "قصّ عمودي": "vertical_crop", "إعادة تأطير": "reframe_composition",
})

# ------------------------------------------------------------ easing
# معامل ذروة المشتقة: الذروة اللحظية = المتوسط × المعامل.
EASING_PEAK_FACTOR = {
    "ease_in_out": 1.875,        # smootherstep: max 30u²(u-1)² عند u=0.5
    "smootherstep": 1.875,
    "smoothstep": 1.5,           # 6u(1-u)
    "ease_in": 3.0,              # u³
    "ease_out": 3.0,             # 1-(1-u)³
    "ease_in_out_cubic": 3.0,
    "bezier": 2.0,               # تقدير معلن بلا عينات (الغراف يقيس فعليًا)
    "smoothed_follow": 1.0,      # ذروة مقاسة من العينات لا معامل
    "linear": 1.0,
}
_EASING_ALIASES = {
    "ease-in-out": "ease_in_out", "easeInOut": "ease_in_out",
    "ease-in": "ease_in", "ease-out": "ease_out",
    "instant": "snap", "jump": "snap", "none": "snap",
}
FORBIDDEN_EASINGS = ("linear", "snap", "hold")


class Q6Rejected(ValueError):
    """رفض قبل الرندر: يحمل تقرير الفحص كاملًا في .report."""

    def __init__(self, report):
        self.report = report
        msgs = "; ".join(f"{v['move_id']}:{v['code']}"
                         for v in report["violations"])
        super().__init__(f"Q6 رفض قبل الرندر ({len(report['violations'])} "
                         f"مخالفة): {msgs}")


class Q6Config:
    """سقوف قابلة للضبط — لا أرقام سحرية مدفونة في الفحص."""

    def __init__(self, max_scale_rate_pct_per_sec=10.0,
                 max_pan_rate_pct_per_sec=12.0,
                 min_reason_detail_chars=3,
                 min_exception_note_chars=8):
        for name, val in (("max_scale_rate_pct_per_sec",
                           max_scale_rate_pct_per_sec),
                          ("max_pan_rate_pct_per_sec",
                           max_pan_rate_pct_per_sec)):
            if not (isinstance(val, (int, float)) and math.isfinite(val)
                    and val > 0):
                raise ValueError(f"{name} يجب أن يكون موجبًا: {val!r}")
        self.max_scale_rate_pct_per_sec = float(max_scale_rate_pct_per_sec)
        self.max_pan_rate_pct_per_sec = float(max_pan_rate_pct_per_sec)
        self.min_reason_detail_chars = int(min_reason_detail_chars)
        self.min_exception_note_chars = int(min_exception_note_chars)

    def to_dict(self):
        return dict(vars(self))


def _cfg(config):
    if config is None:
        return Q6Config()
    if isinstance(config, Q6Config):
        return config
    if isinstance(config, dict):
        return Q6Config(**config)
    raise ValueError(f"config غير معروف: {type(config)}")


def _num(v, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(float(v)):
        raise ValueError(f"{what} يجب أن يكون رقمًا منتهيًا: {v!r}")
    return float(v)


def _point(v, what):
    if v is None:
        return None
    if not isinstance(v, (list, tuple)) or len(v) != 2:
        raise ValueError(f"{what} يجب [x,y]: {v!r}")
    return [_num(v[0], what + ".x"), _num(v[1], what + ".y")]


def normalize_move(move, index=0):
    """يطبّع حركة واحدة ويتحقق من بنيتها (لا من قواعد Q6 بعد)."""
    if not isinstance(move, dict):
        raise ValueError(f"حركة {index} يجب أن تكون dict")
    kind = str(move.get("kind") or "zoom_pan").strip().lower()
    if kind not in ("zoom", "pan", "reframe", "ken_burns", "zoom_pan"):
        raise ValueError(f"kind مجهول: {kind!r}")
    start = _num(move.get("start", 0.0), "start")
    if "duration" in move and move["duration"] is not None:
        duration = _num(move["duration"], "duration")
    elif "end" in move and move["end"] is not None:
        duration = _num(move["end"], "end") - start
    else:
        raise ValueError(f"حركة {index} بلا duration/end")
    scale_from = _num(move.get("scale_from", 1.0), "scale_from")
    scale_to = _num(move.get("scale_to", scale_from), "scale_to")
    if scale_from <= 0 or scale_to <= 0:
        raise ValueError("scale يجب أن يكون موجبًا")
    easing = str(move.get("easing") or "").strip()
    easing = _EASING_ALIASES.get(easing, easing.lower())
    code = move.get("reason_code")
    if isinstance(code, str):
        code = _REASON_ALIASES.get(code.strip(), code.strip())
    return {
        "id": str(move.get("id") or f"move-{index + 1}"),
        "kind": kind, "start": start, "duration": duration,
        "scale_from": scale_from, "scale_to": scale_to,
        "pan_from": _point(move.get("pan_from"), "pan_from") or [0.5, 0.5],
        "pan_to": _point(move.get("pan_to"), "pan_to") or [0.5, 0.5],
        "subject": _point(move.get("subject"), "subject"),
        "easing": easing or None,
        "reason_code": code or None,
        "reason_detail": (str(move["reason_detail"]).strip()
                          if move.get("reason_detail") else None),
        "exceptions": dict(move.get("exceptions") or {}),
        "source": move.get("source"),
        # ذروات مقاسة من محوّل (غراف/تتبع) تتغلب على التقدير بالمعامل
        "measured_peak_scale_rate_pct_s":
            move.get("measured_peak_scale_rate_pct_s"),
        "measured_peak_pan_rate_pct_s":
            move.get("measured_peak_pan_rate_pct_s"),
    }


def _exception_note(exc, key, cfg):
    """نص مبرر الاستثناء إن كان موثقًا بما يكفي، وإلا None."""
    val = exc.get(key)
    if isinstance(val, dict):
        val = val.get("note")
    if isinstance(val, str) and len(val.strip()) >= cfg.min_exception_note_chars:
        return val.strip()
    return None


def _speed_exception(exc, cfg):
    """تجاوز السرعة لا يُقبل إلا بطلب أسلوبي صريح موثق بالبنية."""
    val = exc.get("speed")
    if isinstance(val, dict) and val.get("stylistic") is True:
        note = val.get("note")
        if isinstance(note, str) \
                and len(note.strip()) >= cfg.min_exception_note_chars:
            return note.strip()
    return None


def check_move(move, config=None, index=0):
    """يفحص حركة واحدة: يرجع سجلها (معدلات/حكم) ومخالفاتها."""
    cfg = _cfg(config)
    m = normalize_move(move, index)
    violations, used_exceptions = [], []

    def viol(code, detail):
        violations.append({"move_id": m["id"], "code": code,
                           "detail": detail})

    d_scale = abs(math.log(m["scale_to"] / m["scale_from"]))
    d_pan = math.hypot(m["pan_to"][0] - m["pan_from"][0],
                       m["pan_to"][1] - m["pan_from"][1])
    has_change = d_scale > 1e-9 or d_pan > 1e-9 \
        or (m["measured_peak_scale_rate_pct_s"] or 0) > 1e-9 \
        or (m["measured_peak_pan_rate_pct_s"] or 0) > 1e-9
    if not has_change:
        viol("empty_move", "لا تغيّر مقياس ولا بان — ليست حركة كاميرا")

    # --- السبب الصريح
    if not m["reason_code"]:
        viol("missing_reason_code",
             "حركة بلا reason_code — تُرفض قبل الرندر (Q6)")
    elif m["reason_code"] not in REASON_CODES:
        viol("unknown_reason_code",
             f"reason_code خارج المفردات: {m['reason_code']!r} "
             f"(المتاح: {sorted(REASON_CODES)})")
    if not m["reason_detail"] \
            or len(m["reason_detail"]) < cfg.min_reason_detail_chars:
        viol("missing_reason_detail",
             "حركة بلا reason_detail نصي صريح — تُرفض قبل الرندر (Q6)")
    elif m["reason_code"] == "other" and len(m["reason_detail"]) < 10:
        viol("missing_reason_detail",
             "reason_code=other يتطلب تفصيلًا ≥10 أحرف")

    # --- easing / snap
    easing = m["easing"]
    is_snap = easing == "snap" or (m["duration"] <= 0 and has_change) \
        or (easing == "hold" and has_change)
    if easing is None:
        viol("missing_easing", "حركة بلا easing معلن — تُرفض (Q6)")
    elif easing not in EASING_PEAK_FACTOR and easing not in FORBIDDEN_EASINGS:
        viol("unknown_easing", f"easing مجهول: {easing!r}")
    elif easing in FORBIDDEN_EASINGS or is_snap:
        note = _exception_note(m["exceptions"], "easing", cfg)
        if note:
            used_exceptions.append({"type": "easing", "note": note,
                                    "easing": easing})
        else:
            viol("forbidden_easing",
                 f"easing={easing or 'snap'} ممنوع (linear/snap) "
                 "بلا استثناء موثق exceptions.easing")

    # --- معدلات السرعة (ذروة لحظية)
    factor = EASING_PEAK_FACTOR.get(easing, 1.0)
    if m["duration"] > 0:
        avg_scale = d_scale / m["duration"] * 100.0
        avg_pan = d_pan / m["duration"] * 100.0
    else:
        avg_scale = avg_pan = float("inf") if has_change else 0.0
    peak_scale = avg_scale * factor
    peak_pan = avg_pan * factor
    if m["measured_peak_scale_rate_pct_s"] is not None:
        peak_scale = max(peak_scale if math.isfinite(peak_scale) else 0.0,
                         _num(m["measured_peak_scale_rate_pct_s"],
                              "measured_peak_scale_rate_pct_s"))
    if m["measured_peak_pan_rate_pct_s"] is not None:
        peak_pan = max(peak_pan if math.isfinite(peak_pan) else 0.0,
                       _num(m["measured_peak_pan_rate_pct_s"],
                            "measured_peak_pan_rate_pct_s"))
    over_scale = peak_scale > cfg.max_scale_rate_pct_per_sec + 1e-9
    over_pan = peak_pan > cfg.max_pan_rate_pct_per_sec + 1e-9
    if over_scale or over_pan:
        note = _speed_exception(m["exceptions"], cfg)
        if note:
            used_exceptions.append({"type": "speed", "note": note,
                                    "peak_scale_rate_pct_s": round(peak_scale, 3),
                                    "peak_pan_rate_pct_s": round(peak_pan, 3)})
        else:
            if over_scale:
                viol("scale_rate_exceeded",
                     f"ذروة معدل المقياس {peak_scale:.2f}%/ث تتجاوز السقف "
                     f"{cfg.max_scale_rate_pct_per_sec}%/ث بلا طلب أسلوبي موثق")
            if over_pan:
                viol("pan_rate_exceeded",
                     f"ذروة معدل البان {peak_pan:.2f}% إطار/ث تتجاوز السقف "
                     f"{cfg.max_pan_rate_pct_per_sec}%/ث بلا طلب أسلوبي موثق")

    # --- قاعدة Ken Burns: نحو الموضوع لا بعيدًا عنه
    ken = None
    if m["kind"] == "ken_burns":
        if m["subject"] is None:
            viol("ken_burns_subject_missing",
                 "Ken Burns بلا subject — لا يمكن فحص «نحو الموضوع»")
        else:
            dist_from = math.hypot(m["pan_from"][0] - m["subject"][0],
                                   m["pan_from"][1] - m["subject"][1])
            dist_to = math.hypot(m["pan_to"][0] - m["subject"][0],
                                 m["pan_to"][1] - m["subject"][1])
            toward = m["scale_to"] > m["scale_from"] + 1e-9 \
                and dist_to <= dist_from + 1e-9
            ken = {"subject": m["subject"],
                   "dist_from": round(dist_from, 4),
                   "dist_to": round(dist_to, 4), "toward_subject": toward}
            if not toward:
                note = _exception_note(m["exceptions"],
                                       "ken_burns_reverse", cfg)
                if note:
                    used_exceptions.append({"type": "ken_burns_reverse",
                                            "note": note})
                else:
                    viol("ken_burns_away_from_subject",
                         "Ken Burns بعيدًا عن الموضوع أو بلا اقتراب "
                         f"(scale {m['scale_from']}→{m['scale_to']}، "
                         f"مسافة {dist_from:.3f}→{dist_to:.3f}) بلا "
                         "استثناء عكس مقصود موثق")

    log = {
        "id": m["id"], "kind": m["kind"], "source": m["source"],
        "start": m["start"], "duration": m["duration"],
        "scale_from": m["scale_from"], "scale_to": m["scale_to"],
        "pan_from": m["pan_from"], "pan_to": m["pan_to"],
        "easing": easing,
        "reason_code": m["reason_code"],
        "reason_label": REASON_CODES.get(m["reason_code"]),
        "reason_detail": m["reason_detail"],
        "avg_scale_rate_pct_s": round(avg_scale, 3)
            if math.isfinite(avg_scale) else None,
        "peak_scale_rate_pct_s": round(peak_scale, 3)
            if math.isfinite(peak_scale) else None,
        "avg_pan_rate_pct_s": round(avg_pan, 3)
            if math.isfinite(avg_pan) else None,
        "peak_pan_rate_pct_s": round(peak_pan, 3)
            if math.isfinite(peak_pan) else None,
        "ken_burns": ken,
        "exceptions_used": used_exceptions,
        "accepted": not violations,
        "violation_codes": [v["code"] for v in violations],
    }
    return log, violations


def check_moves(moves, config=None):
    """فحص قائمة حركات قبل الرندر: تقرير كامل بسجل كل حركة."""
    cfg = _cfg(config)
    logs, violations = [], []
    for i, mv in enumerate(moves or []):
        log, viol = check_move(mv, cfg, i)
        logs.append(log)
        violations.extend(viol)
    return {"version": VERSION, "config": cfg.to_dict(),
            "ok": not violations, "moves": logs,
            "violations": violations,
            "accepted_count": sum(1 for l in logs if l["accepted"]),
            "rejected_count": sum(1 for l in logs if not l["accepted"])}


def assert_pre_render(moves, config=None):
    """بوابة قبل الرندر: ترفع Q6Rejected عند أي مخالفة، وإلا التقرير."""
    report = check_moves(moves, config)
    if not report["ok"]:
        raise Q6Rejected(report)
    return report


# ------------------------------------------------------------ سجل مقروء
def format_log(report):
    lines = ["سجل حركات الزوم والكاميرا Q6 — قبل الرندر",
             f"السقف: مقياس ≤{report['config']['max_scale_rate_pct_per_sec']}%/ث "
             f"(ذروة)، بان ≤{report['config']['max_pan_rate_pct_per_sec']}% إطار/ث",
             f"الحكم الكلي: {'مقبول' if report['ok'] else 'مرفوض'} "
             f"({report['accepted_count']} مقبولة، "
             f"{report['rejected_count']} مرفوضة)", ""]
    for l in report["moves"]:
        lines.append(
            f"[{l['id']}] {l['kind']} عند {l['start']:.2f}ث "
            f"لمدة {l['duration']:.2f}ث"
            + (f" — المصدر: {l['source']}" if l["source"] else ""))
        lines.append(
            f"  السبب: {l['reason_label'] or '— بلا سبب —'}"
            f" ({l['reason_code'] or 'missing'}): "
            f"{l['reason_detail'] or '—'}")
        lines.append(
            f"  مقياس {l['scale_from']:.3f}→{l['scale_to']:.3f}، "
            f"بان {l['pan_from']}→{l['pan_to']}، easing={l['easing']}")
        lines.append(
            f"  معدل مقياس: متوسط {l['avg_scale_rate_pct_s']}%/ث، "
            f"ذروة {l['peak_scale_rate_pct_s']}%/ث | "
            f"بان: متوسط {l['avg_pan_rate_pct_s']}%/ث، "
            f"ذروة {l['peak_pan_rate_pct_s']}%/ث")
        if l["ken_burns"]:
            k = l["ken_burns"]
            lines.append(
                f"  Ken Burns: موضوع {k['subject']}، مسافة مركز "
                f"{k['dist_from']}→{k['dist_to']}، "
                f"{'نحو الموضوع ✓' if k['toward_subject'] else 'بعيدًا عنه ✗'}")
        for e in l["exceptions_used"]:
            lines.append(f"  استثناء موثق ({e['type']}): {e['note']}")
        lines.append(f"  الحكم: {'مقبولة ✓' if l['accepted'] else 'مرفوضة ✗ ' + ', '.join(l['violation_codes'])}")
    if report["violations"]:
        lines += ["", "المخالفات:"]
        lines += [f"  - {v['move_id']}: {v['code']} — {v['detail']}"
                  for v in report["violations"]]
    return "\n".join(lines) + "\n"


def write_log(report, txt_path):
    """يكتب سجلًا نصيًا مقروءًا + JSON بجانبه (نفس الاسم .json)."""
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(format_log(report))
    json_path = os.path.splitext(txt_path)[0] + ".json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    return {"txt": txt_path, "json": json_path}


# ------------------------------------------------------------ محوّلات المسارات القائمة
def _reason_kw(reason_code, reason_detail, exceptions):
    return {"reason_code": reason_code, "reason_detail": reason_detail,
            "exceptions": exceptions or {}}


def moves_from_motion_keyframes(kfs, *, clip_id="clip", width=None,
                                height=None, reason_code=None,
                                reason_detail=None, exceptions=None,
                                subject=None):
    """كي فريمات تحسين-موشن-وكاش [{t,x,y,scale,opacity,ease}] → حركات.

    كل مقطع بين كي فريمين فيه تغيّر scale/x/y حركة مستقلة بسببها
    (نفس السبب المعلن للكليب). x/y بكسل إزاحة مركز: يلزم width/height
    لتحويلها كسور إطار، وإلا خطأ صريح لا تخمين."""
    moves = []
    rows = sorted(kfs or [], key=lambda k: float(k["t"]))
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        s0, s1 = float(a.get("scale", 1.0)), float(b.get("scale", 1.0))
        x0, y0 = float(a.get("x", 0.0)), float(a.get("y", 0.0))
        x1, y1 = float(b.get("x", 0.0)), float(b.get("y", 0.0))
        if abs(s1 - s0) < 1e-9 and abs(x1 - x0) < 1e-9 \
                and abs(y1 - y0) < 1e-9:
            continue
        if (abs(x1 - x0) > 1e-9 or abs(y1 - y0) > 1e-9) \
                and not (width and height):
            raise ValueError("بان بالبكسل في كي فريمات الموشن يحتاج "
                             "width/height لتحويله نسبة إطار")
        moves.append({
            "id": f"{clip_id}-motion-{i + 1}", "kind": "zoom_pan",
            "source": "تحسين-موشن-وكاش:keyframes",
            "start": float(a["t"]), "duration": float(b["t"]) - float(a["t"]),
            "scale_from": s0, "scale_to": s1,
            "pan_from": [0.5 + (x0 / width if width else 0.0),
                         0.5 + (y0 / height if height else 0.0)],
            "pan_to": [0.5 + (x1 / width if width else 0.0),
                       0.5 + (y1 / height if height else 0.0)],
            "easing": a.get("ease", "ease_in_out"),
            "subject": subject,
            **_reason_kw(reason_code, reason_detail, exceptions)})
    return moves


def _load_sibling(filename, mod_name):
    import importlib.util
    path = os.path.join(PARENT, filename)
    spec = importlib.util.spec_from_file_location(mod_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"تعذر تحميل {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def moves_from_graph_curves(curves, *, clip_id="clip", width, height,
                            reason_code=None, reason_detail=None,
                            exceptions=None, subject=None, samples=200):
    """منحنيات رندر-غراف {scale/x/y:{property,points}} → حركات بمقاطع.

    التقييم والسرعة من سحب-قص-وغراف نفسه (لا إعادة اختراع)؛ ذروة
    المعدل مقاسة بعينات كثيفة لكل مقطع. interp=linear في أي خاصية
    متغيرة = easing خطي مرفوض، وhold مع تغيّر = snap مرفوض."""
    g = _load_sibling("سحب-قص-وغراف.py", "q6_graph_model")
    if isinstance(curves, list):
        curves = {c.get("property"): c for c in curves
                  if isinstance(c, dict)}
    curves = {p: g.validate_curve(c) for p, c in (curves or {}).items()
              if p in ("scale", "x", "y") and c}
    if not curves:
        return []
    defaults = {"scale": 1.0, "x": 0.0, "y": 0.0}

    def val(prop, t):
        c = curves.get(prop)
        return g.evaluate_curve(c, t) if c else defaults[prop]

    def vel(prop, t):
        c = curves.get(prop)
        return g.curve_velocity(c, t) if c else 0.0

    breaks = sorted({p["t"] for c in curves.values() for p in c["points"]})
    moves = []
    for i, (t0, t1) in enumerate(zip(breaks, breaks[1:])):
        s0, s1 = val("scale", t0), val("scale", t1)
        x0, x1 = val("x", t0), val("x", t1)
        y0, y1 = val("y", t0), val("y", t1)
        if abs(s1 - s0) < 1e-9 and abs(x1 - x0) < 1e-9 \
                and abs(y1 - y0) < 1e-9:
            continue
        interps = set()
        for prop, (v0, v1) in (("scale", (s0, s1)), ("x", (x0, x1)),
                               ("y", (y0, y1))):
            c = curves.get(prop)
            if c and abs(v1 - v0) > 1e-9:
                for p in c["points"]:
                    if abs(p["t"] - t0) < 1e-9:
                        interps.add(p["interp"])
        easing = ("snap" if "hold" in interps else
                  "linear" if "linear" in interps else "bezier")
        peak_s = peak_p = 0.0
        for j in range(samples + 1):
            t = t0 + (t1 - t0) * j / samples
            sc = val("scale", t)
            if sc > 0:
                peak_s = max(peak_s, abs(vel("scale", t)) / sc * 100.0)
            peak_p = max(peak_p, math.hypot(vel("x", t) / width,
                                            vel("y", t) / height) * 100.0)
        moves.append({
            "id": f"{clip_id}-graph-{i + 1}", "kind": "zoom_pan",
            "source": "رندر-غراف-وسرعة:curves",
            "start": t0, "duration": t1 - t0,
            "scale_from": s0, "scale_to": s1,
            "pan_from": [0.5 + x0 / width, 0.5 + y0 / height],
            "pan_to": [0.5 + x1 / width, 0.5 + y1 / height],
            "easing": easing, "subject": subject,
            "measured_peak_scale_rate_pct_s": round(peak_s, 4),
            "measured_peak_pan_rate_pct_s": round(peak_p, 4),
            **_reason_kw(reason_code, reason_detail, exceptions)})
    return moves


def move_from_autoframe_path(path, *, clip_id="clip", reason_code=None,
                             reason_detail=None, exceptions=None):
    """مسار Auto Frame (plan_follow_path [{t,cx}] أو autoframe_subjects
    [{t,cx,cy}]) → حركة إعادة تأطير واحدة بذروة بان مقاسة من العينات.

    التنعيم في plan_follow_path (متوسط متحرك + حد خطوة) يجعل الموضع
    مستمرًا؛ يُصنف smoothed_follow لا linear، وذروة المعدل المقاسة
    هي الحارس ضد القفز. سبب افتراضي لا يُخترع: بلا reason يُرفض."""
    pts = sorted(path or [], key=lambda p: float(p["t"]))
    if len(pts) < 2:
        return []
    peak_pan = 0.0
    for a, b in zip(pts, pts[1:]):
        dt = float(b["t"]) - float(a["t"])
        if dt <= 0:
            continue
        d = math.hypot(float(b["cx"]) - float(a["cx"]),
                       float(b.get("cy", 0.5)) - float(a.get("cy", 0.5)))
        peak_pan = max(peak_pan, d / dt * 100.0)
    if peak_pan <= 1e-9:
        return []          # مسار ثابت: لا حركة كاميرا أصلًا
    return [{
        "id": f"{clip_id}-autoframe", "kind": "reframe",
        "source": "مميزات-رؤية:plan_follow_path/autoframe",
        "start": float(pts[0]["t"]),
        "duration": float(pts[-1]["t"]) - float(pts[0]["t"]),
        "scale_from": 1.0, "scale_to": 1.0,
        "pan_from": [float(pts[0]["cx"]), float(pts[0].get("cy", 0.5))],
        "pan_to": [float(pts[-1]["cx"]), float(pts[-1].get("cy", 0.5))],
        "easing": "smoothed_follow",
        "measured_peak_pan_rate_pct_s": round(peak_pan, 4),
        **_reason_kw(reason_code, reason_detail, exceptions)}]


def eased_zoompan_expr(duration, fps, push_zoom=0.15):
    """تعبير zoompan ميسّر (smootherstep) بديل الخطي القائم في
    معالجة-تجميد-سواد: z من 1 إلى 1+push بمشتقة صفر عند الطرفين."""
    frames = max(2, int(round(float(duration) * float(fps))))
    u = f"(on/{frames})"
    return f"1+{push_zoom}*({u}*{u}*{u}*({u}*({u}*6-15)+10))"


def move_from_push_last(duration, *, proposal_id="push", kind="push_last",
                        push_zoom=0.15, eased=False, reason_code=None,
                        reason_detail=None, exceptions=None):
    """دفع push_last/title_card في معالجة-تجميد-سواد كما هو قائمًا:
    eased=False يصفه خطيًا كما في الكود الحالي فيُرفض Q6؛ eased=True
    يصفه بعد استبدال التعبير بـeased_zoompan_expr فيُفحص بالسقف."""
    if reason_code is None:
        reason_code = "title_card" if kind == "title_card" else "revive_freeze"
    return [{
        "id": f"{proposal_id}-{kind}", "kind": "zoom",
        "source": "معالجة-تجميد-سواد:push_last/title_card",
        "start": 0.0, "duration": float(duration),
        "scale_from": 1.0, "scale_to": 1.0 + float(push_zoom),
        "easing": "ease_in_out" if eased else "linear",
        **_reason_kw(reason_code, reason_detail, exceptions)}]


def ken_burns_move(subject, duration, *, clip_id="still", zoom_pct=12.0,
                   start_center=(0.5, 0.5), reason_code="ken_burns_still",
                   reason_detail=None, exceptions=None, start=0.0):
    """بناء Ken Burns نحو الموضوع بالبناء: اقتراب مقياس + مركز ينتهي
    عند الموضوع (مقيّدًا داخل الإطار). يبقى خاضعًا لبوابة السقف."""
    subj = _point(subject, "subject")
    end_center = [min(max(subj[0], 0.05), 0.95),
                  min(max(subj[1], 0.05), 0.95)]
    return [{
        "id": f"{clip_id}-ken-burns", "kind": "ken_burns",
        "source": "ken_burns_move",
        "start": float(start), "duration": float(duration),
        "scale_from": 1.0, "scale_to": 1.0 + float(zoom_pct) / 100.0,
        "pan_from": list(start_center), "pan_to": end_center,
        "subject": subj, "easing": "ease_in_out",
        **_reason_kw(reason_code, reason_detail, exceptions)}]


# بوابات قبل الرندر لكل مسار (ترفع Q6Rejected عند الرفض)
def validate_motion_keyframes_pre_render(kfs, config=None, **kw):
    return assert_pre_render(moves_from_motion_keyframes(kfs, **kw), config)


def validate_graph_curves_pre_render(curves, config=None, **kw):
    return assert_pre_render(moves_from_graph_curves(curves, **kw), config)


def validate_autoframe_pre_render(path, config=None, **kw):
    return assert_pre_render(move_from_autoframe_path(path, **kw), config)


def validate_push_last_pre_render(duration, config=None, **kw):
    return assert_pre_render(move_from_push_last(duration, **kw), config)


def validate_ken_burns_pre_render(subject, duration, config=None, **kw):
    return assert_pre_render(ken_burns_move(subject, duration, **kw), config)


if __name__ == "__main__":
    import argparse
    import sys
    p = argparse.ArgumentParser(
        description="بوابة Q6: فحص حركات زوم/بان من JSON قبل الرندر")
    p.add_argument("moves_json", help="ملف JSON: قائمة حركات أو {moves:[...]}")
    p.add_argument("--max-scale-rate", type=float, default=10.0,
                   help="سقف ذروة معدل المقياس %%/ث (افتراضي 10)")
    p.add_argument("--max-pan-rate", type=float, default=12.0)
    p.add_argument("--log", default=None, help="مسار سجل نصي (+JSON بجانبه)")
    a = p.parse_args()
    with open(a.moves_json, encoding="utf-8") as f:
        data = json.load(f)
    moves = data["moves"] if isinstance(data, dict) else data
    report = check_moves(moves, Q6Config(a.max_scale_rate, a.max_pan_rate))
    print(format_log(report), end="")
    if a.log:
        print(write_log(report, a.log))
    sys.exit(0 if report["ok"] else 2)
