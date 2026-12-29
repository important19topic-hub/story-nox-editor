#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة جودة واحدة — Prompt08 Feedback Loop
==========================================
القديم: proof.py يقيس LUFS ويكشف تجميدًا في الفيديو المصدّر، لكن لا شيء
يفحص المشروع نفسه: جرافيك بلا أي كي فريم (ثابت تمامًا) يمر حتى يراه إنسان.
هذه البوابة الواحدة تجمع آليًا وتفشل/تحذر بلا تدخل:
 1) LUFS آلي من الملف المصدّر (loudnorm print): هدف -16، تحذير خارج
    [-19,-13]، فشل فوق -9 أو صمت <-50 أو ذروة >-1 dBTP (حدود proof.py نفسها).
 2) جرافيك ثابت صفر كي فريم من JSON المشروع: عنصر جرافيك/عنوان/بطاقة/
    callout بلا keyframes وبلا motion ومدته >3ث = فشل، 1.5–3ث = تحذير،
    وكي فريم واحد فقط (لا حركة بين نقطتين) = تحذير. الكابشن وحده لا يُحسب
    جرافيك (ثباته مقصود)، وmotion معلن يُحسب حركة.
 3) تجميد فعلي في المصدّر (freezedetect) كتحذير مساند لا بديل عن فحص المشروع.
حكم واحد: pass/warn/fail. الخروج: 0 pass أو warn، 1 fail، 2 خطأ استخدام؛
--strict يجعل warn خروجًا 3 لمن يريد بوابة صارمة في خط إنتاج.
الاستخدام: python3 بوابة-جودة.py [--video ناتج.mp4] [--project مشروع.json]
"""
import argparse, json, os, re, subprocess, sys

GRAPHIC_TYPES = {"graphic", "title", "card", "callout", "checklist",
                 "schedule", "figure", "door", "overlay", "lower-third"}
LUFS_TARGET, LUFS_WARN, LUFS_FAIL_ABOVE, LUFS_SILENT = -16.0, (-19.0, -13.0), -9.0, -50.0
PEAK_FAIL, STATIC_FAIL_S, STATIC_WARN_S = -1.0, 3.0, 1.5


def measure_lufs(path):
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "loudnorm=print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return None
    j = json.loads(m.group(0))
    f = lambda v: None if float(v) == float("-inf") else round(float(v), 2)
    return {"LUFS": f(j["input_i"]), "ذروة_dBTP": f(j["input_tp"])}


def freeze_seconds(path):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-vf",
                        "freezedetect=n=-60dB:d=2", "-f", "null", "-"],
                       capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", r.stderr)]
    return round(sum(e - s for s, e in zip(starts, ends)), 2)


def _duration(el):
    if isinstance(el.get("duration"), (int, float)):
        return float(el["duration"])
    if isinstance(el.get("start"), (int, float)) and \
            isinstance(el.get("end"), (int, float)):
        return float(el["end"]) - float(el["start"])
    return None


def _is_graphic(el):
    t = str(el.get("type", "")).lower()
    return (t in GRAPHIC_TYPES or "graphic" in el or "overlay" in el
            or "callout" in el)


def scan_project(doc, path="$"):
    """يمشي JSON كله؛ يعيد قائمة عناصر جرافيك بكي فريماتها ومدتها وحكمها."""
    out = []
    if isinstance(doc, dict):
        if _is_graphic(doc):
            kf = doc.get("keyframes") or doc.get("كي_فريم") or []
            n_kf = len(kf) if isinstance(kf, list) else 0
            motion = str(doc.get("motion", "")).strip().lower()
            # checklist/schedule في studio.py تظهر عناصرها متدرجة زمنيًا
            # رغم غياب motion: قائمة عناصر >=2 حركة ضمنية لا ثبات
            staggered = any(isinstance(doc.get(k), list) and len(doc[k]) >= 2
                            for k in ("items", "rows"))
            animated = (n_kf >= 2 or staggered
                        or motion not in ("", "none", "static", "ثابت"))
            dur = _duration(doc)
            if animated:
                verdict = "متحرك"
            elif dur is not None and dur > STATIC_FAIL_S:
                verdict = "فشل: جرافيك ثابت صفر كي فريم"
            elif dur is None or dur > STATIC_WARN_S or n_kf == 1:
                verdict = "تحذير: جرافيك شبه ثابت"
            else:
                verdict = "قصير مقبول"
            out.append({"موضع": path, "نوع": doc.get("type", "graphic"),
                        "مدة_ثانية": dur, "كي_فريم": n_kf,
                        "motion": motion or None, "حكم": verdict})
        for k, v in doc.items():
            out += scan_project(v, f"{path}.{k}")
    elif isinstance(doc, list):
        for i, v in enumerate(doc):
            out += scan_project(v, f"{path}[{i}]")
    return out


def gate(video=None, project=None):
    fails, warns, detail = [], [], {}
    if video:
        if not os.path.exists(video):
            return {"حكم": "fail", "أسباب_الفشل": [f"فيديو غير موجود: {video}"],
                    "تحذيرات": []}
        loud = measure_lufs(video)
        detail["علو"] = loud
        if not loud or loud["LUFS"] is None or loud["LUFS"] < LUFS_SILENT:
            fails.append("الصوت صامت أو غير قابل للقياس LUFS")
        else:
            if loud["LUFS"] > LUFS_FAIL_ABOVE:
                fails.append(f"علو مفرط {loud['LUFS']} LUFS (الهدف {LUFS_TARGET})")
            elif not (LUFS_WARN[0] <= loud["LUFS"] <= LUFS_WARN[1]):
                warns.append(f"LUFS {loud['LUFS']} خارج {LUFS_WARN} "
                             f"(الهدف {LUFS_TARGET})")
            if loud["ذروة_dBTP"] is not None and loud["ذروة_dBTP"] > PEAK_FAIL:
                fails.append(f"ذروة {loud['ذروة_dBTP']} dBTP فوق {PEAK_FAIL}")
        fr = freeze_seconds(video)
        detail["تجميد_ثانية"] = fr
        if fr > STATIC_FAIL_S:
            warns.append(f"تجميد صورة {fr}ث في المصدّر (قد يكون جرافيك ثابتًا)")
    if project:
        with open(project, encoding="utf-8") as _json_file:
            doc = json.load(_json_file)
        graphics = scan_project(doc)
        detail["جرافيك"] = graphics
        detail["جرافيك_ثابت_صفر_كي_فريم"] = sum(
            1 for g in graphics if g["حكم"].startswith("فشل"))
        for g in graphics:
            msg = (f"{g['موضع']} نوع={g['نوع']} مدة={g['مدة_ثانية']}ث "
                   f"كي فريم={g['كي_فريم']}")
            if g["حكم"].startswith("فشل"):
                fails.append("جرافيك ثابت صفر كي فريم: " + msg)
            elif g["حكم"].startswith("تحذير"):
                warns.append("جرافيك شبه ثابت: " + msg)
    verdict = "fail" if fails else "warn" if warns else "pass"
    return {"حكم": verdict, "أسباب_الفشل": fails, "تحذيرات": warns, **detail}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="بوابة جودة واحدة: LUFS + جرافيك ثابت")
    ap.add_argument("--video"); ap.add_argument("--project")
    ap.add_argument("--strict", action="store_true", help="warn يخرج بـ3")
    a = ap.parse_args()
    if not a.video and not a.project:
        ap.error("يلزم --video أو --project على الأقل")
    rep = gate(a.video, a.project)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    sys.exit(1 if rep["حكم"] == "fail" else
             3 if (a.strict and rep["حكم"] == "warn") else 0)
