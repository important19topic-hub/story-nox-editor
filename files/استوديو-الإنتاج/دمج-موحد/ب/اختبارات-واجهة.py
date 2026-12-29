#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات-واجهة.py — اختبارات دائمة للدمج الموحد (ب): مخطط + روبريك فريمات + HTTP.
F4: HTTP عبر القانوني البرنامج-النهائي/برنامج.py (8770) وقدرات التشخيص
المنقولة إلى البرنامج-النهائي/تشخيص-مصادر.py؛ خادم واجهة-موحدة تقاعد.
تشغيل: python3 اختبارات-واجهة.py [-v]
ذاتية: خادم على منفذ مؤقت، ملاحظات في مجلد مؤقت، فيديوهات صناعية بـffmpeg
في مجلد مؤقت — لا تلمس ملفات الاستوديو ولا تحتاج شبكة خارجية.
"""
import importlib.util, json, os, subprocess, sys, tempfile, threading, unittest
import urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


schema = load("مخطط_موحد_اختبار", "مخطط-موحد.py")
rubric = load("روبريك_اختبار", "قياس-روبريك-فريمات.py")
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")
_spec = importlib.util.spec_from_file_location(
    "برنامج_قانوني_اختبار", os.path.join(FINAL, "برنامج.py"))
prog = importlib.util.module_from_spec(_spec)
sys.modules["برنامج_قانوني_اختبار"] = prog
_spec.loader.exec_module(prog)


def synth(td, name, lavfi, extra=None):
    out = os.path.join(td, name)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", lavfi]
    if extra:
        cmd += extra
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", out]
    subprocess.run(cmd, check=True, capture_output=True)
    return out


class TestSchema(unittest.TestCase):
    def test_real_files_all_shapes(self):
        cases = [("عينة-سكربت.json", "scenes", 18.8),
                 (os.path.join("عينة-المحرر", "مشروع-عينة.json"), "cards", 4.0)]
        for rel, shape, dur in cases:
            tl = schema.load_file(os.path.join(STUDIO, rel))
            self.assertEqual(tl["schema"], schema.SCHEMA)
            self.assertEqual(tl["source_shape"], shape)
            self.assertAlmostEqual(tl["duration"], dur, places=2)
            self.assertTrue(tl["validation"]["ok"], tl["validation"])
            kinds = [t["kind"] for t in tl["tracks"]]
            self.assertIn("caption", kinds)
            self.assertIn("video", kinds)

    def test_transcript_with_proposals(self):
        base = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص")
        with open(os.path.join(base, "تفريغ.json"), encoding="utf-8") as _json_file:
            tr = json.load(_json_file)
        with open(os.path.join(base, "اقتراحات-القص.json"), encoding="utf-8") as _json_file:
            pr = json.load(_json_file)
        tl = schema.normalize(tr, proposals=pr, duration=13.56)
        kinds = {t["kind"]: t["clips"] for t in tl["tracks"]}
        self.assertEqual(len(kinds["caption"]), len(tr["sentences"]))
        self.assertEqual(len(kinds["cut"]), len(pr))
        self.assertEqual(kinds["cut"][0]["meta"]["confidence"], pr[0]["confidence"])

    def test_clips_reracked_with_transition(self):
        tl = schema.normalize({"name": "x", "clips": [
            {"id": "a", "src": "a.mp4", "start": 0, "end": 2},
            {"id": "b", "src": "b.mp4", "start": 5, "end": 8}]})
        vid = next(t for t in tl["tracks"] if t["kind"] == "video")["clips"]
        self.assertEqual((vid[1]["start"], vid[1]["end"]), (1.6, 4.6))  # تداخل 0.4
        self.assertEqual(vid[1]["meta"]["source_start"], 5.0)

    def test_unified_roundtrip_and_rejects(self):
        tl = schema.load_file(os.path.join(STUDIO, "عينة-سكربت.json"))
        again = schema.normalize(json.loads(json.dumps(tl)))
        self.assertEqual(again["duration"], tl["duration"])
        self.assertEqual([t["kind"] for t in again["tracks"]],
                         [t["kind"] for t in tl["tracks"]])
        with self.assertRaises(ValueError):
            schema.normalize({"foo": 1})
        with self.assertRaises(ValueError):
            schema.normalize([1, 2])

    def test_validation_catches_bad_clip(self):
        bad = {"schema": schema.SCHEMA, "duration": 5, "tracks": [
            {"kind": "caption", "clips": [
                {"id": "c1", "start": 3, "end": 2, "label": "معكوس"}]}]}
        v = schema.validate(bad)
        self.assertFalse(v["ok"])
        self.assertTrue(any("غير صالحة" in e for e in v["errors"]))


class TestRubricFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        td = cls.td.name
        cls.black = synth(td, "black.mp4", "color=c=black:s=270x480:r=12:d=3")
        cls.moving = synth(td, "moving.mp4", "testsrc2=s=270x480:r=12:d=3")
        cls.static = synth(td, "static.mp4", "smptebars=s=270x480:r=12:d=3")
        cls.blur = os.path.join(td, "blur.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", cls.moving,
                        "-vf", "gblur=sigma=12", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", cls.blur],
                       check=True, capture_output=True)
        cls.rep = {k: rubric.measure(getattr(cls, k))
                   for k in ("black", "moving", "static", "blur")}

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def test_black_fails_everything(self):
        r = self.rep["black"]
        self.assertLess(r["overall"], 1.0)
        self.assertEqual(r["dimensions"]["سواد"], 0.0)
        self.assertEqual(r["dimensions"]["منطقة_كابشن"], 0.0)  # هوامش نظيفة ≠ كابشن
        self.assertEqual(r["measured"]["black_frame_ratio"], 1.0)
        self.assertTrue(r["black_intervals"])

    def test_moving_beats_static_on_motion_freeze(self):
        m, s = self.rep["moving"], self.rep["static"]
        self.assertGreater(m["dimensions"]["حركة"], s["dimensions"]["حركة"])
        self.assertGreater(m["dimensions"]["تجميد"], s["dimensions"]["تجميد"])
        self.assertEqual(s["measured"]["freeze_ratio"], 1.0)
        self.assertGreater(m["overall"], s["overall"])

    def test_sharp_beats_blur(self):
        self.assertGreater(self.rep["moving"]["dimensions"]["حدة"],
                           self.rep["blur"]["dimensions"]["حدة"] + 3)
        self.assertGreater(
            self.rep["moving"]["measured"]["median_sharpness_lap_var"],
            self.rep["blur"]["measured"]["median_sharpness_lap_var"] * 10)

    def test_no_caption_excludes_dimension(self):
        r = rubric.measure(self.moving, expect_caption=False)
        self.assertIsNone(r["dimensions"]["منطقة_كابشن"])
        self.assertGreater(r["overall"], 8)

    def test_missing_file_and_series(self):
        with self.assertRaises(ValueError):
            rubric.measure(os.path.join(self.td.name, "لا-يوجد.mp4"))
        s = self.rep["moving"]["series"]
        self.assertEqual(len(s), self.rep["moving"]["measured"]["frames"])
        self.assertIn("caption_edge", s[0])


class TestHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        state = prog.UiState(
            os.path.join(FINAL, "عينة", "مشروع-صغير.json"), cls.td.name,
            diag_notes_path=os.path.join(cls.td.name, "notes.json"))
        cls.server = prog.make_server(state, 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close()
        cls.td.cleanup()

    def req(self, path, body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data,
                                   headers={"Content-Type": "application/json",
                                            **(headers or {})},
                                   method="POST" if data else "GET")
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def test_home_is_rtl_unified(self):
        code, _, body = self.req("/")
        self.assertEqual(code, 200)
        html = body.decode()
        self.assertIn('dir="rtl"', html)
        self.assertIn("تايملاين", html)
        self.assertIn("/api/rubric", html)

    def test_health_and_sources(self):
        code, _, body = self.req("/api/health")
        d = json.loads(body)
        self.assertTrue(d["ok"])
        self.assertEqual(d["schema"], "story-nox-unified/2")  # القانوني
        self.assertEqual(d["diagnostic_schema"], schema.SCHEMA)
        self.assertEqual(set(d["diagnostic_sources"]),
                         {"sample", "script", "cards", "transcript"})
        code, _, body = self.req("/api/sources")
        self.assertEqual(
            {s["id"] for s in json.loads(body)["diagnostic_sources"]},
            {"sample", "script", "cards", "transcript"})

    def test_timeline_every_source_same_contract(self):
        for src in ("sample", "script", "cards", "transcript"):
            code, _, body = self.req(f"/api/timeline?source={src}")
            self.assertEqual(code, 200, src)
            tl = json.loads(body)
            self.assertEqual(tl["schema"], schema.SCHEMA, src)
            self.assertTrue(tl["validation"]["ok"], (src, tl["validation"]))
            self.assertGreater(tl["duration"], 0)
            for tr in tl["tracks"]:
                self.assertIn(tr["kind"], schema.KINDS)
                for c in tr["clips"]:
                    self.assertLess(c["start"], c["end"])
        code, _, _ = self.req("/api/timeline?source=../../etc")
        self.assertEqual(code, 400)  # قائمة بيضاء، لا مسارات حرة

    def test_sample_merges_broll_and_cut(self):
        _, _, body = self.req("/api/timeline?source=sample")
        kinds = [t["kind"] for t in json.loads(body)["tracks"]]
        for k in ("caption", "broll", "video", "audio", "cut"):
            self.assertIn(k, kinds)

    def test_notes_roundtrip_and_validation(self):
        code, _, body = self.req("/api/diagnostic/notes",
                                 {"time": 1.5, "text": "فحص <b>هنا</b>", "clip_id": "cap-1"})
        self.assertEqual(code, 201)
        note = json.loads(body)
        _, _, body = self.req("/api/diagnostic/notes")
        self.assertTrue(any(n["id"] == note["id"] for n in json.loads(body)))
        code, _, _ = self.req("/api/diagnostic/notes", {"time": 0, "text": "  "})
        self.assertEqual(code, 400)
        code, _, _ = self.req("/api/diagnostic/notes", {"time": -1, "text": "سالب"})
        self.assertEqual(code, 400)
        self.req("/api/diagnostic/notes/delete", {"id": note["id"]})
        _, _, body = self.req("/api/diagnostic/notes")
        self.assertFalse(any(n["id"] == note["id"] for n in json.loads(body)))

    def test_media_range(self):
        code, headers, body = self.req("/media/sample.mp4",
                                       headers={"Range": "bytes=0-99"})
        self.assertEqual(code, 206)
        self.assertEqual(len(body), 100)
        self.assertIn("bytes 0-99/", headers["Content-Range"])
        code, _, _ = self.req("/media/evil.mp4")
        self.assertEqual(code, 404)
        code, _, _ = self.req("/media/sample.mp4",
                              headers={"Range": "bytes=999999999-"})
        self.assertEqual(code, 416)

    def test_rubric_endpoint_measures_frames(self):
        code, _, body = self.req("/api/rubric", {"source": "script"})
        self.assertEqual(code, 200)
        d = json.loads(body)
        self.assertEqual(set(d["dimensions"]), set(rubric.WEIGHTS))
        self.assertGreater(d["measured"]["frames"], 10)
        self.assertTrue(0 <= d["overall"] <= 10)
        self.assertIn("series", d)
        code, _, _ = self.req("/api/rubric", {"source": "nope"})
        self.assertEqual(code, 400)

    def test_quality_endpoint_q1_q7(self):
        code, _, body = self.req("/api/quality", {"source": "script"})
        self.assertEqual(code, 200)
        d = json.loads(body)
        self.assertEqual([g["id"] for g in d["gates"]],
                         [f"Q{i}" for i in range(1, 8)])
        for g in d["gates"]:
            self.assertTrue(g["acceptance"])
        code, _, _ = self.req("/api/quality", {"source": "nope"})
        self.assertEqual(code, 400)

    def test_missing_source_media_returns_400_with_path_f6(self):
        # F6: ملف source غائب = 400 بالظبط (لا 500) والمسار حرفيًا في body
        diag = prog.diagnostic_mod()
        missing = os.path.join(self.td.name, "غير-موجود-f6.mp4")
        orig = diag.SOURCES["script"]["video"]
        diag.SOURCES["script"]["video"] = missing
        try:
            for endpoint in ("/api/quality", "/api/rubric"):
                status_code, _, body = self.req(endpoint, {"source": "script"})
                self.assertEqual(status_code, 400, (endpoint, body))
                self.assertIn(missing, body.decode("utf-8"), endpoint)
                self.assertIn("script", body.decode("utf-8"), endpoint)
        finally:
            diag.SOURCES["script"]["video"] = orig

    def test_404(self):
        code, _, _ = self.req("/api/not-found")
        self.assertEqual(code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
