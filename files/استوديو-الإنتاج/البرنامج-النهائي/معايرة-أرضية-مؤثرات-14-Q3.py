#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
معايرة مقاسة لأرضية مؤثرات 14 وعتبات فجوة Q3 — مقترح فقط applied=False
======================================================================
السؤال: هل أرضية السماع المقترحة SFX_AUDIBLE_FLOOR_LUFS=-38.0 في
بوابات-تصدير-08-14-15.py مناسبة مع بقية ثوابت 14/Q3 المقترحة
(سقف -28، مؤثر أخفض من الحوار بـ12 على الأقل، فجوة قصوى 18، رفع
واحد أقصاه +6، ونسبة حوار/سرير Q3 لا تقل عن 12)؟

الطريقة: خلطات مولّدة معلومة ببذور ثابتة — حوار اصطناعي شبيه بالسرد
(توافقيات بمقاطع) مضبوط بالقياس على -16 LUFS، ومؤثرات ثلاثة الأنواع
(ضربة منخفضة thump، هبّة ضجيج noise، نقرة عالية tick) مضبوطة
بالقياس على مستويات متدرجة، في سياقين: فوق الحوار، وفي وقفة راوٍ
مع نغمة غرفة مولّدة -55 LUFS. القياس بأدوات المشروع القائمة حرفيًا:
gates.measure_lufs / sfx_suggestion / evaluate_sfx، وstems.extract_stems،
وQ3 evaluate_export / measure_stereo_centering. مؤشر الحجب الوحيد
المضاف هنا حسابي شفاف: نسبة طاقة المؤثر إلى الحوار داخل نطاقه
الترددي ونافذته الزمنية (band SNR) وزيادة طاقة النطاق في المكس —
وكيل قياس لا سماع بشري.

النتيجة مقترح موثق بانتظار تأكيد المستخدم: لا تُغيَّر أي قيمة
افتراضية هنا ولا في بوابات التصدير، وكل اقتراح applied=False.
حدود صادقة: عينات مولّدة لا صوت راوٍ حقيقي، لا سماع بشري ولا فحص
هاتف ولا مستوى تشغيل معروف، فالأرضية المطلقة وحدها لا تثبت سماعًا.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE_RATE = 48000
DIALOGUE_TARGET_LUFS = -16.0       # هدف المشروع القائم audio.TARGET_LUFS
ROOM_TONE_LUFS = -55.0             # نغمة غرفة مولّدة معلنة لسياق الوقفة
SFX_DURATION_S = 0.4
DIALOGUE_DURATION_S = 6.0
PAUSE = (2.8, 3.7)                 # وقفة الراوي في سياق الوقفة
OVERLAP_PLACEMENTS_S = (1.0, 2.5, 4.0)
PAUSE_PLACEMENT_S = 3.0
# نطاق طاقة كل نوع مؤثر لحساب وكيل الحجب (معلن، لا عتبة حكم)
SFX_BANDS_HZ = {"thump": (30, 140), "noise": (500, 6000),
                "tick": (2500, 5000)}
REPORT_TXT = "معايرة-أرضية-مؤثرات-14-Q3.txt"
REPORT_JSON = "معايرة-أرضية-مؤثرات-14-Q3.json"
THRESHOLDS_STATUS = "proposed_unconfirmed_awaiting_user_confirmation"


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gates = _load("calib_gates_081415", "بوابات-تصدير-08-14-15.py")
stems_mod = _load("calib_stems", "stems-حوار-سرير.py")
q3 = _load("calib_q3", "تقرير-علو-Q3.py")


# ------------------------------------------------------------------ إشارات
def _write_wav(path, x):
    """كتابة ستيريو 16-bit (قناتان متساويتان: حوار/مؤثر متمركز)."""
    pcm = (np.clip(x, -0.99, 0.99) * 32767).astype("<i2")
    stereo = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(stereo.tobytes())


