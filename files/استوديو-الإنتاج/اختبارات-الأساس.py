#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدات الأساس: قاموس اللهجة، موضع B-roll، تلوين تكيفي،
تنعيم مسار Auto Frame. تشغيل: python3 اختبارات-الأساس.py -v
لا تفريغ ثقيل ولا رندر: دوال نقية + عينة التفريغ الموجودة فقط."""
import importlib.util
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


transcribe_mod = load("tafregh", "تفريغ-وقص.py")
editor = load("editor", "برنامج-المونتاج.py")


class TestGlossary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(
            HERE, "عينات-المراحل", "تفريغ-وقص", "تفريغ.json"),
            encoding="utf-8") as _json_file:
            cls.sample = json.load(_json_file)
        cls.fixed = transcribe_mod.apply_glossary(cls.sample)

    def test_sample_corrections_logged(self):
        log = self.fixed["glossary"]
        pairs = {(c["from"], c["to"]) for c in log["corrections"]}
        self.assertIn(("ورلباب", "ورا الباب"), pairs)
        self.assertIn(("طرقه", "طرقة"), pairs)
        self.assertEqual(log["corrections_count"], len(log["corrections"]))

    def test_dialect_kept_and_sentence_bounds_unchanged(self):
        for before, after in zip(self.sample["sentences"],
                                 self.fixed["sentences"]):
            self.assertEqual(before["start"], after["start"])
            self.assertEqual(before["end"], after["end"])
        self.assertIn("نص الليل", self.fixed["sentences"][1]["text"])
        self.assertIn("خايف", self.fixed["sentences"][2]["text"])

    def test_split_word_timing_inside_original(self):
        words = self.fixed["sentences"][3]["words"]
        wara, bab = words[-2], words[-1]
        self.assertEqual((wara["word"], bab["word"]), ("ورا", "الباب"))
        self.assertEqual(wara["start"], 12.42)
        self.assertEqual(bab["end"], 13.26)
        self.assertLess(wara["end"], bab["end"])

    def test_same_count_phrase_keeps_word_timing(self):
        before = self.sample["sentences"][0]["words"]
        after = self.fixed["sentences"][0]["words"]
        self.assertEqual([(w["start"], w["end"]) for w in before],
                         [(w["start"], w["end"]) for w in after])

    def test_input_not_mutated_and_low_confidence_flagged(self):
        self.assertIn("ورلباب", self.sample["sentences"][3]["text"])
        low = self.fixed["glossary"]["low_confidence_words"]
        self.assertTrue(any(w["word"] == "على" and w["prob"] < 0.6
                            for w in low))

    def test_no_partial_word_replacement(self):
        fake = {"sentences": [{"start": 0, "end": 1, "text": "طرقهات",
                               "words": [{"word": "طرقهات", "start": 0,
                                          "end": 1, "prob": 0.9}]}]}
        out = transcribe_mod.apply_glossary(fake)
        self.assertEqual(out["glossary"]["corrections_count"], 0)


class TestBrollPlacement(unittest.TestCase):
    def test_vertical_away_from_caption(self):
        for w, h in ((720, 1280), (1080, 1920)):
            p = editor.broll_placement(w, h)
            self.assertLess(p["bottom"], p["caption_zone_top"])
            self.assertGreater(p["gap_to_caption_px"], 0)
            self.assertGreaterEqual(p["x"], 0)
            self.assertLessEqual(p["x"] + p["width"], w)

    def test_impossible_layout_raises(self):
        with self.assertRaises(ValueError):
            editor.broll_placement(720, 1280, broll_aspect=0.5)


class TestAdaptiveColor(unittest.TestCase):
    def test_brightness_adjust_bounded(self):
        for luma in (0.0, 0.1, 0.32, 0.6, 1.0):
            _, adj = editor.adaptive_color_filter({"mean_luma": luma})
            self.assertGreaterEqual(adj, -0.05)
            self.assertLessEqual(adj, 0.06)

    def test_dark_source_not_darkened(self):
        _, adj = editor.adaptive_color_filter({"mean_luma": 0.08})
        self.assertGreater(adj, 0)

    def test_original_preset_is_null(self):
        vf, adj = editor.adaptive_color_filter({"mean_luma": 0.1}, "أصل")
        self.assertEqual((vf, adj), ("null", 0.0))


class TestSmoothPath(unittest.TestCase):
    def test_step_limit_and_bounds(self):
        centers = [0.1] * 5 + [0.95] * 20
        path, max_step = editor.smooth_center_path(centers)
        self.assertLessEqual(max_step, 0.012)
        self.assertTrue(all(0.0 <= c <= 1.0 for c in path))
        self.assertEqual(len(path), len(centers))

    def test_low_confidence_holds_position(self):
        centers = [0.5, 0.9, 0.1, 0.9, 0.1]
        confs = [1.0, 0.0, 0.0, 0.0, 0.0]
        path, _ = editor.smooth_center_path(centers, confs)
        self.assertTrue(all(abs(c - path[0]) < 0.05 for c in path))

    def test_empty(self):
        self.assertEqual(editor.smooth_center_path([]), ([], 0.0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
