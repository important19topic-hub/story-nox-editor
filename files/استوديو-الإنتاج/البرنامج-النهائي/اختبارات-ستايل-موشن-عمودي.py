# -*- coding: utf-8 -*-
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "ms", os.path.join(HERE, "ستايل-موشن-عمودي.py"))
ms = importlib.util.module_from_spec(spec); spec.loader.exec_module(ms)
ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1; print("ناجح:", name)
    else: fail += 1; print("فاشل:", name)

words = [{"text": "لا", "start": 0.2, "end": 0.6},
         {"text": "تفتح", "start": 0.7, "end": 1.2},
         {"text": "الباب", "start": 1.3, "end": 1.9, "keyword": True},
         {"text": "الطرقة", "start": 2.2, "end": 2.9},
         {"text": "تعرف", "start": 3.0, "end": 3.4},
         {"text": "اسمك", "start": 3.5, "end": 3.95}]
p = ms.build_plan(words, 4.0, scene_s=2.0)
check("preset مسمى عمودي", ms.PRESET["name"] == "موشن-عمودي"
      and ms.PRESET["aspect"] == "9:16")
check("ثلاث بيئات وظيفية", ms.PRESET["envs"] ==
      ["explain-card", "full", "graphic-panel"])
check("هوية Story Nox لا المرجع", ms.PRESET["colors"]["bg"] == "#14100C"
      and ms.PRESET["colors"]["keyword"] == "#FFD700"
      and "#F97316" not in str(ms.PRESET))
check("قواعد مشاهد كاملة", len(ms.SCENE_RULES) == 18 and all(
      set(r) == {"pattern","trigger","visual","motion","why"}
      for r in ms.SCENE_RULES))
check("قاعدة لكل مشهد في الخطة", all("rule" in sc and sc["rule"]["why"]
                                      for sc in p["scenes"]))
check("بلا قطع صلب", ms.PRESET["transitions"]["hard_cut"] is False)
check("بلا موسيقى/حذف آلي", ms.PRESET["music"] is None
      and ms.PRESET["auto_delete"] is False
      and ms.PRESET["auto_apply"] is False)
check("مشهدان بإيقاع 2ث", len(p["scenes"]) == 2)
check("انتقالان فقط ويب/زوم بطاقة", p["scenes"][1]["transition_in"]
      in ("whip-motion-blur", "card-zoom")
      and ms.PRESET["transitions"]["only"] ==
      ["whip-motion-blur", "card-zoom"])
check("شرائح على كل كلمة", sum(len(s["chips"]) for s in p["scenes"]) == 6)
check("اعتماد بشري معلق", all(s["status"] == "pending_human_approval"
                              for s in p["scenes"]))
check("pop يبدأ 80% وينتهي 100%", abs(ms.pop_scale(0)-0.8) < 1e-9
      and abs(ms.pop_scale(1)-1.0) < 1e-9)
check("pop يتجاوز 100% وسطيًا", max(ms.pop_scale(t/20)
                                     for t in range(21)) > 1.0)
check("كاراوكي 100/35", ms.PRESET["karaoke"] ==
      {"current_opacity": 1.0, "next_opacity": 0.35})
check("أحجام بطاقة 35/75/100",
      ms.PRESET["card"]["sizes"] == {"mini": 0.35, "medium": 0.75,
                                     "full": 1.0})
src = open(os.path.join(HERE, "برنامج.py"), encoding="utf-8").read()
check("أمر CLI مربوط", "ستايل-موشن" in src and "motion-style" in src)
check("زر Fusion مربوط", "rzMotionStyleBtn" in src
      and "Preset موشن عمودي" in src)
check("ثلاث طبقات لكل جملة/مشهد", all(
      set(sc["layers"]) == {"keyword_grows","material_metaphor_moves",
      "progress_indicator"} for sc in p["scenes"])
      and ms.PRESET["sentence_layers"] == ["keyword_grows",
      "material_metaphor_moves", "progress_indicator"])
