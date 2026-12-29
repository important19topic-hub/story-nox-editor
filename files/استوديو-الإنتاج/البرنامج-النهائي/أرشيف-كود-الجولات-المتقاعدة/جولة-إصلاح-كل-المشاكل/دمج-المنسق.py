#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""دمج وحدات أ/ب/ج في البرنامج النهائي نفسه + إصلاح Q6/Q7 في ملف الجودة."""
import os, re, shutil, sys

STUDIO = os.path.expanduser("~/workspace/goals/story-nox-2/files/استوديو-الإنتاج")
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")
ROUND = os.path.join(STUDIO, "جولة-إصلاح-كل-المشاكل")
PROG = os.path.join(FINAL, "برنامج.py")
QUAL = os.path.join(STUDIO, "دمج-موحد", "ب", "جودة-Q1-Q7.py")

def rep(s, old, new, n=1):
    c = s.count(old)
    assert c == n, f"عدد {c} != {n} لـ: {old[:80]!r}"
    return s.replace(old, new)

# نسخ الوحدات بجانب برنامج.py / ملف الجودة
shutil.copyfile(os.path.join(ROUND, "أ", "وحدة-تحرير-متقدم.py"),
                os.path.join(FINAL, "وحدة-تحرير-متقدم.py"))
shutil.copyfile(os.path.join(ROUND, "ب", "إصلاح-صوت-وكابشن.py"),
                os.path.join(FINAL, "إصلاح-صوت-وكابشن.py"))
shutil.copyfile(os.path.join(ROUND, "ج", "إصلاح-Q6-Q7.py"),
                os.path.join(os.path.dirname(QUAL), "إصلاح-Q6-Q7.py"))

s = open(PROG, encoding="utf-8").read()
if "adv_edit_mod" in s:
    print("مدمج سابقًا — تخطي برنامج.py")
