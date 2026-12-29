#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح ذروة احتفاظ آمن (مركبة، اقتراحات فقط)."""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(HERE, "..", "..", "البرنامج-النهائي")
SR = 16000


def load(key, fn):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(PROG, fn))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


cand = load("unit_safe_cand", "مرشح-ذروة-احتفاظ-آمن.py")
later = cand._latermod()

PASS = []


def check(name, cond, detail=""):
    PASS.append(bool(cond))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, detail))


def speech_seg(dur, f0=110.0):
    t = np.arange(int(dur * SR)) / SR
    y = sum(np.sin(2 * np.pi * f0 * k * t) / k
            for k in (1, 2, 3, 4, 5))
    y *= np.sin(np.pi * t / dur) ** 0.5
    return y / np.sqrt(np.mean(y ** 2)) * 0.22


def make(noise_db=-48, color="pink", seed=7, dur=20.0):
    rng = np.random.default_rng(seed)
    synth = load("unit_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    x = synth._colored(int(dur * SR), rng, color) \
        * 0.22 * 10 ** (noise_db / 20)
    for at in (2.0, 10.0):
        seg = speech_seg(3.0)
        x[int(at * SR):int(at * SR) + len(seg)] += seg
    return x


def span(a, b):
    return {"tier": "safe_bound",
            "proposed_cut": {"start": a, "end": b}}


anchors = [{"start": 2.0, "end": 5.0},
           {"start": 10.0, "end": 13.0}]

# 1) قص قصير كامل الأمان يُبقى (كان يُسقط بحد 0.9 عند اللاحق)
x = make()
kept, meta = cand.guard_silence_spans_safe(
    x, [span(6.0, 6.5)], anchors)
kept_old, _ = later.guard_silence_spans(
    x, [span(6.0, 6.5)], anchors)
check("short_safe_whole_kept", len(kept) == 1
      and kept[0]["proposed_cut"] == {"start": 6.0, "end": 6.5}
      and len(kept_old) == 0,
      "new=%s old=%d" % (kept, len(kept_old)))

# 2) شظية <0.20 لا تُبقى
kept, _ = cand.guard_silence_spans_safe(
    x, [span(6.0, 6.1)], anchors)
check("fragment_blocked", len(kept) == 0)

# 3) حافة مرساة تُقلَّم بدقة لا حظر كامل
kept, _ = cand.guard_silence_spans_safe(
    x, [span(4.8, 6.2)], anchors)
check("anchor_edge_trimmed", len(kept) == 1
      and kept[0]["proposed_cut"]["start"] >= 5.1
      and kept[0]["proposed_cut"]["end"] == 6.2,
      str(kept))

# 4) قص داخل مرساة بالكامل محظور
kept, _ = cand.guard_silence_spans_safe(
    x, [span(2.5, 4.5)], anchors)
check("inside_anchor_blocked", len(kept) == 0)

# 5) متوسط أبيض -22: خلايا خطرة، صفر قص (حرس الهمس باقٍ)
xm = make(noise_db=-22, color="white", seed=11)
kept, meta = cand.guard_silence_spans_safe(
    xm, [span(6.0, 9.0), span(14.0, 19.0)], anchors)
check("medium_white_blocked", len(kept) == 0,
      "blocked=%d" % meta["spans_blocked"])

# 6) مستقر أبيض -29 (احتكاك ~-37): لا قص كامل
xs = make(noise_db=-29, color="white", seed=13)
kept, _ = cand.guard_silence_spans_safe(
    xs, [span(6.0, 9.0)], anchors)
check("stationary_white_no_whole", all(
    k["proposed_cut"]["end"] - k["proposed_cut"]["start"] < 3.0
    for k in kept), str(kept))

# 7) لا قياس احتكاك (صمت تام): حظر احترازي
kept, _ = cand.guard_silence_spans_safe(
    np.zeros(20 * SR), [span(6.0, 9.0)], anchors)
check("no_fric_measurement_blocked", len(kept) == 0)

# 8) سقف قص 65%: حظر شامل ومراجعة
kept, meta = cand.guard_silence_spans_safe(
    x, [span(0.0, 1.9), span(5.2, 9.9), span(13.2, 20.0)],
    anchors)
check("max_cut_fraction_blocks_all", len(kept) == 0
      and "blocked_all_reason" in meta,
      "frac=%s" % meta["cut_fraction"])

# 9) review/no_speech بلا قص قسرًا في الواجهة
for state in ("review", "no_speech"):
    fake = {"state": state, "islands": [], "bursts": [],
            "peak_analysis": {"peak_regime": False,
                              "reason": "اختبار"},
            "auto_delete": False, "auto_apply": False}
    spans, sel = cand.propose_silence_cuts_peak_safe_retention(
        x, sel=fake)
    check("state_%s_no_cut" % state, spans == []
          and sel["silence_proposals_blocked"] == state)

# 10) اقتراحات فقط وبلا ادعاء همس في الاختيار
sel = cand.select_vad_peak_safe_retention(x)
check("proposals_only_no_whisper_claim",
      sel.get("auto_delete") is False
      and sel.get("auto_apply") is False
      and sel["safe_retention_guard"]["whisper_detection_claim"]
      is False
      and sel["candidate"] == "vad_peak_safe_retention")

# 11) عتبة الاحتكاك لم تُخفف
check("fric_threshold_unchanged",
      cand.GUARD_FRIC_DB == later.GUARD_FRIC_DB == -38.0)

# 12) محاذاة مفوَّضة: نفس كلمات اللاحق حرفيًا على نظيف
lines = [{"text": "خرج الرجل من البيت ليلا وحيدا",
          "kind": "normal"},
         {"text": "سمع صوتا خافتا خلف الباب", "kind": "whisper"},
         {"text": "مشى في الزقاق الضيق ببطء شديد",
          "kind": "normal"}]
w_new, m_new = cand.align_peak_safe_retention(lines, x)
w_old, m_old = later.align_peak_later(lines, x)
check("alignment_delegated_identical",
      w_new == w_old
      and m_new["alignment_rejected"]
      == m_old["alignment_rejected"]
      and m_new.get("auto_delete") is False
      and m_new.get("auto_apply") is False)

print("الوحدة: %d/%d" % (sum(PASS), len(PASS)))
raise SystemExit(0 if all(PASS) else 1)
