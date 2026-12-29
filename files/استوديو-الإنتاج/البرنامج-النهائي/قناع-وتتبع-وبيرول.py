#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
قناع-وتتبع-وبيرول.py — وحدة جديدة مستقلة لبرنامج مونتاج Story Nox
====================================================================
أربع قدرات محلية بالكامل (numpy/PIL/scipy/ffmpeg فقط، بلا تنزيل،
بلا مدفوع، بلا ثري دي، بلا نشر):

1) Masking: مستطيل/بيضاوي بكي فريمات (مركز/حجم/دوران/شفافية/تنعيم
   حواف feather) واستيفاء خطي أو ناعم (smoothstep) بينها، وعكس
   القناع، وتركيب مقدمة على خلفية، وتطبيق على فيديو عبر ffmpeg.
2) Tracking موضوع: تتبع قالب NCC متعدد المقاييس مع تنبؤ سرعة
   وبوابة ثقة وحالة فقد صريحة، مربوط اختياريًا بكاشف الرؤية القائم
   (تحسين-رؤية-وصوت.py: detect_in_frame_v2، وبديله مميزات-رؤية.py:
   detect_in_frame) للبذر وإعادة الالتقاط عند الفقد. لا كشف هوية.
3) Chroma key: لون مفتاح + تسامح + نعومة انتقال + تنعيم حواف ألفا
   + إزالة تسرب لوني (despill) بمعالجة numpy، وسلسلة فلاتر ffmpeg
   مكافئة (chromakey+despill+gblur) لمن يفضل مسار ffmpeg.
4) B-roll مقترح: اقتراح من مكتبة الملحقات حسب كلمات الجملة العربية
   (تطبيع + مرادفات قصص رعب)، مع فحص ترخيص من فهرس المكتبة
   (05-التراخيص-والمصادر/فهرس-البيرول-والموشن.txt). الاقتراح لا
   يُدرج أبدًا آليًا: الحالة «بانتظار-اعتماد» ولا يتحول لخطة إدراج
   إلا باعتماد صريح عبر approve_broll_proposal(explicit=True)
   وبعد تحقق الترخيص ووجود الملف.

الصناديق نسبية [x0,y0,x1,y1] كما في وحدات الرؤية القائمة.
الاختبار الذاتي:  python3 قناع-وتتبع-وبيرول.py --self-test
الاقتراح:         python3 قناع-وتتبع-وبيرول.py broll "سمعت الباب يفتح"
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.path.dirname(os.path.dirname(HERE))          # files/
DEFAULT_LIBRARY = os.path.join(FILES_DIR, "مكتبة-ملحقات-Story-Nox")
INDEX_REL = os.path.join("05-التراخيص-والمصادر", "فهرس-البيرول-والموشن.txt")


# ============================================================ 1) القناع
@dataclass
class MaskKeyframe:
    """كي فريم قناع: كل القيم نسبية لأبعاد الإطار (0..1)."""
    t: float
    cx: float = 0.5
    cy: float = 0.5
    w: float = 0.4
    h: float = 0.4
    feather: float = 0.03      # عرض تنعيم الحافة نسبة لأصغر بعد
    opacity: float = 1.0
    rotation_deg: float = 0.0

    def validate(self):
        if not (0 < self.w <= 2 and 0 < self.h <= 2):
            raise ValueError("حجم القناع w/h يجب أن يكون في (0,2]")
        if not (0.0 <= self.opacity <= 1.0):
            raise ValueError("opacity يجب أن تكون في [0,1]")
        if self.feather < 0:
            raise ValueError("feather لا تكون سالبة")
        return self


@dataclass
class MaskSpec:
    """مواصفة قناع: shape = rect|ellipse، keyframes مرتبة بالزمن."""
    shape: str = "ellipse"
    keyframes: list = field(default_factory=list)   # list[MaskKeyframe|dict]
    invert: bool = False
    easing: str = "smooth"                          # smooth|linear

    def __post_init__(self):
        if self.shape not in ("rect", "ellipse", "مستطيل", "بيضاوي"):
            raise ValueError(f"شكل قناع غير معروف: {self.shape}")
        self.shape = {"مستطيل": "rect", "بيضاوي": "ellipse"}.get(
            self.shape, self.shape)
        if self.easing not in ("smooth", "linear"):
            raise ValueError("easing يجب أن تكون smooth أو linear")
        kfs = [k if isinstance(k, MaskKeyframe) else MaskKeyframe(**k)
               for k in self.keyframes]
        if not kfs:
            raise ValueError("القناع يحتاج كي فريم واحدًا على الأقل")
        self.keyframes = sorted((k.validate() for k in kfs),
                                key=lambda k: k.t)

    def at(self, t: float) -> MaskKeyframe:
        """استيفاء الكي فريمات عند زمن t (ثبات قبل الأول وبعد الأخير)."""
        kfs = self.keyframes
        if t <= kfs[0].t or len(kfs) == 1:
            return MaskKeyframe(**asdict(kfs[0]))
        if t >= kfs[-1].t:
            return MaskKeyframe(**asdict(kfs[-1]))
        for a, b in zip(kfs, kfs[1:]):
            if a.t <= t <= b.t:
                u = (t - a.t) / max(b.t - a.t, 1e-9)
                if self.easing == "smooth":
                    u = u * u * (3 - 2 * u)
                vals = {f: getattr(a, f) + u * (getattr(b, f) - getattr(a, f))
                        for f in ("cx", "cy", "w", "h", "feather",
                                  "opacity", "rotation_deg")}
                return MaskKeyframe(t=t, **vals)
        return MaskKeyframe(**asdict(kfs[-1]))  # لا يُبلغ عمليًا

    def to_dict(self) -> dict:
        return {"shape": self.shape, "invert": self.invert,
                "easing": self.easing,
                "keyframes": [asdict(k) for k in self.keyframes]}


def render_mask(width: int, height: int, spec: MaskSpec,
                t: float = 0.0) -> np.ndarray:
    """ألفا القناع float32 [0,1] بمقاس (height,width) عند الزمن t.
    الحافة ناعمة بعرض feather: داخل=1، خارج=0، وبينهما تدرج."""
    k = spec.at(t)
    ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
    x = (xs + 0.5) / width - k.cx
    y = (ys + 0.5) / height - k.cy
    if k.rotation_deg:
        th = math.radians(k.rotation_deg)
        x, y = (x * math.cos(th) + y * math.sin(th),
                -x * math.sin(th) + y * math.cos(th))
    # مسافة موقعة بالبكسل تقريبًا (سالب داخل الشكل)
    px, py = x * width, y * height
    hw, hh = k.w * width / 2.0, k.h * height / 2.0
    if spec.shape == "rect":
        d = np.maximum(np.abs(px) - hw, np.abs(py) - hh)
    else:
        r = np.sqrt((px / max(hw, 1e-6)) ** 2 + (py / max(hh, 1e-6)) ** 2)
        d = (r - 1.0) * min(hw, hh)
    feather_px = max(k.feather * min(width, height), 0.5)
    alpha = np.clip(0.5 - d / feather_px, 0.0, 1.0)
    if spec.invert:
        alpha = 1.0 - alpha
    return (alpha * k.opacity).astype(np.float32)


