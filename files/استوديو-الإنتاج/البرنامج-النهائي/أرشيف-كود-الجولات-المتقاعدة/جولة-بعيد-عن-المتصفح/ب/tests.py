#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مسار ب — تُشغَّل بعد proof_run.py:  python3 tests.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import json, os, sys, tempfile, unittest
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import caption_align as ca
import rubric as rb

SAMPLES = os.path.join(HERE, "عينات")


class CaptionAlign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = read_json(os.path.join(HERE, "proof.json"))
        cls.wav = os.path.join(SAMPLES, "صوت-حدود-معروفة.wav")
        cls.script = open(os.path.join(SAMPLES, "سكربت.txt"), encoding="utf-8").read().strip()

    def test_energy_beats_length_proportional(self):
        c = self.proof["caption"]
        self.assertLess(c["energy_dp_vs_truth"]["start_mae_s"], 0.12)
        self.assertLess(c["energy_dp_vs_truth"]["start_mae_s"] * 3,
                        c["proportional_length_baseline_vs_truth"]["start_mae_s"])

    def test_dip_only_still_aligns(self):
        self.assertLess(self.proof["caption"]["dip_only_no_silence_vs_truth"]["start_mae_s"], 0.10)

    def test_word_length_does_not_change_timing(self):
        # نفس الصوت وعدد الكلمات، أطوال حروف مختلفة جذريًا -> توقيت مطابق
        a, _ = ca.align(self.wav, self.script)
        b, _ = ca.align(self.wav, " ".join(["أ", "كلمةطويلةجداجداجدا"] * 5))
        self.assertEqual([(w["start"], w["end"]) for w in a],
                         [(w["start"], w["end"]) for w in b])

    def test_timed_transcript_respected_not_redistributed(self):
        self.assertTrue(self.proof["caption"]["timed_transcript_passthrough_exact"])
        self.assertGreater(self.proof["caption"]["timed_words_mean_voiced_crosscheck"], 0.7)

    def test_timed_overlap_repaired_and_flagged(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as f:
            json.dump({"words": [{"word": "أ", "start": 0.0, "end": 0.5},
                                 {"word": "ب", "start": 0.3, "end": 0.4}]}, f)
            path = f.name
        words = ca.load_timed_words(path)
        self.assertGreaterEqual(words[1]["start"], words[0]["end"])
        self.assertGreater(words[1]["end"], words[1]["start"])
        self.assertIn("repairs", words[0])

    def test_silence_refused_not_invented(self):
        with self.assertRaises(ValueError):
            ca.align_energy(["كلمة", "أخرى"], np.zeros(500))

    def test_ass_srt_vtt_written_with_karaoke(self):
        ass = open(os.path.join(SAMPLES, "كابشن-محاذاة-طاقة.ass"), encoding="utf-8").read()
        self.assertIn("\\kf", ass)
        self.assertTrue(os.path.getsize(os.path.join(SAMPLES, "كابشن-محاذاة-طاقة.srt")) > 50)
        self.assertTrue(open(os.path.join(SAMPLES, "كابشن-محاذاة-طاقة.vtt"),
                             encoding="utf-8").read().startswith("WEBVTT"))


class Rubric(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cal = read_json(os.path.join(HERE, "calibration.json"))["thresholds"]
        cls.held = read_json(os.path.join(HERE, "rubric-heldout-results.json"))

    def test_heldout_all_correct(self):
        wrong = [k for k, v in self.held.items() if not v["correct"]]
        self.assertEqual(wrong, [], f"عينات محتجزة أخطأ فيها الروبريك: {wrong}")

    def test_good_passes_and_each_fault_flagged_on_its_dimension(self):
        for kind, r in self.held.items():
            if r["expected"] == "good":
                self.assertEqual(r["verdict"], "pass", kind)
                self.assertGreaterEqual(r["overall"], 7.0, kind)
            else:
                self.assertLess(r["scores"][r["expected"]], 4.0, kind)
                self.assertNotEqual(r["verdict"], "pass", kind)

    def test_metrics_are_finer_than_frame_count(self):
        m = self.held["good_zoom"]["metrics"]
        for key in ("sharpness_median", "contrast_median", "black_ratio_mean",
                    "motion_mad_median", "freeze_longest_s",
                    "caption_edge_density", "caption_luma_mean",
                    "zoom_log_per_s_mean_abs", "zoom_jitter_per_s"):
            self.assertIn(key, m)

    def test_evaluate_reproducible(self):
        p = os.path.join(SAMPLES, "فيديو-محتجزة", "blur.mp4")
        self.assertEqual(rb.evaluate(p, self.cal)["scores"],
                         rb.evaluate(p, self.cal)["scores"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
