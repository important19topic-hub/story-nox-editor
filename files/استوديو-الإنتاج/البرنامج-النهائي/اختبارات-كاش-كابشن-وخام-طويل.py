#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات كاش كابشن الكلمة qtrle + خام طويل مركّب واقعي.

افتراضيًا (سريع): سقف مستقل 1024MB/30يومًا خارج سقف التراكب
2048MB/30يومًا، LRU بنفس الأمان (لا خارج المجلد ولا غريب/رابط/
مؤقت/مفتوح/محمي/حديث)، أمر كاش-تراكب الموحّد، وبناء مسار كابشن
فعلي: miss ثم hit ببصمة محتوى ثم miss عند تغيير كلمة.

--long: يبني خامًا مركّبًا 225ث (10 فصول: صمت/محاولة معادة/
صمت/محاولة سليمة 15ث، ظلمة غامقة في فصلين) ومشروعًا يختار
المحاولات السليمة فقط (ناتج 150ث) وكلمات موقوتة، ويصدّره عبر
برنامج.py CLI (تراكب مباشر + كابشن كلمة + مقسّم) مرتين قياسًا
للزمن وذاكرة شجرة العمليات وproof وحجوم الكاشين، في
عينة-خام-طويل/ بجانب هذا الملف مع تقرير-خام-طويل.json.
لا نشر، لا مدفوع، لا ثري دي، والحذف داخل مجلدي كاش الاختبار فقط.
التشغيل: python3 اختبارات-كاش-كابشن-وخام-طويل.py [--long]
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(HERE, "برنامج.py")
SAMPLE = os.path.join(HERE, "عينة")
LONG_DIR = os.path.join(HERE, "عينة-خام-طويل")

spec = importlib.util.spec_from_file_location("final_program_b", PROG)
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_b"] = prog
spec.loader.exec_module(prog)

passed = failed = 0
results = []


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
    results.append({"name": name, "ok": bool(cond),
                    "detail": str(detail)[:400]})
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""), flush=True)


def seed(folder, name, nbytes, age_days, now):
    p = os.path.join(folder, name)
    with open(p, "wb") as f:
        f.write(b"q" * nbytes)
    t = now - age_days * 86400
    os.utime(p, (t, t))
    return p


def cli(*args):
    r = subprocess.run([sys.executable, PROG, *args],
                       capture_output=True, text=True, timeout=1200)
    try:
        return r.returncode, json.loads(r.stdout)
    except ValueError:
        return r.returncode, {"stdout": r.stdout[-600:],
                              "stderr": r.stderr[-600:]}


