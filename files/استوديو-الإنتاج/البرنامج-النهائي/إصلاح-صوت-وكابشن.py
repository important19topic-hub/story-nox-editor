#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
إصلاح-صوت-وكابشن — وحدة قابلة للدمج في برنامج.py (جولة إصلاح كل المشاكل، وحدة ب)
================================================================================
ثلاثة إصلاحات مستقلة، بلا تعديل أي ملف قائم، بلا متصفح/ثري دي/نشر/مدفوع:

1) فحص قبلي قبل الرندر — فخ «مسار مؤثرات وحده يسقط السرد»:
   المشغّل الموحّد (دمج-موحد/أ/مشغّل-موحد.py، stage_render) يعكس صوت الخام
   ضمنيًا فقط إن غاب أي مسار صوت غير مكتوم فيه كليبات. فمشروع فيه SFX فقط
   يُسقط سرد الخام كله بصمت وقد تنجح البوابات لأن المؤثر مسموع.
   هنا: رصد بالثواني المكشوفة لكل كليب فيديو (تغطية جزئية محسوبة بالفترات،
   لا مطابقة بداية فقط كما في جولة أ) ثم إصلاح بإضافة صوت صريح للفترات
   المكشوفة فقط، أو حجب صريح (block) قبل أي رندر.

2) محاذاة كابشن صوتية بالطاقة/الصمت (تطوير caption_align.py من جولة ب):
   VAD تكيفي + برمجة ديناميكية تضع حدود الكلمات في وديان الطاقة/الصمت.
   طول الكلمة (حروفها) لا يدخل الحساب إطلاقًا — لا تناسب مقنّع.
   كلمات موقوتة من تفريغ محلي تُحترم كما هي بعد إصلاح رتابة معلَّم.

3) كابشن طبقي قابل للإطفاء (تطوير إصلاحات-ج.py من جولة ج):
   الماستر بلا كابشن يُحفظ كما هو (نسخ بايتات، لا إعادة ترميز)، ونسخة
   بكابشن تُبنى بتركيب طبقة PNG فوقه والصوت منسوخ stream-copy.
   حلّال مواضع يمسح شبكة مرشحين ويقيس التصادم بالبكسل مع العوائق
   (وجه/جرافيك/B-roll)؛ يضمن 0px إن وُجد موضع نظيف، ويصرّح بالرقم
   إن استحال بدل ادعاء الصفر. إطفاء الكابشن = استخدام الماستر نفسه.

الاعتماد: ffmpeg/ffprobe محلي + numpy + Pillow. لا شبكة.
أسماء الدوال إنجليزية صريحة عمدًا لتسهيل الدمج والبحث في برنامج.py.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_sibling(name, filename):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# Q2: كل قيم جرافيك الكابشن من ملف design-tokens.json الواحد
# (مطابقة للقيم الموزعة سابقًا؛ لا تغيير بصري افتراضي).
_design = _load_sibling("design_tokens_q2", "توكنات-تصميم-Q2.py")
TOKENS = _design.load_design_tokens()
_CAP = TOKENS["caption"]
_SAFE = TOKENS["safe_margins"]
_FONT = TOKENS["fonts"]
_COLORS = TOKENS["colors"]
SAMPLE_RATE = 16000
ENERGY_HOP_SECONDS = 0.010
ENERGY_WINDOW_SECONDS = 0.025
COVERAGE_TOLERANCE_SECONDS = 0.05
SILENCE_GAIN_DB = -60.0          # كسب بهذا القدر أو أقل = صمت مقصود، لا سقوط


class NarrationDropBlocked(RuntimeError):
    """يُرفع في وضع block: الرندر محجوب لأن السرد سيسقط صامتًا."""

    def __init__(self, report: dict):
        self.report = report
        super().__init__(
            "فحص قبلي: مسار صوت موجود وكليبات فيديو مكشوفة صوتًا بمقدار "
            f"{report['uncovered_narration_seconds']}ث — الرندر محجوب قبل أن "
            "يسقط السرد بصمت (استخدم mode='fix' للإصلاح الصريح)")


def _run(cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} فشل:\n{r.stderr[-1600:]}")
    return r


# ============================================================================
# 1) الفحص القبلي: رصد سقوط السرد وإصلاحه/حجبه قبل الرندر
# ============================================================================
def project_to_dict(project) -> dict:
    """يقبل dict مشروع موحّد أو كائن UnifiedProject (له to_dict)."""
    if isinstance(project, dict):
        return copy.deepcopy(project)
    if hasattr(project, "to_dict"):
        return project.to_dict()
    raise TypeError("المشروع يجب أن يكون dict أو كائنًا له to_dict()")


def _clip_length(clip: dict) -> float:
    if clip.get("duration") is not None:
        return float(clip["duration"])
    if clip.get("source_out") is not None:
        return float(clip["source_out"]) - float(clip.get("source_in") or 0)
    return 0.0


def _clip_interval(clip: dict) -> tuple[float, float]:
    start = float(clip.get("timeline_start") or 0)
    return start, start + _clip_length(clip)


def probe_source_has_audio_stream(path: str) -> bool | None:
    """True/False إن وُجد الملف، None إن تعذر الفحص (مفقود) — لا تخمين صامت."""
    if not path or not os.path.isfile(path):
        return None
    r = _run(["ffprobe", "-v", "error", "-select_streams", "a",
              "-show_entries", "stream=index", "-of", "csv=p=0", path],
             check=False)
    if r.returncode != 0:
        return None
    return bool(r.stdout.strip())


