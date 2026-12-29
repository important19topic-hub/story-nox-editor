#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات جولة البناء التالية أ: متانة نواة/محرك، كشف قص، كابشن آمن، سقف صوت.
تشغيل: python3 اختبارات-جولة-تالية-أ.py -v   (بلا تفريغ ثقيل؛ صوت مولّد قصير)"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


core = load("core_a", "نواة-البرنامج.py")
engine = load("engine_a", "محرك-داخلي.py")
taf = load("taf_a", "تفريغ-وقص.py")
audio = load("audio_a", "audio.py")


def sent(start, words):
    ws, t = [], start
    for w in words.split():
        ws.append({"word": w, "start": round(t, 2), "end": round(t + 0.4, 2),
                   "prob": 0.9})
        t += 0.45
    return {"start": start, "end": ws[-1]["end"], "text": words, "words": ws}


class TestCore(unittest.TestCase):
    def test_missing_required_and_bad_clip(self):
        with self.assertRaises(ValueError):
            core.Project.from_dict({"clips": []})
        with self.assertRaises(ValueError):
            core.Project.from_dict({"name": "x", "clips": [{"path": "a", "zoom": 2}]})
        with self.assertRaises(ValueError):
            core.Project.from_dict({"name": "x", "clips": "a.mp4"})

    def test_type_validation(self):
        p = core.Project.from_dict({"name": "x", "clips": [
            {"path": "a.mp4", "start": "5"}],
            "audio": {"target_lufs": -2}, "export": {"targets": ["draft", "draft"]}})
        errs = " ".join(p.validate())
        self.assertIn("غير رقمي", errs)
        self.assertIn("audio.target_lufs", errs)
        self.assertIn("مكررة", errs)

    def test_nan_rejected(self):
        p = core.Project(name="x", clips=[core.Clip("a.mp4", start=float("nan"))])
        self.assertTrue(p.validate())

    def test_atomic_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "مشروع.json")
            core.Project.from_dict(
                {"name": "قصة", "clips": [{"path": "a.mp4", "end": 9}]}).save(path)
            self.assertFalse(os.path.exists(path + ".tmp"))
            self.assertEqual(core.Project.load(path).name, "قصة")
            with self.assertRaises(FileNotFoundError):
                core.Project.load(os.path.join(td, "لا-يوجد.json"))

    def test_pipeline_selfcheck_and_next(self):
        self.assertEqual(core.validate_pipeline(), [])
        self.assertEqual(core.next_stage([]), "ingest")
        self.assertEqual(core.next_stage(core.STAGE_KEYS), None)
        with self.assertRaises(ValueError):
            core.next_stage(["مرحلة-وهمية"])


class TestEngineResume(unittest.TestCase):
    def test_resume_skip_and_rerun_on_change(self):
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "in.txt")
            out = os.path.join(td, "out.txt")
            with open(src, "w") as _f2_file:
                _f2_file.write("أ")
            calls = []

            def work():
                calls.append(1)
                with open(out, "w") as _f2_file:
                    _f2_file.write("ناتج")
                return {"ok": 1}

            p1 = engine.Pipeline(td)
            p1.stage("قص", work, inputs=[src], outputs=[out])
            p1.finish()
            # تشغيل ثانٍ: نفس المدخلات والمخرج موجود = تخطي
            p2 = engine.Pipeline(td)
            result = p2.stage("قص", work, inputs=[src], outputs=[out])
            self.assertEqual(len(calls), 1)
            self.assertEqual(result, {"ok": 1})
            # تغيّر المدخل = إعادة تنفيذ
            with open(src, "w") as _f2_file:
                _f2_file.write("ب ب ب")
            p3 = engine.Pipeline(td)
            p3.stage("قص", work, inputs=[src], outputs=[out])
            self.assertEqual(len(calls), 2)
            # حذف المخرج = إعادة تنفيذ رغم تطابق البصمة
            os.remove(out)
            engine.Pipeline(td).stage("قص", work, inputs=[src], outputs=[out])
            self.assertEqual(len(calls), 3)

    def test_failure_recorded_and_corrupt_state_quarantined(self):
        with tempfile.TemporaryDirectory() as td:
            p = engine.Pipeline(td)
            with self.assertRaises(RuntimeError):
                p.stage("فاشلة", lambda: (_ for _ in ()).throw(RuntimeError("بووم")))
            with open(p.state_path, encoding="utf-8") as _json_file:
                state = json.load(_json_file)
            self.assertFalse(state["stages"][0]["ok"])
            self.assertIn("بووم", state["stages"][0]["error"])
            with open(p.state_path, "w") as _f2_file:
                _f2_file.write("{تالف")
            p2 = engine.Pipeline(td)  # لا انهيار
            self.assertTrue(p2.state["تحذيرات"])
            self.assertTrue(any("تالفة" in f for f in os.listdir(td)))

    def test_missing_output_is_failure(self):
        with tempfile.TemporaryDirectory() as td:
            p = engine.Pipeline(td)
            with self.assertRaises(RuntimeError):
                p.stage("وهمية", lambda: 1, inputs=[], outputs=[os.path.join(td, "x")])

    def test_proof_missing_and_silent(self):
        self.assertFalse(engine.proof("/لا/يوجد.mp4")["pass"])
        with tempfile.TemporaryDirectory() as td:
            silent = os.path.join(td, "صامت.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                            "-i", "anullsrc=r=48000:cl=stereo", "-t", "1.5",
                            silent], check=True)
            rep = engine.proof(silent)
            self.assertFalse(rep["pass"])
            self.assertTrue(any("صامت" in r for r in rep["أسباب"]))


