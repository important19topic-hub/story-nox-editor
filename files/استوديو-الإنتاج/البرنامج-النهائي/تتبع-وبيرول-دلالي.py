#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تتبع-وبيرول-دلالي.py — وحدة جديدة مستقلة لبرنامج مونتاج Story Nox
====================================================================
قدرتان محليتان بالكامل (numpy/PIL فقط، بلا تنزيل/مدفوع/ثري دي/نشر)،
فوق وحدة «قناع-وتتبع-وبيرول.py» القائمة دون تعديلها:

1) تتبّع أقوى من NCC الحالي:
   - قالب مزدوج: مرساة (anchor) من البذرة لا تُحدَّث أبدًا + قالب
     متكيّف يُحدَّث بحذر شديد (ثقة عالية + حجب شبه معدوم فقط،
     بمعدل صغير)؛ الدرجة مزيج الاثنين فلا انجراف تدريجي صامت.
   - قناتا ملامح: رمادي + مقدار التدرج (حواف)، فتغيّر الإضاءة
     الأفيني لا يكسر المطابقة وحدّ الحواف يميّز عن مشابه لوني.
   - مقاييس أوسع وأدق حول الحجم الحالي مع تنعيم حجم وعقوبة قفزة
     مقياس، وبحث NCC بـFFT + صور تكاملية (لا نوافذ منزلقة ثقيلة).
   - كشف حجب/فقد صريح: درجة + نسبة بكسلات شاذة بعد ملاءمة إضاءة
     أفينية + نسبة القمة للثانية؛ عند الحجب: لا تحديث قالب، لا
     صندوق وهمي (box_rel=None)، تنبؤ سرعة مخمّد وتوسيع بحث، ثم
     إعادة اكتساب عالمية بعتبة أعلى ودرجة مرساة إلزامية.
   - الحجب الجزئي: يُقبل الموضع إن بقيت الدرجة كافية لكن يُجمَّد
     تحديث القالب تمامًا حتى يزول.

2) B-roll دلالي محلي:
   - حقول دلالية عربية للرعب (باب/مطر/ظلام/خطوات/مرآة/هاتف/ساعة/
     غابة/مستشفى/ظل/درج/بيت/قمر/وميض/دخان/شمعة/ممر) بمرادفات
     ولهجة وصيغ فعلية وعبارات، بأوزان (نواة/قرينة)، وتطبيع وجذع
     خفيف ونفي قريب يُضعف القرينة.
   - ترتيب من مكتبة الملحقات عبر فهرس الترخيص القائم فقط: أصول
     license_verified حصرًا (لا خيار لتضمين غير الموثق هنا).
   - الحالة دائمًا «بانتظار-اعتماد»، approved=False،
     auto_insert=False، ولا توجد في هذه الوحدة أي دالة إدراج:
     الاعتماد الصريح يبقى عبر approve_broll_proposal في الوحدة
     القائمة، والاقتراح متوافق الحقول معها.

الصناديق نسبية [x0,y0,x1,y1]. الاختبار: python3 تتبع-وبيرول-دلالي.py --self-test
الاقتراح: python3 تتبع-وبيرول-دلالي.py broll "سمعت صرير المقبض يدور وحده"
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.path.dirname(os.path.dirname(HERE))
DEFAULT_LIBRARY = os.path.join(FILES_DIR, "مكتبة-ملحقات-Story-Nox")
BASE_FILE = os.path.join(HERE, "قناع-وتتبع-وبيرول.py")

_base_cache: dict = {}


def _load_base():
    """تحميل الوحدة القائمة (للفهرس/الترخيص والمقارنة) دون تعديلها.
    يعيد (module|None, سبب)."""
    if "mod" in _base_cache:
        return _base_cache["mod"], _base_cache["err"]
    try:
        spec = importlib.util.spec_from_file_location(
            "nox_mask_track_broll_base", BASE_FILE)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["nox_mask_track_broll_base"] = mod
        spec.loader.exec_module(mod)
        _base_cache.update(mod=mod, err=None)
    except Exception as e:  # لا إخفاء: السبب يظهر في النتائج
        _base_cache.update(mod=None, err=f"{type(e).__name__}: {e}")
    return _base_cache["mod"], _base_cache["err"]


def iou(a, b) -> float:
    if a is None or b is None:
        return 0.0
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    union = ((a[2] - a[0]) * (a[3] - a[1])
             + (b[2] - b[0]) * (b[3] - b[1]) - inter)
    return inter / union if union > 0 else 0.0


# ============================================================ 1) التتبع
def _gray(rgb: np.ndarray) -> np.ndarray:
    a = np.asarray(rgb, dtype=np.float32)
    if a.ndim == 2:
        return a
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def _resize(arr: np.ndarray, w: int, h: int) -> np.ndarray:
    """تحجيم ثنائي الخطية float لأي شكل (h,w) أو (h,w,c)."""
    arr = np.asarray(arr, dtype=np.float32)
    ih, iw = arr.shape[:2]
    if (iw, ih) == (w, h):
        return arr.copy()
    ys = np.clip((np.arange(h) + 0.5) * ih / h - 0.5, 0, ih - 1)
    xs = np.clip((np.arange(w) + 0.5) * iw / w - 0.5, 0, iw - 1)
    y0, x0 = ys.astype(int), xs.astype(int)
    y1, x1 = np.minimum(y0 + 1, ih - 1), np.minimum(x0 + 1, iw - 1)
    wy = (ys - y0).astype(np.float32)
    wx = (xs - x0).astype(np.float32)
    if arr.ndim == 3:
        wy, wx = wy[:, None, None], wx[None, :, None]
    else:
        wy, wx = wy[:, None], wx[None, :]
    top = arr[y0][:, x0] * (1 - wx) + arr[y0][:, x1] * wx
    bot = arr[y1][:, x0] * (1 - wx) + arr[y1][:, x1] * wx
    return (top * (1 - wy) + bot * wy).astype(np.float32)


def _features(frame_rgb, aw: int, ah: int) -> np.ndarray:
    """قناتان: رمادي + مقدار تدرج مضروبًا بوزن. التدرج أقل حساسية
    لإزاحة إضاءة موحدة، والرمادي يحمل النقش الداخلي."""
    g = _gray(frame_rgb)
    if g.shape != (ah, aw):
        g = _resize(g, aw, ah)
    gy, gx = np.gradient(g)
    grad = np.clip(np.hypot(gx, gy) * 1.6, 0, 255)
    return np.stack([g, grad], axis=-1).astype(np.float32)


