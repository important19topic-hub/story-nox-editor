#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
المحرك الداخلي — الأساس قبل كل شيء
====================================
مشروع ← تايملاين ← قص ← تفريغ ← كابشن ← صوت ← تصدير ← proof
- كل مرحلة تكتب حالتها ذرّيًا في JSON؛ فشل مرحلة يوقف الخط برسالة واضحة
  ويبقى مسجلًا، فلا تُعاد المراحل الناجحة عند الاستئناف.
- الاستئناف: مرحلة ناجحة سابقًا تُتخطى فقط إن طابقت بصمة مدخلاتها
  وبقيت مخرجاتها موجودة غير فارغة. تغيّر مدخل = إعادة تنفيذ تلقائية.
- حالة تالفة لا تُسقط الخط: تُعزل نسخة منها ويبدأ سجل جديد مع تحذير.
لا موصلات، لا زخارف، لا ثري دي. Python + ffmpeg فقط.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def run(cmd, timeout=900):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as e:
        raise RuntimeError(f"أداة غير موجودة: {cmd[0]}") from e
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(
            f"انتهت مهلة {timeout}ث: {' '.join(map(str, cmd[:4]))}") from e
    if r.returncode != 0:
        raise RuntimeError(f"فشل {' '.join(map(str, cmd[:4]))}: {r.stderr[-800:]}")
    return r


def probe_duration(path):
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"ملف غير موجود: {path}")
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path])
    try:
        dur = float(r.stdout.strip())
    except ValueError as e:
        raise RuntimeError(f"ffprobe لم يعطِ مدة صالحة لـ {path}: {r.stdout!r}") from e
    if not math.isfinite(dur) or dur < 0:
        raise RuntimeError(f"مدة غير صالحة لـ {path}: {dur}")
    return dur


def fingerprint(paths=(), extra=""):
    """بصمة مدخلات سريعة: مسار+حجم+زمن تعديل لكل ملف + نص إضافي (إعدادات)."""
    h = hashlib.sha256(str(extra).encode("utf-8"))
    for p in paths or ():
        h.update(str(p).encode("utf-8"))
        try:
            st = os.stat(p)
            h.update(f"{st.st_size}:{st.st_mtime_ns}".encode())
        except OSError:
            h.update(b"MISSING")
    return h.hexdigest()[:16]


def _outputs_ok(outputs):
    return all(os.path.isfile(p) and os.path.getsize(p) > 0 for p in outputs or ())


class Pipeline:
    """خط معالجة بحالة محفوظة واستئناف آمن.

    stage(name, fn, inputs=[...], outputs=[...], extra="إعدادات")
    - inputs: ملفات تُبصم؛ تغيّرها يعيد تنفيذ المرحلة.
    - outputs: تُفحص عند الاستئناف؛ غياب أي مخرج يعيد التنفيذ.
    - بلا inputs/outputs لا تخطي (تنفيذ دائمًا) حتى لا نثق بلا دليل.
    """

    def __init__(self, workdir, resume=True):
        self.workdir = workdir
        os.makedirs(workdir, exist_ok=True)
        self.state_path = os.path.join(workdir, "حالة-الخط.json")
        self.state = {"stages": [], "ok": False, "تحذيرات": []}
        if resume and os.path.isfile(self.state_path):
            try:
                with open(self.state_path, encoding="utf-8") as f:
                    loaded = json.load(f)
                if not isinstance(loaded, dict) \
                        or not isinstance(loaded.get("stages"), list):
                    raise ValueError("بنية حالة غير صالحة")
                self.state = loaded
                self.state.setdefault("تحذيرات", [])
            except Exception as e:  # حالة تالفة: عزلها ولا تسقط الخط
                stamp = time.strftime("%Y%m%d-%H%M%S")
                quarantine = self.state_path + f".تالفة-{stamp}"
                try:
                    shutil.copy(self.state_path, quarantine)
                except OSError:
                    quarantine = "(تعذر النسخ)"
                self.state["تحذيرات"].append(
                    f"حالة سابقة تالفة عُزلت في {quarantine}: {e}")

    def _entry(self, name):
        for s in self.state["stages"]:
            if s.get("name") == name:
                return s
        return None

    def stage(self, name, fn, inputs=(), outputs=(), extra="", force=False,
              gate=None):
        """gate اختياري: دالة(result)->(ناجح, أسباب) تُفحص قبل اعتماد
        المرحلة؛ فشلها = مرحلة فاشلة مسجلة لا تُتخطى عند الاستئناف."""
        if not name or not callable(fn):
            raise ValueError("stage تحتاج اسمًا ودالة قابلة للنداء")
        if gate is not None and not callable(gate):
            raise ValueError("gate يجب أن تكون دالة قابلة للنداء")
        fp = fingerprint(inputs, extra) if (inputs or extra) else None
        prev = self._entry(name)
        if (not force and prev and prev.get("ok") and fp is not None
                and prev.get("fingerprint") == fp and outputs
                and _outputs_ok(outputs)):
            prev["skipped_resume"] = True
            self._save()
            return prev.get("result")
        t0 = time.time()
        attempts = int(prev.get("attempts", 0)) + 1 if prev else 1
        try:
            result = fn()
            if gate is not None:
                gate_ok, gate_reasons = gate(result)
                if not gate_ok:
                    raise RuntimeError(
                        f"بوابة مرحلة {name} رفضت الناتج: {gate_reasons}")
            if outputs and not _outputs_ok(outputs):
                missing = [p for p in outputs
                           if not (os.path.isfile(p) and os.path.getsize(p) > 0)]
                raise RuntimeError(f"مرحلة {name} انتهت بلا مخرجات صالحة: {missing}")
            entry = {"name": name, "ok": True, "attempts": attempts,
                     "seconds": round(time.time() - t0, 2),
                     "fingerprint": fp, "skipped_resume": False,
                     "result": result}
        except Exception as e:
            entry = {"name": name, "ok": False, "attempts": attempts,
                     "seconds": round(time.time() - t0, 2),
                     "fingerprint": fp, "skipped_resume": False,
                     "error": f"{type(e).__name__}: {e}"[:800]}
            self._upsert(entry)
            self._save()
            raise
        self._upsert(entry)
        self._save()
        return result

    def _upsert(self, entry):
        for i, s in enumerate(self.state["stages"]):
            if s.get("name") == entry["name"]:
                self.state["stages"][i] = entry
                return
        self.state["stages"].append(entry)

    def _save(self):
        tmp = self.state_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.state_path)  # ذرّي: لا حالة نصف مكتوبة

    def finish(self):
        stages = self.state["stages"]
        self.state["ok"] = bool(stages) and all(s.get("ok") for s in stages)
        self._save()
        return self.state


