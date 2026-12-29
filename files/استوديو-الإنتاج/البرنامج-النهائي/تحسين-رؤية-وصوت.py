# -*- coding: utf-8 -*-
"""
تحسين-رؤية-وصوت.py — عامل ب، جولة أعلى التحسينات (19 ديسمبر 2026).

(1) كشف وجه/موضوع أقوى خوارزميًا، و(2) صوت أنظف محليًا بـffmpeg.
بلا ثري دي، بلا نشر، بلا مدفوع، بلا تنزيل.

فحص الجهاز الفعلي قبل البناء:
  - لا cv2 ولا mediapipe ولا torch ولا ultralytics في بيئة النظام.
  - onnxruntime موجود فقط داخل ~/workspace/tools/asr-venv ومعه
    silero_vad_v6.onnx (كشف كلام، ليس وجهًا) — لا نموذج وجه على القرص.
  - نموذج dpdfnet8_48khz_hr.onnx موجود داخل مشروع B Studio الملغي
    بترخيص غير موثق هنا — مستبعد عمدًا (لا نموذج بلا ترخيص واضح).
  - المتاح: numpy + scipy + PIL + ffmpeg 8.1.2 (afftdn/anlmdn/
    bandreject/highpass/loudnorm/ebur128 موجودة فعلًا).
إذن: تحسين خوارزمي للكاشف الحالي (مميزات-رؤية.py) لا استبداله.

ما يضيفه الكاشف v2 فوق الحالي (الذي يرفض الملثم/الجانبي/الساكن):
  أ) رأس+كتفان من مقدمة/خلفية حدود الإطار: مكوّن أمامي بملف عرض
     (رأس أضيق، عنق، كتفان أعرض) — يكشف الملثم والساكن بلا بشرة
     وبلا حركة، ويقدّر صندوق الرأس من صف العنق.
  ب) بشرة جزئية (شريط جبهة/عينين فوق لثام): مكوّن بشرة صغير مع
     عينين داكنتين يُوسَّع هندسيًا لصندوق رأس كامل.
  ج) جانبي (بروفايل): مكوّن بشرة طويل بعين واحدة داكنة في الثلث
     العلوي الأمامي، دون اشتراط تناظر مرآتي.
  د) تأكيد زمني في التتبع: مرشح الرأس/الساكن يحتاج ظهورًا في
     عينتين من ثلاث متتالية قبل القبول (قمع إنذارات عابرة).
  رفض الثقة المنخفضة باقٍ: عتبة 0.45، ودونها best=None صراحة.
  لا كشف هوية ولا تعرّف على أشخاص — صناديق موضع فقط.

الصوت: تحليل (أرضية ضجيج، همهمة 50/60 وهارمونياتها، SNR تقديري،
LUFS/ذروة حقيقية بـloudnorm) ثم سلسلة تكيّفية: highpass 70Hz +
بوابة طيفية STFT بخنق حزم الهمهمة المكتشفة فقط + loudnorm
بمرورين إلى الهدف، وبوابة قبول LUFS/ذروة/تحسّن SNR في التقرير.

الدمج المقترح في برنامج.py (سطر واحد بجانب vision_mod، دون تعديله هنا):
    def vision_audio_v2_mod():
        return _load("final_vision_audio_v2",
                     os.path.join(HERE, "تحسين-رؤية-وصوت.py"))
  واستبدال استدعاء العوائق التلقائية (داخل layered_captions) بـ:
    vis = vision_audio_v2_mod(); track = vis.track_video_v2(base)
    auto_obs = vis.obstacles_from_track(track, info0["width"],
                                        info0["height"], expand_down_frac=0.6)
  وتنظيف الصوت قبل التصدير/بعده اختياريًا خلف علم جديد --clean-audio:
    rep = vision_audio_v2_mod().clean_audio(src, dst)  # بوابته في rep["gate"]

حدود صريحة: ليس نموذج وجوه؛ خلفية مزدحمة بلون الملابس أو رأس
مقطوع بالحافة أو إضاءة قاسية قد تُرفض أو تُخطأ. الأرقام على عينات
مرسومة/مركبة معلومة الحقيقة، لا على راوٍ حقيقي موسوم بعد.
"""
import importlib.util
import json
import os
import subprocess
import sys

import numpy as np

MIN_CONF = 0.45
HERE = os.path.dirname(os.path.abspath(__file__))
_old = None


