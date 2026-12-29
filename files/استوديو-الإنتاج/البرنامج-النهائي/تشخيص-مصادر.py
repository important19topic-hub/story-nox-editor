#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تشخيص-مصادر.py — قدرات التشخيص المنقولة في F4 من الخادم المتقاعد
دمج-موحد/ب/واجهة-موحدة.py (8767) إلى القانوني برنامج.py (8770).

ليست خادمًا: وحدة دوال يستدعيها برنامج.py فقط. ما نُقل حرفيًا بسلوكه:
مصادر التشخيص الأربعة بقائمة بيضاء (sample/script/cards/transcript)،
بناء تايملاين أي مصدر على عقد story-nox/timeline@1 للمقارنة، قياس
روبريك الفريمات وجودة Q1-Q7 على مصدر قبل أي تصدير (القانوني يقيس
على النهائي فقط بلا source)، وملاحظات M التشخيصية بـid/clip_id في
ملفها الأصلي دمج-موحد/ب/عينة/ملاحظات-الواجهة-الموحدة.json.
قراءة فقط لمصادر الاستوديو؛ الكتابة الوحيدة ملاحظات التشخيص.
"""
from __future__ import annotations
import importlib.util, json, os, sys, threading, uuid
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))          # البرنامج-النهائي/
STUDIO = os.path.dirname(HERE)                             # استوديو-الإنتاج/
DMJ_B = os.path.join(STUDIO, "دمج-موحد", "ب")
RIYADH = ZoneInfo("Asia/Riyadh")
_lock = threading.Lock()
_rubric_cache = {}
_quality_cache = {}


def _load(mod_name, filename):
    spec = importlib.util.spec_from_file_location(
        mod_name, os.path.join(DMJ_B, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


schema_mod = _load("مخطط_موحد_تشخيص", "مخطط-موحد.py")
rubric_mod = _load("قياس_روبريك_تشخيص", "قياس-روبريك-فريمات.py")
quality_mod = _load("جودة_Q_تشخيص", "جودة-Q1-Q7.py")

# مصادر معروفة فقط (قائمة بيضاء): لا مسارات حرة من الطلب
SOURCES = {
    "sample": {"label": "عينة موحدة (تفريغ+قص+B-roll)",
               "video": os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص",
                                     "نتيجة-تفريغ-وقص.mp4")},
    "script": {"label": "سكربت مشاهد (واجهة الاستوديو)",
               "file": os.path.join(STUDIO, "عينة-سكربت.json"),
               "video": os.path.join(STUDIO, "عينة-الاستوديو.mp4")},
    "cards": {"label": "بطاقات محرر (cards)",
              "file": os.path.join(STUDIO, "عينة-المحرر", "مشروع-عينة.json"),
              "video": os.path.join(STUDIO, "عينة-المحرر", "عينة-أداة-المونتاج.mp4")},
    "transcript": {"label": "تفريغ وقص مقترح",
                   "video": os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص",
                                         "نتيجة-تفريغ-وقص.mp4")},
}
NOTES_PATH = os.path.join(DMJ_B, "عينة", "ملاحظات-الواجهة-الموحدة.json")


class SourceMediaMissing(ValueError):
    """F6: ملف مصدر تشخيصي غائب — خطأ طلب نظيف (400) لا 500 خام."""


SourceFileMissingError = SourceMediaMissing  # اسم بديل متوافق


def _require_source_file(source, path):
    """حراسة F6 المعممة: فحص isfile قبل أي فتح/getmtime/getsize لمسار
    وسائط أو ملف من SOURCES، برسالة عربية تسمي source والمسار الكامل."""
    if not os.path.isfile(path):
        raise SourceMediaMissing(
            f"ملف المصدر «{source}» غير موجود: {os.path.abspath(path)}")
    return path


def sources_list():
    return [{"id": k, "label": v["label"]} for k, v in SOURCES.items()]


def build_timeline(source):
    """يبني التايملاين الموحد من مصدر معروف؛ يرفع ValueError للمجهول."""
    if source not in SOURCES:
        raise ValueError(f"مصدر غير معروف: {source} (المتاح: {', '.join(SOURCES)})")
    if source in ("script", "cards"):
        tl = schema_mod.load_file(
            _require_source_file(source, SOURCES[source]["file"]))
    else:  # sample / transcript: تفريغ + اقتراحات + بطاقة B-roll الحقيقية
        base = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص")
        def _j(name):
            with open(_require_source_file(
                    source, os.path.join(base, name)),
                    encoding="utf-8") as f:
                return json.load(f)
        tr, pr, proof = _j("تفريغ.json"), _j("اقتراحات-القص.json"), _j("proof.json")
        tl = schema_mod.normalize(tr, proposals=pr,
                                  duration=proof.get("raw_duration"))
        if source == "sample":
            cards = schema_mod.load_file(
                _require_source_file("cards", SOURCES["cards"]["file"]))
            broll = next((t for t in cards["tracks"] if t["kind"] == "broll"), None)
            if broll:  # B-roll حقيقي من مشروع البطاقات، بتوقيته الأصلي
                tl["tracks"].append(broll)
                tl["tracks"].sort(key=lambda t: schema_mod.ORDER.index(t["kind"]))
                tl["source_shape"] = "transcript+cards"
                tl["validation"] = schema_mod.validate(tl)
    tl["source"] = source
    tl["video_url"] = f"/media/{source}.mp4"
    return tl


def measure_rubric(source, expect_caption=True):
    if source not in SOURCES:
        raise ValueError(f"مصدر غير معروف: {source}")
    path = _require_source_file(source, SOURCES[source]["video"])
    key = (source, expect_caption, os.path.getmtime(path), os.path.getsize(path))
    with _lock:
        if key not in _rubric_cache:
            _rubric_cache[key] = rubric_mod.measure(path, expect_caption=expect_caption)
        return _rubric_cache[key]


def measure_quality(source, expect_caption=True):
    if source not in SOURCES:
        raise ValueError(f"مصدر غير معروف: {source}")
    path = _require_source_file(source, SOURCES[source]["video"])
    key = (source, expect_caption, os.path.getmtime(path), os.path.getsize(path))
    with _lock:
        if key not in _quality_cache:
            _quality_cache[key] = quality_mod.measure_quality(
                path, expect_caption=expect_caption)
        return _quality_cache[key]


class Notes:
    """ملاحظات M التشخيصية بـid/clip_id — كما كانت في الخادم المتقاعد."""
    def __init__(self, path=NOTES_PATH):
        self.path = path

    def list(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, list) else []
        except (OSError, ValueError):
            return []

    def add(self, time_s, text, clip_id=None):
        text = str(text or "").strip()
        if not text:
            raise ValueError("نص الملاحظة فارغ")
        t = float(time_s)
        if t < 0:
            raise ValueError("التوقيت لا يكون سالبًا")
        note = {"id": uuid.uuid4().hex[:8], "time": round(t, 3), "text": text,
                "clip_id": clip_id,
                "created_at": datetime.now(RIYADH).isoformat(timespec="seconds")}
        with _lock:
            notes = self.list() + [note]
            notes.sort(key=lambda n: n["time"])
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(notes, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        return note

    def delete(self, note_id):
        with _lock:
            notes = [n for n in self.list() if n["id"] != note_id]
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(notes, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        return notes
