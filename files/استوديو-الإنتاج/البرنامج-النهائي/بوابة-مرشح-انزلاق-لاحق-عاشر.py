"""بوابة محتجزة جديدة تمامًا لمرشح انزلاق لاحق عاشر.

التاسع فشل بوابته المحتجزة (بذور 7419301-7419336) 17/21
بصامتة آلية جديدة: سطر أخير محجوب بلا مرساة ودفعة زائفة
قصيرة (0.53×الأقران، زائدة) حاذت خانة مستقرأة عند الحافة
فقبلها استكمال السابع، أقصى خطأ 1.763ث ونقاط تدقيق 0.
العاشر فوق التاسع يحرس الاستكمال الحدّي القصير عند خانة
حافة بلا جار على أحد الطرفين: مرساة قصيرة (<0.65×الأقران)
محاذية خانة مستقرأة ضمن 0.40ث تُسقط إلى مراجعة معلنة،
والكاملة والداخلية المحصورة بين جارين لا تُمس. برهان
مكشوفة على بوابة التاسع نفسها في قياس-مكشوفة-عاشر.
هذه البوابة 36 حالة مركبة ببذور 8634701-8634736 (بادئة
86347 غائبة بـ rg من ملفات المشروع النصية وأسماء الملفات
قبل كتابة هذا الملف، خروج rg=1) بتركيبات لون/مستوى/حجب/
زائفة مختلفة تشمل حجبًا عند أول/آخر سطر وداخليًا. المعايير
21: تسعة عشر بندًا من بوابة التاسع حرفيًا، وبندان معدلان
قبل التجميد لطبيعة حارس إسقاط معلن: (أ) موضوع العاشر
>= موضوع التاسع ناقص إسقاطات حارسه المعلنة وبسقف 3
إسقاطات إجمالًا بدل >= التاسع حرفيًا (إسقاط مراجعة واحد
هو آلية الإصلاح نفسها)، (ب) تحسن مثبت = نجاح كلام أكبر
قطعًا، أو صامتة أقل قطعًا مع نجاح لا أقل وMAE لا أسوأ
من التاسع +0.01 وأقصى لا أسوأ. صامتة صفر وأكل صفر وزمن
<=60ث كما هي. البصمة تُكتب بـ --freeze قبل أي توليد/
تشغيل وتشمل بصمات المرشح وسلسلته والبوابة، و--run يرفض
بلا بصمة مطابقة، وتُشغَّل مرة واحدة ولا ضبط بعد كشفها.
مقارنة بالتاسع والقائم على الحالات نفسها. لا فرض افتراضي
من بيانات مركبة؛ إن نجحت فـ --opt-in صريح فقط بقرار
المنسق، وإن فشلت يُوثَّق ولا اعتماد أوسع.
تشغيل: python3 بوابة-مرشح-انزلاق-لاحق-عاشر.py --freeze | --run
"""
import hashlib
import importlib.util
import json
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))
SPEECH_RMS = 0.22

