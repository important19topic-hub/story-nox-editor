#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
قدرات-محلية.py — قدرات واجهة-تايملاين.py (8766) المنقولة في F4 إلى
القانوني برنامج.py (8770) قبل تقاعد خادمها. ليست خادمًا: وحدة دوال
يستدعيها برنامج.py فقط.

ما نُقل بسلوكه ومسارات بياناته الأصلية: تايملاين عينة التفريغ-وقص
(build_sample_timeline)، بروكسي معاينة مولّد بـffmpeg وكاش بصمة
(ensure_proxy)، ملاحظات M بـid/clip_id، مشروع لقطات قابل للتحرير
ClipProject (حفظ تلقائي ذري + .bak + revision + undo، ملفه الأصلي
مشاريع/مشروع-تايملاين-قابل-للتحرير.json)، بحث مكتبة الملحقات
(library_search)، حالة بصرية (visual_status)، قوالب (list_templates)،
وproof على البروكسي (run_proof). waveform_peaks سبق نقلها إلى
موجة-صوتية.py ولا تُكرَّر هنا.
"""
import hashlib, importlib.util, json, os, subprocess, threading, uuid
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))          # البرنامج-النهائي/
STUDIO = os.path.dirname(HERE)                             # استوديو-الإنتاج/
SAMPLE = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص")
ROUND_DIR = os.path.join(STUDIO, "عينات-المراحل", "جولة-الاستمرار-ب")
RIYADH = ZoneInfo("Asia/Riyadh")
_lock = threading.Lock()
NOTES_PATH = os.path.join(ROUND_DIR, "ملاحظات-التايملاين.json")
PROJECT_PATH = os.path.join(STUDIO, "مشاريع", "مشروع-تايملاين-قابل-للتحرير.json")
TRANSITION_S = 0.4  # تداخل الانتقال بين لقطتين عند البناء (xfade)
COLORS = ("أصل", "رعب-بارد", "رعب-بارد-محسّن", "دافئ", "أبيض-وأسود", "سينمائي")
TRANSITIONS = ("fade", "whip", "zoom", "slide")
LIB = os.path.join(os.path.dirname(STUDIO), "مكتبة-ملحقات-Story-Nox")


def _load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def build_sample_timeline():
    """يجمع المسارات الخمسة من بيانات العينة الموجودة؛ لا يخترع توقيتات."""
    tr = _load_json(os.path.join(SAMPLE, "تفريغ.json"), {"sentences": []})
    proposals = _load_json(os.path.join(SAMPLE, "اقتراحات-القص.json"), [])
    proof = _load_json(os.path.join(SAMPLE, "proof.json"), {})
    cards = _load_json(os.path.join(STUDIO, "عينة-المحرر", "مشروع-عينة.json"), {}).get("cards", [])
    duration = float(proof.get("raw_duration") or
                     max([s["end"] for s in tr["sentences"]] or [0]))
    caption = [{"start": s["start"], "end": s["end"], "label": s["text"]}
               for s in tr["sentences"]]
    broll = [{"start": c["start"], "end": c["end"],
              "label": "B-roll: " + os.path.basename(c["broll"])}
             for c in cards if c.get("broll")]
    cuts = [{"start": p["start"], "end": p["end"],
             "label": f"قص مقترح: {p['type']} (ثقة {p.get('confidence','')})",
             "reason": p.get("reason", ""), "text": p.get("text", "")}
            for p in proposals]
    return {
        "duration": duration,
        "source": "عينة تفريغ-وقص (خام قبل القص)",
        "tracks": [
            {"id": "caption", "label": "كابشن", "clips": caption},
            {"id": "broll", "label": "B-roll", "clips": broll},
            {"id": "video", "label": "فيديو",
             "clips": [{"start": 0, "end": duration, "label": "الخام"}]},
            {"id": "audio", "label": "صوت",
             "clips": [{"start": 0, "end": duration, "label": "حوار الخام"}]},
            {"id": "cut", "label": "قص مقترح", "clips": cuts},
        ],
        "proof": {k: proof.get(k) for k in ("decode_ok", "duration", "raw_duration", "lufs")},
    }


def _fingerprint(*paths):
    h = hashlib.sha256()
    for p in paths:
        st = os.stat(p)
        h.update(f"{p}|{st.st_size}|{int(st.st_mtime)}".encode())
    return h.hexdigest()[:16]


def ensure_proxy(video_path=None):
    """يولّد بروكسي المعاينة مرة واحدة (كاش ببصمة المصدر) ويرجع مساره."""
    os.makedirs(ROUND_DIR, exist_ok=True)
    if video_path:
        src = os.path.abspath(video_path)
        out = os.path.join(ROUND_DIR, f"بروكسي-{_fingerprint(src)}.mp4")
        if not os.path.exists(out):
            # إعادة استخدام دالة البروكسي من حلول-العوائق.py إن توفرت
            done = False
            try:
                spec = importlib.util.spec_from_file_location(
                    "حلول", os.path.join(STUDIO, "حلول-العوائق.py"))
                mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
                mod.proxy(src, out, width=540); done = True
            except Exception:
                pass
            if not done:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src,
                                "-vf", "scale=540:-2", "-c:v", "libx264",
                                "-preset", "veryfast", "-crf", "28",
                                "-c:a", "aac", "-b:a", "96k", out], check=True)
        return out
    audio = os.path.join(SAMPLE, "خام-كلام.mp3")
    image = os.path.join(SAMPLE, "كونتاكت-تفريغ-وقص.jpg")
    out = os.path.join(ROUND_DIR, f"بروكسي-معاينة-v2-{_fingerprint(audio, image)}.mp4")
    if not os.path.exists(out):
        dur = float(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", audio], capture_output=True, text=True, check=True).stdout)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", image,
             "-i", audio, "-vf",
             "scale=540:960:force_original_aspect_ratio=increase,crop=540:960",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-r", "12",
             "-c:a", "aac", "-b:a", "96k", "-t", f"{dur:.3f}", out], check=True)
    return out


class Notes:
    """ملاحظات بتوقيت محفوظة JSON؛ كتابة ذرية وقفل ضد التزامن."""
    def __init__(self, path):
        self.path = path

    def list(self):
        data = _load_json(self.path, [])
        return data if isinstance(data, list) else []

    def _save(self, notes):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(notes, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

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
            notes = self.list(); notes.append(note)
            notes.sort(key=lambda n: n["time"]); self._save(notes)
        return note

    def delete(self, note_id):
        with _lock:
            notes = [n for n in self.list() if n.get("id") != note_id]
            self._save(notes)
        return notes


def _validate_clip(c):
    src = str(c.get("src") or "").strip()
    if not src:
        raise ValueError("مصدر اللقطة فارغ")
    start, end = float(c.get("start", 0)), float(c.get("end", 0))
    if start < 0 or end <= start:
        raise ValueError(f"حدود لقطة غير صالحة: start={start} end={end}")
    color = c.get("color", "أصل")
    if color not in COLORS:
        raise ValueError(f"تلوين غير معروف: {color} (المتاح: {'، '.join(COLORS)})")
    trans = c.get("transition", "fade")
    if trans not in TRANSITIONS:
        raise ValueError(f"انتقال غير معروف: {trans} (المتاح: {'/'.join(TRANSITIONS)})")
    out = {"id": str(c.get("id") or uuid.uuid4().hex[:8]), "src": src,
           "label": str(c.get("label") or os.path.basename(src)),
           "start": round(start, 3), "end": round(end, 3),
           "color": color, "transition": trans}
    if c.get("replaced_from"):
        out["replaced_from"] = str(c["replaced_from"])
    return out


def default_project():
    raw = os.path.join("عينة-المحرر", "خام-تجريبي.mp4")
    return {"name": "مشروع-تايملاين", "width": 720, "height": 1280, "fps": 24,
            "revision": 0, "saved_at": None,
            "clips": [_validate_clip({"id": f"c{i+1}", "src": raw,
                                      "label": f"لقطة {i+1}", "start": i * 2,
                                      "end": i * 2 + 2,
                                      "color": ("أصل", "رعب-بارد-محسّن", "سينمائي")[i],
                                      "transition": ("fade", "whip", "zoom")[i]})
                      for i in range(3)]}


class ClipProject:
    """مشروع لقطات قابل للتحرير مع حفظ تلقائي بعد كل عملية.

    كل عملية (ترتيب/حذف/استبدال/إضافة/تحديث) تكتب JSON ذريًا فورًا،
    وتحتفظ بنسخة .bak من الحالة السابقة، وتزيد revision وتختم
    saved_at بتوقيت الرياض — فلا زر حفظ ولا فقدان عند إغلاق الصفحة.
    الحذف يرفض إفراغ المشروع (لقطة واحدة على الأقل دائمًا)."""

    def __init__(self, path, seed=None):
        self.path = path
        self._undo = []  # لقطات حالة قبل كل عملية (تراجع Ctrl+Z، جولة د)
        data = _load_json(path, None)
        if not isinstance(data, dict) or not data.get("clips"):
            data = seed or default_project()
            data["clips"] = [_validate_clip(c) for c in data["clips"]]
            self._data = data
            self._save_locked(bump=False)
        else:
            data["clips"] = [_validate_clip(c) for c in data["clips"]]
            self._data = data

    def _save_locked(self, bump=True):
        if bump:
            self._data["revision"] = int(self._data.get("revision", 0)) + 1
        self._data["saved_at"] = datetime.now(RIYADH).isoformat(timespec="seconds")
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        if os.path.exists(self.path):  # نسخة الحالة السابقة قبل الاستبدال
            with open(self.path, "rb") as fsrc, open(self.path + ".bak", "wb") as fdst:
                fdst.write(fsrc.read())
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)
        return self.get()

    def get(self):
        """نسخة مع مواضع التايملاين المحسوبة (بداية كل لقطة بعد تداخل الانتقال)."""
        out = json.loads(json.dumps(self._data, ensure_ascii=False))
        t = 0.0
        for i, c in enumerate(out["clips"]):
            c["timeline_start"] = round(t, 3)
            c["duration"] = round(c["end"] - c["start"], 3)
            t += c["duration"] - (TRANSITION_S if i < len(out["clips"]) - 1 else 0)
        out["total_duration"] = round(t, 3)
        out["transition_s"] = TRANSITION_S
        out["autosave_file"] = self.path
        return out

    def _push_undo(self):
        self._undo.append(json.loads(json.dumps(self._data, ensure_ascii=False)))
        del self._undo[:-50]

    def duplicate(self):
        """نسخ ملف المشروع الحالي إلى ملف شقيق باسم -نسخة (لا يغيّر الأصل)."""
        with _lock:
            base, ext = os.path.splitext(self.path)
            dst, i = base + "-نسخة" + ext, 2
            while os.path.exists(dst):
                dst = f"{base}-نسخة{i}{ext}"; i += 1
            data = json.loads(json.dumps(self._data, ensure_ascii=False))
            data["name"] = str(data.get("name", "مشروع")) + "-نسخة"
            with open(dst, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            return {"duplicated_to": dst, "name": data["name"],
                    "clips": len(data["clips"])}

    def set_orientation(self, vertical=True):
        """تبديل أبعاد المشروع طولي 720x1280 / عرضي 1280x720 (قابل للتراجع)."""
        with _lock:
            self._push_undo()
            self._data["width"], self._data["height"] = \
                (720, 1280) if vertical else (1280, 720)
            return self._save_locked()

    def clip_at(self, time_s):
        for c in self.get()["clips"]:
            if c["timeline_start"] <= time_s < c["timeline_start"] + c["duration"]:
                return c["id"]
        return None

    def _index(self, clip_id):
        for i, c in enumerate(self._data["clips"]):
            if c["id"] == clip_id:
                return i
        raise ValueError(f"لقطة غير موجودة: {clip_id}")

    def move(self, clip_id, to_index):
        with _lock:
            i = self._index(clip_id)
            to = int(to_index)
            if not 0 <= to < len(self._data["clips"]):
                raise ValueError(f"موضع خارج النطاق: {to}")
            self._push_undo()
            clip = self._data["clips"].pop(i)
            self._data["clips"].insert(to, clip)
            return self._save_locked()

    def delete(self, clip_id):
        with _lock:
            if len(self._data["clips"]) <= 1:
                raise ValueError("لا حذف لآخر لقطة في المشروع")
            idx = self._index(clip_id); self._push_undo()
            del self._data["clips"][idx]
            return self._save_locked()

    def replace(self, clip_id, src, label=None, start=None, end=None, color=None):
        """استبدال مصدر لقطة مع بقاء موضعها ومعرّفها وانتقالها."""
        with _lock:
            i = self._index(clip_id)
            old = self._data["clips"][i]
            new = _validate_clip({
                "id": old["id"], "src": src,
                "label": label or os.path.basename(str(src)),
                "start": old["start"] if start is None else start,
                "end": old["end"] if end is None else end,
                "color": color or old["color"], "transition": old["transition"]})
            new["replaced_from"] = old["src"]
            self._push_undo()
            self._data["clips"][i] = new
            return self._save_locked()

    def add(self, clip, index=None):
        with _lock:
            new = _validate_clip(clip)
            if any(c["id"] == new["id"] for c in self._data["clips"]):
                new["id"] = uuid.uuid4().hex[:8]
            at = len(self._data["clips"]) if index is None else int(index)
            self._push_undo()
            if not 0 <= at <= len(self._data["clips"]):
                raise ValueError(f"موضع إضافة خارج النطاق: {at}")
            self._data["clips"].insert(at, new)
            return self._save_locked()

    def split(self, clip_id, at_timeline):
        """قص لقطة عند توقيت التايملاين (اختصار S): لقطتان بنفس المصدر."""
        with _lock:
            cur=self.get(); i=self._index(clip_id); c=cur["clips"][i]
            off=float(at_timeline)-c["timeline_start"]
            if not 0.2 <= off <= c["duration"]-0.2:
                raise ValueError("نقطة القص قريبة جدًا من طرف اللقطة")
            old=self._data["clips"][i]
            left=dict(old); left["end"]=round(old["start"]+off,3)
            right=dict(old); right["id"]=uuid.uuid4().hex[:8]
            right["start"]=round(old["start"]+off,3)
            right["label"]=old["label"]+" (٢)"
            validated=[_validate_clip(left),_validate_clip(right)]
            self._push_undo(); self._data["clips"][i:i+1]=validated
            return self._save_locked()

    def undo(self):
        """تراجع: مكدّس لقطات متعدد الخطوات، و.bak احتياطًا بعد إعادة التشغيل."""
        with _lock:
            if self._undo:
                self._data = self._undo.pop()
                return self._save_locked()
            bak=self.path+".bak"
            if not os.path.exists(bak):
                raise ValueError("لا نسخة سابقة للتراجع")
            prev=_load_json(bak,None)
            if not isinstance(prev,dict) or not prev.get("clips"):
                raise ValueError("النسخة السابقة غير صالحة")
            prev["clips"]=[_validate_clip(c) for c in prev["clips"]]
            self._data=prev
            return self._save_locked()

    def set_caption_pos(self, y_ratio):
        """موضع الكابشن العمودي (سحب في المعاينة) محفوظ مع المشروع."""
        with _lock:
            y=float(y_ratio)
            if not 0.05 <= y <= 0.95:
                raise ValueError("موضع كابشن خارج الإطار")
            self._push_undo(); self._data["caption_y_ratio"]=round(y,3)
            return self._save_locked()

    def update(self, clip_id, fields):
        """تحديث حقول مسموحة فقط: label/start/end/color/transition."""
        with _lock:
            i = self._index(clip_id)
            merged = dict(self._data["clips"][i])
            for k in ("label", "start", "end", "color", "transition"):
                if k in (fields or {}):
                    merged[k] = fields[k]
            validated = _validate_clip(merged); self._push_undo()
            self._data["clips"][i] = validated
            return self._save_locked()


def library_search(q=""):
    """بحث في مكتبة B-roll/الصور بالاسم (محلي، أسماء فقط)."""
    out=[]
    for sub in ("03-الصور-وB-roll/فيديو-B-roll","03-الصور-وB-roll/صور"):
        d=os.path.join(LIB,sub)
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if q.strip() in f:
                    out.append({"name":f,"path":os.path.join(sub,f)})
    return out[:60]


def visual_status():
    """حالة كشف الوجه المحلي + مثال موضع B-roll آمن (بصري.py)."""
    try:
        spec=importlib.util.spec_from_file_location("بصري",os.path.join(STUDIO,"بصري.py"))
        mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        return {"face_detector":mod.face_detector_status(),
                "broll_example":mod.broll_placement_v2(
                    720,1280,avoid_boxes=[(230,180,490,520)])}
    except Exception as e:
        return {"error":str(e)}


def run_proof(path):
    """زر proof واحد: يشغّل proof.py على ملف المعاينة ويرجع ملخص الحكم."""
    spec = importlib.util.spec_from_file_location(
        "proof_mod", os.path.join(STUDIO, "proof.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    rep = mod.proof(path, outdir=ROUND_DIR, contact=False, write=False)
    return {k: rep.get(k) for k in
            ("verdict", "حكم", "درجة_من_10", "مدة_ثانية", "أسباب_الفشل", "تحذيرات")}


def list_templates():
    d = os.path.join(STUDIO, "قوالب")
    return sorted(f for f in os.listdir(d) if f.endswith(".json")) \
        if os.path.isdir(d) else []
