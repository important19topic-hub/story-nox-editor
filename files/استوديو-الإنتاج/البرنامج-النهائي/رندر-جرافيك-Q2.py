#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
رندر جرافيك SVG/supersample Q2 من design tokens واحد
=======================================================
المصدر: مكتبة البرومبتات Prompt Q2 + تدقيق Q و01–16 (بند Q2 جزئي):
«ولا رندر جرافيك SVG أو 2–4x supersample منهجي (grep svg = واجهة
فقط)» ومتطلب المكتبة: «Graphics rendered as vector (SVG) or at
2–4x target resolution raster — never upscaled from a small source»
+ anti-aliasing + منطقة آمنة + مطابقة design-token حرفيًا.

الوحدة: تبني SVG (نص/صندوق/شريط) من design-tokens.json المجاور
حصرًا (ألوان/فونت/نصف قطر/هوامش آمنة)، وترندر raster عند 2–4x ثم
تصغّر LANCZOS لمقاس الهدف، وتقيس نعومة الحواف (نسبة بكسلات وسيطة)
مقابل رندر 1x، وترفض upscale مصدر أصغر من الهدف، وتدقق أي لون
مُدخل يدويًا ضد التوكنات. كتابة ملف من CLI فقط وبمسار صريح؛
handle_request يعيد SVG/قياسات بلا كتابة.

burn-in: burn_in_plan يعيد جزء filtergraph (overlay بتوقيت معلن
start_s/end_s إلزامي) يُركَّب داخل ترميز التصدير النهائي الواحد —
لا إعادة ترميز ثانية بعد التصدير (Q1). burn_in_video برهان مستقل
على ملف قائم ويعلن standalone_reencode=True صراحة؛ ليس المسار
المفضل للإنتاج. ربط الخطة ببرنامج.py خطوة منسق لاحقة.

حد صادق: رندر PIL للنص العربي بلا تشكيل/اتجاه كامل (لا libraqm
مضمون) — SVG يحمل النص الأصلي لمحرك متجهات، والقياس على حواف
الصندوق/الشريط والنص كما رُسم؛ الحكم البصري النهائي بشري/هاتف.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TOKENS_PATH = os.path.join(HERE, "design-tokens.json")
MIN_SCALE, MAX_SCALE = 2, 4          # مكتبة Q2: 2–4x حصرًا
SAFE_FRACTION = 0.05                 # title-safe معلن عند غياب توكن كسري
FORBIDDEN_KEYS = ("publish", "نشر", "delete", "حذف", "paid", "مدفوع",
                  "auto_apply", "auto_delete", "self_approve", "اعتماد_ذاتي",
                  "command", "shell")