def apply_mask(frame_rgb: np.ndarray, alpha: np.ndarray,
               background=None) -> np.ndarray:
    """تركيب إطار RGB فوق خلفية (لون RGB أو إطار بنفس المقاس) بألفا
    القناع. بلا خلفية يعيد RGBA."""
    f = np.asarray(frame_rgb).astype(np.float32)
    a = np.asarray(alpha, dtype=np.float32)[..., None]
    if background is None:
        out = np.dstack([f, a[..., 0] * 255.0])
        return np.clip(out, 0, 255).astype(np.uint8)
    bg = np.asarray(background, dtype=np.float32)
    if bg.ndim == 1:
        bg = np.broadcast_to(bg, f.shape)
    return np.clip(f * a + bg * (1 - a), 0, 255).astype(np.uint8)


def mask_from_track(samples: list, shape: str = "ellipse",
                    pad_frac: float = 0.15, feather: float = 0.04,
                    max_keyframes: int = 60) -> MaskSpec:
    """تحويل عينات تتبع [{t,box_rel,accepted}] إلى قناع متحرك يتبع
    الموضوع. العينات المرفوضة/الفارغة تُتخطى — لا كي فريم مخترع."""
    good = [s for s in samples if s.get("box_rel")]
    if not good:
        raise ValueError("لا عينات تتبع صالحة لبناء قناع")
    if len(good) > max_keyframes:      # تخفيف منتظم مع إبقاء الطرفين
        idx = np.linspace(0, len(good) - 1, max_keyframes).round().astype(int)
        good = [good[i] for i in sorted(set(idx))]
    kfs = []
    for s in good:
        x0, y0, x1, y1 = s["box_rel"]
        w, h = (x1 - x0) * (1 + 2 * pad_frac), (y1 - y0) * (1 + 2 * pad_frac)
        kfs.append(MaskKeyframe(t=float(s["t"]), cx=(x0 + x1) / 2,
                                cy=(y0 + y1) / 2, w=w, h=h,
                                feather=feather))
    return MaskSpec(shape=shape, keyframes=kfs)


# ========================================================== 2) التتبع
def iou(a, b) -> float:
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    union = ((a[2] - a[0]) * (a[3] - a[1])
             + (b[2] - b[0]) * (b[3] - b[1]) - inter)
    return inter / union if union > 0 else 0.0


def _gray(rgb: np.ndarray) -> np.ndarray:
    a = np.asarray(rgb, dtype=np.float32)
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def _resize_gray(g: np.ndarray, w: int, h: int) -> np.ndarray:
    from PIL import Image
    return np.asarray(Image.fromarray(
        np.clip(g, 0, 255).astype(np.uint8)).resize((w, h)),
        dtype=np.float32)


class TemplateTracker:
    """تتبع قالب بارتباط معياري NCC: بحث حول موضع متنبأ بالسرعة،
    مقاييس متعددة، تحديث قالب حذر عند ثقة عالية فقط، وفقد صريح
    (box=None) عند انهيار الارتباط بدل مطاردة وهم."""

    def __init__(self, frame_rgb, box_rel, search_radius_frac=0.16,
                 scales=(0.92, 1.0, 1.08), min_score=0.45,
                 template_lr=0.08, analysis_width=320):
        frame = np.asarray(frame_rgb)
        self.orig_h, self.orig_w = frame.shape[:2]
        self.scale_down = min(1.0, analysis_width / self.orig_w)
        self.aw = max(8, round(self.orig_w * self.scale_down))
        self.ah = max(8, round(self.orig_h * self.scale_down))
        g = self._analysis_gray(frame)
        x0, y0, x1, y1 = [float(v) for v in box_rel]
        self.box = [x0 * self.aw, y0 * self.ah, x1 * self.aw, y1 * self.ah]
        self._set_template(g, self.box)
        self.search_radius = max(6, int(search_radius_frac
                                        * max(self.aw, self.ah)))
        self.scales = scales
        self.min_score = min_score
        self.template_lr = template_lr
        self.velocity = np.zeros(2, dtype=np.float64)
        self.lost = 0
        self.last_score = 1.0

    def _analysis_gray(self, frame_rgb):
        g = _gray(frame_rgb)
        if (self.aw, self.ah) != (self.orig_w, self.orig_h):
            g = _resize_gray(g, self.aw, self.ah)
        return g

    def _set_template(self, g, box):
        x0, y0 = int(max(0, round(box[0]))), int(max(0, round(box[1])))
        x1 = int(min(self.aw, max(x0 + 4, round(box[2]))))
        y1 = int(min(self.ah, max(y0 + 4, round(box[3]))))
        self.box = [float(x0), float(y0), float(x1), float(y1)]
        self.template = g[y0:y1, x0:x1].copy()

    def _ncc_search(self, g, tpl, cx, cy):
        """أفضل موضع للقالب tpl حول المركز (cx,cy). يعيد (score,x0,y0)."""
        th, tw = tpl.shape
        r = self.search_radius * (2 if self.lost else 1)
        x_lo = int(max(0, round(cx - tw / 2) - r))
        x_hi = int(min(self.aw - tw, round(cx - tw / 2) + r))
        y_lo = int(max(0, round(cy - th / 2) - r))
        y_hi = int(min(self.ah - th, round(cy - th / 2) + r))
        if x_hi < x_lo or y_hi < y_lo:
            return -1.0, None, None
        region = g[y_lo:y_hi + th, x_lo:x_hi + tw]
        from numpy.lib.stride_tricks import sliding_window_view
        win = sliding_window_view(region, (th, tw))          # ny,nx,th,tw
        ny, nx = win.shape[:2]
        flat = win.reshape(ny * nx, th * tw).astype(np.float64)
        t = tpl.reshape(-1).astype(np.float64)
        t_c = t - t.mean()
        t_norm = np.linalg.norm(t_c)
        if t.std() < 8.0:
            # قالب شبه مسطّح (ملابس سادة): NCC غير معرّف، فمطابقة
            # فرق مطلق متوسط بدرجة مكافئة المقياس
            mad = np.abs(flat - t).mean(axis=1)
            scores = np.clip(1.0 - mad / 50.0, -1.0, 1.0)
        else:
            f_c = flat - flat.mean(axis=1, keepdims=True)
            denom = np.linalg.norm(f_c, axis=1) * t_norm
            scores = np.where(denom > 1e-6,
                              (f_c @ t_c) / np.maximum(denom, 1e-9), -1.0)
        # عقوبة مسافة خفيفة ضد القفز لموضع مشابه بعيد
        yy, xx = np.mgrid[0:ny, 0:nx]
        dist = np.sqrt((xx + x_lo + tw / 2 - cx) ** 2
                       + (yy + y_lo + th / 2 - cy) ** 2).reshape(-1)
        adj = scores - 0.10 * np.clip(dist / max(r, 1), 0, 1)
        i = int(np.argmax(adj))
        return float(scores[i]), x_lo + i % nx, y_lo + i // nx

    def update(self, frame_rgb) -> dict:
        """خطوة تتبع. يعيد {box_rel|None,conf,accepted,lost,score}."""
        g = self._analysis_gray(frame_rgb)
        cx = (self.box[0] + self.box[2]) / 2 + self.velocity[0]
        cy = (self.box[1] + self.box[3]) / 2 + self.velocity[1]
        tw, th = self.template.shape[1], self.template.shape[0]
        best = (-1.0, None, None, 1.0)
        for s in self.scales:
            w2, h2 = max(4, round(tw * s)), max(4, round(th * s))
            tpl = self.template if s == 1.0 else _resize_gray(
                self.template, w2, h2)
            score, x0, y0 = self._ncc_search(g, tpl, cx, cy)
            if score > best[0]:
                best = (score, x0, y0, s)
        score, x0, y0, s = best
        self.last_score = score
        if x0 is None or score < self.min_score:
            self.lost += 1
            return {"box_rel": None, "conf": round(max(score, 0.0), 3),
                    "accepted": False, "lost": self.lost,
                    "score": round(score, 3), "kind": "template"}
        w2, h2 = max(4, round(tw * s)), max(4, round(th * s))
        new_box = [float(x0), float(y0), float(x0 + w2), float(y0 + h2)]
        old_c = np.array([(self.box[0] + self.box[2]) / 2,
                          (self.box[1] + self.box[3]) / 2])
        new_c = np.array([(new_box[0] + new_box[2]) / 2,
                          (new_box[1] + new_box[3]) / 2])
        self.velocity = 0.6 * self.velocity + 0.4 * (new_c - old_c)
        self.box = new_box
        self.lost = 0
        if score >= 0.75 and self.template_lr > 0:
            patch = g[y0:y0 + h2, x0:x0 + w2]
            if patch.shape == self.template.shape:
                self.template = ((1 - self.template_lr) * self.template
                                 + self.template_lr * patch)
            elif s != 1.0:      # اعتماد مقياس جديد ببطء لا دفعة واحدة
                self.template = _resize_gray(self.template, w2, h2)
        box_rel = [round(self.box[0] / self.aw, 4),
                   round(self.box[1] / self.ah, 4),
                   round(self.box[2] / self.aw, 4),
                   round(self.box[3] / self.ah, 4)]
        return {"box_rel": box_rel, "conf": round(float(score), 3),
                "accepted": True, "lost": 0, "score": round(float(score), 3),
                "kind": "template", "cx": round((box_rel[0] + box_rel[2]) / 2, 4),
                "cy": round((box_rel[1] + box_rel[3]) / 2, 4)}


