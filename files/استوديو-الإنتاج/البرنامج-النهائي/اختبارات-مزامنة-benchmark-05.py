#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Benchmark مزامنة 05 موسوم مولّد حتميًا — أعلى إغلاق بلا خام حقيقي.

يقيس دقة إزاحة «مزامنة-كاميرات-05.py» فعليًا ضد حقيقة موسومة معروفة
قبل التشغيل، عبر: إزاحات موجبة/سالبة (منها كسرية العينة وصفر وكبيرة
بتداخل جزئي)، ضجيج مستقل في الكاميرتين بمستويات SNR معلنة، اختلاف
مستوى (كسب منخفض جدًا / عالٍ مع قصّ)، صدى، اختلاف معدل عينات،
وانحراف ساعة drift بسيط إلى شديد.

عتبات معلنة قبل التشغيل (ثوابت أدناه وتُطبع قبل أول حالة):
  * دقة الإزاحة: PASS إذا |الخطأ| <= PASS_ERR_MS (ربع فريم عند 25fps).
  * Drift: PASS فقط إذا |خطأ البداية| <= PASS_ERR_MS و|باقي النهاية|
    <= DRIFT_END_PASS_MS (نصف فريم) والوضع التلقائي مسموح؛ غير ذلك
    FAIL في الجدول = حدّ موثّق برقم، ويجب أن يكون محجوبًا بأمان
    (لا وضع تلقائي) لا مطبقًا صامتًا. الوحدة إزاحة عالمية واحدة
    GCC-PHAT بلا تقدير/تعويض drift — هذا هو الحد المقاس هنا.
  * كل خطة وضع اقتراح فقط: applied=False واعتماد بشري صريح دائمًا،
    ولا فرض افتراضي؛ التجاوز اليدوي المعلن هو مسار المحجوب.

بذور ثابتة معلنة: BASE_SEED للإشارة الأساسية، وبذرة ضجيج لكل حالة
في جدول الحالات. إعادة التشغيل تعطي الأرقام نفسها (يُتحقق منه).

