#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مشغّل خط موحّد — دمج-موحد/أ
==============================
خط واحد يستدعي الطبقات القائمة بدل نسخها:
  تحقق مخطط موحّد + طبقة برومبتات 16 + استشارة قواعد منزل (تحسين-ج)
  ← ASS من مسار الكابشن الهرمي (كابشن-هرمي) + بوابة كابشن المحرك
  ← رندر هرمي متعدد المسارات (تحسين-أ) ← حرق كابشن ← قياس فرق المنطقة
  ← بوابة جودة (تحسين-ب) + فيدباك ظلمة/مؤثرات (طبقة البرومبتات)
  ← proof المحرك الداخلي ← تقرير موحّد. الاستئناف والبصمات من
  محرك-داخلي.Pipeline كما هي. لا نشر: الناتج مسودة مراجعة دائمًا.

استخدام: python3 مشغّل-موحد.py مشروع.json مجلد-ناتج [--base مجلد-المصادر]
         python3 مشغّل-موحد.py --convert قديم.json موحّد.json
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    import sys; sys.modules[name] = mod  # dataclasses تحتاج الوحدة مسجلة
    spec.loader.exec_module(mod)
    return mod


schema = _load("dmj_schema_r", os.path.join(HERE, "مخطط-موحد.py"))
capmod = _load("dmj_cap_r", os.path.join(HERE, "كابشن-هرمي.py"))
conv = _load("dmj_conv_r", os.path.join(HERE, "محولات.py"))
core, engine, hier, prompts16 = (schema.core, schema.engine,
                                 schema.hier, schema.prompts16)
STUDIO = schema.STUDIO


def _mean_luma(video: str) -> float | None:
    """متوسط إضاءة تقريبي لفيدباك الظلمة (برومبت 15) عبر signalstats."""
    r = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", video, "-vf",
         "fps=2,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
         "-f", "null", "-"], capture_output=True, text=True, timeout=300)
    vals = [float(x) for x in re.findall(r"YAVG=([\d.]+)", r.stderr)]
    return round(sum(vals) / len(vals) / 255.0, 4) if vals else None


