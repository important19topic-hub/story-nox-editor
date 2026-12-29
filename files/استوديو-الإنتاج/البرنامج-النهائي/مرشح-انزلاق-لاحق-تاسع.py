#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق تاسع — تفكيك مرساة مدمجة طويلة لمكوّناتها.

الصامتة الموروثة من السابع في بوابة الثامن المحتجزة الثانية
(18/21، صامتة 1، أقصى خطأ 1.813ث): سطر موضوع بمرساة مدمجة
طويلة (نسبة مدة 1.39×وسيط الأقران، وسم merged) بدايتها بداية
دفعة زائفة ملتصقة برأس السطر الحقيقي، فالخطأ كله في البداية.
داخل مدى المرساة المختارة نفسها توجد مرساتان غير مستخدمتين
تبلّطان مداها تمامًا: شظية قصيرة (0.51×الأقران) عند رأسها
ومرساة قوية كاملة بحجم الأقران (0.87×، توافقية/ذروة قويتان)
تبدأ عند بداية السطر الحقيقي. الثامن لا ينظر داخل المرساة
المختارة أصلًا: استكماله يملأ سطورًا مفقودة فقط، فبقيت
المدمجة كما هي وبقي الخطأ صامتًا رغم جزئية معلنة لسبب آخر.
ولماذا لا يكفي تدقيق الشبكة؟ على الحالة المكشوفة نفسها نقاط
تدقيق v8 للناتج الصامت 2، ولاستبدال الشظية القصيرة 0 (بدايتها
تحاذي الشبكة)، وللاستبدال الصحيح بالمكوّن القوي 6 لأن فواصل
السطور متزايدة فتسحب الشبكة العالمية البقايا لغير موضعها؛
أي قبول بنقاط الشبكة وحدها يفضّل الشظية الخاطئة على المكوّن
الصحيح. الدليل البنيوي داخل المرساة مستقل عن الشبكة.

مبادئ عامة (لا حفظ حالة ولا بذرة ولا ضبط على محتجزة):
1) تفكيك بنيوي: مرساة مختارة أطول من 1.35×وسيط أقرانها
   النواة (عتبة long_untrimmed القائمة في السلسلة نفسها)
   وداخل مداها مراسي غير مستخدمة تبلّط المدى (أولها عند
   رأسها وآخرها عند ذيلها وفجوات <=0.35ث) وفيها مكوّن قوي
   كامل وحيد بشروط الثامن (مدة 0.72-1.45×الأقران، توافقية
   >=0.58، ذروة >=7dB، ليست زائدة/منقذة/حدثًا) وكل مكوّن
   آخر شظية قصيرة (<0.65×الأقران): تُستبدل المختارة بذلك
   المكوّن وحده، سواء كان عند الرأس (قص ذيل) أو بعده
   (إزالة رأس زائف). وسم merged وحده لا يحفّز: شائع وغير
   ضار بنسبة مدة ~1 في المكشوفة.
2) غموض يُسقط ولا يمر صامتًا: إن بلّطت المكوّنات مدى مرساة
   طويلة بلا مكوّن قوي وحيد وشظايا فقط، فالموضع غامض بنيويًا؛
   يُحسم فقط إن حاذى مكوّن قوي واحد خانة جاريه المحلية
   بتسامح القوية 0.85ث وكان كل قوي آخر أبعد عنها بـ0.5ث
   على الأقل، وإلا يُسقط السطر وحده إلى unplaced_review إن
   بقي >=40% و>=3 سطور، كحارس السابع: مراجعة معلنة خير من
   موضع صامت خاطئ. مرساة طويلة بلا مكوّنات مبلّطة لا تُمس
   (قد تكون سطرًا بطيئًا حقيقيًا وقص الرأس في السلسلة).