def explicit_audio_coverage(video_clip: dict, audio_clips: list[dict]):
    """فترات التايملاين التي يغطيها صوت صريح من نفس مصدر كليب الفيديو
    وبنفس إزاحة المصدر (timeline_start - source_in متطابقة ضمن التسامح).
    صوت من نفس الملف لكن مزاح زمنيًا لا يغطي السرد في موضعه الصحيح."""
    v_start, v_end = _clip_interval(video_clip)
    v_offset = v_start - float(video_clip.get("source_in") or 0)
    covered = []
    for a in audio_clips:
        if a.get("source") != video_clip.get("source"):
            continue
        a_start, a_end = _clip_interval(a)
        a_offset = a_start - float(a.get("source_in") or 0)
        if abs(a_offset - v_offset) > COVERAGE_TOLERANCE_SECONDS:
            continue
        lo, hi = max(v_start, a_start), min(v_end, a_end)
        if hi - lo > 1e-6:
            covered.append((lo, hi))
    return sorted(covered)


def uncovered_intervals(start: float, end: float, covered: list) -> list:
    """المتمم الحسابي للفترات المغطاة داخل [start, end]."""
    gaps, cursor = [], start
    for lo, hi in sorted(covered):
        if lo > cursor + 1e-6:
            gaps.append((cursor, min(lo, end)))
        cursor = max(cursor, hi)
        if cursor >= end - 1e-6:
            break
    if cursor < end - 1e-6:
        gaps.append((cursor, end))
    return [(round(a, 3), round(b, 3)) for a, b in gaps if b - a > 1e-6]


def analyze_narration_drop_risk(project, base_dir: str | None = None) -> dict:
    """يرصد خطر سقوط سرد الخام قبل الرندر، بالثواني المكشوفة لكل كليب.

    قاعدة المشغّل حرفيًا: العكس الضمني يعمل فقط إن غاب أي مسار صوت
    غير مكتوم فيه كليبات. لذلك الخطر = (يوجد مسار صوت فعّال) و
    (يوجد كليب فيديو ظاهر غير مغطى صوتًا صريحًا من مصدره).
    إعفاءات صريحة: كليب مكتوم/كسبه ≤ -60dB (صمت مقصود)، مصدر بلا
    مسار صوت أصلًا (عند إعطاء base_dir وفحص ffprobe فعلي)، وكليب
    مفصول صوته عمدًا (house_spec.audio_unlinked): صوته كليبه
    الحقيقي المستقل وحده ولو قُصّ/نُقل/حُذف، فلا يُعاد تجسيده هنا.
    وجود مفصول وحده يجعل مكشوف غير المفصول خطرًا حتى بلا مسار
    صوت فعّال، لأن العكس الضمني ممنوع عنه أصلًا في مسارَي الرندر.
    """
    proj = project_to_dict(project)
    _unlinked_raw = (proj.get("house_spec") or {}).get("audio_unlinked") \
        if isinstance(proj.get("house_spec"), dict) else None
    unlinked_ids = set(_unlinked_raw) if isinstance(
        _unlinked_raw, dict) else set(_unlinked_raw or [])
    tracks = (proj.get("timeline") or {}).get("tracks") or []
    audio_tracks = [t for t in tracks if t.get("kind") == "audio"
                    and not t.get("muted") and t.get("clips")]
    audio_clips = [c for t in audio_tracks for c in t["clips"]
                   if c.get("kind") == "audio"]
    per_clip, total_uncovered, assumptions = [], 0.0, []
    covers_any = False
    for t in tracks:
        if t.get("kind") != "video" or t.get("hidden"):
            continue
        for c in t.get("clips") or []:
            if c.get("kind") != "video":
                continue
            start, end = _clip_interval(c)
            entry = {"clip_id": c.get("id"), "source": c.get("source"),
                     "timeline_start": round(start, 3),
                     "timeline_end": round(end, 3),
                     "duration": round(end - start, 3),
                     "uncovered_intervals": [], "uncovered_seconds": 0.0,
                     "exempt": None}
            if c.get("id") in unlinked_ids:
                entry["exempt"] = ("صوت مفصول عمدًا (audio_unlinked) — "
                                   "كليبه الحقيقي المستقل وحده")
                per_clip.append(entry); continue
            if c.get("muted") or float(c.get("gain_db") or 0) <= SILENCE_GAIN_DB:
                entry["exempt"] = "صمت مقصود (muted أو gain_db ≤ -60)"
                per_clip.append(entry); continue
            if base_dir is not None:
                src = c.get("source") or ""
                path = src if os.path.isabs(src) else os.path.join(base_dir, src)
                has_audio = probe_source_has_audio_stream(path)
                if has_audio is False:
                    entry["exempt"] = "المصدر بلا مسار صوت أصلًا (ffprobe)"
                    per_clip.append(entry); continue
                if has_audio is None:
                    assumptions.append(
                        f"{c.get('id')}: تعذر فحص صوت المصدر {src!r} — "
                        "افترضنا وجود سرد (الاحتياط ضد السقوط الصامت)")
            if audio_tracks or unlinked_ids:
                # بلا مسار صوت ولا مفصول: العكس الضمني يغطي الكل؛
                # مع مفصول لا عكس شامل، فالمكشوف خطر يُجسَّد صراحة
                covered = explicit_audio_coverage(c, audio_clips)
                covers_any = covers_any or bool(covered)
                gaps = uncovered_intervals(start, end, covered)
                entry["uncovered_intervals"] = [list(g) for g in gaps]
                entry["uncovered_seconds"] = round(sum(b - a for a, b in gaps), 3)
                total_uncovered += entry["uncovered_seconds"]
            per_clip.append(entry)
    risk = bool((audio_tracks or unlinked_ids)
                and total_uncovered > COVERAGE_TOLERANCE_SECONDS)
    return {
        "narration_drop_risk": risk,
        "sfx_only_trap": bool(risk and audio_clips and not covers_any),
        "audio_unlinked": sorted(unlinked_ids),
        "active_audio_tracks": [t.get("id") for t in audio_tracks],
        "audio_clips": len(audio_clips),
        "video_clips": len(per_clip),
        "uncovered_narration_seconds": round(total_uncovered, 3),
        "uncovered_video_clips": [e["clip_id"] for e in per_clip
                                  if e["uncovered_seconds"] > 0],
        "per_clip": per_clip,
        "assumptions": assumptions,
        "explanation": (
            "مسار صوت فعّال موجود وكليبات فيديو مكشوفة: المشغّل لن يعكس "
            "صوت الخام، فيسقط السرد بصمت وتبقى المؤثرات وحدها مسموعة"
            if risk else
            "لا خطر: إما لا مسار صوت فعّال (عكس ضمني يغطي الخام) أو كل "
            "فيديو مغطى صوتًا صريحًا أو معفى صراحة"),
    }


