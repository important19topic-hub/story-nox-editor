#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مشغّل موحد — خارطة بناء أ، المراحل 0–3 فقط
=============================================
يدمج دون تعديل أي ملف قائم:
- نواة-البرنامج.py + موصلات.py/موصلات.json (البناء القائم)
- تحسين-مكتبة/أ: نموذج متعدد المسارات + طبقة موصلات + سجل تكرارات
- تحسين-مكتبة/ب: بوابة جودة + مزامنة صوتية + خارطة طريق + تدقيق واجهة
- تحسين-مكتبة/ج: senior_motion + house_rules + team + meta

قاعدة الخارطة: لا مرحلة قبل Definition of Done لما قبلها. run_stage(n)
يرفض البدء إن لم تُسجَّل المرحلة n-1 ناجحة في حالة-المراحل.json،
وrun_all ينفّذ بالتتابع ويتوقف عند أول فشل.
لا ثري دي، لا نشر، لا استهلاك مدفوع: المدفوع محظور بلا إذن صريح لكل
استدعاء، وحتى مع الإذن لا تنفيذ خارجي هنا (بوابة قرار فقط كما في القائم).

استعمال:
  python3 مشغّل-موحد.py --all        # 0 ثم 1 ثم 2 ثم 3، توقف عند فشل
  python3 مشغّل-موحد.py --stage 2    # يرفض إن لم تنجح 1 قبلها
  python3 مشغّل-موحد.py --status
  python3 مشغّل-موحد.py --describe   # جرد الطبقات المدمجة
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))          # استوديو-الإنتاج/
LAYERS = os.path.join(STUDIO, "تحسين-مكتبة")
SAMPLES = os.path.join(HERE, "عينات")
STATE_PATH = os.path.join(HERE, "حالة-المراحل.json")


def _load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _now() -> str:
    return datetime.now(ZoneInfo("Asia/Riyadh")).isoformat(timespec="seconds")


class StageGateError(RuntimeError):
    """محاولة بدء مرحلة قبل نجاح تعريف إنجاز سابقتها."""


