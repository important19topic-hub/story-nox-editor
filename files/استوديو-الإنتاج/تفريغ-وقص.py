#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تفريغ كلام عربي محلي + كشف مكرر ومتعثر + اقتراح قص + كابشن من التفريغ
======================================================================
جزء من برنامج المونتاج الكامل بالذكاء الاصطناعي (كودنا الخاص، Linux).
بلا ثري دي وبلا EffectCraft وبلا Claude وبلا B Studio.

- التفريغ: faster-whisper محلي (نموذج base افتراضيًا) بكلمات موقوتة.
- الكشف: جمل مكررة (تشابه نصي)، تعثر (تكرار كلمة متجاورة/بداية متعثرة)،
  صمت طويل. كل اقتراح قص بسبب معلن وثقة، ولا حذف آلي دون مراجعة:
  يُبقى آخر محاولة صحيحة ويُقترح حذف الأولى.
- الكابشن: ASS كلمة بكلمة من توقيت التفريغ نفسه، إبراز المنطوقة.
- B-roll فوق الخام وتنظيف صوت وproof بعد التصدير.

الاستخدام:
  ~/workspace/tools/asr-venv/bin/python تفريغ-وقص.py transcribe خام.mp4
  ~/workspace/tools/asr-venv/bin/python تفريغ-وقص.py demo