def _dialogue_raw(pause=None, seed=7):
    """حوار اصطناعي: توافقيات أساسي ~105Hz بمقاطع واحتكاك خفيف."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(DIALOGUE_DURATION_S * SAMPLE_RATE)) / SAMPLE_RATE
    f0 = 105 + 18 * np.sin(2 * np.pi * 0.35 * t) \
        + 8 * np.sin(2 * np.pi * 1.7 * t)
    phase = np.cumsum(2 * np.pi * f0 / SAMPLE_RATE)
    x = np.zeros_like(t)
    for k, amp in [(1, 1.0), (2, .55), (3, .38), (4, .30), (6, .20),
                   (8, .14), (11, .10), (15, .07), (20, .05)]:
        x += amp * np.sin(k * phase + rng.uniform(0, 6.28))
    env = np.zeros_like(t)
    pos = 0.15
    while pos < DIALOGUE_DURATION_S - 0.2:
        length = rng.uniform(.14, .30)
        i0, i1 = int(pos * SAMPLE_RATE), int((pos + length) * SAMPLE_RATE)
        env[i0:i1] = np.maximum(env[i0:i1], np.hanning(i1 - i0) ** 0.7)
        pos += length + rng.uniform(.04, .16)
    if pause:
        env[int(pause[0] * SAMPLE_RATE):int(pause[1] * SAMPLE_RATE)] = 0
    noise = rng.standard_normal(len(t))
    noise = np.convolve(noise, np.ones(24) / 24, mode="same")
    x = x * env + 0.12 * noise * env
    return x / np.max(np.abs(x)) * 0.5


def _sfx_raw(kind, seed=11):
    t = np.arange(int(SFX_DURATION_S * SAMPLE_RATE)) / SAMPLE_RATE
    if kind == "thump":
        x = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 14) \
            + 0.4 * np.sin(2 * np.pi * 110 * t) * np.exp(-t * 20)
    elif kind == "noise":
        rng = np.random.default_rng(seed)
        n = rng.standard_normal(len(t))
        n = np.convolve(n, np.ones(6) / 6, mode="same")
        x = n * np.exp(-t * 7) * np.minimum(1, t * 40)
    elif kind == "tick":
        x = np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 18)
    else:
        raise ValueError(f"نوع مؤثر مجهول: {kind}")
    return x / np.max(np.abs(x)) * 0.5


def _bed_raw(seed=3):
    """سرير ضجيج مرشح مستمر 6ث لفحص نسبة Q3."""
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(int(DIALOGUE_DURATION_S * SAMPLE_RATE))
    x = np.convolve(x, np.ones(16) / 16, mode="same")
    return x / np.max(np.abs(x)) * 0.5


def _normalize(path, x, target_lufs):
    """ضبط إشارة على LUFS مستهدف بقياس gates.measure_lufs تكراريًا.
    يعيد (الإشارة المضبوطة، القياس الفعلي الأخير)."""
    measured = None
    for _ in range(4):
        _write_wav(path, x)
        measured = gates.measure_lufs(path)
        if not measured or measured.get("lufs") is None:
            raise RuntimeError(f"تعذر قياس LUFS أثناء الضبط: {path}")
        err = target_lufs - measured["lufs"]
        if abs(err) < 0.02:
            break
        x = x * 10 ** (err / 20.0)
    _write_wav(path, x)
    return x, gates.measure_lufs(path)


def _band_energy(x, lo, hi):
    spectrum = np.fft.rfft(x * np.hanning(len(x)))
    freqs = np.fft.rfftfreq(len(x), 1 / SAMPLE_RATE)
    mask = (freqs >= lo) & (freqs <= hi)
    return float(np.sum(np.abs(spectrum[mask]) ** 2))


def _masking_proxy(dialogue, sfx, kind, placements):
    """وسيط band SNR وزيادة طاقة النطاق عبر مواضع وضع معلومة.
    وكيل حسابي من الإشارتين المعلومتين، لا حكم سماع."""
    lo, hi = SFX_BANDS_HZ[kind]
    e_sfx = _band_energy(sfx, lo, hi)
    snrs, increments, broadband = [], [], []
    for start in placements:
        i0 = int(start * SAMPLE_RATE)
        seg = dialogue[i0:i0 + len(sfx)]
        e_dlg = _band_energy(seg, lo, hi)
        if e_dlg <= 0 or np.sum(seg ** 2) <= 0:
            continue
        ratio = e_sfx / e_dlg
        snrs.append(10 * math.log10(ratio))
        increments.append(10 * math.log10(1 + ratio))
        broadband.append(10 * math.log10(
            float(np.sum(sfx ** 2)) / float(np.sum(seg ** 2))))
    if not snrs:
        return {"band_snr_db_median": None,
                "band_energy_increment_db_median": None,
                "broadband_window_snr_db_median": None,
                "placements_s": list(placements)}
    return {
        "band_hz": [lo, hi],
        "band_snr_db_median": round(float(np.median(snrs)), 2),
        "band_snr_db_by_placement": [round(v, 2) for v in snrs],
        "band_energy_increment_db_median":
            round(float(np.median(increments)), 2),
        "broadband_window_snr_db_median":
            round(float(np.median(broadband)), 2),
        "placements_s": list(placements),
    }


# ------------------------------------------------------- مقترح الأرضية
def proposed_effective_floor_lufs(dialogue_lufs, consts=None):
    """الأرضية الفعالة المقترحة (غير مطبقة): أكبر قيمتين — الأرضية
    المطلقة الحالية -38، وحد الفجوة القصوى dialogue-18 — مسقوفة
    بسقف حجب الحوار نفسه. عند حوار -16 تعطي -34 لا -38، وعند حوار
    -20 أو أخفت تبقى -38 كما هي."""
    consts = consts or gates.sfx_constants({})[0]
    floor = consts["sfx_audible_floor_lufs"]["value"]
    ceiling = min(consts["sfx_ceiling_lufs"]["value"],
                  dialogue_lufs
                  - consts["sfx_below_dialogue_db"]["value"])
    gap_bound = dialogue_lufs - consts["sfx_max_gap_db"]["value"]
    return round(min(ceiling, max(floor, gap_bound)), 2)


def proposed_suggestion(dialogue_lufs, sfx_lufs, consts=None):
    """اقتراح رفع نحو الأرضية الفعالة المقترحة — applied=False دائمًا،
    ولا يغيّر gates.sfx_suggestion ولا أي افتراضي."""
    consts = consts or gates.sfx_constants({})[0]
    ceiling = min(consts["sfx_ceiling_lufs"]["value"],
                  dialogue_lufs
                  - consts["sfx_below_dialogue_db"]["value"])
    floor = proposed_effective_floor_lufs(dialogue_lufs, consts)
    max_raise = consts["sfx_max_raise_db"]["value"]
    out = {"dialogue_lufs": dialogue_lufs, "sfx_lufs": sfx_lufs,
           "gap_db": round(dialogue_lufs - sfx_lufs, 2),
           "proposed_effective_floor_lufs": floor,
           "ceiling_lufs": round(ceiling, 2),
           "applied": False, "pending_review": True}
    if sfx_lufs > ceiling:
        out.update(status="too_loud_masks_dialogue_risk",
                   suggested_gain_db=round(ceiling - sfx_lufs, 2))
    elif sfx_lufs < floor:
        need = floor - sfx_lufs
        gain = min(need, max_raise)
        out.update(status="too_quiet",
                   suggested_gain_db=round(gain, 2),
                   reaches_proposed_floor=bool(gain >= need - 1e-9),
                   shortfall_db=round(max(0.0, need - gain), 2))
    else:
        out.update(status="within_proposed_floor_and_ceiling",
                   suggested_gain_db=0.0,
                   reaches_proposed_floor=True, shortfall_db=0.0)
    out["resulting_lufs_if_applied"] = round(
        sfx_lufs + out["suggested_gain_db"], 2)
    out["resulting_gap_db_if_applied"] = round(
        dialogue_lufs - out["resulting_lufs_if_applied"], 2)
    return out


def suggestion_grid(dialogue_levels=(-24.0, -20.0, -16.0, -14.0),
                    sfx_levels=tuple(float(v) for v in range(-46, -23, 2))):
    """شبكة منطق الاقتراح الحالي مقابل المقترح بأرقام exact:
    أين يحكم الحالي too_quiet باقتراح رفع صفر/سالب، وأين يبلغ
    الأرضية -38 وتبقى الفجوة فوق القصوى 18؟"""
    consts, errs = gates.sfx_constants({})
    assert not errs
    rows, incoherent, floor_but_gap = [], [], []
    proposed_bad = []
    for dlg in dialogue_levels:
        for sfx in sfx_levels:
            cur = gates.sfx_suggestion(dlg, sfx, consts)
            prop = proposed_suggestion(dlg, sfx, consts)
            row = {"dialogue_lufs": dlg, "sfx_lufs": sfx,
                   "current": cur, "proposed": prop}
            rows.append(row)
            if cur["status"] == "too_quiet" \
                    and cur["suggested_gain_db"] <= 0:
                incoherent.append(
                    {"dialogue_lufs": dlg, "sfx_lufs": sfx,
                     "gap_db": cur["gap_db"],
                     "suggested_gain_db": cur["suggested_gain_db"]})
            if cur["status"] == "too_quiet" and cur.get("reaches_floor") \
                    and dlg - cur["resulting_lufs_if_applied"] \
                    > consts["sfx_max_gap_db"]["value"]:
                floor_but_gap.append(
                    {"dialogue_lufs": dlg, "sfx_lufs": sfx,
                     "resulting_lufs_if_applied":
                         cur["resulting_lufs_if_applied"],
                     "resulting_gap_db":
                         round(dlg - cur["resulting_lufs_if_applied"], 2)})
            if prop["status"] == "too_quiet" \
                    and prop["suggested_gain_db"] <= 0:
                proposed_bad.append(row)
    return {
        "constants": consts,
        "rows": rows,
        "current_too_quiet_with_nonpositive_gain": incoherent,
        "current_reaches_floor_but_gap_still_above_max": floor_but_gap,
        "proposed_too_quiet_with_nonpositive_gain_count":
            len(proposed_bad),
        "proposed_floor_by_dialogue_lufs": {
            str(d): proposed_effective_floor_lufs(d, consts)
            for d in dialogue_levels},
    }


# ------------------------------------------------------------------ خلطات
def _clip(cid, source, start, dur):
    return {"id": cid, "kind": "audio", "source": source,
            "timeline_start": start, "source_in": 0.0,
            "source_out": dur, "duration": dur, "text": "",
            "opacity": 1.0, "gain_db": 0.0, "scale": 1.0}


def _track(tid, clips):
    return {"id": tid, "kind": "audio", "z_order": 0, "muted": False,
            "hidden": False, "clips": clips}


def _project(tracks):
    return {"schema": "story-nox-unified/2", "name": "معايرة-14-Q3",
            "timeline": {"width": 320, "height": 240, "fps": 24,
                         "tracks": tracks},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": {"targets": ["draft"]}, "notes": [], "broll": [],
            "house_spec": {}, "edit_requests": [], "approvals": {},
            "provenance": {}}


def run_calibration(out_dir=None, quick=False, audio_dir=None):
    """تشغيل المعايرة كاملة (أو quick مختصرة للاختبارات) وإعادة dict.
    الصوت المولّد في مجلد مؤقت ما لم يُطلب audio_dir صراحة؛ التقرير
    txt/json يُكتب في out_dir إن أُعطي. لا تطبيق لأي عتبة."""
    levels = (-42.0, -38.0, -34.0, -30.0) if quick else \
        (-46.0, -42.0, -38.0, -34.0, -30.0, -28.0)
    consts, const_errs = gates.sfx_constants({})
    assert not const_errs
    grid = suggestion_grid()

    tmp = None
    if audio_dir:
        os.makedirs(audio_dir, exist_ok=True)
        work = audio_dir
    else:
        tmp = tempfile.TemporaryDirectory(prefix="calib-14-q3-")
        work = tmp.name
    try:
        # حوار فوقه مؤثر، وحوار بوقفة + نغمة غرفة بنفس كسب الحوار
        dlg_path = os.path.join(work, "dialogue.wav")
        dialogue, dlg_meas = _normalize(
            dlg_path, _dialogue_raw(), DIALOGUE_TARGET_LUFS)
        gain = float(np.max(np.abs(dialogue))) / 0.5
        pause_dialogue = _dialogue_raw(pause=PAUSE) * gain
        room_path = os.path.join(work, "room.wav")
        room, room_meas = _normalize(
            room_path, _bed_raw(seed=5), ROOM_TONE_LUFS)
        pause_dialogue = pause_dialogue + room
        pause_path = os.path.join(work, "dialogue-pause.wav")
        _write_wav(pause_path, pause_dialogue)
        pause_meas = gates.measure_lufs(pause_path)

        mix_rows = []
        sfx_signals = {}
        for kind in ("thump", "noise", "tick"):
            # ضبط مرة عند -30 ثم إزاحة كسب exact لبقية المستويات،
            # مع قياس كل ملف مولّد فعليًا قبل إدخاله الخلطات
            base, _ = _normalize(os.path.join(work, f"{kind}-base.wav"),
                                 _sfx_raw(kind), -30.0)
            for level in levels:
                sfx = base * 10 ** ((level + 30.0) / 20.0)
                sfx_path = os.path.join(work, f"{kind}-{int(level)}.wav")
                _write_wav(sfx_path, sfx)
                sfx_meas = gates.measure_lufs(sfx_path)
                sfx_signals[(kind, level)] = sfx
                for context, dlg_sig, dlg_lufs, placements in (
                        ("overlap", dialogue, dlg_meas["lufs"],
                         OVERLAP_PLACEMENTS_S),
                        ("pause", pause_dialogue, pause_meas["lufs"],
                         (PAUSE_PLACEMENT_S,))):
                    mix = dlg_sig.copy()
                    start = placements[len(placements) // 2]
                    i0 = int(start * SAMPLE_RATE)
                    mix[i0:i0 + len(sfx)] += sfx
                    mix_path = os.path.join(
                        work, f"mix-{kind}-{int(level)}-{context}.wav")
                    _write_wav(mix_path, mix)
                    mix_meas = gates.measure_lufs(mix_path)
                    cur = gates.sfx_suggestion(
                        dlg_lufs, sfx_meas["lufs"], consts)
                    mix_rows.append({
                        "kind": kind, "context": context,
                        "target_sfx_lufs": level,
                        "measured_sfx_lufs": sfx_meas["lufs"],
                        "sfx_true_peak_dbtp": sfx_meas["true_peak_dbtp"],
                        "crest_peak_minus_lufs_db": round(
                            sfx_meas["true_peak_dbtp"]
                            - sfx_meas["lufs"], 2),
                        "dialogue_lufs": dlg_lufs,
                        "gap_db": round(dlg_lufs - sfx_meas["lufs"], 2),
                        "mix_lufs": mix_meas["lufs"],
                        "mix_true_peak_dbtp": mix_meas["true_peak_dbtp"],
                        "masking_proxy": _masking_proxy(
                            dlg_sig, sfx, kind, placements),
                        "current_suggestion": cur,
                        "proposed_suggestion": proposed_suggestion(
                            dlg_lufs, sfx_meas["lufs"], consts),
                        "applied": False,
                    })

        # stems: مؤثر noise واحد 0.4ث عند -34 في تايملاين 6ث و30ث
        stem_rows = []
        noise34 = sfx_signals[("noise", -34.0)]
        _write_wav(os.path.join(work, "noise-clip.wav"), noise34)
        for total in (6.0, 30.0):
            dclips = [_clip(f"d{i}", "dialogue.wav", i * 6.0, 6.0)
                      for i in range(int(total // 6))]
            proj = _project([
                _track("حوار", dclips),
                _track("مؤثرات", [_clip("s1", "noise-clip.wav", 2.0,
                                         SFX_DURATION_S)])])
            extracted = stems_mod.extract_stems(
                proj, work, os.path.join(work, f"stems-{int(total)}"),
                duration_s=total, write_report=False)
            ev = gates.evaluate_sfx(proj, work, {}, stems=extracted)
            stem_rows.append({
                "timeline_duration_s": total,
                "per_clip_dialogue_lufs": ev.get("dialogue_lufs"),
                "per_clip_sfx_lufs": ev.get("sfx_lufs"),
                "per_clip_gap_db": ev.get("gap_db"),
                "stem_dialogue_lufs":
                    ev["stems"]["dialogue_stem_lufs"],
                "stem_sfx_lufs": ev["stems"]["sfx_stem_lufs"],
                "stem_gap_db": ev["stems"]["dialogue_to_sfx_db"],
                "stem_suggestion": ev["stems"].get("stem_suggestion"),
                "combined_suggestion": ev.get("combined"),
                "applied": False,
            })

        # Q3: سرير مستمر بفجوات متدرجة حول حد 12 وحتى 30
        bed_base, _ = _normalize(os.path.join(work, "bed-base.wav"),
                                 _bed_raw(), -28.0)
        q3_rows = []
        for gap in ((9.0, 12.0, 18.0, 30.0) if quick else
                    (6.0, 9.0, 12.0, 15.0, 18.0, 24.0, 30.0)):
            bed = bed_base * 10 ** (((DIALOGUE_TARGET_LUFS - gap)
                                     + 28.0) / 20.0)
            bed_path = os.path.join(work, f"bed-gap{int(gap)}.wav")
            _write_wav(bed_path, bed)
            final_path = os.path.join(work, f"final-gap{int(gap)}.wav")
            _write_wav(final_path, dialogue + bed)
            rep = q3.evaluate_export(final_path, dlg_path, bed_path,
                                     write_report=False)
            ratio_check = [c for c in rep["checks"]
                           if c["check"] == "dialogue_to_bed_ratio_db"][0]
            bed_sugg = gates.sfx_suggestion(
                rep["measured"]["dialogue"]["integrated_lufs"],
                rep["measured"]["bed"]["integrated_lufs"], consts)
            q3_rows.append({
                "target_gap_db": gap,
                "dialogue_lufs":
                    rep["measured"]["dialogue"]["integrated_lufs"],
                "bed_lufs": rep["measured"]["bed"]["integrated_lufs"],
                "final_lufs": rep["measured"]["final"]["integrated_lufs"],
                "final_minus_dialogue_db": round(
                    rep["measured"]["final"]["integrated_lufs"]
                    - rep["measured"]["dialogue"]["integrated_lufs"], 2),
                "ratio_db": rep["measured"]["dialogue_to_bed_ratio_db"],
                "q3_verdict": rep["verdict"],
                "q3_ratio_check_pass": ratio_check["pass"],
                "gate14_suggestion_for_same_bed": bed_sugg,
                "applied": False,
            })

        # Q3 تمركز: انحراف L/R متدرج لحوار مترابط (pan)
        center_rows = []
        for balance in ((0.0, 1.5, 4.46) if quick else
                        (0.0, 1.5, 3.0, 4.46, 6.0)):
            a = 10 ** (balance / 40.0)
            b = 10 ** (-balance / 40.0)
            pcm = np.clip(np.stack([dialogue * a, dialogue * b], axis=1),
                          -0.99, 0.99)
            pan_path = os.path.join(work, f"pan-{balance}.wav")
            with wave.open(pan_path, "wb") as w:
                w.setnchannels(2)
                w.setsampwidth(2)
                w.setframerate(SAMPLE_RATE)
                w.writeframes((pcm * 32767).astype("<i2").tobytes())
            center_rows.append({
                "target_balance_db": balance,
                "measured": q3.measure_stereo_centering(pan_path),
                "q3_balance_max_db": q3.CENTER_BALANCE_MAX_DB,
                "q3_side_to_mid_max_db": q3.CENTER_SIDE_TO_MID_MAX_DB,
            })
    finally:
        if tmp is not None:
            tmp.cleanup()

    def mix_row(kind, context, level):
        return [r for r in mix_rows if r["kind"] == kind
                and r["context"] == context
                and r["target_sfx_lufs"] == level][0]

    findings = [
        "تعارض داخلي مقاس بالمنطق exact: عند حوار أعلى من -20 تصير "
        "الأرضية -38 أخفض من حد الفجوة القصوى (dialogue-18)، فيحكم "
        "الاقتراح الحالي too_quiet باقتراح رفع صفر أو سالب في "
        f"{len(grid['current_too_quiet_with_nonpositive_gain'])} حالة "
        "من الشبكة، ويبلغ الأرضية وتبقى الفجوة فوق 18 في "
        f"{len(grid['current_reaches_floor_but_gap_still_above_max'])} "
        "حالة. مثال حرفي: حوار -16 ومؤثر -36 => too_quiet وكسب "
        "مقترح -2.0dB؛ ومؤثر -38 => too_quiet وكسب 0.0dB.",
        "الأرضية الفعالة المقترحة min(ceiling, max(-38, dialogue-18)) "
        "تعطي عند حوار -16 قيمة -34.0 LUFS، وتبقى -38.0 عند حوار "
        "-20 و-24، ولا حالة too_quiet بكسب غير موجب في الشبكة "
        f"المقترحة (العدد {grid['proposed_too_quiet_with_nonpositive_gain_count']}).",
        "السماع لا يتبع LUFS وحده في الخلطات المولّدة: عند مؤثر -38 "
        "فوق حوار -16 كانت زيادة طاقة النطاق الوسيطة thump="
        f"{mix_row('thump', 'overlap', -38.0)['masking_proxy']['band_energy_increment_db_median']}dB "
        "وnoise="
        f"{mix_row('noise', 'overlap', -38.0)['masking_proxy']['band_energy_increment_db_median']}dB "
        "وtick="
        f"{mix_row('tick', 'overlap', -38.0)['masking_proxy']['band_energy_increment_db_median']}dB؛ "
        "وعند -34 المقترحة thump="
        f"{mix_row('thump', 'overlap', -34.0)['masking_proxy']['band_energy_increment_db_median']}dB "
        "وnoise="
        f"{mix_row('noise', 'overlap', -34.0)['masking_proxy']['band_energy_increment_db_median']}dB "
        "وtick="
        f"{mix_row('tick', 'overlap', -34.0)['masking_proxy']['band_energy_increment_db_median']}dB. "
        "فـ-34 أرضية اتساق مع الفجوة القصوى لا ضمان سماع فوق الحوار "
        "للمؤثرات المنخفضة/العريضة؛ موضعها في وقفة الراوي أو فحص "
        "لحظي/نطاقي لكل مؤثر أنفع من رفع عام حتى السقف.",
        "في وقفة الراوي مع نغمة غرفة مولّدة -55 LUFS كان band SNR "
        "لمؤثر noise عند -38 هو "
        f"{mix_row('noise', 'pause', -38.0)['masking_proxy']['band_snr_db_median']}dB، "
        "أي إن -38 ليست خافتة بذاتها في الوقفة على هذه العينات؛ "
        "الخفوت المقاس سياقي (حجب الحوار) لا مطلق.",
        "LUFS الـstem المتكامل لم يتخفف بمدة التايملاين في هذه "
        "العينات بسبب بوابات loudnorm: مؤثر noise ‏0.4ث عند "
        f"{stem_rows[0]['per_clip_sfx_lufs']} LUFS للكليب قيس stem="
        f"{stem_rows[0]['stem_sfx_lufs']} LUFS على 6ث و"
        f"{stem_rows[1]['stem_sfx_lufs']} LUFS على 30ث. فلا يُبرَّر "
        "تجاهل فجوة الـstem بحجة التخفيف، لكن اقتراحه الحالي ورث "
        "تعارض الأرضية/الفجوة نفسه.",
        "Q3 حد النسبة 12 سقف حجب لا أرضية سماع: سرير بفجوة 30dB "
        "يجتاز فحص نسبة Q3، بينما اقتراح 14 على السرير نفسه "
        "too_quiet. النافذة المشتركة المقترحة للسرير/المؤثر المستمر "
        "هي فجوة 12..18dB (عند حوار -16: ‏-28..-34 LUFS)، ورفع "
        "السرير من فجوة 12 إلى 6 رفع النهائي المقاس من "
        f"{[r for r in q3_rows if r['target_gap_db'] == 12.0][0]['final_minus_dialogue_db']}dB "
        "فوق الحوار إلى "
        f"{[r for r in q3_rows if r['target_gap_db'] == 6.0][0]['final_minus_dialogue_db']}dB"
        if any(r["target_gap_db"] == 6.0 for r in q3_rows) else
        "Q3 حد النسبة 12 سقف حجب لا أرضية سماع: سرير بفجوة 30dB "
        "يجتاز فحص نسبة Q3 بينما اقتراح 14 عليه too_quiet؛ النافذة "
        "المشتركة المقترحة فجوة 12..18dB.",
        "تمركز Q3: توازن L/R عند حد 1.5dB أعطى side/mid="
        f"{[r for r in center_rows if r['target_balance_db'] == 1.5][0]['measured']['side_to_mid_db']}dB "
        "(أشد بكثير من حد -12)، وside/mid=-12 لم يتحقق إلا عند "
        "توازن 4.46dB لحوار مترابط؛ فالحدان غير مكررين: التوازن "
        "يحرس الانحراف، وside/mid يحرس فك الارتباط/الصدى.",
    ]

    result = {
        "schema": "story-nox-sfx-floor-calibration-14-q3/1",
        "applied": False,
        "thresholds_status": THRESHOLDS_STATUS,
        "current_constants_unchanged": {
            "sfx_audible_floor_lufs": gates.SFX_AUDIBLE_FLOOR_LUFS,
            "sfx_ceiling_lufs": gates.SFX_CEILING_LUFS,
            "sfx_below_dialogue_db": gates.SFX_BELOW_DIALOGUE_DB,
            "sfx_max_gap_db": gates.SFX_MAX_GAP_DB,
            "sfx_max_raise_db": gates.SFX_MAX_RAISE_DB,
            "q3_dialogue_to_bed_min_db": q3.DIALOGUE_TO_BED_MIN_DB,
            "q3_center_balance_max_db": q3.CENTER_BALANCE_MAX_DB,
            "q3_center_side_to_mid_max_db":
                q3.CENTER_SIDE_TO_MID_MAX_DB,
        },
        "proposal": {
            "applied": False,
            "pending_user_confirmation": True,
            "effective_floor_formula":
                "min(sfx_ceiling, dialogue-12, max(-38, dialogue-18))",
            "effective_floor_at_dialogue_minus16_lufs":
                proposed_effective_floor_lufs(-16.0, consts),
            "effective_floor_by_dialogue_lufs":
                grid["proposed_floor_by_dialogue_lufs"],
            "keep_absolute_component_lufs":
                gates.SFX_AUDIBLE_FLOOR_LUFS,
            "q3_dialogue_to_bed_min_db_keep_proposed":
                q3.DIALOGUE_TO_BED_MIN_DB,
            "combined_gap_window_db": [
                q3.DIALOGUE_TO_BED_MIN_DB, gates.SFX_MAX_GAP_DB],
            "note": "مقترح معايرة موثق فقط؛ لا تغيير افتراضي ولا فرض "
                    "عتبة حتى يؤكد المستخدم، والرفع يبقى اقتراحًا "
                    "applied=False لكل مؤثر.",
        },
        "signals": {
            "dialogue_target_lufs": DIALOGUE_TARGET_LUFS,
            "dialogue_measured": dlg_meas,
            "dialogue_pause_measured": pause_meas,
            "room_tone_target_lufs": ROOM_TONE_LUFS,
            "room_tone_measured": room_meas,
            "sfx_kinds": list(SFX_BANDS_HZ),
            "sfx_levels_lufs": list(levels),
            "seeds": {"dialogue": 7, "sfx_noise": 11, "bed": 3,
                      "room": 5},
        },
        "suggestion_grid_summary": {
            k: v for k, v in grid.items() if k != "rows"},
        "mix_rows": mix_rows,
        "stem_rows": stem_rows,
        "q3_bed_gap_rows": q3_rows,
        "q3_centering_rows": center_rows,
        "findings": findings,
        "limits": [
            "عينات مولّدة معلومة (حوار اصطناعي ومؤثرات اصطناعية) "
            "لا صوت راوٍ حقيقي ولا مؤثرات إنتاج فعلية",
            "لا سماع بشري ولا فحص هاتف ولا مستوى تشغيل/سماعة معروف؛ "
            "band SNR وكيل حجب حسابي لا إثبات سماع",
            "نغمة الغرفة -55 LUFS افتراض مولّد معلن لسياق الوقفة، "
            "لا قياس غرفة الراوي",
            "لا عتبة فُرضت ولا افتراضي تغيّر: المقترح applied=False "
            "بانتظار تأكيد المستخدم",
        ],
    }
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        txt_path = os.path.join(out_dir, REPORT_TXT)
        json_path = os.path.join(out_dir, REPORT_JSON)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2,
                      default=str)
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(render_report(result))
        result["report_paths"] = [txt_path, json_path]
    return result


def render_report(r):
    lines = [
        "معايرة أرضية مؤثرات 14 وفجوة Q3 — Story Nox",
        "=" * 52,
        f"الحالة: {r['thresholds_status']} | مطبق: {r['applied']}",
        f"الأرضية الحالية غير المغيّرة: "
        f"{r['current_constants_unchanged']['sfx_audible_floor_lufs']} LUFS",
        f"المقترح: أرضية فعالة {r['proposal']['effective_floor_formula']}"
        f" = {r['proposal']['effective_floor_at_dialogue_minus16_lufs']} "
        "LUFS عند حوار -16 (مقترح فقط applied=False)",
        "",
        "النتائج المقاسة:",
    ]
    lines += [f"- {f}" for f in r["findings"]]
    lines += ["", "خلطات مولّدة (kind/context/هدف/مقاس/فجوة/"
              "bandSNR/زيادة نطاق/حكم حالي/كسب حالي/كسب مقترح):"]
    for row in r["mix_rows"]:
        mp = row["masking_proxy"]
        lines.append(
            f"- {row['kind']}/{row['context']} هدف={row['target_sfx_lufs']} "
            f"مقاس={row['measured_sfx_lufs']} LUFS ذروة="
            f"{row['sfx_true_peak_dbtp']} dBTP فجوة={row['gap_db']}dB "
            f"bandSNR={mp['band_snr_db_median']}dB زيادة="
            f"{mp['band_energy_increment_db_median']}dB مكس="
            f"{row['mix_lufs']} LUFS حالي="
            f"{row['current_suggestion']['status']}/"
            f"{row['current_suggestion']['suggested_gain_db']:+}dB مقترح="
            f"{row['proposed_suggestion']['status']}/"
            f"{row['proposed_suggestion']['suggested_gain_db']:+}dB")
    lines += ["", "stems (مدة/كليب/‏stem/فجوة stem/كسب stem الحالي):"]
    for row in r["stem_rows"]:
        lines.append(
            f"- {row['timeline_duration_s']}ث كليب="
            f"{row['per_clip_sfx_lufs']} LUFS stem="
            f"{row['stem_sfx_lufs']} LUFS فجوة={row['stem_gap_db']}dB "
            f"كسب مقترح حاليًا="
            f"{row['stem_suggestion']['suggested_gain_db']:+}dB "
            "(applied=False)")
    lines += ["", "Q3 سرير (فجوة هدف/نسبة مقاسة/حكم/فحص نسبة/"
              "نهائي-حوار/حكم 14):"]
    for row in r["q3_bed_gap_rows"]:
        lines.append(
            f"- فجوة={row['target_gap_db']}dB نسبة={row['ratio_db']}dB "
            f"Q3={row['q3_verdict']} فحص={row['q3_ratio_check_pass']} "
            f"نهائي-حوار={row['final_minus_dialogue_db']}dB ‏14="
            f"{row['gate14_suggestion_for_same_bed']['status']}")
    lines += ["", "Q3 تمركز (توازن هدف/مقاس/side-mid):"]
    for row in r["q3_centering_rows"]:
        lines.append(
            f"- {row['target_balance_db']}dB مقاس="
            f"{row['measured']['balance_db']}dB side/mid="
            f"{row['measured']['side_to_mid_db']}dB")
    lines += ["", "حدود صادقة:"]
    lines += [f"- {lim}" for lim in r["limits"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="معايرة مقاسة لأرضية مؤثرات 14 وفجوة Q3 "
                    "(مقترح applied=False)")
    ap.add_argument("--out-dir", default=HERE,
                    help="مجلد تقرير المعايرة txt/json")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--keep-audio-dir",
                    help="حفظ الخلطات المولّدة في هذا المجلد صراحة")
    a = ap.parse_args(argv)
    result = run_calibration(out_dir=a.out_dir, quick=a.quick,
                             audio_dir=a.keep_audio_dir)
    print(render_report(result), end="")
    print("تقرير:", result.get("report_paths"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