check("قواعد إعادة المشاهدة التسع", all(any(
      r["pattern"] == x for r in ms.SCENE_RULES) for x in
      ["يد-تمسك-البطاقة","شريحة-تنبثق-للأمام","رسم-ضربتين",
       "مؤشر-شرائح-دائم","شارة-زمن-حلقة","شريط-لاصق-يُسحب",
       "مسار-توقع-ينكسر","محادثة-تُكتب","منتج-يرث-المشاهد"]))
check("يد من أول فريم ومؤشر دائم", ms.PRESET[
      "hand_cursor_from_first_frame"] is True and ms.PRESET[
      "progress_chips_always_visible"] is True
      and p["scenes"][0]["layers"]["progress_indicator"]["hand_cursor"])
check("مفاجأة تكسر المسار", ms.pick_rule(
      [{"text":"فجأة","start":0,"end":1}],0)["pattern"]=="مسار-توقع-ينكسر")
# --- أنماط مرندرة: شبكة stagger / رسم ضربتين / محادثة تُكتب ---
sample_words = [
    {"text": "الطرقة", "start": 0.2, "end": 0.8},
    {"text": "تتكرر", "start": 0.9, "end": 1.5},
    {"text": "كل", "start": 1.6, "end": 1.9},
    {"text": "ليلة", "start": 2.0, "end": 2.7},
    {"text": "قبل", "start": 3.2, "end": 3.7},
    {"text": "وبعد", "start": 3.8, "end": 4.4},
    {"text": "تغير", "start": 4.6, "end": 5.1},
    {"text": "كل", "start": 5.2, "end": 5.5},
    {"text": "شيء", "start": 5.55, "end": 5.95},
    {"text": "وصلتني", "start": 6.2, "end": 6.9},
    {"text": "رسالة", "start": 7.0, "end": 7.6},
    {"text": "تقول", "start": 7.7, "end": 8.2},
    {"text": "لا", "start": 8.3, "end": 8.55},
    {"text": "تفتح", "start": 8.6, "end": 9.0}]
sp = ms.build_plan(sample_words, 9.0, scene_s=3.0)
check("الأنماط الثلاثة مختارة من الكلمات المنطوقة بالترتيب",
      [s["pattern_render"]["pattern"] for s in sp["scenes"]] ==
      ["شبكة-كمية", "رسم-ضربتين", "محادثة-تُكتب"])
check("كل نمط pending وبلا موسيقى/تطبيق/حذف آلي", all(
      s["status"] == "pending_human_approval"
      and s["pattern_render"]["status"] == "pending_human_approval"
      and s["pattern_render"]["music"] is None
      and s["pattern_render"]["auto_apply"] is False
      and s["pattern_render"]["auto_delete"] is False
      and s["pattern_render"]["data_source"] == "spoken_words_only"
      for s in sp["scenes"]) and sp["music"] is None)
cells = ms.grid_wave_cells()
check("موجة stagger قطرية 30ms حرفيًا",
      len(cells) == 20 and cells[0]["delay_s"] == 0.0
      and cells[1]["delay_s"] == 0.03 and cells[5]["delay_s"] == 0.03
      and cells[-1]["delay_s"] == 0.21
      and ms.PRESET["pattern_render"]["شبكة-كمية"]["stagger_ms"] == 30)
check("الشبكة تبدأ فارغة وتضاء كلها بموجة",
      ms.grid_wave_state(0.0)["visible"] == 0
      and 0 < ms.grid_wave_state(0.1)["visible"] < 20
      and ms.grid_wave_state(2.0)["lit"] == 20)
try:
    ms.grid_wave_cells(stagger_ms=10); bad_stagger = False
except ValueError:
    bad_stagger = True
