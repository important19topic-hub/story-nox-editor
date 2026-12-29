#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات-إصلاح-Q6-Q7.py — ناجح وفاشل مقصود لكل بوابة بعد الإصلاح.
صناعي على مصفوفات/معدلات مباشرة + تكامل على مقاطع البرهان القائمة
وعلى ناتج مهمة محرر نوكس الحقيقي الذي فشل Q6/Q7 قبل الإصلاح.
تشغيل: python3 اختبارات-إصلاح-Q6-Q7.py [-v]
"""
import importlib.util, os, unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
DMJ_B = os.path.join(STUDIO, "دمج-موحد", "ب")
PROOF = os.path.join(DMJ_B, "عينة", "جودة-Q")
EDITOR = os.path.join(STUDIO, "مكتب-الإيجنتس", "مهمة-النسخة-المطورة",
                      "ناتج", "نهائي-مقسم-بكابشن-كلمة.mp4")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fix = load("fix_q67", os.path.join(HERE, "إصلاح-Q6-Q7.py"))
orig = load("orig_q", os.path.join(DMJ_B, "جودة-Q1-Q7.py"))


def zoom_dict(rates):
    nz = [r for r in rates if abs(r) > 0.2]
    sign = (max(sum(r > 0 for r in nz), sum(r < 0 for r in nz)) / len(nz)
            if nz else 0.0)
    return {"rates_pct_s": rates,
            "median_rate": float(np.median(rates)) if rates else 0.0,
            "sign_consistency": round(sign, 3),
            "jerk": round(float(np.std(np.diff(rates))), 3) if len(rates) > 2 else 0.0}


# معدلات مهمة المحرر الحقيقية قبل الإصلاح: 60 صفرًا و6 ضجيج متفرق من 66
EDITOR_RATES = [0.0] * 32 + [2.0] + [0.0] * 4 + [-1.98] + [0.0] * 4 + [4.0] \
    + [0.0] * 2 + [-1.98] + [0.0] * 9 + [-9.524, 4.0] + [0.0] * 3 + [0.0] * 6


class TestQ6(unittest.TestCase):
    def test_absent_unrequested_passes_editor_case(self):
        # قبل: sign=0.5 فشل رغم median=0. بعد: ناجح في False وNone
        for expect in (False, None):
            g = fix.gate_q6(zoom_dict(EDITOR_RATES), expect_zoom=expect)
            self.assertTrue(g["pass"], (expect, g))
            self.assertEqual(g["measured"]["median_rate"], 0.0)
            self.assertLess(g["measured"]["nonzero_share"], 0.5)

    def test_absent_flat_or_short_unrequested_passes(self):
        # قبل: pairs=0/sign=0 فشل (مقطع Q7-فاشل المسطح). بعد: ناجح
        self.assertTrue(fix.gate_q6(zoom_dict([]))["pass"])
        self.assertTrue(fix.gate_q6(zoom_dict([0.0, 0.0]))["pass"])

    def test_absent_requested_fails(self):
        # فاشل مقصود: زوم مطلوب وغائب تمامًا
        g = fix.gate_q6(zoom_dict([0.0] * 20), expect_zoom=True)
        self.assertFalse(g["pass"])
        self.assertFalse(g["measured"]["present"])

    def test_smooth_requested_and_unrequested_pass(self):
        rates = [6.0, 5.5, 6.2, 5.8, 6.0, 5.9]
        self.assertTrue(fix.gate_q6(zoom_dict(rates), expect_zoom=True)["pass"])
        self.assertTrue(fix.gate_q6(zoom_dict(rates))["pass"])

    def test_short_hook_zoom_run_requested_passes(self):
        # زوم خطاف 3 أزواج داخل طويل ثابت: الوسيط صفر لكن المقطع حاضر
        rates = [0.0] * 10 + [4.0, 4.2, 3.8] + [0.0] * 10
        g = fix.gate_q6(zoom_dict(rates), expect_zoom=True)
        self.assertTrue(g["pass"], g)
        self.assertEqual(g["measured"]["best_run_len"], 3)

    def test_jerky_fails_requested_and_unrequested(self):
        # فاشل مقصود كبرهان Q6-فاشل: قفزات مقياس متناوبة عنيفة
        rates = [24.0, -21.0, 24.0, -21.0, 24.0]
        self.assertFalse(fix.gate_q6(zoom_dict(rates), expect_zoom=True)["pass"])
        self.assertFalse(fix.gate_q6(zoom_dict(rates))["pass"])  # ضار واثق

    def test_excessive_smooth_fails(self):
        rates = [15.0] * 6  # دفع عنيف سلس الاتجاه لكن فوق 10%/ث
        self.assertFalse(fix.gate_q6(zoom_dict(rates), expect_zoom=True)["pass"])
        self.assertFalse(fix.gate_q6(zoom_dict(rates))["pass"])


def frames(n=12, h=384, w=216, caption=True, bottom_content=False,
           spill=False, caption_in_margin_only=False):
    """فريمات رمادية صناعية: خلفية داكنة، كابشن ضربات بيضاء رفيعة في
    المنطقة، محتوى هامش سفلي غني الحواف، تسرّب نصي متقطع في الهامش."""
    out = []
    for i in range(n):
        g = np.full((h, w), 30, dtype=np.uint8)
        g[40:200, 30:180] = 60  # مشهد
        if caption and not caption_in_margin_only:
            y0 = int(h * 0.72)
            for x in range(30, 180, 8):  # ضربات نص في منطقة الكابشن
                g[y0:y0 + 14, x:x + 3] = 240
        if bottom_content:
            y0 = int(h * 0.95)
            yy, xx = np.mgrid[y0:h, 0:w]  # رقعة شطرنج = حواف محتوى كثيفة
            g[y0:h] = np.where((yy // 4 + xx // 4) % 2, 200, 20).astype(np.uint8)
            g[y0:y0 + 6, 20:190] = 235     # سطح ساطع واسع (طاولة)
        if spill and i % 2 == 0:           # كابشن منزلق: يظهر ويختفي
            y0 = int(h * 0.965)
            for x in range(30, 180, 8):
                g[y0:y0 + 10, x:x + 3] = 240
        if caption_in_margin_only and i % 2 == 0:
            y0 = int(h * 0.96)
            for x in range(30, 180, 8):
                g[y0:y0 + 12, x:x + 3] = 240
        out.append(g)
    return np.array(out)


class TestQ7(unittest.TestCase):
    def test_caption_with_rich_bottom_content_passes(self):
        # قبل: bottom_margin_edge عالٍ => فشل. بعد: محتوى معلومة فقط
        g = fix.gate_q7(frames(bottom_content=True))
        self.assertTrue(g["pass"], g)
        self.assertGreater(g["measured"]["bottom_content_edge"], 0.05)
        self.assertEqual(g["measured"]["caption_present_ratio"], 1.0)

    def test_moving_rich_bottom_content_passes(self):
        # محتوى هامش متحرك ساطع واسع يتناوب: ليس ضربات نص متقطعة
        fr = frames(bottom_content=True)
        for i in range(len(fr)):
            if i % 2:
                fr[i][int(384 * 0.95):] = 30
        g = fix.gate_q7(fr)
        self.assertTrue(g["pass"], g)
        self.assertGreater(g["measured"]["bottom_bright_median"], 0.0)

    def test_no_caption_fails(self):
        g = fix.gate_q7(frames(caption=False, bottom_content=True))
        self.assertFalse(g["pass"])
        self.assertEqual(g["measured"]["caption_present_ratio"], 0.0)

    def test_spill_intermittent_fails_despite_zone_caption(self):
        # فاشل مقصود: كابشن صحيح في المنطقة + سطر منزلق لآخر 5%
        g = fix.gate_q7(frames(spill=True))
        self.assertFalse(g["pass"], g)
        self.assertGreater(g["measured"]["bottom_text_ratio_median"],
                           fix.SPILL_RATIO_MIN)
        self.assertGreaterEqual(g["measured"]["bottom_spill_transitions"], 2)

    def test_caption_only_in_margin_fails(self):
        g = fix.gate_q7(frames(caption_in_margin_only=True))
        self.assertFalse(g["pass"])

    def test_declared_band_safe_ignores_margin_content(self):
        g = fix.gate_q7(frames(bottom_content=True, spill=True),
                        caption_band=(0.72, 0.88))
        self.assertTrue(g["pass"], g)  # الإعلان يحسم: الهامش محتوى
        self.assertEqual(g["measured"]["spill_method"], "declared_band")

    def test_declared_band_into_margin_fails(self):
        g = fix.gate_q7(frames(), caption_band=(0.90, 0.98))
        self.assertFalse(g["pass"])

    def test_no_caption_expected_passes(self):
        self.assertTrue(fix.gate_q7(frames(caption=False),
                                     expect_caption=False)["pass"])


class TestRealClips(unittest.TestCase):
    """تكامل: نفس قياسات الأصل (estimate_zoom/extract_rgb) + منطق جديد."""

    def gates(self, path, expect_zoom=None):
        rep = orig.measure_quality(path)
        zoom = next(g for g in rep["gates"] if g["id"] == "Q6")["measured"]
        info = orig.probe_full(path)
        rgb, _ = orig.extract_rgb(path, info["duration"])
        gray = rgb.mean(axis=3).astype(np.uint8)
        return (next(g for g in rep["gates"] if g["id"] == "Q6"),
                next(g for g in rep["gates"] if g["id"] == "Q7"),
                fix.gate_q6(zoom, expect_zoom=expect_zoom),
                fix.gate_q7(gray, vertical=info["height"] >= info["width"]))

    def test_proof_q6_pair_still_discriminates(self):
        _, _, good, _ = self.gates(os.path.join(PROOF, "Q6-ناجح.mp4"))
        _, _, bad, _ = self.gates(os.path.join(PROOF, "Q6-فاشل.mp4"))
        self.assertTrue(good["pass"], good)
        self.assertFalse(bad["pass"], bad)
        # والمطلوب صراحة أيضًا
        _, _, good_req, _ = self.gates(os.path.join(PROOF, "Q6-ناجح.mp4"),
                                       expect_zoom=True)
        self.assertTrue(good_req["pass"], good_req)

    def test_proof_q7_pair_still_discriminates(self):
        _, _, _, good = self.gates(os.path.join(PROOF, "Q7-ناجح.mp4"))
        _, _, _, bad = self.gates(os.path.join(PROOF, "Q7-فاشل.mp4"))
        self.assertTrue(good["pass"], good)
        self.assertFalse(bad["pass"], bad)

    @unittest.skipUnless(os.path.isfile(EDITOR), "ناتج مهمة المحرر غير موجود")
    def test_editor_final_before_after(self):
        old6, old7, new6, new7 = self.gates(EDITOR)
        # قبل (موثق): Q6 sign=0.5 وQ7 bottom=0.0711 فاشلتان
        self.assertFalse(old6["pass"]); self.assertFalse(old7["pass"])
        # بعد: بلا زوم مطلوب وكابشن في منطقته => ناجحتان
        self.assertTrue(new6["pass"], new6)
        self.assertTrue(new7["pass"], new7)
        print(f"\nمحرر نوكس قبل/بعد: Q6 {old6['score']}->{new6['score']} "
              f"(median={new6['measured']['median_rate']}, "
              f"nonzero_share={new6['measured']['nonzero_share']}) | "
              f"Q7 {old7['score']}->{new7['score']} "
              f"(bottom_content_edge={new7['measured']['bottom_content_edge']}, "
              f"bottom_text_ratio={new7['measured']['bottom_text_ratio_median']}, "
              f"caption_score={new7['measured']['caption_score']})")


if __name__ == "__main__":
    unittest.main(verbosity=2)