"""
import argparse, copy, difflib, json, math, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "عينات-المراحل", "تفريغ-وقص")
FILES = os.path.dirname(HERE)
FONTS_DIR = os.path.join(FILES, "مكتبة-ملحقات-Story-Nox",
                         "04-النصوص-والفونتات", "Cairo")
FONT = "Cairo"
GLOSSARY = os.path.join(HERE, "قاموس-مصطلحات.json")


def run(cmd, timeout=900):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as e:
        raise RuntimeError(f"أداة غير موجودة: {cmd[0]}") from e
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"انتهت مهلة {timeout}ث: {' '.join(map(str, cmd[:4]))}") from e
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-1000:])
    return r


def duration(path):
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"ملف غير موجود: {path}")
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path])
    try:
        dur = float(r.stdout.strip())
    except ValueError as e:
        raise RuntimeError(f"ffprobe لم يعطِ مدة صالحة لـ {path}") from e
    if not math.isfinite(dur) or dur <= 0:
        raise RuntimeError(f"مدة غير صالحة لـ {path}: {dur}")
    return dur


# ------------------------------------------------------------ التفريغ المحلي
def caption_gate(result, model_size="small"):
    """بوابة كابشن: ترفض نموذج base وغالبية كلمات منخفضة الثقة.
    حكم المستخدم 30 ديسمبر: كابشن Whisper base مشوّه = فشل، فلا حرق له."""
    if model_size in ("tiny", "base"):
        return {"ok": False, "reason": f"نموذج {model_size} مرفوض للكابشن العربي؛ استخدم small فأعلى"}
    probs=[float(w.get("prob",1)) for s in result.get("sentences",[]) for w in s.get("words",[])]
    if not probs:
        return {"ok": False, "reason": "لا كلمات مفرّغة"}
    low=sum(1 for x in probs if x<0.6)/len(probs)
    return {"ok": low<=0.35, "low_confidence_ratio": round(low,3),
            "words": len(probs), "reason": "" if low<=0.35 else "غالبية الكلمات منخفضة الثقة؛ مراجعة بشرية قبل الحرق"}


def transcribe(path, model_size="small", language="ar"):
    """تفريغ محلي بكلمات موقوتة. يعيد قائمة جمل [{start,end,text,words}]."""
    if not path or not os.path.isfile(path) or os.path.getsize(path) == 0:
        raise FileNotFoundError(f"خام التفريغ غير موجود أو فارغ: {path}")
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise RuntimeError(
            "faster-whisper غير مثبت في هذه البيئة؛ شغّل ببيئة asr-venv") from e
    import numpy as np
    # فك الصوت بـffmpeg إلى PCM 16k وتمريره مصفوفة (يتجاوز اختلاف PyAV)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1",
                        "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError(
            f"تعذر فك صوت الخام {path}: {r.stderr.decode(errors='replace')[-500:]}")
    audio = np.frombuffer(r.stdout, dtype=np.float32)
    if audio.size < 1600:  # أقل من 0.1ث: لا كلام يُفرَّغ
        raise ValueError(f"صوت الخام قصير جدًا للتفريغ: {path}")
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    # تقسيم عند الصمت وتفريغ كل جزء وحده: يمنع ابتلاع النموذج للجمل
    # المكررة (المحاولات المعادة) حتى يكشفها مقترح القص لاحقًا.
    sil = subprocess.run(
        ["ffmpeg", "-i", path, "-af", "silencedetect=noise=-35dB:d=0.35",
         "-f", "null", "-"], capture_output=True, text=True).stderr
    bounds = [0.0]
    for m in re.finditer(r"silence_start: ([\d.]+).*?silence_end: ([\d.]+)",
                         sil, re.S):
        bounds.append((float(m.group(1)) + float(m.group(2))) / 2)
    bounds.append(len(audio) / 16000)
    sentences = []
    for a, b in zip(bounds, bounds[1:]):
        if b - a < 0.4:
            continue
        chunk = audio[int(a * 16000):int(b * 16000)]
        segments, info = model.transcribe(
            chunk, language=language, word_timestamps=True,
            vad_filter=False, condition_on_previous_text=False, beam_size=5,
            initial_prompt=glossary_prompt() or None)
        for seg in segments:
            words = [{"word": w.word.strip(),
                      "start": round(a + w.start, 3),
                      "end": round(a + w.end, 3),
                      "prob": round(float(w.probability), 3)}
                     for w in (seg.words or []) if w.word.strip()]
            if seg.text.strip() and words:
                sentences.append({"start": words[0]["start"],
                                  "end": words[-1]["end"],
                                  "text": seg.text.strip(), "words": words})
    return {"language": language, "sentences": sentences}



# ------------------------------------------------------------ قاموس اللهجة
def load_glossary(path=GLOSSARY):
    """تحميل قاموس المصطلحات القابل للتحرير (JSON عربي المفاتيح)."""
    if not path or not os.path.exists(path):
        return {"تصحيحات": [], "مصطلحات_للتوجيه_قبل_التفريغ": []}
    with open(path, encoding="utf-8") as _json_file:
        return json.load(_json_file)


def glossary_prompt(glossary=None):
    """مصطلحات توجّه النموذج قبل التفريغ (initial_prompt)."""
    g = glossary if glossary is not None else load_glossary()
    return "، ".join(g.get("مصطلحات_للتوجيه_قبل_التفريغ", []))


def _bare(word):
    return re.sub(r"^[^\w]+|[^\w]+$", "", word, flags=re.UNICODE)


def apply_glossary(result, glossary=None):
    """تطبيق القاموس على ناتج التفريغ مع تسجيل كل تصحيح.

    - مطابقة كلمات/عبارات كاملة فقط (لا استبدال داخل كلمة).
    - الأطول أولًا حتى تسبق العبارة الكلمة المفردة.
    - تقسيم كلمة إلى كلمتين يقسم زمنها تناسبيًا، ودمج كلمات يجمع زمنها؛
      لا تتغير حدود الجملة ولا توقيت بقية الكلمات.
    - الكلمات منخفضة الثقة تُعلَّم للمراجعة ولا تُصحَّح تلقائيًا.
    يعيد نسخة جديدة ولا يعدّل المدخل.
    """
    g = glossary if glossary is not None else load_glossary()
    rules = []
    for r in g.get("تصحيحات", []):
        if not r.get("مفعّلة", True):
            continue
        src = [_bare(t) for t in str(r.get("من", "")).split() if _bare(t)]
        dst = [t for t in str(r.get("إلى", "")).split() if t]
        if src and dst and src != dst:
            rules.append((src, dst, r.get("ملاحظة", "")))
    rules.sort(key=lambda x: (-len(x[0]), -sum(len(t) for t in x[0])))
    threshold = float(g.get("خيارات", {}).get("حد_الثقة_للمراجعة", 0.6))
    out = copy.deepcopy(result)
    corrections, low = [], []
    for si, sent in enumerate(out.get("sentences", [])):
        words = sent.get("words", [])
        for w in words:
            if float(w.get("prob", 1)) < threshold:
                low.append({"sentence_index": si, "word": w["word"],
                            "start": w["start"], "end": w["end"],
                            "prob": w.get("prob")})
        new_words, i, changed = [], 0, False
        while i < len(words):
            hit = None
            for src, dst, note in rules:
                seg = words[i:i + len(src)]
                if len(seg) == len(src) and [_bare(w["word"]) for w in seg] == src:
                    hit = (src, dst, note, seg)
                    break
            if not hit:
                new_words.append(words[i]); i += 1; continue
            src, dst, note, seg = hit
            start, end = seg[0]["start"], seg[-1]["end"]
            prob = min(float(w.get("prob", 1)) for w in seg)
            if len(dst) == len(seg):  # نفس العدد: توقيت كل كلمة يبقى حرفيًا
                for tok, w in zip(dst, seg):
                    new_words.append({"word": tok, "start": w["start"],
                                      "end": w["end"],
                                      "prob": w.get("prob", prob)})
            else:  # تقسيم/دمج: توزيع تناسبي على مدى العبارة فقط
                weights = [len(t) + 1 for t in dst]
                total_w = sum(weights); cur = start
                for k, tok in enumerate(dst):
                    nxt = end if k == len(dst) - 1 else round(
                        start + (end - start) * sum(weights[:k + 1]) / total_w, 3)
                    new_words.append({"word": tok, "start": round(cur, 3),
                                      "end": round(nxt, 3), "prob": prob})
                    cur = nxt
            corrections.append({
                "sentence_index": si, "start": start, "end": end,
                "from": " ".join(w["word"] for w in seg),
                "to": " ".join(dst), "note": note})
            changed = True
            i += len(src)
        if changed:
            sent["text_before_glossary"] = sent.get("text", "")
            sent["words"] = new_words
            sent["text"] = " ".join(w["word"] for w in new_words)
    out["glossary"] = {"version": g.get("الإصدار"),
                       "corrections_count": len(corrections),
                       "corrections": corrections,
                       "low_confidence_threshold": threshold,
                       "low_confidence_words": low}
    return out


# ------------------------------------------------------------ كشف واقتراح قص
def norm(text):
    """تطبيع للمقارنة فقط (لا يغيّر النص المعروض): همزات، ة/ه، ي/ى، تطويل، تشكيل."""
    text = re.sub(r"[ً-ٰٟـ]", "", str(text))
    text = re.sub(r"[إأآ]", "ا", text)
    text = text.replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def similarity(a, b):
    """تشابه مدمج: تسلسل حروف + تقاطع كلمات (أثبت مع اختلاف كلمة واحدة)."""
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    seq = difflib.SequenceMatcher(None, na, nb).ratio()
    wa, wb = set(na.split()), set(nb.split())
    jac = len(wa & wb) / len(wa | wb) if wa | wb else 0.0
    return round(0.6 * seq + 0.4 * jac, 4)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


def validate_sentences(sentences, total_duration=None):
    """تنقية جمل التفريغ: إسقاط التالف، ترتيب زمني، قصّ للحدود. يعيد (جمل, أخطاء).

    لا يخترع نصًا ولا يغيّر كلمات؛ يصلح فقط البنية حتى لا ينهار الكشف/الكابشن
    على مخرجات ASR ناقصة أو ملف محرر يدويًا.
    """
    errors, clean = [], []
    if not isinstance(sentences, list):
        return [], [f"sentences ليست قائمة: {type(sentences).__name__}"]
    for i, s in enumerate(sentences):
        if not isinstance(s, dict) or not _num(s.get("start")) \
                or not _num(s.get("end")) or s["end"] <= s["start"] \
                or s["start"] < 0:
            errors.append(f"جملة {i} حدود زمنية تالفة أُسقطت: {s!r:.120}")
            continue
        words = []
        for w in s.get("words") or []:
            if isinstance(w, dict) and str(w.get("word", "")).strip() \
                    and _num(w.get("start")) and _num(w.get("end")) \
                    and w["end"] > w["start"] >= 0:
                words.append({"word": str(w["word"]).strip(),
                              "start": round(float(w["start"]), 3),
                              "end": round(float(w["end"]), 3),
                              "prob": w.get("prob", 1.0)})
        words.sort(key=lambda w: w["start"])
        text = str(s.get("text", "")).strip() \
            or " ".join(w["word"] for w in words)
        if not text:
            errors.append(f"جملة {i} بلا نص ولا كلمات أُسقطت")
            continue
        start, end = float(s["start"]), float(s["end"])
        if total_duration and _num(total_duration):
            end = min(end, float(total_duration))
            if end <= start:
                errors.append(f"جملة {i} خارج مدة الخام أُسقطت")
                continue
        clean.append({"start": round(start, 3), "end": round(end, 3),
                      "text": text, "words": words})
    clean.sort(key=lambda s: s["start"])
    return clean, errors


FILLERS = {"اه", "امم", "همم", "يعني", "طيب"}  # حشو محتمل: ثقة منخفضة، مراجعة فقط


def detect(sentences, total_duration, dup_window=8.0, silence_min=0.9,
           breath=0.28):
    """اقتراحات قص: مكرر/محاولة ناقصة/متعثر/صمت، بسبب وثقة. لا حذف آلي.

    - محاولة معادة = الجملة التالية مباشرة تشبهها وبفاصل قصير (ثقة عالية،
      تُبقى الأخيرة). أثبت تدريب الخام الصعب (جولة تالية ج) أن نافذة واسعة
      تعلّم كل لازمة متكررة في القصة كمحاولة معادة وتحذف معظم العمل.
      مكرر غير متجاور قد يكون لازمة مقصودة = ثقة منخفضة للمراجعة فقط.
    - بداية جملة ناقصة تكتمل في الجملة التالية = محاولة متعثرة.
    - صمت: يُقترح قصّ الفائض فقط مع إبقاء نَفَس (breath) قبل الكلام التالي،
      حتى لا يصير القطع قفزة حادة تلتهم بداية الجملة.
    """
    if not _num(total_duration) or total_duration <= 0:
        raise ValueError(f"total_duration غير صالحة: {total_duration!r}")
    sentences, _ = validate_sentences(sentences, total_duration)
    proposals = []

    def add(type_, start, end, reason, confidence, text):
        if end > start >= 0:
            proposals.append({"type": type_, "start": round(start, 3),
                              "end": round(end, 3), "reason": reason,
                              "confidence": round(confidence, 2), "text": text})

    # جمل مكررة / محاولات ناقصة
    for i, si in enumerate(sentences):
        ni = norm(si["text"])
        if len(ni) <= 8:
            continue
        for jj, sj in enumerate(sentences[i + 1:], start=i + 1):
            nj = norm(sj["text"])
            sim = similarity(si["text"], sj["text"])
            gap = sj["start"] - si["end"]
            # الإعادة تُقارن بآخر جملة كلام حقيقية: حشو وحده بينهما
            # (مثل «امم») لا يكسر التجاور.
            between_filler = all(
                set(norm(x["text"]).split()) <= FILLERS
                for x in sentences[i + 1:jj])
            near = between_filler and gap <= dup_window
            # محاولة ناقصة: نص الأولى بداية الثانية والأقصر بوضوح
            if len(ni) < 0.85 * len(nj) and nj.startswith(ni) and near:
                add("محاولة ناقصة", si["start"], si["end"],
                    "بداية جملة توقفت ثم اكتملت في المحاولة التالية؛ تُبقى الكاملة",
                    0.88, si["text"])
                break
            if sim >= 0.82:
                if near:
                    add("جملة مكررة", si["start"], si["end"],
                        f"تطابق {sim:.0%} مع محاولة لاحقة قريبة؛ تُبقى الأخيرة",
                        sim, si["text"])
                else:
                    add("جملة مكررة", si["start"], si["end"],
                        f"تطابق {sim:.0%} مع جملة بعيدة ({gap:.0f}ث)؛ "
                        "قد تكون لازمة مقصودة — مراجعة بشرية فقط",
                        0.55, si["text"])
                break

    # تعثر داخل الجملة: كلمة مكررة، عبارة مكررة، حشو
    for s in sentences:
        ws = [norm(w["word"]) for w in s["words"]]
        k = 0
        while k < len(ws):
            # عبارة من كلمتين مكررة فورًا: «أنا رحت أنا رحت»
            if k + 3 < len(ws) and ws[k:k + 2] == ws[k + 2:k + 4] \
                    and all(ws[k:k + 2]):
                add("تعثر", s["words"][k]["start"], s["words"][k + 1]["end"],
                    f"تكرار عبارة «{s['words'][k]['word']} "
                    f"{s['words'][k + 1]['word']}»؛ تُبقى الثانية",
                    0.88, f"{s['words'][k]['word']} {s['words'][k + 1]['word']}")
                k += 2
                continue
            if k + 1 < len(ws) and ws[k] and ws[k] == ws[k + 1]:
                add("تعثر", s["words"][k]["start"], s["words"][k]["end"],
                    f"تكرار كلمة «{s['words'][k]['word']}»؛ تُبقى الثانية",
                    0.9, s["words"][k]["word"])
            elif ws[k] in FILLERS and len(ws) > 3:
                add("حشو محتمل", s["words"][k]["start"], s["words"][k]["end"],
                    f"كلمة حشو «{s['words'][k]['word']}» — مراجعة فقط، "
                    "قد تكون من اللهجة", 0.5, s["words"][k]["word"])
            k += 1

    # صمت طويل: قصّ الفائض وإبقاء نَفَس
    prev_end = 0.0
    for idx, s in enumerate(sentences + [{"start": total_duration,
                                           "end": total_duration}]):
        gap = s["start"] - prev_end
        if gap >= silence_min:
            keep_after = 0.10 if idx == 0 else 0.18   # بعد الجملة السابقة
            keep_before = breath if idx < len(sentences) else 0.15
            cut_start = prev_end + keep_after
            cut_end = s["start"] - keep_before
            if cut_end - cut_start >= 0.25:
                add("صمت طويل", cut_start, cut_end,
                    f"فراغ {gap:.2f} ثانية؛ يُقص الفائض ويُبقى نَفَس "
                    f"{keep_before:.2f}ث قبل الكلام", 0.95, "")
        prev_end = max(prev_end, s["end"])

    proposals.sort(key=lambda p: (p["start"], p["end"]))
    # إزالة اقتراحات متداخلة مكررة النوع (نفس المدى من كاشفين)
    deduped = []
    for p in proposals:
        if deduped and p["type"] == deduped[-1]["type"] \
                and p["start"] < deduped[-1]["end"]:
            if p["confidence"] > deduped[-1]["confidence"]:
                deduped[-1] = p
            continue
        deduped.append(p)
    return deduped


def keep_ranges(total, proposals, min_confidence=0.82, min_keep=0.05):
    """مديات الإبقاء بعد الاقتراحات المعتمدة فقط؛ دمج متداخل وقصّ للحدود."""
    if not _num(total) or total <= 0:
        raise ValueError(f"total غير صالحة: {total!r}")
    cuts = []
    for p in proposals or []:
        if not isinstance(p, dict) or not _num(p.get("start")) \
                or not _num(p.get("end")) or not _num(p.get("confidence")):
            continue  # اقتراح تالف يُتجاهل لا يُسقط القص
        if p["confidence"] >= min_confidence:
            a = max(0.0, min(float(p["start"]), float(total)))
            b = max(0.0, min(float(p["end"]), float(total)))
            if b > a:
                cuts.append((a, b))
    cuts.sort()
    merged = []
    for a, b in cuts:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    keeps, cur = [], 0.0
    for a, b in merged:
        if a > cur + min_keep:
            keeps.append((round(cur, 3), round(a, 3)))
        cur = max(cur, b)
    if total > cur + min_keep:
        keeps.append((round(cur, 3), round(float(total), 3)))
    return keeps


def remap_time(t, keeps):
    """تحويل توقيت الخام إلى توقيت ما بعد القص (None إن داخل قصّ)."""
    if not _num(t):
        return None
    acc = 0.0
    for a, b in keeps:
        if t < a:
            return None
        if a <= t <= b:
            return round(acc + (t - a), 3)
        acc += b - a
    return None


# ------------------------------------------------------------ كابشن من التفريغ
def ass_time(t):
    t = max(0.0, float(t))
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def ass_escape(text):
    """هروب آمن: نص الكلمة لا يستطيع حقن أكواد ASS ({\\...}) أو كسر الحدث."""
    text = str(text).replace("\\", "＼").replace("{", "｛").replace("}", "｝")
    return re.sub(r"\s+", " ", text).strip()


def _caption_words(sentences, keeps):
    """كلمات مُعاد توقيتها على القص: [(كلمة, بداية, نهاية)] لكل جملة."""
    out = []
    for s in sentences:
        words = []
        for w in s["words"]:
            a, b = remap_time(w["start"], keeps), remap_time(w["end"], keeps)
            if a is not None and b is not None and b > a:
                words.append((ass_escape(w["word"]), a, max(b, a + 0.08)))
        if not words and s["text"]:
            a, b = remap_time(s["start"], keeps), remap_time(s["end"], keeps)
            if a is not None and b is not None and b > a:
                words = [(ass_escape(s["text"]), a, b)]
        if words:
            out.append(words)
    return out


def _balanced_groups(words, max_words=3, max_chars=22, max_group_s=2.8,
                     pause_break_s=0.65):
    """مجموعات متوازنة بلا يتيم: 7 كلمات -> 3+2+2 لا 3+3+1،
    وكسر عند وقفة طويلة حتى لا تجمع المجموعة جملتين بصريًا."""
    chunks, cur = [], []
    for w in words:
        if cur and (w[1] - cur[-1][2] > pause_break_s
                    or sum(len(x[0]) + 1 for x in cur) + len(w[0]) > max_chars
                    or w[2] - cur[0][1] > max_group_s):
            chunks.append(cur); cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    groups = []
    for chunk in chunks:
        n = len(chunk)
        k = max(1, math.ceil(n / max_words))
        base, rem = divmod(n, k)
        i = 0
        for g in range(k):
            size = base + (1 if g < rem else 0)
            groups.append(chunk[i:i + size]); i += size
    return groups


def caption_chips(sentences, keeps, max_words=3):
    """رقائق كابشن للواجهة (تحسين 11): مجموعات بتوقيتها بعد القص، JSON."""
    sentences, _ = validate_sentences(sentences)
    chips = []
    for words in _caption_words(sentences, keeps):
        for g in _balanced_groups(words, max_words=max_words):
            chips.append({"start": round(g[0][1], 3),
                          "end": round(g[-1][2], 3),
                          "text": " ".join(w[0] for w in g),
                          "words": [{"word": w[0], "start": round(w[1], 3),
                                     "end": round(w[2], 3)} for w in g]})
    return chips


def search_captions(sentences, query, keeps=None):
    """بحث نصي في الكابشن (تحسين 18) بتطبيع عربي: همزات/ة/ى/تشكيل.
    مع keeps تُستبعد الجمل المحذوفة بالقص وتُعاد أزمنة ما بعد القص
    (بدونها كان البحث يرجع المحاولة المكررة المحذوفة أيضًا)."""
    q = norm(query)
    if not q:
        return []
    sentences, _ = validate_sentences(sentences)
    hits = []
    for s in sentences:
        if q not in norm(s["text"]):
            continue
        if keeps:
            a, b = remap_time(s["start"], keeps), remap_time(s["end"], keeps)
            if a is None or b is None:
                continue
            hits.append({"start": round(a, 3), "end": round(b, 3),
                         "text": s["text"]})
        else:
            hits.append({"start": s["start"], "end": s["end"],
                         "text": s["text"]})
    return hits


def build_ass(sentences, keeps, out, width=1080, height=1920,
              max_words=3, max_chars=22, max_group_s=2.8,
              margin_v_px=None, margin_l_px=None, margin_r_px=None,
              font_scale=1.0, return_report=False, total_s=None):
    """كابشن عربي كلمة بكلمة مقروء على الهاتف، بعد إعادة التوقيت على القص.

    جولة أقوى أ — أضعف ما كان: مجموعات يتيمة من كلمة واحدة تومض 0.38ث،
    حدث أدنى 0.12ث لا يُقرأ، تعبئة \\kf تنساب فوق الكلمة فتُضعف حدّها،
    وهامشان جانبيان متماثلان يدخلان تحت أزرار المنصة يمينًا.
    الآن:
    - مجموعات متوازنة ≤3 كلمات/سطر و≤22 حرفًا، بلا يتيم، كسر عند الوقفات.
    - حدث لكل كلمة: المجموعة ظاهرة كاملة والمنطوقة مبرزة بلون وحجم 112%
      وبقيتها بيضاء، فالعين تقرأ السياق وتتابع النطق معًا.
    - توقيت مريح: ظهور قبل النطق بـ60ms، احتفاظ بالكلمة الأخيرة حتى
      حد قراءة 16 حرف/ثانية أو +0.35ث أيهما أكبر (دون مزاحمة التالية).
    - منطقة آمنة: هامش أيمن 13% (أزرار المنصة) وأيسر 6% وسفلي 21%
      للعمودي، خط يُصغَّر تلقائيًا إن تجاوز عرض السطر المنطقة الآمنة،
      حدّ خارجي سميك وظل وخلفية أعتَم لتباين على أي خلفية.
    - margin_*_px/font_scale: مقبض سحب الكابشن للموضع (تحسين 4) من
      الواجهة، مقيّد داخل حدود آمنة لا يخرج بالنص عن الشاشة.
    يعيد عدد الأحداث (توافق خلفي) أو (عدد, تقرير) مع return_report.
    """
    if not (_num(width) and _num(height)) or width < 144 or height < 144:
        raise ValueError(f"مقاس كابشن غير صالح: {width}x{height}")
    if not keeps:
        raise ValueError("keeps فارغة: لا كابشن بلا مديات إبقاء")
    if not _num(font_scale) or not 0.6 <= font_scale <= 1.6:
        raise ValueError(f"font_scale خارج النطاق [0.6,1.6]: {font_scale!r}")
    vertical = height > width
    margin_l = round(width * 0.06) if margin_l_px is None else int(margin_l_px)
    margin_r = round(width * (0.13 if vertical else 0.06)) \
        if margin_r_px is None else int(margin_r_px)
    margin_v = round(height * (0.21 if vertical else 0.08)) \
        if margin_v_px is None else int(margin_v_px)
    margin_l = max(8, min(margin_l, round(width * 0.35)))
    margin_r = max(8, min(margin_r, round(width * 0.35)))
    margin_v = max(8, min(margin_v, round(height * 0.45)))
    sentences, _ = validate_sentences(sentences)
    groups = []
    for words in _caption_words(sentences, keeps):
        groups.extend(_balanced_groups(words, max_words, max_chars,
                                       max_group_s))
    font_size = max(26, round(height * 0.048 * font_scale))
    safe_w = width - margin_l - margin_r
    longest = max((len(" ".join(w[0] for w in g)) for g in groups),
                  default=0)
    # عرض حرف عربي عريض تقريبًا 0.52 من حجم الخط في Cairo Bold
    while longest and font_size > 24 \
            and longest * font_size * 0.52 > safe_w:
        font_size -= 2
    outline = max(3, round(font_size * 0.09))
    lines = [
        "[Script Info]", "ScriptType: v4.00+",
        f"PlayResX: {int(width)}", f"PlayResY: {int(height)}",
        "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Alignment, MarginL, MarginR, "
        "MarginV, BorderStyle, Outline, Shadow",
        f"Style: Cap,{FONT},{font_size},&H00FFFFFF,&H0000D7FF,&H00000000,"
        f"&H50000000,-1,2,{margin_l},{margin_r},{margin_v},1,{outline},2",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, "
        "MarginV, Effect, Text"]
    events, prev_end, cps_max, min_dur = 0, 0.0, 0.0, 9e9
    for gi, group in enumerate(groups):
        text_len = len(" ".join(w[0] for w in group))
        next_start = groups[gi + 1][0][1] if gi + 1 < len(groups) else None
        read_until = group[0][1] + text_len / 16.0
        hold_until = max(group[-1][2] + 0.35, read_until)
        if next_start is not None:
            hold_until = min(hold_until, next_start - 0.04)
        hold_until = max(hold_until, group[-1][2])
        if total_s is not None:  # لا يمتد الاحتفاظ بعد نهاية الفيديو
            hold_until = min(hold_until, max(group[-1][2], float(total_s)))
        for wi, (word, a, b) in enumerate(group):
            start = a - 0.06 if wi == 0 else a
            start = max(start, prev_end, 0.0)
            if wi + 1 < len(group):
                end = group[wi + 1][1]
            else:
                end = hold_until
            end = max(end, start + 0.18)
            parts = []
            for wj, (w2, _, _) in enumerate(group):
                if wj == wi:
                    parts.append(r"{\c&H0000D7FF&\fscx112\fscy112}" + w2
                                 + r"{\r}")
                else:
                    parts.append(w2)
            lines.append(
                f"Dialogue: 0,{ass_time(start)},{ass_time(end)},"
                f"Cap,,0,0,0,,{' '.join(parts)}")
            prev_end = end
            events += 1
            min_dur = min(min_dur, end - start)
        span = max(0.01, hold_until - group[0][1])
        cps_max = max(cps_max, text_len / span)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, out)
    report = {"أحداث": events, "مجموعات": len(groups),
              "أقصى_كلمات_سطر": max((len(g) for g in groups), default=0),
              "أقصى_أحرف_سطر": longest,
              "أقصى_حرف_بالثانية": round(cps_max, 2),
              "أقصر_حدث_ثانية": round(min_dur, 3) if events else None,
              "حجم_خط": font_size, "هامش_أيسر": margin_l,
              "هامش_أيمن": margin_r, "هامش_سفلي": margin_v,
              "عرض_آمن": safe_w, "مقاس": f"{int(width)}x{int(height)}"}
    return (events, report) if return_report else events


def caption_qc(ass_path, width=720, height=1280):
    """فحص كابشن قابل للتنفيذ: تداخل، أحداث قصيرة، كلمات/سطر، هوامش آمنة."""
    with open(ass_path, encoding="utf-8") as f:
        text = f.read()
    style = re.search(r"Style: Cap,[^,]*,(\d+),.*?,2,(\d+),(\d+),(\d+),1,(\d+),",
                      text)
    evs = []
    for m in re.finditer(r"Dialogue: 0,([\d:.]+),([\d:.]+),Cap,,0,0,0,,(.*)",
                         text):
        def sec(t):
            h, mi, s = t.split(":")
            return int(h) * 3600 + int(mi) * 60 + float(s)
        plain = re.sub(r"\{[^}]*\}", "", m.group(3)).strip()
        evs.append((sec(m.group(1)), sec(m.group(2)), plain))
    problems = []
    for i, (a, b, t) in enumerate(evs):
        if b - a < 0.15:
            problems.append(f"حدث {i} قصير {b-a:.2f}ث")
        if len(t.split()) > 3:
            problems.append(f"حدث {i} فوق 3 كلمات: {t}")
        if i and a < evs[i - 1][1] - 0.001:
            problems.append(f"حدث {i} يتداخل مع سابقه")
    rep = {"أحداث": len(evs), "مشاكل": problems, "ناجح": not problems}
    if style:
        rep.update({"حجم_خط": int(style.group(1)),
                    "هامش_أيسر": int(style.group(2)),
                    "هامش_أيمن": int(style.group(3)),
                    "هامش_سفلي": int(style.group(4)),
                    "سمك_حد": int(style.group(5))})
        if height > width and rep["هامش_سفلي"] < height * 0.15:
            rep["مشاكل"].append("هامش سفلي يدخل واجهة المنصة")
            rep["ناجح"] = False
    return rep


# ------------------------------------------------------------ بناء وproof
def build_demo():
    os.makedirs(SAMPLES, exist_ok=True)
    speech = os.path.join(SAMPLES, "خام-كلام.mp3")
    if not os.path.exists(speech):
        raise SystemExit("عينة الكلام غير موجودة: " + speech)
    total = duration(speech)

    # 1) تفريغ محلي
    raw_result = transcribe(speech)
    with open(os.path.join(SAMPLES, "تفريغ-قبل-القاموس.json"),
                               "w", encoding="utf-8") as _f2_file:
        json.dump(raw_result, _f2_file,
                      ensure_ascii=False, indent=1)
    result = apply_glossary(raw_result)
    with open(os.path.join(SAMPLES, "تفريغ.json"), "w",
                           encoding="utf-8") as _f2_file:
        json.dump(result, _f2_file, ensure_ascii=False, indent=1)
    with open(os.path.join(SAMPLES, "سجل-تصحيحات.json"), "w",
                   encoding="utf-8") as _f2_file:
        json.dump(result["glossary"],
                      _f2_file, ensure_ascii=False, indent=1)
    print(f"تصحيحات القاموس: {result['glossary']['corrections_count']}")
    sentences = result["sentences"]
    print(f"جمل مفرغة: {len(sentences)}")
    for s in sentences:
        print(f"  {s['start']:.2f}-{s['end']:.2f} {s['text']}")

    # 2) كشف واقتراح قص
    proposals = detect(sentences, total)
    with open(os.path.join(SAMPLES, "اقتراحات-القص.json"),
                              "w", encoding="utf-8") as _f2_file:
        json.dump(proposals, _f2_file,
                      ensure_ascii=False, indent=1)
    print(f"اقتراحات قص: {len(proposals)}")
    for p in proposals:
        print(f"  [{p['type']}] {p['start']:.2f}-{p['end']:.2f} {p['reason']}")
    keeps = keep_ranges(total, proposals)
    print(f"مديات إبقاء: {keeps}")

    # 3) كابشن من التفريغ
    ass = os.path.join(SAMPLES, "كابشن-من-التفريغ.ass")
    events = build_ass(sentences, keeps, ass)
    print(f"أحداث كابشن: {events}")

    # 4) خام فيديو: خلفية بسيطة + B-roll صورة فوق الخام + قص + تنظيف صوت
    broll = os.path.join(HERE, "عينة-المحرر", "broll-باب.jpg")
    out = os.path.join(SAMPLES, "نتيجة-تفريغ-وقص.mp4")
    # قص الصوت والصورة بمديات الإبقاء عبر select/aselect
    expr = "+".join(f"between(t,{a},{b})" for a, b in keeps)
    new_total = sum(b - a for a, b in keeps)
    broll_start = max(0.0, new_total - 3.0)
    vf = (f"select='{expr}',setpts=N/FRAME_RATE/TB,"
          f"ass='{ass}':fontsdir='{FONTS_DIR}'")
    # B-roll: صورة في الثلث العلوي آخر 3 ثوانٍ، بعيدًا عن الكابشن
    fc = (f"[0:v]{vf}[base];"
          f"[2:v]scale=720:-2,format=rgba,"
          f"fade=t=in:st={broll_start}:d=0.4:alpha=1,"
          f"fade=t=out:st={new_total - 0.4}:d=0.4:alpha=1[br];"
          f"[base][br]overlay=(W-w)/2:180:enable='gte(t,{broll_start})'[v];"
          f"[1:a]aselect='{expr}',asetpts=N/SR/TB,"
          f"highpass=f=80,afftdn=nf=-25,"
          f"loudnorm=I=-16:TP=-1.5:LRA=11[a]")
    run(["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-t", str(total),
         "-i", "color=c=0x10151c:s=1080x1920:r=24",
         "-i", speech, "-loop", "1", "-t", str(total), "-i", broll,
         "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
         "-t", str(round(new_total, 3)),
         "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", out])
    print(f"النتيجة: {out} مدة {duration(out):.2f} من {total:.2f}")

    # 5) كونتاكت شيت + proof
    sheet = os.path.join(SAMPLES, "كونتاكت-تفريغ-وقص.jpg")
    run(["ffmpeg", "-y", "-v", "error", "-i", out,
         "-vf", "fps=1,scale=270:480,tile=4x3", "-frames:v", "1", sheet])
    proof = proof_video(out)
    proof.update({"sentences": len(sentences),
                  "proposals": proposals, "keeps": keeps,
                  "caption_events": events,
                  "raw_duration": round(total, 2)})
    with open(os.path.join(SAMPLES, "proof.json"), "w",
                          encoding="utf-8") as _f2_file:
        json.dump(proof, _f2_file, ensure_ascii=False, indent=1)
    print(json.dumps(proof, ensure_ascii=False))
    return proof


def proof_video(path):
    """proof بعد التصدير: فك ترميز كامل + علو صوت + مدة."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path,
                        "-f", "null", "-"], capture_output=True, text=True)
    loud = subprocess.run(
        ["ffmpeg", "-i", path, "-af", "loudnorm=print_format=json",
         "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", loud.stderr, re.S)
    stats = json.loads(m.group(0)) if m else {}
    return {"decode_ok": r.returncode == 0,
            "duration": round(duration(path), 2),
            "lufs": float(stats.get("input_i", 0)),
            "true_peak": float(stats.get("input_tp", 0))}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["demo", "transcribe", "correct"])
    ap.add_argument("path", nargs="?")
    ap.add_argument("--out-dir", help="مجلد مخرجات correct (افتراضيًا مجلد المدخل)")
    ap.add_argument("--glossary", default=GLOSSARY, help="مسار قاموس بديل")
    ap.add_argument("--ass", action="store_true",
                    help="مع correct: بناء كابشن ASS من التفريغ المصحح بعد اقتراحات القص")
    a = ap.parse_args()
    if a.cmd == "demo":
        build_demo()
    elif a.cmd == "transcribe":
        print(json.dumps(apply_glossary(transcribe(a.path),
                                        load_glossary(a.glossary)),
                         ensure_ascii=False, indent=1))
    else:  # correct: بلا إعادة تفريغ
        with open(a.path, encoding="utf-8") as _json_file:
            result = json.load(_json_file)
        fixed = apply_glossary(result, load_glossary(a.glossary))
        outdir = a.out_dir or os.path.dirname(os.path.abspath(a.path))
        os.makedirs(outdir, exist_ok=True)
        with open(os.path.join(outdir, "تفريغ-مصحح.json"), "w",
                              encoding="utf-8") as _f2_file:
            json.dump(fixed, _f2_file, ensure_ascii=False, indent=1)
        with open(os.path.join(outdir, "سجل-تصحيحات-القاموس.json"), "w",
                       encoding="utf-8") as _f2_file:
            json.dump(fixed["glossary"],
                              _f2_file, ensure_ascii=False, indent=1)
        print(json.dumps(fixed["glossary"], ensure_ascii=False, indent=1))
        if a.ass:
            sents = fixed["sentences"]
            total = max((s["end"] for s in sents), default=0)
            keeps = keep_ranges(total, detect(sents, total))
            events = build_ass(sents, keeps,
                               os.path.join(outdir, "كابشن-مصحح.ass"))
            print(f"كابشن مصحح: {events} حدث، مديات إبقاء {keeps}")