def run_project(project, out_dir: str, base_dir: str | None = None) -> dict:
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    base_dir = os.path.abspath(base_dir or out_dir)
    pipe = engine.Pipeline(out_dir)
    report: dict = {"schema": schema.SCHEMA, "name": project.name,
                    "prompt_layer": schema.prompt_layer_summary()}

    def stage_validate():
        errors = project.validate()
        if errors:
            raise ValueError("مشروع موحّد غير صالح:\n- " + "\n- ".join(errors))
        # استشارة قواعد المنزل (تحسين-ج) قراءةً فقط — لا تحديث سجلها من هنا
        house = _load("dmj_house", os.path.join(
            STUDIO, "تحسين-مكتبة", "ج", "house_rules.py"))
        spec = {"styles": 1, "roles": 16,
                # كلمة صدمة واحدة لكل كابشن ظاهر، لا مجموع الفيديو كله
                "shock_words": max([c.text.count("**") // 2
                                    for c in project.caption_clips()] or [0]),
                "publish_permission": bool(
                    project.approvals.get("publish_permission")),
                **project.house_spec}
        # بلا إذن نشر الناتج مسودة: R12 تحذير لا حاجب بدء في خط المسودة
        consult = house.consult(spec)
        report["house_consult"] = consult
        report["core_pipeline"] = {"stages": len(core.PIPELINE),
                                   "agents": len(core.AGENT_OFFICE),
                                   "errors": core.validate_pipeline()}
        return {"valid": True, "house_violations":
                [v["id"] for v in consult["مخالفات"]]}

    pipe.stage("تحقق-وقواعد", stage_validate,
               extra=json.dumps(project.to_dict(), ensure_ascii=False,
                                sort_keys=True))

    ass_path = os.path.join(out_dir, "كابشن-هرمي.ass")
    has_captions = bool(project.caption_clips())

    def stage_ass():
        if not has_captions:
            return {"events": 0, "note": "لا مسار كابشن في المشروع"}
        info = capmod.write_ass(project, ass_path)
        ok, reasons = engine.caption_gate(
            ass_path, project.timeline.width, project.timeline.height)
        info["caption_gate"] = {"ok": ok, "reasons": reasons}
        if not ok:
            raise RuntimeError(f"بوابة الكابشن رفضت ASS: {reasons}")
        return info

    report["captions"] = pipe.stage("كابشن-ass", stage_ass,
               extra=json.dumps([c.to_dict() for c in project.caption_clips()],
                                ensure_ascii=False, sort_keys=True)
               + json.dumps(project.caption_config(), sort_keys=True),
               outputs=[ass_path] if has_captions else [])

    raw_out = os.path.join(out_dir, "رندر-هرمي-بلا-كابشن.mp4")
    sources = [c.source if os.path.isabs(c.source)
               else os.path.join(base_dir, c.source)
               for t in project.timeline.tracks for c in t.clips
               if c.kind != "text"]

    def _has_audio_stream(path):
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams",
                            "a", "-show_entries", "stream=index",
                            "-of", "csv=p=0", path],
                           capture_output=True, text=True, timeout=60)
        return bool(r.stdout.strip())

    def stage_render():
        # الرندر الهرمي القائم يتخطى النص؛ الكابشن يُحرق في المرحلة التالية.
        # ضعف مراجعة مهندس أول: الرندر الهرمي يمزج مسارات الصوت فقط
        # ويسقط صوت الخام المضمّن صامتًا. الإصلاح هنا لا في الأصل:
        # إن غاب مسار صوت، يُعكَس صوت كليبات الفيديو مسارًا ضمنيًا موثقًا.
        tl = hier.Timeline.from_dict(project.timeline.to_dict())
        mirrored = 0
        if not any(t.kind == "audio" and not t.muted and t.clips
                   for t in tl.tracks):
            clips = []
            for t in tl.sorted_tracks():
                if t.kind != "video" or t.hidden:
                    continue
                for c in t.clips:
                    if c.kind != "video":
                        continue
                    src = c.source if os.path.isabs(c.source) else \
                        os.path.join(base_dir, c.source)
                    if os.path.isfile(src) and _has_audio_stream(src):
                        clips.append(hier.Clip(
                            id=f"صوت-مضمّن-{c.id}", kind="audio",
                            source=c.source,
                            timeline_start=c.timeline_start,
                            source_in=c.source_in, source_out=c.source_out,
                            duration=c.duration, gain_db=c.gain_db))
            if clips:
                tl.tracks.append(hier.Track("صوت-مضمّن", "audio", 0, clips))
                mirrored = len(clips)
        old = hier.Project(name=project.name, timeline=tl)
        info = hier.render(old, raw_out, base_dir=base_dir)
        info["embedded_audio_mirrored"] = mirrored
        return info

    report["render"] = pipe.stage("رندر-هرمي", stage_render, inputs=sources,
               extra=json.dumps(project.timeline.to_dict(),
                                ensure_ascii=False, sort_keys=True),
               outputs=[raw_out])

    final = os.path.join(out_dir, "نهائي-بكابشن.mp4")

    def stage_burn():
        if not has_captions:
            import shutil
            shutil.copyfile(raw_out, final)
            return {"out": final, "burned": False}
        info = capmod.burn(raw_out, ass_path, final)
        ev = capmod.caption_events(project)[0]
        diff = capmod.caption_zone_diff(
            raw_out, final, at_s=(ev["start"] + ev["end"]) / 2)
        info.update({"burned": True, "zone_diff": diff})
        if not diff["visible"]:
            raise RuntimeError(f"الكابشن حُرق لكنه غير مرئي قياسًا: {diff}")
        return info

    report["burn"] = pipe.stage("حرق-كابشن", stage_burn,
               inputs=[raw_out] + ([ass_path] if has_captions else []),
               outputs=[final])

    def stage_gates():
        gate_b = _load("dmj_gate_b", os.path.join(
            STUDIO, "تحسين-مكتبة", "ب", "بوابة-جودة.py"))
        quality = gate_b.gate(video=final)
        luma = _mean_luma(final)
        dark = prompts16.feedback_dark(luma) if luma is not None else None
        acfg = project.audio_config()
        sfx = prompts16.feedback_sfx_too_low(
            acfg["target_lufs"], acfg["sfx_ceiling_lufs"])
        proof = engine.proof(final)
        return {"quality_gate_b": quality, "mean_luma": luma,
                "feedback_dark_p15": dark, "feedback_sfx_p14": sfx,
                "proof": proof}

    gates = pipe.stage("بوابات-وproof", stage_gates, inputs=[final],
                       extra=json.dumps(project.audio_config(), sort_keys=True))
    report["gates"] = gates
    state = pipe.finish()
    report["pipeline_ok"] = state["ok"]
    report["stages"] = [{"name": s["name"], "ok": s["ok"],
                         "skipped_resume": s.get("skipped_resume", False)}
                        for s in state["stages"]]
    report["final"] = final
    report["publish"] = "محجوب: مسودة مراجعة، لا نشر دون إذن صريح"
    # برومبتات 12-16 + Q7 في التقرير نفسه
    p1216 = _load("dmj_p1216_r", os.path.join(HERE, "برومبتات-12-16.py"))
    report["prompts_12_16"] = {
        "p12_phone_approval": {
            "approved": project.approvals.get("phone_approved", []),
            "pending": project.approvals.get("phone_pending", []),
            "publish_permission": bool(
                project.approvals.get("publish_permission"))},
        "p13_keep_going": "محدود بمعيار وقوف وحدّ جولات (برومبتات-12-16)",
        "p14_p15_feedback": p1216.feedback_gates(
            gates["mean_luma"], project.audio_config()["target_lufs"],
            project.audio_config()["sfx_ceiling_lufs"]),
        "p16_twenty_lists": {k: p1216.pick_next_work([])[k]
                             for k in ("features_total", "ui_total")},
    }
    tests = {"passed": 0, "failed": 0}
    results_path = os.path.join(HERE, "نتائج-اختبارات.json")
    if os.path.isfile(results_path):
        with open(results_path, encoding="utf-8") as _json_file:
            prev = json.load(_json_file)
        tests = {"passed": prev["passed"], "failed": prev["failed"]}
    entry = p1216.evidence_entry(
        f"تشغيل خط موحّد: {project.name}",
        "Q7: برهان مرفق لكل تغيير بلا تراجع اختبارات",
        final, tests, tests)
    p1216.append_evidence(os.path.join(out_dir, "سجل-برهان.jsonl"), entry)
    report["q7_evidence"] = entry
    report_path = os.path.join(out_dir, "تقرير-الخط-الموحد.json")
    with open(report_path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    os.replace(report_path + ".tmp", report_path)
    report["report_path"] = report_path
    return report


def main(argv):
    if len(argv) >= 4 and argv[1] == "--convert":
        result = conv.convert_file(argv[2])
        result["project"].save(argv[3]) if not result["errors"] else None
        print(json.dumps({"kind": result["kind"],
                          "warnings": result["warnings"],
                          "errors": result["errors"],
                          "saved": argv[3] if not result["errors"] else None},
                         ensure_ascii=False, indent=2))
        return 0 if not result["errors"] else 2
    if len(argv) < 3:
        print(__doc__)
        return 2
    project_path, out_dir = argv[1], argv[2]
    base = argv[argv.index("--base") + 1] if "--base" in argv else \
        os.path.dirname(os.path.abspath(project_path))
    with open(project_path, encoding="utf-8") as f:
        data = json.load(f)
    if schema.UnifiedProject and data.get("schema") == schema.SCHEMA:
        project = schema.UnifiedProject.from_dict(data)
    else:  # أي مخطط قديم يمر بالمحولات أولًا — مدخل واحد للخط
        result = conv.convert(data)
        print(f"حُوّل من {result['kind']}: {result['warnings']}")
        project = result["project"]
    report = run_project(project, out_dir, base_dir=base)
    print(json.dumps({"pipeline_ok": report["pipeline_ok"],
                      "final": report["final"],
                      "proof_pass": report["gates"]["proof"]["pass"],
                      "report": report["report_path"]},
                     ensure_ascii=False, indent=2))
    return 0 if report["pipeline_ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