def fix_narration_drop(project, base_dir: str | None = None):
    """يصلح بإضافة كليبات صوت صريحة للفترات المكشوفة فقط (لا تكرار لما
    هو مغطى)، بنفس المصدر/الإزاحة/الكسب، على مسار «صوت-سرد-مصلح».
    يرجع (مشروع_مصلح_dict, تقرير_قبل, تقرير_بعد, كليبات_مضافة)."""
    proj = project_to_dict(project)
    before = analyze_narration_drop_risk(proj, base_dir=base_dir)
    if not before["narration_drop_risk"]:
        return proj, before, before, []
    tracks = proj["timeline"]["tracks"]
    by_id = {c.get("id"): c for t in tracks for c in t.get("clips") or []}
    used_ids = set(by_id)
    added = []
    for entry in before["per_clip"]:
        if not entry["uncovered_intervals"]:
            continue
        v = by_id[entry["clip_id"]]
        v_start, _ = _clip_interval(v)
        v_source_in = float(v.get("source_in") or 0)
        for i, (gap_start, gap_end) in enumerate(entry["uncovered_intervals"]):
            cid = f"صوت-سرد-مصلح-{v.get('id')}-{i + 1}"
            while cid in used_ids:
                cid += "-x"
            used_ids.add(cid)
            src_in = v_source_in + (gap_start - v_start)
            added.append({
                "id": cid, "kind": "audio", "source": v.get("source"),
                "timeline_start": round(gap_start, 3),
                "source_in": round(src_in, 3),
                "source_out": round(src_in + (gap_end - gap_start), 3),
                "duration": round(gap_end - gap_start, 3),
                "text": "", "opacity": 1.0,
                "gain_db": v.get("gain_db", 0.0), "scale": 1.0})
    if added:
        tracks.append({"id": "صوت-سرد-مصلح", "kind": "audio", "z_order": 0,
                       "muted": False, "hidden": False, "clips": added})
    after = analyze_narration_drop_risk(proj, base_dir=base_dir)
    if after["narration_drop_risk"]:   # لا إصلاح ناقص يمر بصمت
        raise RuntimeError(f"الإصلاح لم يغلق الخطر: {after}")
    return proj, before, after, added


def preflight_before_render(project, mode: str = "fix",
                            base_dir: str | None = None):
    """بوابة ما قبل الرندر. mode: fix=أصلح وأعد المشروع، block=احجب
    برفع NarrationDropBlocked، report=أعد كما هو مع التقرير فقط.
    يرجع (مشروع_dict_جاهز_للرندر, تقرير) والتقرير فيه before/after."""
    if mode not in ("fix", "block", "report"):
        raise ValueError(f"mode غير معروف: {mode!r} (fix/block/report)")
    if mode == "fix":
        fixed, before, after, added = fix_narration_drop(project, base_dir)
        return fixed, {"mode": mode, "ok": not after["narration_drop_risk"],
                       "before": before, "after": after,
                       "added_audio_clips": [c["id"] for c in added]}
    report = analyze_narration_drop_risk(project, base_dir=base_dir)
    if mode == "block" and report["narration_drop_risk"]:
        raise NarrationDropBlocked(report)
    return project_to_dict(project), {
        "mode": mode, "ok": not report["narration_drop_risk"],
        "before": report, "after": report, "added_audio_clips": []}


def write_preflight_fixed_project(src_json: str, dst_json: str,
                                  mode: str = "fix",
                                  base_dir: str | None = None) -> dict:
    """لدمج برنامج.py: اقرأ مشروع JSON، افحص/أصلح/احجب، اكتب الناتج.
    في وضع block عند الخطر لا يُكتب ملف ويُرفع NarrationDropBlocked."""
    with open(src_json, encoding="utf-8") as f:
        proj = json.load(f)
    fixed, report = preflight_before_render(
        proj, mode=mode,
        base_dir=base_dir or os.path.dirname(os.path.abspath(src_json)))
    os.makedirs(os.path.dirname(os.path.abspath(dst_json)), exist_ok=True)
    tmp = dst_json + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(fixed, f, ensure_ascii=False, indent=1)
    os.replace(tmp, dst_json)
    report["written"] = os.path.abspath(dst_json)
    return report