def track_template_frames(frames, init_box_rel, fps=24.0, **kw) -> dict:
    """تتبع قالب على قائمة إطارات RGB. العينة الأولى هي صندوق البذر."""
    frames = list(frames)
    if not frames:
        raise ValueError("لا إطارات للتتبع")
    tr = TemplateTracker(frames[0], init_box_rel, **kw)
    samples = [{"t": 0.0, "box_rel": [round(float(v), 4)
                                      for v in init_box_rel],
                "conf": 1.0, "accepted": True, "kind": "seed"}]
    for i, fr in enumerate(frames[1:], 1):
        r = tr.update(fr)
        samples.append({"t": round(i / fps, 3), **r})
    acc = [s for s in samples if s["accepted"]]
    return {"samples": samples, "fps": fps,
            "coverage": round(len(acc) / len(samples), 3),
            "mean_conf_accepted": round(
                sum(s["conf"] for s in acc) / len(acc), 3) if acc else 0.0}


# --------------------------------------------- ربط بكاشف الرؤية القائم
_vision_cache: dict = {}


def _load_vision_module():
    """تحميل كاشف الرؤية القائم: v2 أولًا ثم الأساسي. يعيد (mod,اسم)
    أو (None,سبب) — لا اختراع كاشف بديل صامت."""
    if "mod" in _vision_cache:
        return _vision_cache["mod"], _vision_cache["name"]
    for fname, key in (("تحسين-رؤية-وصوت.py", "mask_track_vision_v2"),
                       ("مميزات-رؤية.py", "mask_track_vision_v1")):
        path = os.path.join(HERE, fname)
        if not os.path.isfile(path):
            continue
        try:
            spec = importlib.util.spec_from_file_location(key, path)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[key] = mod
            spec.loader.exec_module(mod)
            _vision_cache.update(mod=mod, name=fname)
            return mod, fname
        except Exception:
            continue
    _vision_cache.update(mod=None, name=None)
    return None, None


def _detect(frame_rgb, prev_rgb, detector=None):
    """كشف واحد: detector محقون (اختبار/دمج) أو الكاشف القائم."""
    if detector is not None:
        return detector(frame_rgb, prev_rgb)
    mod, _name = _load_vision_module()
    if mod is None:
        return {"best": None, "refused": True,
                "reason": "وحدة الرؤية القائمة غير متاحة"}
    fn = getattr(mod, "detect_in_frame_v2", None) or mod.detect_in_frame
    return fn(frame_rgb, prev_rgb)


def track_subject_frames(frames, fps=24.0, init_box_rel=None,
                         detector=None, verify_every=12,
                         reacquire_after=3, **tracker_kw) -> dict:
    """تتبع موضوع: بذر من صندوق معطى أو من كاشف الرؤية القائم، ثم
    تتبع قالب، وتحقق دوري بالكاشف (IoU)، وإعادة التقاط بالكاشف بعد
    فقد متتالٍ. إن لم يُبذر أصلًا: عينات مرفوضة صريحة لا صندوق مخترع."""
    frames = list(frames)
    if not frames:
        raise ValueError("لا إطارات للتتبع")
    _mod, mod_name = (None, "محقون") if detector else _load_vision_module()
    tracker, samples, prev = None, [], None
    stats = {"seeded_by": None, "reacquisitions": 0, "verifications": 0,
             "verify_iou_mean": None}
    verify_ious = []
    for i, fr in enumerate(frames):
        t = round(i / fps, 3)
        if tracker is None:
            seed, kind = None, None
            if init_box_rel is not None and i == 0:
                seed, kind = list(init_box_rel), "given"
            else:
                best = _detect(fr, prev, detector).get("best")
                if best is not None:
                    seed, kind = list(best["box_rel"]), best.get("kind")
            if seed is None:
                samples.append({"t": t, "box_rel": None, "conf": 0.0,
                                "accepted": False, "kind": None,
                                "reason": "بانتظار بذر من الكاشف"})
            else:
                tracker = TemplateTracker(fr, seed, **tracker_kw)
                stats["seeded_by"] = kind
                if samples and stats["reacquisitions"] == 0 \
                        and any(s["accepted"] for s in samples):
                    stats["reacquisitions"] += 1
                samples.append({"t": t,
                                "box_rel": [round(float(v), 4) for v in seed],
                                "conf": 1.0, "accepted": True,
                                "kind": f"seed:{kind}"})
        else:
            r = tracker.update(fr)
            if r["accepted"]:
                samples.append({"t": t, **r})
                if verify_every and i % verify_every == 0:
                    best = _detect(fr, prev, detector).get("best")
                    if best is not None:
                        stats["verifications"] += 1
                        verify_ious.append(iou(r["box_rel"],
                                               best["box_rel"]))
            elif r["lost"] >= reacquire_after:
                tracker = None      # العينة التالية تحاول البذر بالكاشف
                if any(s["accepted"] for s in samples):
                    stats["reacquisitions"] += 0  # تُحسب عند نجاح البذر
                samples.append({"t": t, **r, "reason": "فقد القالب؛ "
                                "إعادة التقاط بالكاشف في العينة التالية"})
            else:
                samples.append({"t": t, **r})
        prev = fr
    if verify_ious:
        stats["verify_iou_mean"] = round(sum(verify_ious) / len(verify_ious), 3)
    acc = [s for s in samples if s["accepted"]]
    return {"samples": samples, "fps": fps, "detector_module": mod_name,
            "coverage": round(len(acc) / len(samples), 3),
            "mean_conf_accepted": round(
                sum(s["conf"] for s in acc) / len(acc), 3) if acc else 0.0,
            **stats}