else:
    # محمّلات
    s = rep(s, '''def word_caption_mod():
    """وحدة كابشن الكلمة (مجموعات/ASS/حالات PNG/مسار qtrle)."""
    return _load("final_word_caption", os.path.join(DEV_DIR, "كابشن-كلمة.py"))
''', '''def word_caption_mod():
    """وحدة كابشن الكلمة (مجموعات/ASS/حالات PNG/مسار qtrle)."""
    return _load("final_word_caption", os.path.join(DEV_DIR, "كابشن-كلمة.py"))


def adv_edit_mod():
    """تحرير متقدم: split/إضافة من ملف/نص كابشن/نقل مسارات/تاريخ دائم."""
    return _load("final_adv_edit", os.path.join(HERE, "وحدة-تحرير-متقدم.py"))


def fix_audio_caption_mod():
    """فحص قبلي سقوط سرد + محاذاة صوتية + كابشن طبقي قابل للإطفاء."""
    return _load("final_fix_audio_caption",
                 os.path.join(HERE, "إصلاح-صوت-وكابشن.py"))
''')

    # فحص قبلي في run_project_file
    s = rep(s, '''def run_project_file(project_path: str, out_dir: str, base_dir: str | None = None) -> dict:
    """تشغيل الخط الموحّد كاملًا على مشروع (أي مخطط معروف)."""
    project, kind, warnings = load_project(project_path)
    base = os.path.abspath(base_dir) if base_dir else \\
        os.path.dirname(os.path.abspath(project_path))
    report = runner().run_project(project, os.path.abspath(out_dir), base_dir=base)
    return {
        "ok": bool(report.get("pipeline_ok")),
        "project": project.name, "source_kind": kind, "convert_warnings": warnings,''',
'''def run_project_file(project_path: str, out_dir: str, base_dir: str | None = None,
                     preflight_mode: str = "fix") -> dict:
    """تشغيل الخط الموحّد كاملًا على مشروع (أي مخطط معروف).

    قبل أي رندر: فحص قبلي لفخ مسار مؤثرات وحده يسقط سرد الخام
    (fix افتراضيًا يصلح بإضافة صوت صريح للفترات المكشوفة، block يحجب،
    report يبلّغ فقط). مشروع سليم يمر كما هو حرفيًا."""
    project, kind, warnings = load_project(project_path)
    base = os.path.abspath(base_dir) if base_dir else \\
        os.path.dirname(os.path.abspath(project_path))
    fixed_dict, preflight = fix_audio_caption_mod().preflight_before_render(
        project, mode=preflight_mode, base_dir=base)
    if preflight.get("added_audio_clips"):
        project = runner().schema.UnifiedProject.from_dict(fixed_dict)
    report = runner().run_project(project, os.path.abspath(out_dir), base_dir=base)
    return {
        "ok": bool(report.get("pipeline_ok")),
        "preflight": preflight,
        "project": project.name, "source_kind": kind, "convert_warnings": warnings,''')

    # خيارات تصدير: align/layered/obstacles
    s = rep(s, '''def normalize_export_options(chunked=False, word_captions=False,
                             words_path=None, chunk_seconds=6.0, workers=4,
                             preset="medium", crf=18) -> dict:
    """تحقق صريح من خيارات التصدير المطوّرة (خطأ إدخال = ValueError)."""
    if words_path:
        word_captions = True            # ملف كلمات يعني طلب كابشن الكلمة''',
'''def normalize_export_options(chunked=False, word_captions=False,
                             words_path=None, chunk_seconds=6.0, workers=4,
                             preset="medium", crf=18, align_script_path=None,
                             layered_captions=False, obstacles_path=None) -> dict:
    """تحقق صريح من خيارات التصدير المطوّرة (خطأ إدخال = ValueError)."""
    if words_path or align_script_path or layered_captions:
        word_captions = True            # كلمات/محاذاة/طبقي تعني كابشن كلمة
    for pth, lbl in ((align_script_path, "align_script_path"),
                     (obstacles_path, "obstacles_path")):
        if pth and not os.path.isfile(pth):
            raise ValueError(f"{lbl} غير موجود: {pth}")''')
    s = rep(s, '''    return {"chunked": bool(chunked), "word_captions": bool(word_captions),
            "words_path": os.path.abspath(words_path) if words_path else None,
            "chunk_seconds": chunk_seconds, "workers": workers,
            "preset": preset, "crf": crf}''',
'''    return {"chunked": bool(chunked), "word_captions": bool(word_captions),
            "words_path": os.path.abspath(words_path) if words_path else None,
            "align_script_path": (os.path.abspath(align_script_path)
                                  if align_script_path else None),
            "layered_captions": bool(layered_captions),
            "obstacles_path": (os.path.abspath(obstacles_path)
                               if obstacles_path else None),
            "chunk_seconds": chunk_seconds, "workers": workers,
            "preset": preset, "crf": crf}''')

    # _apply_export_options: محاذاة + طبقي
    s = rep(s, '''    exp = chunked_export_mod()
    overlay, word_info = None, None
    if opts["word_captions"]:
        base = os.path.join(out_dir, RAW_NAME)
        if not os.path.isfile(base):
            raise ValueError(f"قاعدة بلا كابشن غير موجودة: {base}")
        project, _, _ = load_project(project_path)
        words, word_info = _load_words(opts["words_path"], project)
        word_info.update(_word_caption_track(words, base, out_dir))
        overlay, src = word_info["track"], base
    else:
        src = final''',
'''    exp = chunked_export_mod()
    overlay, word_info, layered_info = None, None, None
    if opts["word_captions"]:
        base = os.path.join(out_dir, RAW_NAME)
        if not os.path.isfile(base):
            raise ValueError(f"قاعدة بلا كابشن غير موجودة: {base}")
        project, _, _ = load_project(project_path)
        if opts.get("align_script_path"):
            # محاذاة صوتية طاقة/صمت على سكربت (صوت القاعدة سرد+مؤثرات؛
            # كلمات تفريغ موقوتة عبر --words تبقى الأقوى عند توفرها)
            with open(opts["align_script_path"], encoding="utf-8") as f:
                script = f.read()
            words, meta = fix_audio_caption_mod() \\
                .align_caption_words_acoustically(audio_path=base,
                                                  script_text=script)
            words = [{"word": w["word"].replace("**", ""),
                      "start": float(w["start"]), "end": float(w["end"]),
                      "sent": int(w.get("sent", 0)),
                      "source": str(w.get("source", "energy_silence_dp"))}
                     for w in words]
            word_info = {"count": len(words), "timing": meta.get("method"),
                         "sources": {"energy_silence_dp": len(words)},
                         "meta": meta, "words_path": None,
                         "align_script_path": opts["align_script_path"]}
        else:
            words, word_info = _load_words(opts["words_path"], project)
        if opts.get("layered_captions"):
            # كابشن طبقي قابل للإطفاء: ماستر بلا كابشن (هو الإطفاء) +
            # نسخة بكابشن بتصادم مقاس مع عوائق معلنة + جانبيات
            fix = fix_audio_caption_mod()
            events = fix.group_words_into_caption_events(words, max_words=3)
            obstacles = []
            if opts.get("obstacles_path"):
                with open(opts["obstacles_path"], encoding="utf-8") as f:
                    obstacles = json.load(f)
            layered = fix.export_master_and_captioned(base, events,
                                                      obstacles, out_dir)
            layered_info = {k: layered[k] for k in (
                "master_no_caption", "captioned", "sidecars",
                "max_overlap_px", "pixel_proof",
                "master_is_byte_identical_to_source")}
            if obstacles and layered["max_overlap_px"] > 0:
                layered_info["warning"] = (
                    f"تصادم كابشن متبقٍ {layered['max_overlap_px']}px² "
                    "مع العوائق المعلنة — لا صفر مدّعى")
            word_info["layered_caption"] = layered_info
            src = layered["captioned"]
            if not opts["chunked"]:
                tmp = final + ".tmp.mp4"
                shutil.copyfile(src, tmp)
                os.replace(tmp, final)
                return {"export_options": opts, "variant": src,
                        "encode": {"mode": "layered_caption"},
                        "word_caption": word_info,
                        "layered_caption": layered_info}
        else:
            word_info.update(_word_caption_track(words, base, out_dir))
            overlay, src = word_info["track"], base
    else:
        src = final''')
    s = rep(s, '''    return {"export_options": opts, "variant": variant,
            "encode": encode, "word_caption": word_info}''',
'''    return {"export_options": opts, "variant": variant,
            "encode": encode, "word_caption": word_info,
            "layered_caption": layered_info}''')

    # export_project_file توقيع وتمرير
    s = rep(s, '''                        chunk_seconds: float = 6.0, workers: int = 4,
                        preset: str = "medium", crf: int = 18) -> dict:
    """تصدير = تشغيل الخط + (كابشن كلمة/مقسّم اختياريًا) + proof كاملة."""
    opts = normalize_export_options(chunked, word_captions, words_path,
                                    chunk_seconds, workers, preset, crf)
    out_dir = os.path.abspath(out_dir)
    summary = run_project_file(project_path, out_dir, base_dir)''',
'''                        chunk_seconds: float = 6.0, workers: int = 4,
                        preset: str = "medium", crf: int = 18,
                        align_script_path: str | None = None,
                        layered_captions: bool = False,
                        obstacles_path: str | None = None,
                        preflight_mode: str = "fix") -> dict:
    """تصدير = تشغيل الخط + (كابشن كلمة/مقسّم اختياريًا) + proof كاملة."""
    opts = normalize_export_options(
        chunked, word_captions, words_path, chunk_seconds, workers,
        preset, crf, align_script_path=align_script_path,
        layered_captions=layered_captions, obstacles_path=obstacles_path)
    out_dir = os.path.abspath(out_dir)
    summary = run_project_file(project_path, out_dir, base_dir,
                               preflight_mode=preflight_mode)''')

    # واجهة: أزرار + lane trackId + attachDragX + سكربت
    snippet = open(os.path.join(ROUND, "أ", "واجهة-سحب-بين-المسارات.html"),
                   encoding="utf-8").read()
    buttons = snippet.split("<script>")[0]
    buttons = "\n".join(l for l in buttons.splitlines()
                        if not l.strip().startswith("<!--")
                        and "تُلصق" not in l)
    script = "<script>" + snippet.split("<script>", 1)[1]
    s = rep(s, '''  <button id="bRedo" class="alt">إعادة</button></div>''',
            '''  <button id="bRedo" class="alt">إعادة</button>
''' + buttons.strip() + '''</div>''')
    s = rep(s, "const lane=document.createElement('div');lane.className='lane';",
            "const lane=document.createElement('div');lane.className='lane';"
            "lane.dataset.trackId=tr.id;")
    s = rep(s, "el.append(hs,tx,he);attachDrag(el,c,lane,dur);lane.appendChild(el)}",
            "el.append(hs,tx,he);attachDragX(el,c,lane,dur);lane.appendChild(el)}")
    # خيارات واجهة: طبقي/محاذاة
    s = rep(s, '''   <small>بلا ملف كلمات: توقيت بتناسب طول الكلمة من كليبات الكابشن (معلن في النتيجة).</small>''',
'''   <small>بلا ملف كلمات: توقيت بتناسب طول الكلمة من كليبات الكابشن (معلن في النتيجة).</small><br>
   <label><input type="checkbox" id="optLayered"> كابشن طبقي قابل للإطفاء (ماستر بلا كابشن)</label>
   <input id="optAlign" placeholder="مسار سكربت لمحاذاة صوتية (اختياري)" style="width:100%;margin-top:4px">''')
    s = rep(s, """ {chunked:$('optChunked').checked,word_captions:$('optWordCap').checked,
  chunk_seconds:parseFloat($('optChunkSec').value)||6,
  words_path:$('optWords').value.trim()||null});""",
""" {chunked:$('optChunked').checked,word_captions:$('optWordCap').checked,
  chunk_seconds:parseFloat($('optChunkSec').value)||6,
  layered_captions:$('optLayered').checked,
  align_script_path:$('optAlign').value.trim()||null,
  words_path:$('optWords').value.trim()||null});""")
    s = rep(s, "load().catch(e=>show('خطأ: '+e.message));",
            script.strip().replace("</script>", "") +
            "\nload().catch(e=>show('خطأ: '+e.message));")

    # _Entry تاريخ دائم
    s = rep(s, '''        self.undo: list = []      # لقطات dict قبل كل تحرير ناجح
        self.redo: list = []

    def reload(self):
        self.project, self.kind, self.warnings = load_project(self.path)
        os.makedirs(self.out_dir, exist_ok=True)
        return self''',
'''        self.history = adv_edit_mod().PersistentHistory(self.path)

    @property
    def undo(self):               # توافق: قائمة التاريخ الدائم نفسها
        return self.history.undo

    @property
    def redo(self):
        return self.history.redo

    def reload(self):
        self.project, self.kind, self.warnings = load_project(self.path)
        self.history.load()
        if self.history.warning:
            self.warnings = list(self.warnings) + [self.history.warning]
        if not self.history.matches(self.project.to_dict()):
            self.warnings = list(self.warnings) + [
                "ملف المشروع تغيّر خارج البرنامج منذ آخر تحرير — "
                "undo الدائم قد لا يطابق الحالة"]
        os.makedirs(self.out_dir, exist_ok=True)
        return self''')
    s = rep(s, '''                     "can_undo": bool(self._e.undo),
                     "can_redo": bool(self._e.redo),''',
'''                     "can_undo": self._e.history.can_undo,
                     "can_redo": self._e.history.can_redo,''')
    s = rep(s, '''        entry = self._e
        entry.undo.append(before)
        del entry.undo[:-UNDO_CAP]
        entry.redo.clear()
        entry.kind, entry.warnings = "موحّد", []
        return {"ok": True, "op": op, **detail,
                "saved": self.project_path, "backup": self.backup_path,
                "can_undo": True, "can_redo": False,''',
'''        entry = self._e
        entry.history.push(before, after=self.project.to_dict())
        entry.kind, entry.warnings = "موحّد", []
        return {"ok": True, "op": op, **detail,
                "saved": self.project_path, "backup": self.backup_path,
                "can_undo": entry.history.can_undo,
                "can_redo": entry.history.can_redo,''')

    # edit: undo/redo دائم بترتيب ذرّي + عمليات جديدة + قيد مسار add_clip
    s = rep(s, '''        op = str(body.get("op") or "")
        entry = self._e
        if op in ("undo", "redo"):
            stack, other = (entry.undo, entry.redo) if op == "undo" \\
                else (entry.redo, entry.undo)
            if not stack:
                raise ValueError("لا شيء للتراجع عنه" if op == "undo"
                                 else "لا شيء لإعادته")
            current = self.project.to_dict()
            target = stack.pop()
            self._restore(target)
            errors = self.project.validate()
            if errors:                       # لا يحدث عمليًا: لقطة صالحة
                self._restore(current)
                stack.append(target)
                raise ValueError("؛ ".join(errors))
            try:
                self._save_atomic()
            except Exception:
                self._restore(current)
                stack.append(target)
                raise
            other.append(current)
            return {"ok": True, "op": op, "saved": self.project_path,
                    "backup": self.backup_path,
                    "can_undo": bool(entry.undo), "can_redo": bool(entry.redo),
                    "timeline": self.timeline()}
        if op not in ("move", "trim", "reorder", "delete"):
            raise ValueError(f"عملية تحرير غير معروفة: {op!r}")''',
'''        op = str(body.get("op") or "")
        entry = self._e
        if op in ("undo", "redo"):
            hist = entry.history
            stack = hist.undo if op == "undo" else hist.redo
            if not stack:
                raise ValueError("لا شيء للتراجع عنه" if op == "undo"
                                 else "لا شيء لإعادته")
            current = self.project.to_dict()
            target = stack[-1]               # نظرة فقط: لا تقدّم قبل الحفظ
            self._restore(target)
            errors = self.project.validate()
            if errors:
                self._restore(current)
                raise ValueError("؛ ".join(errors))
            try:
                self._save_atomic()
            except Exception:
                self._restore(current)
                raise
            (hist.undo_step if op == "undo" else hist.redo_step)(current)
            return {"ok": True, "op": op, "saved": self.project_path,
                    "backup": self.backup_path,
                    "can_undo": hist.can_undo, "can_redo": hist.can_redo,
                    "timeline": self.timeline()}
        if op not in ("move", "trim", "reorder", "delete",
                      "split", "add_clip", "caption_text", "move_track"):
            raise ValueError(f"عملية تحرير غير معروفة: {op!r}")
        if op == "add_clip":                 # مصدر محلي داخل الاستوديو/المشروع
            src = str(body.get("source") or "")
            cand = src if os.path.isabs(src) else os.path.join(self.base_dir, src)
            cand = os.path.abspath(cand)
            roots = [os.path.abspath(r) for r in
                     (STUDIO, self.base_dir, self.out_dir)]
            if not any(cand == r or cand.startswith(r + os.sep) for r in roots):
                raise ValueError("source خارج الاستوديو/المشروع مرفوض")''')
    s = rep(s, '''    def _apply(self, op: str, body: dict) -> dict:
        if op == "reorder" and body.get("order") is not None:''',
'''    def _apply(self, op: str, body: dict) -> dict:
        if op in adv_edit_mod().OPS:
            return adv_edit_mod().apply_edit_op(
                self.project, body, base_dir=self.base_dir,
                clip_factory=runner().schema.hier.Clip)
        if op == "reorder" and body.get("order") is not None:''')

    # HTTP export: تمرير align/layered مع قيد مسارات
    s = rep(s, '''                        return self._json(export_project_file(
                            state.project_path, state.out_dir, state.base_dir,
                            chunked=bool(body.get("chunked")),
                            word_captions=bool(body.get("word_captions")),
                            words_path=words_path,''',
'''                        align_path = body.get("align_script_path") or None
                        if align_path:
                            ap_ = os.path.abspath(str(align_path))
                            roots = [os.path.abspath(r) for r in
                                     (STUDIO, state.base_dir, state.out_dir)]
                            if not any(ap_ == r or ap_.startswith(r + os.sep)
                                       for r in roots):
                                raise ValueError(
                                    "align_script_path خارج الاستوديو/المشروع مرفوض")
                            align_path = ap_
                        return self._json(export_project_file(
                            state.project_path, state.out_dir, state.base_dir,
                            chunked=bool(body.get("chunked")),
                            word_captions=bool(body.get("word_captions")),
                            words_path=words_path,
                            align_script_path=align_path,
                            layered_captions=bool(body.get("layered_captions")),''')

    # CLI: preflight/align/layered/obstacles + فحص يعرض preflight + حجب
    s = rep(s, '''        p.add_argument("--base", default=None, help="مجلد مصادر المشروع")
        if name == "تصدير":''',
'''        p.add_argument("--base", default=None, help="مجلد مصادر المشروع")
        p.add_argument("--preflight", default="fix",
                       choices=["fix", "block", "report"],
                       help="فحص سقوط السرد قبل الرندر")
        if name == "تصدير":''')
    s = rep(s, '''            p.add_argument("--words", default=None,
                           help="ملف كلمات موقوتة JSON (يُفعّل كابشن الكلمة)")''',
'''            p.add_argument("--words", default=None,
                           help="ملف كلمات موقوتة JSON (يُفعّل كابشن الكلمة)")
            p.add_argument("--align-script", default=None,
                           help="نص سكربت لمحاذاة صوتية بالطاقة/الصمت "
                                "(كلمات تفريغ موقوتة أقوى عند توفرها)")
            p.add_argument("--layered-captions", action="store_true",
                           help="ماستر بلا كابشن + نسخة كابشن طبقي + جانبيات")
            p.add_argument("--obstacles", default=None,
                           help="JSON عوائق [{name,start,end,box:[x,y,w,h]}]")''')
    s = rep(s, '''            view.update({"source_kind": kind, "convert_warnings": warnings})
            _print(view)
            return 1 if view["validation_errors"] else 0''',
'''            view.update({"source_kind": kind, "convert_warnings": warnings})
            view["preflight"] = fix_audio_caption_mod() \\
                .analyze_narration_drop_risk(
                    project,
                    base_dir=os.path.dirname(os.path.abspath(args.project)))
            _print(view)
            return 1 if (view["validation_errors"]
                         or view["preflight"].get("narration_drop_risk")) else 0''')
    s = rep(s, '''            summary = run_project_file(args.project, args.out, args.base)''',
'''            summary = run_project_file(args.project, args.out, args.base,
                                       preflight_mode=args.preflight)''')
    s = rep(s, '''                words_path=args.words, chunk_seconds=args.chunk_seconds,
                workers=args.workers, preset=args.preset, crf=args.crf)''',
'''                words_path=args.words, chunk_seconds=args.chunk_seconds,
                workers=args.workers, preset=args.preset, crf=args.crf,
                align_script_path=args.align_script,
                layered_captions=args.layered_captions,
                obstacles_path=args.obstacles,
                preflight_mode=args.preflight)''')
    s = rep(s, '''    except (FileNotFoundError, ValueError, ImportError) as e:''',
'''    except fix_audio_caption_mod().NarrationDropBlocked as e:
        _print({"ok": False, "blocked": True, "preflight": e.report})
        return 1
    except (FileNotFoundError, ValueError, ImportError) as e:''')
    open(PROG, "w", encoding="utf-8").write(s)
    print("برنامج.py دُمج")