# ============================================================================
# 2) محاذاة كابشن صوتية بالطاقة/الصمت — أسماء صريحة، بلا تناسب طول كلمة
# ============================================================================
def decode_audio_mono_16k(path: str) -> np.ndarray:
    """فك أي صوت/فيديو إلى mono float32 عند 16kHz عبر ffmpeg المحلي."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
         "-ar", str(SAMPLE_RATE), "-f", "f32le", "-"], capture_output=True)
    if p.returncode != 0 or len(p.stdout) < SAMPLE_RATE // 2:
        raise ValueError(f"تعذر فك الصوت من {path}: "
                         f"{p.stderr.decode(errors='replace')[:300]}")
    return np.frombuffer(p.stdout, dtype=np.float32).copy()


def compute_energy_and_voiced_probability(samples: np.ndarray):
    """RMS dBFS واحتمال تصويت لكل فريم 10ms، بعتبة تكيفية من أرضية الضجيج
    (المئوي 15) لا بعتبة ثابتة تنكسر مع مستوى تسجيل مختلف."""
    hop = int(SAMPLE_RATE * ENERGY_HOP_SECONDS)
    win = int(SAMPLE_RATE * ENERGY_WINDOW_SECONDS)
    n = max(1, (len(samples) - win) // hop + 1)
    idx = np.arange(n)[:, None] * hop + np.arange(win)[None, :]
    frames = samples[np.minimum(idx, len(samples) - 1)]
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    floor = float(np.percentile(db, 15))
    peak = float(np.percentile(db, 97))
    threshold = min(floor + 9.0, floor + 0.45 * max(peak - floor, 1.0))
    voiced = 1.0 / (1.0 + np.exp(-(db - threshold) / 2.5))
    if peak < -50.0:
        # صمت رقمي/شبه صمت: لا مدى ديناميكيًا فالعتبة التكيفية تخدع —
        # ذروة تحت -50dBFS ليست كلامًا قابلًا للمحاذاة بأي حال
        voiced = np.zeros_like(voiced)
    return db, voiced, {"noise_floor_db": round(floor, 2),
                        "peak_db": round(peak, 2),
                        "vad_threshold_db": round(threshold, 2)}


def detect_speech_segments(voiced: np.ndarray, min_gap=0.18, min_dur=0.12):
    """مقاطع كلام بهستيريسيس: بدء عند احتمال >0.6 وإنهاء عند <0.35،
    دمج فجوات أقصر من min_gap، وحذف مقاطع أقصر من min_dur."""
    hop = ENERGY_HOP_SECONDS
    segs, start = [], None
    for i, v in enumerate(voiced):
        if start is None and v > 0.6:
            start = i
        elif start is not None and v < 0.35:
            segs.append([start, i]); start = None
    if start is not None:
        segs.append([start, len(voiced)])
    merged = []
    for s in segs:
        if merged and (s[0] - merged[-1][1]) * hop < min_gap:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    return [[round(a * hop, 3), round(b * hop, 3)] for a, b in merged
            if (b - a) * hop >= min_dur]


def align_words_by_energy_and_silence(words: list[str], voiced: np.ndarray,
                                      boundary: np.ndarray | None = None):
    """محاذاة قسرية DP: كل كلمة 80ms..1.4s بخطوة 20ms.
    الكلفة = مدة شاذة حول (إجمالي الكلام/عدد الكلمات — من الصوت نفسه،
    لا من حروف الكلمة) + طاقة الحدّين (نفضّل وادي/صمت) − مكافأة تغطية
    تصويت داخل الكلمة + عقوبة تخطي كلام بين الكلمات وابتلاع صمت داخلها.
    كلام غير كافٍ = خطأ صريح بدل اختراع توقيت."""
    hop = ENERGY_HOP_SECONDS
    if boundary is None:
        boundary = voiced
    n, w = len(voiced), len(words)
    if w == 0:
        raise ValueError("لا كلمات للمحاذاة")
    total_voiced = float(voiced.sum())
    if total_voiced < w * 3:
        raise ValueError(f"كلام غير كافٍ للمحاذاة: {total_voiced * hop:.2f}s "
                         f"مُصوِّتة لـ{w} كلمة — أوقف بدل اختراع توقيت")
    expected = max(7.0, total_voiced / w)
    step = 2
    durations = list(range(8, 141, step))
    prefix = np.concatenate([[0.0], np.cumsum(voiced)])
    INF = 1e18
    grid = list(range(0, n + 1, step))
    if grid[-1] != n:
        grid.append(n)
    grid_index = {t: i for i, t in enumerate(grid)}
    dp_prev = np.full(len(grid), INF); dp_prev[0] = 0.0
    back = []
    gap_weight = 2.2
    for wi in range(w):
        best_val = np.full(len(grid), INF)
        best_prev = np.zeros(len(grid), dtype=int)
        run_min, run_p = INF, 0
        for i, t in enumerate(grid):
            val = dp_prev[i] - gap_weight * prefix[t]
            if val < run_min:
                run_min, run_p = val, i
            best_val[i] = run_min + gap_weight * prefix[t]; best_prev[i] = run_p
        dp_cur = np.full(len(grid), INF)
        bk = [None] * len(grid)
        for si, s in enumerate(grid):
            if best_val[si] >= INF / 2 or s >= n:
                continue
            bnd_start = 2.4 * float(boundary[min(s, n - 1)]) if wi > 0 else 0.0
            for d in durations:
                e = s + d
                if e > n:
                    break
                ei = grid_index.get(e)
                if ei is None:
                    continue
                inside = prefix[e] - prefix[s]
                dur_pen = 1.1 * (math.log(d / expected) ** 2) * expected / 10.0
                bnd_end = 2.4 * float(boundary[min(e, n - 1)]) if wi < w - 1 else 0.0
                silence_inside = 0.55 * (d - inside)
                cost = (best_val[si] + bnd_start + bnd_end + dur_pen
                        + silence_inside - 1.15 * inside)
                if cost < dp_cur[ei]:
                    dp_cur[ei] = cost; bk[ei] = (s, int(best_prev[si]))
        back.append(bk); dp_prev = dp_cur
    finals = dp_prev + gap_weight * (prefix[n] - prefix[np.array(grid)])
    ei = int(np.argmin(finals))
    if not np.isfinite(finals[ei]) or back[-1][ei] is None:
        raise ValueError("فشلت المحاذاة: لا مسار صالح — الصوت أقصر من الكلمات")
    spans = []
    for wi in range(w - 1, -1, -1):
        s, pi = back[wi][ei]
        spans.append((s, grid[ei])); ei = pi
    spans.reverse()
    out = []
    for word, (s, e) in zip(words, spans):
        inside = voiced[s:e]
        conf = float(np.clip(inside.mean() if len(inside) else 0, 0, 1))
        out.append({"word": word, "start": round(s * hop, 3),
                    "end": round(e * hop, 3), "confidence": round(conf, 3),
                    "source": "energy_silence_dp"})
    return out


def load_timed_words_from_transcript(path: str) -> list[dict]:
    """كلمات موقوتة من تفريغ محلي ({words:[...]} أو Whisper segments أو
    قائمة): التوقيت يُحترم كما هو، يُصلح التداخل فقط ويُعلَّم الإصلاح."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    raw = []
    if isinstance(data, dict) and "segments" in data:
        for seg in data["segments"]:
            raw += seg.get("words") or []
    elif isinstance(data, dict):
        raw = data.get("words") or []
    elif isinstance(data, list):
        raw = data
    words, repaired, prev_end = [], 0, 0.0
    for r in raw:
        text = str(r.get("word") or r.get("text") or "").strip()
        if not text:
            continue
        s, e = float(r["start"]), float(r["end"])
        if s < prev_end:
            s = prev_end; repaired += 1
        if e <= s:
            e = s + 0.08; repaired += 1
        words.append({"word": text, "start": round(s, 3), "end": round(e, 3),
                      "confidence": round(float(r.get(
                          "probability", r.get("confidence", 1.0))), 3),
                      "source": "timed_transcript"})
        prev_end = e
    if not words:
        raise ValueError(f"لا كلمات موقوتة في {path}")
    if repaired:
        words[0]["repairs"] = repaired
    return words


