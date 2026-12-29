#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات عامل ج: محاولات بالفهم + طبقة غراف معزولة. تشغيل من أي مكان."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(os.path.dirname(os.path.dirname(HERE)),
                     "البرنامج-النهائي")
spec = importlib.util.spec_from_file_location(
    "retakes_layer", os.path.join(FINAL, "محاولات-وغراف-معزول.py"))
m = importlib.util.module_from_spec(spec)
sys.modules["retakes_layer"] = m
spec.loader.exec_module(m)

passed = failed = 0
results = []


def check(name, cond, detail=""):
    global passed, failed
    ok = bool(cond)
    passed += ok
    failed += not ok
    results.append({"test": name, "ok": ok, "detail": str(detail)[:300]})
    print(("PASS " if ok else "FAIL ") + name, detail if not ok else "")


def pair(a, b, gap=0.8):
    return m.detect_retakes([{"start": 0, "end": 2, "text": a},
                             {"start": 2 + gap, "end": 4 + gap, "text": b}])


# --- كاشف المحاولات: الأنواع الثلاثة المطلوبة
ev = m.evaluate_labeled()
check("موسومة 32: دقة كاملة", ev["precision"] == 1.0, ev)
check("موسومة 32: استدعاء كامل", ev["recall"] == 1.0, ev)
check("موسومة 32: صفر إنذار كاذب", ev["fp"] == 0, ev)
check("حرفية تُقترح", pair("فتحت باب الغرفة ببطء وسمعت صوت خطوات",
                            "فتحت باب الغرفة ببطء وسمعت صوت خطوات")
      ["proposals"])
check("بصياغة تُقترح", pair("سمعت صوت يناديني من داخل الغرفة",
                             "وصلني صوت ينادي اسمي من الغرفة")["proposals"])
check("ناقصة تكتمل تُقترح", pair("فتحت الباب وشفت",
                                  "فتحت الباب وشفت ظل واقف عند السلم")
      ["proposals"])
check("نفي لا يُقترح", not pair("فتحت باب الغرفة ببطء",
                                 "ما فتحت باب الغرفة ببطء")["proposals"])
check("أرقام مختلفة لا تُقترح",
      not pair("كانوا تسعة طلاب في الغرفة",
               "كانوا ثلاثة طلاب في الغرفة")["proposals"])
check("لازمة بعيدة لا تُقترح بل علم",
      (lambda r: not r["proposals"] and r["review_flags"])(
          pair("ولا واحد منهم رجع", "ولا واحد منهم رجع", gap=45)))
check("لا حذف آلي أبدًا",
      all(p["auto_delete"] is False and p["needs_human_approval"]
          for p in m.detect_retakes(m.SAMPLE_TRANSCRIPT)["proposals"]))
sample = m.detect_retakes(m.SAMPLE_TRANSCRIPT)
check("عينة تفريغ: اقتراحان (صياغة+ناقصة)", len(sample["proposals"]) == 2,
      [(p["type"], p["cut"]) for p in sample["proposals"]])
check("عينة تفريغ: تُبقى الأخيرة",
      all(p["keep"] == "الأخيرة" for p in sample["proposals"]))
# أزواج تعميم كُتبت بعد الضبط الأول ثم صارت regression بعد إصلاحات عامة
FRESH = [
    ("نزلت للقبو وحدي وما كان فيه نور",
     "نزلت إلى البدروم لوحدي والظلام في كل مكان", True),
    ("سمعت خطوات وراي في الممر", "سمعت صوت خطوات خلفي في الدهليز", True),
    ("انكسرت المراية ووقع الدم على الأرض",
     "تحطمت المرآة وسقط الدم على الأرض", True),
    ("صرخ الطفل لما شاف الظل", "صاح الولد يوم لمح الخيال", True),
    ("فتحت باب الغرفه ببطء", "فتحت باب الغرفة ببطأ", True),
    ("دخلت الغرفة وقفلت الباب", "خرجت من الغرفة وفتحت الباب", False),
    ("نام الطفل في الغرفة", "صحى الطفل في الغرفة", False),
    ("شفت رجل طويل عند الباب", "شفت رجل قصير عند الباب", False),
    ("أمي كانت في المطبخ تطبخ", "أمي كانت في المطبخ تبكي", False),
    ("رجع أخوي من السفر أمس", "رجع أخوي من السفر اليوم", False),
]
fresh_ok = sum(bool(pair(a, b)["proposals"]) == label
               for a, b, label in FRESH)