q = open(QUAL, encoding="utf-8").read()
if "fix_q67" in q:
    print("جودة مدمجة سابقًا")
else:
    q = rep(q, 'rubric = _load("روبريك_Q", "قياس-روبريك-فريمات.py")',
            'rubric = _load("روبريك_Q", "قياس-روبريك-فريمات.py")\n'
            'fix_q67 = _load("إصلاح_Q67", "إصلاح-Q6-Q7.py")')
    q = rep(q, "def measure_quality(path, expect_caption=True):",
            "def measure_quality(path, expect_caption=True,\n"
            "                    expect_zoom=None, caption_band=None):")
    q = re.sub(r"    # Q6 زوم\n.*?    gates = \[q1, q2, q3, q4, q5, q6, q7\]",
               "    # Q6 زوم (مصلح: غياب غير مطلوب لا يُعاقب، ضار واثق يُعاقب)\n"
               "    zoom = estimate_zoom(gray, rgb_fps)\n"
               "    q6 = fix_q67.gate_q6(zoom, expect_zoom=expect_zoom)\n\n"
               "    # Q7 كابشن آمن (مصلح: منطقة الكابشن فقط، محتوى الهامش معلومة)\n"
               "    q7 = fix_q67.gate_q7(gray, vertical=vertical,\n"
               "                         expect_caption=expect_caption,\n"
               "                         caption_band=caption_band)\n\n"
               "    gates = [q1, q2, q3, q4, q5, q6, q7]",
               q, flags=re.S)
    assert "fix_q67.gate_q6" in q and "bottom_margin_edge" not in q.split("gates =")[0].split("# Q7")[-1]
    q = rep(q, '''    ap.add_argument("--no-caption", action="store_true")''',
'''    ap.add_argument("--no-caption", action="store_true")
    ap.add_argument("--expect-zoom", action="store_true",
                    help="زوم مطلوب: غيابه فشل")
    ap.add_argument("--caption-band",
                    help="top,bottom كسور ارتفاع معلنة لمنطقة الكابشن")''')
    q = rep(q, "        rep = measure_quality(a.video, expect_caption=not a.no_caption)",
'''        band = (tuple(float(x) for x in a.caption_band.split(","))
                if a.caption_band else None)
        rep = measure_quality(a.video, expect_caption=not a.no_caption,
                              expect_zoom=True if a.expect_zoom else None,
                              caption_band=band)''')
    open(QUAL, "w", encoding="utf-8").write(q)
    print("جودة-Q1-Q7 دُمجت")
print("تم")