def align_caption_words_acoustically(audio_path=None, script_text=None,
                                    timed_words_path=None):
    """الواجهة الموحدة: كلمات موقوتة إن وُجدت (مع تحقق متقاطع بالطاقة)،
    وإلا محاذاة طاقة/صمت على نص السكربت. يرجع (words, meta) والمصدر
    معلَّم في كل كلمة — لا ادعاء توقيت حقيقي لما ليس كذلك."""
    meta = {}
    if timed_words_path:
        words = load_timed_words_from_transcript(timed_words_path)
        meta["method"] = "timed_transcript"
        if audio_path:
            _, voiced, vad = compute_energy_and_voiced_probability(
                decode_audio_mono_16k(audio_path))
            meta["vad"] = vad
            meta["speech_segments"] = detect_speech_segments(voiced)
            hits = []
            for wd in words:
                a = int(wd["start"] / ENERGY_HOP_SECONDS)
                b = max(int(wd["end"] / ENERGY_HOP_SECONDS), a + 1)
                hits.append(float(voiced[a:b].mean()) if a < len(voiced) else 0.0)
            meta["timed_words_mean_voiced"] = round(float(np.mean(hits)), 3)
        return words, meta
    if not audio_path or not script_text:
        raise ValueError("يلزم إما timed_words_path أو (audio_path + script_text)")
    samples = decode_audio_mono_16k(audio_path)
    db, voiced, vad = compute_energy_and_voiced_probability(samples)
    meta.update({"method": "energy_silence_dp", "vad": vad,
                 "audio_duration": round(len(samples) / SAMPLE_RATE, 3),
                 "speech_segments": detect_speech_segments(voiced)})
    lo, hi = vad["noise_floor_db"] + 4.0, vad["peak_db"]
    boundary = np.clip((db - lo) / max(hi - lo, 1.0), 0, 1)
    # **صدمة** تبقى في الكلمة ليلتقطها التجميع shock؛ لا تؤثر في المحاذاة
    words = align_words_by_energy_and_silence(
        script_text.split(), voiced, boundary)
    return words, meta