def load_tokens(path=TOKENS_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _hex_rgb(value):
    v = str(value).lstrip("#")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def _font(tokens, size):
    for cand in tokens.get("fonts", {}).get("arabic_font_candidates", []):
        path = cand.get("absolute")
        if not path and cand.get("relative_to_program"):
            path = os.path.normpath(os.path.join(
                HERE, *cand["relative_to_program"]))
        if path and os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size), path
            except OSError:
                continue
    raise FileNotFoundError("لا خط عربي متاح للرندر — أوقف بدل تصدير عربي مكسور")


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate_spec(spec, tokens=None):
    """يرجع (errors, normalized). ألوان يدوية مخالفة للتوكن تُرفض."""
    tokens = tokens or load_tokens()
    errors = []
    if not isinstance(spec, dict):
        return ["spec يجب أن يكون كائنًا"], {}
    w, h = spec.get("width"), spec.get("height")
    if not _is_int(w) or not _is_int(h) \
            or not (16 <= w <= 7680) or not (16 <= h <= 4320):
        errors.append("width/height أعداد صحيحة ضمن 16..7680×4320 مطلوبة")
        w, h = 1280, 720
    scale = spec.get("scale", 3)
    if not _is_int(scale) or scale not in (2, 3, 4):
        # 3.0 كان يمر (3.0==3) ثم ينهار الرندر؛ النوع جزء من العقد
        errors.append(f"scale يجب أن يكون عددًا صحيحًا 2 أو 3 أو 4 (Q2)، لا {scale!r}")
        scale = 3
    font_size = spec.get("font_size", tokens["fonts"]["caption_size_px"])
    if not _is_int(font_size) or not (8 <= font_size <= 1024):
        errors.append(f"font_size عدد صحيح ضمن 8..1024 مطلوب، لا {font_size!r}")
        font_size = int(tokens["fonts"]["caption_size_px"])
    text = str(spec.get("text") or "").strip()
    if not text:
        errors.append("text مطلوب")
    colors = tokens["colors"]
    allowed = {str(v).lower() for v in colors.values()
               if isinstance(v, str) and v.startswith("#")}
    for key in ("text_color", "accent_color", "box_color"):
        if spec.get(key) and str(spec[key]).lower() not in allowed:
            errors.append(f"{key}={spec[key]} لا يطابق design-tokens — "
                          "لا قيم جرافيك خارج التوكنات")
    # مقاس مصدر حاضر بنوع غير صحيح كان يتجاوز حظر upscale صامتًا
    for key, target in (("source_width", w), ("source_height", h)):
        src = spec.get(key)
        if src is None:
            continue
        if not _is_int(src) or src <= 0:
            errors.append(f"{key} عدد صحيح موجب مطلوب، لا {src!r}")
        elif src < target:
            errors.append(f"upscale محظور: مصدر {src}px أصغر من هدف {target}px")
    # توقيت burn-in اختياري لأصل PNG/SVG، إلزامي الزوج إن حُضر:
    # نصف توقيت أو NaN/bool كان سيمرّ إلى enable في ffmpeg صامتًا
    start_s, end_s = spec.get("start_s"), spec.get("end_s")
    if (start_s is None) != (end_s is None):
        errors.append("start_s/end_s يُعلنان معًا أو لا يُعلنان")
        start_s = end_s = None
    elif start_s is not None:
        if any(isinstance(v, bool) or not isinstance(v, (int, float))
               or not math.isfinite(v) for v in (start_s, end_s)):
            errors.append(f"start_s/end_s أعداد منتهية مطلوبة، لا "
                          f"{start_s!r}/{end_s!r}")
            start_s = end_s = None
        elif start_s < 0 or end_s <= start_s:
            errors.append(f"توقيت burn-in غير صالح: start_s={start_s} "
                          f"end_s={end_s} (يلزم 0<=start<end)")
            start_s = end_s = None
        else:
            start_s, end_s = round(float(start_s), 3), round(float(end_s), 3)
    norm = {"width": w, "height": h, "scale": scale, "text": text,
            "start_s": start_s, "end_s": end_s,
            "text_color": spec.get("text_color") or colors["caption_text"],
            "accent_color": spec.get("accent_color") or colors["ui_accent"],
            "box_color": spec.get("box_color") or colors["ui_bg"],
            "font_family": tokens["fonts"]["caption_family"],
            "font_size": font_size,
            "radius": int(tokens["radii"]["caption_box_px"])}
    if text and not errors:
        # النص نفسه داخل المنطقة الآمنة لا الصندوق فقط: قياس فعلي
        # بالفونت، تصغير تدريجي حتى حد التوكن الأدنى، ثم رفض صريح
        # بدل قصّ صامت خارج الإطار.
        inner = w - 2 * round(w * SAFE_FRACTION) - 32
        min_size = min(font_size,
                       int(tokens["fonts"].get("caption_min_size_px", 24)))
        size = font_size
        while size > min_size and _text_width(text, tokens, size) > inner:
            size = max(min_size, int(size * 0.9))
        if _text_width(text, tokens, size) > inner:
            errors.append(
                f"text لا يتسع داخل المنطقة الآمنة ({inner}px) حتى عند "
                f"أدنى مقاس {min_size}px — قصّره أو كبّر الهدف")
        norm["font_size"] = size
        norm["font_size_requested"] = font_size
    return errors, norm


def _text_width(text, tokens, size):
    font, _ = _font(tokens, size)
    return ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(text, font=font)


def _layout(norm):
    w, h = norm["width"], norm["height"]
    mx, my = round(w * SAFE_FRACTION), round(h * SAFE_FRACTION)
    box_h = max(norm["font_size"] * 2, round(h * 0.16))
    return {"margin_x": mx, "margin_y": my,
            "box": (mx, h - my - box_h, w - mx, h - my),
            "safe": (mx, my, w - mx, h - my)}