def unit_tests():
    for k in ("STORY_NOX_OVERLAY_CACHE_MAX_MB",
              "STORY_NOX_OVERLAY_CACHE_MAX_AGE_DAYS",
              "STORY_NOX_CAPTION_CACHE_MAX_MB",
              "STORY_NOX_CAPTION_CACHE_MAX_AGE_DAYS"):
        os.environ.pop(k, None)
    tmp = tempfile.mkdtemp(prefix="كاش-كابشن-")
    try:
        now = time.time()
        cap_dir = os.path.join(tmp, "كاش-كابشن-كلمة")
        ov_dir = os.path.join(tmp, "كاش-تراكب")
        os.makedirs(cap_dir)
        os.makedirs(ov_dir)

        insp_c = prog.inspect_caption_cache(cap_dir)
        insp_o = prog.inspect_overlay_cache(ov_dir)
        check("سقف الكابشن الافتراضي 1024MB/30يومًا مستقل عن 2048/30",
              insp_c["max_bytes"] == 1024 * 1024 * 1024
              and insp_c["max_age_days"] == 30
              and insp_o["max_bytes"] == 2048 * 1024 * 1024
              and insp_o["max_age_days"] == 30, (insp_c, insp_o))
        os.environ["STORY_NOX_CAPTION_CACHE_MAX_MB"] = "512"
        check("بيئة سقف الكابشن لا تمس سقف التراكب",
              prog.inspect_caption_cache(cap_dir)["max_bytes"]
              == 512 * 1024 * 1024
              and prog.inspect_overlay_cache(ov_dir)["max_bytes"]
              == 2048 * 1024 * 1024)
        del os.environ["STORY_NOX_CAPTION_CACHE_MAX_MB"]
        try:
            prog.cleanup_caption_cache(cap_dir, max_bytes=-1)
            check("سقف سالب مرفوض", False)
        except ValueError:
            check("سقف سالب مرفوض", True)
        try:
            prog.normalize_export_options(caption_cache_max_bytes=-5)
            check("خيار تصدير بسقف كابشن سالب مرفوض", False)
        except ValueError:
            check("خيار تصدير بسقف كابشن سالب مرفوض", True)

        # ---- LRU + أمان: 5 مسارات كابشن 100KB متدرجة القدم
        outside = seed(tmp, "خارج-الكاش.mov", 5000, 9, now)
        seeded = [seed(cap_dir, f"كابشن-كلمة-{'%032x' % i}.mov",
                       100_000, 10 - i, now) for i in range(5)]
        alien = seed(cap_dir, "ملف-غريب.txt", 7000, 9, now)
        ov_named = seed(cap_dir, f"طبقة-{'a' * 32}.mov", 100_000, 9, now)
        tmpf = seed(cap_dir, f"كابشن-كلمة-{'b' * 32}.tmp.mov",
                    100_000, 9, now)
        link = os.path.join(cap_dir, f"كابشن-كلمة-{'c' * 32}.mov")
        os.symlink(outside, link)
        sub = os.path.join(cap_dir, f"كابشن-كلمة-{'d' * 32}.mov")
        os.makedirs(sub)
        with open(seeded[0], "rb") as fh:          # مفتوح فعليًا
            try:
                rep = prog.cleanup_caption_cache(
                    cap_dir, max_bytes=350_000, max_age_days=0,
                    protected=[seeded[1]], grace_seconds=0)
            finally:
                fh.close()
        check("سقف كابشن 350KB: المتبقي 300KB (لا يُحتسب الغريب)",
              rep["remaining_bytes"] == 300_000
              and rep["before_files"] == 5, rep)
        check("LRU كابشن: حُذفت الأقدم غير المحمية أولًا",
              not os.path.exists(seeded[2])
              and not os.path.exists(seeded[3])
              and os.path.exists(seeded[4]))
        check("المحمي والمفتوح لم يُحذفا رغم قدمهما",
              os.path.exists(seeded[0]) and os.path.exists(seeded[1]),
              rep.get("skipped"))
        check("خارج/غريب/اسم-تراكب/مؤقت/رابط/مجلد فرعي لم تُلمس",
              os.path.isfile(outside) and os.path.isfile(alien)
              and os.path.isfile(ov_named) and os.path.isfile(tmpf)
              and os.path.islink(link) and os.path.isdir(sub))

        # ---- عمر + مهلة حديث
        rep2 = prog.cleanup_caption_cache(
            cap_dir, max_bytes=0, max_age_days=2, grace_seconds=0,
            protected=[seeded[0], seeded[1]])
        check("سقف عمر يومين يحذف منتهي الكابشن فقط",
              not os.path.exists(seeded[4])
              and rep2["deleted_count"] >= 1
              and os.path.isfile(alien), rep2)
        fresh = seed(cap_dir, f"كابشن-كلمة-{'e' * 32}.mov",
                     200_000, 0, now)
        rep3 = prog.cleanup_caption_cache(
            cap_dir, max_bytes=100_000, max_age_days=0,
            grace_seconds=120)
        check("حديث التعديل محمي بالمهلة ويُعلن تجاوز السقف",
              os.path.isfile(fresh) and rep3["over_cap_bytes"] > 0
              and any(s["reason"] == "recent_grace"
                      for s in rep3["skipped"]), rep3)

        # ---- استقلال السقفين في الأمر الموحّد (برمجيًا وCLI)
        for i in range(3):
            seed(ov_dir, f"طبقة-{'%032x' % (10 + i)}.mov",
                 300_000, 5, now)
        both = prog.cleanup_all_caches(
            ov_dir, cap_dir, overlay_max_bytes=1_000_000,
            overlay_max_age_days=0, caption_max_bytes=150_000,
            caption_max_age_days=0, grace_seconds=0)
        check("موحّد: التراكب تحت سقفه لم يُمس والكابشن قُلّم لسقفه",
              both["overlay"]["deleted_count"] == 0
              and both["overlay"]["remaining_bytes"] == 900_000
              and both["caption"]["remaining_bytes"] <= 150_000, both)
        code, rep_cli = cli("كاش-موحد", "--dir", ov_dir,
                            "--caption-dir", cap_dir)
        check("CLI كاش-موحد افتراضي محاكاة بلا حذف وتقريران",
              code == 0 and rep_cli.get("dry_run") is True
              and rep_cli.get("caption_cache", {}).get("dry_run") is True
              and rep_cli.get("caches_summary", {}).get(
                  "deleted_count") is not None, rep_cli)
        code, rep_only = cli("كاش-تراكب", "--dir", ov_dir,
                             "--only", "overlay")
        check("CLI --only overlay بالشكل القديم بلا قسم كابشن",
              code == 0 and rep_only.get("dry_run") is True
              and "caption_cache" not in rep_only, rep_only)
        code, rep_cap = cli("كاش-تراكب", "--only", "caption",
                            "--caption-dir", cap_dir,
                            "--caption-max-mb", "0.05",
                            "--grace-seconds", "0", "--clean")
        check("CLI --only caption --clean يقلّم الكابشن وحده",
              code == 0 and rep_cap["remaining_bytes"] <= 52_428
              and rep_cap.get("cache_kind") == "caption_word_qtrle"
              and os.path.isfile(alien)
              and prog.inspect_overlay_cache(ov_dir)["bytes"] == 900_000,
              rep_cap)

        # ---- بناء مسار فعلي: miss/hit/تغيّر/تعطيل/سقف صغير
        base = os.path.join(SAMPLE, "خام-صغير.mp4")
        words = [{"word": w, "start": a, "end": b, "sent": s,
                  "source": "asr"}
                 for w, a, b, s in (("لا", .2, .6, 0), ("تفتح", .6, 1.1, 0),
                                    ("الباب", 1.1, 1.9, 0),
                                    ("الطرقة", 2.1, 2.9, 1),
                                    ("تعرف", 2.9, 3.3, 1),
                                    ("اسمك", 3.3, 3.9, 1))]
        out = os.path.join(tmp, "ناتج")
        old_seeded = seed(os.path.join(out, "كاش-كابشن-كلمة")
                          if os.makedirs(os.path.join(
                              out, "كاش-كابشن-كلمة"), exist_ok=True)
                          is None else out,
                          f"كابشن-كلمة-{'f' * 32}.mov", 400_000, 5, now)
        r1 = prog._word_caption_track(words, base, out,
                                      cache_max_bytes=300_000)
        check("بناء أول miss في كاش-كابشن-كلمة ببصمة وqtrle فعلي",
              r1["cache_hit"] is False
              and os.path.basename(os.path.dirname(r1["track"]))
              == "كاش-كابشن-كلمة"
              and prog._CAPTION_CACHE_FILE_RE.match(
                  os.path.basename(r1["track"]))
              and (prog._probe_media(r1["track"]) or {}).get(
                  "video_codec") == "qtrle", r1)
        check("سقف صغير عند البناء: القديم حُذف والحالي محمي معلن",
              not os.path.exists(old_seeded)
              and os.path.isfile(r1["track"])
              and (r1["cache_cleanup"] or {}).get(
                  "deleted_count", 0) >= 1, r1.get("cache_cleanup"))
        mtime1 = os.stat(r1["track"]).st_mtime
        r2 = prog._word_caption_track(words, base, out,
                                      cache_max_bytes=300_000)
        check("بناء ثانٍ hit: نفس المسار/البصمة/الحالات بلا إعادة بناء",
              r2["cache_hit"] is True and r2["track"] == r1["track"]
              and r2["cache_key"] == r1["cache_key"]
              and r2["states"] == r1["states"]
              and os.stat(r2["track"]).st_mtime == mtime1, r2)
        words2 = [dict(w) for w in words]
        words2[2]["word"] = "النافذة"
        r3 = prog._word_caption_track(words2, base, out)
        check("تغيّر كلمة = بصمة جديدة وmiss (لا إصابة خاطئة)",
              r3["cache_hit"] is False
              and r3["cache_key"] != r1["cache_key"]
              and os.path.isfile(r1["track"]), r3)
        r4 = prog._word_caption_track(words, base, out, cache=False)
        check("تعطيل الكاش يبقي المسار القديم حرفيًا بلا تنظيف",
              r4["track"].endswith(os.path.join(
                  "كابشن-كلمة", "مسار-كابشن-كلمة.mov"))
              and r4["cache_cleanup"] is None
              and os.path.isfile(r4["track"]), r4)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------ خام طويل
