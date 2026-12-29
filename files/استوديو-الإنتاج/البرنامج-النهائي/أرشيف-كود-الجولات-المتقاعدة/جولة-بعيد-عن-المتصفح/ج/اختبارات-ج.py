#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مسار ج: كابشن طبقي، LUFS/ذروة، سماع بديل، لا تراجع."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("fix", os.path.join(HERE, "إصلاحات-ج.py"))
F = importlib.util.module_from_spec(spec); sys.modules["fix"] = F; spec.loader.exec_module(F)
ok = fail = 0
def check(name, cond, detail=""):
    global ok, fail
    print(("PASS " if cond else "FAIL ") + name, detail)
    ok, fail = ok + bool(cond), fail + (not cond)

# كابشن: عائق سفلي يجبر النقل، وبلا عائق يبقى سفليًا، والوجه لا يُغطى
ev = [{"start": 0, "end": 2, "text": "أ"}, {"start": 3, "end": 5, "text": "ب"}]
obs = [{"name": "وجه", "start": 0, "end": 9, "box": [210, 300, 300, 360]},
       {"name": "جرافيك", "start": 0, "end": 2, "box": [40, 920, 640, 210]}]
p = F.solve_caption(ev, obs)
check("كابشن يتحرك عن الجرافيك", p[0]["moved_from_default"] and p[0]["overlap_px"] == 0, str(p[0]["box"]))
check("كابشن بلا عائق يبقى سفليًا", not p[1]["moved_from_default"] and p[1]["overlap_px"] == 0)
check("لا تغطية وجه", all(F.overlap_area(x["box"], obs[0]["box"]) == 0 for x in p))
check("داخل المنطقة الآمنة", all(70 <= x["box"][1] and x["box"][1] + x["box"][3] <= 1220 for x in p))

# WER وتطبيع
check("WER صفر للمطابق", F.wer("كنت خايف افتح الباب", "كنت خايف افتح الباب") == 0)
check("WER يكشف الخطأ", F.wer("كنت خايف افتح الباب", "كنت خايف افتح") == 0.25)

with tempfile.TemporaryDirectory() as td:
    # إشارة خافتة بنقرات ذروة: الكسب الساذج محدود، المحدد يصل للهدف
    src = os.path.join(td, "spiky.wav"); out = os.path.join(td, "fixed.wav")
    F.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
           "-i", "anoisesrc=color=pink:r=48000:a=0.5:d=6", "-f", "lavfi",
           "-i", "anoisesrc=color=white:r=48000:a=0.98:d=0.01",
           "-filter_complex",
           "[0:a]volume=-14dB,atrim=0:6[s];[1:a]adelay=1000[sp];"
           "[s][sp]amix=inputs=2:duration=first:normalize=0[a]",
           "-map", "[a]", "-c:a", "pcm_s16le", src])
    rep = F.fix_lufs_peak(src, out)
    check("ساذج محدود بالذروة فعلًا", rep["naive_peak_limited"], str(rep["naive_would_peak_dBTP"]))
    check("LUFS للهدف ±0.5", abs(rep["after"]["LUFS"] + 16) <= 0.5, str(rep["after"]))
    check("ذروة آمنة", rep["after"]["TP_dBTP"] <= -1.0, str(rep["after"]["TP_dBTP"]))
    check("لا قص رقمي في المختار", rep["chosen"]["clipped_samples"] == 0)

    # سماع بديل على ملف معروف
    proxy = F.proxy_listen(out, [{"start": 0.2, "end": 5.8, "text": "اختبار"}],
                           [{"start": 0.2, "end": 1.0, "text": "اختبار"}], "اختبار")
    check("سماع بديل يقيس ولا يدعي بشرًا",
          "محجوبة" in proxy["human_listening"] and proxy["retranscribe_WER_vs_intended"] == 0)

# مخرجات التشغيل إن وجدت: لا تراجع
rep_path = os.path.join(HERE, "تقرير-التشغيل.json")
if os.path.exists(rep_path):
    r = read_json(rep_path)
    check("لا تراجع شامل", r["no_regression"]["pass"], json.dumps(r["no_regression"], ensure_ascii=False))
    check("تصادم كابشن صفر", r["caption"]["total_overlap_px"] == 0)
    check("LUFS نهائي بالهدف", abs(r["lufs"]["after"]["LUFS"] + 16) <= 0.5, str(r["lufs"]["after"]))
    for f in ("عينات/ماستر-بلا-كابشن.mp4", "عينات/نهائي-بكابشن-طبقي.mp4",
              "عينات/كابشن-جانبي.ass", "عينات/كابشن-جانبي.srt",
              "حزمة-مراجعة-بشرية/قائمة-المراجعة-البشرية.txt"):
        check(f"ملف موجود {f}", os.path.getsize(os.path.join(HERE, f)) > 0)
else:
    print("SKIP مخرجات التشغيل غير موجودة بعد")

print(f"\nالنتيجة: {ok} ناجح، {fail} فاشل")
sys.exit(1 if fail else 0)
