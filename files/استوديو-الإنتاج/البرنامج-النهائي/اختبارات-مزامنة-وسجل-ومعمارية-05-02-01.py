#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات 05 مزامنة كاميرات + 02 سجل/بوابة تم + 01 مذكرة معمارية.
صوت مركب مولّد بإزاحات معروفة (لا خام كاميرات حقيقية — حد معلن)."""
import importlib.util
import json
import os
import struct
import subprocess
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sync05 = load("sync05", "مزامنة-كاميرات-05.py")
log02 = load("log02", "سجل-تغيير-وبوابة-تم-02.py")
arch01 = load("arch01", "مذكرة-معمارية-01.py")

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


SR = 16000


def write_wav(path, sig):
    pcm = np.clip(sig, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(struct.pack("<%dh" % len(pcm),
                                  *(pcm * 30000).astype(np.int16)))


def main():
    rng = np.random.default_rng(20261220)
    # خط زمني أساسي 12ث: ضجيج مُشكّل بنبضات (محتوى قابل للمطابقة)
    base = rng.normal(0, 0.25, 12 * SR)
    env = np.zeros(12 * SR)
    for start in range(0, 12 * SR, SR // 2):
        env[start:start + SR // 4] = np.linspace(1, 0.2, SR // 4)
    base = base * env
    # تنعيم خفيف ليبقى داخل نطاق 200-4000Hz بعد مرشح الوحدة
    base = np.convolve(base, np.ones(8) / 8, mode="same") * 3

    with tempfile.TemporaryDirectory() as td:
        def cam(name, start_s, dur_s=6.0, gain=1.0, noise=0.0, seed=1):
            seg = base[int(start_s * SR):int((start_s + dur_s) * SR)] * gain
            if noise:
                seg = seg + np.random.default_rng(seed).normal(0, noise, len(seg))
            p = os.path.join(td, name)
            write_wav(p, seg)
            return p

        ref = cam("ref.wav", 2.0)                       # مرجع يبدأ عند 2.0
        cam2 = cam("cam2.wav", 3.36, gain=0.3, noise=0.02, seed=2)  # +1.36ث=34فريم، كسب أخفض+ضجيج
        cam3 = cam("cam3.wav", 1.28, gain=1.8, noise=0.01, seed=3)  # -0.72ث=-18فريم
        alien = os.path.join(td, "alien.wav")           # محتوى غريب تمامًا
        write_wav(alien, np.random.default_rng(99).normal(0, 0.2, 6 * SR))

        rep = sync05.sync_cameras(ref, [cam2, cam3], fps=25)
        r2, r3 = rep["نتائج"]
        check("05 إزاحة كاميرا2 داخل فريم", abs(r2["إزاحة_ثانية"] - 1.36) <= 1/25,
              f"offset={r2['إزاحة_ثانية']} frames={r2['إزاحة_فريمات']} conf={r2['ثقة']} {r2['حكم_الثقة']}")
        check("05 إزاحة كاميرا3 سالبة داخل فريم", abs(r3["إزاحة_ثانية"] + 0.72) <= 1/25,
              f"offset={r3['إزاحة_ثانية']} frames={r3['إزاحة_فريمات']} conf={r3['ثقة']} {r3['حكم_الثقة']}")
        check("05 ثقة معلنة لكل نتيجة", all(r["ثقة"] is not None for r in rep["نتائج"]))
        check("05 خطة وضع اقتراحية لا مطبقة",
              rep["ok"] and rep["خطة_وضع"]["applied"] is False
              and rep["خطة_وضع"]["حالة"] == "pending_review"
              and len(rep["خطة_وضع"]["كليبات"]) == 3,
              f"common={rep['خطة_وضع']['مدة_مشتركة_ثانية']}s")
        trims = [c["قص_بداية_ثانية"] for c in rep["خطة_وضع"]["كليبات"]]
        check("05 قص البدايات يصطف الكل", abs(trims[0] - 1.36) <= 0.04
              and abs(trims[1]) <= 0.04 and abs(trims[2] - 2.08) <= 0.04,
              f"trims={trims}")

        rep_low = sync05.sync_cameras(ref, [alien], fps=25)
        check("05 غريب الثقة منخفضة ومحجوب",
              not rep_low["ok"] and rep_low["محجوبة_ثقة_منخفضة"] == [alien]
              and rep_low["نتائج"][0]["وضع_تلقائي_مسموح"] is False,
              f"conf={rep_low['نتائج'][0]['ثقة']} {rep_low['نتائج'][0]['حكم_الثقة']}")
        rep_man = sync05.sync_cameras(ref, [alien], fps=25,
                                      manual_offsets={"0": {"frames": 34}})
        check("05 تجاوز يدوي بالفريمات ينقذ المحجوب ويُوسم",
              rep_man["ok"] and rep_man["نتائج"][0]["يدوي"]
              and rep_man["نتائج"][0]["إزاحة_فريمات"] == 34)
        try:
            sync05.sync_cameras(ref, [], fps=25); ok = False
        except ValueError:
            ok = True
        check("05 كاميرا واحدة مرفوضة", ok)
        hr = sync05.handle_request({"reference": ref, "others": [cam2],
                                    "publish": True})
        check("05 مفتاح نشر مرفوض HTTP", hr["status"] == 400, hr.get("error", ""))
        hr2 = sync05.handle_request({"reference": ref, "others": [cam2], "fps": 25})
        check("05 handle_request سليم", hr2["status"] == 200 and hr2["ok"])
        cli = subprocess.run([sys.executable,
                              os.path.join(HERE, "مزامنة-كاميرات-05.py"),
                              ref, cam2, cam3, "--fps", "25"],
                             capture_output=True, text=True)
        cli_rep = json.loads(cli.stdout)
        check("05 CLI خروج 0 وتقرير", cli.returncode == 0 and cli_rep["ok"],
              f"rc={cli.returncode}")
        cli_low = subprocess.run([sys.executable,
                                  os.path.join(HERE, "مزامنة-كاميرات-05.py"),
                                  ref, alien], capture_output=True, text=True)
        check("05 CLI ثقة منخفضة خروج 1", cli_low.returncode == 1,
              f"rc={cli_low.returncode}")

        # ---- 02 سجل + بوابة تم ----
        logp = os.path.join(td, "CHANGELOG.jsonl")
        gate0 = log02.done_gate("05", logp)
        check("02 تم بلا سجل محجوب", not gate0["allowed"] and gate0["reasons"])
        for kwargs, label in [
                (dict(before=1, after=2), "بلا برهان"),
                (dict(proof_result="x"), "بلا قبل/بعد ولا إعلان"),
                (dict(before=1, after=2, proof_path="/nonexistent/x"), "برهان مفقود")]:
            try:
                log02.record("05", "ماذا", "لماذا", path=logp, **kwargs); ok = False
            except ValueError:
                ok = True
            check(f"02 سطر {label} مرفوض", ok)
        e1 = log02.record("05", "وحدة مزامنة N كاميرات", "سد فجوة التدقيق",
                          before="جزئي: كاميرتان API", after="أمر+HTTP ‏N كاميرات",
                          proof_command="اختبارات-05-02-01",
                          proof_result="offset=1.36 conf عالية",
                          failure_found="غريب الثقة كان سيوضع؛ صار محجوبًا",
                          open_failure="لا خام كاميرتين حقيقيتين",
                          kind="تسليم", path=logp)
        gate1 = log02.done_gate("05", logp)
        check("02 فشل مفتوح يحجب تم", not gate1["allowed"]
              and len(gate1["open_failures"]) == 1, str(gate1["reasons"])[:120])
        log02.record("05", "إغلاق فشل الخام", "وصل خام موسوم (محاكاة اختبار)",
                     no_measure_reason="إغلاق إداري ببرهان ملف",
                     proof_result="خام موسوم فُحص", closes=str(e1["تسلسل"]),
                     kind="إصلاح-فشل", path=logp)
        gate2 = log02.done_gate("05", logp)
        check("02 إغلاق مسمى ببرهان يفتح تم", gate2["allowed"], str(gate2))
        check("02 assert_done يمر بعد الإغلاق",
              log02.assert_done("05", logp)["allowed"])
        entries = log02.read_log(logp)
        check("02 سلسلة بصمات سليمة وإلحاق فقط",
              log02.verify_chain(entries) == [] and len(entries) == 2
              and entries[1]["بصمة_سابق"] == entries[0]["بصمة"])
        # عبث بسطر سابق يُكشف ويحجب
        lines = open(logp, encoding="utf-8").read().splitlines()
        tampered = json.loads(lines[0]); tampered["ماذا"] = "عُدّل خفية"
        with open(logp, "w", encoding="utf-8") as f:
            f.write(json.dumps(tampered, ensure_ascii=False) + "\n" + lines[1] + "\n")
        gate3 = log02.done_gate("05", logp)
        check("02 عبث بالتاريخ يكسر السلسلة ويحجب تم",
              not gate3["allowed"] and any("بصمات" in r for r in gate3["reasons"]))
        hr3 = log02.handle_request({"action": "record", "item": "x",
                                    "delete": True}, path=logp)
        check("02 مفتاح حذف مرفوض", hr3["status"] == 400)

        # ---- 01 مذكرة معمارية ----
        rep_a = arch01.scan()
        prog = next(m for m in rep_a["modules"] if m["module"] == "برنامج.py")
        check("01 مسح حقيقي: نواة ووحدات", prog["lines"] > 8000
              and rep_a["canonical_modules"] >= 30,
              f"program={prog['lines']}L canonical={rep_a['canonical_modules']} "
              f"unclassified={len(rep_a['unclassified'])} "
              f"no_test={len(rep_a['no_paired_test'])} "
              f"violations={rep_a['loads_program_violations']}")
        new_mods = {m["module"]: m for m in rep_a["modules"]}
        check("01 الوحدات الجديدة مصنفة بحدود",
              all(new_mods[n]["layer"] != "غير مصنفة" for n in
                  ("مزامنة-كاميرات-05.py", "سجل-تغيير-وبوابة-تم-02.py",
                   "مذكرة-معمارية-01.py")))
        check("01 لا وحدة غير مصنفة ولا مرجع مفقود ولا مخالفة غير معلنة",
              rep_a["unclassified"] == [] and rep_a["missing_refs"] == []
              and rep_a["loads_program_violations"] == [],
              f"unclassified={rep_a['unclassified']} missing={rep_a['missing_refs']}")
        declared = {m["module"]: m.get("loads_program_declared")
                    for m in rep_a["modules"] if m.get("loads_program_declared")}
        check("01 أدوات القياس المحمّلة للقانوني معلنة بسببها لا مخفية",
              set(declared) == {"بوابة-Q7-وتم-02-مفروضة.py",
                                "حدود-توسع-prompt04.py"}
              and all(declared.values())
              and not any(new_mods[n]["swappable"] for n in declared),
              str(declared))
        check("01 مخاطر >=3 بتخفيف", len(rep_a["risks"]) >= 3
              and all(r["mitigation"] for r in rep_a["risks"]))
        memo = arch01.render_memo(rep_a)
        check("01 مذكرة فيها طبقات وحدود ومخاطر",
              "طبقة جودة" in memo and "لا تفعل" in memo
              and "مخاطر معمارية" in memo and "برنامج.py" in memo)
        # شجرة مصطنعة: مخالفة تحميل النواة تُكشف
        fake = os.path.join(td, "fake"); os.makedirs(fake)
        with open(os.path.join(fake, "برنامج.py"), "w", encoding="utf-8") as f:
            f.write('"""نواة"""\nX = "وحدة.py"\n')
        with open(os.path.join(fake, "وحدة.py"), "w", encoding="utf-8") as f:
            f.write('"""وحدة تخالف"""\nimport importlib.util\n'
                    'spec = importlib.util.spec_from_file_location("p", "برنامج.py")\n')
        rep_f = arch01.scan(fake)
        check("01 مخالفة تحميل برنامج.py تُكشف",
              rep_f["loads_program_violations"] == ["وحدة.py"]
              and rep_f["unclassified"] == ["وحدة.py"],
              str(rep_f["loads_program_violations"]))

    print(f"\n05/02/01: {passed} ناجح، {failed} فاشل")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