# ------------------------------------------------------------------ المشغّل
class UnifiedStudio:
    """واجهة واحدة فوق كل الطبقات؛ الكتابة كلها داخل مجلد خارطة-بناء/أ/."""

    def __init__(self, workdir: str = SAMPLES):
        self.workdir = workdir
        os.makedirs(workdir, exist_ok=True)
        self.core = _load("خارطة_أ_نواة", os.path.join(STUDIO, "نواة-البرنامج.py"))
        self.legacy_conn = _load("خارطة_أ_موصلات_قائمة",
                                 os.path.join(STUDIO, "موصلات.py"))
        self.model = _load("خارطة_أ_نموذج",
                           os.path.join(LAYERS, "أ", "نموذج-متعدد-المسارات.py"))
        self.conn_layer = _load("خارطة_أ_طبقة_موصلات",
                                os.path.join(LAYERS, "أ", "طبقة-موصلات.py"))
        self.iterations = _load("خارطة_أ_تكرارات",
                                os.path.join(LAYERS, "أ", "سجل-تكرارات.py"))
        self.quality = _load("خارطة_أ_بوابة_جودة",
                             os.path.join(LAYERS, "ب", "بوابة-جودة.py"))
        self.sync_mod = _load("خارطة_أ_مزامنة",
                              os.path.join(LAYERS, "ب", "مزامنة-صوتية.py"))
        self.roadmap_mod = _load("خارطة_أ_خارطة_ب",
                                 os.path.join(LAYERS, "ب", "خارطة-طريق.py"))
        self.audit_mod = _load("خارطة_أ_تدقيق_ب",
                               os.path.join(LAYERS, "ب", "تدقيق-واجهة.py"))
        self.motion = _load("خارطة_أ_senior_motion",
                            os.path.join(LAYERS, "ج", "senior_motion.py"))
        self.house = _load("خارطة_أ_house_rules",
                           os.path.join(LAYERS, "ج", "house_rules.py"))
        self.team_mod = _load("خارطة_أ_team",
                              os.path.join(LAYERS, "ج", "team.py"))
        self.meta = _load("خارطة_أ_meta", os.path.join(LAYERS, "ج", "meta.py"))
        # سجلات الطبقات تُكتب في مجلدنا لا في مجلداتها القائمة
        self.house_ledger = os.path.join(workdir, "قواعد-منزل-مشغّل.json")
        self.meta_log = os.path.join(workdir, "سجل-تحسين-ذاتي-مشغّل.json")
        self.iteration_log = self.iterations.IterationLog(
            os.path.join(workdir, "سجل-تكرارات-مشغّل.jsonl"))
        self.registry = self._build_registry()

    # ------------------------------------------------ موصلات حقيقية محلية
    def _build_registry(self):
        layer, studio = self.conn_layer, self

        class LocalRenderConnector(layer.Connector):
            """موصل رندر حقيقي محلي: مشروع هرمي → MP4 بـffmpeg."""
            name = "local_render"
            auth = "local"
            input_schema = {"project": "dict", "out": "str", "base_dir": "str?"}
            output_schema = {"out": "str", "actual_duration_s": "number"}
            failure_modes = ("invalid_input", "missing_input",
                             "connector_error", "timeout")
            fallback = "رندر مباشر بنموذج-متعدد-المسارات.render"

            def _run(self, payload):
                project = studio.model.Project.from_dict(payload["project"])
                return studio.model.render(project, payload["out"],
                                           payload.get("base_dir"))

        class LocalLoudnessConnector(layer.Connector):
            """موصل قياس علو حقيقي محلي فوق بوابة جودة ب."""
            name = "local_loudness"
            auth = "local"
            input_schema = {"path": "str"}
            output_schema = {"LUFS": "number"}
            failure_modes = ("invalid_input", "missing_input", "connector_error")
            fallback = "قياس loudnorm يدوي بـffmpeg"

            def _run(self, payload):
                if not os.path.isfile(payload["path"]):
                    raise FileNotFoundError(f"ملف غير موجود: {payload['path']}")
                loud = studio.quality.measure_lufs(payload["path"])
                if not loud or loud["LUFS"] is None:
                    raise RuntimeError("تعذر قياس LUFS (صمت؟)")
                return loud

        reg = layer.default_registry()   # probe محلي + مدفوعان عبر البوابة
        reg.register("render", LocalRenderConnector())
        reg.register("loudness", LocalLoudnessConnector())
        return reg

    def describe(self) -> dict:
        return {
            "نواة": {"ملف": "نواة-البرنامج.py",
                     "مراحل_خط": list(self.core.STAGE_KEYS),
                     "أدوار": sorted(self.core.ROLES)},
            "موصلات_قائمة": self.legacy_conn.status(),
            "طبقة_أ": ["نموذج هرمي Project→Timeline→Tracks→Clips + رندر تركيبي",
                       "طبقة موصلات تنفيذية فوق بوابة المدفوع",
                       "سجل تكرارات بمعايير مقاسة"],
            "طبقة_ب": ["بوابة جودة LUFS+جرافيك ثابت", "مزامنة GCC-PHAT",
                       "خارطة طريق مرتبة", "تدقيق واجهة"],
            "طبقة_ج": ["senior_motion: easing/كاميرا/استمرارية/روبريك",
                       "house_rules: استشارة قبل المشروع وتحديث بعد التصدير",
                       "team: توزيع وتسليم واعتماد محجوب عند نقص",
                       "meta: تحسين ذاتي بعد كل مهمة"],
            "موصلات_مسجلة": self.registry.describe_all(),
            "حدود": ["لا ثري دي", "لا نشر", "لا مدفوع بلا إذن لكل استدعاء",
                     "مسار كابشن نصي في النموذج لا يُرندر بعد (يُتخطى)"],
        }

    # ------------------------------------------------ عمليات تايملاين
    def move_clip(self, project, clip_id: str, new_start: float):
        found = project.timeline.find_clip(clip_id)
        if not found:
            raise KeyError(f"كليب غير موجود: {clip_id}")
        found[1].timeline_start = float(new_start)
        return found[1]

    def set_track_z(self, project, track_id: str, z_order: int):
        for tr in project.timeline.tracks:
            if tr.id == track_id:
                tr.z_order = int(z_order)
                return tr
        raise KeyError(f"مسار غير موجود: {track_id}")

    def reorder_track_clips(self, project, track_id: str, ordered_ids: list):
        for tr in project.timeline.tracks:
            if tr.id == track_id:
                by_id = {c.id: c for c in tr.clips}
                if set(ordered_ids) != set(by_id):
                    raise ValueError("إعادة الترتيب يجب أن تشمل كل كليبات المسار مرة واحدة")
                tr.clips = [by_id[i] for i in ordered_ids]
                return tr
        raise KeyError(f"مسار غير موجود: {track_id}")

    def reorder_tracks(self, project, ordered_ids: list):
        by_id = {t.id: t for t in project.timeline.tracks}
        if set(ordered_ids) != set(by_id):
            raise ValueError("إعادة ترتيب المسارات يجب أن تشملها كلها مرة واحدة")
        project.timeline.tracks = [by_id[i] for i in ordered_ids]
        return project

    # ------------------------------------------------ توليد عينات محلية
    def _ffmpeg(self, args: list):
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", *args],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(f"ffmpeg فشل: {r.stderr.strip()[-400:]}")

    def make_source_clip(self, path, seconds=4.0, size="640x360", fps=24,
                         tone_hz=440, volume=0.25, pattern="testsrc2"):
        self._ffmpeg(["-f", "lavfi", "-t", str(seconds),
                      "-i", f"{pattern}=s={size}:r={fps}",
                      "-f", "lavfi", "-t", str(seconds),
                      "-i", f"sine=frequency={tone_hz}:sample_rate=48000",
                      "-filter:a", f"volume={volume}",
                      "-c:v", "libx264", "-preset", "veryfast",
                      "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path])
        return path

    def make_color_clip(self, path, color, seconds=3.0, size="640x360", fps=24):
        self._ffmpeg(["-f", "lavfi", "-t", str(seconds),
                      "-i", f"color=c={color}:s={size}:r={fps}",
                      "-c:v", "libx264", "-preset", "veryfast",
                      "-pix_fmt", "yuv420p", path])
        return path

    def make_color_image(self, path, color, size="320x180"):
        self._ffmpeg(["-f", "lavfi", "-i", f"color=c={color}:s={size}",
                      "-frames:v", "1", path])
        return path

    def make_tone_wav(self, path, hz, seconds=4.0, volume=0.2):
        self._ffmpeg(["-f", "lavfi", "-t", str(seconds),
                      "-i", f"sine=frequency={hz}:sample_rate=48000",
                      "-filter:a", f"volume={volume}", path])
        return path

    def frame_pixel(self, video, t, xy_ratio=(0.5, 0.5)):
        """لون بكسل عند لحظة وموضع نسبي — إثبات تراكب بصري لا وصفي."""
        from PIL import Image
        png = os.path.join(self.workdir, f"_إطار-{os.path.basename(video)}-{t}.png")
        self._ffmpeg(["-ss", str(t), "-i", video, "-frames:v", "1", png])
        img = Image.open(png).convert("RGB")
        x = min(img.width - 1, int(img.width * xy_ratio[0]))
        y = min(img.height - 1, int(img.height * xy_ratio[1]))
        return img.getpixel((x, y)), png

    def probe(self, path) -> dict:
        r = self.registry.execute("probe", {"path": path})
        if not r.ok:
            raise RuntimeError(f"probe فشل: {r.error}")
        return r.output


# ------------------------------------------------------------------ فحوص
class Checks:
    def __init__(self):
        self.items = []

    def check(self, name, ok, detail=""):
        self.items.append({"فحص": name, "ناجح": bool(ok), "تفصيل": str(detail)})
        return bool(ok)

    @property
    def passed(self):
        return all(i["ناجح"] for i in self.items) and bool(self.items)


def _dominant(pixel) -> str:
    r, g, b = pixel
    if r > 150 and g > 150 and b < 110:
        return "yellow"
    return ("red", "green", "blue")[max(range(3), key=lambda i: pixel[i])]


# ------------------------------------------------------------------ مرحلة 0
def stage0(st: UnifiedStudio) -> dict:
    """نموذج بيانات وملف مشروع: حفظ/تحميل بلا فقد."""
    c, m = Checks(), st.model
    project = m.Project(
        name="مشروع مرحلة صفر — لا تفتح الباب",
        timeline=m.Timeline(width=720, height=1280, fps=30, tracks=[
            m.Track("رئيسي", "video", 0, clips=[
                m.Clip("ك1", "video", "خام/راوي.mp4", timeline_start=0.0,
                       source_in=1.25, source_out=9.5, opacity=0.85,
                       gain_db=-3.5, scale=0.5),
                m.Clip("ك2", "image", "أصول/باب.png", timeline_start=9.5,
                       duration=2.123456, opacity=1.0, scale=1.0)]),
            m.Track("بي-رول", "video", 10, hidden=True, clips=[
                m.Clip("ك3", "video", "أصول/ممر.mp4", timeline_start=2.0,
                       source_in=0.5, duration=3.0)]),
            m.Track("صوت", "audio", 0, muted=True, clips=[
                m.Clip("ك4", "audio", "أصول/ضربة.wav", timeline_start=4.75,
                       source_in=0.0, source_out=1.5, gain_db=6.25)]),
            m.Track("كابشن", "caption", 20, clips=[
                m.Clip("ك5", "text", "", timeline_start=1.0, duration=2.0,
                       text="من الذي خرج تلك الليلة؟")]),
        ]))
    path = os.path.join(st.workdir, "مرحلة0-مشروع.json")
    project.save(path)
    loaded = m.Project.load(path)
    c.check("حفظ/تحميل بلا فقد (dict متطابق)", loaded.to_dict() == project.to_dict())
    path2 = os.path.join(st.workdir, "مرحلة0-مشروع-ثانٍ.json")
    loaded.save(path2)
    with open(path, "rb") as _f2_file:
        with open(path2, "rb") as _f2_file_2:
            c.check("حفظ ثانٍ بايتات متطابقة (ثبات التسلسل)",
                        _f2_file.read() == _f2_file_2.read())
    c.check("لا ملف مؤقت متبقٍ بعد الحفظ الذرّي",
            not os.path.exists(path + ".tmp"))
    with open(path, encoding="utf-8") as _f2_file:
        raw = _f2_file.read()
    c.check("العربية محفوظة نصًا لا هروبًا", "لا تفتح الباب" in raw and "\\u" not in raw)
    c.check("الأعداد الدقيقة محفوظة", loaded.timeline.tracks[0].clips[1].duration == 2.123456
            and loaded.timeline.tracks[2].clips[0].gain_db == 6.25)
    c.check("أعلام muted/hidden محفوظة",
            loaded.timeline.tracks[1].hidden and loaded.timeline.tracks[2].muted)

    bad = copy.deepcopy(project.to_dict()); bad["حقل_غريب"] = 1
    try:
        m.Project.from_dict(bad); c.check("حقل غير معروف يُرفض", False)
    except ValueError:
        c.check("حقل غير معروف يُرفض", True)
    dup = copy.deepcopy(project); dup.timeline.tracks[0].clips[1].id = "ك1"
    c.check("معرّف مكرر يُكشف بالتحقق", bool(dup.validate()), dup.validate())
    wrong = copy.deepcopy(project)
    wrong.timeline.tracks[0].clips.append(
        m.Clip("ك9", "audio", "x.wav", duration=1.0))
    c.check("صوت على مسار فيديو يُكشف", bool(wrong.validate()))
    try:
        dup.save(os.path.join(st.workdir, "مرحلة0-فاسد.json"))
        c.check("حفظ مشروع غير صالح يُرفض", False)
    except ValueError:
        c.check("حفظ مشروع غير صالح يُرفض", True)
    corrupt = os.path.join(st.workdir, "مرحلة0-تالف.json")
    with open(corrupt, "w", encoding="utf-8") as _f2_file:
        _f2_file.write("{ليس json")
    try:
        m.Project.load(corrupt); c.check("JSON تالف يفشل بوضوح لا بصمت", False)
    except Exception as e:
        c.check("JSON تالف يفشل بوضوح لا بصمت", True, type(e).__name__)

    # النواة القائمة + الترحيل منها بلا فقد
    legacy = st.core.Project.from_dict({
        "name": "قديم", "style": "horror_cold",
        "clips": [{"path": "أ.mp4", "start": 0.0, "end": 4.0, "role": "main"},
                  {"path": "ب.mp4", "start": 1.0, "end": 3.0, "role": "main"},
                  {"path": "ج.wav", "start": 0.0, "end": 2.0, "role": "voice"}],
        "captions": {"max_words": 3}, "audio": {"target_lufs": -16.0},
        "notes": [{"time": 1.5, "text": "ملاحظة"}], "export": {"targets": ["draft"]}})
    legacy_path = os.path.join(st.workdir, "مرحلة0-مشروع-نواة.json")
    legacy.save(legacy_path)
    c.check("مشروع النواة القائم round-trip بلا فقد",
            st.core.Project.load(legacy_path).to_dict() == legacy.to_dict())
    migrated = m.من_المشروع_القديم(legacy.to_dict())
    main = [t for t in migrated.timeline.tracks if t.id == "رئيسي"][0]
    c.check("ترحيل النواة→هرمي يحفظ الكليبات والتسلسل",
            len(main.clips) == 2 and main.clips[1].timeline_start == 4.0
            and migrated.validate() == [], migrated.validate())
    return {"مرحلة": 0, "عنوان": "نموذج بيانات وملف مشروع",
            "definition_of_done": "حفظ/تحميل بلا فقد + رفض الفاسد + ترحيل القائم",
            "فحوص": c.items, "ناجحة": c.passed,
            "عينات": [path, legacy_path]}


# ------------------------------------------------------------------ مرحلة 1
def stage1(st: UnifiedStudio) -> dict:
    """تايملاين أساسي وتصدير كليب واحد من الاستيراد للتصدير."""
    c, m = Checks(), st.model
    src = os.path.join(st.workdir, "مرحلة1-مصدر.mp4")
    st.make_source_clip(src, seconds=4.0, volume=2.0)
    imported = st.probe(src)   # الاستيراد عبر موصل probe الحقيقي
    c.check("استيراد: probe يقرأ المصدر", abs(imported["duration_s"] - 4.0) < 0.2,
            imported)
    consult = st.house.consult(
        {"types": ["مونتاج", "تصدير"], "styles": 1, "proof_verdict": "pass"},
        path=st.house_ledger)
    c.check("استشارة قواعد المنزل (ج) قبل البدء بلا مخالفات",
            consult["مسموح_بالبدء"], consult)
    project = m.Project(name="مرحلة1-كليب-واحد", timeline=m.Timeline(
        width=640, height=360, fps=24, tracks=[
            m.Track("رئيسي", "video", 0, clips=[
                m.Clip("وحيد", "video", src, timeline_start=0.0,
                       source_in=0.5, source_out=3.5)])]))
    # ملاحظة: صوت الكليب نفسه لا يدخل الرندر التركيبي (مسار صوت مستقل)؛
    # نضيف مسار صوت من نفس المصدر حتى يكون التصدير كاملًا صورةً وصوتًا.
    project.timeline.tracks.append(m.Track("صوت-المصدر", "audio", 0, clips=[
        m.Clip("وحيد-صوت", "audio", src, timeline_start=0.0,
               source_in=0.5, source_out=3.5)]))
    proj_path = os.path.join(st.workdir, "مرحلة1-مشروع.json")
    project.save(proj_path)
    reloaded = m.Project.load(proj_path)
    c.check("المشروع يُحفظ ويُفتح قبل التصدير بلا فقد",
            reloaded.to_dict() == project.to_dict())
    out = os.path.join(st.workdir, "مرحلة1-تصدير.mp4")
    result = st.registry.execute("render", {"project": reloaded.to_dict(),
                                            "out": out})
    c.check("تصدير عبر موصل الرندر المحلي", result.ok, result.error)
    info = st.probe(out)
    streams = {(s["codec_type"], s["codec_name"]) for s in info["streams"]}
    dims = [(s.get("width"), s.get("height")) for s in info["streams"]
            if s["codec_type"] == "video"]
    c.check("مدة التصدير = القص المطلوب 3ث", abs(info["duration_s"] - 3.0) < 0.2,
            info["duration_s"])
    c.check("المقاس والكو덱ات صحيحة", dims == [(640, 360)]
            and ("video", "h264") in streams and ("audio", "aac") in streams,
            streams)
    pixel, frame = st.frame_pixel(out, 1.5, (0.5, 0.5))
    c.check("إطار التصدير غير أسود (محتوى فعلي)", sum(pixel) > 60, pixel)
    gate = st.quality.gate(video=out)
    c.check("بوابة جودة ب: pass كامل (LUFS/تجميد)", gate["حكم"] == "pass", gate)
    loud = st.registry.execute("loudness", {"path": out})
    c.check("موصل العلو المحلي يقيس التصدير", loud.ok, loud.output)
    criteria = st.iterations.Criteria(duration_s=3.0, duration_tol_s=0.35,
                                      width=640, height=360,
                                      require_audio=True)
    entry = st.iteration_log.record("مرحلة1-كليب-واحد", out, criteria,
                                    note="خارطة بناء أ")
    c.check("سجل تكرارات أ يقيس الناتج بمعايير معلنة",
            entry["ok"], entry["checks"])
    rubric = st.motion.evaluate_shot("لقطة مرحلة1", {
        "تكوين": 8, "حركة_وكاميرا": 7, "استمرارية": 8,
        "نص_وقراءة": 7, "صوت_ومزامنة": 7, "وحدة_ستايل": 8})
    mgr = st.team_mod.Manager()
    mgr.assign("مرحلة1", "مونتاج كليب واحد ومراجعة proof")
    roles = mgr.tasks["مرحلة1"]["أدوار"]
    mgr.handoff("مرحلة1", roles[0], roles[-1], out)
    approval = mgr.approve_final("مرحلة1", "pass", rubric["درجة_من_10"],
                                 house_violations=len(consult["مخالفات"]))
    c.check("فريق ج: توزيع+تسليم+اعتماد (دوران فأكثر، لقطة ≥6)",
            approval["اعتماد"], approval)
    return {"مرحلة": 1, "عنوان": "تايملاين أساسي وتصدير كليب واحد",
            "definition_of_done": "استيراد→قص→حفظ→تصدير→فحص آلي بلا فشل",
            "فحوص": c.items, "ناجحة": c.passed,
            "عينات": [src, proj_path, out, frame],
            "قياسات": {"probe": info, "بوابة_جودة": gate, "علو": loud.output}}


# ------------------------------------------------------------------ مرحلة 2
def stage2(st: UnifiedStudio) -> dict:
    """تعدد كليبات/مسارات: 5+ كليبات، 3 مسارات، تراكب صحيح، إعادة ترتيب بلا فساد."""
    c, m = Checks(), st.model
    w = st.workdir
    blue = st.make_color_clip(os.path.join(w, "مرحلة2-أزرق.mp4"), "0x0000FF", 3.0)
    green = st.make_color_clip(os.path.join(w, "مرحلة2-أخضر.mp4"), "0x00FF00", 3.0)
    red_img = st.make_color_image(os.path.join(w, "مرحلة2-أحمر.png"), "0xFF0000")
    yellow_img = st.make_color_image(os.path.join(w, "مرحلة2-أصفر.png"), "0xFFFF00")
    tone1 = st.make_tone_wav(os.path.join(w, "مرحلة2-نغمة330.wav"), 330, 4.0, volume=2.0)
    tone2 = st.make_tone_wav(os.path.join(w, "مرحلة2-نغمة660.wav"), 660, 4.0, volume=2.0)
    project = m.Project(name="مرحلة2-متعدد", timeline=m.Timeline(
        width=640, height=360, fps=24, tracks=[
            m.Track("أساس", "video", 0, clips=[
                m.Clip("أزرق", "video", blue, timeline_start=0.0, duration=3.0),
                m.Clip("أخضر", "video", green, timeline_start=3.0, duration=3.0)]),
            m.Track("تراكب", "video", 10, clips=[
                m.Clip("أحمر", "image", red_img, timeline_start=1.0,
                       duration=3.0, scale=0.5),
                m.Clip("أصفر", "image", yellow_img, timeline_start=4.5,
                       duration=1.5, scale=0.5)]),
            m.Track("صوت", "audio", 0, clips=[
                m.Clip("نغمة1", "audio", tone1, timeline_start=0.0, duration=4.0, gain_db=-3.0),
                m.Clip("نغمة2", "audio", tone2, timeline_start=2.0, duration=4.0, gain_db=-3.0)]),
        ]))
    n_clips = sum(len(t.clips) for t in project.timeline.tracks)
    c.check("5+ كليبات على 3 مسارات", n_clips >= 5
            and len(project.timeline.tracks) == 3, f"{n_clips} كليب")
    c.check("المشروع صالح بنيويًا", project.validate() == [], project.validate())
    at2 = [(t.id, cl.id) for t, cl in project.timeline.clips_at(2.0)]
    c.check("عند 2ث: أساس+تراكب+صوتان نشطة بترتيب z",
            at2 == [("أساس", "أزرق"), ("صوت", "نغمة1"), ("صوت", "نغمة2"),
                    ("تراكب", "أحمر")] or
            [x[1] for x in at2] == ["أزرق", "نغمة1", "نغمة2", "أحمر"], at2)
    audio_track = project.timeline.tracks[2]
    c.check("تداخل الصوتين محسوب (2ث)",
            audio_track.overlaps() == [("نغمة1", "نغمة2", 2.0)],
            audio_track.overlaps())
    proj_path = os.path.join(w, "مرحلة2-مشروع.json")
    project.save(proj_path)
    out = os.path.join(w, "مرحلة2-تراكب.mp4")
    result = st.registry.execute("render", {"project": project.to_dict(), "out": out})
    c.check("رندر التركيب نجح", result.ok, result.error)
    info = st.probe(out)
    c.check("مدة الناتج 6ث (أطول نهاية)", abs(info["duration_s"] - 6.0) < 0.25,
            info["duration_s"])
    center2, f2 = st.frame_pixel(out, 2.0, (0.5, 0.5))
    corner2, _ = st.frame_pixel(out, 2.0, (0.05, 0.05))
    c.check("تراكب صحيح عند 2ث: المنتصف أحمر والزاوية زرقاء",
            _dominant(center2) == "red" and _dominant(corner2) == "blue",
            (center2, corner2))
    center5, f5 = st.frame_pixel(out, 5.0, (0.5, 0.5))
    corner5, _ = st.frame_pixel(out, 5.0, (0.05, 0.05))
    c.check("تراكب صحيح عند 5ث: المنتصف أصفر والزاوية خضراء",
            _dominant(center5) == "yellow" and _dominant(corner5) == "green",
            (center5, corner5))
    loud = st.registry.execute("loudness", {"path": out})
    c.check("الصوتان المتراكبان مسموعان في الناتج (LUFS مقاس)",
            loud.ok and loud.output["LUFS"] > -40, loud.output)

    # إعادة ترتيب: قلب z + عكس قائمة كليبات الأساس + نقل الأصفر، ثم رندر
    reordered = copy.deepcopy(project)
    st.set_track_z(reordered, "تراكب", -10)          # التراكب صار تحت الأساس
    st.reorder_track_clips(reordered, "أساس", ["أخضر", "أزرق"])
    st.move_clip(reordered, "أصفر", 0.5)
    st.reorder_tracks(reordered, ["صوت", "تراكب", "أساس"])
    c.check("بعد إعادة الترتيب المشروع ما زال صالحًا",
            reordered.validate() == [], reordered.validate())
    re_path = os.path.join(w, "مرحلة2-مشروع-معاد-ترتيبه.json")
    reordered.save(re_path)
    c.check("المشروع المعاد ترتيبه round-trip بلا فقد",
            m.Project.load(re_path).to_dict() == reordered.to_dict())
    out2 = os.path.join(w, "مرحلة2-بعد-إعادة-الترتيب.mp4")
    result2 = st.registry.execute("render",
                                  {"project": reordered.to_dict(), "out": out2})
    center2b, f2b = st.frame_pixel(out2, 2.0, (0.5, 0.5))
    c.check("قلب z غيّر الناتج فعلًا: المنتصف صار أزرق (الأساس فوق)",
            result2.ok and _dominant(center2b) == "blue", center2b)
    try:
        st.reorder_track_clips(reordered, "أساس", ["أزرق"])
        c.check("إعادة ترتيب ناقصة تُرفض لا تفسد", False)
    except ValueError:
        c.check("إعادة ترتيب ناقصة تُرفض لا تفسد", True)
    pruned = copy.deepcopy(project)
    removed_clip = pruned.timeline.remove_clip("أصفر")
    removed_track = pruned.timeline.remove_track("صوت")
    c.check("حذف كليب/مسار لا يكسر البنية",
            removed_clip and removed_track and pruned.validate() == [])
    gate = st.quality.gate(video=out)
    c.check("بوابة جودة ب على ناتج التراكب: pass كامل", gate["حكم"] == "pass", gate)
    return {"مرحلة": 2, "عنوان": "تعدد كليبات ومسارات وتراكب وإعادة ترتيب",
            "definition_of_done": "6 كليبات/3 مسارات، تراكب مثبت بالبكسل، "
                                  "إعادة ترتيب تغيّر الناتج بلا فساد",
            "فحوص": c.items, "ناجحة": c.passed,
            "عينات": [proj_path, out, re_path, out2, f2, f5, f2b],
            "قياسات": {"probe": info, "بوابة_جودة": gate}}


# ------------------------------------------------------------------ مرحلة 3
def stage3(st: UnifiedStudio) -> dict:
    """طبقة موصلات: تسجيل واستدعاء وفشل بلا انهيار، موصل حقيقي محلي،
    حظر مدفوع بلا إذن."""
    c = Checks()
    layer = st.conn_layer
    described = st.registry.describe_all()
    c.check("سجل الموصلات يصف كل موصل (name/auth/schemas/failure)",
            {"probe", "render", "loudness", "video_generation",
             "transcription"} <= set(described)
            and all(d["input_schema"] and d["failure_modes"]
                    for d in described.values()), sorted(described))

    class EchoConnector(layer.Connector):
        name = "local_echo_v1"; auth = "local"
        input_schema = {"text": "str"}; output_schema = {"echo": "str"}
        failure_modes = ("invalid_input", "connector_error")
        def _run(self, payload):
            return {"echo": payload["text"], "version": 1}

    class EchoConnectorV2(EchoConnector):
        name = "local_echo_v2"
        def _run(self, payload):
            return {"echo": payload["text"].upper(), "version": 2}

    class ExplodingConnector(layer.Connector):
        name = "local_exploding"; auth = "local"
        input_schema = {"text": "str"}; output_schema = {}
        failure_modes = ("connector_error",)
        fallback = "بديل محلي آمن"
        def _run(self, payload):
            raise RuntimeError("انفجار مقصود للاختبار")

    st.registry.register("echo", EchoConnector())
    r1 = st.registry.execute("echo", {"text": "باب"})
    st.registry.register("echo", EchoConnectorV2())   # تبديل تنفيذ، نفس المستدعي
    r2 = st.registry.execute("echo", {"text": "باب"})
    c.check("تسجيل واستدعاء وتبديل تنفيذ دون تغيير المستدعي",
            r1.ok and r1.output["version"] == 1
            and r2.ok and r2.output["version"] == 2, (r1.output, r2.output))

    sample = os.path.join(st.workdir, "مرحلة1-تصدير.mp4")
    if not os.path.isfile(sample):
        sample = os.path.join(st.workdir, "مرحلة2-تراكب.mp4")
    real = st.registry.execute("probe", {"path": sample})
    c.check("موصل حقيقي محلي (ffprobe) يستدعى وينجح",
            real.ok and real.output["duration_s"] > 0, real.output)
    real_loud = st.registry.execute("loudness", {"path": sample})
    c.check("موصل حقيقي محلي ثانٍ (قياس علو ب) ينجح", real_loud.ok, real_loud.output)

    failures = {
        "ملف مفقود": st.registry.execute("probe", {"path": "/غير/موجود.mp4"}),
        "مدخل غير صالح": st.registry.execute("probe", {"path": 123}),
        "مدخل ناقص": st.registry.execute("probe", {}),
        "موصل ينفجر": None,
        "دور غير مسجل": st.registry.execute("دور_وهمي", {}),
    }
    st.registry.register("exploding", ExplodingConnector())
    failures["موصل ينفجر"] = st.registry.execute("exploding", {"text": "x"})
    for label, res in failures.items():
        c.check(f"فشل منظم بلا انهيار: {label}",
                (not res.ok) and bool(res.failure_mode) and bool(res.fallback),
                res.to_dict())
    after = st.registry.execute("echo", {"text": "ما زلنا نعمل"})
    c.check("العمل يستمر بعد كل الفشل أعلاه", after.ok, after.output)

    paid1 = st.registry.execute("video_generation", {"role": "video_generation"})
    c.check("مدفوع بلا إذن محظور + بديل محلي مقترح",
            (not paid1.ok) and paid1.failure_mode == "blocked_no_permission"
            and bool(paid1.fallback), paid1.to_dict())
    paid2 = st.registry.execute("transcription", {"role": "transcription"})
    c.check("مدفوع آخر بلا إذن محظور أيضًا",
            (not paid2.ok) and paid2.failure_mode == "blocked_no_permission",
            paid2.to_dict())
    gate_only = st.registry.execute(
        "video_generation",
        {"role": "video_generation", "explicit_permission": True})
    paid3 = st.registry.execute("video_generation", {"role": "video_generation"})
    c.check("الإذن لكل استدعاء: بوابة فقط بلا تنفيذ خارجي، ولا يُحفظ للاستدعاء التالي",
            gate_only.ok and "بوابة" in gate_only.output.get("note", "")
            and (not paid3.ok)
            and paid3.failure_mode == "blocked_no_permission",
            (gate_only.output, paid3.failure_mode))
    statuses = st.legacy_conn.status()
    paid_statuses = [s for s in statuses if s["paid"]]
    c.check("لا موصل مدفوع قابل للاستخدام دون إذن في الحالة القائمة",
            paid_statuses and all(not s["usable_now_without_permission"]
                                  for s in paid_statuses),
            [(s["id"], s["usable_now_without_permission"]) for s in paid_statuses])
    report_path = os.path.join(st.workdir, "مرحلة3-تقرير-موصلات.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump({"موصلات": st.registry.describe_all(),
                   "حالة_قائمة": statuses,
                   "فشل_مختبر": {k: v.to_dict() for k, v in failures.items()},
                   "مدفوع_بلا_إذن": paid1.to_dict()},
                  f, ensure_ascii=False, indent=2)
    return {"مرحلة": 3, "عنوان": "طبقة موصلات",
            "definition_of_done": "تسجيل/استدعاء/تبديل، فشل منظم بلا انهيار، "
                                  "موصلان حقيقيان محليان، مدفوع محظور بلا إذن",
            "فحوص": c.items, "ناجحة": c.passed, "عينات": [report_path]}


STAGES = {0: stage0, 1: stage1, 2: stage2, 3: stage3}


# ------------------------------------------------------------------ بوابة المراحل
def load_state() -> dict:
    if os.path.isfile(STATE_PATH):
        with open(STATE_PATH, encoding="utf-8") as _json_file:
            return json.load(_json_file)
    return {"مراحل": {}}


def save_state(state: dict):
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_PATH)