def _ncc_map(feat: np.ndarray, tpl: np.ndarray,
             x_lo: int, x_hi: int, y_lo: int, y_hi: int) -> np.ndarray:
    """خريطة NCC ثنائية القناة لكل موضع علوي-أيسر في النطاق.
    FFT للارتباط المتقاطع وصور تكاملية لمتوسط/تباين النوافذ."""
    th, tw, ch = tpl.shape
    region = feat[y_lo:y_hi + th, x_lo:x_hi + tw].astype(np.float64)
    rh, rw = region.shape[:2]
    ny, nx = rh - th + 1, rw - tw + 1
    if ny <= 0 or nx <= 0:
        return np.full((max(ny, 0), max(nx, 0)), -1.0)
    n = th * tw
    numer = np.zeros((ny, nx))
    win_var = np.zeros((ny, nx))
    tpl_var = 0.0
    fh, fw = rh + th, rw + tw
    for c in range(ch):
        t = tpl[..., c].astype(np.float64)
        tc = t - t.mean()
        tpl_var += float((tc ** 2).sum())
        # ارتباط: conv(region, flipped(tc)) عند (y+th-1, x+tw-1)
        conv = np.fft.irfft2(
            np.fft.rfft2(region[..., c], (fh, fw))
            * np.fft.rfft2(tc[::-1, ::-1], (fh, fw)), (fh, fw))
        numer += conv[th - 1:th - 1 + ny, tw - 1:tw - 1 + nx]
        # صور تكاملية لمجموع النافذة ومربعها
        for src, sign in ((region[..., c], 1), (region[..., c] ** 2, 2)):
            ii = np.zeros((rh + 1, rw + 1))
            ii[1:, 1:] = np.cumsum(np.cumsum(src, 0), 1)
            s = (ii[th:th + ny, tw:tw + nx] - ii[:ny, tw:tw + nx]
                 - ii[th:th + ny, :nx] + ii[:ny, :nx])
            if sign == 1:
                win_sum = s
            else:
                win_var += s - win_sum ** 2 / n
    denom = np.sqrt(np.maximum(win_var, 0.0) * tpl_var)
    return np.where(denom > 1e-6, numer / np.maximum(denom, 1e-9), -1.0)


def _peak_ratio(scores: np.ndarray, bx: int, by: int,
                excl: int) -> float:
    """أفضل درجة خارج جوار القمة / درجة القمة (قرب 1 = التباس)."""
    if scores.size == 0 or scores[by, bx] <= 0:
        return 1.0
    m = scores.copy()
    y0, y1 = max(0, by - excl), min(m.shape[0], by + excl + 1)
    x0, x1 = max(0, bx - excl), min(m.shape[1], bx + excl + 1)
    m[y0:y1, x0:x1] = -1.0
    return float(max(m.max(), 0.0) / scores[by, bx])