def _probe_video(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate:format=duration",
         "-of", "json", path], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v = d["streams"][0]
    num, den = (v.get("r_frame_rate") or "24/1").split("/")
    return {"width": v["width"], "height": v["height"],
            "fps": float(num) / max(float(den), 1),
            "duration": float(d["format"]["duration"])}


def _decode_frames(path, sample_fps=5.0, width=320, max_seconds=None):
    """فك إطارات عينة RGB عبر ffmpeg. يعيد (frames, info)."""
    info = _probe_video(path)
    ah = max(2, round(info["height"] * width / info["width"]) // 2 * 2)
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if max_seconds:
        cmd += ["-t", str(max_seconds)]
    cmd += ["-vf", f"fps={sample_fps},scale={width}:{ah}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fb = width * ah * 3
    frames = [np.frombuffer(raw[i * fb:(i + 1) * fb], dtype=np.uint8)
              .reshape(ah, width, 3).copy()
              for i in range(len(raw) // fb)]
    return frames, info


def track_subject_video(path, sample_fps=5.0, max_seconds=None, **kw) -> dict:
    """تتبع موضوع في فيديو (قالب + كاشف قائم) بصيغة عينات متوافقة مع
    obstacles_from_track في وحدات الرؤية."""
    frames, info = _decode_frames(path, sample_fps, 320, max_seconds)
    if not frames:
        raise ValueError(f"لا إطارات مقروءة من {path}")
    out = track_subject_frames(frames, fps=sample_fps, **kw)
    out.update(path=path, width=info["width"], height=info["height"],
               duration=round(info["duration"], 3), sample_fps=sample_fps)
    return out


# ======================================================= 3) Chroma key
def _box_blur(a: np.ndarray, radius: int) -> np.ndarray:
    """تنعيم صندوقي بمجموع تراكمي (حواف مكررة) — بلا scipy إجباري."""
    if radius <= 0:
        return a
    out = a.astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (radius, radius)
        p = np.pad(out, pad, mode="edge")
        c = np.cumsum(p, axis=axis, dtype=np.float64)
        c = np.pad(c, [(1, 0) if axis == 0 else (0, 0),
                       (1, 0) if axis == 1 else (0, 0)])
        n = 2 * radius + 1
        hi = [slice(None), slice(None)]
        lo = [slice(None), slice(None)]
        hi[axis] = slice(n, None)
        lo[axis] = slice(None, -n)
        out = ((c[tuple(hi)] - c[tuple(lo)]) / n).astype(np.float32)
    return out


def _cbcr(rgb_f: np.ndarray) -> np.ndarray:
    r, g, b = rgb_f[..., 0], rgb_f[..., 1], rgb_f[..., 2]
    cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b
    return np.stack([cb, cr], axis=-1)


def chroma_key(frame_rgb, key_color=(0, 255, 0), tolerance=0.16,
               softness=0.10, feather_px=1, spill_strength=0.9,
               despill=True) -> dict:
    """إزالة خلفية لونية. tolerance/softness بمسافة CbCr معيارية
    [0..~1.4]: دون tolerance شفاف، وفوق tolerance+softness معتم،
    وبينهما تدرج smoothstep. despill يخفّض القناة المهيمنة للون
    المفتاح حيث تتجاوز القناتين الأخريين (تسرب على الحواف/الجلد).
    يعيد {rgba uint8, alpha float32, stats{...بقايا وتسرب قبل/بعد}}."""
    if tolerance < 0 or softness < 0:
        raise ValueError("tolerance/softness لا تكون سالبة")
    f = np.asarray(frame_rgb, dtype=np.float32)
    if f.ndim != 3 or f.shape[2] != 3:
        raise ValueError("الإطار يجب HxWx3 RGB")
    key = np.asarray(key_color, dtype=np.float32)
    dist = np.linalg.norm(_cbcr(f) - _cbcr(key.reshape(1, 1, 3))[0, 0],
                          axis=2) / 255.0
    # مسافة لمعان صغيرة الوزن: تفرّق أخضر فاتح/داكن عن لون مشابه صبغة
    lum = f @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    key_lum = float(key @ np.array([0.299, 0.587, 0.114]))
    dist = np.sqrt(dist ** 2 + (0.25 * np.abs(lum - key_lum) / 255.0) ** 2)
    u = np.clip((dist - tolerance) / max(softness, 1e-6), 0.0, 1.0)
    alpha = (u * u * (3 - 2 * u)).astype(np.float32)
    if feather_px:
        alpha = np.clip(_box_blur(alpha, int(feather_px)), 0, 1)

    dom = int(np.argmax(key))                  # قناة التسرب المهيمنة
    others = [c for c in range(3) if c != dom]
    excess_before = np.maximum(
        f[..., dom] - np.maximum(f[..., others[0]], f[..., others[1]]), 0)
    out_rgb = f.copy()
    if despill and spill_strength > 0:
        # وزن التسرب: ألفا المقدمة أساسًا، ويزيد مع القرب الصبغي من
        # المفتاح. الفائض نفسه صفر على ألوان مقدمة نظيفة فلا تتأثر،
        # لكن ملابس بلون المفتاح ستُخنق بقدر spill_strength (مقايضة
        # despill المعروفة — خفّض القوة عندها).
        prox = np.clip(1.0 - dist / max(tolerance + softness + 0.30, 1e-6),
                       0, 1)
        w = alpha * (0.5 + 0.5 * prox)
        cap = np.maximum(f[..., others[0]], f[..., others[1]])
        out_rgb[..., dom] = f[..., dom] - spill_strength * w * excess_before
        out_rgb[..., dom] = np.maximum(out_rgb[..., dom],
                                       np.minimum(f[..., dom], cap - 40))
    excess_after = np.maximum(
        out_rgb[..., dom]
        - np.maximum(out_rgb[..., others[0]], out_rgb[..., others[1]]), 0)
    fg = alpha > 0.5
    rgba = np.dstack([np.clip(out_rgb, 0, 255), alpha * 255.0])
    stats = {
        "transparent_frac": round(float((alpha < 0.05).mean()), 4),
        "semi_frac": round(float(((alpha >= 0.05)
                                  & (alpha <= 0.95)).mean()), 4),
        "opaque_frac": round(float((alpha > 0.95).mean()), 4),
        "mean_alpha": round(float(alpha.mean()), 4),
        "spill_excess_fg_before": round(
            float(excess_before[fg].mean()), 2) if fg.any() else 0.0,
        "spill_excess_fg_after": round(
            float(excess_after[fg].mean()), 2) if fg.any() else 0.0,
        "key_color": [int(v) for v in key], "tolerance": tolerance,
        "softness": softness, "feather_px": feather_px,
        "spill_strength": spill_strength if despill else 0.0,
    }
    return {"rgba": np.clip(rgba, 0, 255).astype(np.uint8),
            "alpha": alpha, "stats": stats}


def chroma_ffmpeg_filter(key_color=(0, 255, 0), tolerance=0.16,
                         softness=0.10, feather_px=1,
                         spill_strength=0.9) -> str:
    """سلسلة فلاتر ffmpeg مكافئة تقريبًا لمعالجة numpy أعلاه:
    chromakey (similarity≈tolerance, blend≈softness) + despill
    (أخضر/أزرق فقط في ffmpeg) + gblur خفيف على الألفا عبر split.
    ملحوظة: مقياس similarity في ffmpeg ليس مطابقًا عدديًا لمسافة
    CbCr هنا؛ عايِر بصريًا عند تبديل المسار."""
    hexcol = "0x%02x%02x%02x" % tuple(int(v) for v in key_color)
    sim = min(max(tolerance, 0.00001), 1.0)
    blend = min(max(softness, 0.0), 1.0)
    parts = [f"chromakey=color={hexcol}:similarity={sim:.4f}:blend={blend:.4f}"]
    dom = int(np.argmax(key_color))
    if spill_strength > 0 and dom in (1, 2):   # despill: green/blue فقط
        kind = "green" if dom == 1 else "blue"
        parts.append(f"despill=type={kind}:mix={min(spill_strength,1.0):.3f}"
                     f":expand=0.1")
    if feather_px:
        sigma = max(feather_px * 0.6, 0.1)
        parts.append(f"gblur=sigma={sigma:.2f}:steps=1")
    return ",".join(parts)


# --------------------------------------- تطبيق قناع/كروما على فيديو
def _process_video(src, dst, frame_fn, alpha_out=False, crf=18):
    """فك RGB إطارًا إطارًا، معالجة numpy، ترميز. alpha_out يختار
    حاوية ألفا حسب الامتداد (.webm VP9 / .mov qtrle) وإلا تركيب.
    الألفا مُتحققة ذهابًا وإيابًا في .mov؛ .webm يحمل alpha_mode=1
    لكن فكّ ffmpeg هنا لا يعرض مستواها — فضّل .mov داخل الخط."""
    info = _probe_video(src)
    w, h, fps = info["width"], info["height"], info["fps"]
    dec = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    ext = os.path.splitext(dst)[1].lower()
    if alpha_out and ext == ".webm":
        enc_args = ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
                    "-b:v", "0", "-crf", "30", "-auto-alt-ref", "0"]
        pix = "rgba"
    elif alpha_out and ext == ".mov":
        enc_args = ["-c:v", "qtrle", "-pix_fmt", "argb"]
        pix = "rgba"
    else:
        enc_args = ["-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", str(crf), "-preset", "medium"]
        pix = "rgb24"
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix,
         "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an",
         *enc_args, dst], stdin=subprocess.PIPE)
    fb, n = w * h * 3, 0
    try:
        while True:
            raw = dec.stdout.read(fb)
            if len(raw) < fb:
                break
            frame = np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3)
            out = frame_fn(frame, n / fps)
            enc.stdin.write(np.ascontiguousarray(out).tobytes())
            n += 1
    finally:
        dec.stdout.close()
        enc.stdin.close()
        dec.wait()
        enc.wait()
    if n == 0 or enc.returncode != 0:
        raise RuntimeError(f"فشل معالجة الفيديو: إطارات={n} "
                           f"ffmpeg={enc.returncode}")
    return {"src": src, "dst": dst, "frames": n, "width": w, "height": h,
            "fps": fps, "alpha": bool(alpha_out and pix == "rgba")}


