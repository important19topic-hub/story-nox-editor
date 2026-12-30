#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fusion Node Inspector للتصدير — opt-in صريح، بنفس عقد بقية
وحدات *-تصدير.py. يقبل JSON عقد Fusion المصدّر من الواجهة
(exportObj: kind=storynox-fusion-nodes) مضافًا إليه enabled:true
من مفتاح الواجهة، أو {enabled,nodes,wires} مباشرة، أو نص JSON.

غياب enabled:true أو كل العقد Bypass/محايدة = هوية بلا ملفات.
أي فساد (نوع/حقل مجهول، قيمة خارج نطاق منزلق الواجهة، ترتيب
متناقض مع الأسلاك، مفتاح مكرر) رفض مسمّى قبل الرندر بصفر ناتج:
لا تلجيم صامت كالواجهة التفاعلية.

التركيب يطابق معاينة الواجهة لا ترتيبًا مثاليًا للعقد: Blur/Glow
بتسلسل orderOf (الأسلاك من MediaIn)، ثم Color مجمّعة (hue ثم
saturation ثم slope/intercept كما SVG)، ثم Opacity المجمّعة
(Transform+Merge)، ثم Transform المجمّعة (pos مجموع، scale
ضرب، rotation مجموع) فوق أسود بمقاس البرنامج، ثم Background
بمزج overlay، ثم Text فوق الكل. تقريبات معلنة: CSS blur≈gblur
sigma، Glow drop-shadow≈نسخة ملوّنة مموّهة بمزج screen، ظل
النص بلا blur في drawtext، حجم النص بمقياس ارتفاع/720،
وخلفية ما يكشفه Transform/Opacity سوداء.