SENTENCES = [
    "في آخر الليل سمعت طرقة خفيفة على باب الغرفة المقفلة منذ سنوات طويلة ولم يكن في البيت أحد غيري أبدا",
    "اقتربت ببطء وأنا أعد خطواتي في الممر المظلم ثم توقفت الطرقة فجأة كأن الذي خلف الباب ينتظر أن أفتح",
    "وضعت أذني على الخشب البارد فسمعت تنفسا بطيئا منتظما ثم همسا يناديني باسمي بصوت يشبه صوت أمي تماما",
    "تراجعت خطوة وقلبي يضرب صدري بقوة لكن الهمس عاد من جديد وقال افتح الباب أنا أعرف أنك وحدك الليلة",
    "انطفأ نور الممر فجأة وبقي ضوء خافت يتسرب من تحت الباب يتحرك يمينا ويسارا كأن أحدا يمشي خلفه بلا قدمين",
    "أمسكت هاتفي لأتصل بأخي فوجدت الشاشة سوداء وبطارية ممتلئة ورسالة جديدة تقول لا تفتح مهما سمعت من أصوات",
    "ثم جاءت طرقة أقوى هزت الباب كله وتساقط الغبار من الإطار وسمعت ضحكة قصيرة مكتومة من الجهة الأخرى",
    "ركضت إلى المطبخ وأخذت سكينا كبيرة وعدت وأنا أرتجف فوجدت آثار أقدام مبللة تبدأ من الباب وتنتهي عند سريري",
    "خفت الضوء أكثر حتى صار الممر أسود تقريبا ولم يبق إلا شق رفيع يلمع ثم يختفي مع كل نفس خلف الباب",
    "سألت بصوت مرتجف من هناك فصمت كل شيء لحظة طويلة ثم أجاب الصوت نفسه أنا الذي خرج من البيت تلك الليلة",
    "عندها تذكرت أن جدي حذرنا دائما من الغرفة الأخيرة وقال إن من يفتحها بعد منتصف الليل لا يعود كما كان",
    "جلست على الأرض حتى طلع الفجر وأنا أحدق في الباب المقفل وعندما أشرقت الشمس اختفت الآثار وبقي الهمس في أذني",
]
CHAPTER_RAW = 22.5        # 2 صمت + 4 محاولة + 1.5 صمت + 15 سليمة
GOOD_LEN = 15.0
DARK_CHAPTERS = (3, 7)    # ظلمة غامقة أول 3ث من المحاولة السليمة