def _vision_old():
    """الكاشف الحالي مميزات-رؤية.py — نعيد استخدام بدائياته لا نكررها."""
    global _old
    if _old is None:
        spec = importlib.util.spec_from_file_location(
            "vision_old_for_v2", os.path.join(HERE, "مميزات-رؤية.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules["vision_old_for_v2"] = mod
        spec.loader.exec_module(mod)
        _old = mod
    return _old


def detector_status_v2() -> dict:
    st = _vision_old().detector_status()
    st.update({
        "backend_v2": "old(face+motion) + head-shoulders fg-profile "
                      "+ partial-skin-expand + profile-eye (numpy/scipy/PIL)",
        "face_model_on_disk": False,
        "excluded_unclear_license": "dpdfnet onnx داخل مشروع ملغي — لم يُستخدم",
        "audio_backend": "scipy STFT spectral-gate + hum-bin notch + ffmpeg loudnorm 2-pass",
    })
    return st


# ============================================================ رؤية v2
def _fg_mask(small: np.ndarray) -> np.ndarray:
    """مقدمة = بعد لوني عن نموذج خلفية من حدود الإطار (وسيط+MAD).
    جدار الاستوديو يهيمن على الحدود عادة؛ الراوي في الوسط مقدمة."""
    h, w = small.shape[:2]
    b = max(3, w // 32)
    # نموذج خلفية لكل صف من شريطي اليمين/اليسار: يتحمل تدرج الإضاءة
    # العمودي وجذعًا يلامس أسفل الإطار (نموذج الحدود الكلي يفشل فيهما)
    left = np.median(small[:, :b], axis=1, keepdims=True)    # Hx1x3
    right = np.median(small[:, -b:], axis=1, keepdims=True)
    # مقياس تشتت من فرق الشريطين عن وسيطهما المشترك، بسقف حتى لا
    # يرفع ديكور جانبي العتبة فيبتلع رأسًا قريب اللون من الجدار
    strips = np.concatenate([small[:, :b], small[:, -b:]], axis=1)
    row_med = np.median(strips, axis=1, keepdims=True)
    mad = np.minimum(np.median(np.abs(strips - row_med), axis=(0, 1)),
                     14.0) + 6.0
    a = small.astype(float)
    dist = np.minimum(
        np.sqrt((((a - left) / mad) ** 2).sum(axis=2)),
        np.sqrt((((a - right) / mad) ** 2).sum(axis=2)))
    return dist > 3.0


def _skin_strict(rgb):
    """بشرة أشد من قناع الوحدة القائمة: جدار بلون قريب من البشرة
    (انتشار لوني صغير) لا يمر. للبشرة الجزئية/البروفايل فقط."""
    a = rgb.astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (_vision_old().skin_mask(rgb) & ((r - g) > 14)
            & ((a.max(axis=2) - a.min(axis=2)) > 30))


def _width_profile(mask: np.ndarray, box):
    x0, y0, x1, y1 = box
    crop = mask[y0:y1, x0:x1]
    widths = crop.sum(axis=1).astype(float)
    if len(widths) >= 5:  # تنعيم خفيف
        k = np.ones(5) / 5
        widths = np.convolve(np.pad(widths, 2, mode="edge"), k, "valid")
    # مركز كل صف (لصندوق الرأس)
    centers = np.full(len(widths), (x1 - x0) / 2.0)
    for i in range(crop.shape[0]):
        xs = np.where(crop[i])[0]
        if len(xs):
            centers[i] = (xs[0] + xs[-1]) / 2.0
    return widths, centers


def _head_shoulders(small, fg):
    """مرشحو رأس+كتفان من مكوّنات المقدمة. يعيد قائمة كشوفات."""
    old = _vision_old()
    sh, sw = small.shape[:2]
    out = []
    try:
        from scipy import ndimage
        fg_er = ndimage.binary_erosion(fg, iterations=2)
    except Exception:
        fg_er = fg
    for comp in old._components(old._dilate(fg_er),
                                min_area=max(60, sw * sh // 300)):
        x0, y0, x1, y1 = comp["box"]
        bw, bh = x1 - x0, y1 - y0
        area_frac = comp["area"] / (sw * sh)
        if not (0.02 <= area_frac <= 0.75 and bh >= 0.22 * sh
                and bw >= 0.14 * sw and comp["fill"] >= 0.42
                and y0 <= 0.55 * sh):
            continue
        widths, centers = _width_profile(fg, comp["box"])
        if len(widths) < 16:
            continue
        # مسح قمة-عنق-كتفين: أفضل صف رأس في أول 50% يتبعه عنق أضيق
        # ثم اتساع؛ أعرض صف وحده قد يكون الجذع لا الرأس
        best_hs = None
        for rh_c in range(2, max(4, int(bh * 0.50))):
            wh_c = widths[rh_c]
            if wh_c < 0.10 * sw or wh_c > 0.85 * sw:
                continue
            dip_end = min(bh, rh_c + max(6, int(bh * 0.38)))
            rn_c = rh_c + int(np.argmin(widths[rh_c:dip_end]))
            if rn_c <= rh_c + 2:
                continue
            wn_c = widths[rn_c]
            ws_c = widths[rn_c:].max() if rn_c < bh else wn_c
            neck_c, sh_c = wn_c / wh_c, ws_c / wh_c
            head_h_c = rn_c  # من قمة المكوّن إلى العنق تقريبًا
            if neck_c > 0.90 or not (0.50 <= wh_c / max(head_h_c, 1) <= 1.20):
                continue
            score = (0.90 - neck_c) + 0.6 * min(0.6, max(0.0, sh_c - 1.0))
            if best_hs is None or score > best_hs[0]:
                best_hs = (score, rh_c, wh_c, rn_c, wn_c, ws_c)
        if best_hs is None:
            continue
        _, rh, wh, rn, wn, ws = best_hs
        neck_ratio = wn / max(wh, 1)          # عنق أضيق من الرأس
        shoulder_ratio = ws / max(wh, 1)      # كتفان أعرض من الرأس
        top_round = widths[min(2, bh - 1)] / max(wh, 1)  # قمة مدوّرة
        # كتفان أعرض، أو عنق واضح جدًا وحده (جذع بلون الخلفية/مقصوص)
        if not (neck_ratio <= 0.90 and top_round <= 0.95
                and (shoulder_ratio >= 1.10 or neck_ratio <= 0.78)):
            continue
        # صندوق الرأس: من القمة إلى العنق، بعرض الرأس حول مركزه
        cx_head = x0 + centers[rh]
        hx0, hx1 = cx_head - wh / 2, cx_head + wh / 2
        hy0, hy1 = y0, y0 + rn
        if hy1 - hy0 < 0.55 * wh:   # رأس مسطّح جدًا: ليس رأسًا
            continue
        # إشارات تأكيد داخل صندوق الرأس
        hx0i, hx1i = int(max(0, hx0)), int(min(sw, hx1))
        hy0i, hy1i = int(max(0, hy0)), int(min(sh, hy1))
        if float(fg[hy0i:hy1i, hx0i:hx1i].mean()) < 0.52:
            continue  # صندوق رأس مفرّغ (نبات/ستارة) ليس رأسًا
        head_crop = small[hy0i:hy1i, hx0i:hx1i]
        skin_frac = float(_skin_strict(head_crop).mean()) \
            if head_crop.size else 0.0
        eye = old._eye_band_score(small, (hx0i, hy0i, hx1i, hy1i))
        shape = (0.35 * min(1.0, (0.88 - neck_ratio) / 0.35 + 0.4)
                 + 0.35 * min(1.0, (shoulder_ratio - 1.0) / 0.8)
                 + 0.30 * comp["fill"])
        conf = 0.38 + 0.34 * shape + 0.14 * min(1.0, skin_frac / 0.25) \
            + 0.14 * eye
        # بلا بشرة وبلا عينين (ظهر رأس/لثام كامل): سقف صادق
        if skin_frac < 0.03 and eye < 0.15:
            conf = min(conf, 0.68)
        kind = "masked_head" if (skin_frac >= 0.03 or eye >= 0.15) \
            else "subject_still"
        box_rel = [round(max(0, hx0) / sw, 4), round(hy0 / sh, 4),
                   round(min(sw, hx1) / sw, 4), round(hy1 / sh, 4)]
        out.append({
            "kind": kind, "box_rel": box_rel,
            "cx": round((box_rel[0] + box_rel[2]) / 2, 4),
            "cy": round((box_rel[1] + box_rel[3]) / 2, 4),
            "conf": round(float(conf), 3),
            "accepted": bool(conf >= MIN_CONF),
            "signals": {"neck_ratio": round(float(neck_ratio), 3),
                        "shoulder_ratio": round(float(shoulder_ratio), 3),
                        "fill": round(float(comp["fill"]), 3),
                        "skin_frac_head": round(skin_frac, 3),
                        "eye_band": eye,
                        "fg_area_frac": round(float(area_frac), 4)}})
    # رأس منفصل عن الكتفين لونيًا (عنق بلون الجدار): كتلة بيضاوية
    # فوق كتلة أعرض أسفلها (كتفان) — ساكن/هودي بلا بشرة
    for comp in old._components(old._dilate(fg_er),
                                min_area=max(40, sw * sh // 800)):
        x0, y0, x1, y1 = comp["box"]
        bw, bh = x1 - x0, y1 - y0
        area_frac = comp["area"] / (sw * sh)
        aspect = bw / max(1, bh)
        if not (0.008 <= area_frac <= 0.12 and 0.58 <= aspect <= 1.90
                and comp["fill"] >= 0.50 and bw >= 0.13 * sw
                and y0 <= 0.45 * sh and bh >= 0.07 * sh):
            continue
        below = fg[y1:min(sh, y1 + int(0.30 * sh)),
                   max(0, x0 - bw // 2):min(sw, x1 + bw // 2)]
        shoulder_mass = float(below.mean()) if below.size else 0.0
        # عرض الكتلة أسفل الرأس مقارنة بعرضه
        below_w = 0
        if below.size:
            rows_w = below.sum(axis=1)
            below_w = float(np.percentile(rows_w, 80)) if len(rows_w) else 0
        if not (shoulder_mass >= 0.18 and below_w >= 1.05 * bw):
            continue
        head_crop = small[y0:y1, x0:x1]
        skin_frac = float(_skin_strict(head_crop).mean())
        eye = old._eye_band_score(small, comp["box"])
        conf = 0.46 + 0.16 * comp["fill"] + 0.10 * min(1.0, shoulder_mass / 0.4) \
            + 0.12 * min(1.0, skin_frac / 0.25) + 0.10 * eye
        if skin_frac < 0.03 and eye < 0.15:
            conf = min(conf, 0.66)
        kind = "masked_head" if (skin_frac >= 0.03 or eye >= 0.15) \
            else "subject_still"
        # الكتلة قد تكون شريط وسط الرأس فقط؛ وسّع عموديًا لارتفاع
        # رأس مقدّر من العرض حول مركزها
        est_h = max(bh, bw / 0.78)
        cy_px = (y0 + y1) / 2
        ey0 = max(0.0, cy_px - est_h / 2)
        ey1 = min(float(sh), cy_px + est_h / 2)
        box_rel = [round(x0 / sw, 4), round(ey0 / sh, 4),
                   round(x1 / sw, 4), round(ey1 / sh, 4)]
        out.append({
            "kind": kind, "box_rel": box_rel,
            "cx": round((box_rel[0] + box_rel[2]) / 2, 4),
            "cy": round((box_rel[1] + box_rel[3]) / 2, 4),
            "conf": round(float(conf), 3),
            "accepted": bool(conf >= MIN_CONF),
            "signals": {"head_blob_aspect": round(float(aspect), 3),
                        "fill": round(float(comp["fill"]), 3),
                        "shoulder_mass_below": round(shoulder_mass, 3),
                        "skin_frac_head": round(skin_frac, 3),
                        "eye_band": eye}})
    return out


def _dark_blobs(small, box):
    """كتل داكنة صغيرة داخل صندوق (عيون محتملة): مراكز نسبية للصندوق."""
    old = _vision_old()
    x0, y0, x1, y1 = [int(v) for v in box]
    crop = small[y0:y1, x0:x1]
    if crop.size == 0:
        return []
    luma = crop.astype(float).mean(axis=2)
    dark = luma < max(40.0, 0.42 * np.percentile(luma, 78))
    blobs = []
    for c in old._components(dark, min_area=3):
        bx0, by0, bx1, by1 = c["box"]
        bw, bh = bx1 - bx0, by1 - by0
        if bw > 0.45 * (x1 - x0) or bh > 0.30 * (y1 - y0):
            continue
        blobs.append({"cx": (bx0 + bx1) / 2 / max(1, x1 - x0),
                      "cy": (by0 + by1) / 2 / max(1, y1 - y0),
                      "area_frac": c["area"] / crop.shape[0] / crop.shape[1]})
    return blobs


def _partial_skin_and_profile(small):
    """بشرة جزئية فوق لثام (توسيع هندسي) + بروفايل جانبي بعين واحدة."""
    old = _vision_old()
    sh, sw = small.shape[:2]
    smask = _skin_strict(small)
    out = []
    for comp in old._components(old._dilate(smask),
                                min_area=max(15, sw * sh // 6000)):
        x0, y0, x1, y1 = comp["box"]
        bw, bh = x1 - x0, y1 - y0
        area_frac = comp["area"] / (sw * sh)
        if not (0.002 <= area_frac <= 0.20 and bw >= 0.06 * sw):
            continue
        aspect = bw / max(1, bh)
        # (ب) شريط جبهة/عينين: عريض قصير + عينان داكنتان داخله/تحته
        if aspect >= 1.1 and bh <= 0.16 * sh:
            blobs = [b for b in _dark_blobs(
                small, (x0, y0, x1, min(sh, y1 + bh)))
                if 0.1 <= b["cx"] <= 0.9]
            eyes = [b for b in blobs if b["area_frac"] >= 0.002]
            left = [b for b in eyes if b["cx"] < 0.5]
            right = [b for b in eyes if b["cx"] >= 0.5]
            if left and right:
                head_w = bw * 1.12
                head_h = head_w / 0.78
                cx = (x0 + x1) / 2
                hy0 = max(0.0, y0 - 0.16 * head_h)
                box_rel = [round(max(0, cx - head_w / 2) / sw, 4),
                           round(hy0 / sh, 4),
                           round(min(sw, cx + head_w / 2) / sw, 4),
                           round(min(sh, hy0 + head_h) / sh, 4)]
                conf = min(0.82, 0.52 + 0.20 * comp["fill"]
                           + 0.10 * min(1.0, area_frac / 0.02))
                out.append({
                    "kind": "masked_head", "box_rel": box_rel,
                    "cx": round((box_rel[0] + box_rel[2]) / 2, 4),
                    "cy": round((box_rel[1] + box_rel[3]) / 2, 4),
                    "conf": round(float(conf), 3),
                    "accepted": bool(conf >= MIN_CONF),
                    "signals": {"skin_strip_aspect": round(float(aspect), 3),
                                "eyes_found": len(eyes),
                                "fill": round(float(comp["fill"]), 3)}})
                continue
        # (ج) بروفايل: بشرة طويلة + عين واحدة في الثلث العلوي
        if 0.35 <= aspect <= 1.0 and bh >= 0.12 * sh \
                and comp["fill"] >= 0.45:
            blobs = [b for b in _dark_blobs(small, comp["box"])
                     if b["cy"] <= 0.45 and b["area_frac"] >= 0.003]
            # عين البروفايل قرب الحافة الأمامية لا في المنتصف تمامًا
            edge_eyes = [b for b in blobs
                         if b["cx"] <= 0.38 or b["cx"] >= 0.62]
            if edge_eyes:
                # البشرة نصف الرأس الجانبي؛ وسّع عكس اتجاه العين
                # ليشمل الشعر/مؤخرة الرأس
                expand = bw * 0.55
                if edge_eyes[0]["cx"] >= 0.62:
                    ex0, ex1 = x0 - expand, x1
                else:
                    ex0, ex1 = x0, x1 + expand
                box_rel = [round(max(0, ex0) / sw, 4), round(y0 / sh, 4),
                           round(min(sw, ex1) / sw, 4), round(y1 / sh, 4)]
                conf = min(0.78, 0.48 + 0.22 * comp["fill"]
                           + 0.10 * min(1.0, area_frac / 0.03))
                out.append({
                    "kind": "profile_head", "box_rel": box_rel,
                    "cx": round((box_rel[0] + box_rel[2]) / 2, 4),
                    "cy": round((box_rel[1] + box_rel[3]) / 2, 4),
                    "conf": round(float(conf), 3),
                    "accepted": bool(conf >= MIN_CONF),
                    "signals": {"aspect": round(float(aspect), 3),
                                "edge_eye_cx": round(edge_eyes[0]["cx"], 3),
                                "fill": round(float(comp["fill"]), 3)}})
    return out


def _iou(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    union = ((a[2] - a[0]) * (a[3] - a[1])
             + (b[2] - b[0]) * (b[3] - b[1]) - inter)
    return inter / union if union > 0 else 0.0


_PRIORITY = {"face_like": 0, "masked_head": 1, "profile_head": 2,
             "subject_still": 3, "subject": 4}


def detect_in_frame_v2(rgb, prev_rgb=None, min_conf=MIN_CONF) -> dict:
    """نفس عقد detect_in_frame الحالي + مرشحي v2. best مقبول فقط،
    وإلا refused=True بسبب — لا صندوق مخترع دون العتبة."""
    old = _vision_old()
    base = old.detect_in_frame(rgb, prev_rgb, min_conf=min_conf)
    small = old._downscale(np.asarray(rgb))
    extra = _head_shoulders(small, _fg_mask(small)) \
        + _partial_skin_and_profile(small)
    detections_base = []
    for d in extra:
        d["accepted"] = bool(d["conf"] >= min_conf)
    for d in base["detections"]:
        if d["kind"] == "face_like":  # صندوق البشرة يفوّت خط الشعر
            b = d["box_rel"]
            hh = b[3] - b[1]
            d = dict(d)
            d["box_rel"] = [round(max(0, b[0] - 0.03 * (b[2] - b[0])), 4),
                            round(max(0, b[1] - 0.14 * hh), 4),
                            round(min(1, b[2] + 0.03 * (b[2] - b[0])), 4),
                            b[3]]
            d["cy"] = round((d["box_rel"][1] + d["box_rel"][3]) / 2, 4)
        detections_base.append(d)
    detections = detections_base + extra
    # إزالة تكرار: نفس الموضع (IoU>0.5) يبقى الأعلى أولوية ثم ثقة
    def _prio(d):
        pr = _PRIORITY.get(d["kind"], 9)
        if d["kind"] == "face_like":
            bw = (d["box_rel"][2] - d["box_rel"][0]) * small.shape[1]
            bh = (d["box_rel"][3] - d["box_rel"][1]) * small.shape[0]
            if bw / max(bh, 1e-6) < 0.62:
                pr = 2.5  # نصف وجه جانبي: البروفايل الموسّع أدق
        return (pr, -d["conf"])
    detections.sort(key=_prio)
    kept = []
    for d in detections:
        if any(_iou(d["box_rel"], k["box_rel"]) > 0.5 for k in kept):
            continue
        kept.append(d)
    kept.sort(key=_prio)
    accepted = [d for d in kept if d["accepted"]]
    best = accepted[0] if accepted else None
    return {"detections": kept, "best": best, "refused": best is None,
            "reason": None if best else (
                base.get("reason") or "لا كشف فوق عتبة الثقة (v2)"),
            "min_conf": min_conf, "status": detector_status_v2()}


def track_video_v2(path, sample_fps=5.0, max_seconds=None,
                   min_conf=MIN_CONF, hold_seconds=0.8) -> dict:
    """تتبع v2 بنفس صيغة track_video الحالي (تتوافق مع
    obstacles_from_track) + تأكيد زمني 2-من-3 لمرشحي الرأس/الساكن
    وتنعيم EMA وبوابة قفزة وإمساك قصير كالحالي."""
    old = _vision_old()
    info = old._probe(path)
    aw = old.ANALYSIS_WIDTH
    ah = max(2, round(info["height"] * aw / info["width"]) // 2 * 2)
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if max_seconds:
        cmd += ["-t", str(max_seconds)]
    cmd += ["-vf", f"fps={sample_fps},scale={aw}:{ah}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fb = aw * ah * 3
    n = len(raw) // fb
    raw_best, prev = [], None
    for i in range(n):
        frame = np.frombuffer(raw[i * fb:(i + 1) * fb],
                              dtype=np.uint8).reshape(ah, aw, 3)
        raw_best.append(detect_in_frame_v2(frame, prev,
                                           min_conf=min_conf)["best"])
        prev = frame.copy()
    # تأكيد 2-من-3: كشف رأس/ساكن وحيد معزول يُرفض (إنذار عابر)
    confirmed = []
    for i, b in enumerate(raw_best):
        if b is None:
            confirmed.append(None)
            continue
        if b["kind"] in ("face_like", "subject"):
            confirmed.append(b)
            continue
        neigh = [raw_best[j] for j in (i - 1, i + 1)
                 if 0 <= j < n and raw_best[j] is not None
                 and _iou(raw_best[j]["box_rel"], b["box_rel"]) > 0.3]
        confirmed.append(b if neigh else None)
    samples, smoothed, last_t, pending = [], None, None, None
    for i, best in enumerate(confirmed):
        t = round(i / sample_fps, 3)
        if best is not None and smoothed is not None:
            jump = abs(best["cx"] - (smoothed[0] + smoothed[2]) / 2)
            if jump > 0.40:
                if pending is None or abs(best["cx"] - pending) > 0.15:
                    pending, best = best["cx"], None
                else:
                    pending, smoothed = None, None
            else:
                pending = None
        if best is not None:
            box = best["box_rel"]
            if smoothed is not None:
                a = 0.35 + 0.45 * best["conf"]
                box = [round(a * box[k] + (1 - a) * smoothed[k], 4)
                       for k in range(4)]
            smoothed, last_t = box, t
            samples.append({"t": t, "box_rel": box,
                            "cx": round((box[0] + box[2]) / 2, 4),
                            "cy": round((box[1] + box[3]) / 2, 4),
                            "conf": best["conf"], "kind": best["kind"],
                            "accepted": True, "held": False})
        elif smoothed is not None and last_t is not None \
                and t - last_t <= hold_seconds:
            decay = max(0.0, 1 - (t - last_t) / max(hold_seconds, 1e-6))
            samples.append({"t": t, "box_rel": smoothed,
                            "cx": round((smoothed[0] + smoothed[2]) / 2, 4),
                            "cy": round((smoothed[1] + smoothed[3]) / 2, 4),
                            "conf": round(0.4 * decay, 3), "kind": "held",
                            "accepted": False, "held": True})
        else:
            smoothed = None
            samples.append({"t": t, "box_rel": None, "cx": 0.5, "cy": 0.5,
                            "conf": 0.0, "kind": None,
                            "accepted": False, "held": False})
    acc = [s for s in samples if s["accepted"]]
    kinds = {}
    for s in acc:
        kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
    return {"path": path, "width": info["width"], "height": info["height"],
            "duration": round(info["duration"], 3),
            "sample_fps": sample_fps, "samples": samples,
            "coverage": round(len(acc) / len(samples), 3) if samples else 0.0,
            "held_ratio": round(sum(s["held"] for s in samples)
                                / len(samples), 3) if samples else 0.0,
            "mean_conf_accepted": round(
                sum(s["conf"] for s in acc) / len(acc), 3) if acc else 0.0,
            "kinds": kinds, "status": detector_status_v2()}


def obstacles_from_track(track, width, height, **kw) -> list:
    """نفس صيغة العوائق الحالية تمامًا (تفويض للوحدة القائمة)."""
    return _vision_old().obstacles_from_track(track, width, height, **kw)


# ============================================================ صوت أنظف
def _decode_mono(path, sr=48000):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
         "-ar", str(sr), "-f", "s16le", "-"],
        capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(float) / 32768.0, sr


def _frame_rms_db(x, sr, frame_ms=20):
    n = max(1, int(sr * frame_ms / 1000))
    m = len(x) // n
    if m == 0:
        return np.array([-120.0])
    frames = x[:m * n].reshape(m, n)
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-9)


def _hum_analysis(x, sr):
    """همهمة شبكة: قمم FFT عند هارمونيات 50/60 مقابل جوارها.
    يعيد {fundamental|None, score_db, harmonics_hz}."""
    if len(x) < sr // 2:
        return {"fundamental": None, "score_db": 0.0, "harmonics_hz": []}
    # أهدأ ثانيتين تقريبًا: الهمهمة تظهر في الصمت أوضح
    fr = _frame_rms_db(x, sr, 100)
    quiet_idx = np.argsort(fr)[:max(4, len(fr) // 5)]
    seg = np.concatenate([x[i * sr // 10:(i + 1) * sr // 10]
                          for i in sorted(quiet_idx)])
    if len(seg) < 4096:
        seg = x
    win = seg * np.hanning(len(seg))
    spec = np.abs(np.fft.rfft(win, n=1 << 18)) + 1e-12
    freqs = np.fft.rfftfreq(1 << 18, 1 / sr)
    best = {"fundamental": None, "score_db": 0.0, "harmonics_hz": []}
    for f0 in (50, 60):
        scores, harms = [], []
        for k in range(1, 7):
            f = f0 * k
            peak = spec[(freqs > f - 3) & (freqs < f + 3)].max()
            neigh = np.median(spec[((freqs > f - 25) & (freqs < f - 8))
                                   | ((freqs > f + 8) & (freqs < f + 25))])
            s = 20 * np.log10(peak / max(neigh, 1e-12))
            scores.append(s)
            if s > 6:
                harms.append(f)
        score = float(np.mean(scores[:3]))  # الأساس وأول هارمونيتين
        if score > best["score_db"]:
            best = {"fundamental": f0 if score > 10 else None,
                    "score_db": round(score, 2), "harmonics_hz": harms}
    if best["fundamental"] is None:
        best["harmonics_hz"] = []
    return best


def measure_loudness(path) -> dict:
    """LUFS متكامل + ذروة حقيقية من loudnorm (قياس فعلي لا تقدير)."""
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path, "-vn",
         "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True)
    txt = r.stderr
    i = txt.rfind("{")
    if i < 0:
        raise RuntimeError("تعذر قياس loudnorm: " + txt[-300:])
    d = json.loads(txt[i:txt.rfind("}") + 1])
    return {"lufs": float(d["input_i"]), "true_peak_dbtp": float(d["input_tp"]),
            "lra": float(d["input_lra"]), "threshold": float(d["input_thresh"])}


def analyze_audio(path) -> dict:
    """أرضية ضجيج + مستوى سرد + SNR تقديري + همهمة + LUFS/ذروة."""
    x, sr = _decode_mono(path)
    if len(x) == 0:
        raise ValueError("لا صوت في الملف")
    fr = _frame_rms_db(x, sr)
    noise_db = float(np.percentile(fr, 10))
    speech_db = float(np.percentile(fr, 90))
    loud = measure_loudness(path)
    return {"path": path, "duration_s": round(len(x) / sr, 3),
            "noise_floor_dbfs": round(noise_db, 2),
            "speech_level_dbfs": round(speech_db, 2),
            "snr_est_db": round(speech_db - noise_db, 2),
            "hum": _hum_analysis(x, sr),
            "lufs": loud["lufs"], "true_peak_dbtp": loud["true_peak_dbtp"]}


def _spectral_gate(x, sr, hum, strength="auto", snr_est_db=None,
                   noise_floor_dbfs=None):
    """بوابة طيفية محلية (scipy STFT): ضجيج من أهدأ ربع إطارات،
    كسب Wiener بأرضية محدودة، وخنق حزم همهمة الهارمونيات وتحت
    55Hz. بلا زمن تأخير (afftdn قِيس بتأخير 1200 عينة/25ms وبلا
    كسب SNR مقابل مرجع، فاستُبعد؛ وhighpass IIR شوّه الطور)."""
    from scipy import signal
    if strength == "light":
        floor_db, over = -8.0, 0.5
    elif strength == "strong":
        floor_db, over = -16.0, 1.2
    elif snr_est_db is not None and snr_est_db > 24:
        floor_db, over = -8.0, 0.5
    elif snr_est_db is not None and snr_est_db < 9:
        floor_db, over = (-16.0, 1.2) if (noise_floor_dbfs or 0) < -22 \
            else (-13.0, 1.0)
    else:
        floor_db, over = -10.0, 0.7
    fr_db = _frame_rms_db(x, sr)
    pause_frac = float((fr_db < np.percentile(fr_db, 90) - 18).mean())
    if strength == "auto" and pause_frac < 0.08 \
            and (noise_floor_dbfs is None or noise_floor_dbfs > -22):
        # سرد متصل بلا صمت وأرضية عالية (كلام هادئ لا ضجيج):
        # تقدير الضجيج يلتقط كلامًا، فخفّف
        floor_db, over = -8.0, 0.5
    f, _t, Z = signal.stft(x, sr, nperseg=1024, noverlap=768)
    mag = np.abs(Z)
    frame_e = mag.mean(axis=0)
    quiet = frame_e <= np.percentile(frame_e, 25)
    noise = np.median(mag[:, quiet], axis=1, keepdims=True) * 1.4
    gain = np.sqrt(np.maximum(
        1 - over * (noise / np.maximum(mag, 1e-9)) ** 2,
        10 ** (floor_db / 10)))
    notched = []
    if hum.get("fundamental"):
        for hz in hum["harmonics_hz"][:6]:
            gain[np.abs(f - hz) <= 5, :] *= 0.12
            notched.append(hz)
    gain[f < 55, :] *= 0.25
    gain = signal.medfilt2d(gain, (3, 3))
    _t2, y = signal.istft(Z * gain, sr, nperseg=1024, noverlap=768)
    y = y[:len(x)]
    if len(y) < len(x):
        y = np.pad(y, (0, len(x) - len(y)))
    return y, {"method": "spectral-gate STFT (scipy) + hum-bin notch "
                          "+ sub55 attenuation, zero latency",
               "floor_db": floor_db, "over_subtraction": over,
               "pause_frac": round(pause_frac, 3),
               "hum_notches_hz": notched,
               "rejected": "afftdn: تأخير 25ms مقاس وSNR مقابل مرجع "
                           "بلا كسب؛ anlmdn: ارتباط سالب بلا محاذاة"}


def _write_wav(path, x, sr=48000):
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le",
                    "-ar", str(sr), "-ac", "1", "-i", "-",
                    "-c:a", "pcm_s16le", path],
                   input=pcm.tobytes(), check=True, capture_output=True)


def clean_audio(src, dst, target_lufs=-16.0, true_peak=-1.5,
                strength="auto") -> dict:
    """تنظيف محلي كامل: تحليل → بوابة طيفية تكيّفية → loudnorm
    بمرورين. dst صوتي (wav/m4a) أو فيديو (فيديو منسوخ بلا ترميز).
    تقرير قبل/بعد وبوابة قبول؛ لا يدّعي سماعًا بشريًا."""
    before = analyze_audio(src)
    x, sr = _decode_mono(src)
    y, chain_info = _spectral_gate(x, sr, before["hum"], strength,
                                   before["snr_est_db"],
                                   before["noise_floor_dbfs"])
    tmp = dst + ".clean-tmp.wav"
    _write_wav(tmp, y, sr)
    try:
        m = measure_loudness(tmp)
        ln = (f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11"
              f":measured_I={m['lufs']}:measured_TP={m['true_peak_dbtp']}"
              f":measured_LRA={m['lra']}:measured_thresh={m['threshold']}"
              f":linear=true")
        is_video = os.path.splitext(dst)[1].lower() in (
            ".mp4", ".mov", ".mkv", ".webm")
        if is_video:
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", src, "-i", tmp,
                   "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                   "-af", ln, "-c:a", "aac", "-b:a", "192k", dst]
        else:
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", tmp,
                   "-af", ln, "-ar", "48000", dst]
        subprocess.run(cmd, check=True, capture_output=True)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    after = analyze_audio(dst)
    gate = {
        "lufs_within_1_of_target": abs(after["lufs"] - target_lufs) <= 1.0,
        "true_peak_ok": after["true_peak_dbtp"] <= true_peak + 0.5,
        "snr_est_improved": after["snr_est_db"] > before["snr_est_db"],
        "duration_preserved": abs(after["duration_s"]
                                  - before["duration_s"]) <= 0.15,
    }
    gate["pass"] = all(gate.values())
    return {"src": src, "dst": dst, "chain_info": chain_info,
            "target_lufs": target_lufs, "true_peak_target": true_peak,
            "before": before, "after": after,
            "snr_est_gain_db": round(after["snr_est_db"]
                                     - before["snr_est_db"], 2),
            "gate": gate,
            "limits": "قياس آلي فقط؛ لا سماع بشري — البوابة الطيفية "
                      "قد تترك أثرًا على سرد حقيقي يحتاج مراجعة أذن، "
                      "وقوة auto تعتمد SNR تقديريًا خشنًا."}


def snr_vs_reference(reference_path, test_path) -> dict:
    """SNR مقابل مرجع نظيف معلوم مع محاذاة تأخير (بحث ارتباط
    ±125ms) + مقاييس قطعية: ضجيج الصمت (إطارات المرجع الهادئة)
    وارتباط السرد (إطارات المرجع العالية)."""
    ref, sr = _decode_mono(reference_path)
    tst, _ = _decode_mono(test_path)
    n = min(len(ref), len(tst))
    ref, tst = ref[:n], tst[:n]
    best_c, best_lag = -2.0, 0
    lo, hi = min(12000, n // 4), min(n, 120000)
    if hi - lo > 4000:
        a = ref[lo:hi]
        for lag in range(-6000, 6001, 30):
            c = np.corrcoef(a, np.roll(tst, lag)[lo:hi])[0, 1]
            if c > best_c:
                best_c, best_lag = float(c), lag
    xs = np.roll(tst, best_lag)
    gain = float((ref @ xs) / max(xs @ xs, 1e-12))
    err = ref - gain * xs
    snr = 10 * np.log10(max((ref ** 2).mean(), 1e-12)
                        / max((err ** 2).mean(), 1e-12))
    corr = float(np.corrcoef(ref, xs)[0, 1]) if n > 10 else 0.0
    # قطعي: إطارات 20ms بحسب طاقة المرجع
    fr_n = sr // 50
    m = n // fr_n
    ref_fr = ref[:m * fr_n].reshape(m, fr_n)
    tst_fr = (gain * xs[:m * fr_n]).reshape(m, fr_n)
    ref_db = 20 * np.log10(np.sqrt((ref_fr ** 2).mean(axis=1)) + 1e-9)
    quiet = ref_db <= np.percentile(ref_db, 25)
    loud = ref_db >= np.percentile(ref_db, 60)
    pause_noise_db = float(10 * np.log10(
        (tst_fr[quiet] ** 2).mean() + 1e-12)) if quiet.any() else None
    speech_corr = float(np.corrcoef(ref_fr[loud].ravel(),
                                    tst_fr[loud].ravel())[0, 1]) \
        if loud.any() else None
    return {"snr_db": round(float(snr), 2), "correlation": round(corr, 4),
            "lag_samples": int(best_lag),
            "lag_ms": round(best_lag / sr * 1000, 2),
            "gain_fit": round(gain, 4), "samples": int(n),
            "pause_noise_dbfs": round(pause_noise_db, 2)
            if pause_noise_db is not None else None,
            "speech_correlation": round(speech_corr, 4)
            if speech_corr is not None else None}


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="رؤية v2 + صوت أنظف (محلي)")
    sub = p.add_subparsers(dest="cmd", required=True)
    pv = sub.add_parser("track")
    pv.add_argument("video")
    pv.add_argument("--obstacles", default=None)
    pv.add_argument("--width", type=int, default=720)
    pv.add_argument("--height", type=int, default=1280)
    pa = sub.add_parser("analyze")
    pa.add_argument("audio")
    pc = sub.add_parser("clean")
    pc.add_argument("src")
    pc.add_argument("dst")
    pc.add_argument("--target-lufs", type=float, default=-16.0)
    a = p.parse_args()
    if a.cmd == "track":
        t = track_video_v2(a.video)
        obs = obstacles_from_track(t, a.width, a.height,
                                   expand_down_frac=0.6)
        if a.obstacles:
            with open(a.obstacles, "w", encoding="utf-8") as f:
                json.dump(obs, f, ensure_ascii=False, indent=1)
        print(json.dumps({"coverage": t["coverage"], "kinds": t["kinds"],
                          "obstacles": len(obs),
                          "status": t["status"]},
                         ensure_ascii=False, indent=1))
    elif a.cmd == "analyze":
        print(json.dumps(analyze_audio(a.audio), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(clean_audio(a.src, a.dst, a.target_lufs),
                         ensure_ascii=False, indent=1))