صيغة clips[] لكل كليب في نافذته فقط (مرآة Qualifier/PowerWindow):
{"clips":[{"clip","start","end","state":<عقد Fusion مع
"enabled":true>}]} وخارج النوافذ هوية؛ الخلط مع الصيغة القديمة
العالمية أو تداخل/مكرر/>64 رفض مسمّى صفر ناتج، والقديمة حرفيًا.
crossfade_ms اختياري بجانب clips فقط (0..500؛ غائب/صفر الغراف
والناتج حرفيان): مزج smoothstep مع الهوية عند حدي كل نافذة
داخلها (مرآة عقد التلوين)، وبلا clips رفض مسمّى.
crossfade_adjacent اختياري بجانب clips فقط (bool صريح، غائب/
False الخطة والغراف والتقرير حرفيًا بلا مفتاح جديد): حد مشترك
بين نافذتين متجاورتين يُمزج مباشرة smoothstep واحد ممتد حول
الحد بمنحدرَي الطرفين بلا مرور بالهوية، والطرفان الخارجيان
منحدر هوية كما كانا، وكليب هوية داخل زوج يشارك بفرع identity.
يتطلب crossfade_ms>0 وزوجًا متجاورًا واحدًا على الأقل وإلا رفض
مسمّى صفر ناتج، والتفعيل فقط يحمل crossfade_adjacent و
adjacent_pairs في الخطة والملخص.
"""
import colorsys
import json
import math
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")
_HDR_TRC = {"smpte2084", "arib-std-b67"}
_PRESETS_ENC = {"ultrafast", "superfast", "veryfast", "faster",
                "fast", "medium", "slow", "slower", "veryslow"}
_FONT_CANDIDATES = [
    os.path.normpath(os.path.join(HERE, "..", "..", "مكتبة-ملحقات-Story-Nox", "04-النصوص-والفونتات", "Cairo", "Cairo-ExtraBold.ttf")),
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
# type -> {field: (min, max, default)} مطابقة FusionNodeLogic.TYPES
TYPES = {
    "Transform": {"posX": (-50, 50, 0), "posY": (-50, 50, 0),
                  "scale": (10, 300, 100), "rotation": (-180, 180, 0),
                  "opacity": (0, 100, 100)},
    "Blur": {"amount": (0, 30, 0), "mix": (0, 100, 100)},
    "Glow": {"radius": (0, 40, 14), "strength": (0, 100, 55),
             "hue": (0, 359, 45)},
    "Color": {"brightness": (50, 150, 100), "contrast": (50, 150, 100),
              "saturation": (0, 200, 100), "hue": (-180, 180, 0)},
    "Text": {"size": (14, 96, 42), "posY": (0, 95, 78),
             "opacity": (0, 100, 100), "glow": (0, 30, 10),
             "hue": (0, 359, 45)},
    "Background": {"hue": (0, 359, 220), "saturation": (0, 100, 45),
                   "lightness": (0, 100, 14), "opacity": (0, 100, 55)},
    "Merge": {"opacity": (0, 100, 100)},
    "MediaIn": {}, "MediaOut": {},
}


class Reject(ValueError):
    pass


def _reject(msg):
    raise Reject(msg)


def _n(v):
    return f"{float(v):.6f}".rstrip("0").rstrip(".") or "0"


def _r2(v):
    return round(v * 100) / 100


def _r4(v):
    return round(v * 10000) / 10000


def _no_dup(pairs):
    o = {}
    for k, v in pairs:
        if k in o:
            _reject(f"مفتاح JSON مكرر: {k}")
        o[k] = v
    return o


def _type_of(node):
    t = node.get("type")
    if t in TYPES:
        return t
    base = str(node.get("id") or "").rstrip("0123456789")
    return base if base in TYPES else "Merge"


def _params(node):
    typ = _type_of(node)
    raw = node.get("params") or {}
    if not isinstance(raw, dict):
        _reject(f"params عقدة {node.get('id')} ليست كائنًا")
    allowed = set(TYPES[typ]) | {"enabled"} | (
        {"text"} if typ == "Text" else set())
    unknown = set(raw) - allowed
    if unknown:
        _reject(f"حقول مجهولة في عقدة {node.get('id')} ({typ}): "
                f"{sorted(unknown)}")
    en = raw.get("enabled", True)
    if not isinstance(en, bool):
        _reject(f"enabled عقدة {node.get('id')} ليست bool")
    out = {"enabled": en}
    for k, (lo, hi, dflt) in TYPES[typ].items():
        v = raw.get(k, dflt)
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not math.isfinite(v):
            _reject(f"قيمة {k} في عقدة {node.get('id')} غير عددية: {v!r}")
        if v < lo or v > hi:
            _reject(f"قيمة {k}={v} في عقدة {node.get('id')} خارج "
                    f"نطاق الواجهة [{lo},{hi}] — لا تلجيم صامت")
        out[k] = round(float(v) * 10) / 10
    if typ == "Text":
        txt = raw.get("text", "عنوان القصة")
        if not isinstance(txt, str) or len(txt) > 120:
            _reject(f"نص عقدة {node.get('id')} غير صالح/أطول من 120")
        out["text"] = txt
    return out


def order_of(nodes, wires):
    """مطابقة FusionNodeLogic.orderOf حرفيًا."""
    by_id = {n["id"]: n for n in nodes}
    seen, out = set(), []

    def visit(nid):
        if nid in seen or nid not in by_id:
            return
        seen.add(nid)
        if nid not in ("MediaIn", "MediaOut"):
            out.append(by_id[nid])
        for w in wires:
            if w[0] == nid:
                visit(w[1])

    visit("MediaIn")
    for n in nodes:
        visit(n["id"])
    return out


def _extract(spec):
    fmt = "direct"
    if isinstance(spec, (str, bytes)):
        try:
            spec = json.loads(spec, object_pairs_hook=_no_dup)
        except Reject:
            raise
        except Exception as e:
            _reject(f"JSON Fusion غير صالح: {e}")
        fmt = "json"
    if not isinstance(spec, dict):
        _reject(f"spec Fusion ليست كائنًا: {type(spec).__name__}")
    allowed = {"kind", "version", "previewOnly", "note", "order",
               "nodes", "wires", "enabled"}
    unknown = set(spec) - allowed
    if unknown:
        _reject(f"مفاتيح Fusion مجهولة: {sorted(unknown)}")
    if "kind" in spec and spec["kind"] != "storynox-fusion-nodes":
        _reject(f"kind Fusion غير معروف: {spec['kind']!r}")
    if "version" in spec and spec["version"] != 1:
        _reject(f"version Fusion غير مدعومة: {spec['version']!r}")
    nodes = spec.get("nodes")
    wires = spec.get("wires") or []
    if not isinstance(nodes, list) or not nodes:
        _reject("nodes Fusion غائبة/فارغة")
    if not isinstance(wires, list):
        _reject("wires Fusion ليست قائمة")
    ids = set()
    clean = []
    for n in nodes:
        if not isinstance(n, dict) or not isinstance(n.get("id"), str) \
                or not n["id"]:
            _reject(f"عقدة Fusion بلا id نصي: {n!r}")
        if n["id"] in ids:
            _reject(f"id عقدة مكرر: {n['id']}")
        ids.add(n["id"])
        extra = set(n) - {"id", "type", "x", "y", "params"}
        if extra:
            _reject(f"مفاتيح مجهولة في عقدة {n['id']}: {sorted(extra)}")
        if "type" in n and n["type"] not in TYPES:
            _reject(f"نوع عقدة مجهول {n['id']}: {n['type']!r}")
        clean.append({"id": n["id"], "type": _type_of(n),
                      "params": _params(n)})
    clean_wires = []
    for w in wires:
        if not isinstance(w, (list, tuple)) or len(w) != 2 \
                or w[0] not in ids or w[1] not in ids:
            _reject(f"سلك Fusion غير صالح: {w!r}")
        clean_wires.append([w[0], w[1]])
    ordered = order_of(clean, clean_wires)
    if "order" in spec:
        want = [n["id"] for n in ordered]
        if spec["order"] != want:
            _reject(f"order متناقض مع الأسلاك: {spec['order']!r} "
                    f"≠ المحسوب {want!r}")
    return clean, clean_wires, ordered, spec.get("enabled") is True, fmt


def _aggregate(ordered):
    """تجميعات المعاينة: colorOf/transformOf/opacity/overlayOf."""
    bri = con = sat = 1.0
    hue = 0.0
    color_any = False
    x = y = rot = 0.0
    scale = 1.0
    tr_any = False
    opacity = 1.0
    segs, bgs, texts = [], [], []
    for n in ordered:
        typ, p = n["type"], n["params"]
        if not p["enabled"]:
            continue
        if typ == "Color":
            bri *= p["brightness"] / 100
            con *= p["contrast"] / 100
            sat *= p["saturation"] / 100
            hue += p["hue"]
            color_any = True
        elif typ == "Transform":
            x += p["posX"]; y += p["posY"]
            scale *= p["scale"] / 100; rot += p["rotation"]
            tr_any = True
            if p["opacity"] < 100:
                opacity *= p["opacity"] / 100
        elif typ == "Merge":
            if p["opacity"] < 100:
                opacity *= p["opacity"] / 100
        elif typ == "Blur":
            if p["amount"] > 0 and p["mix"] > 0:
                segs.append(("blur", _r2(p["amount"] * p["mix"] / 100)))
        elif typ == "Glow":
            if p["radius"] > 0 and p["strength"] > 0:
                segs.append(("glow", p["radius"], p["strength"],
                             p["hue"]))
        elif typ == "Background":
            if p["opacity"] > 0:
                bgs.append(p)
        elif typ == "Text":
            if p["opacity"] > 0 and p["text"]:
                texts.append(p)
    slope, intercept = _r4(bri * con), _r4(bri * (1 - con) / 2)
    color = {"any": color_any, "slope": slope,
             "intercept": intercept, "saturation": _r4(sat),
             "hue": _r4(hue),
             "neutral": (not color_any or (slope == 1
                         and intercept == 0 and sat == 1 and hue == 0))}
    transform = {"any": tr_any, "x": _r2(x), "y": _r2(y),
                 "scale": _r4(scale), "rotation": _r2(rot),
                 "neutral": (not tr_any or (x == 0 and y == 0
                             and scale == 1 and rot == 0))}
    return {"color": color, "transform": transform,
            "opacity": _r4(opacity), "segs": segs,
            "backgrounds": bgs, "texts": texts}


def _single_plan(spec) -> dict:
    if spec is None:
        return {"applied": False, "identity": True, "stages": [],
                "warnings": [], "spec_format": "none",
                "standalone_reencode": False}
    nodes, wires, ordered, enabled, fmt = _extract(spec)
    agg = _aggregate(ordered)
    stages = []
    for s in agg["segs"]:
        stages.append(s[0])
    if not agg["color"]["neutral"]:
        stages.append("color")
    if agg["opacity"] < 1:
        stages.append("opacity")
    if not agg["transform"]["neutral"]:
        stages.append("transform")
    stages += ["background"] * len(agg["backgrounds"])
    stages += ["text"] * len(agg["texts"])
    identity = not enabled or not stages
    warnings = []
    if identity and enabled:
        warnings.append("كل العقد Bypass/محايدة: هوية بلا ملفات")
    if not identity:
        warnings.append(
            "تركيب بترتيب معاينة الواجهة (Blur/Glow بالأسلاك ثم "
            "Color/Opacity/Transform مجمّعة ثم Background/Text)؛ "
            "Glow وظل النص وحجم النص تقريبات معلنة في docstring "
            "الوحدة، وخلفية المكشوف سوداء")
    return {"applied": not identity, "identity": identity,
            "stages": [] if identity else stages,
            "order": [n["id"] for n in ordered],
            "aggregate": {k: agg[k] for k in
                          ("color", "transform", "opacity")},
            "warnings": warnings, "spec_format": fmt,
            "standalone_reencode": not identity,
            "_agg": agg}


MAX_CLIPS = 64
_LEGACY_KEYS = {"kind", "version", "previewOnly", "note", "order",
                "nodes", "wires", "enabled"}


def _window_num(v, name):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _reject(f"{name} ليست رقمًا: {v!r}")
    v = float(v)
    if not math.isfinite(v):
        _reject(f"{name} غير منتهية: {v!r}")
    if v < 0 or v > 86400:
        _reject(f"{name}={v} خارج [0,86400]")
    return v


def _clips_plan(spec):
    """clips[]: عقد كل كليب في نافذته فقط، خارجها هوية."""
    mixed = set(spec) & _LEGACY_KEYS
    if mixed:
        _reject(f"خلط clips مع مفاتيح الصيغة القديمة "
                f"{sorted(mixed)} مرفوض — صيغة واحدة فقط")
    extra = set(spec) - {"clips", "crossfade_ms",
                         "crossfade_adjacent"}
    if extra:
        _reject(f"مفاتيح مجهولة بجانب clips: {sorted(extra)}")
    xf_ms = spec.get("crossfade_ms", 0)
    if isinstance(xf_ms, bool) \
            or not isinstance(xf_ms, (int, float)):
        _reject(f"crossfade_ms ليست رقمًا: {xf_ms!r}")
    xf_ms = float(xf_ms)
    if not math.isfinite(xf_ms) or xf_ms < 0 or xf_ms > 500:
        _reject(f"crossfade_ms={xf_ms} خارج [0,500] مرفوضة")
    xf_adj = spec.get("crossfade_adjacent", False)
    if not isinstance(xf_adj, bool):
        _reject(f"crossfade_adjacent ليست bool: "
                f"{xf_adj!r} مرفوضة — True/False صريحان فقط")
    if xf_adj and xf_ms <= 0:
        _reject("crossfade_adjacent=True بلا "
                "crossfade_ms>0 مرفوضة — طول المنحدر من "
                "crossfade_ms ولا طول افتراضي مفروض")
    clips_in = spec["clips"]
    if not isinstance(clips_in, list):
        _reject(f"clips ليست قائمة: {clips_in!r}")
    if len(clips_in) > MAX_CLIPS:
        _reject(f"{len(clips_in)} كليبًا فوق حد {MAX_CLIPS} مرفوض")
    entries, seen, warnings = [], set(), []
    for i, c in enumerate(clips_in):
        if not isinstance(c, dict):
            _reject(f"clips[{i}] ليس كائنًا: {c!r}")
        cid = c.get("clip")
        extra = set(c) - {"clip", "start", "end", "state"}
        if extra:
            _reject(f"{cid or i}: مفاتيح كليب مجهولة {sorted(extra)}")
        if not isinstance(cid, str) or not cid.strip():
            _reject(f"clips[{i}].clip معرف غائب/غير نصي: {cid!r}")
        if cid in seen:
            _reject(f"{cid}: معرف كليب مكرر مرفوض")
        seen.add(cid)
        if "start" not in c or "end" not in c:
            _reject(f"{cid}: نافذة start/end غائبة")
        start = _window_num(c["start"], f"{cid}.start")
        end = _window_num(c["end"], f"{cid}.end")
        if start >= end:
            _reject(f"{cid}: نافذة فارغة start={start} >= "
                    f"end={end} مرفوضة")
        raw = c.get("state")
        if raw is None:
            plan = _single_plan(None)
        else:
            try:
                plan = _single_plan(raw)
            except Reject as e:
                _reject(f"{cid}: {e}")
        ew = [f"{cid}: {w}" for w in plan["warnings"]]
        entries.append({
            "clip": cid, "start": start, "end": end,
            "applied": plan["applied"],
            "identity": plan["identity"],
            "stages": plan["stages"],
            "order": plan.get("order", []),
            "warnings": ew, "_agg": plan.get("_agg")})
        warnings += ew
    entries.sort(key=lambda e: e["start"])
    for a, b in zip(entries, entries[1:]):
        if b["start"] < a["end"] - 1e-6:
            _reject(f"نوافذ متداخلة {a['clip']} "
                    f"[{a['start']},{a['end']}] و{b['clip']} "
                    f"[{b['start']},{b['end']}] مرفوضة "
                    "(التجاور مسموح)")
    adjacent_pairs = [[a["clip"], b["clip"]]
                      for a, b in zip(entries, entries[1:])
                      if abs(b["start"] - a["end"]) <= 1e-6]
    if xf_adj and not adjacent_pairs:
        _reject("crossfade_adjacent=True بلا زوج نوافذ "
                "متجاورة (حد مشترك) مرفوضة — المزج المباشر "
                "لا ينطبق على نوافذ منفصلة بفجوات")
    applied = any(e["applied"] for e in entries)
    if applied:
        warnings.append(
            "Fusion لكل كليب في نافذته فقط وخارجها هوية؛ "
            "تقريبات Glow/ظل وحجم النص وخلفية المكشوف "
            "السوداء كما الصيغة العالمية")
    plan = {"applied": applied, "identity": not applied,
            "legacy": False, "spec_format": "clips",
            "crossfade_ms": xf_ms,
            "stages": sorted({st for e in entries
                               for st in e["stages"]}),
            "clips": [{k: e[k] for k in
                       ("clip", "start", "end", "applied",
                        "identity", "stages", "order", "warnings")}
                      for e in entries],
            "warnings": warnings,
            "summary": {
                "windows": [{"clip": e["clip"],
                             "start": e["start"], "end": e["end"],
                             "applied": e["applied"]}
                            for e in entries],
                "clips": len(entries),
                "crossfade_ms": xf_ms,
                "applied_clips": sum(e["applied"]
                                     for e in entries)},
            "standalone_reencode": applied,
            "_entries": entries}
    if xf_adj:
        plan["crossfade_adjacent"] = True
        plan["adjacent_pairs"] = adjacent_pairs
        plan["summary"]["crossfade_adjacent"] = True
        plan["summary"]["adjacent_pairs"] = adjacent_pairs
    return plan


def fusion_plan(spec) -> dict:
    """None/هوية ← applied=False؛ clips[] لكل كليب في نافذته؛
    أو صيغة قديمة عالمية بسلوكها الحرفي؛ الخلط رفض مسمّى."""
    if isinstance(spec, (str, bytes)):
        try:
            parsed = json.loads(spec, object_pairs_hook=_no_dup)
        except Reject:
            raise
        except Exception as e:
            _reject(f"JSON Fusion غير صالح: {e}")
        if isinstance(parsed, dict) and "clips" in parsed:
            return _clips_plan(parsed)
        if isinstance(parsed, dict) \
                and ("crossfade_ms" in parsed
                     or "crossfade_adjacent" in parsed):
            _reject("crossfade_ms/crossfade_adjacent بلا clips "
                    "مرفوضة — حدود نوافذ صيغة clips[] فقط، "
                    "والصيغة القديمة العالمية بسلوكها الحرفي "
                    "بلا crossfade")
        return _single_plan(spec)
    if isinstance(spec, dict) and "clips" in spec:
        return _clips_plan(spec)
    if isinstance(spec, dict) and ("crossfade_ms" in spec
                                   or "crossfade_adjacent"
                                   in spec):
        _reject("crossfade_ms/crossfade_adjacent بلا clips "
                "مرفوضة — حدود نوافذ صيغة clips[] فقط، "
                "والصيغة القديمة العالمية بسلوكها الحرفي "
                "بلا crossfade")
    return _single_plan(spec)


def _fps_of(stream):
    for key in ("r_frame_rate", "avg_frame_rate"):
        num, _, den = str(stream.get(key) or "").partition("/")
        try:
            fps = float(num) / float(den or 1)
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if math.isfinite(fps) and fps > 0:
            return fps
    _reject("fps المصدر غير قابل للقياس لنوافذ clips "
            f"(r_frame_rate={stream.get('r_frame_rate')!r})")


def _clips_segments(plan, fps, duration, frames):
    """تقسيم [0,المدة] عند حدود النوافذ إطاريًا (مرآة Qualifier)."""
    if duration is None or not math.isfinite(duration) \
            or duration <= 0:
        _reject(f"مدة برنامج غير قابلة للقياس لنوافذ clips: "
                f"{duration!r}")
    total = frames if frames and frames > 0 \
        else int(round(duration * fps))
    if total <= 0:
        _reject("مدة/إطارات برنامج صفرية لنوافذ clips")
    warnings, entries = [], plan["_entries"]
    for e in entries:
        cid = e["clip"]
        if e["start"] >= duration:
            _reject(f"{cid}: start={e['start']} عند/بعد مدة "
                    f"البرنامج {round(duration, 3)} مرفوض")
        eff_end = min(e["end"], duration)
        if e["end"] > duration + 1e-9:
            warnings.append(
                f"{cid}: end={e['end']} يتجاوز مدة البرنامج "
                f"{round(duration, 3)} قُص إلى "
                f"{round(eff_end, 3)}")
        e["effective_end"] = eff_end
        e["_f0"] = min(total, max(0, int(round(e["start"] * fps))))
        e["_f1"] = min(total, max(0, int(round(eff_end * fps))))
        if e["_f0"] >= total:
            _reject(f"{cid}: start={e['start']} بعد آخر إطار "
                    "في البرنامج مرفوض")
        if e["_f1"] <= e["_f0"]:
            _reject(f"{cid}: نافذة [{e['start']},{e['end']}] "
                    f"أضيق من إطار بعد تقريب حدودها عند "
                    f"fps={fps:g} مرفوضة")
        for name, t, f in (("start", e["start"], e["_f0"]),
                           ("end", eff_end, e["_f1"])):
            if name == "end" and e["end"] > duration + 1e-9:
                continue
            shift_ms = abs(f / fps - t) * 1000
            if shift_ms > 1:
                warnings.append(
                    f"{cid}: حد {name}={t} غير مصطف على إطار "
                    f"(fps={fps:g}) قُرّب إلى "
                    f"{round(f / fps, 3)} بانزياح "
                    f"{round(shift_ms, 1)}ms")
    for a, b in zip(entries, entries[1:]):
        if b["_f0"] < a["_f1"]:
            _reject(f"نوافذ {a['clip']} و{b['clip']} تتداخل "
                    "إطاريًا بعد تقريب الحدود مرفوضة")
    bounds = sorted({0, total}
                    | {e["_f0"] for e in entries}
                    | {e["_f1"] for e in entries})
    segments = []
    for f0, f1 in zip(bounds, bounds[1:]):
        if f1 <= f0:
            continue
        entry = next((e for e in entries
                      if e["_f0"] <= f0 < e["_f1"]), None)
        segments.append({"f0": f0, "f1": f1, "entry": entry,
                         "rendered": bool(entry
                                          and entry["applied"])})
    report = [{"start": round(sg["f0"] / fps, 3),
               "end": round(sg["f1"] / fps, 3),
               "clip": sg["entry"]["clip"] if sg["entry"] else None,
               "rendered": sg["rendered"]} for sg in segments]
    return segments, warnings, report


def _clips_summary(plan, fps, segments):
    summary = {
        "windows": [{"clip": e["clip"],
                     "start": round(e["_f0"] / fps, 3),
                     "end": round(e["_f1"] / fps, 3),
                     "declared_start": e["start"],
                     "declared_end": e["end"],
                     "effective_end": round(e["effective_end"], 3),
                     "applied": e["applied"]}
                    for e in plan["_entries"]],
        "segments": segments,
        "clips": len(plan["_entries"]),
        "crossfade_ms": plan.get("crossfade_ms", 0),
        "applied_clips": sum(e["applied"]
                             for e in plan["_entries"])}
    if plan.get("crossfade_adjacent"):
        summary["crossfade_adjacent"] = True
        summary["adjacent_pairs"] = plan["adjacent_pairs"]
    return summary


def _hsl_hex(h, s, l):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, l / 100, s / 100)
    return "0x%02x%02x%02x" % (round(r * 255), round(g * 255),
                               round(b * 255))


def _matrix_filter(m):
    """مصفوفة 3x3: colorchannelmixer إن ضمن ±2 وإلا geq حرفية."""
    flat = [c for row in m for c in row]
    if all(abs(c) <= 2 for c in flat):
        keys = ("rr", "rg", "rb", "gr", "gg", "gb", "br", "bg", "bb")
        return "colorchannelmixer=" + ":".join(
            f"{k}={_n(c)}" for k, c in zip(keys, flat))
    exprs = []
    for i, ch in enumerate(("r", "g", "b")):
        exprs.append(
            f"{ch}='clip(floor({_n(m[i][0])}*r(X,Y)"
            f"+{_n(m[i][1])}*g(X,Y)+{_n(m[i][2])}*b(X,Y)"
            f"+0.5),0,255)'")
    return "geq=" + ":".join(exprs)


def _hue_matrix(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [
        [0.213 + c * 0.787 - s * 0.213, 0.715 - c * 0.715 - s * 0.715,
         0.072 - c * 0.072 + s * 0.928],
        [0.213 - c * 0.213 + s * 0.143, 0.715 + c * 0.285 + s * 0.140,
         0.072 - c * 0.072 - s * 0.283],
        [0.213 - c * 0.213 - s * 0.787, 0.715 - c * 0.715 + s * 0.715,
         0.072 + c * 0.928 + s * 0.072]]


def _sat_matrix(s):
    return [
        [0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s],
        [0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s],
        [0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s]]


def build_filter_complex(agg, w, h, fps, duration, text_files,
                         in_label="[0:v]", out_label="[vout]",
                         prefix="f"):
    """filter_complex من in_label إلى out_label (rgb ثم yuv420p).
    الافتراضي [0:v]→[vout] حرفيًا كما كان؛ مقاطع clips بوسوم
    وبادئة خاصة حتى لا تتصادم الوسوم في غراف واحد."""
    parts = []
    cur = in_label
    idx = [0]

    def nxt():
        idx[0] += 1
        return f"[{prefix}{idx[0]}]"

    def chain(filt):
        nonlocal cur
        out = nxt()
        parts.append(f"{cur}{filt}{out}")
        cur = out

    chain("format=rgb24")
    for seg in agg["segs"]:
        if seg[0] == "blur":
            chain(f"gblur=sigma={_n(seg[1])}")
        else:
            _, radius, strength, hue = seg
            a, b, out = nxt(), nxt(), nxt()
            tint = _hsl_hex(hue, 90, 60)
            tr, tg, tb = (int(tint[2:4], 16) / 255,
                          int(tint[4:6], 16) / 255,
                          int(tint[6:8], 16) / 255)
            parts.append(f"{cur}split{a}{b}")
            glow = nxt()
            parts.append(
                f"{b}gblur=sigma={_n(max(radius / 2, 0.1))},"
                f"colorchannelmixer=rr={_n(tr)}:gg={_n(tg)}"
                f":bb={_n(tb)}{glow}")
            parts.append(
                f"{a}{glow}blend=all_mode=screen:"
                f"all_opacity={_n(strength / 100)}{out}")
            cur = out
    col = agg["color"]
    if not col["neutral"]:
        if col["hue"]:
            chain(_matrix_filter(_hue_matrix(col["hue"])))
        if col["saturation"] != 1:
            chain(_matrix_filter(_sat_matrix(col["saturation"])))
        if col["slope"] != 1 or col["intercept"] != 0:
            e = (f"clip({_n(col['slope'] * 255)}*val/255"
                 f"+{_n(col['intercept'] * 255)}+0.5,0,255)")
            chain(f"lutrgb=r='{e}':g='{e}':b='{e}'")
    tr = agg["transform"]
    if agg["opacity"] < 1 or not tr["neutral"]:
        chain("format=rgba")
        if agg["opacity"] < 1:
            chain(f"colorchannelmixer=aa={_n(agg['opacity'])}")
        sw, sh = w, h
        if not tr["neutral"]:
            sw = max(2, round(w * tr["scale"]) // 2 * 2)
            sh = max(2, round(h * tr["scale"]) // 2 * 2)
            chain(f"scale={sw}:{sh}:flags=lanczos")
            if tr["rotation"]:
                rad = math.radians(tr["rotation"])
                chain(f"rotate={_n(rad)}:ow=rotw({_n(rad)})"
                      f":oh=roth({_n(rad)}):c=black@0")
        # تركيب على أسود دائمًا هنا: Opacity وحده بلا Transform
        # يحتاجه وإلا أُسقطت الألفا في format=rgb24 بلا أثر
        ox = round((w - sw) / 2 + tr["x"] / 100 * sw)
        oy = round((h - sh) / 2 + tr["y"] / 100 * sh)
        bg, out = nxt(), nxt()
        parts.append(
            f"color=c=black:s={w}x{h}:r={_n(fps)}"
            f":d={_n(duration)},format=rgba{bg}")
        parts.append(
            f"{bg}{cur}overlay=x={ox}:y={oy}:shortest=1{out}")
        cur = out
        chain("format=rgb24")
    for p in agg["backgrounds"]:
        bg, out = nxt(), nxt()
        parts.append(
            f"color=c={_hsl_hex(p['hue'], p['saturation'], p['lightness'])}"
            f":s={w}x{h}:r={_n(fps)}:d={_n(duration)},format=rgb24{bg}")
        parts.append(
            f"{cur}{bg}blend=all_mode=overlay:"
            f"all_opacity={_n(p['opacity'] / 100)}{out}")
        cur = out
    font = next((f for f in _FONT_CANDIDATES if os.path.isfile(f)),
                None)
    for p, tf in zip(agg["texts"], text_files):
        if not font:
            _reject("لا خط عربي متاح لعقدة Text في التصدير")
        size = max(8, round(p["size"] * h / 720))
        color = _hsl_hex(p["hue"], 85, 72)
        alpha = _n(p["opacity"] / 100)
        shadow = _hsl_hex(p["hue"], 90, 55)
        chain(
            f"drawtext=fontfile='{font}':textfile='{tf}'"
            f":fontsize={size}:fontcolor={color}@{alpha}"
            f":x=(w-text_w)/2:y=h*{_n(p['posY'] / 100)}-text_h/2"
            f":shadowcolor={shadow}@{alpha}"
            f":shadowx={max(1, round(p['glow'] / 5))}"
            f":shadowy={max(1, round(p['glow'] / 5))}")
    parts.append(f"{cur}format=yuv420p{out_label}")
    return ";".join(parts)


def _probe(path):
    p = subprocess.run(
        [FFPROBE, "-v", "error", "-show_streams", "-show_format",
         "-of", "json", path], capture_output=True, timeout=120)
    if p.returncode != 0:
        raise Reject(f"إدخال غير قابل للفحص (ffprobe): {path}")
    return json.loads(p.stdout.decode("utf-8", "replace"))


def _validate_encode(crf, preset, timeout):
    if isinstance(crf, bool) or not isinstance(crf, int) \
            or not 0 <= crf <= 51:
        _reject(f"crf خارج عدد صحيح 0..51: {crf!r}")
    if preset not in _PRESETS_ENC:
        _reject(f"preset ترميز غير معروف: {preset!r}")
    if isinstance(timeout, bool) \
            or not isinstance(timeout, (int, float)) \
            or not math.isfinite(timeout) or timeout <= 0:
        _reject(f"timeout غير صالح: {timeout!r}")


def apply_fusion(src, dst, spec, crf=16, preset="medium",
                 timeout=1800) -> dict:
    plan = fusion_plan(spec)
    _validate_encode(crf, preset, timeout)
    pub = {k: v for k, v in plan.items() if not k.startswith("_")}
    if not plan["applied"]:
        return {**pub, "output": None, "audio": None,
                "note": "هوية/غياب opt-in: لا ملفات ولا تغيير"}
    if not isinstance(src, str) or not os.path.isfile(src):
        _reject(f"ملف إدخال غير موجود: {src!r}")
    if not isinstance(dst, str) or not dst:
        _reject(f"مسار إخراج غير صالح: {dst!r}")
    if os.path.abspath(src) == os.path.abspath(dst):
        return apply_fusion_file(src, spec, crf=crf, preset=preset,
                                 timeout=timeout)
    if os.path.exists(dst):
        _reject(f"الناتج قائم لا يُكتب فوقه: {dst}")
    info = _probe(src)
    streams = info.get("streams") or []
    vids = [s for s in streams if s.get("codec_type") == "video"]
    if not vids:
        _reject(f"لا قناة فيديو في الإدخال: {src}")
    v = vids[0]
    if (v.get("color_transfer") or "") in _HDR_TRC:
        _reject(f"مصدر HDR ({v['color_transfer']}) مرفوض: معاينة "
                f"Fusion sRGB ولا تُطبق على PQ/HLG بصمت")
    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    if w < 2 or h < 2:
        _reject("أبعاد فيديو غير صالحة في الإدخال")
    try:
        num, den = (v.get("avg_frame_rate") or "30/1").split("/")
        fps = float(num) / float(den) if float(den) else 30.0
    except (ValueError, ZeroDivisionError):
        fps = 30.0
    if not math.isfinite(fps) or fps <= 0:
        fps = 30.0
    try:
        duration = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        duration = 0.0
    if duration <= 0:
        _reject("مدة الإدخال غير معروفة: خلفيات Fusion تحتاجها")
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    dst_dir = os.path.dirname(os.path.abspath(dst))
    os.makedirs(dst_dir, exist_ok=True)
    text_files = []
    tmp = None
    seg_warnings, seg_report = [], None
    try:
        def _text_files_for(agg):
            out = []
            for p in agg["texts"]:
                fd, tf = tempfile.mkstemp(
                    prefix=".fusion-text-", suffix=".txt",
                    dir=dst_dir)
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write(p["text"])
                text_files.append(tf)
                out.append(tf)
            return out
        if plan.get("spec_format") == "clips":
            fps = _fps_of(v)
            try:
                frames = int(v.get("nb_frames") or 0)
            except (TypeError, ValueError):
                frames = 0
            segments, seg_warnings, seg_report = \
                _clips_segments(plan, fps, duration, frames)
            parts = [f"[0:v]split={len(segments)}"
                     + "".join(f"[sp{i}]"
                               for i in range(len(segments)))]
            xf_ms_all = plan.get("crossfade_ms", 0)
            adj_on = plan.get("crossfade_adjacent") is True

            def _ramp_frames(sg):
                seg_frames = sg["f1"] - sg["f0"]
                if xf_ms_all > 0 and seg_frames >= 2:
                    return min(
                        max(1, int(round(
                            xf_ms_all / 1000 * fps))),
                        seg_frames // 2)
                return 0

            left_direct = [False] * len(segments)
            right_direct = [False] * len(segments)
            if adj_on:
                _pairs = 0
                for i in range(len(segments) - 1):
                    a, b = segments[i], segments[i + 1]
                    if a["entry"] is not None \
                            and b["entry"] is not None \
                            and a["f1"] == b["f0"] \
                            and abs(b["entry"]["start"]
                                    - a["entry"]["end"]) <= 1e-6:
                        if _ramp_frames(a) \
                                + _ramp_frames(b) == 0:
                            _reject(
                                f"زوج متجاور "
                                f"{a['entry']['clip']}/"
                                f"{b['entry']['clip']} مقطعاه "
                                "إطار واحد لكل منهما — لا "
                                "إطارات منحدر للمزج المباشر "
                                "المطلوب صراحة مرفوض صفر ناتج")
                        _pairs += 1
                        right_direct[i] = left_direct[i + 1] = True
                if not _pairs:
                    _reject("crossfade_adjacent=True بلا حد "
                            "مشترك إطاري بين نافذتين "
                            "متجاورتين مرفوضة صفر ناتج")
                for i, rep_seg in enumerate(seg_report):
                    rep_seg["adjacent_direct"] = bool(
                        left_direct[i] or right_direct[i])

            def _branch(entry, in_label, out_label, prefix,
                        seg_dur):
                if entry is not None and entry["applied"]:
                    sub = build_filter_complex(
                        entry["_agg"], w, h, fps, seg_dur + 1,
                        _text_files_for(entry["_agg"]),
                        in_label=in_label,
                        out_label=out_label, prefix=prefix)
                    return sub.replace(
                        f"format=yuv420p{out_label}",
                        "format=yuv420p,setsar=1"
                        f",settb=AVTB{out_label}")
                return (f"{in_label}fps={_n(fps)}"
                        ",format=yuv420p,setsar=1"
                        f",settb=AVTB{out_label}")

            for i, sg in enumerate(segments):
                if adj_on and sg["entry"] is not None \
                        and (left_direct[i] or right_direct[i]):
                    # مزج مباشر حول الحد المشترك: أساس حالة
                    # الطرف السابق (أو الحالة نفسها) وفوقه
                    # حالة التالي بـalpha smoothstep واحد
                    # بعيّنة مركز الإطار ممتد بمنحدرَي
                    # الطرفين، بلا مرور بالهوية عند الحد؛
                    # منحدر الهوية عند الطرف الخارجي فقط،
                    # وكليب هوية يشارك بفرع identity نفسه
                    seg_frames = sg["f1"] - sg["f0"]
                    seg_dur = seg_frames / fps
                    half = 0.5 / fps
                    r_cur = _ramp_frames(sg)
                    r_prev = (_ramp_frames(segments[i - 1])
                              if left_direct[i] else 0)
                    r_next = (_ramp_frames(segments[i + 1])
                              if right_direct[i] else 0)
                    layers = []
                    if left_direct[i]:
                        layers.append(
                            (segments[i - 1]["entry"], None, 0))
                        layers.append(
                            (sg["entry"],
                             [("in", 0.0,
                               (r_prev + r_cur) / fps)],
                             half + r_prev / fps))
                    else:
                        layers.append((sg["entry"], None, 0))
                    if right_direct[i]:
                        layers.append(
                            (segments[i + 1]["entry"],
                             [("in",
                               (seg_frames - r_cur) / fps,
                               (r_cur + r_next) / fps)],
                             half))
                    need_in = not left_direct[i]
                    need_out = not right_direct[i]
                    gap_needed = r_cur > 0 \
                        and (need_in or need_out)
                    n_in = len(layers) \
                        + (1 if gap_needed else 0)
                    trim = (f"[sp{i}]trim=start_frame={sg['f0']}"
                            f":end_frame={sg['f1']},"
                            f"setpts=PTS-STARTPTS")
                    parts.append(trim + f"[adj{i}t]")
                    parts.append(
                        f"[adj{i}t]split={n_in}" + "".join(
                            f"[adj{i}in{j}]"
                            for j in range(n_in)))
                    for j, (entry, _f, _sh) in enumerate(layers):
                        parts.append(_branch(
                            entry, f"[adj{i}in{j}]",
                            f"[adj{i}b{j}]", f"adj{i}l{j}f",
                            seg_dur))
                    cur = f"[adj{i}b0]"
                    for j in range(1, len(layers)):
                        _e, fades, shift = layers[j]
                        fade_s = ",".join(
                            f"fade=t={t}:st={st:.6f}"
                            f":d={d:.6f}:alpha=1"
                            for t, st, d in fades)
                        parts.append(
                            f"[adj{i}b{j}]format=yuva420p"
                            ",settb=AVTB,"
                            f"setpts='PTS+{shift:.6f}/TB',"
                            f"{fade_s},"
                            "lutyuv=a='clip(val*val*"
                            "(765-2*val)/65025\\,0\\,255)',"
                            f"setpts='PTS-{shift:.6f}/TB'"
                            f",setsar=1[adj{i}a{j}]")
                        nxt = (f"[st{i}]"
                               if j == len(layers) - 1
                               and not gap_needed
                               else f"[adj{i}o{j}]")
                        parts.append(
                            f"{cur}[adj{i}a{j}]overlay=0:0"
                            ":format=yuv420,setsar=1"
                            f",settb=AVTB{nxt}")
                        cur = nxt
                    if gap_needed:
                        ramp = r_cur / fps
                        fades = []
                        if need_in:
                            fades.append(
                                f"fade=t=in:st=0"
                                f":d={ramp:.6f}:alpha=1")
                        if need_out:
                            fades.append(
                                f"fade=t=out"
                                f":st={seg_dur - ramp:.6f}"
                                f":d={ramp:.6f}:alpha=1")
                        parts.append(
                            f"{cur}format=yuva420p,settb=AVTB,"
                            f"setpts='PTS+{half:.6f}/TB',"
                            + ",".join(fades) + ","
                            "lutyuv=a='clip(val*val*"
                            "(765-2*val)/65025\\,0\\,255)',"
                            f"setpts='PTS-{half:.6f}/TB'"
                            f",setsar=1[adj{i}ga]")
                        parts.append(_branch(
                            None, f"[adj{i}in{len(layers)}]",
                            f"[adj{i}go]", f"adj{i}gf",
                            seg_dur))
                        parts.append(
                            f"[adj{i}go][adj{i}ga]overlay=0:0"
                            ":format=yuv420,setsar=1"
                            f",settb=AVTB[st{i}]")
                    continue
                trim = (f"[sp{i}]trim=start_frame={sg['f0']}"
                        f":end_frame={sg['f1']},"
                        f"setpts=PTS-STARTPTS")
                if not sg["rendered"]:
                    parts.append(
                        trim + f",fps={_n(fps)},format=yuv420p"
                        f",setsar=1,settb=AVTB[st{i}]")
                else:
                    e = sg["entry"]
                    seg_frames = sg["f1"] - sg["f0"]
                    seg_dur = seg_frames / fps
                    xf_ms = plan.get("crossfade_ms", 0)
                    ramp_f = min(
                        max(1, int(round(xf_ms / 1000 * fps))),
                        seg_frames // 2) \
                        if xf_ms > 0 and seg_frames >= 2 else 0
                    sub = build_filter_complex(
                        e["_agg"], w, h, fps, seg_dur + 1,
                        _text_files_for(e["_agg"]),
                        in_label=f"[in{i}]",
                        out_label=f"[st{i}]", prefix=f"c{i}f")
                    if ramp_f:
                        # مزج smoothstep مع الهوية عند الحدين
                        # داخل النافذة (مرآة عقد التلوين):
                        # alpha خطي fade بعيّنة مركز الإطار ثم
                        # lutyuv يحوّله smoothstep، وoverlay فوق
                        # الهوية؛ المدة/الإطارات بلا تغيير
                        ramp = ramp_f / fps
                        half = 0.5 / fps
                        fade = (
                            "format=yuva420p,settb=AVTB,"
                            f"setpts='PTS+{half:.6f}/TB',"
                            f"fade=t=in:st=0:d={ramp:.6f}:alpha=1,"
                            f"fade=t=out:st={seg_dur - ramp:.6f}"
                            f":d={ramp:.6f}:alpha=1,"
                            "lutyuv=a='clip(val*val*"
                            "(765-2*val)/65025\\,0\\,255)',"
                            f"setpts='PTS-{half:.6f}/TB',setsar=1")
                        parts.append(
                            trim + f",split=2[xfp{i}][xfi{i}]")
                        parts.append(f"[xfp{i}]null[in{i}]")
                        sub = sub.replace(
                            f"format=yuv420p[st{i}]",
                            f"{fade}[xfpo{i}]")
                        parts.append(sub)
                        parts.append(
                            f"[xfi{i}]fps={_n(fps)}"
                            ",format=yuv420p,setsar=1"
                            f",settb=AVTB[xfio{i}]")
                        parts.append(
                            f"[xfio{i}][xfpo{i}]overlay=0:0"
                            ":format=yuv420,setsar=1"
                            f",settb=AVTB[st{i}]")
                    else:
                        parts.append(trim + f"[in{i}]")
                        # sub ينتهي format=yuv420p[st{i}]؛ نضيف
                        # setsar/settb قبل الوسم الأخير
                        sub = sub.replace(
                            f"format=yuv420p[st{i}]",
                            "format=yuv420p,setsar=1"
                            f",settb=AVTB[st{i}]")
                        parts.append(sub)
            parts.append(
                "".join(f"[st{i}]" for i in range(len(segments)))
                + f"concat=n={len(segments)}:v=1:a=0[vout]")
            graph = ";".join(parts)
        else:
            graph = build_filter_complex(
                plan["_agg"], w, h, fps, duration + 1,
                _text_files_for(plan["_agg"]))
        fd, tmp = tempfile.mkstemp(prefix=".fusion-", suffix=".mp4",
                                   dir=dst_dir)
        os.close(fd)
        cmd = [FFMPEG, "-y", "-v", "error", "-i", src,
               "-filter_complex", graph,
               "-map", "[vout]", "-map", "0:a?",
               "-map_metadata", "0", "-map_chapters", "0",
               "-c:v", "libx264", "-crf", str(crf),
               "-preset", preset, "-pix_fmt", "yuv420p",
               "-color_range", "tv", "-c:a", "copy",
               "-shortest", tmp]
        try:
            p = subprocess.run(cmd, capture_output=True,
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"ffmpeg تجاوز المهلة ({timeout}ث)")
        if p.returncode != 0:
            raise RuntimeError(
                f"ffmpeg فشل ({p.returncode}): "
                f"{p.stderr.decode('utf-8', 'replace')[-1200:]}")
        if os.path.getsize(tmp) == 0:
            raise RuntimeError("ناتج ffmpeg فارغ — لم يُستبدل شيء")
        with open(tmp, "rb") as fh:
            os.fsync(fh.fileno())
        os.replace(tmp, dst)
        tmp = None
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
        for tf in text_files:
            if os.path.exists(tf):
                os.unlink(tf)
    if plan.get("spec_format") == "clips":
        pub = {**pub,
               "warnings": pub["warnings"] + seg_warnings,
               "summary": _clips_summary(plan, fps, seg_report)}
    return {**pub, "filter_complex": graph, "output": dst,
            "audio": "copy" if has_audio else "none",
            "duration_s": duration,
            "note": ("crossfade حدود نوافذ "
                     f"{plan.get('crossfade_ms', 0):g}ms مزج "
                     "smoothstep مع الهوية داخل النافذة"
                     + (" ومباشر بين المتجاورين بلا مرور "
                        "بالهوية عند الحد المشترك"
                        if plan.get("crossfade_adjacent")
                        else "")
                     + "؛ "
                     if plan.get("crossfade_ms", 0) > 0 else "")
                    + "تمريرة إعادة ترميز مستقلة؛ الصوت منسوخ؛ "
                    "الناتج yuv420p ‏8-بت؛ تركيب معاينة الواجهة "
                    "بتقريبات معلنة"}


def apply_fusion_file(path, spec, crf=16, preset="medium",
                      timeout=1800) -> dict:
    plan = fusion_plan(spec)
    pub = {k: v for k, v in plan.items() if not k.startswith("_")}
    if not plan["applied"]:
        return {**pub, "path": path, "output": None,
                "note": "هوية/غياب opt-in: الملف لم يُلمس"}
    fd, staging = tempfile.mkstemp(
        prefix=".fusion-", suffix=".mp4",
        dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    os.unlink(staging)
    try:
        rep = apply_fusion(path, staging, spec, crf=crf,
                           preset=preset, timeout=timeout)
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    return {**rep, "path": path, "output": path}


def _cli(argv) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Fusion للتصدير")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("خطة", "plan"):
        p = sub.add_parser(name)
        p.add_argument("--spec-json")
        p.add_argument("--spec-file")
    for name in ("تطبيق", "apply"):
        p = sub.add_parser(name)
        p.add_argument("src")
        p.add_argument("dst", nargs="?")
        p.add_argument("--spec-json")
        p.add_argument("--spec-file")
        p.add_argument("--crf", type=int, default=16)
        p.add_argument("--preset", default="medium")
    a = ap.parse_args(argv)
    spec = None
    if a.spec_file:
        with open(a.spec_file, encoding="utf-8") as fh:
            spec = fh.read()
    elif a.spec_json:
        spec = a.spec_json
    try:
        if a.cmd in ("خطة", "plan"):
            rep = fusion_plan(spec)
            rep = {k: v for k, v in rep.items()
                   if not k.startswith("_")}
        elif a.dst:
            rep = apply_fusion(a.src, a.dst, spec, crf=a.crf,
                               preset=a.preset)
        else:
            rep = apply_fusion_file(a.src, spec, crf=a.crf,
                                    preset=a.preset)
    except Reject as e:
        print(json.dumps({"ok": False, "error": str(e)},
                         ensure_ascii=False))
        return 2
    except RuntimeError as e:
        print(json.dumps({"ok": False, "error": str(e)},
                         ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, **rep}, ensure_ascii=False,
                     default=str))
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(_cli(sys.argv[1:]))