3) قبول محلي لا شبكي: الاستبدال يُقبل فقط بترتيب/تداخل
   سليمين وفجوات جارين لكل خطوة سطر ضمن 0.5-1.65×وسيط
   خطوات بقية الموضوع؛ فإن فشلت الفجوات صار غامضًا فيُسقط
   كما في (2). نقاط تدقيق v8 تُبلَّغ كما هي بلا إعفاء ولا
   تجميل، مع دليل التفكيك في meta؛ بلا تغيير يبقى ناتج
   الثامن حرفيًا.
همس unplaced بلا ادعاء كشف، اقتراحات فقط
auto_delete/auto_apply=False، لا حذف آلي ولا B-roll ولا
نشر ولا مدفوع ولا ثري دي، ولا فرض افتراضي؛ إن نجحت بوابته
بتحسن محتجزة مثبت مقابل الثامن وصامتة صفر فـ --opt-in صريح
فقط بقرار المنسق، وإن فشلت يُوثَّق ولا يُوصى به.
"""
import importlib.util
import json
import math
import os
import statistics
import sys

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

LONG_RATIO = 1.35
FRAGMENT_MAX_FRAC = 0.65
TILE_TOL_S = 0.35
INSIDE_TOL_S = 0.05
SLOT_CLEAR_MARGIN_S = 0.5
GAP_MIN_FRAC = 0.5
GAP_MAX_FRAC = 1.65
REFINE_CAP = 4
MIN_CORE = 4
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40

_c8 = None


def _c8mod():
    global _c8
    if _c8 is None:
        spec = importlib.util.spec_from_file_location(
            "slip9_c8", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-ثامن.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip9_c8"] = m
        spec.loader.exec_module(m)
        _c8 = m
    return _c8


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _tiling_subs(j, pairs, pool):
    """مكوّنات غير مستخدمة تبلّط مدى المرساة j أو []."""
    z = pool[j]
    used = {m for _k, m in pairs}
    subs = [(jj, zz) for jj, zz in enumerate(pool)
            if jj not in used
            and float(zz["start"]) >= float(z["start"])
            - INSIDE_TOL_S
            and float(zz["end"]) <= float(z["end"])
            + INSIDE_TOL_S
            and _dur(zz) < _dur(z) - 0.3]
    if len(subs) < 2:
        return []
    subs.sort(key=lambda t: float(t[1]["start"]))
    if float(subs[0][1]["start"]) > float(z["start"]) + TILE_TOL_S:
        return []
    if float(subs[-1][1]["end"]) < float(z["end"]) - TILE_TOL_S:
        return []
    for (_a, za), (_b, zb) in zip(subs, subs[1:]):
        if float(zb["start"]) - float(za["end"]) > TILE_TOL_S:
            return []
    return subs


def _gap_sane(i, jj, pairs, pool):
    """فجوات الجارين لكل خطوة ضمن نطاق وسيط خطوات البقية."""
    others = [(k, m) for k, m in sorted(pairs) if k != i]
    steps = []
    for (a, ja), (b, jb) in zip(others, others[1:]):
        if b > a:
            steps.append((float(pool[jb]["start"])
                          - float(pool[ja]["start"])) / (b - a))
    if not steps:
        return True
    med = float(statistics.median(steps))
    if med <= 0:
        return False
    start = float(pool[jj]["start"])
    end = float(pool[jj]["end"])
    before = [(k, m) for k, m in others if k < i]
    after = [(k, m) for k, m in others if k > i]
    if before:
        k, m = before[-1]
        gap = (start - float(pool[m]["start"])) / (i - k)
        if not (GAP_MIN_FRAC * med <= gap <= GAP_MAX_FRAC * med):
            return False
        if start < float(pool[m]["end"]) - 0.3:
            return False
    if after:
        k, m = after[0]
        gap = (float(pool[m]["start"]) - start) / (k - i)
        if not (GAP_MIN_FRAC * med <= gap <= GAP_MAX_FRAC * med):
            return False
        if end > float(pool[m]["start"]) + 0.3:
            return False
    return True


def refine_merged_v9(pairs, pool, n_lines, dur):
    """تفكيك/إسقاط غامض فوق ناتج الثامن (مبادئ 1-3).

    يرجع (pairs, refined, dropped) حيث refined قائمة
    dicts بدليل كل استبدال وdropped أسطر أُسقطت لغموض.
    """
    c8 = _c8mod()
    c7 = c8._c7mod()
    cur = sorted(pairs)
    refined = []
    dropped = []
    if len(cur) < MIN_CORE:
        return cur, refined, dropped
    min_placed = max(MIN_PLACED,
                     math.ceil(MIN_PLACED_FRAC * n_lines))
    for _round in range(REFINE_CAP):
        acted = False
        for i, j in list(cur):
            peer = c7._peer_median_dur(cur, pool, i)
            if peer <= 0 or _dur(pool[j]) <= LONG_RATIO * peer:
                continue
            subs = _tiling_subs(j, cur, pool)
            if not subs:
                continue
            strong = [(jj, zz) for jj, zz in subs
                      if c8._is_strong_full(zz, peer)]
            fragments = [(jj, zz) for jj, zz in subs
                         if _dur(zz) < FRAGMENT_MAX_FRAC * peer]
            pick = None
            how = None
            if len(strong) == 1 and len(strong) + len(fragments) \
                    == len(subs):
                pick, how = strong[0][0], "unique_strong_component"
            elif strong:
                others = [(k, m) for k, m in cur if k != i]
                slot = c8.slot_prediction(
                    i, others, pool, n_lines, dur)
                if slot is not None:
                    dists = sorted(
                        (abs(float(zz["start"]) - slot), jj)
                        for jj, zz in strong)
                    if dists[0][0] <= c8.STRONG_TOL_S and all(
                            d >= dists[0][0] + SLOT_CLEAR_MARGIN_S
                            for d, _jj in dists[1:]):
                        pick = dists[0][1]
                        how = "slot_cleared_strong_component"
            if pick is not None and _gap_sane(i, pick, cur, pool):
                refined.append({
                    "line": i, "from_anchor": j,
                    "to_anchor": pick, "how": how,
                    "from_start": round(float(pool[j]["start"]), 3),
                    "to_start": round(float(pool[pick]["start"]), 3),
                    "dur_ratio_before": round(
                        _dur(pool[j]) / peer, 3),
                    "dur_ratio_after": round(
                        _dur(pool[pick]) / peer, 3),
                    "components": [jj for jj, _zz in subs]})
                cur = sorted((k, pick if k == i else m)
                             for k, m in cur)
                acted = True
                break
            # غامض بنيويًا: إسقاط معلن لا مرور صامت
            if len(cur) - 1 >= min_placed:
                dropped.append(i)
                cur = [(k, m) for k, m in cur if k != i]
                acted = True
                break
        if not acted:
            break
    return cur, refined, dropped


def verify_slip_v9(pairs, pool, n_lines, dur,
                   samples=None, sr=SR, dur_expect=None,
                   refined=None, dropped=None):
    """تدقيق v8 كما هو + دليل التفكيك، بلا إعفاء نقاط."""
    audit = dict(_c8mod().verify_slip_v8(
        pairs, pool, n_lines, dur, samples, sr, dur_expect))
    audit["merged_refined"] = refined or []
    audit["merged_ambiguous_dropped"] = dropped or []
    if refined or dropped:
        audit.setdefault("soft_notes", []).append(
            "تفكيك مدمجة طويلة لمكوّن قوي وحيد %s وإسقاط غامض "
            "%s: دليل بنيوي داخل المرساة وقبول بفجوات محلية، "
            "نقاط الشبكة مبلغة كما هي ومراجعة بشرية"
            % ([r["line"] for r in refined or []], dropped or []))
    return audit


def align_slip_later9(lines, samples, sr=SR):
    c8 = _c8mod()
    c2 = c8._c7mod()._c6mod()._c5mod()._c4mod()._c3mod()._c2mod()
    words, meta = c8.align_slip_later8(lines, samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later9"
    meta["method"] = ("slip_v8_plus_merged_long_anchor_"
                      "unique_strong_component_refinement")
    meta["whisper_detection_claim"] = False
    if meta.get("alignment_rejected") or not words:
        meta["slip_v9_action"] = "prev8_rejected_unchanged"
        meta["slip_v9_refined"] = []
        meta["slip_v9_dropped"] = []
        return words, meta
    norm = []
    for ln in lines:
        if isinstance(ln, dict):
            norm.append({"text": ln["text"],
                         "kind": ln.get("kind", "normal")})
        else:
            norm.append({"text": str(ln), "kind": "normal"})
    normal_idx = [i for i, z in enumerate(norm)
                  if z["kind"] != "whisper"]
    n = len(normal_idx)
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    pool = meta.get("anchors") or []
    pairs = [tuple(p) for p in (meta.get("chosen_pairs") or [])]
    if not pool or len(pairs) < MIN_CORE or n < 3:
        meta["slip_v9_action"] = "insufficient_core_unchanged"
        meta["slip_v9_refined"] = []
        meta["slip_v9_dropped"] = []
        for w in words:
            w["source"] = "absolute_slip_later9"
        return words, meta
    cur, refined, dropped = refine_merged_v9(pairs, pool, n, dur)
    if cur == sorted(pairs):
        meta["slip_v9_action"] = "unchanged_from_v8"
        meta["slip_v9_refined"] = []
        meta["slip_v9_dropped"] = []
        for w in words:
            w["source"] = "absolute_slip_later9"
        return words, meta
    audit = verify_slip_v9(cur, pool, n, dur, x, sr,
                           refined=refined, dropped=dropped)
    action = str(meta.get("slip_action") or "v8") \
        + "+v9_merged_refine%s_drop%s" % (
            [r["line"] for r in refined], dropped)
    words2, meta2 = c2._accept(
        meta, cur, pool, norm, normal_idx, action,
        meta.get("slip_trims") or [], audit)
    meta2 = dict(meta2)
    meta2["candidate"] = "absolute_slip_later9"
    meta2["method"] = meta["method"]
    meta2["whisper_detection_claim"] = False
    meta2["slip_v9_action"] = action
    meta2["slip_v9_refined"] = refined
    meta2["slip_v9_dropped"] = dropped
    meta2["slip_audit"] = audit
    for w in words2:
        w["source"] = "absolute_slip_later9"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta2["note"] = ("انزلاق v9 فوق v8: تفكيك مدمجة طويلة "
                     "%s وإسقاط غامض %s؛ همس unplaced بلا "
                     "ادعاء كشف" % (refined, dropped))
    return words2, meta2


def select_vad_slip_later9(samples, sr=SR):
    sel = dict(_c8mod().select_vad_slip_later8(samples, sr))
    sel["candidate"] = "absolute_slip_later9"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later9(samples, sr=SR, sel=None):
    spans, meta = _c8mod().propose_silence_cuts_slip_later8(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later9"
    meta["whisper_detection_claim"] = False
    meta["auto_delete"] = False
    meta["auto_apply"] = False
    meta["needs_human_approval"] = True
    meta["proposals_only"] = True
    for sp in spans:
        sp["auto_delete"] = False
        sp["auto_apply"] = False
        sp["needs_human_approval"] = True
    return spans, meta


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("اختبار", "test"):
        spans, sel = propose_silence_cuts_slip_later9(
            np.zeros(48000), SR)
        checks = {"no_speech_no_cuts": spans == [],
                  "whisper_claim_false":
                      sel["whisper_detection_claim"] is False,
                  "proposals_only": sel["auto_delete"] is False
                  and sel["auto_apply"] is False}
        print(json.dumps({"checks": checks,
                          "passed": sum(checks.values()),
                          "total": len(checks)},
                         ensure_ascii=False))
        return 0 if all(checks.values()) else 1
    print("استعمال: اختبار", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
