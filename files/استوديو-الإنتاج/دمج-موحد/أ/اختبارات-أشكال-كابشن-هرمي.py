#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات أشكال الكابشن الأربعة + سلسلة حل الخط + ترتيب الكلمات.

كل شكل: ASS صحيح التركيب (حقول Style = حقول Format)، يمر بوابة
الكابشن القائمة (محرك-داخلي.caption_gate)، وهوامشه داخل منطقة
الأمان الحالية. وترتيب كلمات الكاراوكي والمختلط عربي/إنجليزي/رقم
يُفحص في نص ASS الفعلي لا بالتوقيت وحده."""
from __future__ import annotations
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


schema = _load("dmj_schema_s", os.path.join(HERE, "مخطط-موحد.py"))
capmod = _load("dmj_cap_s", os.path.join(HERE, "كابشن-هرمي.py"))
engine = _load("dmj_engine_s", os.path.join(STUDIO, "محرك-داخلي.py"))
hier = schema.hier

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"✓ {name}")
    else:
        failed += 1
        print(f"✗ {name} {detail}")


def project(text="لا تفتح **الباب**"):
    tl = hier.Timeline(width=720, height=1280, fps=24, tracks=[
        hier.Track("كابشن", "caption", 20, [
            hier.Clip(id="ك1", kind="text", text=text,
                      timeline_start=0.0, duration=2.0)])])
    return schema.UnifiedProject(name="اختبار-أشكال", timeline=tl)


def parse_style(ass):
    fmt = re.search(r"\[V4\+ Styles\]\nFormat: (.+)", ass).group(1)
    fields = [f.strip() for f in fmt.split(",")]
    line = re.search(r"^Style: (.+)$", ass, re.M).group(1)
    values = [v.strip() for v in line.split(",")]
    return fields, dict(zip(fields, values)), values


def plain_dialogue(ass):
    raw = re.search(r"^Dialogue: .*?,,0,0,0,,(.*)$", ass, re.M).group(1)
    return re.sub(r"\{[^}]*\}", "", raw).strip(), raw


with tempfile.TemporaryDirectory() as td:
    # ---- الأشكال الأربعة: تركيب + بوابة قائمة + منطقة أمان
    for style in ("classic", "karaoke", "boxed", "pop-on"):
        ass = capmod.build_ass(project(), caption_style=style)
        fields, st, values = parse_style(ass)
        check(f"{style}: حقول Style تطابق Format",
              len(values) == len(fields), f"{len(values)} != {len(fields)}")
        check(f"{style}: خط محلول فعليًا في Style",
              st["Fontname"] == capmod.resolve_font().family, st["Fontname"])
        margin_lr, margin_v = int(st["MarginL"]), int(st["MarginV"])
        check(f"{style}: منطقة أمان (هامش جانبي/سفلي)",
              margin_lr >= 720 * 0.05 and margin_v >= 1280 * 0.15
              and st["Alignment"] == "2",
              f"L={margin_lr} V={margin_v} align={st['Alignment']}")
        path = os.path.join(td, f"{style}.ass")
        info = capmod.write_ass(project(), path, caption_style=style)
        ok, reasons = engine.caption_gate(path, 720, 1280)
        check(f"{style}: يمر بوابة الكابشن القائمة", ok, str(reasons))
        check(f"{style}: write_ass يبلّغ الخط والشكل",
              info["caption_style"] == style
              and os.path.isfile(info["font_path"]), str(info))
    check("boxed: BorderStyle=3 صندوق معتم",
          parse_style(capmod.build_ass(project(), caption_style="boxed")
                      )[1]["BorderStyle"] == "3")
    check("pop-on: حركة تكبير في الحدث",
          "\\fscx70" in capmod.build_ass(project(), caption_style="pop-on"))
    check("classic: بلا كاراوكي",
          "\\kf" not in capmod.build_ass(project(), caption_style="classic"))
    try:
        capmod.build_ass(project(), caption_style="neon")
        check("شكل مجهول مرفوض صراحة", False)
    except ValueError as e:
        check("شكل مجهول مرفوض صراحة", "neon" in str(e), str(e))

    # ---- ترتيب كلمات الكاراوكي فعليًا في ASS (لا التوقيت وحده)
    ass = capmod.build_ass(project("لا تفتح **الباب** الليلة"),
                           caption_style="karaoke")
    plain, raw = plain_dialogue(ass)
    check("كاراوكي: ترتيب الكلمات المنطقي محفوظ في ASS",
          plain.split() == ["لا", "تفتح", "الباب", "الليلة"], plain)
    kf_words = re.findall(r"\\kf\d+\}(?:\{\\r\})?([^\s{]+)", raw)
    check("كاراوكي: مقاطع \\kf بنفس ترتيب الكلمات",
          kf_words == ["لا", "تفتح", "الباب", "الليلة"], str(kf_words))

    # ---- سطر مختلط: عربي + إنجليزي + رقم
    mixed = capmod.build_ass(project("سمعت Hello 123"),
                             caption_style="karaoke")
    plain, raw = plain_dialogue(mixed)
    check("مختلط: ترتيب الحروف الفعلي في ASS",
          plain.split() == ["سمعت", "Hello", "123"], plain)
    idx = [raw.index(tok) for tok in ("سمعت", "Hello", "123")]
    check("مختلط: مواضع الرموز متزايدة في النص الخام",
          idx == sorted(idx), str(idx))

    # ---- سلسلة حل الخط: سقوط للبديل وفشل صريح مسمّى
    missing = capmod.FontCandidate("خط-مفقود", "/no/such/font.ttf", "-")
    font = capmod.resolve_font([missing, capmod.FONT_CANDIDATES[1]])
    check("سلسلة الخط: سقوط للبديل الموثق عند غياب الأول",
          font.family == "Almarai" and font.checked[0][1] is False,
          str(font.checked))
    try:
        capmod.resolve_font([missing,
                             capmod.FontCandidate("آخر", "/no/x.ttf", "-")])
        check("سلسلة الخط: فشل الكل exception مسمّى", False)
    except capmod.FontResolutionError as e:
        check("سلسلة الخط: فشل الكل exception مسمّى",
              "خط-مفقود" in str(e) and "آخر" in str(e)
              and "غير موجود" in str(e), str(e))
    ass_fb = capmod.build_ass(
        project(), font_candidates=[missing, capmod.FONT_CANDIDATES[1]])
    check("سلسلة الخط: البديل يظهر في Style",
          parse_style(ass_fb)[1]["Fontname"] == "Almarai")

    # ---- كل مرشح في السلسلة مدرج في manifest بترخيص OFL
    manifest = read_json(os.path.join(
        STUDIO, "البرنامج-النهائي", "أساس-R", "manifest-التراخيص.json"))
    for cand in capmod.FONT_CANDIDATES:
        hits = [e for e in manifest["entries"]
                if cand.path.endswith(e["file"]) or e["file"] == cand.path]
        check(f"manifest: {cand.family} مدرج بترخيص OFL",
              bool(hits) and "OFL" in hits[0]["license"]
              and not hits[0]["publish_blocked"], str(hits[:1]))

    # ---- حرق فعلي + إثبات بصري لشكلين (proof لا ادعاء)
    video = os.path.join(td, "base.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=black:s=720x1280:r=24:d=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", video],
                   check=True, capture_output=True, timeout=120)
    for style in ("karaoke", "boxed"):
        ass_path = os.path.join(td, f"burn-{style}.ass")
        info = capmod.write_ass(project(), ass_path, caption_style=style)
        out = os.path.join(td, f"burn-{style}.mp4")
        capmod.burn(video, ass_path, out, font_path=info["font_path"])
        diff = capmod.caption_zone_diff(video, out, at_s=1.0)
        check(f"{style}: حرق فعلي مرئي في منطقة الكابشن",
              diff["visible"], str(diff))

    # بديل المكتبة غير المثبت: libass يجده عبر fontsdir ويحرقه مرئيًا
    fb_ass = os.path.join(td, "fallback.ass")
    fb_info = capmod.write_ass(
        project(), fb_ass,
        font_candidates=[missing, capmod.FONT_CANDIDATES[1]])
    fb_out = os.path.join(td, "fallback.mp4")
    capmod.burn(video, fb_ass, fb_out, font_path=fb_info["font_path"])
    fb_diff = capmod.caption_zone_diff(video, fb_out, at_s=1.0)
    check("سلسلة الخط: حرق البديل Almarai مرئي عبر fontsdir",
          fb_info["font_family"] == "Almarai" and fb_diff["visible"],
          str(fb_diff))


    # ---- توحيد Q2: التوكنات تحكم ASS الهرمي فعليًا (لا قيم موزعة)
    tokens = read_json(os.path.join(
        STUDIO, "البرنامج-النهائي", "design-tokens.json"))
    hier_tok = tokens["caption_hierarchical"]
    colors = tokens["colors"]

    def ass_of_hex(hx, opacity=255):
        r, g, b = (int(hx[i:i + 2], 16) for i in (1, 3, 5))
        return f"&H{255 - opacity:02X}{b:02X}{g:02X}{r:02X}"

    ass_k = capmod.build_ass(project(), caption_style="karaoke")
    _, stk, _ = parse_style(ass_k)
    check("توكن: صدمة caption_shock في وسم ASS بصيغة BGR",
          colors["caption_shock"] == "#FF4040"
          and r"\c&H4040FF&" in ass_k
          and r"\c&H0000FF&" not in ass_k, ass_k.splitlines()[-1])
    check("توكن: ثانوي ذهبي caption_secondary في Style الكاراوكي",
          colors["caption_secondary"] == "#FFD700"
          and stk["SecondaryColour"] == ass_of_hex(colors["caption_secondary"]),
          stk["SecondaryColour"])
    check("توكن: أساسي/حد من caption_text/caption_outline",
          stk["PrimaryColour"] == ass_of_hex(colors["caption_text"])
          and stk["OutlineColour"] == ass_of_hex(colors["caption_outline"]))
    check("توكن: خط/حجم/MarginV/Back/Outline/Shadow هرمية عند المرجع",
          stk["Fontname"] == hier_tok["font_family"]
          == capmod.FONT_CANDIDATES[0].family
          and int(stk["Fontsize"]) == hier_tok["reference_font_size_px"] == 63
          and int(stk["MarginL"]) == hier_tok["reference_margin_lr_px"] == 50
          and int(stk["MarginV"]) == hier_tok["reference_margin_v_px"] == 205
          and stk["BackColour"] == hier_tok["back_colour"]
          and int(stk["Outline"]) == hier_tok["outline_px"]
          and int(stk["Shadow"]) == hier_tok["shadow_px"]
          and int(stk["Bold"]) == hier_tok["bold"]
          and int(stk["Alignment"]) == hier_tok["alignment"]
          and int(stk["BorderStyle"]) == hier_tok["border_style"], str(stk))
    check("توكن: نسب الحجم/الهوامش تولّد قيم المرجع عند 720x1280",
          round(720 * hier_tok["font_size_width_ratio"][0]
                / hier_tok["font_size_width_ratio"][1])
          == hier_tok["reference_font_size_px"]
          and round(1280 * hier_tok["margin_v_height_ratio"][0]
                    / hier_tok["margin_v_height_ratio"][1])
          == hier_tok["reference_margin_v_px"]
          and round(720 * hier_tok["margin_lr_width_ratio"][0]
                    / hier_tok["margin_lr_width_ratio"][1])
          == hier_tok["reference_margin_lr_px"])
    _, stb, _ = parse_style(capmod.build_ass(project(), caption_style="boxed"))
    fill = colors["caption_box_fill_rgba"]
    box_ass = (f"&H{255 - fill[3]:02X}{fill[2]:02X}{fill[1]:02X}"
               f"{fill[0]:02X}")
    check("توكن: boxed بتعبئة caption_box_fill_rgba في Outline/Back",
          fill == [0, 0, 0, 165] and box_ass == "&H5A000000"
          and stb["OutlineColour"] == box_ass
          and stb["BackColour"] == box_ass
          and int(stb["BorderStyle"]) == hier_tok["boxed"]["border_style"]
          and int(stb["Outline"]) == hier_tok["boxed"]["outline_px"]
          and int(stb["Shadow"]) == hier_tok["boxed"]["shadow_px"], str(stb))
    check("توكن: قيم الطبقي caption/fonts/safe_margins لم تتغير",
          tokens["fonts"]["caption_family"] == "Almarai"
          and tokens["fonts"]["caption_size_px"] == 44
          and tokens["safe_margins"]["ass_margin_v_px"] == 180
          and tokens["caption"]["ass_back_colour"] == "&HA0000000")

    # ---- برهان بكسل: صدمة #FF4040 وصندوق التوكن محروقان فعليًا
    from PIL import Image
    bg_video = os.path.join(td, "bg.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=0x283f68:s=720x1280:r=24:d=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", bg_video],
                   check=True, capture_output=True, timeout=120)

    def count_px(img, target, tol=12):
        px = img.load()
        return sum(1 for y in range(900, 1150) for x in range(img.width)
                   if all(abs(px[x, y][i] - target[i]) <= tol
                          for i in range(3)))

    for style, at in (("karaoke", 1.85), ("boxed", 1.0)):
        a_path = os.path.join(td, f"tok-{style}.ass")
        a_info = capmod.write_ass(project(), a_path, caption_style=style)
        a_out = os.path.join(td, f"tok-{style}.mp4")
        capmod.burn(bg_video, a_path, a_out, font_path=a_info["font_path"])
        png = os.path.join(td, f"tok-{style}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(at),
                        "-i", a_out, "-frames:v", "1", png],
                       check=True, capture_output=True, timeout=120)
        img = Image.open(png).convert("RGB")
        shock_n = count_px(img, (255, 64, 64))
        check(f"بكسل {style}: صدمة #FF4040±12 محروقة ({shock_n})",
              shock_n > 100, str(shock_n))
        if style == "boxed":
            # تعبئة rgba(0,0,0,165) فوق خلفية (40,63,104) ≈ (14,22,37)
            blend_n = count_px(img, (14, 22, 37))
            black_n = count_px(img, (0, 0, 0))
            check(f"بكسل boxed: صندوق التوكن ظاهر ({blend_n} مزج، "
                  f"{black_n} شبه أسود)",
                  blend_n > 5000 and black_n < 3000,
                  f"blend={blend_n} black={black_n}")

print(f"\nأشكال كابشن هرمي: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
