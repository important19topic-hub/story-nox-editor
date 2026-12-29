#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""خطة بطاقات مشهد من مرجع معلوم محلي — بند 06-05.

المدخل مرجع يزوّده المشغّل بنفسه محليًا: مقاطع بجمل وتوقيتات
(``segments``) أو تفريغ موقوت نصي (``transcript``)، واختياريًا رابط
مرجع (``reference_url``) يُسجَّل في الناتج فقط — لا يُجلب ولا يُنزَّل
أبدًا (لا استيراد شبكي في هذه الوحدة أصلًا)، فلا تحليل ستايل آلي
ولا تقليد سطحي لمرجع لم يقرأه أحد.

الناتج بطاقات مشهد قابلة للتنفيذ 1:1 مع المقاطع: id/ترتيب/بداية/
نهاية/نص حرفي كما زُوّد/هدف بصري/كابشن مقترح/صوت مقترح، وحالة كل
بطاقة ``pending_human_approval`` دائمًا. الاقتراحات إما من المشغّل
(حقول اختيارية في المقطع) أو مشتقة بقواعد معلنة من نص المقطع نفسه
وتوقيته فقط — بلا اختراع أحداث خارج النص، وبلا تطبيق آلي، وبلا
B-roll مُدرج.

قياس الوقت: ``generation_ms`` مقاس فعليًا حول التحقق والتوليد.
``manual_baseline_ms`` اختياري من المشغّل فقط (قياسه اليدوي هو)؛
بلا قياس يدوي لا مقارنة ولا ادعاء تفوق، ومعه تُعرض الأرقام كما هي
مع تنبيه أن الأساس اليدوي من المشغّل وغير مُتحقق منه هنا.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time

SCHEMA = "story-nox-plan-cards-06/1"
STATUS = "pending_human_approval"

# حدود قصوى معلنة — تُعاد في كل ناتج تحت limits
MAX_SEGMENTS = 500
MAX_TEXT_CHARS = 2000          # لكل مقطع
MAX_SUGGESTION_CHARS = 500     # هدف بصري/صوت من المشغّل
MAX_CAPTION_CHARS = 120
MAX_TITLE_CHARS = 300
MAX_URL_CHARS = 2048
MAX_START_S = 86400.0          # 24 ساعة
MAX_DURATION_S = 3600.0        # ساعة للمقطع الواحد
MAX_MANUAL_BASELINE_MS = 7 * 24 * 3600 * 1000.0
CAPTION_MAX_WORDS = 7          # كابشن مقترح مشتق: أول 7 كلمات كحد أقصى
EXCERPT_CHARS = 60             # مقتطف النص داخل الهدف البصري المشتق

LIMITS = {
    "max_segments": MAX_SEGMENTS,
    "max_text_chars_per_segment": MAX_TEXT_CHARS,
    "max_suggestion_chars": MAX_SUGGESTION_CHARS,
    "max_caption_chars": MAX_CAPTION_CHARS,
    "max_title_chars": MAX_TITLE_CHARS,
    "max_url_chars": MAX_URL_CHARS,
    "max_start_s": MAX_START_S,
    "max_duration_s_per_segment": MAX_DURATION_S,
    "caption_max_words_derived": CAPTION_MAX_WORDS,
}

_TOP_KEYS = {"segments", "transcript", "reference_url", "reference_title",
             "manual_baseline_ms"}
_SEG_KEYS = {"start_s", "end_s", "text",
             "visual_goal", "caption", "audio"}
# مفاتيح تُرفض صراحة أينما ظهرت في الحمولة العليا (لا نشر/حذف/مدفوع/
# اعتماد ذاتي/تطبيق آلي/جلب) بدل تجاهلها صامتًا
_FORBIDDEN = frozenset({
    "publish", "delete", "paid", "approve", "approved",
    "final_approval", "auto_delete", "auto_apply", "apply",
    "broll", "b_roll", "fetch", "download", "command", "shell",
    "status"})

_URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)
# سطر تفريغ موقوت: [بداية-نهاية] نص | بداية-نهاية نص
# التوقيت ثوانٍ عشرية أو MM:SS(.mmm) أو HH:MM:SS(.mmm)
_T = r"(?:\d+(?:\.\d+)?|\d{1,2}:\d{2}(?:\.\d+)?|\d{1,2}:\d{2}:\d{2}(?:\.\d+)?)"
_LINE_RE = re.compile(
    r"^\[?\s*(" + _T + r")\s*[-–]\s*(" + _T + r")\s*\]?\s+(.+)$")


class PlanError(ValueError):
    """رفض صريح لمدخل فاسد — لا بطاقات جزئية ولا إصلاح صامت."""


def _num(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not math.isfinite(float(value)):
        raise PlanError(f"{label} يجب أن يكون رقمًا منتهيًا: {value!r}")
    return float(value)


def _opt_text(value, label, cap):
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise PlanError(f"{label} نص غير فارغ إن حُضّر")
    value = value.strip()
    if len(value) > cap:
        raise PlanError(f"{label} يتجاوز الحد المعلن {cap} حرفًا "
                        f"({len(value)})")
    return value


def _parse_time(token, line_no):
    parts = token.split(":")
    try:
        if len(parts) == 1:
            return float(parts[0])
        if len(parts) == 2:
            minutes, seconds = int(parts[0]), float(parts[1])
        else:
            minutes = int(parts[0]) * 60 + int(parts[1])
            seconds = float(parts[2])
    except ValueError:
        raise PlanError(f"سطر التفريغ {line_no}: توقيت فاسد {token!r}")
    if seconds >= 60:
        raise PlanError(f"سطر التفريغ {line_no}: ثوانٍ ≥60 في {token!r}")
    return minutes * 60 + seconds


def parse_transcript(transcript):
    """تفريغ موقوت نصي ← مقاطع. كل سطر غير فارغ يجب أن يطابق
    «[بداية-نهاية] نص» حرفيًا؛ سطر فاسد = رفض برقم السطر."""
    if not isinstance(transcript, str) or not transcript.strip():
        raise PlanError("transcript نص غير فارغ")
    segments = []
    for line_no, raw in enumerate(transcript.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        m = _LINE_RE.match(line)
        if not m:
            raise PlanError(
                f"سطر التفريغ {line_no} لا يطابق «[بداية-نهاية] نص»: "
                f"{line[:80]!r}")
        segments.append({
            "start_s": _parse_time(m.group(1), line_no),
            "end_s": _parse_time(m.group(2), line_no),
            "text": m.group(3).strip()})
    if not segments:
        raise PlanError("transcript بلا أسطر موقوتة")
    return segments


def _validate_segments(raw):
    if not isinstance(raw, list) or not raw:
        raise PlanError("segments قائمة غير فارغة من المقاطع الموقوتة")
    if len(raw) > MAX_SEGMENTS:
        raise PlanError(f"عدد المقاطع {len(raw)} يتجاوز الحد المعلن "
                        f"{MAX_SEGMENTS}")
    segments, prev_end = [], None
    for i, seg in enumerate(raw, 1):
        if not isinstance(seg, dict):
            raise PlanError(f"المقطع {i} يجب أن يكون كائنًا")
        bad = sorted(k for k in _FORBIDDEN if seg.get(k))
        if bad:
            raise PlanError(f"المقطع {i}: مفاتيح محظورة {bad} "
                            f"(لا اعتماد/تطبيق/نشر من هذا المسار)")
        unknown = sorted(set(seg) - _SEG_KEYS)
        if unknown:
            raise PlanError(f"المقطع {i}: مفاتيح غير معروفة {unknown} "
                            f"(المسموح: {sorted(_SEG_KEYS)})")
        for key in ("start_s", "end_s", "text"):
            if key not in seg:
                raise PlanError(f"المقطع {i}: {key} إلزامي")
        start = _num(seg["start_s"], f"المقطع {i} start_s")
        end = _num(seg["end_s"], f"المقطع {i} end_s")
        text = seg["text"]
        if not isinstance(text, str) or not text.strip():
            raise PlanError(f"المقطع {i}: text غير فارغ إلزامي")
        text = text.strip()
        if len(text) > MAX_TEXT_CHARS:
            raise PlanError(f"المقطع {i}: النص {len(text)} حرفًا يتجاوز "
                            f"الحد المعلن {MAX_TEXT_CHARS}")
        if start < 0 or start > MAX_START_S:
            raise PlanError(f"المقطع {i}: start_s={start} خارج "
                            f"[0, {MAX_START_S:g}]")
        if end <= start:
            raise PlanError(f"المقطع {i}: end_s ({end}) يجب أن يكون "
                            f"بعد start_s ({start})")
        if end - start > MAX_DURATION_S:
            raise PlanError(f"المقطع {i}: المدة {end - start:g}ث تتجاوز "
                            f"الحد المعلن {MAX_DURATION_S:g}ث")
        if prev_end is not None and start < prev_end:
            raise PlanError(
                f"المقطع {i}: start_s ({start}) يتداخل/يسبق نهاية "
                f"المقطع السابق ({prev_end}) — التوقيتات متزايدة "
                f"غير متداخلة إلزاميًا")
        prev_end = end
        segments.append({
            "start_s": start, "end_s": end, "text": text,
            "visual_goal": _opt_text(seg.get("visual_goal"),
                                     f"المقطع {i} visual_goal",
                                     MAX_SUGGESTION_CHARS),
            "caption": _opt_text(seg.get("caption"),
                                 f"المقطع {i} caption",
                                 MAX_CAPTION_CHARS),
            "audio": _opt_text(seg.get("audio"),
                               f"المقطع {i} audio",
                               MAX_SUGGESTION_CHARS)})
    return segments


def _derived_caption(text):
    words = text.split()
    if len(words) <= CAPTION_MAX_WORDS:
        return text
    return " ".join(words[:CAPTION_MAX_WORDS]) + "…"


def _derived_visual(seg):
    excerpt = seg["text"][:EXCERPT_CHARS]
    if len(seg["text"]) > EXCERPT_CHARS:
        excerpt += "…"
    return (f"إبقاء لقطة المشهد الأصلي عند {seg['start_s']:.3f}–"
            f"{seg['end_s']:.3f}ث وإبراز النص كما هو دون حدث مضاف "
            f"أو B-roll مُدرج: «{excerpt}»")


def _derived_audio(seg):
    if "؟" in seg["text"] or "?" in seg["text"]:
        return ("إبقاء صوت الراوي الأصلي كما هو؛ وقفة قصيرة مقترحة "
                "بعد علامة الاستفهام قبل البطاقة التالية — بلا طبقة "
                "مضافة")
    if seg["end_s"] - seg["start_s"] < 1.0:
        return ("إبقاء صوت الراوي الأصلي كما هو؛ بطاقة قصيرة — "
                "لا مؤثر مقترح")
    return ("إبقاء صوت الراوي الأصلي كما هو؛ لا موسيقى ولا طبقة "
            "هواء مستمرة مقترحة")


def _card(order, seg):
    sources = {}
    visual = seg["visual_goal"]
    sources["visual_goal"] = "operator" if visual else "derived_from_text"
    if not visual:
        visual = _derived_visual(seg)
    caption = seg["caption"]
    sources["caption_suggestion"] = "operator" if caption \
        else "derived_from_text"
    if not caption:
        caption = _derived_caption(seg["text"])
    audio = seg["audio"]
    sources["audio_suggestion"] = "operator" if audio \
        else "derived_from_text"
    if not audio:
        audio = _derived_audio(seg)
    return {
        "id": f"card-{order:03d}",
        "order": order,
        "start_s": seg["start_s"],
        "end_s": seg["end_s"],
        "duration_s": round(seg["end_s"] - seg["start_s"], 3),
        "text": seg["text"],
        "visual_goal": visual,
        "caption_suggestion": caption,
        "audio_suggestion": audio,
        "suggestion_sources": sources,
        "status": STATUS,
    }


def generate_plan(payload):
    """حمولة بيانات فقط ← خطة بطاقات. أي فساد = PlanError صريح.

    {segments:[{start_s,end_s,text,visual_goal?,caption?,audio?}]}
    أو {transcript:"[0.0-2.5] نص\\n..."} — واحد منهما فقط.
    اختياري: reference_url (يُسجل فقط، لا يُجلب أبدًا)،
    reference_title، manual_baseline_ms (قياس المشغّل اليدوي)."""
    t0 = time.perf_counter()
    if not isinstance(payload, dict):
        raise PlanError("الحمولة يجب أن تكون كائن JSON")
    bad = sorted(k for k in _FORBIDDEN if payload.get(k))
    if bad:
        raise PlanError(f"مفاتيح محظورة في هذا المسار (لا نشر/حذف/"
                        f"مدفوع/اعتماد ذاتي/تطبيق آلي/جلب): {bad}")
    unknown = sorted(set(payload) - _TOP_KEYS)
    if unknown:
        raise PlanError(f"مفاتيح غير معروفة: {unknown} "
                        f"(المسموح: {sorted(_TOP_KEYS)})")
    has_segments = payload.get("segments") is not None
    has_transcript = payload.get("transcript") is not None
    if has_segments == has_transcript:
        raise PlanError("مرّر segments أو transcript، واحدًا منهما فقط")
    raw = parse_transcript(payload["transcript"]) if has_transcript \
        else payload["segments"]
    segments = _validate_segments(raw)

    url = payload.get("reference_url")
    if url is not None:
        if not isinstance(url, str) or len(url) > MAX_URL_CHARS \
                or not _URL_RE.match(url.strip()):
            raise PlanError("reference_url رابط http(s) صالح الشكل "
                            f"(≤{MAX_URL_CHARS} حرفًا) إن حُضّر — "
                            "يُسجل فقط ولا يُجلب")
        url = url.strip()
    title = _opt_text(payload.get("reference_title"),
                      "reference_title", MAX_TITLE_CHARS)
    manual = payload.get("manual_baseline_ms")
    if manual is not None:
        manual = _num(manual, "manual_baseline_ms")
        if manual <= 0 or manual > MAX_MANUAL_BASELINE_MS:
            raise PlanError("manual_baseline_ms موجب ضمن حد معلن "
                            f"(≤{MAX_MANUAL_BASELINE_MS:g})")

    cards = [_card(i, seg) for i, seg in enumerate(segments, 1)]
    generation_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    if manual is None:
        comparison = None
        timing_note = ("لا مقارنة ولا ادعاء تفوق: لم يزوّد المشغّل "
                       "قياس خطة يدوية (manual_baseline_ms)")
    else:
        comparison = {
            "manual_baseline_ms": manual,
            "generation_ms": generation_ms,
            "manual_to_generation_ratio": round(
                manual / generation_ms, 3) if generation_ms > 0 else None,
            "basis": "أساس يدوي من المشغّل فقط، غير مُتحقق منه هنا؛ "
                     "النسبة حساب على الرقمين لا حكم جودة"}
        timing_note = "المقارنة على قياس يدوي زوّده المشغّل فقط"
    fingerprint = hashlib.sha256(json.dumps(
        {"segments": [{k: s[k] for k in ("start_s", "end_s", "text")}
                      for s in segments],
         "reference_url": url},
        ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    return {
        "ok": True,
        "schema": SCHEMA,
        "plan_fingerprint": fingerprint,
        "reference": {
            "url": url,
            "title": title,
            "url_fetched": False,
            "fetch_policy": "الرابط يُسجل فقط؛ لا جلب شبكي ولا تنزيل "
                            "ولا تحليل ستايل آلي في هذا المسار"},
        "card_count": len(cards),
        "total_span_s": {"start_s": cards[0]["start_s"],
                         "end_s": cards[-1]["end_s"]},
        "cards": cards,
        "timing": {
            "generation_ms": generation_ms,
            "manual_baseline_ms": manual,
            "comparison": comparison,
            "note": timing_note},
        "limits": dict(LIMITS),
        "safeguards": {
            "status": STATUS,
            "auto_apply": False,
            "broll_inserted": False,
            "events_invented_outside_text": False,
            "note": "بطاقات اقتراح باعتماد بشري فقط؛ النص حرفي كما "
                    "زوّده المشغّل والاقتراحات من النص/المشغّل فقط"},
    }