check("stagger خارج 20-40 مرفوض", bad_stagger)
chart_words = sample_words[4:9]
mid = ms.chart_two_hits_state(1.5, 3.0, chart_words)
end = ms.chart_two_hits_state(3.0, 3.0, chart_words)
check("ضربة أولى تكتمل قبل الثانية وخط النتيجة معها فقط",
      mid["hit_phase"] == 1 and mid["result_line"] == 0.0
      and all(b["grow"] == 1.0 for b in mid["bars"] if b["hit"] == 1)
      and all(b["grow"] == 0.0 for b in mid["bars"] if b["hit"] == 2)
      and end["hit_phase"] == 2 and end["result_line"] == 1.0
      and all(b["grow"] == 1.0 for b in end["bars"]))
check("بارات الرسم هي الكلمات المنطوقة وارتفاعها مددها",
      [b["text"] for b in end["bars"]] ==
      ["قبل", "وبعد", "تغير", "كل", "شيء"]
      and end["bars"][1]["height_frac"] == 1.0
      and end["bars"][3]["height_frac"] == 0.5)
chat_words = sample_words[9:]
check("محادثة حرفًا حرفًا من النص المنطوق حرفيًا",
      ms.chat_typed_state(6.2, chat_words)["typed"] == ""
      and ms.chat_typed_state(7.6, chat_words)["typed"] == "وصلتني رسالة"
      and ms.chat_typed_state(9.0, chat_words)["typed"] ==
      "وصلتني رسالة تقول لا تفتح"
      and ms.chat_typed_state(9.0, chat_words)["done"] is True)
check("هوية الأنماط Story Nox لا ألوان المرجع",
      "#F97316" not in str(ms.PRESET["pattern_render"])
      and ms.PRESET["colors"]["keyword"] == "#FFD700"
      and all("Story Nox" in s["pattern_render"]["identity"]
              for s in sp["scenes"]))
check("نمط غير مختار لا يُرندر", ms.pattern_plan(
    [{"text": "مرحبا", "start": 0, "end": 1}], 0, 3) is None)
# رندر فعلي مصغر: خام مركّب صامت 3ث، مشهد لكل نمط
import subprocess, tempfile
with tempfile.TemporaryDirectory() as td:
    raw = os.path.join(td, "raw.mp4"); out = os.path.join(td, "out.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=0x2C2318:s=720x1280:r=8:d=3",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-t", "3", "-c:v", "libx264", "-c:a", "aac", raw],
                   check=True)
    mini = [dict(w, start=w["start"] / 3, end=w["end"] / 3)
            for w in sample_words]
    r = ms.render(raw, out, mini, fps=8, scene_s=1.0, proof_label=True)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=width,height,codec_type", "-of", "csv=p=0", out],
        capture_output=True, text=True).stdout
    check("رندر عمودي فعلي بالأنماط الثلاثة وبلا موسيقى",
          r["ok"] and r["patterns"] ==
          ["شبكة-كمية", "رسم-ضربتين", "محادثة-تُكتب"]
          and r["music"] is None and os.path.getsize(out) > 10000
          and "720,1280" in probe)
# --- الأنماط الثمانية كاملة: خطة + حالات + رندر فعلي ---
def _phrase(text, start):
    ws = text.split(); step = 2.6 / len(ws)
    return [{"text": w, "start": start + i * step,
             "end": start + (i + 1) * step - 0.08}
            for i, w in enumerate(ws)]
eight_phrases = ["الطرقة تتكرر كل ليلة", "قبل وبعد تغير كل شيء",
                 "اسحب الشاشة وتابع القصة", "الاسم مخفي تحت الشريط",
                 "ظننت الباب مقفل لكنه انفتح فجأة",
                 "وصلتني رسالة تقول لا تفتح", "وش تتوقع صار بعدها؟",
                 "في النهاية هذه الخلاصة"]
eight_words = [w for i, ph in enumerate(eight_phrases)
               for w in _phrase(ph, i * 3.0 + 0.2)]
ep = ms.build_plan(eight_words, 24.0, scene_s=3.0)
check("الأنماط الثمانية مختارة من الكلمات المنطوقة بالترتيب",
      [s["pattern_render"]["pattern"] for s in ep["scenes"]] ==
      list(ms.RENDER_PATTERNS) and len(ms.RENDER_PATTERNS) == 8)
