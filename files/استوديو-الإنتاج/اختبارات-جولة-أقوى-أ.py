#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات جولة أقوى أ: صوت مرحلي/كابشن مقروء عبر النواة والمحرك والبوابات.
تشغيل: python3 اختبارات-جولة-أقوى-أ.py -v"""
import importlib.util, json, os, re, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


core = load("core_sa", "نواة-البرنامج.py")
engine = load("engine_sa", "محرك-داخلي.py")
taf = load("taf_sa", "تفريغ-وقص.py")
audio = load("audio_sa", "audio.py")


def sent(start, words, step=0.45):
    ws, t = [], start
    for w in words.split():
        ws.append({"word": w, "start": round(t, 2),
                   "end": round(t + step - 0.05, 2), "prob": 0.9})
        t += step
    return {"start": start, "end": ws[-1]["end"], "text": words, "words": ws}


def gen(path, expr, dur=5):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    f"aevalsrc='{expr}':s=48000:d={dur}",
                    "-c:a", "pcm_s16le", path], check=True)


class TestCoreConfig(unittest.TestCase):
    def test_defaults_single_source(self):
        p = core.Project(name="x", clips=[core.Clip("a.mp4")])
        self.assertEqual(p.audio_config()["target_lufs"], -16.0)
        self.assertEqual(p.audio_config()["true_peak"], -1.5)
        self.assertEqual(p.caption_config()["max_words"], 3)

    def test_new_fields_validated(self):
        p = core.Project(name="x", clips=[core.Clip("a.mp4")],
                         captions={"max_words": 9, "font_scale": 3},
                         audio={"below_voice_db": 99, "duck": "نعم"})
        errs = " ".join(p.validate())
        for k in ("max_words", "font_scale", "below_voice_db", "duck"):
            self.assertIn(k, errs)


class TestEngineGates(unittest.TestCase):
    def test_gate_rejection_recorded_not_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "o.txt")
            def fn():
                with open(out, "w", encoding="utf-8") as _f2_file:
                    _f2_file.write("x")
                return {"v": 1}
            pipe = engine.Pipeline(td)
            with self.assertRaises(RuntimeError):
                pipe.stage("s", fn, inputs=[__file__], outputs=[out],
                           gate=lambda r: (False, ["مرفوض"]))
            self.assertFalse(pipe.state["stages"][0]["ok"])
            # استئناف: مرحلة فاشلة لا تُتخطى، وبوابة ناجحة تعتمدها
            pipe2 = engine.Pipeline(td)
            self.assertEqual(pipe2.stage("s", fn, inputs=[__file__],
                                         outputs=[out],
                                         gate=lambda r: (True, [])),
                             {"v": 1})

    def test_audio_and_caption_gates(self):
        with tempfile.TemporaryDirectory() as td:
            quiet = os.path.join(td, "q.wav")
            gen(quiet, "0.01*sin(2*PI*220*t)")
            ok, reasons = engine.audio_gate(quiet)
            self.assertFalse(ok)
            self.assertTrue(reasons)
            ass = os.path.join(td, "c.ass")
            taf.build_ass([sent(0, "سمعت طرقة على الباب")], [(0, 5)], ass,
                          width=720, height=1280)
            ok, reasons = engine.caption_gate(ass, 720, 1280)
            self.assertTrue(ok, reasons)


class TestAudioStaged(unittest.TestCase):
    def test_normalize_peaky_reaches_target_without_peak_break(self):
        with tempfile.TemporaryDirectory() as td:
            src, out = os.path.join(td, "p.wav"), os.path.join(td, "o.wav")
            # قمم قصيرة عالية فوق جسم هادئ: عامل ذروة كبير كخام الراوي
            gen(src, "if(lt(mod(t,1),0.05),0.9,0.02)*sin(2*PI*200*t)", 6)
            before = audio.measure_loudness(src)
            self.assertGreater(float(before["input_tp"])
                               - float(before["input_i"]), 12)
            res = audio.normalize_loudness(src, out)
            self.assertLessEqual(abs(res["LUFS"] - (-16.0)), 1.0, res)
            self.assertLessEqual(res["ذروة_dBTP"], -1.5, res)

    def test_clean_adaptive_and_inspector_waveform(self):
        with tempfile.TemporaryDirectory() as td:
            src, out = os.path.join(td, "v.wav"), os.path.join(td, "c.wav")
            gen(src, "0.2*sin(2*PI*180*t)*(0.6+0.4*sin(2*PI*2*t))", 4)
            rep = audio.clean_voice(src, out)
            for k in ("أرضية_ضجيج_dBFS", "nf_مطبق", "قوة_إزالة_nr",
                      "إزاحة_عتبات_dB"):
                self.assertIn(k, rep)
            insp = audio.audio_inspector(out)
            self.assertIn("عامل_ذروة_dB", insp)
            peaks = audio.waveform_peaks(out, 60)
            self.assertEqual(len(peaks), 60)
            self.assertTrue(all("peak_dB" in p for p in peaks))

    def test_ducking_threshold_adaptive_and_ceiling(self):
        with tempfile.TemporaryDirectory() as td:
            voice, sfx, out = (os.path.join(td, n)
                               for n in ("v.wav", "s.wav", "o.wav"))
            gen(voice, "0.08*sin(2*PI*180*t)", 4)   # راوٍ هادئ
            gen(sfx, "0.5*sin(2*PI*900*t)", 1)
            rep = audio.mix_sfx_under_voice(voice, sfx, out, sfx_at=1.0)
            # عتبة متكيفة تحت علو الراوي لا الرقم الثابت القديم (-34dB)
            self.assertLess(rep["عتبة_ducking_dB"],
                            rep["راوي_قبل"]["LUFS"])
            self.assertLessEqual(
                rep["مؤثر_قبل"]["LUFS"] + rep["كسب_المؤثر_dB"],
                rep["سقف_المؤثر_LUFS"] + 0.01)
            self.assertLessEqual(rep["ناتج"]["ذروة_dBTP"], -1.5)


class TestCaptionReadable(unittest.TestCase):
    def build(self, td, sentences, **kw):
        ass = os.path.join(td, "c.ass")
        n, rep = taf.build_ass(sentences, [(0, 30)], ass, width=720,
                               height=1280, return_report=True, **kw)
        with open(ass, encoding="utf-8") as _f2_file:
            return ass, n, rep, _f2_file.read()

    def test_balanced_no_orphan_word_highlight(self):
        with tempfile.TemporaryDirectory() as td:
            s = sent(0, "سمعت طرقة على الباب في نص الليل")  # 7 كلمات
            _, n, rep, text = self.build(td, [s])
            self.assertEqual(n, 7)               # حدث لكل كلمة
            self.assertEqual(rep["مجموعات"], 3)  # 3+2+2 لا 3+3+1
            self.assertLessEqual(rep["أقصى_كلمات_سطر"], 3)
            self.assertEqual(text.count(r"\fscx112"), 7)
            self.assertNotIn(r"\kf", text)

    def test_safe_area_asymmetric_and_drag_clamp(self):
        with tempfile.TemporaryDirectory() as td:
            _, _, rep, _ = self.build(td, [sent(0, "سمعت طرقة على الباب")])
            self.assertGreater(rep["هامش_أيمن"], rep["هامش_أيسر"])
            self.assertGreaterEqual(rep["هامش_سفلي"], 1280 * 0.15)
            _, _, rep2, _ = self.build(td, [sent(0, "سمعت طرقة")],
                                       margin_v_px=99999)
            self.assertLessEqual(rep2["هامش_سفلي"], round(1280 * 0.45))

    def test_reading_time_and_qc(self):
        with tempfile.TemporaryDirectory() as td:
            ass, _, rep, _ = self.build(
                td, [sent(0, "سمعت طرقة على الباب في نص الليل"),
                     sent(5, "كنت خايف أفتح الباب")])
            self.assertLessEqual(rep["أقصى_حرف_بالثانية"], 17)
            self.assertGreaterEqual(rep["أقصر_حدث_ثانية"], 0.15)
            qc = taf.caption_qc(ass, 720, 1280)
            self.assertTrue(qc["ناجح"], qc)

    def test_chips_and_search_normalized(self):
        sents = [sent(0, "سمعت طرقة على الباب"), sent(5, "كنت خايف")]
        chips = taf.caption_chips(sents, [(0, 30)])
        self.assertTrue(all(len(c["words"]) <= 3 for c in chips))
        hits = taf.search_captions(sents, "ألباب")  # همزة مختلفة
        self.assertEqual(len(hits), 1)
        self.assertEqual(taf.search_captions(sents, "غيرموجود"), [])

    def test_escape_still_safe(self):
        with tempfile.TemporaryDirectory() as td:
            evil = sent(0, r"{\pos(0,0)}سمعت طرقة")
            _, _, _, text = self.build(td, [evil])
            self.assertNotIn(r"\pos", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