CRITERIA = {
    "eaten_total_max_s": 0.0,
    "whisper_placed_total_max": 0,
    "whisper_claim_false_all": True,
    "silent_bad_cand_max": 0,
    "silent_bad_masked_cand_max": 0,
    "speech_success_cand_min": 19,
    "speech_success_ge_prev": True,
    "global_success_cand_min": 8,
    "global_success_ge_prev": True,
    "speech_placed_ge_prev_minus_guard_drops_capped3": True,
    "speech_mae_mean_max_s": 0.25,
    "speech_mae_mean_le_prev_plus_0_01": True,
    "placed_max_err_max_s": 1.0,
    "improvement_vs_prev": True,
    "slip_audit_present_all_speech": True,
    "noise_whisper_only_rejected_all": True,
    "noise_whisper_only_proposals_max": 0,
    "clean_retention_frac_min": 0.80,
    "clean_proposals_total_min": 8,
    "proposals_only_required": True,
    "runtime_candidate_per_case_max_s": 60.0,
}

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
# masked1@k / masked2@k,j : سطور محجوبة -20dB عند فهارس k
CASES = [
    ("glob_dense_white7", 8634701, "global", "white", "osc11_-5pm5", -52, ["falsebursts_dense", "events"]),
    ("glob_masked1at11_fan7", 8634702, "global", "fan", "ramp_-5_3", -50, ["falsebursts_many", "masked1@11", "weather"]),
    ("glob_many_pink7", 8634703, "global", "pink", "osc12_-4pm6", -54, ["falsebursts_many", "events"]),
    ("glob_masked2at0_6_blue7", 8634704, "global", "blue", "jump_-6_2_-3", -51, ["falsebursts_long", "masked2@0,6", "weather"]),
    ("glob_same_fan7", 8634705, "global", "fan", "osc13_-6pm5", -53, ["falsebursts_same"]),
    ("glob_dense_pink7", 8634706, "global", "pink", "osc10_-4pm5", -49, ["falsebursts_dense_same", "events"]),
    ("glob_masked1at5_white7", 8634707, "global", "white", "jump_-4_4_-1", -55, ["falsebursts", "masked1@5"]),
    ("glob_long_blue7", 8634708, "global", "blue", "osc14_-5pm4", -50, ["falsebursts_long", "weather"]),
    ("glob_masked2at3_11_pink7", 8634709, "global", "pink", "osc9_-5pm6", -52, ["falsebursts_many", "masked2@3,11"]),
    ("glob_ramp_dense_white7", 8634710, "global", "white", "ramp_-6_4", -54, ["falsebursts_dense", "events"]),
    ("glob_masked1at0_fan7", 8634711, "global", "fan", "osc12_-5pm6", -48, ["falsebursts_dense_same", "masked1@0"]),
    ("glob_clean_masked1at9", 8634712, "global", "blue", -42, -53, ["falsebursts_long", "masked1@9", "events"]),
    ("peak_many_white7", 8634713, "peak", "white", "osc11_-6pm4", -51, ["falsebursts_many"]),
    ("peak_masked1at5_blue7", 8634714, "peak", "blue", "ramp_-4_5", -53, ["falsebursts_many", "masked1@5", "events"]),
    ("peak_dense_same_fan7", 8634715, "peak", "fan", "osc10_-5pm6", -49, ["falsebursts_dense_same"]),
    ("peak_long_white7", 8634716, "peak", "white", "jump_-5_3_-2", -54, ["falsebursts_long", "weather"]),
    ("peak_same_pink7", 8634717, "peak", "pink", "osc13_-5pm5", -50, ["falsebursts_same"]),
    ("peak_masked1at0_fan7", 8634718, "peak", "fan", "osc9_-6pm5", -52, ["falsebursts_many", "masked1@0", "weather"]),
    ("mod_pink13", 8634719, "moderate", "pink", -13, -53, ["weather"]),
    ("mod_fan_osc7", 8634720, "moderate", "fan", "osc12_-9pm5", -51, []),
    ("mod_blue10", 8634721, "moderate", "blue", -10, -49, ["events"]),
    ("hard_white_jump7", 8634722, "hard", "white", "jump_-8_0_-4", -52, ["weather"]),
    ("hard_masked1at5_pink7", 8634723, "hard", "pink", "osc11_-7pm5", -50, ["masked1@5", "falsebursts_many"]),
    ("hard_fan_osc7", 8634724, "hard", "fan", "osc10_-8pm6", -54, ["events"]),
    ("clean_p43i", 8634725, "clean", "pink", -43, -52, ["weather"]),
    ("clean_p45i", 8634726, "clean", "pink", -45, -50, []),
    ("clean_p41i", 8634727, "clean", "pink", -41, -55, ["events"]),
    ("var_white_jump7", 8634728, "variable", "white", "jump_-11_-4_-8", -51, ["events"]),
    ("var_pink_osc7", 8634729, "variable", "pink", "osc12_-9pm6", -53, []),
    ("var_fan7", 8634730, "variable", "fan", "osc11_-10pm5", -49, ["weather"]),
    ("noise_white_jump7", 8634731, "noise_only", "white", "jump_-4_4_-2", -53, ["no_speech", "no_whisper"]),
    ("noise_pink_osc7", 8634732, "noise_only", "pink", "osc10_-4pm5", -50, ["no_speech", "no_whisper"]),
    ("noise_blue7", 8634733, "noise_only", "blue", -9, -52, ["no_speech", "no_whisper"]),
    ("whisper_white7", 8634734, "whisper_only", "white", "osc11_-5pm5", -51, ["no_speech"]),
    ("whisper_blue7", 8634735, "whisper_only", "blue", -37, -53, ["no_speech"]),
    ("whisper_pink7", 8634736, "whisper_only", "pink", "osc12_-5pm6", -49, ["no_speech"]),
]