def build_svg(spec, tokens=None):
    tokens = tokens or load_tokens()
    errors, norm = validate_spec(spec, tokens)
    if errors:
        return {"ok": False, "errors": errors}
    lay = _layout(norm)
    x0, y0, x1, y1 = lay["box"]
    bar_w = max(4, round(norm["width"] * 0.008))
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{norm["width"]}" height="{norm["height"]}" '
        f'viewBox="0 0 {norm["width"]} {norm["height"]}">'
        f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" '
        f'rx="{norm["radius"]}" fill="{norm["box_color"]}" fill-opacity="0.82"/>'
        f'<rect x="{x1 - bar_w}" y="{y0}" width="{bar_w}" height="{y1 - y0}" '
        f'fill="{norm["accent_color"]}"/>'
        f'<text x="{norm["width"] // 2}" y="{(y0 + y1) // 2}" '
        f'font-family="{html.escape(norm["font_family"])}" '
        f'font-size="{norm["font_size"]}" fill="{norm["text_color"]}" '
        f'text-anchor="middle" dominant-baseline="middle" '
        f'direction="rtl">{html.escape(norm["text"])}</text></svg>')
    return {"ok": True, "svg": svg, "layout": {k: list(v) if isinstance(v, tuple)
            else v for k, v in lay.items()}, "spec": norm}


def _draw(norm, scale, tokens=None):
    w, h = norm["width"] * scale, norm["height"] * scale
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lay = _layout(norm)
    x0, y0, x1, y1 = [v * scale for v in lay["box"]]
    box_rgb = _hex_rgb(norm["box_color"])
    d.rounded_rectangle([x0, y0, x1, y1], radius=norm["radius"] * scale,
                        fill=box_rgb + (209,))
    bar_w = max(4, round(norm["width"] * 0.008)) * scale
    d.rectangle([x1 - bar_w, y0, x1, y1],
                fill=_hex_rgb(norm["accent_color"]) + (255,))
    font, font_path = _font(tokens or load_tokens(),
                            norm["font_size"] * scale)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2), norm["text"], font=font,
           fill=_hex_rgb(norm["text_color"]) + (255,), anchor="mm")
    return img, font_path


def _edge_softness(img):
    """نعومة الحواف من تدرّج الألفا: حافة صلبة تقفز >64 في بكسل واحد،
    والمموّهة (supersample+تصغير) تتدرج بخطوات أصغر على بكسلات أكثر.
    (ألفا الصندوق نفسه 209 فلا يصلح عدّ الوسيطة وحدها مقياسًا.)"""
    a = np.asarray(img)[..., 3].astype(float)
    grad = np.zeros_like(a)
    grad[:, 1:] = np.maximum(grad[:, 1:], np.abs(np.diff(a, axis=1)))
    grad[1:, :] = np.maximum(grad[1:, :], np.abs(np.diff(a, axis=0)))
    edge = int(np.count_nonzero(grad > 0))
    soft = int(np.count_nonzero((grad > 0) & (grad <= 64)))
    return {"edge_px": edge, "soft_edge_px": soft,
            "soft_fraction": round(soft / edge, 6) if edge else 0.0}


def render_supersampled(spec, tokens=None):
    tokens = tokens or load_tokens()
    errors, norm = validate_spec(spec, tokens)
    if errors:
        return {"ok": False, "errors": errors, "applied": False}
    big, font_path = _draw(norm, norm["scale"], tokens)
    final = big.resize((norm["width"], norm["height"]), Image.LANCZOS)
    one_x, _ = _draw(norm, 1, tokens)
    svg = build_svg(spec, tokens)
    return {"ok": True, "image": final, "svg": svg["svg"],
            "width": norm["width"], "height": norm["height"],
            "scale": norm["scale"],
            "rendered_at": [norm["width"] * norm["scale"],
                            norm["height"] * norm["scale"]],
            "edge_supersampled": _edge_softness(final),
            "edge_1x": _edge_softness(one_x),
            "font_path": font_path, "spec": norm,
            "layout": svg["layout"], "applied": False, "publish": False}


_LABEL_RE = re.compile(r"^[A-Za-z0-9_]+(?::v)?$")
_OUT_LABEL_RE = re.compile(r"^[A-Za-z0-9_]+$")