def apply_mask_to_video(src, dst, spec: MaskSpec, background=(0, 0, 0),
                        **kw) -> dict:
    """قناع متحرك على فيديو: تركيب فوق لون خلفية (أو ألفا إن كان
    background=None وامتداد الناتج .webm/.mov)."""
    def fn(frame, t):
        a = render_mask(frame.shape[1], frame.shape[0], spec, t)
        return apply_mask(frame, a, background)
    return _process_video(src, dst, fn,
                          alpha_out=background is None, **kw)


def apply_chroma_to_video(src, dst, background=(10, 10, 16), **chroma_kw):
    """كروما على فيديو كامل: تركيب فوق لون، أو ألفا إن background=None
    وامتداد الناتج .webm/.mov. يعيد تقريرًا بمتوسط بقايا/تسرب."""
    agg = []
    def fn(frame, t):
        r = chroma_key(frame, **chroma_kw)
        agg.append(r["stats"])
        if background is None:
            return r["rgba"]
        return apply_mask(r["rgba"][..., :3], r["alpha"], background)
    rep = _process_video(src, dst, fn, alpha_out=background is None)
    if agg:
        rep["mean_transparent_frac"] = round(
            sum(s["transparent_frac"] for s in agg) / len(agg), 4)
        rep["mean_spill_after"] = round(
            sum(s["spill_excess_fg_after"] for s in agg) / len(agg), 2)
    return rep


# ============================================================ 4) B-roll
# مرادفات قصص رعب: مفهوم → صيغ تظهر في الجملة أو اسم/وظيفة الأصل
CONCEPTS = {
    "باب": ["باب", "يفتح", "فتح", "موارب", "طرق", "يطرق"],
    "ممر": ["ممر", "رواق", "كوريدور"],
    "مطر": ["مطر", "يمطر", "أمطار", "قطرات"],
    "نافذة": ["نافذة", "شباك", "زجاج"],
    "هاتف": ["هاتف", "تلفون", "مكالمة", "يرن", "رنين", "اتصال"],
    "ساعة": ["ساعة", "بندول", "منتصف", "منتصف الليل", "وقت", "عد تنازلي"],
    "ليل": ["ليل", "ليلا", "منتصف الليل", "ظلام", "مظلم", "عتمة"],
    "قمر": ["قمر", "بدر", "غيوم", "سماء"],
    "غابة": ["غابة", "أشجار", "شجر", "ضباب", "ضبابي"],
    "بيت": ["بيت", "منزل", "مهجور", "واجهة", "مبنى", "قديم"],
    "مستشفى": ["مستشفى", "مناوبة", "مريض", "طبيب", "عنبر"],
    "شمعة": ["شمعة", "شموع", "كهرباء", "انقطعت", "انقطاع", "نور", "ضوء"],
    "درج": ["درج", "سلالم", "سلم", "صعود", "نزول", "حلزوني"],
    "ظل": ["ظل", "ظلال", "خيال", "حضور", "شخص", "يد"],
    "دخان": ["دخان", "ضباب", "غبار", "جسيمات"],
    "وميض": ["وميض", "وامض", "أضواء", "إضاءة", "متقطع", "كهرباء"],
    "خوف": ["خوف", "رعب", "خطر", "أحمر", "توتر", "قلق"],
}