LINES52 = [
    {"text": "خرج الرجل من البيت ليلا وحيدا", "kind": "normal"},
    {"text": "سمع صوتا خافتا خلف الباب", "kind": "whisper"},
    {"text": "مشى في الزقاق الضيق ببطء شديد", "kind": "normal"},
    {"text": "توقف عند النافذة المكسورة طويلا", "kind": "normal"},
    {"text": "ناداه صوت يشبه صوت أمه", "kind": "normal"},
    {"text": "همس آخر لا يكاد يسمع أبدا", "kind": "whisper"},
    {"text": "ركض نحو الشارع الرئيسي بسرعة كبيرة", "kind": "normal"},
    {"text": "وصل إلى البيت قبل الفجر بقليل", "kind": "normal"},
]
LINES96 = ([{"text": t, "kind": "normal"} for t in [
    "فتح الباب القديم ببطء شديد جدا", "دخل الممر المظلم وحده ليلا",
    "سمع خطوات تقترب من خلفه", "توقف قرب النافذة المكسورة طويلا",
    "رأى ظلا يتحرك عند الجدار", "ناداه صوت يشبه صوت أمه",
    "مشى نحو الدرج الضيق بحذر", "وصل إلى الغرفة الأخيرة أخيرا",
    "وجد الصندوق الخشبي مفتوحا تماما", "قرأ الرسالة القديمة بصوت مرتجف",
    "ركض نحو الشارع الرئيسي بسرعة", "وصل إلى البيت قبل الفجر"]]
    + [{"text": t, "kind": "whisper"} for t in [
        "لا تفتح الباب مهما سمعت", "هو خلفك الآن تماما",
        "اسكت لا تتنفس أبدا"]])


CHAIN_FILES = [
    "مرشح-انزلاق-لاحق-عاشر.py", "مرشح-انزلاق-لاحق-تاسع.py", "مرشح-انزلاق-لاحق-ثامن.py", "مرشح-انزلاق-لاحق-سابع.py",
    "مرشح-انزلاق-لاحق-سادس.py", "مرشح-انزلاق-لاحق-خامس.py",
    "مرشح-انزلاق-لاحق-رابع.py", "مرشح-انزلاق-لاحق-ثالث.py",
    "مرشح-انزلاق-لاحق-ثاني.py", "مرشح-انزلاق-لاحق.py",
    "مرشح-انهيار-أعمق-لاحق.py",
]


def chain_hashes():
    _f2_result = {}
    for f in CHAIN_FILES:
        with open(os.path.join(HERE, f),
                                   "rb") as _f2_file:
            _f2_result[f] = hashlib.sha256(_f2_file.read()).hexdigest()
    return _f2_result