def burn_in_plan(spec, video_width, video_height, overlay_input_index=1,
                 video_label="0:v", out_label="vout", tokens=None):
    """خطة burn-in لتركيبها في ترميز التصدير النهائي الواحد.

    يعيد {ok, errors, filter, overlay_input_args, spec, layout}:
    المستدعي يضيف overlay_input_args + مسار PNG من write_overlay_png
    مدخلًا إضافيًا، ويركّب filter على مخرج الفيديو قبل الترميز —
    فلا إعادة ترميز ثانية (Q1). مقاس spec المعلن يجب أن يساوي مقاس
    الفيديو حرفيًا (لا scale صامت ولا upscale)؛ غيابه يُملأ من
    الفيديو. التوقيت start_s/end_s إلزامي: جرافيك بلا نافذة زمنية
    معلنة لا يُحرق على الفيديو كله افتراضيًا."""
    errors = []
    if not _is_int(video_width) or not _is_int(video_height) \
            or video_width <= 0 or video_height <= 0:
        errors.append(f"مقاس فيديو صحيح موجب مطلوب، لا "
                      f"{video_width!r}x{video_height!r}")
    if not _is_int(overlay_input_index) or overlay_input_index < 0:
        errors.append(f"overlay_input_index عدد صحيح >=0 مطلوب، لا "
                      f"{overlay_input_index!r}")
    if not isinstance(video_label, str) or not _LABEL_RE.match(video_label):
        errors.append(f"video_label غير صالح: {video_label!r}")
    if not isinstance(out_label, str) or not _OUT_LABEL_RE.match(out_label):
        errors.append(f"out_label غير صالح: {out_label!r}")
    if not isinstance(spec, dict):
        return {"ok": False, "errors": errors + ["spec يجب أن يكون كائنًا"],
                "applied": False, "burn_in": False}
    merged = dict(spec)
    for key, video_dim in (("width", video_width), ("height", video_height)):
        if merged.get(key) is None and _is_int(video_dim):
            merged[key] = video_dim
        elif _is_int(video_dim) and merged.get(key) != video_dim:
            errors.append(f"{key} المعلن {merged.get(key)!r} != مقاس "
                          f"الفيديو {video_dim} — لا scale صامت في burn-in")
    if merged.get("start_s") is None or merged.get("end_s") is None:
        errors.append("burn-in يلزم start_s/end_s معلنين — لا حرق على "
                      "الفيديو كله بلا نافذة زمنية صريحة")
    v_errors, norm = validate_spec(merged, tokens)
    errors += v_errors
    if errors:
        return {"ok": False, "errors": errors, "applied": False,
                "burn_in": False}
    filt = (f"[{video_label}][{overlay_input_index}:v]"
            f"overlay=0:0:format=auto:eof_action=endall:"
            f"enable='between(t,{norm['start_s']:.3f},{norm['end_s']:.3f})'"
            f"[{out_label}]")
    lay = _layout(norm)
    return {"ok": True, "errors": [], "filter": filt,
            "overlay_input_args": ["-loop", "1"],
            "overlay_input_index": overlay_input_index,
            "video_label": video_label, "out_label": out_label,
            "spec": norm,
            "layout": {k: list(v) if isinstance(v, tuple) else v
                       for k, v in lay.items()},
            "single_pass": True, "applied": False, "burn_in": False,
            "publish": False,
            "note": "ركّب filter داخل ترميز التصدير الواحد؛ burn_in "
                    "يصير True فقط بعد رندر فعلي مقاس"}


def write_overlay_png(spec, path, tokens=None):
    """يكتب أصل overlay PNG بمقاس الهدف من رندر supersample القائم."""
    res = render_supersampled(spec, tokens)
    if not res["ok"]:
        return {"ok": False, "errors": res["errors"], "applied": False}
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    res["image"].save(path)
    return {"ok": True, "png": os.path.abspath(path),
            "width": res["width"], "height": res["height"],
            "scale": res["scale"], "rendered_at": res["rendered_at"],
            "spec": res["spec"], "layout": res["layout"],
            "applied": False, "burn_in": False}


def _probe_video(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height:format=duration",
         "-of", "json", path], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"ffprobe فشل على {path}: {r.stderr.strip()[:300]}")
    data = json.loads(r.stdout or "{}")
    streams = data.get("streams") or []
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video or not video.get("width") or not video.get("height"):
        raise ValueError(f"لا مسار فيديو بمقاس في {path}")
    return {"width": int(video["width"]), "height": int(video["height"]),
            "has_audio": any(s.get("codec_type") == "audio" for s in streams),
            "duration_s": float((data.get("format") or {}).get("duration") or 0)}