def measure_loudness(path):
    """{lufs, true_peak} أو None إن صامت/بلا صوت — لا انهيار على الصمت."""
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"ملف غير موجود: {path}")
    r = subprocess.run(
        ["ffmpeg", "-i", path, "-af", "loudnorm=print_format=json",
         "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
        lufs, tp = float(data["input_i"]), float(data["input_tp"])
    except (ValueError, KeyError):
        return None
    if not math.isfinite(lufs):
        return None
    return {"lufs": round(lufs, 2), "true_peak": round(tp, 2)}


def proof(path, min_duration=1.0, peak_max=-0.5):
    """بوابة proof خفيفة: وجود + فك ترميز كامل + مدة + علو صوت، بأسباب فشل."""
    reasons = []
    if not path or not os.path.isfile(path):
        return {"decode_ok": False, "duration": 0, "lufs": None,
                "true_peak": None, "pass": False, "أسباب": ["الملف غير موجود"]}
    try:
        run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"])
        decode_ok = True
    except RuntimeError as e:
        decode_ok = False
        reasons.append(f"فشل فك الترميز: {e}"[:300])
    try:
        dur = probe_duration(path)
    except Exception as e:
        dur = 0.0
        reasons.append(str(e)[:300])
    if dur < min_duration:
        reasons.append(f"مدة {dur:.2f}ث أقل من الحد {min_duration}ث")
    loud = measure_loudness(path)
    if loud is None:
        reasons.append("الصوت صامت أو غير قابل للقياس")
    elif loud["true_peak"] > peak_max:
        reasons.append(f"ذروة {loud['true_peak']} dBTP فوق {peak_max}")
    return {"decode_ok": decode_ok, "duration": round(dur, 2),
            "lufs": loud["lufs"] if loud else None,
            "true_peak": loud["true_peak"] if loud else None,
            "pass": not reasons, "أسباب": reasons}


# ------------------------------------------------------------ بوابات صوت/كابشن
def audio_gate(path, target_lufs=-16.0, true_peak=-1.5, tol_lufs=1.0):
    """بوابة مرحلة الصوت: LUFS ضمن ±tol من الهدف والذروة لا تتجاوز الحد.
    تعيد (ناجح, أسباب) بصيغة Pipeline.stage(gate=...)."""
    loud = measure_loudness(path)
    if loud is None:
        return False, ["الصوت صامت أو غير قابل للقياس"]
    reasons = []
    if abs(loud["lufs"] - target_lufs) > tol_lufs:
        reasons.append(
            f"LUFS {loud['lufs']} بعيد عن الهدف {target_lufs} بأكثر من {tol_lufs}")
    if loud["true_peak"] > true_peak:
        reasons.append(f"ذروة {loud['true_peak']} dBTP فوق {true_peak}")
    return not reasons, reasons


def caption_gate(ass_path, width=720, height=1280):
    """بوابة مرحلة الكابشن: تفويض caption_qc (تداخل/يتيم/منطقة آمنة)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "taf_gate", os.path.join(HERE, "تفريغ-وقص.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not os.path.isfile(ass_path):
        return False, ["ملف الكابشن غير موجود"]
    rep = mod.caption_qc(ass_path, width, height)
    if rep["أحداث"] == 0:
        return False, ["كابشن بلا أحداث"]
    return rep["ناجح"], rep["مشاكل"]