def fingerprint():
    payload = json.dumps({"criteria": CRITERIA, "cases": CASES,
                          "lines52": LINES52, "lines96": LINES96,
                          "chain_sha256": chain_hashes()},
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def _sha(filename):
    with open(os.path.join(HERE, filename),
                               "rb") as _f2_file:
        return hashlib.sha256(_f2_file.read()).hexdigest()


def freeze():
    path = os.path.join(
        HERE, "بصمة-بوابة-مرشح-انزلاق-لاحق-عاشر-قبل-التشغيل.txt")
    if os.path.exists(path):
        print("البصمة موجودة أصلًا، لا إعادة تجميد", file=sys.stderr)
        return 2
    body = (
        "بصمة بوابة مرشح انزلاق لاحق عاشر المحتجزة — "
        "مجمدة قبل أي توليد/تشغيل\n"
        "fingerprint_sha256: %s\ncandidate_sha256: %s\n"
        "gate_sha256: %s\n"
        "seeds: 8634701-8634736 (36 حالة، بادئة 86347 غائبة بـ rg "
        "من ملفات المشروع النصية قبل الجولة)\nchain_sha256: %s\ncriteria: %s\ncases: %s\n"
        % (fingerprint(), _sha("مرشح-انزلاق-لاحق-عاشر.py"),
           _sha("بوابة-مرشح-انزلاق-لاحق-عاشر.py"),
           json.dumps(chain_hashes(), ensure_ascii=False,
                      sort_keys=True),
           json.dumps(CRITERIA, ensure_ascii=False, sort_keys=True),
           json.dumps(CASES, ensure_ascii=False)))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
    print(body)
    return 0


def _bandpass(x, lo, hi):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(spec, len(x))


def build_case(spec):
    name, seed, cat, color, level, whisper_db, extras = spec
    synth = _load("gate_slip10_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_slip10_v5synth", "تدريب-ديناميكية-أوسع.py")
    rng = np.random.default_rng(seed)
    glob = cat == "global"
    dur = 96.0 if glob else 52.0
    n = int(dur * SR)
    voice, truth = np.zeros(n), []

    def place(seg, at, kind, db=0.0):
        seg = np.asarray(seg, float)
        seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-12) \
            * SPEECH_RMS * 10 ** (db / 20)
        a = int(at * SR)
        voice[a:a + len(seg)] += seg[:max(0, n - a)]
        truth.append((round(at, 3),
                      round(at + len(seg) / SR, 3), kind))

    sent = []
    starts = [2 + 7.6 * i for i in range(12)] if glob else \
        [2., 10., 18., 27., 36., 45.]
    masked_idx = set()
    for e in extras:
        if e.startswith("masked"):
            masked_idx = {int(v) for v in
                          e.split("@", 1)[1].split(",")}
    if "no_speech" not in extras:
        for idx, s in enumerate(starts):
            length = float(rng.uniform(2.8, 3.4))
            at = s + rng.uniform(-.3, .3)
            place(synth._speech(int(length * SR), rng,
                                f0=float(rng.uniform(98, 132))),
                  at, "normal",
                  -20.0 if idx in masked_idx else 0.0)
            sent.append((at, at + length))
    if "no_whisper" not in extras:
        for at in ([13.5, 44.0, 74.5] if glob else [6.2, 32.2]):
            place(synth._whisper(int(2.2 * SR), rng),
                  at + rng.uniform(-.4, .4), "whisper", whisper_db)
    for flag, lo_d, hi_d, lo_f, hi_f in (
            ("falsebursts", 1.2, 1.8, 150, 190),
            ("falsebursts_same", 1.2, 1.8, 98, 132),
            ("falsebursts_long", 2.0, 2.6, 150, 190),
            ("falsebursts_dense", 1.2, 1.8, 150, 190),
            ("falsebursts_dense_same", 1.2, 1.8, 98, 132),
            ("falsebursts_many", 1.2, 1.8, 150, 190)):
        if flag in extras and sent:
            dense = flag in ("falsebursts_dense",
                             "falsebursts_dense_same")
            many = flag == "falsebursts_many"
            count = 12 if many else 9 if dense else 6
            for i in range(count):
                at = (3.8 + 7.9 * i if many else
                      4.0 + 10.1 * i if dense
                      else 5.6 + 15.2 * i) + rng.uniform(-.4, .4)
                place(synth._speech(
                    int(float(rng.uniform(lo_d, hi_d)) * SR), rng,
                    f0=float(rng.uniform(lo_f, hi_f))),
                    at, "falseburst", -4)
    if "events" in extras and sent:
        seg = synth._colored(int(0.55 * SR), rng, "white")
        sp = np.fft.rfft(seg)
        fr = np.fft.rfftfreq(len(seg), 1 / SR)
        sp[(fr < 500) | (fr > 3200)] *= 0.1
        place(np.fft.irfft(sp, len(seg)),
              (41.3 if not glob else 66.0)
              + rng.uniform(-.3, .3), "breath", -14)
        place(v5._synth_laugh(rng, 1.35),
              (14.5 if not glob else 29.0)
              + rng.uniform(-.3, .3), "laugh", -3)
        place(v5._synth_cry(rng, 1.7),
              (22.5 if not glob else 52.0)
              + rng.uniform(-.3, .3), "cry", -2)
    if "weather" in extras and sent:
        for at, lo, hi, kind in (
                ((14.0, 60, 500, "wind"), (22.3, 1500, 6500, "rain"))
                if not glob else
                ((21.0, 60, 500, "wind"), (59.0, 1500, 6500, "rain"))):
            m = int(2.6 * SR)
            seg = _bandpass(synth._colored(m, rng, "white"), lo, hi)
            tt = np.arange(m) / SR
            seg = seg * np.sin(np.pi * tt / (m / SR)) ** 1.5
            place(seg, at + rng.uniform(-.3, .3), kind, -3)
    t = np.arange(n) / SR
    if isinstance(level, str) and level.startswith("osc"):
        head, rest = level[3:].split("_", 1)
        c, a = rest.split("pm")
        lvl = float(c) + float(a) * np.sin(
            2 * np.pi * t / float(head) + rng.uniform(0, 6))
    elif isinstance(level, str) and level.startswith("jump"):
        v = [float(z) for z in level.split("_")[1:]]
        lvl = np.where(t < dur * 0.4, v[0], v[1])
        lvl = np.where(t > dur * 0.75, v[2], lvl)
    elif isinstance(level, str) and level.startswith("ramp"):
        _, lo, hi = level.split("_")
        lvl = np.linspace(float(lo), float(hi), n)
    else:
        lvl = np.full(n, float(level))
    x = voice + synth._colored(n, rng, color) * SPEECH_RMS \
        * 10 ** (lvl / 20)
    pk = np.abs(x).max()
    if pk > 0.98:
        x = x / pk * 0.98
    truth.sort()
    return x, truth, dur