def burn_in_video(source, spec, out_path, tokens=None, crf=18,
                  preset="veryfast"):
    """برهان burn-in فعلي على ملف قائم بترميز واحد لهذا الاستدعاء.

    standalone_reencode=True معلن: للإنتاج استخدم burn_in_plan داخل
    ترميز التصدير الأصلي بدل حرق لاحق على نهائي مرمّز. الصوت يُنسخ
    كما هو (-c:a copy) فلا إعادة ترميز صوت. خطأ ffmpeg/ffprobe صريح."""
    if not os.path.isfile(source):
        raise FileNotFoundError(f"مصدر burn-in مفقود: {source}")
    probe = _probe_video(source)
    plan = burn_in_plan(spec, probe["width"], probe["height"], tokens=tokens)
    if not plan["ok"]:
        return {**plan, "standalone_reencode": True}
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="q2-burnin-") as td:
        png = os.path.join(td, "overlay.png")
        written = write_overlay_png(plan["spec"], png, tokens)
        if not written["ok"]:
            return {**written, "standalone_reencode": True}
        args = ["ffmpeg", "-nostdin", "-v", "error", "-y",
                "-i", source, *plan["overlay_input_args"], "-i", png,
                "-filter_complex", plan["filter"],
                "-map", f"[{plan['out_label']}]"]
        if probe["has_audio"]:
            args += ["-map", "0:a", "-c:a", "copy"]
        args += ["-c:v", "libx264", "-preset", str(preset),
                 "-crf", str(int(crf)), "-pix_fmt", "yuv420p", out_path]
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode != 0:
            raise ValueError(f"ffmpeg burn-in فشل: {r.stderr.strip()[:400]}")
    measured = _probe_video(out_path)
    if (measured["width"], measured["height"]) != (probe["width"],
                                                    probe["height"]):
        raise ValueError(f"مقاس ناتج burn-in {measured['width']}x"
                         f"{measured['height']} != المصدر "
                         f"{probe['width']}x{probe['height']}")
    return {"ok": True, "errors": [], "output": os.path.abspath(out_path),
            "filter": plan["filter"], "spec": plan["spec"],
            "layout": plan["layout"], "source_probe": probe,
            "measured": measured, "applied": True, "burn_in": True,
            "standalone_reencode": True, "single_pass": False,
            "publish": False,
            "note": "برهان مستقل بترميز واحد لهذا الاستدعاء؛ الإنتاج "
                    "يركّب burn_in_plan في ترميز التصدير الأصلي"}


def handle_request(payload):
    if not isinstance(payload, dict):
        return {"ok": False, "status": 400, "error": "الحمولة كائن JSON"}
    bad = sorted(k for k in FORBIDDEN_KEYS if payload.get(k))
    if bad:
        return {"ok": False, "status": 400, "error": f"مفاتيح محظورة: {bad}"}
    try:
        res = render_supersampled(payload)
    except (OSError, ValueError, KeyError) as e:
        return {"ok": False, "status": 400, "error": f"رندر Q2 تعذر: {e}"}
    if not res["ok"]:
        return {**res, "status": 400,
                "error": "؛ ".join(res["errors"])}
    res = {k: v for k, v in res.items() if k != "image"}
    return {**res, "status": 200}


def main(argv=None):
    ap = argparse.ArgumentParser(description="رندر جرافيك Q2 SVG/supersample")
    ap.add_argument("payload", help="JSON spec أو @ملف")
    ap.add_argument("--out-png", default=None)
    ap.add_argument("--out-svg", default=None)
    args = ap.parse_args(argv)
    raw = args.payload
    try:
        if raw.startswith("@"):
            with open(raw[1:], encoding="utf-8") as f:
                raw = f.read()
        spec = json.loads(raw)
    except OSError as e:
        print(json.dumps({"ok": False, "error": f"ملف spec تعذر: {e}"},
                         ensure_ascii=False))
        return 2
    except json.JSONDecodeError as e:
        print(json.dumps({"ok": False, "error": f"JSON غير صالح: {e}"},
                         ensure_ascii=False))
        return 2
    try:
        res = render_supersampled(spec)
    except (OSError, ValueError, KeyError) as e:
        print(json.dumps({"ok": False, "error": f"رندر Q2 تعذر: {e}"},
                         ensure_ascii=False))
        return 2
    if not res["ok"]:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1
    try:
        if args.out_png:
            res["image"].save(args.out_png)
        if args.out_svg:
            with open(args.out_svg, "w", encoding="utf-8") as f:
                f.write(res["svg"])
    except OSError as e:
        print(json.dumps({"ok": False, "error": f"كتابة مخرج Q2 تعذرت: {e}"},
                         ensure_ascii=False))
        return 2
    out = {k: v for k, v in res.items() if k not in ("image", "svg")}
    out["out_png"], out["out_svg"] = args.out_png, args.out_svg
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