حد صادق: إشارة مولّدة موسومة، لا خام كاميرتين حقيقيتين. لا يثبت
أداءً على خام حقيقي (ميكروفونات/غرفة/كو덱)؛ القبول الحقيقي ما زال
يحتاج خامًا موسومًا ومراجعة بشرية.
"""
import importlib.util
import os
import struct
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- عتبات وبذور معلنة قبل التشغيل ----
PASS_ERR_MS = 10.0          # ربع فريم عند 25fps (الفريم 40ms)
DRIFT_END_PASS_MS = 20.0    # نصف فريم عند 25fps لباقي نهاية drift
FPS = 25.0
BASE_SEED = 20261221
SR = 16000                  # معدل توليد الإشارة الأساسية
REF_START_S = 20.0          # بداية المرجع داخل الخط الأساسي الموسوم


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sync05 = load("sync05_bench", "مزامنة-كاميرات-05.py")

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def make_base():
    """خط أساسي 60ث حتمي: ضجيج مُنعّم بمغلف نبضات عشوائية البذرة."""
    rng = np.random.default_rng(BASE_SEED)
    n = 60 * SR
    base = rng.normal(0, 1, n)
    base = np.convolve(base, np.ones(6) / 6, mode="same")
    block = SR * 18 // 100
    blocks = rng.choice([0.05, 0.3, 1.0, 1.0, 0.6], size=n // block + 2)
    env = np.repeat(blocks, block)[:n]
    env = np.convolve(env, np.ones(SR // 50) / (SR // 50), mode="same")
    base = base * env
    return base / np.max(np.abs(base)) * 0.7


BASE = make_base()
_IDX = np.arange(len(BASE))


def segment(start_s, dur_s, gain=1.0, snr_db=None, seed=1, drift_ppm=0.0):
    """مقطع من الخط الموسوم؛ drift>0 = ساعة الأخرى أسرع فتكبر الإزاحة."""
    n = int(round(dur_s * SR))
    idx = start_s * SR + np.arange(n) * (1.0 + drift_ppm * 1e-6)
    sig = np.interp(idx, _IDX, BASE) * gain
    if snr_db is not None:
        rms = float(np.sqrt(np.mean(sig ** 2)))
        sig = sig + np.random.default_rng(seed).normal(
            0, rms * 10 ** (-snr_db / 20.0), n)
    return sig


def write_wav(path, sig, sr=SR):
    if sr != SR:  # إعادة عيّنة خطية لمحاكاة كاميرا بمعدل مختلف
        n = int(round(len(sig) * sr / SR))
        sig = np.interp(np.arange(n) * SR / sr, np.arange(len(sig)), sig)
    pcm = np.clip(sig, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(struct.pack("<%dh" % len(pcm),
                                  *(pcm * 30000).astype(np.int16)))


# جدول الحالات: الحقيقة الموسومة وبذور الضجيج معلنة هنا قبل التشغيل.
# kind=accuracy: يجب |خطأ|<=PASS_ERR_MS. kind=drift: قياس حدّ (انظر الرأس).
# allowed: الوضع التلقائي المتوقع (False = محجوب بأمان رغم دقة الإزاحة).
CASES = [
    dict(name="pos_clean_frac", kind="accuracy", off=1.3604, dur=8, allowed=True),
    dict(name="neg_clean_frac", kind="accuracy", off=-0.7197, dur=8, allowed=True),
    dict(name="pos_small_37ms", kind="accuracy", off=0.037, dur=8, allowed=True),
    dict(name="neg_small_13ms", kind="accuracy", off=-0.013, dur=8, allowed=True),
    dict(name="zero", kind="accuracy", off=0.0, dur=8, allowed=True),
    dict(name="pos_large_partial", kind="accuracy", off=3.5, dur=8, allowed=True),
    dict(name="neg_large_partial", kind="accuracy", off=-2.84, dur=8, allowed=True),
    dict(name="noise_snr+10db", kind="accuracy", off=0.8403, dur=8, allowed=True,
         ref=dict(snr_db=10, seed=11), oth=dict(snr_db=10, seed=12)),
    dict(name="noise_snr0db", kind="accuracy", off=-0.56, dur=8, allowed=True,
         ref=dict(snr_db=0, seed=13), oth=dict(snr_db=0, seed=14)),
    dict(name="noise_snr-5db", kind="accuracy", off=0.92, dur=8, allowed=True,
         ref=dict(snr_db=-5, seed=15), oth=dict(snr_db=-5, seed=16)),
    dict(name="noise_snr-10db_blocked", kind="accuracy", off=0.92, dur=8,
         allowed=False, ref=dict(snr_db=-10, seed=23),
         oth=dict(snr_db=-10, seed=24)),
    dict(name="gain_low_-26db", kind="accuracy", off=1.1196, dur=8, allowed=True,
         oth=dict(gain=0.05, snr_db=20, seed=17)),
    dict(name="gain_high_clip", kind="accuracy", off=-1.04, dur=8, allowed=True,
         ref=dict(gain=0.2), oth=dict(gain=2.5)),
    dict(name="echo_80ms_half", kind="accuracy", off=0.73, dur=8, allowed=True,
         transform="echo"),
    dict(name="sr_48k_vs_441k", kind="accuracy", off=0.73, dur=8, allowed=True,
         ref_sr=48000, oth_sr=44100),
    dict(name="short_overlap_noise0db", kind="accuracy", off=2.8, dur=4,
         allowed=True, ref=dict(snr_db=0, seed=21), oth=dict(snr_db=0, seed=22)),
    dict(name="lowpass_other_blocked", kind="accuracy", off=0.73, dur=8,
         allowed=False, transform="lowpass"),
    dict(name="polarity_inv_blocked", kind="accuracy", off=0.73, dur=8,
         allowed=False, transform="polarity"),
    dict(name="drift_+20ppm_20s", kind="drift", off=0.64, dur=20,
         oth=dict(drift_ppm=20)),
    dict(name="drift_+50ppm_20s", kind="drift", off=0.64, dur=20,
         oth=dict(drift_ppm=50)),
    dict(name="drift_+200ppm_20s", kind="drift", off=0.64, dur=20,
         oth=dict(drift_ppm=200)),
    dict(name="drift_+1000ppm_20s", kind="drift", off=0.64, dur=20,
         oth=dict(drift_ppm=1000)),
    dict(name="drift_-1000ppm_20s", kind="drift", off=-0.64, dur=20,
         oth=dict(drift_ppm=-1000)),
    dict(name="drift_+5000ppm_20s", kind="drift", off=0.64, dur=20,
         oth=dict(drift_ppm=5000)),
]


def run_case(td, case):
    ref_sig = segment(REF_START_S, case["dur"], **case.get("ref", {}))
    oth_sig = segment(REF_START_S + case["off"], case["dur"],
                      **case.get("oth", {}))
    tr = case.get("transform")
    if tr == "echo":
        d = int(0.08 * SR)
        oth_sig = oth_sig.copy()
        oth_sig[d:] += 0.5 * oth_sig[:-d]
    elif tr == "lowpass":
        oth_sig = np.convolve(oth_sig, np.ones(32) / 32, mode="same") * 4
    elif tr == "polarity":
        oth_sig = -oth_sig
    ref_p = os.path.join(td, case["name"] + "_ref.wav")
    oth_p = os.path.join(td, case["name"] + "_oth.wav")
    write_wav(ref_p, ref_sig, case.get("ref_sr", SR))
    write_wav(oth_p, oth_sig, case.get("oth_sr", SR))
    rep = sync05.sync_cameras(ref_p, [oth_p], fps=FPS)
    r = rep["نتائج"][0]
    meas_ms = r["إزاحة_ثانية"] * 1000.0
    true_ms = case["off"] * 1000.0
    drift_ppm = case.get("oth", {}).get("drift_ppm", 0)
    true_end_ms = true_ms + drift_ppm * 1e-6 * case["dur"] * 1000.0
    row = dict(case=case, rep=rep, r=r, ref_p=ref_p, oth_p=oth_p,
               true_ms=true_ms, meas_ms=meas_ms,
               err_ms=meas_ms - true_ms,
               end_resid_ms=meas_ms - true_end_ms,
               allowed=bool(r["وضع_تلقائي_مسموح"]))
    if case["kind"] == "accuracy":
        row["bench_pass"] = abs(row["err_ms"]) <= PASS_ERR_MS
    else:
        row["bench_pass"] = (abs(row["err_ms"]) <= PASS_ERR_MS
                             and abs(row["end_resid_ms"]) <= DRIFT_END_PASS_MS
                             and row["allowed"])
    return row


def main():
    print(f"Benchmark مزامنة 05 — بذرة أساسية {BASE_SEED}، fps={FPS:g}")
    print(f"عتبة معلنة قبل التشغيل: دقة PASS إذا |خطأ| <= {PASS_ERR_MS:g}ms؛ "
          f"drift PASS إذا |خطأ بداية| <= {PASS_ERR_MS:g}ms و"
          f"|باقي نهاية| <= {DRIFT_END_PASS_MS:g}ms ووضع تلقائي مسموح")
    print("كل خطة: applied=False + اعتماد بشري صريح؛ FAIL في drift = "
          "حد موثق يجب أن يكون محجوبًا لا مطبقًا")
    print(f"{'case':26s} {'true_ms':>9s} {'meas_ms':>9s} {'err_ms':>8s} "
          f"{'end_resid':>9s} {'conf':>6s} {'verdict':8s} {'auto':5s} bench")
    rows = []
    with tempfile.TemporaryDirectory() as td:
        for case in CASES:
            row = run_case(td, case)
            rows.append(row)
            r = row["r"]
            print(f"{case['name']:26s} {row['true_ms']:9.2f} "
                  f"{row['meas_ms']:9.2f} {row['err_ms']:+8.3f} "
                  f"{row['end_resid_ms']:+9.3f} {r['ثقة']:6.3f} "
                  f"{r['حكم_الثقة']:8s} "
                  f"{'yes' if row['allowed'] else 'BLOCK':5s} "
                  f"{'PASS' if row['bench_pass'] else 'FAIL'}")

        acc = [x for x in rows if x["case"]["kind"] == "accuracy"]
        drift = [x for x in rows if x["case"]["kind"] == "drift"]
        for x in acc:
            check(f"05-bench دقة {x['case']['name']}",
                  x["bench_pass"],
                  f"err={x['err_ms']:+.3f}ms <= {PASS_ERR_MS:g}ms")
            check(f"05-bench وضع {x['case']['name']}",
                  x["allowed"] is x["case"]["allowed"],
                  f"auto={x['allowed']} expected={x['case']['allowed']} "
                  f"conf={x['r']['ثقة']} nc={x['r'].get('ارتباط_مطبّع')}")
        max_err = max(abs(x["err_ms"]) for x in acc)
        mean_err = sum(abs(x["err_ms"]) for x in acc) / len(acc)
        check("05-bench أقصى خطأ دقة داخل العتبة", max_err <= PASS_ERR_MS,
              f"max|err|={max_err:.3f}ms mean|err|={mean_err:.3f}ms "
              f"n={len(acc)}")

        # Drift: ثابت أمان لا يعتمد على بذرة — المسموح تلقائيًا يجب أن
        # يكون داخل العتبتين، وغير ذلك محجوب؛ والحد الشديد FAIL محجوب.
        for x in drift:
            safe = (not x["allowed"]) or (
                abs(x["err_ms"]) <= PASS_ERR_MS
                and abs(x["end_resid_ms"]) <= DRIFT_END_PASS_MS)
            check(f"05-bench drift أمان {x['case']['name']}", safe,
                  f"err={x['err_ms']:+.3f}ms end={x['end_resid_ms']:+.3f}ms "
                  f"auto={x['allowed']} conf={x['r']['ثقة']} "
                  f"nc={x['r'].get('ارتباط_مطبّع')}")
        severe = rows[-1]
        check("05-bench حد drift الشديد FAIL ومحجوب برقم",
              not severe["bench_pass"] and not severe["allowed"],
              f"{severe['case']['name']} err={severe['err_ms']:+.3f}ms "
              f"end={severe['end_resid_ms']:+.3f}ms")

        check("05-bench كل الخطط اقتراح باعتماد صريح",
              all(x["rep"]["خطة_وضع"]["applied"] is False
                  and x["rep"]["خطة_وضع"]["requires_human_approval"] is True
                  and x["rep"]["خطة_وضع"]["حالة"] == "pending_review"
                  for x in rows),
              f"n={len(rows)} applied=False للكل")

        # حتمية: إعادة حالة ضجيج تعطي الإزاحة والثقة نفسيهما حرفيًا
        again = run_case(td, CASES[8])
        check("05-bench حتمية البذور",
              again["meas_ms"] == rows[8]["meas_ms"]
              and again["r"]["ثقة"] == rows[8]["r"]["ثقة"],
              f"meas={again['meas_ms']:.2f}ms conf={again['r']['ثقة']}")

        # مسار المحجوب: تجاوز يدوي معلن ينقذ drift الشديد، بلا تطبيق
        man = sync05.sync_cameras(severe["ref_p"], [severe["oth_p"]], fps=FPS,
                                  manual_offsets={"0": {"frames": 16}})
        check("05-bench تجاوز يدوي معلن للمحجوب وapplied=False",
              man["ok"] and man["نتائج"][0]["يدوي"]
              and man["خطة_وضع"]["applied"] is False,
              f"frames={man['نتائج'][0]['إزاحة_فريمات']}")
        hr = sync05.handle_request({"reference": severe["ref_p"],
                                    "others": [severe["oth_p"]],
                                    "auto_apply": True})
        check("05-bench مفتاح auto_apply مرفوض (لا فرض افتراضي)",
              hr["status"] == 400, hr.get("error", ""))

    acc_pass = sum(x["bench_pass"] for x in rows if x["case"]["kind"] == "accuracy")
    acc_n = sum(x["case"]["kind"] == "accuracy" for x in rows)
    drift_pass = sum(x["bench_pass"] for x in rows if x["case"]["kind"] == "drift")
    drift_n = sum(x["case"]["kind"] == "drift" for x in rows)
    print(f"\nجدول benchmark: دقة {acc_pass}/{acc_n} PASS، "
          f"drift {drift_pass}/{drift_n} PASS "
          f"(FAIL drift = حد موثق محجوب بأمان، لا تطبيق صامت)")
    print(f"05-benchmark checks: {passed} ناجح، {failed} فاشل")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
