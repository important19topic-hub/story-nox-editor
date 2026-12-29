#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ربط موضع الكابشن المحفوظ house_spec.caption_y_ratio
برندر ASS/التصدير فعليًا: غيابه = MarginV الحالي حرفيًا، وحفظه
(0.35) يزيح ASS الهرمي وكابشن الكلمة (cy + MarginV) والطبقي
(مركز الحلّال) بنفس الإزاحة النسبية للافتراضي 0.82، وتصدير
متسلسل وتراكب مباشر بالموضع المرتفع ينجحان (منطقة قياس تتبعه).
التشغيل: python3 اختبارات-ربط-موضع-كابشن-ass.py"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "final_program_capy", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_capy"] = prog
spec.loader.exec_module(prog)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def margin_v_of_ass(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    fmt = next(l for l in text.splitlines()
               if l.startswith("Format:") and "MarginV" in l
               and "Start" not in l)
    idx = [x.strip() for x in fmt[len("Format:"):].split(",")].index("MarginV")
    style = next(l for l in text.splitlines() if l.startswith("Style:"))
    return int(style[len("Style:"):].split(",")[idx])


def make_project(td, name, house, overlay=False):
    src = os.path.join(td, "709.mp4")
    clips = [{"id": "v1", "kind": "video", "source": src,
              "timeline_start": 0.0, "source_in": 0.0, "source_out": 1.0,
              "duration": 1.0, "text": "", "opacity": 1.0,
              "gain_db": 0.0, "scale": 1.0}]
    if overlay:
        clips.append({"id": "img", "kind": "image",
                      "source": os.path.join(td, "card.png"),
                      "timeline_start": 0.2, "source_in": 0.0,
                      "source_out": None, "duration": 0.6, "text": "",
                      "opacity": 1.0, "gain_db": 0.0, "scale": 1.0})
    data = {"schema": "story-nox-unified/2", "name": name,
            "timeline": {"width": 320, "height": 240, "fps": 25,
                         "tracks": [
                             {"id": "رئيسي", "kind": "video", "z_order": 0,
                              "muted": False, "hidden": False,
                              "clips": clips},
                             {"id": "كابشن", "kind": "caption",
                              "z_order": 20, "muted": False,
                              "hidden": False, "clips": [
                                  {"id": "ك1", "kind": "text",
                                   "source": "", "timeline_start": 0.1,
                                   "source_in": 0.0, "source_out": None,
                                   "duration": 0.8, "text": "لا تفتح",
                                   "opacity": 1.0, "gain_db": 0.0,
                                   "scale": 1.0}]}]},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": {"targets": ["draft"]}, "notes": [], "broll": [],
            "house_spec": house, "edit_requests": [], "approvals": {},
            "provenance": {}}
    path = os.path.join(td, name + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    return path


def main():
    td = tempfile.mkdtemp(prefix="capy-ربط-")
    try:
        src = os.path.join(td, "709.mp4")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             "testsrc2=s=320x240:r=25:d=1", "-f", "lavfi", "-i",
             "sine=frequency=440:sample_rate=48000:duration=1",
             "-vf", "format=yuv420p,setparams=range=limited"
                    ":color_primaries=bt709:color_trc=bt709"
                    ":colorspace=bt709",
             "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
             "-color_primaries", "bt709", "-color_trc", "bt709",
             "-colorspace", "bt709", "-color_range", "tv",
             "-c:a", "aac", "-shortest", src],
            check=True, capture_output=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                        "-i", "color=c=red:s=80x80", "-frames:v", "1",
                        os.path.join(td, "card.png")],
                       check=True, capture_output=True)

        # وحدة: غياب الموضع لا يمس captions، وحفظه إزاحة نسبية ثابتة
        proj, _, _ = prog.load_project(make_project(td, "p-def", {}))
        info = prog.apply_caption_y_to_project(proj)
        check("غياب الموضع: لا حقن margin (سلوك حالي حرفيًا)",
              info["applied"] is False
              and "margin_v_px" not in (proj.captions or {}), str(info))
        proj, _, _ = prog.load_project(
            make_project(td, "p-035", {"caption_y_ratio": 0.35}))
        info = prog.apply_caption_y_to_project(proj)
        expected = round(240 * 0.16) + round(240 * (0.82 - 0.35))
        again = prog.apply_caption_y_to_project(proj)
        check("موضع 0.35: MarginV مزاح بنفس النسبة وتطبيق مرة واحدة",
              info["margin_v_px"] == expected
              and again["margin_v_px"] == expected,
              f"{info} expected={expected}")

        # ASS كلمة: إعادة كتابة MarginV بالإزاحة نفسها
        ass = os.path.join(td, "word.ass")
        with open(ass, "w", encoding="utf-8") as f:
            f.write("[V4+ Styles]\n"
                    "Format: Name, Fontname, Fontsize, Alignment, "
                    "MarginL, MarginR, MarginV\n"
                    "Style: Word,Almarai,46,2,36,36,150\n")
        before = open(ass, encoding="utf-8").read()
        prog.apply_caption_y_to_ass_file(ass, 1280, None)
        check("ASS بلا موضع محفوظ: الملف كما هو حرفيًا",
              open(ass, encoding="utf-8").read() == before)
        prog.apply_caption_y_to_ass_file(ass, 1280, 0.35)
        check("ASS موضع 0.35: MarginV ‏150+602=752",
              margin_v_of_ass(ass) == 150 + round(1280 * 0.47),
              str(margin_v_of_ass(ass)))

        # نهاية-لنهاية متسلسل: افتراضي مقابل محفوظ 0.35
        p_def = make_project(td, "e2e-def", {})
        r_def = prog.run_project_file(p_def, os.path.join(td, "o-def"), td)
        m_def = margin_v_of_ass(os.path.join(td, "o-def", "كابشن-هرمي.ass"))
        p_035 = make_project(td, "e2e-035", {"caption_y_ratio": 0.35})
        r_035 = prog.run_project_file(p_035, os.path.join(td, "o-035"), td)
        m_035 = margin_v_of_ass(os.path.join(td, "o-035", "كابشن-هرمي.ass"))
        check("تصدير متسلسل افتراضي: MarginV الحالي 38",
              r_def["ok"] and m_def == round(240 * 0.16), str(m_def))
        check("تصدير متسلسل موضع 0.35: ASS مزاح ونهائي ناجح",
              r_035["ok"] and m_035 == expected
              and r_035["caption_y"]["caption_y_ratio"] == 0.35,
              f"margin={m_035} expected={expected}")

        # تراكب مباشر بالموضع المرتفع
        p_ov = make_project(td, "e2e-ov", {"caption_y_ratio": 0.35},
                            overlay=True)
        r_ov = prog.run_project_file(p_ov, os.path.join(td, "o-ov"), td)
        m_ov = margin_v_of_ass(os.path.join(td, "o-ov", "كابشن-هرمي.ass"))
        check("تراكب مباشر موضع 0.35: ASS مزاح وحرق مرئي ناجح",
              r_ov["ok"] and m_ov == expected, f"margin={m_ov}")

        # كابشن كلمة: cy وASS يتحركان معًا
        words = [{"word": "لا", "start": 0.1, "end": 0.4, "sent": 0,
                  "source": "file"},
                 {"word": "تفتح", "start": 0.4, "end": 0.8, "sent": 0,
                  "source": "file"}]
        w_def = prog._word_caption_track(
            words, src, os.path.join(td, "w-def"), cache=False)
        w_035 = prog._word_caption_track(
            words, src, os.path.join(td, "w-035"), cache=False,
            caption_y_ratio=0.35)
        check("كابشن كلمة افتراضي: cy الحالي وMarginV ‏150",
              w_def["caption_cy_px"] == round(240 * 1046 / 1280)
              and margin_v_of_ass(w_def["ass"]) == 150,
              str(w_def["caption_cy_px"]))
        check("كابشن كلمة موضع 0.35: cy وMarginV مزاحان معًا",
              w_035["caption_cy_px"] == w_def["caption_cy_px"]
              + round(240 * (0.35 - 0.82))
              and margin_v_of_ass(w_035["ass"])
              == 150 + round(240 * 0.47),
              f"cy={w_035['caption_cy_px']} "
              f"margin={margin_v_of_ass(w_035['ass'])}")

        # طبقي: مركز الحلّال في ASS الجانبي يرتفع بالموضع المحفوظ
        def layered_pos_y(proj_path, out_dir):
            r = prog.run_project_file(proj_path, out_dir, td)
            opts = prog.normalize_export_options(layered_captions=True)
            res = prog._apply_export_options(
                proj_path, out_dir, r["final"], opts)
            ass_path = res["layered_caption"]["sidecars"]["ass"]
            text = open(ass_path, encoding="utf-8").read()
            return int(re.search(r"\\pos\(\d+,(\d+)\)", text).group(1))
        y_def = layered_pos_y(p_def, os.path.join(td, "o-lay-def"))
        y_035 = layered_pos_y(p_035, os.path.join(td, "o-lay-035"))
        check("طبقي موضع 0.35: مركز ASS الجانبي أعلى من الافتراضي",
              y_035 < y_def - 50, f"def={y_def} 035={y_035}")
    finally:
        shutil.rmtree(td, ignore_errors=True)
    print(f"\nربط موضع كابشن ASS: {passed} ناجح، {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