def word_schedule(sentence, start):
    """كلمات الجملة موزعة على 15ث بوقفات طبيعية (توقيت معلن مركّب)."""
    toks = sentence.split()
    weights = [max(len(t), 2) for t in toks]
    pauses = [0.75 if (i + 1) % 6 == 0 and i + 1 < len(toks) else 0.10
              for i in range(len(toks))]
    avail = GOOD_LEN - 0.6 - sum(pauses)
    unit = avail / sum(weights)
    out, cur = [], start + 0.3
    for tok, w, p in zip(toks, weights, pauses):
        dur = max(0.22, w * unit)
        out.append({"word": tok, "start": round(cur, 3),
                    "end": round(cur + dur, 3)})
        cur += dur + p
    return out


def synth_audio(path, chapters):
    """صوت راوٍ مركّب: نبضات صوتية بهارمونيات لكل كلمة، محاولات
    معادة متعثرة، وصمت بغرفة خافتة بينها. WAV أحادي 48k."""
    import numpy as np
    sr = 48000
    total = int(CHAPTER_RAW * len(chapters) * sr)
    rng = np.random.default_rng(7)
    # ضجيج غرفة خافت مفلتر (متوسط متحرك) تحت كل شيء
    noise = rng.standard_normal(total).astype(np.float32)
    kernel = np.ones(240, dtype=np.float32) / 240
    room = np.convolve(noise, kernel, mode="same") * 0.012
    audio = room.copy()

    def burst(t0, t1, f0, amp=0.30):
        n0, n1 = int(t0 * sr), int(t1 * sr)
        if n1 <= n0:
            return
        t = np.arange(n1 - n0, dtype=np.float32) / sr
        f = f0 * (1 + 0.06 * np.sin(2 * np.pi * 2.3 * t)
                  - 0.10 * t / max(t1 - t0, 0.01))
        phase = 2 * np.pi * np.cumsum(f) / sr
        sig = (np.sin(phase) + 0.55 * np.sin(2 * phase)
               + 0.30 * np.sin(3 * phase + 0.4)
               + 0.16 * np.sin(4.7 * phase)
               + 0.05 * rng.standard_normal(len(t)).astype(np.float32))
        env = np.minimum(1, np.minimum(t / 0.03,
                                       (t[-1] - t) / 0.05 + 0.2))
        # تقطيع مقاطع داخل الكلمة حتى لا يكون نغمة مصمتة
        env *= 0.75 + 0.25 * np.sin(2 * np.pi * 9 * t)
        audio[n0:n1] += (amp * sig * env).astype(np.float32)

    for ch in chapters:
        base = ch["raw_start"]
        # محاولة معادة: أول 5 كلمات ثم تعثر وتكرار مقطع
        t = base + 2.0
        for w in ch["words"][:5]:
            burst(t, t + 0.34, 118)
            t += 0.46
        burst(t + 0.35, t + 0.62, 104, amp=0.22)   # تعثر
        burst(t + 0.78, t + 1.12, 112, amp=0.26)   # إعادة
        for i, w in enumerate(ch["words"]):        # السليمة
            burst(w["raw_start"], w["raw_end"],
                  102 + 14 * ((i * 37) % 5) / 4)
    peak = float(np.max(np.abs(audio))) or 1.0
    audio = audio * min(1.0, 0.78 / peak)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((audio * 32767).astype("<i2").tobytes())
    return {"peak": round(peak, 3),
            "rms": round(float(np.sqrt(np.mean(audio ** 2))), 4)}