_DIACRITICS = re.compile(r"[\u064b-\u0652\u0640]")


def normalize_ar(text: str) -> str:
    t = _DIACRITICS.sub("", str(text))
    t = (t.replace("إ", "ا").replace("أ", "ا").replace("آ", "ا")
         .replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و")
         .replace("ئ", "ي"))
    return re.sub(r"[^\w\s]", " ", t).lower()


def _stem(token: str) -> str:
    t = token
    if t.startswith("ال") and len(t) > 4:
        t = t[2:]
    for suf in ("ها", "هم", "هن", "نا", "ه", "ي"):
        if t.endswith(suf) and len(t) - len(suf) >= 3:
            t = t[:-len(suf)]
            break
    return t


def _tokens(text: str) -> set:
    return {_stem(w) for w in normalize_ar(text).split() if len(w) >= 2}


_CONCEPT_STEMS = {c: {_stem(normalize_ar(v)) for v in vs}
                  | {_stem(normalize_ar(c))}
                  for c, vs in CONCEPTS.items()}


def parse_broll_index(library_root: str = DEFAULT_LIBRARY) -> list:
    """قراءة فهرس البيرول/الموشن النصي إلى أصول موثقة. كل أصل:
    {name, rel_path, function, source, url, license_text, specs,
     width, height, duration, kind, exists, license_verified,...}.
    الترخيص يتحقق فقط إن نصّه يسمح صراحة (Pexels تجاري / مولّد
    داخلي لحقوق القناة / CC0) والملف موجود فعلًا على القرص."""
    index_path = os.path.join(library_root, INDEX_REL)
    if not os.path.isfile(index_path):
        raise FileNotFoundError(f"فهرس البيرول غير موجود: {index_path}")
    with open(index_path, encoding="utf-8") as _f2_file:
        text = _f2_file.read()
    assets = []
    for m in re.finditer(
            r"الاسم:\s*(.+)\n\s*المكان:\s*(.+)\n\s*الوظيفة:\s*(.+)\n"
            r"\s*المصدر:\s*(.+)\n\s*الرابط:\s*(.+)\n\s*الترخيص:\s*(.+)",
            text):
        name, place, func, source, url, lic = (g.strip() for g in m.groups())
        rel = os.path.join(place, name)
        tail = text[m.end():m.end() + 400]
        spec_m = re.search(r"المواصفات[^:]*:\s*(.+)", tail)
        specs = spec_m.group(1).strip() if spec_m else ""
        dim = re.search(r"(\d{3,5})\s*[×x]\s*(\d{3,5})", specs)
        dur = re.search(r"([\d.]+)\s*ثاني", specs)
        ext = os.path.splitext(name)[1].lower()
        kind = ("video" if ext in (".mp4", ".mov", ".webm")
                else "image" if ext in (".jpg", ".jpeg", ".png", ".webp")
                else "other")
        allowed = any(s in lic for s in (
            "رخصة Pexels", "استخدام مجاني شخصي وتجاري",
            "أُنشئ خصيصًا لمكتبة Story Nox", "CC0", "ملك عام"))
        exists = os.path.isfile(os.path.join(library_root, rel))
        assets.append({
            "name": name, "rel_path": rel,
            "path": os.path.join(library_root, rel),
            "function": func, "source": source, "url": url,
            "license_text": lic, "specs": specs,
            "width": int(dim.group(1)) if dim else None,
            "height": int(dim.group(2)) if dim else None,
            "duration_s": float(dur.group(1)) if dur else None,
            "kind": kind, "exists": exists,
            "license_verified": bool(allowed and exists),
            "license_note": ("موثق في الفهرس والملف موجود" if allowed and exists
                             else "الملف غير موجود على القرص" if allowed
                             else "نص ترخيص غير كافٍ في الفهرس"),
        })
    return assets


def verify_asset_license(asset_path: str,
                         library_root: str = DEFAULT_LIBRARY) -> dict:
    """فحص ترخيص ملف واحد ضد الفهرس: غير المفهرس = غير موثق، مهما
    كان اسمه مقنعًا."""
    ap = os.path.abspath(asset_path)
    for a in parse_broll_index(library_root):
        if os.path.abspath(a["path"]) == ap or a["name"] == os.path.basename(ap):
            return {"path": ap, "indexed": True,
                    "license_verified": a["license_verified"],
                    "license_text": a["license_text"], "source": a["source"],
                    "url": a["url"], "exists": a["exists"],
                    "note": a["license_note"]}
    return {"path": ap, "indexed": False, "license_verified": False,
            "license_text": None, "source": None, "url": None,
            "exists": os.path.isfile(ap),
            "note": "غير موجود في فهرس المكتبة — لا يُقترح ولا يُدرج"}


def suggest_broll(sentence: str, library_root: str = DEFAULT_LIBRARY,
                  top_k: int = 5, orientation: str | None = None,
                  kind: str | None = "video",
                  include_unverified: bool = False) -> list:
    """اقتراحات B-roll لجملة واحدة — اقتراح فقط، بلا أي إدراج.
    orientation: vertical|horizontal لتفضيل الاتجاه المناسب.
    كل اقتراح: score, matched_concepts, license_verified,
    status='بانتظار-اعتماد', approved=False, auto_insert=False.
    الأصول غير الموثقة الترخيص تُستبعد افتراضيًا."""
    sent_tokens = _tokens(sentence)
    sent_concepts = {c for c, stems in _CONCEPT_STEMS.items()
                     if stems & sent_tokens}
    proposals = []
    for a in parse_broll_index(library_root):
        if kind and a["kind"] != kind:
            continue
        if not a["license_verified"] and not include_unverified:
            continue
        name_tokens, func_tokens = _tokens(a["name"]), _tokens(a["function"])
        matched, score = [], 0.0
        for c in sent_concepts:
            stems = _CONCEPT_STEMS[c]
            if stems & name_tokens:
                matched.append(c)
                score += 3.0
            elif stems & func_tokens:
                matched.append(c)
                score += 2.0
        direct = sent_tokens & (name_tokens | func_tokens)
        score += 0.5 * len(direct)
        if score <= 0:
            continue
        if orientation and a["width"] and a["height"]:
            vertical = a["height"] > a["width"]
            if (orientation == "vertical") == vertical:
                score += 1.0
            else:
                score -= 0.5
        proposals.append({
            "sentence": sentence, "asset_name": a["name"],
            "asset_path": a["path"], "rel_path": a["rel_path"],
            "kind": a["kind"], "function": a["function"],
            "width": a["width"], "height": a["height"],
            "duration_s": a["duration_s"],
            "score": round(score, 2),
            "matched_concepts": sorted(matched),
            "matched_words": sorted(direct),
            "license_verified": a["license_verified"],
            "license_text": a["license_text"], "source": a["source"],
            "url": a["url"],
            "status": "بانتظار-اعتماد", "approved": False,
            "requires_explicit_approval": True, "auto_insert": False,
        })
    proposals.sort(key=lambda p: (-p["score"], p["asset_name"]))
    return proposals[:top_k]