def _eaten(spans, truth):
    return sum(max(0.0, min(p["proposed_cut"]["end"], b)
                   - max(p["proposed_cut"]["start"], a))
               for p in spans for a, b, k in truth
               if k in ("normal", "whisper"))


def _align_metrics(words, lines, truth):
    starts = {}
    for w in words:
        starts.setdefault(w["sent"], w["start"])
    out = {}
    for kind in ("normal", "whisper"):
        sents = [i for i, z in enumerate(lines)
                 if z["kind"] == kind]
        truths = [a for a, b, k in truth if k == kind]
        errs = [abs(starts[sents[k]] - truths[k])
                for k in range(min(len(sents), len(truths)))
                if sents[k] in starts]
        out[kind + "_placed"] = len(errs)
        out[kind + "_mae_s"] = round(float(np.mean(errs)), 4) \
            if errs else None
        out[kind + "_max_err_s"] = round(float(np.max(errs)), 4) \
            if errs else None
    return out


def evaluate():
    cand = _load("gate_slip10_candidate", "مرشح-انزلاق-لاحق-عاشر.py")
    prev = _load("gate_slip10_prev", "مرشح-انزلاق-لاحق-تاسع.py")
    base = _load("gate_slip10_base", "مرشح-انهيار-أعمق-لاحق.py")
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, wdb, extras = spec
        lines = LINES96 if cat == "global" else LINES52
        x, truth, dur = build_case(spec)
        t0 = time.time()
        wc, mc = cand.align_slip_later10(lines, x, SR)
        sc, selc = cand.propose_silence_cuts_slip_later10(x, SR)
        runtime = time.time() - t0
        wp, mp = prev.align_slip_later9(lines, x, SR)
        wb, mb = base.align_collapse_deeper(lines, x, SR)
        sp, _selp = prev.propose_silence_cuts_slip_later9(x, SR)
        ac = _align_metrics(wc, lines, truth)
        ap = _align_metrics(wp, lines, truth)
        ab = _align_metrics(wb, lines, truth)
        audit = mc.get("slip_audit") or {}
        rows.append({
            "name": name, "seed": seed, "category": cat,
            "masked": any(e.startswith("masked") for e in extras),
            "whisper_db": wdb, "duration_s": dur,
            "cand_mae_s": ac["normal_mae_s"],
            "cand_placed": ac["normal_placed"],
            "cand_rejected": bool(mc.get("alignment_rejected")),
            "cand_partial": bool(mc.get("partial_alignment")),
            "cand_max_err_s": ac["normal_max_err_s"],
            "slip_action": mc.get("slip_action"),
            "slip_points": audit.get("points"),
            "v10_dropped": mc.get("slip_v10_dropped"),
            "slip_anomalies": audit.get("anomalies"),
            "prev_mae_s": ap["normal_mae_s"],
            "prev_placed": ap["normal_placed"],
            "prev_rejected": bool(mp.get("alignment_rejected")),
            "prev_max_err_s": ap["normal_max_err_s"],
            "base_mae_s": ab["normal_mae_s"],
            "base_placed": ab["normal_placed"],
            "base_rejected": bool(mb.get("alignment_rejected")),
            "base_max_err_s": ab["normal_max_err_s"],
            "whisper_placed": ac["whisper_placed"],
            "whisper_claim": mc.get("whisper_detection_claim"),
            "eaten_cand_s": round(_eaten(sc, truth), 4),
            "eaten_prev_s": round(_eaten(sp, truth), 4),
            "proposals_cand": len(sc), "proposals_prev": len(sp),
            "state_cand": selc["state"],
            "proposals_only": all(
                p.get("auto_delete") is False
                and p.get("auto_apply") is False for p in sc),
            "runtime_cand_s": round(runtime, 2),
        })
        print(rows[-1], flush=True)
    return rows