def build_long():
    os.makedirs(LONG_DIR, exist_ok=True)
    chapters, words_all, clips, captions = [], [], [], []
    for i, sent in enumerate(SENTENCES[:10]):
        raw_start = i * CHAPTER_RAW
        good_raw = raw_start + 7.5
        ws = word_schedule(sent, i * GOOD_LEN)
        for w in ws:
            w["sent"] = i
            w["source"] = "composite_schedule"
            w["raw_start"] = round(good_raw + (w["start"] - i * GOOD_LEN), 3)
            w["raw_end"] = round(good_raw + (w["end"] - i * GOOD_LEN), 3)
        chapters.append({"index": i, "raw_start": raw_start,
                         "good_raw_start": good_raw, "words": ws,
                         "sentence": sent, "dark": i in DARK_CHAPTERS})
        words_all += [{k: w[k] for k in ("word", "start", "end",
                                         "sent", "source")} for w in ws]
        clips.append({
            "id": f"سليمة-{i + 1:02d}", "kind": "video",
            "source": "خام-طويل-مركب.mp4",
            "timeline_start": i * GOOD_LEN, "source_in": good_raw,
            "source_out": good_raw + GOOD_LEN, "duration": GOOD_LEN,
            "text": "", "opacity": 1.0, "gain_db": 0.0, "scale": 1.0})
        # بوابة الكابشن: حدث ≤3 كلمات — كليبات كابشن بثلاثيات موقوتة
        for j in range(0, len(ws), 3):
            part = ws[j:j + 3]
            captions.append({
                "id": f"ك{i + 1:02d}-{j // 3 + 1}", "kind": "text",
                "source": "",
                "timeline_start": part[0]["start"], "source_in": 0.0,
                "source_out": None,
                "duration": round(part[-1]["end"] - part[0]["start"], 3),
                "text": " ".join(w["word"] for w in part),
                "opacity": 1.0, "gain_db": 0.0, "scale": 1.0})
    raw = os.path.join(LONG_DIR, "خام-طويل-مركب.mp4")
    if not os.path.isfile(raw):
        wav = os.path.join(LONG_DIR, "صوت-خام-طويل.wav")
        audio_info = synth_audio(wav, chapters)
        dark = "+".join(
            f"between(t,{c['good_raw_start']},{c['good_raw_start'] + 3})"
            for c in chapters if c["dark"])
        silence_dark = "+".join(
            f"between(t,{c['raw_start']},{c['raw_start'] + 2})"
            for c in chapters)
        # مشهد راوٍ داكن شبه ثابت (كما قناة قصص): جدار متدرج وباب
        # بشق نور وصورة ظلية، حركة شق النور والظلمة فقط — لا ضجيج
        # مصطنع يضخّم الخام ويرفع زمن كل مرحلة بلا واقعية.
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (720, 1280))
        d = ImageDraw.Draw(img, "RGBA")
        for y in range(1280):
            t = y / 1280
            d.line([(0, y), (720, y)],
                   fill=(int(18 + 24 * (1 - t)), int(26 + 32 * (1 - t)),
                         int(44 + 46 * (1 - t))))
        d.rectangle([520, 120, 700, 1080], fill=(26, 32, 46))
        d.rectangle([556, 150, 584, 1050], fill=(255, 214, 150, 190))
        d.rectangle([0, 1080, 720, 1280], fill=(10, 12, 18))
        d.ellipse([245, 330, 475, 560], fill=(5, 6, 9, 235))
        d.polygon([(150, 1280), (190, 760), (530, 760), (575, 1280)],
                  fill=(5, 6, 9, 235))
        d.rectangle([300, 470, 420, 500], fill=(32, 36, 46, 200))
        base_png = os.path.join(LONG_DIR, "قاعدة-مشهد-خام.png")
        img.save(base_png)
        vf = ("drawbox=x='556+3*sin(t*1.7)':y=150:w=28:h=900:"
              "color=0xffd9a0@0.16:t=fill,"
              "drawbox=x=0:y=0:w=720:h=1280:color=black@0.58:t=fill:"
              f"enable='{dark}',"
              "drawbox=x=0:y=0:w=720:h=1280:color=black@0.35:t=fill:"
              f"enable='{silence_dark}',format=yuv420p")
        t0 = time.time()
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-loop", "1",
             "-framerate", "24", "-t", f"{CHAPTER_RAW * len(chapters):.0f}",
             "-i", base_png, "-i", wav, "-vf", vf,
             "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
             "-preset", "ultrafast", "-crf", "23", "-r", "24",
             "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
             "-shortest", raw], check=True)
        os.unlink(wav)
        print(f"بُني الخام {os.path.getsize(raw) / 1e6:.1f}MB "
              f"في {time.time() - t0:.1f}ث صوت={audio_info}", flush=True)
    shutil.copyfile(os.path.join(SAMPLE, "بطاقة-باب.png"),
                    os.path.join(LONG_DIR, "بطاقة-باب.png"))
    project = {
        "schema": "story-nox-unified/2", "name": "خام-طويل-مركب-واقعي",
        "timeline": {"width": 720, "height": 1280, "fps": 24, "tracks": [
            {"id": "رئيسي", "kind": "video", "z_order": 0, "muted": False,
             "hidden": False, "clips": clips},
            {"id": "تراكب", "kind": "video", "z_order": 10, "muted": False,
             "hidden": False, "clips": [{
                 "id": "بطاقة-باب", "kind": "image",
                 "source": "بطاقة-باب.png", "timeline_start": 0.5,
                 "source_in": 0.0, "source_out": None, "duration": 6.0,
                 "text": "", "opacity": 0.96, "gain_db": 0.0,
                 "scale": 0.62}]},
            {"id": "كابشن", "kind": "caption", "z_order": 20,
             "muted": False, "hidden": False, "clips": captions}]},
        "style": "horror_cold", "captions": {"font_scale": 1.0},
        "audio": {}, "export": {"targets": ["draft"]}, "notes": [],
        "broll": [], "house_spec": {}, "edit_requests": [],
        "approvals": {}, "provenance": {"composite": "silence/retakes/"
                                        "darkness/caption 225s->150s"}}
    with open(os.path.join(LONG_DIR, "مشروع-خام-طويل.json"), "w",
              encoding="utf-8") as f:
        json.dump(project, f, ensure_ascii=False, indent=1)
    with open(os.path.join(LONG_DIR, "كلمات-خام-طويل.json"), "w",
              encoding="utf-8") as f:
        json.dump({"meta": {"المصدر": "جدول مركّب معلن، لا ASR",
                            "words": len(words_all)},
                   "words": words_all}, f, ensure_ascii=False, indent=1)
    return chapters, words_all