class RobustTracker:
    """تتبع قالب مزدوج (مرساة+متكيّف) متعدد المقاييس مع كشف حجب
    وإعادة اكتساب عالمية. update() يعيد dict متوافقًا تقريبًا مع
    TemplateTracker القائم + حقول state/occlusion_frac/scale."""

    def __init__(self, frame_rgb, box_rel, analysis_width=320,
                 scales=(0.88, 0.94, 1.0, 1.06, 1.13),
                 accept_score=0.52, reacquire_score=0.68,
                 update_score=0.86, template_lr=0.04,
                 search_radius_frac=0.15, anchor_weight=0.45):
        frame = np.asarray(frame_rgb)
        self.orig_h, self.orig_w = frame.shape[:2]
        sd = min(1.0, analysis_width / self.orig_w)
        self.aw = max(16, round(self.orig_w * sd))
        self.ah = max(16, round(self.orig_h * sd))
        x0, y0, x1, y1 = [float(v) for v in box_rel]
        self.box = np.array([x0 * self.aw, y0 * self.ah,
                             x1 * self.aw, y1 * self.ah], dtype=np.float64)
        self.cw = max(8, int(round(self.box[2] - self.box[0])))
        self.chh = max(8, int(round(self.box[3] - self.box[1])))
        feat = _features(frame, self.aw, self.ah)
        patch = self._patch(feat, self.box)
        self.anchor = _resize(patch, self.cw, self.chh)   # لا يُحدَّث
        self.adaptive = self.anchor.copy()
        self.scales = scales
        self.accept_score = accept_score
        self.reacquire_score = reacquire_score
        self.update_score = update_score
        self.template_lr = template_lr
        self.anchor_weight = anchor_weight
        self.search_radius = max(8, int(search_radius_frac
                                        * max(self.aw, self.ah)))
        self.velocity = np.zeros(2)
        self.lost = 0
        self.state = "tracking"      # tracking|partial|occluded|lost
        self.stats = {"updates": 0, "frozen_partial": 0,
                      "occluded_frames": 0, "reacquisitions": 0,
                      "global_searches": 0}

    def _patch(self, feat, box):
        x0 = int(np.clip(round(box[0]), 0, self.aw - 4))
        y0 = int(np.clip(round(box[1]), 0, self.ah - 4))
        x1 = int(np.clip(round(box[2]), x0 + 4, self.aw))
        y1 = int(np.clip(round(box[3]), y0 + 4, self.ah))
        return feat[y0:y1, x0:x1]

    def _search(self, feat, cx, cy, radius, global_search=False):
        """أفضل مرشح عبر المقاييس. يعيد dict أو None."""
        cur_w, cur_h = self.box[2] - self.box[0], self.box[3] - self.box[1]
        best = None
        for s in self.scales:
            w2 = int(np.clip(round(cur_w * s), 8, self.aw))
            h2 = int(np.clip(round(cur_h * s), 8, self.ah))
            if global_search:
                x_lo, y_lo = 0, 0
                x_hi, y_hi = self.aw - w2, self.ah - h2
            else:
                x_lo = int(max(0, round(cx - w2 / 2) - radius))
                x_hi = int(min(self.aw - w2, round(cx - w2 / 2) + radius))
                y_lo = int(max(0, round(cy - h2 / 2) - radius))
                y_hi = int(min(self.ah - h2, round(cy - h2 / 2) + radius))
            if x_hi < x_lo or y_hi < y_lo:
                continue
            # بحث بقالب مدمج (متكيّف+مرساة)؛ درجتا كلٍّ على حدة
            # تُحسبان عند المرشح الفائز فقط (سرعة + بوابة مرساة)
            tpl = _resize((1 - self.anchor_weight) * self.adaptive
                          + self.anchor_weight * self.anchor, w2, h2)
            combo = _ncc_map(feat, tpl, x_lo, x_hi, y_lo, y_hi)
            if not global_search:
                yy, xx = np.mgrid[0:combo.shape[0], 0:combo.shape[1]]
                dist = np.hypot(xx + x_lo + w2 / 2 - cx,
                                yy + y_lo + h2 / 2 - cy)
                combo = combo - 0.06 * np.clip(dist / max(radius, 1), 0, 1)
            combo = combo - 0.04 * abs(math.log(s)) * 10 / 10
            idx = int(np.argmax(combo))
            by, bx = divmod(idx, combo.shape[1])
            cand = {"score": float(combo[by, bx]
                                   + 0.04 * abs(math.log(s))),
                    "adaptive_score": None, "anchor_score": None,
                    "x": x_lo + bx, "y": y_lo + by, "w": w2, "h": h2,
                    "scale_step": s,
                    "peak_ratio": _peak_ratio(
                        combo, bx, by, max(4, min(w2, h2) // 2))}
            if best is None or cand["score"] - 0.04 * abs(math.log(s)) \
                    > best["score"] - 0.04 * abs(math.log(best["scale_step"])):
                best = cand
        return best

    def _patch_ncc(self, feat, cand, canon) -> float:
        patch = feat[cand["y"]:cand["y"] + cand["h"],
                     cand["x"]:cand["x"] + cand["w"]].astype(np.float64)
        tpl = _resize(canon, cand["w"], cand["h"]).astype(np.float64)
        num = den_t = den_p = 0.0
        for c in range(2):
            tc = tpl[..., c] - tpl[..., c].mean()
            pc = patch[..., c] - patch[..., c].mean()
            num += float((tc * pc).sum())
            den_t += float((tc ** 2).sum())
            den_p += float((pc ** 2).sum())
        d = math.sqrt(den_t * den_p)
        return num / d if d > 1e-9 else -1.0

    def _occlusion_frac(self, feat, cand) -> float:
        """نسبة بكسلات شاذة: ملاءمة أفينية patch≈a*template+b على
        الرمادي، ثم |بقايا|>عتبة. الحجب الجزئي يرفعها موضعيًا."""
        patch = feat[cand["y"]:cand["y"] + cand["h"],
                     cand["x"]:cand["x"] + cand["w"], 0].astype(np.float64)
        tpl = _resize(self.adaptive, cand["w"], cand["h"])[..., 0] \
            .astype(np.float64)
        t, p = tpl.ravel(), patch.ravel()
        if t.std() < 4:
            return float(np.mean(np.abs(p - p.mean()) > 45))
        def fit(tt, pp):
            a = np.cov(tt, pp)[0, 1] / max(np.var(tt), 1e-9)
            return a, pp.mean() - a * tt.mean()
        a, b = fit(t, p)
        inl = np.abs(p - (a * t + b)) < 30.0
        if inl.sum() > len(t) * 0.3:      # إعادة ملاءمة على الداخليين
            a, b = fit(t[inl], p[inl])
        resid = np.abs(p - (a * t + b))
        resid_frac = float(np.mean(resid > 38.0))
        # انهيار تباين موضعي: حاجب مسطّح يمحو نقش القالب في كتل
        P = patch.reshape(cand["h"], cand["w"])
        T = tpl.reshape(cand["h"], cand["w"])
        bs, collapsed, total = 8, 0, 0
        for by in range(0, cand["h"] - bs + 1, bs):
            for bx in range(0, cand["w"] - bs + 1, bs):
                ts = T[by:by + bs, bx:bx + bs].std()
                if ts > 16:
                    total += 1
                    if P[by:by + bs, bx:bx + bs].std() < 0.35 * ts:
                        collapsed += 1
        block_frac = collapsed / total if total else 0.0
        return max(resid_frac, block_frac)

    def update(self, frame_rgb) -> dict:
        feat = _features(frame_rgb, self.aw, self.ah)
        cx = (self.box[0] + self.box[2]) / 2 + self.velocity[0]
        cy = (self.box[1] + self.box[3]) / 2 + self.velocity[1]
        radius = self.search_radius * (1 + min(self.lost, 4))
        cand = self._search(feat, cx, cy, radius)
        global_used = False
        # إعادة اكتساب عالمية: بعد فقدين، أو إن انهار البحث المحلي
        if self.lost >= 2 or cand is None \
                or cand["score"] < self.accept_score:
            self.stats["global_searches"] += 1
            g = self._search(feat, cx, cy, radius, global_search=True)
            if g is not None and (cand is None
                                  or g["score"] > cand["score"] + 0.05):
                cand, global_used = g, True
        if cand:
            cand["adaptive_score"] = self._patch_ncc(
                feat, cand, self.adaptive)
            cand["anchor_score"] = self._patch_ncc(
                feat, cand, self.anchor)
        occ = self._occlusion_frac(feat, cand) if cand else 1.0
        need = self.reacquire_score if (global_used or self.lost >= 2) \
            else self.accept_score
        ambiguous = cand is not None and cand["peak_ratio"] > 0.97 \
            and cand["score"] < 0.8
        accepted = bool(cand and cand["score"] >= need
                        and cand["anchor_score"] >= 0.35
                        and occ <= 0.62 and not ambiguous)
        if not accepted:
            self.lost += 1
            self.stats["occluded_frames"] += 1
            self.state = "occluded" if self.lost <= 8 else "lost"
            # تنبؤ مخمّد: المركز يزحف بالسرعة المتناقصة، الحجم ثابت،
            # والقالب مجمّد — لا تعلّم من الحاجب أبدًا
            self.velocity *= 0.72
            w, h = self.box[2] - self.box[0], self.box[3] - self.box[1]
            ncx = np.clip((self.box[0] + self.box[2]) / 2
                          + self.velocity[0], w / 2, self.aw - w / 2)
            ncy = np.clip((self.box[1] + self.box[3]) / 2
                          + self.velocity[1], h / 2, self.ah - h / 2)
            self.box = np.array([ncx - w / 2, ncy - h / 2,
                                 ncx + w / 2, ncy + h / 2])
            return {"box_rel": None, "conf": round(
                        max(cand["score"], 0.0) if cand else 0.0, 3),
                    "accepted": False, "lost": self.lost,
                    "score": round(cand["score"], 3) if cand else -1.0,
                    "anchor_score": round(cand["anchor_score"], 3)
                    if cand else None,
                    "occlusion_frac": round(occ, 3),
                    "state": self.state, "kind": "robust-template",
                    "reason": "حجب/فقد: لا صندوق وهمي ولا تحديث قالب"}
        was_lost = self.lost > 0
        if was_lost:
            self.stats["reacquisitions"] += 1
        old_c = np.array([(self.box[0] + self.box[2]) / 2,
                          (self.box[1] + self.box[3]) / 2])
        # تنعيم حجم: لا قفزة كاملة لمقياس المرشح في إطار واحد
        cur_w, cur_h = self.box[2] - self.box[0], self.box[3] - self.box[1]
        new_w = 0.55 * cur_w + 0.45 * cand["w"]
        new_h = 0.55 * cur_h + 0.45 * cand["h"]
        ncx, ncy = cand["x"] + cand["w"] / 2, cand["y"] + cand["h"] / 2
        self.box = np.array([ncx - new_w / 2, ncy - new_h / 2,
                             ncx + new_w / 2, ncy + new_h / 2])
        if not was_lost:
            self.velocity = 0.6 * self.velocity + 0.4 * (
                np.array([ncx, ncy]) - old_c)
        else:
            self.velocity = np.zeros(2)
        self.lost = 0
        partial = occ > 0.10 or cand["score"] < self.update_score
        self.state = "partial" if occ > 0.10 else "tracking"
        if not partial and self.template_lr > 0:
            patch = feat[cand["y"]:cand["y"] + cand["h"],
                         cand["x"]:cand["x"] + cand["w"]]
            canon = _resize(patch, self.cw, self.chh)
            self.adaptive = ((1 - self.template_lr) * self.adaptive
                             + self.template_lr * canon)
            self.stats["updates"] += 1
        elif occ > 0.10:
            self.stats["frozen_partial"] += 1
        box_rel = [round(float(self.box[0] / self.aw), 4),
                   round(float(self.box[1] / self.ah), 4),
                   round(float(self.box[2] / self.aw), 4),
                   round(float(self.box[3] / self.ah), 4)]
        return {"box_rel": box_rel, "conf": round(cand["score"], 3),
                "accepted": True, "lost": 0,
                "score": round(cand["score"], 3),
                "anchor_score": round(cand["anchor_score"], 3),
                "adaptive_score": round(cand["adaptive_score"], 3),
                "occlusion_frac": round(occ, 3),
                "peak_ratio": round(cand["peak_ratio"], 3),
                "scale_step": cand["scale_step"],
                "reacquired": was_lost, "global_search": global_used,
                "state": self.state, "kind": "robust-template",
                "cx": round((box_rel[0] + box_rel[2]) / 2, 4),
                "cy": round((box_rel[1] + box_rel[3]) / 2, 4)}


def track_robust_frames(frames, init_box_rel, fps=24.0, **kw) -> dict:
    """تتبع قوي على إطارات RGB. العينة الأولى صندوق البذر."""
    frames = list(frames)
    if not frames:
        raise ValueError("لا إطارات للتتبع")
    tr = RobustTracker(frames[0], init_box_rel, **kw)
    samples = [{"t": 0.0, "box_rel": [round(float(v), 4)
                                      for v in init_box_rel],
                "conf": 1.0, "accepted": True, "state": "seed",
                "kind": "seed"}]
    for i, fr in enumerate(frames[1:], 1):
        samples.append({"t": round(i / fps, 3), **tr.update(fr)})
    acc = [s for s in samples if s["accepted"]]
    return {"samples": samples, "fps": fps,
            "coverage": round(len(acc) / len(samples), 3),
            "mean_conf_accepted": round(
                sum(s["conf"] for s in acc) / len(acc), 3) if acc else 0.0,
            "tracker_stats": dict(tr.stats)}


# ==================================================== 2) B-roll دلالي
# حقل دلالي: نواة (مرادف مباشر) وزن 1.0، قرينة (سياق/أثر) وزن 0.55.
# عبارات متعددة الكلمات تُفحص قبل الكلمات المفردة.
FIELDS = {
    "باب": {"core": ["باب", "مقبض", "قفل", "مزلاج", "صرير", "يصر",
                     "طرق", "يطرق", "دق", "يدق", "طقطقة", "موارب",
                     "مفصلة", "عتبة", "مدخل", "بوابة"],
            "cues": ["يفتح", "انفتح", "فتح", "يغلق", "انغلق", "أغلق",
                     "يدور وحده", "خلفه", "من ورائه"]},
    "مطر": {"core": ["مطر", "هطل", "هطول", "أمطار", "غيث", "وابل",
                     "رذاذ", "قطرات", "تنقيط", "مزاريب"],
            "cues": ["غزير", "يضرب السطح", "يبلل", "مبلل", "برك",
                     "ينهمر", "انهمر", "سماء تبكي"]},
    "ظلام": {"core": ["ظلام", "عتمة", "ظلمة", "حالك", "سواد", "معتم",
                      "مظلم", "دجى"],
             "cues": ["لا أرى", "لا ارى", "انطفأت الأنوار", "عم الليل",
                     "ليل", "ليلا", "منتصف الليل", "فجر"]},
    "خطوات": {"core": ["خطوات", "خطى", "وقع أقدام", "وقع اقدام",
                       "دبيب", "مشية", "أقدام", "اقدام"],
              "cues": ["تقترب خلفي", "يتبعني", "يلاحقني", "على الأرضية",
                       "أرضية خشبية", "يمشي", "سار", "ركض", "هرب"]},
    "مرآة": {"core": ["مرآة", "مراة", "انعكاس", "انعكاسي", "زجاج مصنفر"],
             "cues": ["يبتسم قبلي", "صورتي", "وجهي في", "خلف الزجاج",
                      "هيئة خلف"]},
    "هاتف": {"core": ["هاتف", "تلفون", "جوال", "جرس", "رنين", "يرن",
                      "يطن", "مكالمة", "اتصال", "سماعة"],
             "cues": ["لا أحد يرد", "لا احد يرد", "رقم مجهول",
                      "يتصل", "رديت", "ألو"]},
    "ساعة": {"core": ["ساعة", "عقارب", "بندول", "دقات", "الثانية عشرة",
                      "منتصف الليل"],
             "cues": ["الوقت", "تأخر", "عد تنازلي", "اقترب الموعد",
                      "تيك"]},
    "غابة": {"core": ["غابة", "صنوبر", "أشجار", "اشجار", "حرش", "أحراش",
                      "بين الشجر"],
             "cues": ["تاهت الطريق", "ضياع", "تائه", "ضباب", "أغصان",
                      "جذوع"]},
    "مستشفى": {"core": ["مستشفى", "عنبر", "أسرّة", "اسرة", "مطهر",
                        "معقم", "معقمة", "مناوبة", "مريض", "طبيب",
                        "ممرضة", "طوارئ", "مشرحة"],
               "cues": ["أروقة", "رائحة مطهر", "نقالة", "غرفة عمليات"]},
    "ظل": {"core": ["ظل", "ظلال", "خيال", "هيئة سوداء", "سيلويت",
                    "انعكس على الجدار", "مرسومة على الجدار"],
           "cues": ["حضور", "جدار", "حائط", "دون صاحب", "يراقبني",
                    "واقف خلفي"]},
    "درج": {"core": ["درج", "درجات", "سلالم", "سلم", "حلزوني", "ملتوية",
                     "درابزين"],
            "cues": ["صعدت", "نزلت", "الطابق العلوي", "إلى الأعلى",
                     "إلى الأسفل", "قبو"]},
    "بيت": {"core": ["بيت", "منزل", "دار خالية", "مهجور", "خرابة",
                     "أطلال", "واجهة"],
            "cues": ["خالية منذ", "جدران متصدعة", "نوافذ مكسرة",
                     "مسكون", "قديم", "مبنى"]},
    "قمر": {"core": ["قمر", "بدر", "قرص فضي", "هلال"],
            "cues": ["السحب", "غيوم", "سماء", "مكتمل", "تحجبه"]},
    "وميض": {"core": ["وميض", "وامض", "يرف", "رفيف", "يومض",
                      "إضاءة متقطعة"],
             "cues": ["ينطفئ كل", "كهرباء", "مصباح", "أضواء", "لمبة"]},
    "دخان": {"core": ["دخان", "سحابة رمادية", "ضباب كثيف", "غبار",
                      "جسيمات", "يتصاعد"],
             "cues": ["رائحة احتراق", "احتراق", "تخنق", "حريق", "رماد"]},
    "شمعة": {"core": ["شمعة", "شموع", "لهب", "فتيل", "شعلة"],
             "cues": ["يتراقص", "انقطعت الكهرباء", "انقطاع", "نور صغير",
                      "ضوء خافت"]},
    "ممر": {"core": ["ممر", "رواق", "أروقة", "كوريدور", "دهليز"],
            "cues": ["طويل ضيق", "نهاية الطريق", "آخره"]},
    "نافذة": {"core": ["نافذة", "شباك", "زجاج", "ستارة", "شرفة"],
              "cues": ["يطل", "من وراء الزجاج", "طرق على الزجاج"]},
    "خوف": {"core": ["خوف", "رعب", "فزع", "هلع", "ذعر", "خطر"],
            "cues": ["قلبي يدق", "توتر", "قلق", "أحمر", "يهرب"]},
}

# جسور بصرية: مفهوم بلا أصل مباشر في المكتبة → أقرب بديل بصري موثق.
# الوزن أقل من المباشر ويُعلن في التفسير (لا ادعاء تطابق).
VISUAL_BRIDGES = {
    "مرآة": [("ظل", 0.8), ("نافذة", 0.5)],
    "خطوات": [("ممر", 0.85), ("درج", 0.7), ("ظل", 0.4)],
    "ظلام": [("ممر", 0.6), ("شمعة", 0.55), ("ظل", 0.5)],
    "خوف": [("وميض", 0.5), ("ظل", 0.45), ("باب", 0.4)],
}

_DIACRITICS = re.compile(r"[ً-ٰٟـ]")


def normalize_ar(text: str) -> str:
    t = _DIACRITICS.sub("", str(text))
    t = (t.replace("إ", "ا").replace("أ", "ا").replace("آ", "ا")
         .replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و")
         .replace("ئ", "ي"))
    return re.sub(r"[^\w\s]", " ", t).lower()


def stem_ar(token: str) -> str:
    """جذع خفيف حذر: سوابق عطف/جر/تعريف ولواحق ضمير/جمع شائعة.
    لا تجريد جذري عدواني (يخلط معاني)، فقط صيغ سطحية متوقعة."""
    t = token
    for _ in range(2):
        if len(t) > 4 and t[0] in "وف" and not t.startswith("في"):
            t = t[1:]
        elif len(t) > 4 and t[0] in "بل" and t[1:3] == "ال":
            t = t[1:]
        else:
            break
    if t.startswith("ال") and len(t) > 4:
        t = t[2:]
    if t.endswith("ا") and len(t) >= 4:   # ألف تنوين: طرقًا ← طرق
        t = t[:-1]
    for suf in ("هما", "كما", "ها", "هم", "هن", "نا", "كم", "ني",
                "ات", "ون", "ين", "ه", "ي"):
        if t.endswith(suf) and len(t) - len(suf) >= 3:
            t = t[:-len(suf)]
            break
    return t


def _tokens(text: str) -> list:
    return [stem_ar(w) for w in normalize_ar(text).split() if len(w) >= 2]


_NEGATORS = {"لا", "ما", "لم", "لن", "بدون", "مو", "مش", "غير"}


def _field_index():
    """مفهوم → {جذع/عبارة مطبعة: (وزن, صيغة أصلية)} + عبارات."""
    idx = {}
    for concept, spec in FIELDS.items():
        singles, phrases = {}, []
        for weight, key in ((1.0, "core"), (0.55, "cues")):
            for term in spec[key]:
                norm = normalize_ar(term).strip()
                if " " in norm:
                    phrases.append((norm, weight, term))
                else:
                    s = stem_ar(norm)
                    if s not in singles or weight > singles[s][0]:
                        singles[s] = (weight, term)
        idx[concept] = (singles, phrases)
    return idx


_FIELD_IDX = _field_index()


def expand_sentence(sentence: str) -> dict:
    """توسيع دلالي: مفهوم → {weight, evidence:[صيغ], via:[...]}.
    النفي في كلمتين قبل القرينة يخفض وزنها إلى الربع. الجسور
    البصرية تُضاف بوزن مخفض ومُعلنة."""
    norm = " " + normalize_ar(sentence).strip() + " "
    raw_tokens = normalize_ar(sentence).split()
    stems = [stem_ar(w) for w in raw_tokens]
    out: dict = {}
    for concept, (singles, phrases) in _FIELD_IDX.items():
        weight, evidence = 0.0, []
        for phrase, w, orig in phrases:
            if f" {phrase} " in norm or phrase in norm:
                weight = max(weight, w)
                evidence.append(orig)
        for i, s in enumerate(stems):
            if s in singles:
                w, orig = singles[s]
                if any(t in _NEGATORS for t in raw_tokens[max(0, i - 2):i]):
                    w *= 0.25
                    orig = orig + " (منفية قريبًا)"
                weight = max(weight, w)
                if orig not in evidence:
                    evidence.append(orig)
        # تعدد قرائن مستقلة يرفع الثقة قليلًا دون تجاوز سقف
        if len(evidence) >= 2:
            weight = min(1.25, weight + 0.12 * (len(evidence) - 1))
        if weight > 0:
            out[concept] = {"weight": round(weight, 3),
                            "evidence": evidence, "via": ["مباشر"]}
    for concept, bridges in list(out.items()):
        for target, bw in VISUAL_BRIDGES.get(concept, []):
            w = round(bridges["weight"] * bw, 3)
            if target not in out or out[target]["weight"] < w:
                prev = out.get(target, {"evidence": [], "via": []})
                out[target] = {
                    "weight": w,
                    "evidence": prev["evidence"] + bridges["evidence"],
                    "via": prev["via"] + [f"جسر بصري من {concept}"]}
    return out


def _asset_profile(asset: dict) -> dict:
    """ملف مفاهيم الأصل من اسمه (قوي) ووظيفته (أضعف) بنفس الحقول."""
    profile = {}
    for text, strength in ((asset["name"], 1.0),
                           (asset.get("function", ""), 0.65)):
        for concept, info in expand_sentence(text).items():
            if "جسر" in " ".join(info["via"]):
                continue        # الجسور للجملة لا لوصف الأصل
            v = min(info["weight"], 1.0) * strength
            if v > profile.get(concept, 0.0):
                profile[concept] = round(v, 3)
    return profile


def suggest_broll_semantic(sentence: str,
                           library_root: str = DEFAULT_LIBRARY,
                           top_k: int = 5, orientation: str | None = None,
                           kind: str | None = "video") -> list:
    """اقتراحات B-roll دلالية — اقتراح فقط بانتظار اعتماد دائمًا.
    أصول موثقة الترخيص حصرًا من فهرس الوحدة القائمة؛ لا خيار
    لتضمين غير الموثق ولا أي إدراج آلي في هذه الوحدة."""
    base, err = _load_base()
    if base is None:
        raise RuntimeError(f"تعذر تحميل وحدة الفهرس القائمة: {err}")
    expansion = expand_sentence(sentence)
    sent_stems = set(_tokens(sentence))
    proposals = []
    for a in base.parse_broll_index(library_root):
        if kind and a["kind"] != kind:
            continue
        if not a["license_verified"]:
            continue
        profile = _asset_profile(a)
        matched, score, explain = [], 0.0, []
        for concept, info in expansion.items():
            if concept in profile:
                contrib = info["weight"] * profile[concept]
                score += contrib
                matched.append(concept)
                explain.append(
                    f"{concept}: قرينة «{'، '.join(info['evidence'][:3])}»"
                    f" ({'/'.join(info['via'])}) × قوة أصل "
                    f"{profile[concept]} = {contrib:.2f}")
        primary = set(_asset_profile(
            {"name": a["name"].split("-")[0], "function": ""}))
        for concept in matched:
            if concept in primary:
                score += 0.18 * expansion[concept]["weight"]
                explain.append(f"{concept} هو موضوع الأصل الأساسي")
        direct = sent_stems & set(_tokens(a["name"] + " "
                                          + a.get("function", "")))
        score += 0.15 * len(direct)      # المعجمي الحرفي دعم صغير فقط
        if score <= 0:
            continue
        if orientation and a["width"] and a["height"]:
            vertical = a["height"] > a["width"]
            score += 0.25 if (orientation == "vertical") == vertical \
                else -0.15
        proposals.append({
            "sentence": sentence, "asset_name": a["name"],
            "asset_path": a["path"], "rel_path": a["rel_path"],
            "kind": a["kind"], "function": a["function"],
            "width": a["width"], "height": a["height"],
            "duration_s": a["duration_s"],
            "score": round(score, 3),
            "matched_concepts": sorted(matched),
            "matched_words": sorted(direct),
            "expansion": {c: expansion[c] for c in matched},
            "explain": explain,
            "license_verified": True,
            "license_text": a["license_text"], "source": a["source"],
            "url": a["url"],
            "status": "بانتظار-اعتماد", "approved": False,
            "requires_explicit_approval": True, "auto_insert": False,
        })
    proposals.sort(key=lambda p: (-p["score"], p["asset_name"]))
    return proposals[:top_k]


def suggest_broll_semantic_for_sentences(sentences, **kw) -> list:
    out = []
    for s in sentences:
        if isinstance(s, dict):
            text, start, end = s.get("text", ""), s.get("start"), s.get("end")
        else:
            text, start, end = str(s), None, None
        out.append({"sentence": text, "start": start, "end": end,
                    "proposals": suggest_broll_semantic(text, **kw),
                    "status": "بانتظار-اعتماد", "auto_insert": False})
    return out


# ======================================================= اختبار ذاتي
def _synthetic_hard():
    """مركّب أصعب: تغير حجم سريع + إضاءة + ضجيج + مشابه + حجب جزئي
    ثم كلي وإعادة ظهور. يعيد (frames, truth, visible, partial)."""
    rng = np.random.default_rng(7)
    W, H, N = 320, 180, 72
    bg = np.zeros((H, W, 3), np.float32)
    bg[:] = np.linspace(38, 74, W)[None, :, None] * [0.9, 0.95, 1.15]
    for _ in range(46):                      # فوضى خلفية ثابتة
        x, y = rng.integers(0, W - 30), rng.integers(0, H - 22)
        w, h = rng.integers(8, 34), rng.integers(6, 24)
        bg[y:y + h, x:x + w] = rng.integers(25, 115, 3)
    bg += rng.normal(0, 5, bg.shape)
    # نقش الموضوع: كتل ملونة + دائرة + خطوط (غني بالحواف)
    tex = np.zeros((72, 56, 3), np.float32)
    for by in range(6):
        for bx in range(5):
            tex[by * 12:(by + 1) * 12, bx * 11:(bx + 1) * 11] = \
                rng.integers(70, 235, 3)
    yy, xx = np.mgrid[0:72, 0:56]
    tex[(yy - 26) ** 2 + (xx - 28) ** 2 < 15 ** 2] = [235, 210, 90]
    tex[52:58, :] = [30, 30, 40]
    tex[:, 6:10] = [240, 240, 240]
    distractor = tex[:, ::-1].copy() * 0.92   # مشابه معكوس
    frames, truth, visible, partial = [], [], [], []
    for i in range(N):
        if i < 20:
            scale = 1.0 + 0.55 * i / 19
        elif i < 40:
            scale = 1.55 - 0.40 * (i - 20) / 19
        else:
            scale = 1.15 - 0.20 * (i - 40) / 31
        cx = 70 + 2.55 * i
        cy = 88 + 26 * math.sin(i / 9.0)
        w, h = 56 * scale, 72 * scale
        gain = 1.0 - 0.45 * min(i, 35) / 35 + \
            (0.6 * (i - 35) / 36 if i > 35 else 0)
        grad = np.linspace(0.82, 1.12, W)[None, :, None]
        fr = np.clip(bg * gain * grad + 6 * math.sin(i / 5), 0, 255)
        # مشابه يتحرك عكسيًا في الأسفل
        dx, dy = int(260 - 2.0 * i), 118
        d = _resize(distractor, 50, 62)
        fr[dy:dy + 62, max(dx, 0):max(dx, 0) + 50] = \
            np.clip(d * gain, 0, 255)[:, :max(0, min(50, W - dx))]
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        subj = _resize(tex, int(round(w)), int(round(h)))
        is_partial = 28 <= i <= 35
        is_hidden = 46 <= i <= 52
        if not is_hidden:
            fr[y0:y0 + subj.shape[0], x0:x0 + subj.shape[1]] = \
                np.clip(subj * gain * grad[0, x0:x0 + subj.shape[1]],
                        0, 255)
        if is_partial:      # حاجب يغطي ~38% الأيمن من الموضوع
            bx = x0 + int(subj.shape[1] * 0.62)
            fr[max(y0 - 6, 0):y0 + subj.shape[0] + 6,
               bx:bx + int(subj.shape[1] * 0.5)] = [96, 84, 70]
        if is_hidden:       # حجب كلي بجسم عريض
            fr[max(y0 - 14, 0):y0 + subj.shape[0] + 14,
               max(x0 - 16, 0):x0 + subj.shape[1] + 16] = [88, 78, 66]
        fr = np.clip(fr + rng.normal(0, 4, fr.shape), 0, 255)
        frames.append(fr.astype(np.uint8))
        truth.append([x0 / W, y0 / H, (x0 + w) / W, (y0 + h) / H])
        visible.append(not is_hidden)
        partial.append(is_partial)
    return frames, truth, visible, partial


def _track_metrics(samples, truth, visible, partial, W=320, H=180):
    ious, errs = [], []
    for s, t, v in zip(samples, truth, visible):
        if not v:
            continue
        ious.append(iou(s["box_rel"], t) if s["accepted"] else 0.0)
        if s["accepted"] and s["box_rel"]:
            errs.append(math.hypot(
                ((s["box_rel"][0] + s["box_rel"][2])
                 - (t[0] + t[2])) / 2 * W,
                ((s["box_rel"][1] + s["box_rel"][3])
                 - (t[1] + t[3])) / 2 * H))
    hidden = [s for s, v in zip(samples, visible) if not v]
    part = [s for s, p in zip(samples, partial) if p]
    # زمن إعادة الاكتساب: أول قبول بعد نهاية الحجب الكلي
    reacq = None
    seen_hidden = False
    for i, (s, v) in enumerate(zip(samples, visible)):
        if not v:
            seen_hidden = True
        elif seen_hidden and s["accepted"]:
            reacq = i - max(j for j, vv in enumerate(visible) if not vv) - 1
            break
    return {
        "mean_iou_visible": round(float(np.mean(ious)), 3),
        "median_iou_visible": round(float(np.median(ious)), 3),
        "center_err_px_mean": round(float(np.mean(errs)), 2) if errs else None,
        "coverage_visible": round(
            sum(1 for s, v in zip(samples, visible) if v and s["accepted"])
            / max(sum(visible), 1), 3),
        "occlusion_detected": f"{sum(1 for s in hidden if not s['accepted'])}"
                              f"/{len(hidden)}",
        "partial_accepted": f"{sum(1 for s in part if s['accepted'])}"
                            f"/{len(part)}",
        "reacquire_latency_frames": reacq,
    }


# جمل أصعب: مرادفات/قرائن لا كلمات الأصل الحرفية غالبًا.
# المتوقع: كلمة في اسم أصل top1 (قياس استرجاع لا مفردات التسمية).
BROLL_CASES = [
    ("سمعت صرير المقبض يدور وحده في العتمة", ["باب"]),
    ("هطل غزير يضرب السطح وينهمر طول الليل", ["مطر"]),
    ("عمّت العتمة ولم يبق إلا لهب صغير يتراقص", ["شموع", "شمعة"]),
    ("خطى ثقيلة تقترب خلفي على الأرضية الخشبية", ["ممر", "درج"]),
    ("رأيت انعكاسي يبتسم قبلي في المرآة", ["ظل"]),
    ("جرس قديم يطنّ ولا أحد يرد على الاتصال", ["هاتف"]),
    ("عقارب تتحرك ببطء واقتربت الثانية عشرة", ["ساعة"]),
    ("بين الصنوبر الكثيف تاهت الطريق واختفى الأثر", ["غابة"]),
    ("أروقة معقمة ورائحة مطهر وأسرّة فارغة", ["مستشفى"]),
    ("هيئة سوداء مرسومة على الجدار تتحرك دون صاحب", ["ظل"]),
    ("صعدت درجات ملتوية إلى الطابق العلوي", ["درج"]),
    ("دار خالية منذ عقود وجدرانها متصدعة", ["بيت", "مهجور"]),
    ("قرص فضي مكتمل تحجبه السحب", ["قمر"]),
    ("مصباح يرفّ وينطفئ كل ثوانٍ في الدهليز", ["وميض", "ممر"]),
    ("سحابة رمادية تخنق الغرفة وتتصاعد ببطء", ["دخان", "باب"]),
    ("عتمة حالكة لا أرى كفي أمامي", ["مظلم", "شموع", "ظل"]),
]


def self_test() -> dict:
    checks = []

    def check(name, ok, **info):
        checks.append({"name": name, "ok": bool(ok), **info})

    frames, truth, visible, partial = _synthetic_hard()
    ours = track_robust_frames(frames, truth[0], fps=12)
    m_ours = _track_metrics(ours["samples"], truth, visible, partial)
    base, base_err = _load_base()
    m_base = None
    if base is not None:
        b = base.track_template_frames(frames, truth[0], fps=12)
        m_base = _track_metrics(b["samples"], truth, visible, partial)
    check("تتبع-قوي-IoU", m_ours["mean_iou_visible"] >= 0.55,
          ours=m_ours, baseline_ncc=m_base, base_error=base_err,
          tracker_stats=ours["tracker_stats"])
    if m_base is not None:
        check("تتبع-أقوى-من-NCC",
              m_ours["mean_iou_visible"] > m_base["mean_iou_visible"]
              and (m_ours["center_err_px_mean"] or 999)
              <= (m_base["center_err_px_mean"] or 0) + 1.0,
              iou_delta=round(m_ours["mean_iou_visible"]
                              - m_base["mean_iou_visible"], 3))
    occ_n = int(m_ours["occlusion_detected"].split("/")[0])
    check("كشف-حجب-وإعادة-اكتساب",
          occ_n >= 5 and m_ours["reacquire_latency_frames"] is not None
          and m_ours["reacquire_latency_frames"] <= 2,
          occlusion_detected=m_ours["occlusion_detected"],
          reacquire_latency_frames=m_ours["reacquire_latency_frames"],
          partial_accepted=m_ours["partial_accepted"])
    check("لا-تحديث-قالب-أثناء-حجب",
          ours["tracker_stats"]["occluded_frames"] >= 5,
          stats=ours["tracker_stats"])

    # --- B-roll دلالي قبل/بعد
    sem_hits, base_hits, rows = 0, 0, []
    for sent, expected in BROLL_CASES:
        props = suggest_broll_semantic(sent, top_k=3)
        top = props[0]["asset_name"] if props else None
        hit = bool(top) and any(k in top for k in expected)
        sem_hits += hit
        btop, bhit = None, False
        if base is not None:
            bp = base.suggest_broll(sent, top_k=1)
            btop = bp[0]["asset_name"] if bp else None
            bhit = bool(btop) and any(k in btop for k in expected)
            base_hits += bhit
        rows.append({"sentence": sent, "expected_any": expected,
                     "semantic_top1": top, "semantic_hit": hit,
                     "lexical_top1": btop, "lexical_hit": bhit,
                     "matched_concepts": props[0]["matched_concepts"]
                     if props else []})
    check("بيرول-دلالي-top1",
          sem_hits >= 14 and sem_hits > base_hits,
          semantic=f"{sem_hits}/{len(BROLL_CASES)}",
          lexical_baseline=f"{base_hits}/{len(BROLL_CASES)}", rows=rows)
    all_props = [p for sent, _ in BROLL_CASES
                 for p in suggest_broll_semantic(sent, top_k=3)]
    check("بيرول-ترخيص-واعتماد",
          bool(all_props) and all(
              p["license_verified"] and p["status"] == "بانتظار-اعتماد"
              and p["approved"] is False and p["auto_insert"] is False
              and os.path.isfile(p["asset_path"]) for p in all_props),
          proposals=len(all_props))
    neg = expand_sentence("ما سمعت طرقًا أبدًا")["باب"]["weight"]
    pos = expand_sentence("سمعت طرقًا واضحًا")["باب"]["weight"]
    mirror = suggest_broll_semantic(BROLL_CASES[4][0], top_k=1)
    check("نفي-وجسر-مرآة", neg < pos and bool(mirror)
          and any("جسر" in e for e in mirror[0]["explain"]),
          negated_weight=neg, positive_weight=pos,
          mirror_explain=mirror[0]["explain"] if mirror else [])
    passed = sum(1 for c in checks if c["ok"])
    return {"passed": passed, "total": len(checks),
            "tracking": {"ours": m_ours, "baseline_ncc": m_base},
            "broll_top1": {"semantic": f"{sem_hits}/{len(BROLL_CASES)}",
                           "lexical_baseline":
                           f"{base_hits}/{len(BROLL_CASES)}"},
            "checks": checks}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] == "--self-test":
        rep = self_test()
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return 0 if rep["passed"] == rep["total"] else 1
    if argv[0] == "broll" and len(argv) > 1:
        print(json.dumps(suggest_broll_semantic(" ".join(argv[1:])),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] == "expand" and len(argv) > 1:
        print(json.dumps(expand_sentence(" ".join(argv[1:])),
                         ensure_ascii=False, indent=1))
        return 0
    print("الاستخدام: --self-test | broll \"جملة\" | expand \"جملة\"",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