def suggest_broll_for_sentences(sentences, **kw) -> list:
    """اقتراحات لقائمة جمل [{text,start,end}] أو نصوص — بلا إدراج."""
    out = []
    for s in sentences:
        if isinstance(s, dict):
            text, start, end = s.get("text", ""), s.get("start"), s.get("end")
        else:
            text, start, end = str(s), None, None
        out.append({"sentence": text, "start": start, "end": end,
                    "proposals": suggest_broll(text, **kw),
                    "status": "بانتظار-اعتماد", "auto_insert": False})
    return out


def approve_broll_proposal(proposal: dict, explicit: bool = False,
                           start: float | None = None,
                           duration: float | None = None,
                           track: str = "broll") -> dict:
    """اعتماد صريح وحيد الطريق نحو الإدراج: بدونه PermissionError،
    وبترخيص غير موثق ValueError. يعيد خطة إدراج (clip spec) فقط —
    لا يعدّل أي مشروع بنفسه؛ الدمج يضيفها للتايملاين بعد الاعتماد."""
    if explicit is not True:
        raise PermissionError(
            "إدراج B-roll يحتاج اعتمادًا صريحًا (explicit=True) — "
            "الاقتراح وحده لا يُدرج أبدًا")
    if not proposal.get("license_verified"):
        raise ValueError("ترخيص الأصل غير موثق في الفهرس — مرفوض للإدراج")
    if not os.path.isfile(proposal.get("asset_path", "")):
        raise ValueError(f"ملف الأصل غير موجود: {proposal.get('asset_path')}")
    dur = duration or proposal.get("duration_s") or 3.0
    return {
        "approved": True, "status": "معتمد-لخطة-إدراج",
        "clip": {"track": track, "source": proposal["asset_path"],
                 "name": proposal["asset_name"],
                 "start": start, "duration": round(float(dur), 3),
                 "kind": proposal.get("kind"),
                 "sentence": proposal.get("sentence"),
                 "matched_concepts": proposal.get("matched_concepts", []),
                 "license_verified": True,
                 "license_text": proposal.get("license_text"),
                 "source_credit": proposal.get("source"),
                 "source_url": proposal.get("url")},
        "note": "خطة فقط: تُضاف للتايملاين من كود الدمج، لم يُعدَّل مشروع هنا",
    }


# ======================================================= اختبار ذاتي
def _synthetic_tracking():
    """إطارات مركبة: رقعة مزخرفة تتحرك قطريًا على خلفية مزخرفة."""
    rng = np.random.default_rng(7)
    W, H, n = 192, 144, 24
    bg = rng.integers(20, 70, (H, W, 3), dtype=np.uint8)
    patch = rng.integers(120, 255, (30, 36, 3), dtype=np.uint8)
    frames, truth = [], []
    for i in range(n):
        f = bg.copy()
        x, y = 14 + 4 * i, 20 + 2 * i
        f[y:y + 30, x:x + 36] = np.clip(
            patch.astype(int) + int(6 * np.sin(i)), 0, 255).astype(np.uint8)
        noise = rng.integers(-6, 7, (H, W, 3))
        frames.append(np.clip(f.astype(int) + noise, 0, 255).astype(np.uint8))
        truth.append([x / W, y / H, (x + 36) / W, (y + 30) / H])
    return frames, truth


