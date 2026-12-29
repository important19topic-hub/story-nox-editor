#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ربط تطبيق خطة drift المعتمدة بمشروع (بند 05).

المشروع مولّد موسوم بعقد story-nox-unified/2 القائم (timeline/tracks/
clips + house_spec.graph_curves.speed) لا خام كاميرتين. التسامح الرقمي
معلن قبل التشغيل: مدة/نهاية الكليب بعد التطبيق ضمن
drift05.APPLY_TOLERANCE_S ‏(2e-6ث) من المتوقع. كل رفض يُثبت بصفر
تعديل: JSON المشروع قبل/بعد حرفيًا. لا فرض افتراضي أبدًا.
آخر قسم برهان رندر فعلي end-to-end: خطة معتمدة على نسخة مشروع
ثم رندر بمسار المشروع القائم render_clip_graph
(رندر-غراف-وسرعة.py) على عينة مولّدة موسومة 3ث/128x72 في مجلد
مؤقت يُحذف، وقياس ffprobe وبداية نبضة نهاية الكليب في PCM مفكوك
قبل التعويض وبعده. تسامحات الرندر معلنة في القسم قبل التشغيل.
وقسم أخير للخطة القطعية (غير الخطية) بنفس عقد الاعتماد: ربط
ببصمة ورفض مسمّى وصفر تعديل، تطبيق على نسخة بمنحنى speed
hold بزمن التايملاين، ورندر فعلي end-to-end على مولّد موسوم
9ث بثلاثة مقاطع (0/+2000/-1000ppm) ونبضات معلومة في كل مقطع.
التشغيل: python3 اختبارات-ربط-drift-مشروع-05.py"""
import array
import copy
import importlib.util
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


drift05 = load("drift05_project_tests", "تعويض-drift-مزامنة-05.py")
graph = load("graph_model_drift_tests", "سحب-قص-وغراف.py")

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def project():
    return {
        "schema": "story-nox-unified/2", "name": "مولّد-drift",
        "timeline": {"width": 1920, "height": 1080, "fps": 25, "tracks": [
            {"id": "مرجع", "kind": "video", "z_order": 0, "muted": False,
             "hidden": False, "clips": [
                 {"id": "كاميرا-1", "kind": "video", "source": "cam1.mp4",
                  "timeline_start": 0.0, "source_in": 0.0,
                  "source_out": 60.64, "duration": 60.64, "text": "",
                  "opacity": 1.0, "gain_db": 0.0, "scale": 1.0}]},
            {"id": "ثانية", "kind": "video", "z_order": 10, "muted": False,
             "hidden": False, "clips": [
                 {"id": "كاميرا-2", "kind": "video", "source": "cam2.mp4",
                  "timeline_start": 0.64, "source_in": 0.0,
                  "source_out": 60.0, "duration": 60.0, "text": "",
                  "opacity": 1.0, "gain_db": 0.0, "scale": 1.0}]},
            {"id": "كابشن", "kind": "caption", "z_order": 20,
             "muted": False, "hidden": False, "clips": [
                 {"id": "ك1", "kind": "text", "source": "",
                  "timeline_start": 1.0, "source_in": 0.0,
                  "source_out": None, "duration": 2.0, "text": "نص",
                  "opacity": 1.0, "gain_db": 0.0, "scale": 1.0}]},
        ]},
        "style": "horror_cold", "captions": {}, "audio": {},
        "export": {"targets": ["draft"]}, "notes": [], "broll": [],
        "house_spec": {}, "edit_requests": [], "approvals": {},
        "provenance": {"converted_from": "generated-drift-test"},
    }


def clip_of(proj, clip_id):
    return next(c for tr in proj["timeline"]["tracks"]
                for c in tr["clips"] if c["id"] == clip_id)


def canon(proj):
    return json.dumps(proj, ensure_ascii=False, sort_keys=True)


TOL = drift05.APPLY_TOLERANCE_S
check("تسامح رقمي معلن قبل التشغيل", TOL == 2e-6)

proj = project()
plan = drift05.compensation_plan(500.0, 0.64, 60.0)
bound = drift05.bind_plan_to_project(plan, proj, "كاميرا-2", opt_in=True)
check("الربط بصمة+هدف وapplied تبقى False والأصل بلا لمس",
      bound["applied"] is False and len(bound["plan_fingerprint"]) == 64
      and bound["target"]["clip_id"] == "كاميرا-2"
      and "plan_fingerprint" not in plan and canon(proj) == canon(project()))

# ------------------------------------------------ رفض: صفر تعديل حرفيًا
def rejected(name, proj_in, plan_in, **kw):
    before = canon(proj_in)
    r = drift05.apply_plan_to_project(proj_in, plan_in, **kw)
    check(name, r["applied"] is False and r["status"] == "rejected"
          and bool(r["reason"]) and r["project"] is None
          and canon(proj_in) == before, str(r.get("reason")))
    return r


rejected("رفض بلا opt-in (افتراضي)", proj, bound, reviewer="مراجع")
rejected("رفض opt-in غير True حرفيًا", proj, bound,
         reviewer="مراجع", opt_in="yes")
rejected("رفض بلا اسم مراجع", proj, bound, opt_in=True)
rejected("رفض اسم مراجع فارغ/مسافات", proj, bound,
         reviewer="  ", opt_in=True)
rejected("رفض خطة غير مربوطة ببصمة", proj, plan,
         reviewer="مراجع", opt_in=True)
rejected("رفض تقرير محجوب بلا خطة", proj,
         {"status": "blocked", "applied": False, "drift_ppm": 500.0,
          "plan": None, "blocked_reasons": ["ثقة منخفضة"]},
         reviewer="مراجع", opt_in=True)
corrupt = copy.deepcopy(bound)
corrupt["audio_atempo"] = 0.5
rejected("رفض خطة فاسدة (atempo لا يطابق ppm)", proj, corrupt,
         reviewer="مراجع", opt_in=True)
tampered = copy.deepcopy(bound)
tampered["drift_ppm"] = 250.0
tampered["audio_atempo"] = round(1 / 1.00025, 8)
tampered["video_setpts_factor"] = round(1.00025, 8)
rejected("رفض خطة معدّلة بعد الربط (بصمة)", proj, tampered,
         reviewer="مراجع", opt_in=True)
already = copy.deepcopy(bound)
already["applied"] = True
rejected("رفض خطة applied=True سلفًا", proj, already,
         reviewer="مراجع", opt_in=True)
rejected("رفض clip_id لا يطابق المربوط", proj, bound,
         clip_id="كاميرا-1", reviewer="مراجع", opt_in=True)
other_proj = project()
other_proj["timeline"]["tracks"][1]["clips"] = []
rejected("رفض كليب غير موجود في المشروع المستهدف", other_proj, bound,
         reviewer="مراجع", opt_in=True)
changed = project()
clip_of(changed, "كاميرا-2")["duration"] = 59.0
rejected("رفض كليب تغيّر بعد الربط (بصمة)", changed, bound,
         reviewer="مراجع", opt_in=True)
try:
    drift05.bind_plan_to_project(plan, proj, "غير-موجود", opt_in=True)
    bind_err = ""
except ValueError as e:
    bind_err = str(e)
check("ربط كليب غير موجود يرفع سببًا مسمّى", "غير موجود" in bind_err, bind_err)
try:
    drift05.bind_plan_to_project(plan, proj, "كاميرا-2")
    bind_err2 = ""
except ValueError as e:
    bind_err2 = str(e)
check("ربط بلا opt-in يرفع سببًا مسمّى", "opt_in" in bind_err2, bind_err2)

# ------------------------------------------------ تطبيق معتمد كامل
before = canon(proj)
r = drift05.apply_plan_to_project(
    proj, bound, reviewer="مراجع بشري", opt_in=True,
    approved_at="2026-12-21T03:42:56+03:00")
new = r["project"]
target = clip_of(new, "كاميرا-2")
curve = new["house_spec"]["graph_curves"]["كاميرا-2"]["speed"]
audit = new["house_spec"][drift05.AUDIT_KEY]
check("تطبيق معتمد: نسخة جديدة والأصل حرفيًا بلا لمس",
      r["applied"] is True and r["status"] == "applied"
      and new is not proj and canon(proj) == before)
check("مدة/نهاية بعد +500ppm×60ث تطابق 60.03/60.67 ضمن التسامح المعلن",
      abs(target["duration"] - 60.03) <= TOL
      and abs(target["timeline_start"] + target["duration"] - 60.67) <= TOL,
      f"duration={target['duration']}")
check("منحنى speed القائم = atempo وتكامله يستهلك 60ث مصدر",
      curve["property"] == "speed"
      and all(abs(p["value"] - bound["audio_atempo"]) <= 1e-10
              for p in curve["points"])
      and abs(curve["points"][0]["value"] * target["duration"] - 60.0) <= 1e-6
      and graph.validate_curve(curve)["property"] == "speed")
check("بقية الكليبات حرفيًا بلا تغيير وهدفها عدا duration كما هو",
      clip_of(new, "كاميرا-1") == clip_of(proj, "كاميرا-1")
      and clip_of(new, "ك1") == clip_of(proj, "ك1")
      and {k: v for k, v in target.items() if k != "duration"}
      == {k: v for k, v in clip_of(proj, "كاميرا-2").items()
          if k != "duration"})
check("سجل تدقيق داخل المعدّل: من/متى/ppm/إزاحة/بصمة/applied=True",
      len(audit) == 1 and audit[0]["applied"] is True
      and audit[0]["reviewer"] == "مراجع بشري"
      and audit[0]["approved_at"] == "2026-12-21T03:42:56+03:00"
      and audit[0]["drift_ppm"] == 500.0
      and audit[0]["intercept_offset_s"] == 0.64
      and audit[0]["plan_fingerprint"] == bound["plan_fingerprint"]
      and drift05.AUDIT_KEY not in proj["house_spec"])

# ------------------------------------------------ تطبيق مكرر
dup = rejected("رفض تطبيق مكرر على مشروع سبق تطبيقه (لا مضاعفة)",
               new, bound, reviewer="مراجع بشري", opt_in=True)
check("سبب التكرار صريح: مطبقة سلفًا بنفس البصمة",
      "مطبقة سلفًا" in dup["reason"], dup["reason"])

# ------------------------------------------------ تركيب فوق speed قائم
proj2 = project()
clip_of(proj2, "كاميرا-2")["graph_curves"] = [
    {"property": "speed", "points": [
        {"t": 0.0, "value": 2.0, "interp": "hold", "in": None, "out": None},
        {"t": 60.0, "value": 2.0, "interp": "hold", "in": None,
         "out": None}]},
    {"property": "opacity", "points": [
        {"t": 0.0, "value": 1.0, "interp": "hold"},
        {"t": 60.0, "value": 1.0, "interp": "hold"}]}]
bound2 = drift05.bind_plan_to_project(
    drift05.compensation_plan(-500.0, 0.64, 60.0), proj2, "كاميرا-2",
    opt_in=True)
r2 = drift05.apply_plan_to_project(proj2, bound2, reviewer="مراجع",
                                   opt_in=True,
                                   approved_at="2026-12-21T03:42:56+03:00")
t2 = clip_of(r2["project"], "كاميرا-2")
sp2 = t2["graph_curves"][0]
check("تركيب -500ppm فوق speed قائم على الكليب: مدة 59.97 وقيم×atempo",
      r2["applied"] is True and abs(t2["duration"] - 59.97) <= TOL
      and abs(sp2["points"][1]["t"] - 59.97) <= TOL
      and abs(sp2["points"][0]["value"]
              - 2.0 * bound2["audio_atempo"]) <= 1e-9
      and t2["graph_curves"][1] == clip_of(proj2, "كاميرا-2")["graph_curves"][1]
      and "graph_curves" not in r2["project"]["house_spec"],
      str(r2.get("reason")))

# ------------------------------------------------ رندر فعلي end-to-end
# عينة مولّدة موسومة: كاميرا-2 مدتها 3ث وساعتها أسرع +1000ppm
# (حد القبول الأقصى)، نبضة chirp عند 0.2ث وعند 2.8/1.001 في
# مصدرها = لحظة المرجع 2.8ث. قبل التعويض خطأ النهاية المتوقع
# حسابيًا -(2.8-2.8/1.001) = -2.797ms، وبعده المعدل الصحيح يجعل
# فاصل النبضتين 2.6ث كما المرجع (intercept خارج نطاق الوحدة:
# الموضع لخطة المزامنة العالمية، هنا تعويض المعدل فقط).
# تسامحات معلنة قبل التشغيل: حاوية/صوت ffprobe ضمن 25ms من
# المتوقع، فيديو ضمن فريم واحد 40ms عند 25fps (كمّ الفريمات
# أكبر من إزاحة drift نفسها فلا برهان مزامنة فيديو بهذه العينة)،
# بداية نبضة/فاصل ضمن 1.5ms. الرندر بمسار المشروع القائم
# render_clip_graph كما هو: افتراضيًا (مقاطع atempo ‏0.5ث كما
# يصله تصدير برنامج.py) وبمقطع واحد (سرعة ثابتة فمتوسط المقطع
# دقيق وانحرافه صفر — معامل قائم في المسار لا مسار موازٍ).
render_mod = load("graph_render_drift_tests", "رندر-غراف-وسرعة.py")
R_DUR, R_PPM, R_FACTOR = 3.0, 1000.0, 1.001
R_REF_END, R_START = 2.8, 0.2
R_DUR_TOL_S, R_VIDEO_TOL_S, R_ONSET_TOL_MS = 0.025, 0.04, 1.5
check("تسامحات رندر معلنة قبل التشغيل",
      (R_DUR_TOL_S, R_VIDEO_TOL_S, R_ONSET_TOL_MS) == (0.025, 0.04, 1.5))


def _onset(path, lo, hi, tmp):
    """بداية أول نبضة في [lo,hi) من PCM مفكوك 48kHz (عتبة 15%)."""
    dec = os.path.join(tmp, "dec.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path,
                    "-map", "0:a", "-ac", "1", "-ar", "48000", dec],
                   check=True, capture_output=True)
    with wave.open(dec) as w:
        sr, raw = w.getframerate(), w.readframes(w.getnframes())
    y = array.array("h")
    y.frombytes(raw)
    seg = y[int(lo * sr):int(hi * sr)]
    thr = 0.15 * max(abs(v) for v in seg)
    return lo + next(i for i, v in enumerate(seg) if abs(v) > thr) / sr


with tempfile.TemporaryDirectory(prefix="drift-render-") as tmp:
    sr = 48000
    samples = [0.0] * int(R_DUR * sr)
    for onset in (R_START, R_REF_END / R_FACTOR):
        for i in range(int(0.08 * sr)):
            t = i / sr
            env = min(1.0, t / 0.001) * min(1.0, (0.08 - t) / 0.005)
            samples[int(onset * sr) + i] += (
                0.8 * math.sin(2 * math.pi * (500 * t + 4000 * t * t))
                * env)
    wav_path = os.path.join(tmp, "cam2.wav")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(struct.pack(
            f"<{len(samples)}h",
            *[int(max(-1.0, min(1.0, v)) * 32767) for v in samples]))
    src_path = os.path.join(tmp, "cam2.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "color=c=0x202830:s=128x72:r=25:d=3", "-i", wav_path,
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
         "-preset", "ultrafast", "-crf", "28", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-t", "3", src_path],
        check=True, capture_output=True)

    def rclip(cid, source, dur):
        return {"id": cid, "kind": "video", "source": source,
                "timeline_start": 0.0, "source_in": 0.0,
                "source_out": dur, "duration": dur, "text": "",
                "opacity": 1.0, "gain_db": 0.0, "scale": 1.0}

    rproj = {
        "schema": "story-nox-unified/2", "name": "مولّد-drift-رندر",
        "timeline": {"width": 128, "height": 72, "fps": 25, "tracks": [
            {"id": "مرجع", "kind": "video", "z_order": 0,
             "muted": False, "hidden": False,
             "clips": [rclip("كاميرا-1", "cam1.mp4", R_DUR * R_FACTOR)]},
            {"id": "ثانية", "kind": "video", "z_order": 10,
             "muted": False, "hidden": False,
             "clips": [rclip("كاميرا-2", src_path, R_DUR)]}]},
        "style": "horror_cold", "captions": {}, "audio": {},
        "export": {"targets": ["draft"]}, "notes": [], "broll": [],
        "house_spec": {}, "edit_requests": [], "approvals": {},
        "provenance": {"converted_from": "generated-drift-render-test"}}
    rplan = drift05.compensation_plan(R_PPM, 0.0, R_DUR)
    rbound = drift05.bind_plan_to_project(rplan, rproj, "كاميرا-2",
                                          opt_in=True)
    rbefore = canon(rproj)
    rapplied = drift05.apply_plan_to_project(
        rproj, rbound, reviewer="مراجع اختباري صريح", opt_in=True,
        approved_at="2026-12-21T04:03:18+03:00")
    audit = rapplied["audit"]
    curves = render_mod.graph_curves_from_project(
        rapplied["project"])["كاميرا-2"]
    check("رندر: خطة أصلية applied=False والأصل بلا لمس ومدة 3->3.003",
          rplan["applied"] is False and canon(rproj) == rbefore
          and rapplied["applied"] is True
          and audit["duration_before_s"] == 3.0
          and audit["duration_after_s"] == 3.003
          and curves["speed"]["points"][0]["value"]
          == rplan["audio_atempo"])
    check("فلتر asetrate المعلن بقسمة factor (تمديد لا تقصير)",
          "asetrate=48000/1.00100000"
          in rplan["ffmpeg_audio_resample_filter"],
          rplan["ffmpeg_audio_resample_filter"])

    reps, onsets = {}, {}
    for name, kw in (
            ("قبل", dict(curves={}, duration=R_DUR)),
            ("بعد-افتراضي", dict(curves=curves,
                                  duration=audit["duration_after_s"])),
            ("بعد-مقطع-واحد", dict(
                curves=curves, duration=audit["duration_after_s"],
                audio_chunk_seconds=audit["duration_after_s"]))):
        out = os.path.join(tmp, name + ".mp4")
        reps[name] = render_mod.render_clip_graph(
            src_path, out, width=128, height=72, fps=25,
            preset="ultrafast", crf=28, **kw)
        onsets[name] = (_onset(out, 0.0, 0.6, tmp),
                        _onset(out, 2.4, 3.05, tmp))
    exp_after = audit["duration_after_s"]
    check("رندر قبل: ffprobe حاوية/صوت/فيديو = 3.000 ضمن التسامح",
          abs(reps["قبل"]["output"]["duration"] - R_DUR) <= R_DUR_TOL_S
          and abs(reps["قبل"]["output"]["audio_duration"] - R_DUR)
          <= R_DUR_TOL_S
          and abs(reps["قبل"]["output"]["video_duration"] - R_DUR)
          <= R_VIDEO_TOL_S,
          str(reps["قبل"]["output"]))
    check("رندر بعد: ffprobe حاوية/صوت = 3.003 متوقع وفيديو ضمن فريم",
          all(abs(reps[n]["output"]["duration"] - exp_after)
              <= R_DUR_TOL_S
              and abs(reps[n]["output"]["audio_duration"] - exp_after)
              <= R_DUR_TOL_S
              and abs(reps[n]["output"]["video_duration"] - exp_after)
              <= R_VIDEO_TOL_S
              for n in ("بعد-افتراضي", "بعد-مقطع-واحد")),
          str({n: reps[n]["output"] for n in reps}))
    err = {n: (onsets[n][1] - R_REF_END) * 1000 for n in onsets}
    interval = {n: ((onsets[n][1] - onsets[n][0])
                    - (R_REF_END - R_START)) * 1000 for n in onsets}
    print("قياس رندر drift حرفيًا: "
          + "؛ ".join(
              f"{n} مدة={reps[n]['output']['duration']} "
              f"صوت={reps[n]['output']['audio_duration']} "
              f"فيديو={reps[n]['output']['video_duration']} "
              f"مقاطع={reps[n]['audio']['chunks']} "
              f"بداية={onsets[n][0]:.6f} نهاية={onsets[n][1]:.6f} "
              f"خطأ-نهاية={err[n]:.3f}ms خطأ-فاصل={interval[n]:.3f}ms"
              for n in reps))
    check("قبل التعويض: خطأ نهاية مقاس يطابق المتوقع -2.797ms",
          abs(err["قبل"] - (-(R_REF_END - R_REF_END / R_FACTOR) * 1000))
          <= R_ONSET_TOL_MS, f"err={err['قبل']:.3f}ms")
    check("بعد التعويض مقطعًا واحدًا: خطأ معدل (فاصل) ضمن 1.5ms وأحسن من قبل",
          reps["بعد-مقطع-واحد"]["audio"]["chunks"] == 1
          and reps["بعد-مقطع-واحد"]["audio"]["max_sync_deviation_ms"]
          == 0.0
          and abs(interval["بعد-مقطع-واحد"]) <= R_ONSET_TOL_MS
          and abs(interval["بعد-مقطع-واحد"]) < abs(interval["قبل"]),
          f"interval={interval['بعد-مقطع-واحد']:.3f}ms "
          f"before={interval['قبل']:.3f}ms")
    # كان atempo يقدّم المحتوى ~21ms لكل مقطع (priming WSOLA بلا
    # تعويض) فيتراكم افتراضيًا إلى -125.979ms على 3ث؛ أُصلح في
    # وحدة الرندر بـrubberband أولًا (21 ديسمبر 2026) فصار الخطأ
    # المطلق نفسه ضمن التسامح مقطّعًا ومقطعًا واحدًا.
    check("رندر افتراضي مقطّع: خطأ نهاية مطلق ضمن 1.5ms (rubberband)",
          abs(err["بعد-افتراضي"]) <= R_ONSET_TOL_MS,
          f"err={err['بعد-افتراضي']:.3f}ms")
    check("مقطع واحد: خطأ نهاية مطلق ضمن 1.5ms (rubberband)",
          abs(err["بعد-مقطع-واحد"]) <= R_ONSET_TOL_MS,
          f"err={err['بعد-مقطع-واحد']:.3f}ms")

# ------------------------------------------------ خطة قطعية: ربط/تطبيق
# حقيقة موسومة بالبناء: إزاحة 0.64ث ثم مقاطع 0/+2000/-1000ppm على
# 12ث (عقد 0/4/8/12 بإزاحات .640/.640/.648/.644)؛ مدة بعد التعويض
# 12.004 وحدّا المقطعين الأخيرين بزمن التايملاين 8.008/12.004 لا
# بزمن المصدر 8/12. تسامحات معلنة قبل التشغيل: مدة/نهاية/تكامل
# منحنى ضمن 1e-6ث، ومطابقة مدة كليب/خطة ضمن
# drift05.PIECEWISE_DURATION_TOL_S ‏(2ms).
def pw_project():
    p = project()
    clip_of(p, "كاميرا-1").update(duration=12.004, source_out=12.644)
    clip_of(p, "كاميرا-2").update(duration=12.0, source_out=12.0)
    return p


pw_plan = drift05.nonlinear_compensation_plan(
    [4.0, 8.0], [0.64, 0.648], 12.0, start_slope=0.0, end_slope=-0.001)
check("قطعية: pending وapplied=False ونقاط speed بزمن التايملاين",
      pw_plan["status"] == "pending_approval"
      and pw_plan["applied"] is False
      and [s["drift_ppm"] for s in pw_plan["segments"]]
      == [0.0, 2000.0, -1000.0]
      and [pt["t"] for pt in pw_plan["speed_curve"]["points"]]
      == [0.0, 4.0, 8.008, 12.004],
      str(pw_plan["speed_curve"]))
pw_proj = pw_project()
pw_bound = drift05.bind_plan_to_project(pw_plan, pw_proj, "كاميرا-2",
                                        opt_in=True)
check("قطعية: ربط ببصمة وapplied تبقى False والأصل بلا لمس",
      pw_bound["applied"] is False
      and len(pw_bound["plan_fingerprint"]) == 64
      and "plan_fingerprint" not in pw_plan
      and canon(pw_proj) == canon(pw_project()))
rejected("قطعية: رفض بلا opt-in", pw_proj, pw_bound, reviewer="مراجع")
rejected("قطعية: رفض بلا اسم مراجع", pw_proj, pw_bound, opt_in=True)
rejected("قطعية: رفض خطة غير مربوطة ببصمة", pw_proj, pw_plan,
         reviewer="مراجع", opt_in=True)
rejected("قطعية: رفض تقرير محجوب بلا خطة", pw_proj,
         {"status": "blocked", "applied": False,
          "model": "piecewise_linear_offset", "mean_drift_ppm": None,
          "plan": None, "blocked_reasons": ["قفزة إزاحة"]},
         reviewer="مراجع", opt_in=True)
pw_tampered = copy.deepcopy(pw_bound)
pw_tampered["offset_knots"][2]["offset_s"] = 0.650
rejected("قطعية: رفض عقدة معدّلة بعد الربط (بصمة)", pw_proj,
         pw_tampered, reviewer="مراجع", opt_in=True)
pw_lie = copy.deepcopy(pw_bound)
pw_lie["segments"][1]["audio_atempo"] *= 1.01
lie_r = rejected("قطعية: رفض خطة معلنة كاذبة (atempo لا يطابق الميل)",
                 pw_proj, pw_lie, reviewer="مراجع", opt_in=True)
check("قطعية: سبب كشف الكذبة مسمّى بالمقطع", "المقطع القطعي 1"
      in lie_r["reason"], lie_r["reason"])
pw_srctime = copy.deepcopy(pw_bound)
pw_srctime["speed_curve"]["points"][2]["t"] = 8.0
rejected("قطعية: رفض speed_curve بإحداثيات زمن المصدر", pw_proj,
         pw_srctime, reviewer="مراجع", opt_in=True)
rejected("قطعية: رفض مدة كليب لا تطابق مدة الخطة", project(),
         drift05.bind_plan_to_project(pw_plan, project(), "كاميرا-2",
                                      opt_in=True),
         reviewer="مراجع", opt_in=True)

pw_before = canon(pw_proj)
pw_r = drift05.apply_plan_to_project(
    pw_proj, pw_bound, reviewer="مراجع بشري", opt_in=True,
    approved_at="2026-12-21T04:35:38+03:00")
pw_new = pw_r["project"]
pw_target = clip_of(pw_new, "كاميرا-2")
pw_curve = pw_new["house_spec"]["graph_curves"]["كاميرا-2"]["speed"]
pw_pts = pw_curve["points"]
pw_integral = sum(p["value"] * (q["t"] - p["t"])
                  for p, q in zip(pw_pts, pw_pts[1:]))
check("قطعية: تطبيق معتمد على نسخة والأصل حرفيًا بلا لمس",
      pw_r["applied"] is True and pw_new is not pw_proj
      and canon(pw_proj) == pw_before, str(pw_r.get("reason")))
check("قطعية: مدة 12->12.004 ونهاية 12.644 ضمن 1e-6ث",
      abs(pw_target["duration"] - 12.004) <= 1e-6
      and abs(pw_target["timeline_start"] + pw_target["duration"]
              - 12.644) <= 1e-6, f"duration={pw_target['duration']}")
check("قطعية: منحنى speed hold بمقاطع atempo وتكامله 12ث مصدر",
      [p["t"] for p in pw_pts] == [0.0, 4.0, 8.008, 12.004]
      and all(p["interp"] == "hold" for p in pw_pts)
      and abs(pw_integral - 12.0) <= 1e-6
      and graph.validate_curve(pw_curve)["property"] == "speed",
      f"integral={pw_integral}")
check("قطعية: بقية الكليبات حرفيًا وتدقيق بالمقاطع/العقد/المراجع",
      clip_of(pw_new, "كاميرا-1") == clip_of(pw_proj, "كاميرا-1")
      and clip_of(pw_new, "ك1") == clip_of(pw_proj, "ك1")
      and pw_r["audit"]["model"] == "piecewise_linear_offset"
      and pw_r["audit"]["segments"] == 3
      and pw_r["audit"]["mean_drift_ppm"] == pw_plan["mean_drift_ppm"]
      and pw_r["audit"]["reviewer"] == "مراجع بشري"
      and pw_r["audit"]["plan_fingerprint"]
      == pw_bound["plan_fingerprint"])
rejected("قطعية: رفض تطبيق مكرر (لا مضاعفة)", pw_new, pw_bound,
         reviewer="مراجع بشري", opt_in=True)

# تركيب فوق speed قائم hold: تكامل المصدر محفوظ حرفيًا
pw_proj2 = pw_project()
clip_of(pw_proj2, "كاميرا-2")["graph_curves"] = [
    {"property": "speed", "points": [
        {"t": 0.0, "value": 2.0, "interp": "hold", "in": None,
         "out": None},
        {"t": 6.0, "value": 0.5, "interp": "hold", "in": None,
         "out": None},
        {"t": 12.0, "value": 0.5, "interp": "hold", "in": None,
         "out": None}]}]
pw_r2 = drift05.apply_plan_to_project(
    pw_proj2,
    drift05.bind_plan_to_project(pw_plan, pw_proj2, "كاميرا-2",
                                 opt_in=True),
    reviewer="مراجع", opt_in=True)
pw_pts2 = clip_of(pw_r2["project"], "كاميرا-2")["graph_curves"][0]["points"]
pw_int2 = sum(p["value"] * (q["t"] - p["t"])
              for p, q in zip(pw_pts2, pw_pts2[1:]))
check("قطعية: تركيب فوق hold قائم بنقاط اتحاد وتكامل 15ث محفوظ",
      pw_r2["applied"] is True
      and [p["t"] for p in pw_pts2] == [0.0, 4.0, 6.004, 8.008, 12.004]
      and abs(pw_int2 - 15.0) <= 1e-6, f"pts={pw_pts2} int={pw_int2}")
pw_proj3 = pw_project()
clip_of(pw_proj3, "كاميرا-2")["graph_curves"] = [
    {"property": "speed", "points": [
        {"t": 0.0, "value": 1.0, "interp": "linear", "in": None,
         "out": None},
        {"t": 12.0, "value": 2.0, "interp": "linear", "in": None,
         "out": None}]}]
rejected("قطعية: رفض تركيب فوق speed بغير hold (لا تقريب صامت)",
         pw_proj3,
         drift05.bind_plan_to_project(pw_plan, pw_proj3, "كاميرا-2",
                                      opt_in=True),
         reviewer="مراجع", opt_in=True)

# ------------------------------------------------ رندر قطعي end-to-end
# مولّد موسوم 9ث/128x72/25fps: إزاحة صفر عند البداية ومقاطع
# 0/+2000/-1000ppm (عقد 0/3/6/9 بإزاحات 0/0/.006/.003)، نبضة في
# كل مقطع عند لحظات مرجع 1/4.5/8ث (على حدود مقاطع صوت الرندر
# 0.5ث قصدًا: عابر حدّي كان يتأخر ~4.94ms بلا lookbehind في
# وحدة الرندر فأُصلح فيها)؛ مواضعها في المصدر بحل
# s+offset(s)=R. قبل التعويض أخطاؤها المتوقعة حسابيًا
# 0/-2.994/-4.004ms. تسامحات معلنة قبل التشغيل: نبضة ضمن
# 1.5ms (تسامح الرندر الخطي القائم نفسه)، حاوية/صوت ffprobe
# ضمن 25ms من 9.000/9.003، فيديو ضمن فريم 40ms.
PW_REFS = (1.0, 4.5, 8.0)
PW_SRC = (1.0, (4.5 + 0.006) / 1.002, (8.0 - 0.012) / 0.999)
check("قطعية رندر: تسامحات معلنة قبل التشغيل",
      (R_DUR_TOL_S, R_VIDEO_TOL_S, R_ONSET_TOL_MS) == (0.025, 0.04, 1.5))
with tempfile.TemporaryDirectory(prefix="drift-pw-render-") as tmp:
    sr = 48000
    samples = [0.0] * int(9.0 * sr)
    for onset in PW_SRC:
        for i in range(int(0.08 * sr)):
            t = i / sr
            env = min(1.0, t / 0.001) * min(1.0, (0.08 - t) / 0.005)
            samples[int(onset * sr) + i] += (
                0.8 * math.sin(2 * math.pi * (500 * t + 4000 * t * t))
                * env)
    wav_path = os.path.join(tmp, "cam2.wav")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(struct.pack(
            f"<{len(samples)}h",
            *[int(max(-1.0, min(1.0, v)) * 32767) for v in samples]))
    src_path = os.path.join(tmp, "cam2.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "color=c=0x202830:s=128x72:r=25:d=9", "-i", wav_path,
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
         "-preset", "ultrafast", "-crf", "28", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-t", "9", src_path],
        check=True, capture_output=True)
    pw_rproj = {
        "schema": "story-nox-unified/2", "name": "مولّد-drift-قطعي-رندر",
        "timeline": {"width": 128, "height": 72, "fps": 25, "tracks": [
            {"id": "ثانية", "kind": "video", "z_order": 10,
             "muted": False, "hidden": False,
             "clips": [rclip("كاميرا-2", src_path, 9.0)]}]},
        "style": "horror_cold", "captions": {}, "audio": {},
        "export": {"targets": ["draft"]}, "notes": [], "broll": [],
        "house_spec": {}, "edit_requests": [], "approvals": {},
        "provenance": {"converted_from": "generated-drift-piecewise"}}
    pw_rplan = drift05.nonlinear_compensation_plan(
        [3.0, 6.0], [0.0, 0.006], 9.0, start_slope=0.0,
        end_slope=-0.001)
    pw_rbefore = canon(pw_rproj)
    pw_rapplied = drift05.apply_plan_to_project(
        pw_rproj,
        drift05.bind_plan_to_project(pw_rplan, pw_rproj, "كاميرا-2",
                                     opt_in=True),
        reviewer="مراجع اختباري صريح", opt_in=True,
        approved_at="2026-12-21T04:35:38+03:00")
    pw_curves = render_mod.graph_curves_from_project(
        pw_rapplied["project"])["كاميرا-2"]
    check("قطعية رندر: خطة applied=False والأصل بلا لمس ومدة 9->9.003",
          pw_rplan["applied"] is False and canon(pw_rproj) == pw_rbefore
          and pw_rapplied["applied"] is True
          and pw_rapplied["audit"]["duration_after_s"] == 9.003)
    pw_reps, pw_onsets = {}, {}
    for name, kw in (
            ("قبل", dict(curves={}, duration=9.0)),
            ("بعد", dict(curves=pw_curves, duration=9.003))):
        out = os.path.join(tmp, name + ".mp4")
        pw_reps[name] = render_mod.render_clip_graph(
            src_path, out, width=128, height=72, fps=25,
            preset="ultrafast", crf=28, **kw)
        pw_onsets[name] = tuple(
            _onset(out, ref - 0.5, ref + 0.5, tmp) for ref in PW_REFS)
    pw_err = {n: [(o - ref) * 1000
                  for o, ref in zip(pw_onsets[n], PW_REFS)]
              for n in pw_onsets}
    print("قياس رندر drift قطعي حرفيًا: "
          + "؛ ".join(
              f"{n} مدة={pw_reps[n]['output']['duration']} "
              f"صوت={pw_reps[n]['output']['audio_duration']} "
              f"فيديو={pw_reps[n]['output']['video_duration']} "
              f"مقاطع={pw_reps[n]['audio']['chunks']} "
              f"انحراف-داخلي={pw_reps[n]['audio']['max_sync_deviation_ms']}ms "
              "أخطاء-نبضات=" + "/".join(f"{e:.3f}" for e in pw_err[n])
              + "ms" for n in pw_reps))
    check("قطعية رندر: ffprobe قبل 9.000 وبعد 9.003 ضمن التسامح",
          abs(pw_reps["قبل"]["output"]["duration"] - 9.0) <= R_DUR_TOL_S
          and abs(pw_reps["بعد"]["output"]["duration"] - 9.003)
          <= R_DUR_TOL_S
          and abs(pw_reps["بعد"]["output"]["audio_duration"] - 9.003)
          <= R_DUR_TOL_S
          and abs(pw_reps["بعد"]["output"]["video_duration"] - 9.003)
          <= R_VIDEO_TOL_S,
          str({n: pw_reps[n]["output"] for n in pw_reps}))
    check("قطعية رندر: قبل أخطاء نبضات تطابق المتوقع 0/-2.994/-4.004ms",
          all(abs(e - exp) <= R_ONSET_TOL_MS for e, exp in zip(
              pw_err["قبل"],
              [(s - ref) * 1000 for s, ref in zip(PW_SRC, PW_REFS)])),
          str(pw_err["قبل"]))
    check("قطعية رندر: بعد كل نبضة ضمن 1.5ms وأحسن من قبل في المنحرفتين",
          all(abs(e) <= R_ONSET_TOL_MS for e in pw_err["بعد"])
          and abs(pw_err["بعد"][1]) < abs(pw_err["قبل"][1])
          and abs(pw_err["بعد"][2]) < abs(pw_err["قبل"][2]),
          str(pw_err))

print(f"\nربط-drift-مشروع-05: {passed} ناجح، {failed} فاشل")
sys.exit(0 if failed == 0 else 1)