def run_stage(n: int, st: UnifiedStudio | None = None) -> dict:
    if n not in STAGES:
        raise ValueError(f"مرحلة خارج نطاق هذه المهمة (0–3): {n}")
    state = load_state()
    if n > 0:
        prev = state["مراحل"].get(str(n - 1), {})
        if not prev.get("ناجحة"):
            raise StageGateError(
                f"ممنوع بدء المرحلة {n}: تعريف إنجاز المرحلة {n-1} "
                f"غير مسجل ناجحًا في حالة-المراحل.json")
    st = st or UnifiedStudio()
    t0 = time.monotonic()
    report = STAGES[n](st)
    report["زمن_ثانية"] = round(time.monotonic() - t0, 2)
    report["وقت_الرياض"] = _now()
    state["مراحل"][str(n)] = {
        "ناجحة": report["ناجحة"], "عنوان": report["عنوان"],
        "فحوص_ناجحة": sum(1 for i in report["فحوص"] if i["ناجح"]),
        "فحوص_كلها": len(report["فحوص"]), "وقت_الرياض": report["وقت_الرياض"]}
    save_state(state)
    report_path = os.path.join(st.workdir, f"تقرير-مرحلة{n}.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    report["تقرير"] = report_path
    return report


def run_all() -> list[dict]:
    st = UnifiedStudio()
    reports = []
    for n in (0, 1, 2, 3):
        report = run_stage(n, st)
        reports.append(report)
        if not report["ناجحة"]:
            break   # لا مرحلة قبل Definition of Done لما قبلها
    # تحديث ذاتي (ج) بسجل داخل مجلدنا فقط
    done = [r["مرحلة"] for r in reports if r["ناجحة"]]
    st.meta.review_task(
        task=f"خارطة بناء أ مراحل {done}",
        weakness="مسار كابشن نصي في النموذج لا يُرندر بعد",
        fix_proposed="ربط مسار الكابشن بمولد ASS القائم في مرحلة لاحقة",
        evidence="تقارير عينات/تقرير-مرحلة*.json", path=st.meta_log)
    return reports


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if "--describe" in argv:
        print(json.dumps(UnifiedStudio().describe(), ensure_ascii=False, indent=2))
        return 0
    if "--status" in argv:
        print(json.dumps(load_state(), ensure_ascii=False, indent=2))
        return 0
    if "--stage" in argv:
        n = int(argv[argv.index("--stage") + 1])
        try:
            reports = [run_stage(n)]
        except StageGateError as e:
            print(f"بوابة مرحلة: {e}")
            return 2
    else:   # --all افتراضي
        reports = run_all()
    ok = True
    for r in reports:
        passed = sum(1 for i in r["فحوص"] if i["ناجح"])
        print(f"مرحلة {r['مرحلة']} {r['عنوان']}: "
              f"{'ناجحة' if r['ناجحة'] else 'فاشلة'} "
              f"({passed}/{len(r['فحوص'])} فحص، {r['زمن_ثانية']}ث) "
              f"→ {r['تقرير']}")
        for i in r["فحوص"]:
            if not i["ناجح"]:
                print(f"  ✗ {i['فحص']}: {i['تفصيل']}")
        ok = ok and r["ناجحة"]
    return 0 if ok and len(reports) == (1 if "--stage" in argv else 4) else 1


if __name__ == "__main__":
    raise SystemExit(main())