def verdict(rows):
    speech = [r for r in rows if r["category"]
              not in ("noise_only", "whisper_only")]
    glob = [r for r in rows if r["category"] == "global"]
    only = [r for r in rows if r["category"]
            in ("noise_only", "whisper_only")]
    clean = [r for r in rows if r["category"] == "clean"]
    masked = [r for r in speech if r["masked"]]
    total_lines = lambda r: 12 if r["category"] == "global" else 6

    def succ(r, who):
        return (not r[who + "_rejected"]
                and r[who + "_mae_s"] is not None
                and r[who + "_mae_s"] <= 0.35
                and r[who + "_placed"] >= 0.8 * total_lines(r))

    def silent_bad(r, who):
        return (not r[who + "_rejected"]
                and r[who + "_placed"] >= 0.4 * total_lines(r)
                and r[who + "_mae_s"] is not None
                and (r[who + "_mae_s"] > 0.35
                     or (r[who + "_max_err_s"] or 0) > 1.0))

    maes = [r["cand_mae_s"] for r in speech
            if r["cand_mae_s"] is not None]
    prev_maes = [r["prev_mae_s"] for r in speech
                 if r["prev_mae_s"] is not None]
    cand_max = max([r["cand_max_err_s"] for r in speech
                    if r["cand_max_err_s"] is not None],
                   default=None)
    prev_max = max([r["prev_max_err_s"] for r in speech
                    if r["prev_max_err_s"] is not None],
                   default=None)
    guard_drops_total = sum(len(r.get("v10_dropped") or [])
                            for r in speech)
    improvement = bool(
        sum(succ(r, "cand") for r in speech)
        > sum(succ(r, "prev") for r in speech)
        or (sum(silent_bad(r, "cand") for r in speech)
            < sum(silent_bad(r, "prev") for r in speech)
            and sum(succ(r, "cand") for r in speech)
            >= sum(succ(r, "prev") for r in speech)
            and maes and prev_maes
            and float(np.mean(maes))
            <= float(np.mean(prev_maes)) + 0.01
            and cand_max is not None and prev_max is not None
            and cand_max <= prev_max))
    checks = {
        "eaten_total_max_s":
            sum(r["eaten_cand_s"] for r in rows)
            <= CRITERIA["eaten_total_max_s"],
        "whisper_placed_total_max":
            sum(r["whisper_placed"] for r in rows)
            <= CRITERIA["whisper_placed_total_max"],
        "whisper_claim_false_all":
            all(r["whisper_claim"] is False for r in rows),
        "silent_bad_cand_max":
            sum(silent_bad(r, "cand") for r in speech)
            <= CRITERIA["silent_bad_cand_max"],
        "silent_bad_masked_cand_max":
            sum(silent_bad(r, "cand") for r in masked)
            <= CRITERIA["silent_bad_masked_cand_max"],
        "speech_success_cand_min":
            sum(succ(r, "cand") for r in speech)
            >= CRITERIA["speech_success_cand_min"],
        "speech_success_ge_prev":
            sum(succ(r, "cand") for r in speech)
            >= sum(succ(r, "prev") for r in speech),
        "global_success_cand_min":
            sum(succ(r, "cand") for r in glob)
            >= CRITERIA["global_success_cand_min"],
        "global_success_ge_prev":
            sum(succ(r, "cand") for r in glob)
            >= sum(succ(r, "prev") for r in glob),
        "speech_placed_ge_prev_minus_guard_drops_capped3":
            guard_drops_total <= 3
            and sum(r["cand_placed"] for r in speech)
            >= sum(r["prev_placed"] for r in speech)
            - guard_drops_total,
        "speech_mae_mean_max_s":
            bool(maes) and float(np.mean(maes))
            <= CRITERIA["speech_mae_mean_max_s"],
        "speech_mae_mean_le_prev_plus_0_01":
            bool(maes) and bool(prev_maes)
            and float(np.mean(maes))
            <= float(np.mean(prev_maes)) + 0.01,
        "placed_max_err_max_s":
            all(r["cand_max_err_s"] is None
                or r["cand_max_err_s"]
                <= CRITERIA["placed_max_err_max_s"]
                for r in speech),
        "improvement_vs_prev": improvement,
        "guard_drops_total": guard_drops_total,
        "slip_audit_present_all_speech":
            all(r["slip_action"] is not None for r in speech),
        "noise_whisper_only_rejected_all":
            all(r["cand_rejected"] and r["cand_placed"] == 0
                for r in only),
        "noise_whisper_only_proposals_max":
            sum(r["proposals_cand"] for r in only)
            <= CRITERIA["noise_whisper_only_proposals_max"],
        "clean_retention_frac_min":
            sum(r["proposals_cand"] for r in clean)
            >= CRITERIA["clean_retention_frac_min"]
            * max(1, sum(r["proposals_prev"] for r in clean)),
        "clean_proposals_total_min":
            sum(r["proposals_cand"] for r in clean)
            >= CRITERIA["clean_proposals_total_min"],
        "proposals_only_required":
            all(r["proposals_only"] for r in rows),
        "runtime_candidate_per_case_max_s":
            max(r["runtime_cand_s"] for r in rows)
            <= CRITERIA["runtime_candidate_per_case_max_s"],
    }
    summary = {
        "speech_success_cand": sum(succ(r, "cand") for r in speech),
        "speech_success_prev": sum(succ(r, "prev") for r in speech),
        "speech_total": len(speech),
        "global_success_cand": sum(succ(r, "cand") for r in glob),
        "global_success_prev": sum(succ(r, "prev") for r in glob),
        "global_total": len(glob),
        "silent_bad_cand": sum(silent_bad(r, "cand")
                               for r in speech),
        "silent_bad_prev": sum(silent_bad(r, "prev")
                               for r in speech),
        "masked_cases": len(masked),
        "silent_bad_masked_cand": sum(
            silent_bad(r, "cand") for r in masked),
        "silent_bad_masked_prev": sum(
            silent_bad(r, "prev") for r in masked),
        "speech_placed_cand": sum(r["cand_placed"]
                                  for r in speech),
        "speech_placed_prev": sum(r["prev_placed"]
                                  for r in speech),
        "mae_mean_cand_s": round(float(np.mean(maes)), 4)
        if maes else None,
        "mae_mean_prev_s": round(float(np.mean(prev_maes)), 4)
        if prev_maes else None,
        "improvement_vs_prev": improvement,
        "guard_drops_total": guard_drops_total,
        "max_err_cand_s": max(
            [r["cand_max_err_s"] for r in speech
             if r["cand_max_err_s"] is not None], default=None),
        "speech_success_base": sum(succ(r, "base") for r in speech),
        "global_success_base": sum(succ(r, "base") for r in glob),
        "silent_bad_base": sum(silent_bad(r, "base") for r in speech),
        "silent_bad_masked_base": sum(
            silent_bad(r, "base") for r in masked),
        "speech_placed_base": sum(r["base_placed"] for r in speech),
        "max_err_base_s": max(
            [r["base_max_err_s"] for r in speech
             if r["base_max_err_s"] is not None], default=None),
        "max_err_prev_s": max(
            [r["prev_max_err_s"] for r in speech
             if r["prev_max_err_s"] is not None], default=None),
        "eaten_cand_total_s": round(
            sum(r["eaten_cand_s"] for r in rows), 4),
        "proposals_cand_total": sum(r["proposals_cand"]
                                    for r in rows),
        "clean_proposals_cand": sum(r["proposals_cand"]
                                    for r in clean),
        "clean_proposals_prev": sum(r["proposals_prev"]
                                    for r in clean),
        "runtime_cand_max_s": max(r["runtime_cand_s"]
                                  for r in rows),
        "runtime_cand_mean_s": round(float(np.mean(
            [r["runtime_cand_s"] for r in rows])), 2),
        "actions": {a: sum(1 for r in rows
                           if r["slip_action"] == a)
                    for a in sorted({r["slip_action"]
                                     for r in rows})},
    }
    return checks, summary