def group_words_into_caption_events(words, max_words=3, max_dur=2.4,
                                    max_gap=0.45):
    """تجميع الكلمات الموقوتة أحداثَ كابشن (افتراضي ≤3 كلمات، بوابة القناة).
    كلمة بصيغة **صدمة** في السكربت تُعلَّم shock وتُجرَّد من العلامتين."""
    events, cur = [], []

    def flush():
        if cur:
            events.append({
                "start": cur[0]["start"], "end": cur[-1]["end"],
                "text": " ".join(w["word"].replace("**", "") for w in cur),
                "shock": any("**" in w["word"] for w in cur),
                "words": [dict(w) for w in cur]})
    for wd in words:
        if cur and (len(cur) >= max_words
                    or wd["end"] - cur[0]["start"] > max_dur
                    or wd["start"] - cur[-1]["end"] > max_gap):
            flush(); cur = []
        cur.append(wd)
    flush()
    return events


def proportional_timing_baseline(words_text, duration):
    """خط أساس التناسب القديم — للمقارنة الرقمية في الاختبارات فقط،
    لا يُستخدم لإنتاج كابشن أبدًا."""
    weights = [max(1, len(w)) for w in words_text]
    total, t, out = sum(weights), 0.0, []
    for w, wt in zip(words_text, weights):
        d = duration * wt / total
        out.append({"word": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return out


# ============================================================================
# 3) كابشن طبقي قابل للإطفاء: ماستر بلا كابشن + نسخة بكابشن، تصادم مقاس
# ============================================================================
def rectangle_overlap_area_px(a, b) -> int:
    """مساحة تقاطع مستطيلين [x,y,w,h] بالبكسل المربع."""
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return int(x * y)


def measure_caption_collision(events, obstacles) -> dict:
    """قياس تصادم أحداث موضوعة (فيها box) مع العوائق النشطة زمنيًا."""
    per_event, worst = [], 0
    for ev in events:
        active = [o for o in obstacles
                  if o["start"] < ev["end"] and ev["start"] < o["end"]]
        hits = {o["name"]: rectangle_overlap_area_px(ev["box"], o["box"])
                for o in active}
        hits = {k: v for k, v in hits.items() if v > 0}
        total = sum(hits.values())
        worst = max(worst, total)
        per_event.append({"text": ev["text"], "start": ev["start"],
                          "end": ev["end"], "box": ev["box"],
                          "overlap_px": total, "collides_with": hits})
    return {"max_overlap_px": worst,
            "total_overlap_px": sum(e["overlap_px"] for e in per_event),
            "per_event": per_event}


def solve_caption_layer_positions(
        events, obstacles,
        width=_CAP["reference_width_px"], height=_CAP["reference_height_px"],
        default_cy_ratio=_design.ratio(TOKENS, "default_cy_ratio"),
        safe_top=_SAFE["caption_safe_top_px"],
        safe_bottom=_SAFE["caption_safe_bottom_px"]):
    """لكل حدث: امسح مرشحي (مقياس × مركز Y كل 20px) واختر الأقل تصادمًا
    ثم الأقرب للافتراضي السفلي. التصادم يهيمن على الكلفة بمعامل ضخم،
    فيُختار 0px متى وُجد؛ إن استحال يُعاد الرقم الحقيقي في overlap_px
    ولا يُدّعى الصفر. العائق: {name,start,end,box:[x,y,w,h]}."""
    default_cy = int(height * default_cy_ratio)
    placed = []
    for ev in events:
        active = [o for o in obstacles
                  if o["start"] < ev["end"] and ev["start"] < o["end"]]
        best = None
        for scale in _CAP["candidate_scales"]:
            bw = int(ev.get("w", round(width * _design.ratio(TOKENS, "box_width_ratio"))) * scale)
            bh = int(ev.get("h", round(height * _design.ratio(TOKENS, "box_height_ratio"))) * scale)
            cy = safe_top + bh // 2
            while cy <= height - safe_bottom - bh // 2:
                box = [(width - bw) // 2, cy - bh // 2, bw, bh]
                ov = sum(rectangle_overlap_area_px(box, o["box"])
                         for o in active)
                cost = ov * 10000 + abs(cy - default_cy) * 0.35 \
                    + (1 - scale) * 900
                if best is None or cost < best[0]:
                    best = (cost, box, scale, ov)
                cy += _CAP["scan_step_px"]
        if best is None:
            raise ValueError(f"لا موضع داخل منطقة الأمان لحدث {ev['text']!r}")
        _, box, scale, ov = best
        placed.append({**ev, "box": box, "scale": scale, "overlap_px": ov,
                       "moved_from_default":
                           abs(box[1] + box[3] // 2 - default_cy)
                           > _CAP["moved_from_default_threshold_px"]})
    return placed


def find_arabic_font() -> str:
    """فونت عربي أصلي: مكتبة ملحقات Story Nox أولًا، ثم Noto Kufi النظامي."""
    candidates = [
        os.path.join(HERE, *item["relative_to_program"])
        if "relative_to_program" in item else item["absolute"]
        for item in _FONT["arabic_font_candidates"]
    ]
    for c in candidates:
        if os.path.isfile(os.path.normpath(c)):
            return os.path.normpath(c)
    raise FileNotFoundError("لا فونت عربي متاح (Almarai/Noto Kufi)")


def render_caption_layer_pngs(events, outdir, font_path=None):
    """PNG شفاف لكل حدث بمقاس صندوقه المحلول؛ أحمر لكلمة الصدمة فقط."""
    from PIL import Image, ImageDraw, ImageFont
    font_path = font_path or find_arabic_font()
    os.makedirs(outdir, exist_ok=True)
    paths = []
    for i, ev in enumerate(events):
        bw, bh = ev["box"][2], ev["box"][3]
        img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, bw - 1, bh - 1],
                            radius=TOKENS["radii"]["caption_box_px"],
                            fill=tuple(_COLORS["caption_box_fill_rgba"]))
        size = int(_FONT["caption_size_px"] * ev.get("scale", 1.0))
        font = ImageFont.truetype(font_path, size)
        while size > _FONT["caption_min_size_px"] and \
                d.textlength(ev["text"], font=font) > \
                bw - TOKENS["spacing"]["caption_text_inset_total_px"]:
            size -= _FONT["caption_size_step_px"]
            font = ImageFont.truetype(font_path, size)
        color = _design.hex_to_rgba(
            _COLORS["caption_shock"] if ev.get("shock")
            else _COLORS["caption_text"])
        d.text((bw // 2, bh // 2), ev["text"], font=font, fill=color,
               anchor="mm", direction="rtl", language="ar")
        p = os.path.join(outdir, f"كابشن-طبقة-{i:02d}.png")
        img.save(p); paths.append(p)
    return paths


def _ass_time(t):
    cs = int(round(t * 100)); h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _srt_time(t, comma=True):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{',' if comma else '.'}{ms:03d}"


def write_caption_sidecars(events, ass_path, srt_path, vtt_path=None,
                           width=_CAP["reference_width_px"],
                           height=_CAP["reference_height_px"]):
    """ASS بمواضع الحلّال نفسها + SRT/VTT — الكابشن طبقة جانبية قابلة
    للإطفاء حتى دون النسخة المحروقة."""
    ass = ["[Script Info]", "ScriptType: v4.00+",
           f"PlayResX: {width}", f"PlayResY: {height}",
           "[V4+ Styles]",
           "Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,"
           "BackColour,Bold,Alignment,MarginL,MarginR,MarginV,Encoding",
           f"Style: Default,{_FONT['caption_family']},"
           f"{_FONT['caption_size_px']},{_CAP['ass_primary_colour']},"
           f"{_CAP['ass_outline_colour']},{_CAP['ass_back_colour']},"
           f"{_CAP['ass_bold']},{_CAP['ass_alignment']},"
           f"{_SAFE['ass_margin_l_px']},{_SAFE['ass_margin_r_px']},"
           f"{_SAFE['ass_margin_v_px']},{_CAP['ass_encoding']}",
           "[Events]",
           "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,"
           "Effect,Text"]
    srt, vtt = [], ["WEBVTT", ""]
    for i, ev in enumerate(events, 1):
        x = ev["box"][0] + ev["box"][2] // 2
        y = ev["box"][1] + ev["box"][3] // 2
        ass.append(f"Dialogue: 0,{_ass_time(ev['start'])},"
                   f"{_ass_time(ev['end'])},Default,,0,0,0,,"
                   f"{{\\an5\\pos({x},{y})}}{ev['text']}")
        srt += [str(i),
                f"{_srt_time(ev['start'])} --> {_srt_time(ev['end'])}",
                ev["text"], ""]
        vtt += [f"{_srt_time(ev['start'], False)} --> "
                f"{_srt_time(ev['end'], False)}", ev["text"], ""]
    for path, text in ((ass_path, "\n".join(ass) + "\n"),
                       (srt_path, "\n".join(srt))):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    if vtt_path:
        with open(vtt_path, "w", encoding="utf-8") as f:
            f.write("\n".join(vtt))
    return {"ass": ass_path, "srt": srt_path, "vtt": vtt_path}


def probe_video(path: str) -> dict:
    r = _run(["ffprobe", "-v", "error", "-show_entries",
              "stream=codec_type,width,height,r_frame_rate:format=duration",
              "-of", "json", path])
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = (v.get("r_frame_rate") or "24/1").split("/")
    return {"width": v["width"], "height": v["height"],
            "fps": round(float(num) / max(float(den), 1), 3),
            "duration": round(float(d["format"]["duration"]), 3),
            "has_audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def burn_caption_layer_over_master(master_path, events, out_path,
                                   font_path=None, crf=18, preset="medium"):
    """تركيب طبقة الكابشن فوق الماستر؛ الصوت stream-copy بلا إعادة ترميز،
    والماستر نفسه لا يُلمس — الإطفاء يبقى ممكنًا دائمًا بالرجوع إليه."""
    if not events:
        raise ValueError("لا أحداث كابشن للتركيب")
    png_dir = os.path.splitext(out_path)[0] + "-طبقة"
    pngs = render_caption_layer_pngs(events, png_dir, font_path)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", master_path]
    for p in pngs:
        cmd += ["-i", p]
    chain, label = [], "[0:v]"
    for i, ev in enumerate(events):
        nxt = f"[v{i + 1}]"
        chain.append(
            f"{label}[{i + 1}:v]overlay={ev['box'][0]}:{ev['box'][1]}:"
            f"enable='between(t,{ev['start']:.3f},{ev['end']:.3f})'{nxt}")
        label = nxt
    cmd += ["-filter_complex", ";".join(chain), "-map", label,
            "-map", "0:a?", "-c:v", "libx264", "-preset", preset,
            "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "copy",
            "-movflags", "+faststart", out_path]
    _run(cmd)
    return {"captioned": out_path, "layer_pngs": pngs, "layer_dir": png_dir}


def _frame_at(path, t, width, height):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", path,
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    arr = np.frombuffer(p.stdout, dtype=np.uint8)
    if arr.size < width * height * 3:
        raise RuntimeError(f"تعذر استخراج إطار {t}ث من {path}")
    return arr[:width * height * 3].reshape(height, width, 3).astype(np.int16)


def measure_master_vs_captioned(master_path, captioned_path, events):
    """برهان بكسل: داخل صندوق الكابشن أثناء حدث يجب أن يختلف، وخارجه
    يجب أن يطابق تقريبًا (فرق ترميز فقط) — أي الكابشن طبقة لا تعديل أصل."""
    info = probe_video(master_path)
    w, h = info["width"], info["height"]
    ev = events[len(events) // 2]
    t = (ev["start"] + ev["end"]) / 2
    a = _frame_at(master_path, t, w, h)
    b = _frame_at(captioned_path, t, w, h)
    diff = np.abs(a - b).mean(axis=2)
    x, y, bw, bh = ev["box"]
    inside = float(diff[y:y + bh, x:x + bw].mean())
    mask = np.ones((h, w), dtype=bool); mask[y:y + bh, x:x + bw] = False
    outside = float(diff[mask].mean())
    return {"probe_time": round(t, 3), "event_text": ev["text"],
            "mean_abs_diff_inside_caption_box": round(inside, 3),
            "mean_abs_diff_outside_caption_box": round(outside, 3)}


def export_master_and_captioned(master_source, events, obstacles, out_dir,
                                font_path=None):
    """الناتج الكامل القابل للإطفاء:
    ماستر-بلا-كابشن.mp4 (نسخ بايتات المصدر حرفيًا) +
    نهائي-بكابشن-طبقي.mp4 (طبقة فوق الماستر) + ASS/SRT/VTT جانبية +
    تقرير تصادم مقاس وبرهان بكسل وبصمة الماستر."""
    os.makedirs(out_dir, exist_ok=True)
    info = probe_video(master_source)
    placed = solve_caption_layer_positions(
        events, obstacles, width=info["width"], height=info["height"])
    collision = measure_caption_collision(placed, obstacles)
    master = os.path.join(out_dir, "ماستر-بلا-كابشن.mp4")
    if os.path.abspath(master) != os.path.abspath(master_source):
        shutil.copyfile(master_source, master)
    captioned = os.path.join(out_dir, "نهائي-بكابشن-طبقي.mp4")
    burn = burn_caption_layer_over_master(master, placed, captioned, font_path)
    sidecars = write_caption_sidecars(
        placed, os.path.join(out_dir, "كابشن-طبقي.ass"),
        os.path.join(out_dir, "كابشن-طبقي.srt"),
        os.path.join(out_dir, "كابشن-طبقي.vtt"),
        width=info["width"], height=info["height"])
    with open(master, "rb") as _f2_file:
        digest = hashlib.sha256(_f2_file.read()).hexdigest()
    with open(master_source, "rb") as _f2_file:
        src_digest = hashlib.sha256(_f2_file.read()).hexdigest()
    return {
        "master_no_caption": master,
        "captioned": captioned,
        "sidecars": sidecars,
        "layer_pngs": burn["layer_pngs"],
        "events": placed,
        "collision": collision,
        "max_overlap_px": collision["max_overlap_px"],
        "master_sha256": digest,
        "master_is_byte_identical_to_source": digest == src_digest,
        "pixel_proof": measure_master_vs_captioned(master, captioned, placed),
        "video": info,
        "captioned_video": probe_video(captioned),
    }


# ============================================================================
# CLI صغير للفحص اليدوي (الدمج الحقيقي عبر الدوال أعلاه)
# ============================================================================
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="إصلاح صوت وكابشن — وحدة ب")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("فحص-قبلي", aliases=["preflight"])
    p.add_argument("project"); p.add_argument("--mode", default="fix",
                                              choices=["fix", "block", "report"])
    p.add_argument("--out", default=None, help="كتابة المشروع المصلح هنا")
    p = sub.add_parser("محاذاة", aliases=["align"])
    p.add_argument("--audio"); p.add_argument("--script")
    p.add_argument("--timed"); p.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    cmd = {"preflight": "فحص-قبلي", "align": "محاذاة"}.get(args.cmd, args.cmd)
    try:
        if cmd == "فحص-قبلي":
            if args.out:
                report = write_preflight_fixed_project(
                    args.project, args.out, mode=args.mode)
            else:
                with open(args.project, encoding="utf-8") as f:
                    _, report = preflight_before_render(
                        json.load(f), mode=args.mode,
                        base_dir=os.path.dirname(os.path.abspath(args.project)))
            print(json.dumps(report, ensure_ascii=False, indent=1))
            return 0 if report["ok"] else 1
        words, meta = align_caption_words_acoustically(
            audio_path=args.audio, script_text=args.script,
            timed_words_path=args.timed)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"meta": meta, "words": words}, f,
                      ensure_ascii=False, indent=1)
        print(json.dumps({"method": meta["method"], "words": len(words),
                          "out": args.out}, ensure_ascii=False))
        return 0
    except NarrationDropBlocked as e:
        print(json.dumps({"ok": False, "blocked": True, "report": e.report},
                         ensure_ascii=False, indent=1))
        return 1
    except (ValueError, FileNotFoundError) as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
