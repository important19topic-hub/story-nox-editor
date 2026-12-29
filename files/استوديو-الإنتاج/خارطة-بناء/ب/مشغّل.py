#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مشغّل مراحل 4–7 الموحد + واجهة تقرير HTML عربية RTL.

الاستخدام:
  python3 مشغّل.py demo            # عينة كاملة في عينات/ + تقرير + واجهة
  python3 مشغّل.py stage4 ملف.mp4 [--ass كابشن.ass]
  python3 مشغّل.py stage5 مرجع.mp4 أخرى.mp4 [--fps 25]
  python3 مشغّل.py stage6 [--video ناتج.mp4] [--project مشروع.json] [--strict]
  python3 مشغّل.py stage7 [ناتج.mp4]
demo يولّد مادته بنفسه (صوت/صورة اصطناعية معروفة الأرضية) فلا يحتاج
خامًا خارجيًا ولا نشرًا ولا خدمة مدفوعة. ASR الحقيقي يُشغَّل منفصلًا
ببيئة asr-venv على خام كلام (انظر الاختبارات).
"""
import argparse, html, importlib.util, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "عينات")


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


s4 = _load("s4", "مرحلة4-كابشن-وصمت-وأخطاء.py")
s5 = _load("s5", "مرحلة5-مزامنة.py")
s6 = _load("s6", "مرحلة6-بوابة-qa.py")
s7 = _load("s7", "مرحلة7-موشن-رفيع.py")


def _ff(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-600:])
    return r


def make_demo_media():
    """مادة معروفة الأرضية: كلام نغمي بصمتين، كاميرتان بإزاحة 1.37ث،
    مشروع جرافيك متحرك، ونسخة تصدير بعلو مضبوط."""
    os.makedirs(SAMPLES, exist_ok=True)
    # 4: صوت 7ث: نغمة/صمت 1.6/نغمة/صمت 1.2/نغمة + صورة متحركة
    raw = os.path.join(SAMPLES, "خام-مرحلة4.mp4")
    _ff(["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=7",
         "-f", "lavfi", "-i",
         "aevalsrc=if(between(t\\,0\\,1.8)+between(t\\,3.4\\,4.6)"
         "+between(t\\,5.8\\,7)\\,0.35*sin(2*PI*(300+80*t)*t)\\,0):s=48000:d=7",
         "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
         "-shortest", raw])
    # 5: مرجع 9.37ث وأخرى تبدأ بعده بـ1.37ث (نفس المحتوى مقصوصًا)
    ref = os.path.join(SAMPLES, "كاميرا-مرجع.wav")
    other = os.path.join(SAMPLES, "كاميرا-أخرى.wav")
    _ff(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         "aevalsrc=0.4*sin(2*PI*(220+55*sin(2*PI*0.7*t))*t)"
         "+0.2*sin(2*PI*913*t)*gt(sin(2*PI*1.3*t)\\,0.6):s=16000:d=9.37",
         ref])
    _ff(["ffmpeg", "-y", "-v", "error", "-ss", "1.37", "-i", ref,
         "-af", "volume=0.25", other])
    # 6: مشروع جرافيك متحرك (كي فريمان) + تصدير بعلو قريب من الهدف
    project = os.path.join(SAMPLES, "مشروع-مرحلة6.json")
    with open(project, "w", encoding="utf-8") as _f2_file:
        json.dump({"scenes": [{"type": "title", "duration": 4.0,
                                   "keyframes": [{"t": 0, "y": 40}, {"t": 0.6, "y": 0}],
                                   "motion": "ease_out_cubic"},
                                  {"type": "caption", "duration": 4.0}]},
                      _f2_file, ensure_ascii=False)
    export = os.path.join(SAMPLES, "تصدير-مرحلة6.mp4")
    _ff(["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=4",
         "-f", "lavfi", "-i",
         "aevalsrc=0.22*sin(2*PI*(300+60*t)*t):s=48000:d=4",
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
         "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
         "-shortest", export])
    return raw, ref, other, project, export


DEMO_SENTENCES = [
    {"start": 0.1, "end": 1.7, "text": "سمعت طرق على الباب",
     "words": [{"word": w, "start": round(0.1 + i * 0.4, 2),
                "end": round(0.45 + i * 0.4, 2), "prob": 0.95}
               for i, w in enumerate("سمعت طرق على الباب".split())]},
    {"start": 3.5, "end": 4.5, "text": "في نص الليل",
     "words": [{"word": w, "start": round(3.5 + i * 0.33, 2),
                "end": round(3.8 + i * 0.33, 2), "prob": 0.95}
               for i, w in enumerate("في نص الليل".split())]},
    {"start": 5.9, "end": 6.9, "text": "وما كان فيه أحد",
     "words": [{"word": w, "start": round(5.9 + i * 0.25, 2),
                "end": round(6.12 + i * 0.25, 2), "prob": 0.95}
               for i, w in enumerate("وما كان فيه أحد".split())]},
]


def demo():
    raw, ref, other, project, export = make_demo_media()
    ass = os.path.join(SAMPLES, "كابشن-مرحلة4.ass")
    r4 = s4.stage4_report(raw, {"sentences": DEMO_SENTENCES}, ass)
    cut = s4.apply_keep_ranges(raw, os.path.join(SAMPLES, "بعد-قص-الصمت.mp4"),
                               [tuple(k) for k in r4["خطة_قص_الصمت"]["إبقاء"]])
    r4["تنفيذ_القص"] = cut
    r5 = s5.sync_cameras(ref, other, fps=25)
    r6 = s6.qa_gate(video=export, project=project)
    motion_out = os.path.join(SAMPLES, "موشن-رفيع-مرحلة7.mp4")
    r7_render = s7.render_thin_motion(motion_out)
    r7 = s7.stage7_report(
        moves=[{"kind": "push_in", "motive": "تصعيد", "amplitude": 0.12,
                "duration_s": 3.2, "easing": "ease_inout_sine"}],
        scenes=[{"name": "باب", "screen_dir": "وسط", "light_dir": "أسفل",
                 "palette": (20, 18, 24), "subject_x": 0.5,
                 "style": "داكن-أحمر", "shock_words": 1,
                 "exit_velocity": 0.3},
                {"name": "عنوان", "screen_dir": "وسط", "light_dir": "أسفل",
                 "palette": (24, 20, 26), "subject_x": 0.5,
                 "style": "داكن-أحمر", "shock_words": 1,
                 "entry_velocity": 0.35}],
        shots=[{"name": "موشن-رفيع", "scores": {
            "تكوين": 8, "حركة_وكاميرا": 9, "استمرارية": 8,
            "نص_وقراءة": 8, "صوت_ومزامنة": 7, "وحدة_ستايل": 9}}])
    r7["رندر"] = r7_render
    report = {"مرحلة4": r4, "مرحلة5": r5, "مرحلة6": r6, "مرحلة7": r7}
    out_json = os.path.join(SAMPLES, "تقرير-مراحل-4-7.json")
    with open(out_json, "w", encoding="utf-8") as _f2_file:
        json.dump(report, _f2_file,
                      ensure_ascii=False, indent=1, default=str)
    ui = write_ui(report)
    summary = {
        "4_كابشن_أحداث": r4["كابشن"]["أحداث"],
        "4_موفَّر_صمت_ثانية": r4["خطة_قص_الصمت"]["موفَّر_ثانية"],
        "4_مدة_بعد_القص": cut["مدة_الناتج"],
        "5_إزاحة_ثانية": r5["إزاحة_ثانية"], "5_ثقة": r5["ثقة"],
        "5_ضمن_فريم": r5["ضمن_فريم"],
        "6_حكم": r6["حكم"], "6_قرار": r6["قرار_التصدير"],
        "6_LUFS": r6["ملخص"]["LUFS"],
        "7_روبريك": r7["روبريك"]["بطاقات"][0]["درجة_من_10"],
        "7_قابل_للاعتماد": r7["قابل_للاعتماد"],
        "تقرير": out_json, "واجهة": ui}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return report


def write_ui(report):
    """واجهة تقرير ثابتة RTL تعرض أحكام المراحل الأربع."""
    def esc(x):
        return html.escape(json.dumps(x, ensure_ascii=False, default=str))
    cards = ""
    titles = {"مرحلة4": "4 — كابشن ASR وقص صمت وكشف أخطاء",
              "مرحلة5": "5 — مزامنة كاميرات بثقة دائمًا",
              "مرحلة6": "6 — بوابة QA تصدير",
              "مرحلة7": "7 — موشن رفيع بلا ثري دي"}
    for k, title in titles.items():
        cards += (f"<section><h2>{title}</h2>"
                  f"<pre>{esc(report.get(k, {}))}</pre></section>")
    page = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head>
<meta charset="utf-8"><title>مراحل 4–7 — خارطة بناء ب</title>
<style>body{{font-family:sans-serif;background:#111;color:#eee;margin:2rem}}
section{{background:#1c1c22;border-radius:12px;padding:1rem;margin:1rem 0}}
pre{{white-space:pre-wrap;word-break:break-word;font-size:.82rem}}</style>
</head><body><h1>مراحل 4–7 — تقرير المشغّل</h1>{cards}</body></html>"""
    path = os.path.join(SAMPLES, "واجهة-مراحل-4-7.html")
    with open(path, "w", encoding="utf-8") as _f2_file:
        _f2_file.write(page)
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="مشغّل مراحل 4–7")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    p4 = sub.add_parser("stage4"); p4.add_argument("path")
    p4.add_argument("--ass")
    p5 = sub.add_parser("stage5"); p5.add_argument("ref")
    p5.add_argument("other"); p5.add_argument("--fps", type=float, default=25)
    p6 = sub.add_parser("stage6"); p6.add_argument("--video")
    p6.add_argument("--project"); p6.add_argument("--strict", action="store_true")
    p7 = sub.add_parser("stage7"); p7.add_argument("out", nargs="?")
    a = ap.parse_args()
    if a.cmd == "demo":
        demo()
    elif a.cmd == "stage4":
        print(json.dumps(s4.stage4_report(a.path, None, a.ass),
                         ensure_ascii=False, indent=1, default=str))
    elif a.cmd == "stage5":
        rep = s5.sync_cameras(a.ref, a.other, fps=a.fps)
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        sys.exit(0 if rep["وضع_تلقائي_مسموح"] else 1)
    elif a.cmd == "stage6":
        rep = s6.qa_gate(a.video, a.project, strict=a.strict)
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        sys.exit(s6.exit_code(rep, a.strict))
    elif a.cmd == "stage7":
        out = a.out or os.path.join(SAMPLES, "موشن-رفيع-مرحلة7.mp4")
        print(json.dumps(s7.render_thin_motion(out),
                         ensure_ascii=False, indent=1))