class TestDetect(unittest.TestCase):
    def test_near_duplicate_high_far_duplicate_review_only(self):
        sents = [sent(0, "سمعت طرقة على الباب في نص الليل"),
                 sent(4, "سمعت طرقة على الباب في نص الليل"),
                 sent(200, "سمعت طرقة على الباب في نص الليل")]
        props = taf.detect(sents, 210)
        dups = [p for p in props if p["type"] == "جملة مكررة"]
        self.assertTrue(any(p["confidence"] >= 0.82 for p in dups))
        self.assertTrue(any(p["confidence"] < 0.6 for p in dups))

    def test_false_start_and_phrase_stutter(self):
        sents = [sent(0, "سمعت طرقة على"),
                 sent(2, "سمعت طرقة على الباب وكنت خايف"),
                 sent(8, "انا رحت انا رحت عند الباب")]
        props = taf.detect(sents, 12)
        types = [p["type"] for p in props]
        self.assertIn("محاولة ناقصة", types)
        self.assertIn("تعثر", types)

    def test_silence_keeps_breath(self):
        sents = [sent(0, "جملة اولى هنا"), sent(5, "جملة ثانية هنا")]
        props = [p for p in taf.detect(sents, 7) if p["type"] == "صمت طويل"]
        self.assertEqual(len(props), 1)
        self.assertLess(props[0]["end"], 5.0)          # نَفَس قبل الكلام
        self.assertGreaterEqual(5.0 - props[0]["end"], 0.25)

    def test_garbage_sentences_survive(self):
        clean, errors = taf.validate_sentences(
            [{"start": "x"}, None, sent(0, "كلام صالح هنا")], 10)
        self.assertEqual(len(clean), 1)
        self.assertEqual(len(errors), 2)
        self.assertEqual(taf.detect([{"start": "x"}], 5)[0]["type"], "صمت طويل")

    def test_keep_ranges_merges_and_clamps(self):
        props = [{"start": 1, "end": 3, "confidence": 0.9},
                 {"start": 2, "end": 4, "confidence": 0.9},
                 {"start": 99, "end": 120, "confidence": 0.9},
                 {"start": "تالف", "end": 1, "confidence": 0.9},
                 {"start": 5, "end": 6, "confidence": 0.5}]
        self.assertEqual(taf.keep_ranges(10, props), [(0.0, 1.0), (4.0, 10.0)])


class TestCaption(unittest.TestCase):
    def test_ass_escape_and_safe_margins(self):
        evil = sent(0, "كلمة {\\pos(0,0)} خطيرة جدا هنا الان")
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "cap.ass")
            n = taf.build_ass([evil], [(0.0, 10.0)], out, width=720, height=1280)
            with open(out, encoding="utf-8") as _f2_file:
                text = _f2_file.read()
            self.assertGreater(n, 0)
            self.assertNotIn("\\pos", text)
            self.assertIn("PlayResX: 720", text)
            # هوامش آمنة طولية (جولة أقوى أ): أيسر 6%=43، أيمن 13%=94
            # (بعيدًا عن أزرار المنصة)، سفلي 21% من 1280 = 269
            self.assertIn(",43,94,269,1,", text)

    def test_ass_rejects_bad_geometry(self):
        with self.assertRaises(ValueError):
            taf.build_ass([], [(0, 1)], "/tmp/x.ass", width=10, height=10)
        with self.assertRaises(ValueError):
            taf.build_ass([], [], "/tmp/x.ass")


class TestAudioCeiling(unittest.TestCase):
    def test_sfx_gain_never_exceeds_ceiling(self):
        gain, cap = audio.sfx_gain_db(-10, voice_lufs=-18)
        self.assertEqual(cap, -30.0)       # أخفض من الراوي بـ12
        self.assertEqual(gain, -20.0)
        gain2, _ = audio.sfx_gain_db(-40, voice_lufs=-18)
        self.assertEqual(gain2, 6.0)       # رفع محدود نحو السقف لا فوقه
        self.assertLessEqual(-40 + gain2, cap)

    def test_bad_targets_rejected(self):
        with self.assertRaises(ValueError):
            audio.normalize_loudness(__file__, "/tmp/x.mp4", target_lufs=0)
        with self.assertRaises(FileNotFoundError):
            audio.measure_loudness("/لا/يوجد.wav")

    def test_mix_under_voice_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            voice = os.path.join(td, "voice.wav")
            sfx = os.path.join(td, "sfx.wav")
            out = os.path.join(td, "mix.wav")
            # راوٍ: نغمة متقطعة؛ مؤثر صاخب جدًا يجب أن يُسقَّف
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                            "-i", "sine=frequency=220:sample_rate=48000",
                            "-af", "volume=-18dB", "-t", "3", voice], check=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                            "-i", "sine=frequency=880:sample_rate=48000",
                            "-af", "volume=-3dB", "-t", "1", sfx], check=True)
            rep = audio.mix_sfx_under_voice(voice, sfx, out, sfx_at=1.0)
            self.assertLess(rep["كسب_المؤثر_dB"], -10)
            self.assertIsNotNone(rep["ناتج"])
            self.assertLessEqual(rep["ناتج"]["ذروة_dBTP"], -1.2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
