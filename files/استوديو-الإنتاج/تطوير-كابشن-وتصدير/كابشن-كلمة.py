#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
كابشن عربي بمستوى الكلمة لعينة 0022 — توقيت كلمة حقيقي من ASR محلي.
=====================================================================
المصدر: faster-whisper small (بيئة ~/workspace/tools/asr-venv) بكلمات موقوتة
على صوت العينة النهائية نفسها (33.40ث). نص ASR فيه أخطاء معروفة، لذا:
- التوقيت من ASR (حقيقي، لا تناسب طول).
- النص من كابشن الجملة المصحح بشريًا (كابشن-العينة.ass).
- محاذاة تسلسلية (Needleman-Wunsch بتشابه نصي) بين كلمات ASR والكلمات
  المصححة: الكلمة المطابقة تأخذ توقيت ASR حرفيًا، وغير المطابقة تُستوفى
  خطيًا بين مرساتين مطابقتين وتُعلَّم interpolated=true في JSON (تصريح).
الحرق: PNG لكل حالة كلمة بـPIL+raqm (حرق ASS عبر libass فقد حروفًا سابقًا)،
تُجمَع في مسار كابشن شفاف qtrle يُركَّب overlay مرة واحدة. ASS جانبي
بوسوم \\k للمراجعة وإعادة الاستخدام.
"""
import difflib, json, os, re, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
GOAL = os.path.abspath(os.path.join(STUDIO, "..", ".."))
FONTFILE = os.path.join(GOAL, "files/مكتبة-ملحقات-Story-Nox",
                        "04-النصوص-والفونتات/Almarai/Almarai-ExtraBold.ttf")
W, H = 720, 1280


def _load_font(size):
    """تحميل الفونت المطلوب برسالة واضحة عند غيابه بدل خطأ PIL مبهم
    يضيع سببه الأصلي لاحقًا."""
    from PIL import ImageFont
    if not os.path.isfile(FONTFILE):
        raise FileNotFoundError(
            f"فونت الكابشن المطلوب مفقود: {FONTFILE} "
            "(Almarai-ExtraBold.ttf من مكتبة ملحقات Story Nox؛ "
            "أعد الملف إلى مكانه ثم أعد التصدير)")
    return ImageFont.truetype(FONTFILE, size)


def norm(w):
    w = re.sub(r"[ً-ٰٟ…،.:؛؟!«»\"']", "", w)
    return (w.replace("إ", "ا").replace("أ", "ا").replace("آ", "ا")
             .replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و")
             .replace("ئ", "ي").strip())


def read_known_ass(path):
    """جمل الكابشن المصحح: [(start,end,text)]"""
    out = []
    with open(path, encoding="utf-8") as _f2_file:
        for line in _f2_file:
                m = re.match(r"Dialogue: 0,(\d+):(\d+):([\d.]+),(\d+):(\d+):([\d.]+),[^,]*,[^,]*,[^,]*,[^,]*,[^,]*,,(.*)", line)
                if m:
                    a = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
                    b = int(m[4]) * 3600 + int(m[5]) * 60 + float(m[6])
                    out.append((a, b, m[7].strip()))
    return out


def align(asr_words, known_words):
    """محاذاة شاملة. يعيد لكل كلمة مصححة: فهرس ASR المطابق أو None."""
    n, m = len(known_words), len(asr_words)
    sim = [[difflib.SequenceMatcher(None, norm(known_words[i]),
             norm(asr_words[j]["word"])).ratio() for j in range(m)]
           for i in range(n)]
    GAP = -0.35
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    bt = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = dp[i - 1][0] + GAP; bt[i][0] = "U"
    for j in range(1, m + 1):
        dp[0][j] = dp[0][j - 1] + GAP; bt[0][j] = "L"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            opts = [(dp[i - 1][j - 1] + (2 * sim[i - 1][j - 1] - 0.6), "D"),
                    (dp[i - 1][j] + GAP, "U"), (dp[i][j - 1] + GAP, "L")]
            dp[i][j], bt[i][j] = max(opts)
    match = [None] * n
    i, j = n, m
    while i > 0 or j > 0:
        step = bt[i][j]
        if step == "D":
            aw = asr_words[j - 1]
            long_weak = (aw["end"] - aw["start"] > 0.85
                         and sim[i - 1][j - 1] < 0.85)
            # مطابقة ضعيفة، أو كلمة ASR طويلة ابتلعت عبارة كاملة
            # (مثل «و» 10.80-12.12 فوق «في يوم 23 يناير») = لا مرساة،
            # فيُستوفى مداها على كلمات العبارة كلها
            if sim[i - 1][j - 1] >= 0.45 and not long_weak:
                match[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif step == "U":
            i -= 1
        else:
            j -= 1
    return match, sim


def build_words(asr, known_sents, dur):
    known = []          # (word, sent_idx)
    for si, (a, b, text) in enumerate(known_sents):
        for w in text.split():
            known.append((w, si))
    match, sim = align(asr["words"], [w for w, _ in known])
    words = []
    for i, (w, si) in enumerate(known):
        j = match[i]
        if j is not None:
            words.append({"word": w, "start": asr["words"][j]["start"],
                          "end": asr["words"][j]["end"], "sent": si,
                          "source": "asr", "sim": round(sim[i][j], 2),
                          "asr_word": asr["words"][j]["word"]})
        else:
            words.append({"word": w, "start": None, "end": None, "sent": si,
                          "source": "interpolated", "sim": None,
                          "asr_word": None})
    # استيفاء غير المطابقة بين مرساتين (أو حدود الجملة عند الطرفين)
    i = 0
    while i < len(words):
        if words[i]["start"] is not None:
            i += 1; continue
        j = i
        while j < len(words) and words[j]["start"] is None:
            j += 1
        left = words[i - 1]["end"] if i > 0 else known_sents[words[i]["sent"]][0]
        right = words[j]["start"] if j < len(words) else known_sents[words[j - 1]["sent"]][1]
        step = (right - left) / (j - i)
        for k in range(i, j):
            words[k]["start"] = round(left + step * (k - i), 3)
            words[k]["end"] = round(left + step * (k - i + 1), 3)
        i = j
    # رتابة صارمة: لا بداية قبل نهاية السابق، وحد أدنى 0.08ث
    prev = 0.0
    for w in words:
        w["start"] = round(max(w["start"], prev), 3)
        w["end"] = round(min(max(w["end"], w["start"] + 0.08), dur), 3)
        prev = w["start"]
    return words


def chunk_words(words, max_words=4, pause=0.45):
    """مجموعات عرض: حد جملة أو وقفة أو 4 كلمات."""
    chunks, cur = [], []
    for w in words:
        if cur and (w["sent"] != cur[-1]["sent"] or len(cur) >= max_words
                    or w["start"] - cur[-1]["end"] > pause):
            chunks.append(cur); cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    return chunks


def ass_ts(s):
    m, sec = divmod(s, 60)
    return f"0:{int(m):02d}:{sec:05.2f}"


def write_ass(chunks, path):
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}",
             f"PlayResY: {H}", "", "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Alignment, MarginL, MarginR, MarginV",
             "Style: Word,Almarai ExtraBold,46,&H003CC9FF,&H00FFFFFF,&H00000000,&H96000000,1,2,36,36,150",
             "", "[Events]",
             "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for ch in chunks:
        # \\k بالسنتي ثانية لكل كلمة (كاراوكي: الأساسي أصفر بعد النطق)
        parts = []
        for idx, w in enumerate(ch):
            nxt = ch[idx + 1]["start"] if idx + 1 < len(ch) else w["end"]
            k = max(1, round((nxt - w["start"]) * 100))
            parts.append(f"{{\\k{k}}}{w['word']}")
        lines.append(f"Dialogue: 0,{ass_ts(ch[0]['start'])},"
                     f"{ass_ts(ch[-1]['end'])},Word,,0,0,0,,{' '.join(parts)}")
    with open(path, "w", encoding="utf-8") as _f2_file:
        _f2_file.write("\n".join(lines) + "\n")


# ------------------------------------------------------------ رسم الحالات
def render_states(chunks, dur, outdir, size=48, cy=1046,
                  hl=(255, 201, 60, 255), fg=(255, 255, 255, 255),
                  bar_alpha=178):
    """PNG شفاف كامل الإطار لكل كلمة منطوقة + حالة فارغة للفجوات.
    يعيد [(png, start, end)] تغطي [0,dur] بلا فجوات."""
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(outdir, exist_ok=True)
    font = _load_font(size)
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    space = probe.textlength(" ", font=font, direction="rtl", language="ar")
    states = []   # (chunk, hl_idx, start, end)
    flat = [(ch, i) for ch in chunks for i in range(len(ch))]
    for n, (ch, i) in enumerate(flat):
        start = ch[i]["start"]
        end = flat[n + 1][0][flat[n + 1][1]]["start"] if n + 1 < len(flat) else dur
        # بعد نهاية المجموعة +0.25ث تُخفى حتى الكلمة التالية
        hide = min(end, ch[-1]["end"] + 0.25) if i == len(ch) - 1 else end
        states.append((ch, i, start, hide))
        if hide < end:
            states.append((None, -1, hide, end))
    if states and states[0][2] > 0:
        states.insert(0, (None, -1, 0.0, states[0][2]))
    empty = os.path.join(outdir, "فارغة.png")
    Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(empty)
    out = []
    for n, (ch, hi, a, b) in enumerate(states):
        if b - a < 0.02:
            continue
        if ch is None:
            out.append((empty, a, b)); continue
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # تصغير تلقائي حتى تدخل المجموعة عرض 616 (جولة1: قص عند الحافة)
        fnt, sz = font, size
        while True:
            widths = [d.textlength(w["word"], font=fnt, direction="rtl",
                                   language="ar") for w in ch]
            sp = d.textlength(" ", font=fnt, direction="rtl", language="ar")
            total = sum(widths) + sp * (len(ch) - 1)
            if total <= 616 or sz <= 34:
                break
            sz -= 2
            fnt = _load_font(sz)
        bw, bh = total + 64, sz * 1.9
        x0, y0 = (W - bw) / 2, cy - bh / 2
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], 24,
                            fill=(0, 0, 0, bar_alpha))
        x_right = (W + total) / 2
        for i, w in enumerate(ch):       # منطقيًا: الأولى أقصى اليمين
            d.text((x_right, cy), w["word"], font=fnt,
                   fill=hl if i == hi else fg, anchor="rm",
                   direction="rtl", language="ar",
                   stroke_width=2, stroke_fill=(0, 0, 0, 230))
            x_right -= widths[i] + sp
        p = os.path.join(outdir, f"حالة-{n:03d}.png")
        img.save(p)
        out.append((p, a, b))
    return out


def caption_track(states, out_mov, fps=30):
    """حالات PNG -> مسار شفاف qtrle بتوقيت دقيق (concat demuxer)."""
    lst = out_mov + ".txt"
    with open(lst, "w", encoding="utf-8") as f:
        for p, a, b in states:
            f.write(f"file '{p}'\nduration {b - a:.3f}\n")
        f.write(f"file '{states[-1][0]}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", lst, "-vf", f"fps={fps},format=argb",
                    "-c:v", "qtrle", out_mov], check=True)
    return out_mov