check("كل نمط من الثمانية pending وبلا موسيقى/تطبيق/حذف آلي",
      all(s["pattern_render"]["status"] == "pending_human_approval"
          and s["pattern_render"]["music"] is None
          and s["pattern_render"]["auto_apply"] is False
          and s["pattern_render"]["auto_delete"] is False
          and s["pattern_render"]["data_source"] ==
          "spoken_words_only" for s in ep["scenes"]))
check("زوم-أوت لآخر مشهد فقط لا في الوسط",
      ms.pick_rule(_phrase("في النهاية هذه الخلاصة", 0), 0, 8)["pattern"]
      != "زوم-أوت-ختامي"
      and ep["scenes"][-1]["pattern_render"]["pattern"] ==
      "زوم-أوت-ختامي")
drag0, drag1 = ms.hand_drag_state(0, 3.0), ms.hand_drag_state(3.0, 3.0)
check("يد سحب: منحنى من البداية للهدف وتثبت عنده",
      drag0["x_frac"] == 0.78 and not drag0["at_target"]
      and drag1["x_frac"] == 0.24 and drag1["at_target"]
      and ms.hand_drag_state(1.275, 3.0)["y_frac"] < 0.34)
tape_words = _phrase("الاسم مخفي تحت الشريط", 0)
check("شريط لاصق يغطي RTL حتى آخر كلمة",
      ms.tape_state(0, 3.0, tape_words)["cover_frac"] == 0.0
      and ms.tape_state(3.0, 3.0, tape_words)["target_covered"]
      and ms.tape_state(3.0, 3.0, tape_words)["target_word"] == "الشريط"
      and ms.tape_state(3.0, 3.0, tape_words)["hand_x_frac"] == 0.0)
break_words = _phrase("ظننت الباب مقفل لكنه انفتح فجأة", 9.2)
br0 = ms.expectation_break_state(0.3, 3.0, break_words, 9.0)
br1 = ms.expectation_break_state(3.0, 3.0, break_words, 9.0)
check("مسار توقع ينكسر عند كلمة المفاجأة ويهبط بعدها",
      br1["break_word"] == "لكنه" and not br0["broken"] and br1["broken"]
      and br1["points"][-1][1] > br1["expected_end"][1])
check("خانة تعليق تنزلق من الأسفل وتستقر",
      ms.comment_box_state(0, 3.0)["offset_y_frac"] == 0.9
      and ms.comment_box_state(0, 3.0)["alpha"] == 0
      and ms.comment_box_state(3.0, 3.0)["settled"]
      and ms.comment_box_state(3.0, 3.0)["offset_y_frac"] == 0.0)
check("زوم-أوت ختامي 100% إلى 60% ويكشف كل المشاهد",
      ms.zoom_out_state(0, 3.0, 8)["scale"] == 1.0
      and ms.zoom_out_state(3.0, 3.0, 8)["scale"] == 0.6
      and ms.zoom_out_state(3.0, 3.0, 8)["revealed_chips"] == 8)
with tempfile.TemporaryDirectory() as td:
    raw = os.path.join(td, "raw8.mp4"); out = os.path.join(td, "out8.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=0x2C2318:s=720x1280:r=8:d=8",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-t", "8", "-c:v", "libx264", "-c:a", "aac", raw],
                   check=True)
    mini8 = [dict(w, start=w["start"] / 3, end=w["end"] / 3)
             for w in eight_words]
    r8 = ms.render(raw, out, mini8, fps=8, scene_s=1.0, proof_label=True)
    probe8 = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=width,height,codec_type", "-of", "csv=p=0", out],
        capture_output=True, text=True).stdout
    check("رندر عمودي فعلي بالأنماط الثمانية وبلا موسيقى",
          r8["ok"] and r8["patterns"] == list(ms.RENDER_PATTERNS)
          and r8["music"] is None and os.path.getsize(out) > 20000
          and "720,1280" in probe8)
print(f"المجموع: {ok} ناجح، {fail} فاشل")
sys.exit(1 if fail else 0)
