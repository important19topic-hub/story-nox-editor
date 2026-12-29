#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
وحدة تصدير CPU مقسّمة قابلة للاستئناف — للفيديو الطويل.
=========================================================
الفكرة: تقسيم التايملاين أجزاء زمنية تُرمَّز متوازيًا (استغلال الأنوية
أفضل من خيوط x264 وحدها عند preset عالٍ)، كل جزء ببصمة محتوى:
- بصمة المهمة = sha256(بصمة ملف المصدر + بصمة التراكب + إعدادات الترميز
  + تقسيم الأجزاء). أي تغيير إعداد/مصدر = بصمة جديدة = لا إعادة استخدام صامتة.
- manifest JSON يُكتب بعد كل جزء (ذريًا) فيه sha256 كل جزء وحجمه وإطاراته.
- الاستئناف: جزء صالح (بصمة مطابقة + sha256 ملفه مطابق + مدة سليمة)
  يُتخطى؛ التالف/المفقود/المتغير يُعاد ترميزه وحده.
- الكتابة لملف .part ثم rename ذري: انقطاع أثناء جزء لا يترك جزءًا نصف
  صالح يُقبل لاحقًا.
- الصوت مسار واحد كامل (نسخ أو AAC) يُدمج أخيرًا: لا فجوات AAC عند الوصلات.
- الوصل stream-copy (concat demuxer) بنفس إعدادات الترميز وGOP مضبوط على
  حدود الأجزاء وscenecut=0: لا خفض جودة صامت، والفرق الوحيد عن المسار
  الواحد هو إطارات مفتاحية إضافية عند الحدود (يُقاس SSIM في القياس).
