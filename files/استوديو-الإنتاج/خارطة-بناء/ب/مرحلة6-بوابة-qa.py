#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرحلة 6 — بوابة QA تصدير آلية: علو صوت + جرافيك ثابت،
حكم فشل/تحذير/ناجح بلا أي مراجعة يدوية، ورمز خروج يصلح لخط إنتاج.
يبني على تحسين-مكتبة/ب/بوابة-جودة.py دون تعديله، ويضيف:
 - لا مدخلات = فشل صريح (لا «ناجح» فارغ يمر في خط الإنتاج).
 - ملف مشروع مفقود/JSON تالف = فشل معلن لا استثناء يوقف الخط بصمت.
 - ملخص عددي واحد + قرار تصدير: يُصدَّر / يُصدَّر بتحذير / يُحظر.
الحدود (من بوابة ب): هدف -16 LUFS، تحذير خارج [-19,-13]، فشل فوق -9
أو صمت <-50 أو ذروة >-1 dBTP؛ جرافيك ثابت صفر كي فريم >3ث فشل،
1.5–3ث أو كي فريم واحد تحذير، والكابشن وحده لا يُحسب جرافيك.
"""
import importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_gate = None
def gate_mod():
    global _gate
    if _gate is None:
        _gate = _load("بوابة_ب", os.path.join(
            STUDIO, "تحسين-مكتبة", "ب", "بوابة-جودة.py"))
    return _gate


def qa_gate(video=None, project=None, strict=False):
    """حكم واحد آلي. strict: التحذير يحظر التصدير كالفشل."""
    if not video and not project:
        return {"حكم": "fail", "قرار_التصدير": "محظور",
                "أسباب_الفشل": ["لا فيديو ولا مشروع: بوابة بلا مدخلات لا تنجح"],
                "تحذيرات": [], "ملخص": {"فشل": 1, "تحذير": 0}}
    if project and not os.path.isfile(project):
        return {"حكم": "fail", "قرار_التصدير": "محظور",
                "أسباب_الفشل": [f"مشروع غير موجود: {project}"],
                "تحذيرات": [], "ملخص": {"فشل": 1, "تحذير": 0}}
    if project:
        try:
            with open(project, encoding="utf-8") as _json_file:
                json.load(_json_file)
        except (ValueError, OSError) as e:
            return {"حكم": "fail", "قرار_التصدير": "محظور",
                    "أسباب_الفشل": [f"مشروع JSON تالف: {e}"],
                    "تحذيرات": [], "ملخص": {"فشل": 1, "تحذير": 0}}
    rep = gate_mod().gate(video=video, project=project)
    fails, warns = rep.get("أسباب_الفشل", []), rep.get("تحذيرات", [])
    rep["ملخص"] = {"فشل": len(fails), "تحذير": len(warns),
                    "جرافيك_ثابت_صفر_كي_فريم":
                        rep.get("جرافيك_ثابت_صفر_كي_فريم", 0),
                    "LUFS": (rep.get("علو") or {}).get("LUFS")}
    rep["قرار_التصدير"] = ("محظور" if rep["حكم"] == "fail"
                            or (strict and rep["حكم"] == "warn")
                            else "يُصدَّر_بتحذير" if rep["حكم"] == "warn"
                            else "يُصدَّر")
    rep["مراجعة_يدوية_مطلوبة"] = False
    return rep


def exit_code(rep, strict=False):
    if rep["حكم"] == "fail":
        return 1
    if strict and rep["حكم"] == "warn":
        return 3
    return 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="مرحلة 6: بوابة QA تصدير")
    ap.add_argument("--video"); ap.add_argument("--project")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    rep = qa_gate(a.video, a.project, strict=a.strict)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    sys.exit(exit_code(rep, a.strict))
