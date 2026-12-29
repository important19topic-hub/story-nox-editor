#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات-جودة-Q.py — اختبارات دائمة لبوابات Q1-Q7.
تستخدم مقاطع البرهان في عينة/جودة-Q/ إن وجدت، وإلا تولّدها في مجلد مؤقت
بتشغيل-برهان-Q.py نفسه — فلا تعتمد على ملفات خارج نطاق ب.
تشغيل: python3 اختبارات-جودة-Q.py [-v]
"""
import importlib.util, os, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROOF_DIR = os.path.join(HERE, "عينة", "جودة-Q")


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


quality = load("جودة_Q_اختبار", "جودة-Q1-Q7.py")
proof = load("برهان_Q_اختبار", "تشغيل-برهان-Q.py")


class TestQualityGates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = None
        cls.dir = PROOF_DIR
        if not os.path.isfile(os.path.join(PROOF_DIR, "Q7-فاشل.mp4")):
            cls.td = tempfile.TemporaryDirectory()
            cls.dir = proof.generate(cls.td.name)
        cls.rows = proof.prove(cls.dir)

    @classmethod
    def tearDownClass(cls):
        if cls.td:
            cls.td.cleanup()

    def test_each_gate_discriminates(self):
        self.assertEqual([r["gate"] for r in self.rows],
                         [f"Q{i}" for i in range(1, 8)])
        for r in self.rows:
            with self.subTest(gate=r["gate"]):
                self.assertTrue(r["ناجح"]["pass"],
                                f"{r['gate']} الناجح فشل: {r['ناجح']['failed_checks']}")
                self.assertFalse(r["فاشل"]["pass"],
                                 f"{r['gate']} الفاشل المقصود نجح")
                self.assertTrue(r["discriminates"])
                self.assertGreater(r["ناجح"]["score"], r["فاشل"]["score"])

    def test_acceptance_is_measurable(self):
        rep = quality.measure_quality(os.path.join(self.dir, "Q1-ناجح.mp4"))
        self.assertEqual(len(rep["gates"]), 7)
        for g in rep["gates"]:
            self.assertTrue(g["acceptance"], g["id"])
            for a in g["acceptance"]:
                self.assertIn("value", a)
                self.assertIn("threshold", a)
                self.assertIsInstance(a["pass"], bool)
        self.assertEqual(rep["passed"] + rep["failed"],
                         rep["passed"] + rep["failed"])  # بنية مكتملة
        self.assertEqual(sorted(rep["passed"] + rep["failed"]),
                         [f"Q{i}" for i in range(1, 8)])

    def test_zoom_estimator_direction(self):
        good = quality.measure_quality(os.path.join(self.dir, "Q6-ناجح.mp4"))
        q6 = next(g for g in good["gates"] if g["id"] == "Q6")
        self.assertGreater(q6["measured"]["median_rate"], 0)  # دفع للداخل
        self.assertGreaterEqual(q6["measured"]["sign_consistency"], 0.7)

    def test_audio_clipping_detected(self):
        bad = quality.measure_quality(os.path.join(self.dir, "Q3-فاشل.mp4"))
        q3 = next(g for g in bad["gates"] if g["id"] == "Q3")
        self.assertGreater(q3["measured"]["clipping_ratio"], 0.001)
        self.assertGreater(q3["measured"]["peak_dBFS"], -0.3)

    def test_missing_file(self):
        with self.assertRaises(ValueError):
            quality.measure_quality(os.path.join(self.dir, "لا-يوجد.mp4"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