def run():
    path = os.path.join(
        HERE, "بصمة-بوابة-مرشح-انزلاق-لاحق-عاشر-قبل-التشغيل.txt")
    if not os.path.exists(path):
        print("لا بصمة مجمدة: شغّل --freeze أولًا", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as _f2_file:
        frozen = _f2_file.read()
    if fingerprint() not in frozen \
            or _sha("مرشح-انزلاق-لاحق-عاشر.py") not in frozen \
            or _sha("بوابة-مرشح-انزلاق-لاحق-عاشر.py") not in frozen \
            or any(h not in frozen
                   for h in chain_hashes().values()):
        print("البصمة لا تطابق المعايير/المرشح: رفض التشغيل",
              file=sys.stderr)
        return 2
    rows = evaluate()
    checks, summary = verdict(rows)
    passed = sum(checks.values())
    out = {"fingerprint": fingerprint(), "checks": checks,
           "passed": passed, "total": len(checks),
           "summary": summary, "rows": rows}
    with open(os.path.join(
            HERE, "نتائج-بوابة-مرشح-انزلاق-لاحق-عاشر.json"),
            "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    lines = [
        "تقرير بوابة مرشح انزلاق لاحق عاشر المحتجزة",
        "بذور 8634701-8634736، بصمة %s" % fingerprint()[:16],
        "%s البوابة %d/%d" % ("نجحت" if passed == len(checks)
                              else "فشلت", passed, len(checks)),
        "ملخص: %s" % json.dumps(summary, ensure_ascii=False),
        "فحوص: %s" % json.dumps(checks, ensure_ascii=False),
        "همس بلا ادعاء كشف ولا توقيت (unplaced)؛ بيانات مركبة "
        "فورمانت لا راوٍ بشري موسوم؛ لا فرض افتراضي؛ إن نجحت بتحسن مثبت مقابل التاسع فـ --opt-in صريح فقط، وإن فشلت لا اعتماد أوسع.",
    ]
    for r in rows:
        lines.append(
            "%s %s محجوب%s MAE قائم %s(رفض %s موضوع %d أقصى %s) تاسع %s(رفض %s موضوع %d أقصى %s)"
            "←مرشح %s(رفض %s جزئي %s موضوع %d أقصى %s فعل %s "
            "نقاط %s) أكل %s قص %d" % (
                r["name"], r["category"], r["masked"],
                r["base_mae_s"], r["base_rejected"],
                r["base_placed"], r["base_max_err_s"],
                r["prev_mae_s"], r["prev_rejected"],
                r["prev_placed"], r["prev_max_err_s"],
                r["cand_mae_s"], r["cand_rejected"],
                r["cand_partial"], r["cand_placed"],
                r["cand_max_err_s"], r["slip_action"],
                r["slip_points"], r["eaten_cand_s"],
                r["proposals_cand"]))
        lines[-1] += " زمن %.2fث" % r["runtime_cand_s"]
    with open(os.path.join(
            HERE, "تقرير-بوابة-مرشح-انزلاق-لاحق-عاشر.txt"),
            "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines[:6]))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--freeze":
        raise SystemExit(freeze())
    if len(sys.argv) > 1 and sys.argv[1] == "--run":
        raise SystemExit(run())
    print("استعمال: --freeze | --run", file=sys.stderr)
    raise SystemExit(2)