لا نشر/إرسال/مدفوع: ffmpeg محلي فقط.
"""
import concurrent.futures as cf
import hashlib, json, os, subprocess, time


def sha256_file(path, buf=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(buf), b""):
            h.update(chunk)
    return h.hexdigest()


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-show_entries",
                        "stream=codec_type,width,height,avg_frame_rate,nb_frames",
                        "-of", "json", path], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe فشل على {path}: {r.stderr[-300:]}")
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = v["avg_frame_rate"].split("/")
    return {"duration": float(d["format"]["duration"]), "width": v["width"],
            "height": v["height"], "fps": float(num) / float(den),
            "nb_frames": int(v["nb_frames"]) if v.get("nb_frames") else None}


class ChunkedExport:
    def __init__(self, src, out, workdir, overlay=None, chunk_s=6.0,
                 preset="medium", crf=18, workers=4, audio="copy",
                 vf=None, threads=None):
        self.src, self.out, self.workdir = src, out, workdir
        self.overlay, self.chunk_s = overlay, chunk_s
        self.preset, self.crf, self.workers = preset, crf, workers
        self.audio, self.vf, self.threads = audio, vf, threads
        os.makedirs(workdir, exist_ok=True)
        info = probe(src)
        self.dur, self.fps = info["duration"], info["fps"]
        chunk_s = max(1, round(chunk_s * self.fps)) / self.fps
        self.chunk_s = chunk_s
        n = max(1, int(-(-self.dur // chunk_s)))
        self.chunks = [(i, round(i * chunk_s, 3),
                        round(min(chunk_s, self.dur - i * chunk_s), 3))
                       for i in range(n)]
        spec = {"src_sha256": sha256_file(src),
                "overlay_sha256": sha256_file(overlay) if overlay else None,
                "chunk_s": chunk_s, "preset": preset, "crf": crf,
                "audio": audio, "vf": vf, "threads": threads, "fps": self.fps,
                "dur": round(self.dur, 3)}
        self.spec = spec
        self.fingerprint = hashlib.sha256(
            json.dumps(spec, sort_keys=True).encode()).hexdigest()
        self.manifest_path = os.path.join(workdir, "manifest.json")

    # ---------------------------------------------------------- manifest
    def _load_manifest(self):
        if os.path.isfile(self.manifest_path):
            try:
                with open(self.manifest_path, encoding="utf-8") as _json_file:
                    m = json.load(_json_file)
                if m.get("fingerprint") == self.fingerprint:
                    return m
            except (ValueError, OSError):
                pass
        return {"fingerprint": self.fingerprint, "spec": self.spec,
                "chunks": {}}

    def _save_manifest(self, m):
        tmp = self.manifest_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as _f2_file:
            json.dump(m, _f2_file,
                              ensure_ascii=False, indent=1)
        os.replace(tmp, self.manifest_path)

    def chunk_path(self, i):
        return os.path.join(self.workdir, f"جزء-{i:03d}.mp4")

    def _chunk_valid(self, i, start, dur, manifest):
        rec = manifest["chunks"].get(str(i))
        p = self.chunk_path(i)
        if not rec or not os.path.isfile(p):
            return False
        if os.path.getsize(p) != rec["size"] or sha256_file(p) != rec["sha256"]:
            return False
        try:
            return abs(probe(p)["duration"] - dur) < 0.15
        except RuntimeError:
            return False

    # ---------------------------------------------------------- ترميز جزء
    def _encode_chunk(self, i, start, dur):
        threads = self.threads or max(1, (os.cpu_count() or 4) // self.workers)
        gop = max(1, round(self.chunk_s * self.fps))
        cmd = ["ffmpeg", "-v", "error", "-y",
               "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", self.src]
        if self.overlay:
            cmd += ["-ss", f"{start:.3f}", "-t", f"{dur:.3f}",
                    "-i", self.overlay]
            fc = "[0:v][1:v]overlay=0:0"
            if self.vf:
                fc += f",{self.vf}"
            cmd += ["-filter_complex", fc + "[v]", "-map", "[v]"]
        elif self.vf:
            cmd += ["-vf", self.vf]
        part = self.chunk_path(i) + ".part.mp4"
        cmd += ["-an", "-c:v", "libx264", "-preset", self.preset,
                "-crf", str(self.crf), "-threads", str(threads),
                "-g", str(gop), "-keyint_min", str(gop), "-sc_threshold", "0",
                "-pix_fmt", "yuv420p", "-video_track_timescale", "30000",
                part]
        t0 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"ترميز جزء {i} فشل: {r.stderr[-500:]}")
        os.replace(part, self.chunk_path(i))     # ذري: لا جزء نصف صالح
        info = probe(self.chunk_path(i))
        return {"sha256": sha256_file(self.chunk_path(i)),
                "size": os.path.getsize(self.chunk_path(i)),
                "frames": info["nb_frames"], "duration": info["duration"],
                "encode_s": round(time.time() - t0, 2)}

    # ---------------------------------------------------------- التشغيل
    def run(self, fail_after=None):
        """fail_after: محاكاة انقطاع بعد N أجزاء مُرمَّزة في هذه الجولة."""
        t0 = time.time()
        manifest = self._load_manifest()
        todo, skipped = [], []
        for i, start, dur in self.chunks:
            if self._chunk_valid(i, start, dur, manifest):
                skipped.append(i)
            else:
                todo.append((i, start, dur))
        encoded, interrupted = [], False
        if todo:
            with cf.ThreadPoolExecutor(max_workers=self.workers) as ex:
                futs = {ex.submit(self._encode_chunk, i, s, d): i
                        for i, s, d in todo}
                for fut in cf.as_completed(futs):
                    i = futs[fut]
                    manifest["chunks"][str(i)] = fut.result()
                    self._save_manifest(manifest)   # حفظ بعد كل جزء
                    encoded.append(i)
                    if fail_after is not None and len(encoded) >= fail_after \
                            and len(encoded) < len(todo):
                        interrupted = True
                        for f in futs:
                            f.cancel()
                        break
        if todo:  # أجزاء اكتملت أثناء الإيقاف تُسجَّل فلا تُعاد عند الاستئناف
            for fut, i in futs.items():
                if fut.done() and not fut.cancelled() \
                        and str(i) not in manifest["chunks"]:
                    try:
                        manifest["chunks"][str(i)] = fut.result()
                    except Exception:
                        pass
            self._save_manifest(manifest)
        report = {"fingerprint": self.fingerprint[:16],
                  "chunks_total": len(self.chunks),
                  "encoded_this_run": sorted(encoded),
                  "skipped_valid": skipped, "interrupted": interrupted,
                  "elapsed_s": round(time.time() - t0, 2)}
        if interrupted:
            return report
        # وصل + صوت مسار واحد + faststart
        lst = os.path.join(self.workdir, "وصل.txt")
        with open(lst, "w", encoding="utf-8") as f:
            for i, _, _ in self.chunks:
                f.write(f"file '{os.path.abspath(self.chunk_path(i))}'\n")
        tmp_out = self.out + ".part.mp4"
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
               "-i", lst, "-i", self.src, "-map", "0:v", "-map", "1:a?"]
        cmd += (["-c:a", "copy"] if self.audio == "copy"
                else ["-c:a", "aac", "-b:a", "160k"])
        cmd += ["-c:v", "copy", "-movflags", "+faststart",
                "-shortest", tmp_out]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"الوصل فشل: {r.stderr[-500:]}")
        os.replace(tmp_out, self.out)
        info = probe(self.out)
        report.update({"out": self.out, "out_size": os.path.getsize(self.out),
                       "out_duration": info["duration"],
                       "out_frames": info["nb_frames"],
                       "elapsed_s": round(time.time() - t0, 2),
                       "fps_effective": round((info["nb_frames"] or 0)
                                              / max(0.01, time.time() - t0), 1)})
        return report


def baseline_single_pass(src, out, overlay=None, preset="medium", crf=18,
                         audio="copy", vf=None):
    """نفس الإعدادات بمسار واحد — مرجع القياس قبل/بعد."""
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", src]
    if overlay:
        cmd += ["-i", overlay]
        fc = "[0:v][1:v]overlay=0:0" + (f",{vf}" if vf else "")
        cmd += ["-filter_complex", fc + "[v]", "-map", "[v]", "-map", "0:a?"]
    else:
        if vf:
            cmd += ["-vf", vf]
        cmd += ["-map", "0:v", "-map", "0:a?"]
    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-threads", str(os.cpu_count() or 4), "-pix_fmt", "yuv420p"]
    cmd += (["-c:a", "copy"] if audio == "copy"
            else ["-c:a", "aac", "-b:a", "160k"])
    cmd += ["-t", f"{probe(src)['duration']:.3f}",
            "-movflags", "+faststart", out]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"المسار الواحد فشل: {r.stderr[-500:]}")
    el = time.time() - t0
    info = probe(out)
    return {"out": out, "elapsed_s": round(el, 2),
            "out_size": os.path.getsize(out),
            "out_duration": info["duration"], "out_frames": info["nb_frames"],
            "fps_effective": round((info["nb_frames"] or 0) / el, 1)}


def ssim(a, b):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", a, "-i", b,
                        "-lavfi", "ssim", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re
    m = re.search(r"All:([\d.]+)", r.stderr)
    return float(m.group(1)) if m else None