check("أزواج تعميم/انحدار 10/10", fresh_ok == 10, fresh_ok)
# إعادة داخل الجملة بتوقيت كلمات
words = [{"word": w, "start": i * 0.4, "end": i * 0.4 + 0.35}
         for i, w in enumerate("فتحت الباب فتحت الباب وشفت ظل واقف".split())]
inside = m.detect_retakes([{"start": 0, "end": 2.8,
                            "text": "فتحت الباب فتحت الباب وشفت ظل واقف",
                            "words": words}])
check("إعادة داخل الجملة تُقترح بمدى كلمات",
      any(p["type"] == "إعادة داخل الجملة" for p in inside["proposals"]),
      inside["proposals"])
check("تفريغ تالف لا ينهار",
      m.detect_retakes([{"x": 1}, None, {"start": "a", "end": 1,
                                        "text": "سلام"}])["proposals"] == [])

# --- طبقة الغراف المعزولة
with tempfile.TemporaryDirectory() as td:
    layer = os.path.join(td, "layer.mov")
    info = m.render_graph_layer(m.SAMPLE_CURVES, layer, duration=2.0,
                                width=360, height=640, fps=12)
    check("طبقة ألفا qtrle", info["probe"]["codec"] == "qtrle"
          and "argb" in str(info["probe"]["pix_fmt"]), info["probe"])
    base = os.path.join(td, "base.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    "color=c=0x101828:s=360x640:r=12:d=2",
                    "-f", "lavfi", "-i", "sine=frequency=110:duration=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-shortest", base], check=True)
    comp = os.path.join(td, "comp.mp4")
    m.composite_layer(base, layer, comp, enabled=True)
    iso = m.measure_isolation(base, layer, comp, t=1.0, workdir=td)
    check("عزل بكسل: خارج الألفا ضجيج ترميز فقط", iso["isolated"], iso)
    check("تغطية ألفا جزئية لا كاملة",
          0.02 < iso["alpha_coverage_ratio"] < 0.6, iso)
    off = os.path.join(td, "off.mp4")
    off_info = m.composite_layer(base, layer, off, enabled=False)
    check("إطفاء الطبقة = الأصل بايتًا", off_info["identical_to_base"])
    plot_only = os.path.join(td, "plot.mov")
    m.render_graph_layer(m.SAMPLE_CURVES, plot_only, duration=1.0,
                         width=360, height=640, fps=12, show_motion=False)
    check("إطفاء الموشن وحده يعمل", os.path.getsize(plot_only) > 1000)
    try:
        m.normalize_curves({"zoom": []})
        check("خاصية مجهولة تُرفض", False)
    except ValueError:
        check("خاصية مجهولة تُرفض", True)

# --- الدمج في البرنامج النهائي
out = subprocess.run([sys.executable, os.path.join(FINAL, "برنامج.py"),
                      "غراف-معزول", "اختبار"],
                     capture_output=True, text=True)
check("CLI النهائي غراف-معزول اختبار", out.returncode == 0,
      out.stdout[-200:] + out.stderr[-200:])
with tempfile.TemporaryDirectory() as td:
    tr = os.path.join(td, "tr.json")
    json.dump({"sentences": m.SAMPLE_TRANSCRIPT},
              open(tr, "w", encoding="utf-8"), ensure_ascii=False)
    out = subprocess.run([sys.executable, os.path.join(FINAL, "برنامج.py"),
                          "محاولات", tr], capture_output=True, text=True)
    res = json.loads(out.stdout) if out.returncode == 0 else {}
    check("CLI النهائي محاولات", out.returncode == 0
          and len(res.get("proposals", [])) == 2, out.stdout[-200:])

print(f"\n{passed}/{passed + failed} ناجحة")
with open(os.path.join(HERE, "نتائج-اختبارات-ج.json"), "w",
          encoding="utf-8") as f:
    json.dump({"passed": passed, "failed": failed, "results": results,
               "labeled": {k: ev[k] for k in ev if k != "rows"}},
              f, ensure_ascii=False, indent=1)
sys.exit(1 if failed else 0)