def self_test() -> dict:
    checks = []

    def check(name, ok, **nums):
        checks.append({"name": name, "ok": bool(ok), **nums})

    # --- قناع: كي فريمات + تنعيم + بيضاوي/مستطيل
    spec = MaskSpec(shape="ellipse", keyframes=[
        MaskKeyframe(t=0, cx=0.3, cy=0.5, w=0.4, h=0.5, feather=0.05),
        MaskKeyframe(t=2, cx=0.7, cy=0.5, w=0.4, h=0.5, feather=0.05)])
    mid = spec.at(1.0)
    a0 = render_mask(200, 160, spec, t=0)
    a_mid = render_mask(200, 160, spec, t=1.0)
    check("قناع-استيفاء-كي-فريم", abs(mid.cx - 0.5) < 1e-9
          and a_mid[80, 100] > 0.99 and a_mid[2, 2] == 0,
          cx_mid=round(mid.cx, 4), alpha_center=round(float(a_mid[80, 100]), 3))
    semi = float(((a0 > 0.05) & (a0 < 0.95)).mean())
    check("قناع-حواف-ناعمة", semi > 0.005, semi_edge_frac=round(semi, 4),
          alpha_max=round(float(a0.max()), 3))
    rect = MaskSpec(shape="rect", keyframes=[
        MaskKeyframe(t=0, cx=0.5, cy=0.5, w=0.5, h=0.5, feather=0.02)])
    ar = render_mask(200, 200, rect)
    check("قناع-مستطيل", ar[100, 100] > 0.99 and ar[100, 10] == 0
          and ar[55, 55] > 0.9, corner_inside=round(float(ar[55, 55]), 3))
    inv = render_mask(200, 200, MaskSpec(
        shape="ellipse", invert=True, keyframes=rect.keyframes))
    check("قناع-عكس", inv[100, 100] < 0.01 and inv[5, 5] > 0.99)

    # --- تتبع قالب على عينة مركبة معلومة الحقيقة
    frames, truth = _synthetic_tracking()
    res = track_template_frames(frames, truth[0], fps=12)
    ious = [iou(s["box_rel"], truth[i]) for i, s in enumerate(res["samples"])
            if s["box_rel"]]
    mean_iou = sum(ious) / len(ious)
    check("تتبع-قالب-IoU", mean_iou >= 0.75 and res["coverage"] >= 0.95,
          mean_iou=round(mean_iou, 3), min_iou=round(min(ious), 3),
          coverage=res["coverage"], frames=len(frames))

    # --- تتبع مربوط بكاشف (محقون معلوم) + فقد/إعادة التقاط
    def fake_detector(frame, prev):
        return {"best": {"box_rel": truth[0], "kind": "subject",
                         "conf": 0.9}, "refused": False}
    res2 = track_subject_frames(frames, fps=12, detector=fake_detector,
                                verify_every=6)
    check("تتبع-بذر-كاشف", res2["seeded_by"] == "subject"
          and res2["coverage"] >= 0.95, coverage=res2["coverage"],
          verifications=res2["verifications"])
    _mod, mod_name = _load_vision_module()
    check("كاشف-الرؤية-القائم-يُحمَّل", _mod is not None, module=mod_name)
    blank = [np.full((144, 192, 3), 30, np.uint8) for _ in range(4)]
    res3 = track_subject_frames(
        blank, detector=lambda f, p: {"best": None, "refused": True})
    check("تتبع-رفض-بلا-بذر", res3["coverage"] == 0.0
          and all(s["box_rel"] is None for s in res3["samples"]))

    # --- كروما: شاشة خضراء + مقدمة + تسرب حواف
    H, W = 120, 160
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = (10, 200, 20)
    img[30:90, 55:105] = (190, 130, 95)          # مقدمة بلون بشرة
    img[28:92, 53:55] = (110, 190, 90)           # حافة متسربة خضراء
    img[28:92, 105:107] = (110, 190, 90)
    ck = chroma_key(img, key_color=(10, 200, 20), tolerance=0.14,
                    softness=0.10, feather_px=1, spill_strength=0.95)
    alpha = ck["alpha"]
    bg_resid = float(alpha[:20, :20].mean())     # بقايا خلفية
    fg_alpha = float(alpha[45:75, 65:95].mean())
    st = ck["stats"]
    check("كروما-بقايا-خلفية", bg_resid < 0.02 and fg_alpha > 0.98,
          bg_residual_alpha=round(bg_resid, 4),
          fg_alpha=round(fg_alpha, 3),
          transparent_frac=st["transparent_frac"])
    check("كروما-إزالة-تسرب",
          st["spill_excess_fg_after"] < st["spill_excess_fg_before"] * 0.6,
          spill_before=st["spill_excess_fg_before"],
          spill_after=st["spill_excess_fg_after"])
    filt = chroma_ffmpeg_filter((0, 255, 0), 0.16, 0.10, 1, 0.9)
    ff = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi",
         "-i", "color=c=0x00ff00:s=64x48:d=0.1:r=10",
         "-vf", filt, "-frames:v", "1", "-f", "null", "-"],
        capture_output=True, text=True)
    check("كروما-فلتر-ffmpeg-صالح", ff.returncode == 0, filter=filt)

    # --- B-roll: فهرس/ترخيص/اقتراح/بوابة اعتماد
    assets = parse_broll_index()
    videos = [a for a in assets if a["kind"] == "video"]
    verified = [a for a in assets if a["license_verified"]]
    check("بيرول-فهرس-وترخيص", len(videos) >= 15
          and len(verified) == len(assets),
          indexed=len(assets), videos=len(videos),
          license_verified=len(verified))
    cases = [
        ("سمعت الباب يفتح ببطء وخرج منه دخان", "باب"),
        ("المطر يضرب النافذة طوال الليل", "مطر"),
        ("رن الهاتف القديم في منتصف الليل", "هاتف"),
        ("مشيت في ممر المستشفى الفارغ", "مستشفى"),
        ("ضعت في غابة يغطيها الضباب", "غابة"),
        ("انقطعت الكهرباء فأشعلت الشموع", "شموع"),
        ("صعدت الدرج وسمعت ظلًا خلفي", "درج"),
        ("ظهر القمر الكامل خلف الغيوم", "قمر"),
    ]
    top1 = top3 = 0
    details = []
    for sent, expect in cases:
        props = suggest_broll(sent, top_k=3)
        names = [p["asset_name"] for p in props]
        hit1 = bool(names) and expect in names[0]
        hit3 = any(expect in n for n in names)
        top1 += hit1
        top3 += hit3
        details.append({"sentence": sent, "expect": expect,
                        "top1": names[0] if names else None, "hit": hit1})
        assert all(p["status"] == "بانتظار-اعتماد" and not p["approved"]
                   and not p["auto_insert"] and p["license_verified"]
                   for p in props)
    check("بيرول-دقة-اقتراح", top1 >= 6 and top3 == len(cases),
          top1=f"{top1}/{len(cases)}", top3=f"{top3}/{len(cases)}",
          details=details)
    prop = suggest_broll(cases[0][0], top_k=1)[0]
    gate_ok = False
    try:
        approve_broll_proposal(prop)             # بلا اعتماد صريح
    except PermissionError:
        gate_ok = True
    plan = approve_broll_proposal(prop, explicit=True, start=12.0)
    check("بيرول-بوابة-اعتماد", gate_ok and plan["approved"]
          and plan["clip"]["start"] == 12.0
          and plan["clip"]["license_verified"],
          clip=plan["clip"]["name"])
    fake = dict(prop, license_verified=False)
    lic_gate = False
    try:
        approve_broll_proposal(fake, explicit=True)
    except ValueError:
        lic_gate = True
    unindexed = verify_asset_license(
        os.path.join(DEFAULT_LIBRARY, "ملف-غير-مفهرس.mp4"))
    check("بيرول-رفض-غير-الموثق", lic_gate
          and not unindexed["license_verified"]
          and not unindexed["indexed"])

    ok = all(c["ok"] for c in checks)
    return {"ok": ok, "passed": sum(c["ok"] for c in checks),
            "total": len(checks), "checks": checks}


def main(argv=None) -> int:
    import argparse
    p = argparse.ArgumentParser(
        description="قناع وتتبع وكروما وبيرول مقترح — محلي، بلا إدراج آلي")
    p.add_argument("--self-test", action="store_true",
                   help="اختبارات ذاتية على عينات مركبة بأرقام")
    sub = p.add_subparsers(dest="cmd")
    b = sub.add_parser("broll", help="اقتراح B-roll لجملة (بلا إدراج)")
    b.add_argument("sentence")
    b.add_argument("--top-k", type=int, default=5)
    b.add_argument("--orientation", choices=["vertical", "horizontal"],
                   default=None)
    b.add_argument("--library", default=DEFAULT_LIBRARY)
    lic = sub.add_parser("license", help="فحص ترخيص ملف ضد الفهرس")
    lic.add_argument("path")
    lic.add_argument("--library", default=DEFAULT_LIBRARY)
    tr = sub.add_parser("track", help="تتبع موضوع في فيديو (كاشف قائم+قالب)")
    tr.add_argument("video")
    tr.add_argument("--sample-fps", type=float, default=5.0)
    tr.add_argument("--max-seconds", type=float, default=None)
    a = p.parse_args(argv)
    if a.self_test:
        rep = self_test()
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return 0 if rep["ok"] else 1
    if a.cmd == "broll":
        print(json.dumps(suggest_broll(
            a.sentence, library_root=a.library, top_k=a.top_k,
            orientation=a.orientation), ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "license":
        print(json.dumps(verify_asset_license(a.path, a.library),
                         ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "track":
        rep = track_subject_video(a.video, sample_fps=a.sample_fps,
                                  max_seconds=a.max_seconds)
        rep = {k: v for k, v in rep.items() if k != "samples"} | {
            "samples": len(rep["samples"])}
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return 0
    p.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
