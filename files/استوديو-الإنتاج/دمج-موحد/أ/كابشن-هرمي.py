#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
رندر كابشن النموذج الهرمي فعليًا — دمج-موحد/أ
================================================
الفجوة الموثقة (خارطة-بناء/أ): «مسار كابشن نصي في النموذج الهرمي
محفوظ لكنه لا يُرندر بعد؛ يلزم ربطه بمولد ASS القائم».
هذه الوحدة تسدّها: كليبات text على مسارات caption ← ASS عربي
(تشكيل وRTL عبر libass، فونت عربي أصيل، منطقة آمنة، كاراوكي كلمة
بكلمة بتناسب الحروف، إبراز **كلمة** بلون صدمة التوكن #FF4040) ← حرق على الفيديو
بـffmpeg ← قياس فرق بكسلات منطقة الكابشن إثباتًا لا ادعاءً.
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
from typing import NamedTuple

_HERE = os.path.dirname(os.path.abspath(__file__))
_STUDIO = os.path.abspath(os.path.join(_HERE, "..", ".."))


def _load_tokens_module():
    path = os.path.join(_STUDIO, "البرنامج-النهائي", "توكنات-تصميم-Q2.py")
    spec = importlib.util.spec_from_file_location("design_tokens_hier", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["design_tokens_hier"] = mod
    spec.loader.exec_module(mod)
    return mod


# Q2 توحيد: كل قيم ASS الهرمي من design-tokens.json الواحد
# (caption_hierarchical + colors) لا قيم موزعة؛ قيم caption/fonts/
# safe_margins الحالية تخص مسار الكابشن الطبقي وحده ولا تُستخدم هنا.
_design = _load_tokens_module()
TOKENS = _design.load_design_tokens()
_HIER = TOKENS["caption_hierarchical"]
_COLORS = TOKENS["colors"]


def _ass_colour(hex_color: str, opacity: int = 255) -> str:
    """#RRGGBB ← &HAABBGGRR (ألفا ASS معكوسة: 00 معتم، FF شفاف)."""
    r, g, b, _ = _design.hex_to_rgba(hex_color)
    return f"&H{255 - opacity:02X}{b:02X}{g:02X}{r:02X}"


def _ass_rgba(rgba) -> str:
    r, g, b, a = (int(x) for x in rgba)
    return f"&H{255 - a:02X}{b:02X}{g:02X}{r:02X}"


PRIMARY_ASS = _ass_colour(_COLORS["caption_text"])          # &H00FFFFFF
SECONDARY_ASS = _ass_colour(_COLORS["caption_secondary"])   # ذهبي &H0000D7FF
OUTLINE_ASS = _ass_colour(_COLORS["caption_outline"])       # &H00000000
BOX_FILL_ASS = _ass_rgba(_COLORS["caption_box_fill_rgba"])  # &H5A000000
SHOCK_ASS = _ass_colour(_COLORS["caption_shock"])           # #FF4040 ← &H004040FF
HIGHLIGHT = r"\c&H" + SHOCK_ASS[4:] + "&"  # وسم صدمة BGR: \c&H4040FF&
# دمج-موحد/أ ← استوديو-الإنتاج ← files (حيث مكتبة الملحقات)
_FILES = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
_FONT_LIB = os.path.join(_FILES, "مكتبة-ملحقات-Story-Nox",
                         "04-النصوص-والفونتات")


class FontResolutionError(RuntimeError):
    """فشل كل مرشحي سلسلة الخطوط؛ الرسالة تسمّي كل خط وسبب فشله."""


class FontCandidate(NamedTuple):
    family: str          # اسم العائلة كما يقرأه libass/fontconfig
    path: str            # ملف الخط الفعلي الذي سيُستخدم
    license_ref: str     # مرجع الترخيص في manifest-التراخيص.json


class ResolvedFont(NamedTuple):
    family: str
    path: str
    license_ref: str
    checked: tuple       # (family, ok, reason) لكل مرشح فُحص بالترتيب


# سلسلة حلّ الخط: مرتبة، وكل مرشح يُفحص فعليًا قبل الاعتماد عليه.
# الأول يحفظ السلوك القائم حرفيًا (Noto Kufi Arabic Bold المثبت)،
# والبدائل من مكتبة الملحقات الموثقة الترخيص (SIL OFL 1.1).
FONT_CANDIDATES = (
    FontCandidate(
        "Noto Kufi Arabic",
        "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
        "manifest: /usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf"
        " — SIL OFL 1.1 (fonts-noto-core)"),
    FontCandidate(
        "Almarai",
        os.path.join(_FONT_LIB, "Almarai", "Almarai-Bold.ttf"),
        "manifest: 04-النصوص-والفونتات/Almarai/Almarai-Bold.ttf"
        " — SIL OFL 1.1"),
    FontCandidate(
        "Cairo",
        os.path.join(_FONT_LIB, "Cairo", "Cairo-Bold.ttf"),
        "manifest: 04-النصوص-والفونتات/Cairo/Cairo-Bold.ttf"
        " — SIL OFL 1.1"),
    FontCandidate(
        "Tajawal",
        os.path.join(_FONT_LIB, "Tajawal", "Tajawal-Bold.ttf"),
        "manifest: 04-النصوص-والفونتات/Tajawal/Tajawal-Bold.ttf"
        " — SIL OFL 1.1"),
)


def _check_font_candidate(cand: FontCandidate) -> tuple[bool, str]:
    """فحص توفر فعلي: وجود الملف + قابلية تحميل عبر fontconfig
    (fc-query يقرأ العائلة وتغطية العربية من الملف نفسه)."""
    if not os.path.isfile(cand.path):
        return False, f"الملف غير موجود: {cand.path}"
    fc_query = shutil.which("fc-query")
    if not fc_query:
        # بيئة CI قد تخلو من fontconfig (fc-query) رغم وجود ملفات
        # الخطوط في المكتبة؛ غياب أداة الفحص لا يعني غياب الخط.
        # بديل فعلي بـPillow: تحميل الملف، مطابقة العائلة، ورسم
        # حرف عربي فعلي يختلف عن رسم حرف مفقود (.notdef).
        try:
            from PIL import ImageFont
            font = ImageFont.truetype(cand.path, 40)
            family = font.getname()[0]
            if not (family == cand.family
                    or family.startswith(cand.family + " ")):
                return False, (f"عائلة الملف {family!r} لا تطابق "
                               f"المرشح {cand.family!r} (فحص Pillow)")
            arabic = font.getmask("سلام").getbbox()
            missing = font.getmask("\uFFFF").getbbox()
            if not arabic or arabic == missing:
                return False, "الملف لا يرسم العربية فعليًا (فحص Pillow)"
        except Exception as e:
            return False, f"فحص Pillow للخط فشل: {e}"
        return True, ("موجود وقابل للتحميل عبر Pillow ويرسم العربية "
                      "(بلا fc-query)")
    try:
        r = subprocess.run(
            [fc_query, "--format=%{family}|%{lang}", cand.path],
            capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"fc-query فشل تشغيله: {e}"
    if r.returncode != 0:
        return False, (f"fc-query رفض الملف (خروج {r.returncode}): "
                       f"{r.stderr.strip()[-200:]}")
    parts = r.stdout.strip().split("|")
    families = [p.strip() for p in parts[0].split(",")] if parts else []
    # بعض ملفات Bold تعلن العائلة «Almarai Bold» وحدها؛ هي نفس العائلة
    if not any(f == cand.family or f.startswith(cand.family + " ")
               for f in families):
        return False, (f"عائلة الملف {families} لا تطابق "
                       f"المرشح {cand.family!r}")
    if "ar" not in parts[1:]:
        return False, "الملف لا يعلن تغطية العربية (lang=ar) في fontconfig"
    return True, "موجود وقابل للتحميل عبر fontconfig ويغطي العربية"


def resolve_font(candidates=None) -> ResolvedFont:
    """أول مرشح يجتاز الفحص الفعلي؛ فشل الكل = FontResolutionError
    يسمّي كل خط فشل ولماذا، لا OSError مبهم."""
    cands = tuple(candidates) if candidates is not None else FONT_CANDIDATES
    if not cands:
        raise FontResolutionError("سلسلة خطوط فارغة: لا مرشحين للفحص")
    checked = []
    for cand in cands:
        ok, reason = _check_font_candidate(cand)
        checked.append((cand.family, ok, reason))
        if ok:
            return ResolvedFont(cand.family, cand.path,
                                cand.license_ref, tuple(checked))
    detail = "؛ ".join(f"{fam}: {why}" for fam, _, why in checked)
    raise FontResolutionError(
        f"فشل كل مرشحي الخطوط ({len(checked)}): {detail}")


def _ts(s: float) -> str:
    s = max(0.0, float(s))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{sec:05.2f}"


def _escape(text: str) -> str:
    # أقواس ASS وشرطتها المائلة لا تتسرب من نص المستخدم إلى أوامر تنسيق
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def _words_with_highlight(text: str) -> list[tuple[str, bool]]:
    """«لا تفتح **الباب**» ← [(لا,F),(تفتح,F),(الباب,T)]"""
    out = []
    for tok in str(text).split():
        hl = tok.startswith("**") and tok.endswith("**") and len(tok) > 4
        out.append((_escape(tok[2:-2] if hl else tok), hl))
    return out


def caption_events(project) -> list[dict]:
    """أحداث كابشن محسومة من كليبات المسار الهرمي (مدة صريحة إلزامية)."""
    events = []
    for c in project.caption_clips():
        length = c.length  # يرفع ValueError واضحًا إن بلا duration/source_out
        if length <= 0:
            raise ValueError(f"كليب كابشن {c.id}: مدة غير موجبة")
        events.append({"id": c.id, "start": float(c.timeline_start),
                       "end": float(c.timeline_start) + length,
                       "text": c.text})
    return events


# ---------------------------------------------------------- أشكال الكابشن
# Strategy Pattern: كل شكل builder مستقل لسطر Style ونص الحدث،
# بنفس schema الـFormat أدناه؛ لا branching متضخم داخل build_ass.
# الافتراضي karaoke يحفظ مخرجات ما قبل هذا التعديل حرفيًا.

def _style_line(font_family, font_size, margin_lr, margin_v,
                secondary=None, back=None, border_style=None,
                outline=None, shadow=None, outline_colour=None) -> str:
    return (f"Style: Cap,{font_family},{font_size},{PRIMARY_ASS},"
            f"{SECONDARY_ASS if secondary is None else secondary},"
            f"{OUTLINE_ASS if outline_colour is None else outline_colour},"
            f"{_HIER['back_colour'] if back is None else back},"
            f"{_HIER['bold']},{_HIER['alignment']},"
            f"{margin_lr},{margin_lr},{margin_v},"
            f"{_HIER['border_style'] if border_style is None else border_style},"
            f"{_HIER['outline_px'] if outline is None else outline},"
            f"{_HIER['shadow_px'] if shadow is None else shadow}")


def build_style_classic(font_family, font_size, margin_lr, margin_v) -> str:
    """كلاسيك: أبيض بحد أسود وظل، بلا ملء كاراوكي."""
    return _style_line(font_family, font_size, margin_lr, margin_v,
                       secondary=PRIMARY_ASS)


def build_style_karaoke(font_family, font_size, margin_lr, margin_v) -> str:
    """كاراوكي: ذهبي لملء \\kf تدريجيًا — السلوك القائم حرفيًا."""
    return _style_line(font_family, font_size, margin_lr, margin_v)


def build_style_boxed(font_family, font_size, margin_lr, margin_v) -> str:
    """مؤطّر: BorderStyle=3 صندوق خلف النص بتعبئة توكن
    caption_box_fill_rgba (Outline = حشوة الصندوق). libass يلوّن
    الصندوق من OutlineColour/BackColour، فيُكتب لون التعبئة فيهما."""
    boxed = _HIER["boxed"]
    return _style_line(font_family, font_size, margin_lr, margin_v,
                       secondary=PRIMARY_ASS, back=BOX_FILL_ASS,
                       outline_colour=BOX_FILL_ASS,
                       border_style=boxed["border_style"],
                       outline=boxed["outline_px"],
                       shadow=boxed["shadow_px"])


def build_style_pop_on(font_family, font_size, margin_lr, margin_v) -> str:
    """بوب-أون: نفس قاعدة الكلاسيك، والحركة في نص الحدث لا الستايل."""
    return _style_line(font_family, font_size, margin_lr, margin_v,
                       secondary=PRIMARY_ASS)


def _plain_words(words) -> str:
    parts = []
    for word, hl in words:
        tag = HIGHLIGHT if hl else ""
        parts.append("{\\fad(60,60)" + tag + "}" + word
                     + ("{\\r}" if hl else ""))
    return " ".join(parts)


def _event_classic(ev, words) -> str:
    return _plain_words(words)


def _event_boxed(ev, words) -> str:
    return _plain_words(words)


def _event_pop_on(ev, words) -> str:
    # ظهور نابض: تكبير سريع ثم استقرار، مرة واحدة في أول الحدث
    pop = ("{\\fad(0,60)\\fscx70\\fscy70"
           "\\t(0,120,\\fscx108\\fscy108)"
           "\\t(120,240,\\fscx100\\fscy100)}")
    return pop + _plain_words(words)


def _event_karaoke(ev, words) -> str:
    # ترتيب الكلمات في النص كما هو منطقيًا؛ libass يشكّل RTL بصريًا.
    # أي تعديل هنا يلزمه اختبار ترتيب كلمات في مخرجات ASS.
    total_chars = sum(len(x) for x, _ in words) or 1
    dur_cs = max(1, round((ev["end"] - ev["start"]) * 100))
    parts, used = [], 0
    for i, (word, hl) in enumerate(words):
        if i == len(words) - 1:
            cs = max(1, dur_cs - used)  # آخر كلمة تمتص باقي التقريب
        else:
            cs = max(1, round(dur_cs * len(word) / total_chars))
            used += cs
        tag = HIGHLIGHT if hl else ""
        parts.append("{\\fad(60,60)" + tag + f"\\kf{cs}}}" + word
                     + ("{\\r}" if hl else ""))
    return " ".join(parts)


class CaptionStyle(NamedTuple):
    style_builder: object   # (font_family, font_size, margin_lr, margin_v)
    event_builder: object   # (event, words) -> نص Dialogue


CAPTION_STYLES = {
    "classic": CaptionStyle(build_style_classic, _event_classic),
    "karaoke": CaptionStyle(build_style_karaoke, _event_karaoke),
    "boxed": CaptionStyle(build_style_boxed, _event_boxed),
    "pop-on": CaptionStyle(build_style_pop_on, _event_pop_on),
}
DEFAULT_CAPTION_STYLE = "karaoke"  # يحفظ السلوك القائم للمستدعين الحاليين


def build_ass(project, caption_style: str = DEFAULT_CAPTION_STYLE,
              font_candidates=None) -> str:
    """ASS كامل من المشروع الموحّد؛ بلا كليبات كابشن = خطأ صريح لا ملف فارغ.
    caption_style أحد CAPTION_STYLES، والخط من سلسلة حلّ مفحوصة فعليًا."""
    strategy = CAPTION_STYLES.get(caption_style)
    if strategy is None:
        raise ValueError(
            f"شكل كابشن غير معروف: {caption_style!r} "
            f"(المتاح: {sorted(CAPTION_STYLES)})")
    events = caption_events(project)
    if not events:
        raise ValueError("لا كليبات كابشن ظاهرة في المشروع الهرمي")
    font = resolve_font(font_candidates)
    cfg = project.caption_config()
    w, h = int(cfg["width"]), int(cfg["height"])
    _fs = _HIER["font_size_width_ratio"]
    font_size = int(cfg.get("font_size") or
                    max(_HIER["font_size_min_px"],
                        round(w * (_fs[0] / _fs[1])
                              * float(cfg.get("font_scale", 1.0)))))
    _mv = _HIER["margin_v_height_ratio"]
    margin_v = int(cfg.get("margin_v_px") or round(h * (_mv[0] / _mv[1])))
    _ml = _HIER["margin_lr_width_ratio"]
    margin_lr = int(cfg.get("margin_l_px") or round(w * (_ml[0] / _ml[1])))
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {w}",
        f"PlayResY: {h}", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Alignment, MarginL, MarginR, "
        "MarginV, BorderStyle, Outline, Shadow",
        # أبيض أساسي، حد أسود سميك وظل: مقروء على أي خلفية
        strategy.style_builder(font.family, font_size, margin_lr, margin_v),
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, "
        "MarginV, Effect, Text",
    ]
    for ev in events:
        words = _words_with_highlight(ev["text"])
        text = strategy.event_builder(ev, words)
        lines.append(f"Dialogue: 0,{_ts(ev['start'])},{_ts(ev['end'])},"
                     f"Cap,,0,0,0,,{text}")
    return "\n".join(lines) + "\n"


def write_ass(project, path: str,
              caption_style: str = DEFAULT_CAPTION_STYLE,
              font_candidates=None) -> dict:
    ass = build_ass(project, caption_style=caption_style,
                    font_candidates=font_candidates)
    font = resolve_font(font_candidates)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(ass)
    os.replace(tmp, path)
    return {"ass": path, "events": len(caption_events(project)),
            "bytes": os.path.getsize(path), "caption_style": caption_style,
            "font_family": font.family, "font_path": font.path,
            "font_license_ref": font.license_ref}


def burn(video: str, ass_path: str, out: str, font_path: str = None) -> dict:
    """حرق ASS على الفيديو. يُشغَّل ffmpeg من مجلد ASS وباسم نسبي:
    مسارات عربية مطلقة داخل فلتر ass تنكسر على ':' و'\\' (ضعف موثق).
    font_path (من write_ass) يمرَّر fontsdir حتى يجد libass خطًا
    من مكتبة الملحقات غير المثبت على النظام."""
    for p in (video, ass_path):
        if not os.path.isfile(p):
            raise FileNotFoundError(f"ملف غير موجود: {p}")
    if font_path is not None and not os.path.isfile(font_path):
        raise FontResolutionError(f"ملف الخط غير موجود: {font_path}")
    out = os.path.abspath(out)  # ffmpeg يعمل من مجلد ASS: النسبي ينكسر
    ass_dir = os.path.dirname(os.path.abspath(ass_path))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tmp = out + ".tmp.mp4"
    vf = f"ass={os.path.basename(ass_path)}"
    if font_path:
        fontsdir = os.path.dirname(os.path.abspath(font_path))
        vf += ":fontsdir=" + fontsdir.replace("\\", "\\\\").replace(
            ":", "\\:").replace("'", "\\'")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", os.path.abspath(video),
           "-vf", vf,
           "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
           "-c:a", "copy", tmp]
    r = subprocess.run(cmd, cwd=ass_dir, capture_output=True, text=True,
                       timeout=600)
    if r.returncode != 0 or not os.path.isfile(tmp):
        raise RuntimeError(f"فشل حرق الكابشن: {r.stderr.strip()[-500:]}")
    os.replace(tmp, out)
    return {"out": out, "bytes": os.path.getsize(out)}


def caption_zone_diff(video_before: str, video_after: str, at_s: float,
                      zone_top_ratio: float = 0.62) -> dict:
    """إثبات بصري: فرق بكسلات منطقة الكابشن السفلية بين قبل/بعد عند لحظة.
    صفر فرق = الكابشن لم يظهر فعلًا مهما قال السجل."""
    from PIL import Image, ImageChops
    frames = []
    for i, v in enumerate((video_before, video_after)):
        png = f"/tmp/dmj-capdiff-{os.getpid()}-{i}.png"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(at_s),
                            "-i", v, "-frames:v", "1", png],
                           capture_output=True, text=True, timeout=120)
        if r.returncode != 0 or not os.path.isfile(png):
            raise RuntimeError(f"تعذر استخراج إطار من {v}: {r.stderr[-300:]}")
        frames.append(Image.open(png).convert("RGB"))
    if frames[0].size != frames[1].size:
        raise ValueError(f"أبعاد مختلفة: {frames[0].size} × {frames[1].size}")
    w, h = frames[0].size
    zone = (0, int(h * zone_top_ratio), w, h)
    diff = ImageChops.difference(frames[0].crop(zone), frames[1].crop(zone))
    hist = diff.convert("L").histogram()
    changed = sum(hist[16:])  # تغيّر محسوس لا ضجيج ترميز
    total = zone[2] * (zone[3] - zone[1])
    return {"at_s": at_s, "zone": list(zone), "changed_px": changed,
            "changed_ratio": round(changed / total, 5),
            "visible": changed > total * 0.001}