def tree_rss_mb(root_pid):
    """مجموع VmRSS لشجرة العملية من /proc (تقريبي: صفحات مشتركة
    قد تُحسب أكثر من مرة بين الأبناء)."""
    ppid, rss = {}, {}
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            with open(f"/proc/{name}/stat", "rb") as f:
                parts = f.read().rsplit(b")", 1)[-1].split()
            ppid[int(name)] = int(parts[1])
            with open(f"/proc/{name}/status", encoding="utf-8",
                      errors="ignore") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        rss[int(name)] = int(line.split()[1])
                        break
        except (OSError, ValueError, IndexError):
            continue
    total, frontier = 0, [root_pid]
    seen = set()
    while frontier:
        pid = frontier.pop()
        if pid in seen:
            continue
        seen.add(pid)
        total += rss.get(pid, 0)
        frontier += [p for p, pp in ppid.items() if pp == pid]
    return total / 1024.0


def run_measured(cmd):
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    peak = 0.0
    while proc.poll() is None:
        peak = max(peak, tree_rss_mb(proc.pid))
        time.sleep(0.4)
    out, err = proc.communicate()
    return {"code": proc.returncode, "seconds": round(time.time() - t0, 1),
            "peak_tree_rss_mb": round(peak),
            "stdout": out, "stderr": err[-800:]}


def dir_bytes(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def long_test():
    chapters, words = build_long()
    raw = os.path.join(LONG_DIR, "خام-طويل-مركب.mp4")
    info = prog._probe_media(raw)
    check("خام مركّب 225ث 720x1280 بصوت (صمت/محاولات/ظلمة داخله)",
          info and abs(info["duration"] - 225) < 1.5
          and info["width"] == 720 and info["has_audio"], info)
    out = os.path.join(LONG_DIR, "ناتج")
    cmd = [sys.executable, PROG, "تصدير",
           os.path.join(LONG_DIR, "مشروع-خام-طويل.json"),
           "--out", out, "--base", LONG_DIR, "--chunked",
           "--words", os.path.join(LONG_DIR, "كلمات-خام-طويل.json"),
           "--chunk-seconds", "15", "--workers", "3",
           "--preset", "veryfast", "--crf", "23"]
    runs = []
    for n in (1, 2):
        m = run_measured(cmd)
        try:
            summary = json.loads(m.pop("stdout"))
        except ValueError:
            summary = {"error": m["stderr"]}
        m["summary"] = summary
        runs.append(m)
        wc = summary.get("word_caption") or {}
        print(f"تشغيل {n}: {m['seconds']}ث ذاكرة~{m['peak_tree_rss_mb']}MB "
              f"ok={summary.get('ok')} proof="
              f"{(summary.get('proof') or {}).get('verdict')} "
              f"caption_hit={wc.get('cache_hit')} "
              f"track={(wc.get('track_bytes') or 0) / 1e6:.1f}MB"
              + (f" error={summary.get('error')}"
                 if summary.get("error") else ""), flush=True)
    s1, s2 = runs[0]["summary"], runs[1]["summary"]
    wc1, wc2 = s1.get("word_caption") or {}, s2.get("word_caption") or {}
    final = s1.get("final") or ""
    finfo = prog._probe_media(final) if os.path.isfile(final) else None
    check("تصدير طويل أول: ok وproof pass وناتج ~150ث",
          runs[0]["code"] == 0 and s1.get("ok") is True
          and (s1.get("proof") or {}).get("verdict") == "pass"
          and finfo and abs(finfo["duration"] - 150) < 1.5,
          {"code": runs[0]["code"], "proof": s1.get("proof"),
           "dur": finfo and finfo["duration"], "err": runs[0]["stderr"]})
    check("كابشن طويل: miss أولًا ثم hit ثانيًا بنفس البصمة",
          wc1.get("cache_hit") is False and wc2.get("cache_hit") is True
          and wc1.get("cache_key") == wc2.get("cache_key")
          and wc1.get("count") == len(words), (wc1, wc2))
    check("تشغيل ثانٍ أسرع فعليًا (كاش كابشن+تركيب+أجزاء)",
          runs[1]["seconds"] < runs[0]["seconds"],
          (runs[0]["seconds"], runs[1]["seconds"]))
    cap_cache = os.path.join(out, "كاش-كابشن-كلمة")
    ov_cache = os.path.join(out, "كاش-تراكب")
    report = {
        "raw": {"path": raw, "seconds": info["duration"],
                "bytes": os.path.getsize(raw),
                "chapters": len(chapters),
                "structure": "10×(2s صمت+4s محاولة معادة+1.5s صمت+"
                             "15s سليمة)، ظلمة أول 3s في فصلين",
                "words": len(words)},
        "runs": [{k: r[k] for k in ("code", "seconds",
                                    "peak_tree_rss_mb")}
                 | {"ok": r["summary"].get("ok"),
                    "error": r["summary"].get("error"),
                    "proof": r["summary"].get("proof"),
                    "caption_cache_hit": (r["summary"].get(
                        "word_caption") or {}).get("cache_hit"),
                    "encode": {k: (r["summary"].get("encode") or {}).get(k)
                               for k in ("mode", "chunks_total",
                                         "encoded_this_run",
                                         "skipped_valid")}}
                 for r in runs],
        "final": {"path": final, "seconds": finfo and finfo["duration"],
                  "bytes": os.path.getsize(final) if final else None},
        "caption_track_bytes": wc1.get("track_bytes"),
        "caption_cache": prog.inspect_caption_cache(cap_cache),
        "overlay_cache": prog.inspect_overlay_cache(ov_cache),
        "out_dir_bytes": dir_bytes(out),
        "memory_note": "ذروة مجموع VmRSS شجرة العمليات بعينة 0.4ث "
                       "(تقريبي، صفحات مشتركة قد تتكرر)",
    }
    # skipped lists may be long; keep counts in report
    for r in report["runs"]:
        for k in ("encoded_this_run", "skipped_valid"):
            v = r["encode"].get(k)
            if isinstance(v, list):
                r["encode"][k] = len(v)
    with open(os.path.join(LONG_DIR, "تقرير-خام-طويل.json"), "w",
              encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(report, ensure_ascii=False, indent=1, default=str))


def main():
    unit_tests()
    if "--long" in sys.argv:
        long_test()
    print(f"\nكاش كابشن وخام طويل: {passed} ناجح، {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
