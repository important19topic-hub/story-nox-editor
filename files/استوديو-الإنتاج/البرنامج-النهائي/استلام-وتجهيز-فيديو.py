#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""استلام خام Story Nox وتجهيز مساري الفيديو الطويل والشورت.

مسار استلام واحد: فحص قبول صريح (صيغة/مدة/صوت/أبعاد/fps) وبصمة
SHA-256 ونسخة أصل للقراءة فقط لا تُمس، ثم هيكل مجلدات ثابت وخطة
خطوات ببوابات اعتماد بشرية. لا نشر آلي، لا حذف آلي لقص مقترح،
لا B-roll بلا اعتماد، ولا ادعاء أن عينة مركبة خام حقيقي.

فحص الوسائط نهاية-لنهاية عبر طبقة الموصلات 03 (ffprobe-local،
مجاني محلي، بمهلة صريحة وفشل منظم وpaid_blocked للمدفوع) لا
باستدعاء ffprobe مباشرة، واقتراحات B-roll من مكتبة الملحقات
الموثقة الترخيص عبر library-search-local بحالة pending_approval
فقط: بلا استيراد وبلا إدراج في التايملاين وبلا شبكة.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

SCHEMA = "story-nox-intake/1"
ALLOWED_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
MIN_DURATION_S = 2.0
MIN_SHORT_SIDE = 360
MIN_FPS, MAX_FPS = 12.0, 60.0
BANNED_SHORT_TITLE = ("رعب سعودي", "سعودية")
PART_NUMBER_RE = re.compile(r"(الجزء|جزء|part)\s*\d+", re.IGNORECASE)

LONG_STEPS = [
    ("intake", "استلام وفحص قبول وبصمة ونسخة أصل للقراءة فقط", "agent", None, "manifest.json"),
    ("transcribe", "تفريغ كلام عربي بكلمات موقوتة ومراجعة أخطاء اللهجة", "agent", None, "تفريغ.json"),
    ("cut_proposal", "اقتراح قص السكتات والمحاولات المعادة والحشو", "agent", "اعتماد المستخدم قبل أي حذف", "اقتراح-قص.json"),
    ("clean_cut", "نسخة نظيفة متصلة بآخر محاولة صحيحة، بلا انتقالات", "agent", None, "نسخة-نظيفة.mp4"),
    ("hook", "خطاف من قلب القصة ≤7 كلمات، وميض واهتزاز وضربة، بلا حرق نهاية", "agent", "اعتماد المستخدم", "خطاف.mp4"),
    ("intro", "مقدمة موشن بعد الخطاف، ومقطع صلِّ على النبي صامت تمامًا", "agent", None, "مقدمة.mp4"),
    ("captions", "كابشن عربي بفونت أصيل، أحمر لكلمة صدمة فقط، خارج منطقة الوجه", "agent", None, "كابشن.ass"),
    ("sound", "تنظيف صوت ومؤثرات حقيقية عند الحاجة فقط، بلا موسيقى/هواء مستمر", "agent", None, "مكس.wav"),
    ("graphics", "جرافيك/موشن بستايل واحد وB-roll مقترح فقط", "agent", "اعتماد B-roll صريح", "جرافيك/"),
    ("color_frame", "تلوين وAuto Frame وZoom عند الكلمة المهمة فقط", "agent", None, "تلوين.json"),
    ("quality_gates", "بوابات Q1-Q7 وproof وباندينج وLUFS وذروة", "agent", "حجب الاعتماد عند فشل", "تقارير-جودة/"),
    ("human_review", "مشاهدة وسماع بشري وفحص هاتف", "user", "اعتماد نهائي من المستخدم", "قائمة-مراجعة.md"),
    ("youtube_outputs", "فيديو يوتيوب + صورة مصغرة + وصف وفصول، بلا نشر آلي", "agent", "النشر بيد المستخدم", "03-مخرجات/يوتيوب/"),
]

SHORT_STEPS = [
    ("intake", "استلام وفحص قبول وبصمة ونسخة أصل للقراءة فقط", "agent", None, "manifest.json"),
    ("moment", "اختيار لحظة/جزء من قلب الحدث، أول مفاجأة خلال ~15 ثانية", "agent", "اعتماد المستخدم للاختيار", "اختيار-لحظة.json"),
    ("vertical", "عمودي 9:16 ومنطقة آمنة للنص بعيدًا عن الحواف والوجه", "agent", None, "عمودي.mp4"),
    ("captions", "كابشن عربي واضح، تصعيد توتر كل 20-30 ثانية عند خدمة القصة", "agent", None, "كابشن.ass"),
    ("sound", "صوت النسخة المعدلة ومؤثرات عند الحاجة، ضربة في وقفة الراوي", "agent", None, "مكس.wav"),
    ("cover_title", "غلاف كلمتين بلا تكرار سابق، عنوان بلا رقم جزء وبلا رعب سعودي/سعودية", "agent", "اعتماد المستخدم", "غلاف.png"),
    ("quality_gates", "بوابات Q وproof وفحص منطقة آمنة وLUFS", "agent", "حجب الاعتماد عند فشل", "تقارير-جودة/"),
    ("human_review", "مشاهدة على الهاتف عموديًا وسماع بشري", "user", "اعتماد نهائي من المستخدم", "قائمة-مراجعة.md"),
    ("short_outputs", "مخرجات تيك توك/Shorts: فيديو وغلاف وكابشن وهاشتاقات، بلا نشر آلي", "agent", "النشر بيد المستخدم/الشريك", "03-مخرجات/شورت/"),
]

PIPELINES = {"long": LONG_STEPS, "short": SHORT_STEPS}
DIRS = ["01-خام-أصلي", "02-عمل", "03-مخرجات", "04-تقارير"]


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


_CONNECTORS_MOD = None
PROBE_TIMEOUT_S = 120.0
BROLL_CATEGORY = "03-الصور-وB-roll"


def _connectors_mod():
    """تحميل طبقة الموصلات 03 من نفس المجلد مرة واحدة."""
    global _CONNECTORS_MOD
    if _CONNECTORS_MOD is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "طبقة-موصلات-03.py")
        spec = importlib.util.spec_from_file_location(
            "story_nox_connectors03_intake", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod   # dataclass في الطبقة يحتاجه
        spec.loader.exec_module(mod)
        _CONNECTORS_MOD = mod
    return _CONNECTORS_MOD


def probe_via_connector(path, timeout_s=PROBE_TIMEOUT_S, registry=None):
    """فحص وسائط عبر ffprobe-local في طبقة 03: إيصال منظم دائمًا
    {ok, connector, cost, timeout_s, result|error}، بلا استثناء
    وبلا تنفيذ أي موصل مدفوع (paid_blocked من الطبقة نفسها)."""
    reg = registry or _connectors_mod().default_registry()
    res = reg.invoke("ffprobe-local",
                     {"path": path, "timeout_s": float(timeout_s)})
    receipt = {"ok": bool(res.get("ok")), "connector": "ffprobe-local",
               "cost": "free_local", "timeout_s": float(timeout_s)}
    if res.get("ok"):
        receipt["result"] = res["result"]
    else:
        receipt["error"] = res.get("error") or {
            "code": "connector_failed", "message": "فشل موصل غير مسمى"}
    return receipt


def probe_media(path, timeout_s=PROBE_TIMEOUT_S, registry=None):
    """توافق خلفي: نتيجة الفحص أو ValueError يحمل رمز الفشل المنظم."""
    receipt = probe_via_connector(path, timeout_s, registry)
    if not receipt["ok"]:
        err = receipt["error"]
        raise ValueError(f"{err['code']}: {err['message']}")
    return receipt["result"]


def broll_proposals(registry=None, limit=5):
    """اقتراحات B-roll موثقة الترخيص من المكتبة المحلية عبر
    library-search-local: اقتراح فقط بحالة pending_approval، بلا
    استيراد وبلا إدراج تايملاين؛ فشل البحث منظم ولا يرفض الاستلام."""
    reg = registry or _connectors_mod().default_registry()
    res = reg.invoke("library-search-local",
                     {"category": BROLL_CATEGORY,
                      "documented_only": True, "limit": int(limit)})
    base = {"connector": "library-search-local", "cost": "free_local",
            "status": "pending_approval", "timeline_inserted": False,
            "imported": False}
    if not res.get("ok"):
        return {**base, "ok": False, "total_matched": 0, "proposals": [],
                "error": res.get("error")}
    assets = [a for a in res["result"]["assets"] if a.get("importable")]
    return {**base, "ok": True,
            "total_matched": res["result"]["total_matched"],
            "proposals": [{"asset": a["asset"], "license": a["license"],
                           "source": a["source"],
                           "importable": True} for a in assets]}


def _fps(stream):
    try:
        return float(stream.get("fps") or 0.0)
    except (TypeError, ValueError):
        return 0.0


def validate_raw(path, kind="long", title="", registry=None,
                 timeout_s=PROBE_TIMEOUT_S):
    """يرجع (ok, reasons, info). رفض صريح بأسباب مسماة، بلا تخمين.
    الفحص والبصمة من إيصال ffprobe-local عبر طبقة الموصلات 03."""
    reasons, info = [], {}
    if kind not in PIPELINES:
        reasons.append(f"نوع غير معروف: {kind!r} (long|short)")
    if not os.path.isfile(path):
        return False, [f"الملف غير موجود: {path}"], info
    ext = os.path.splitext(path)[1].lower()
    if ext not in ALLOWED_EXT:
        reasons.append(f"صيغة غير مقبولة {ext or '(بلا امتداد)'}؛ المقبول: {sorted(ALLOWED_EXT)}")
    if os.path.getsize(path) == 0:
        reasons.append("الملف فارغ (0 بايت)")
    if kind == "short" and title:
        for banned in BANNED_SHORT_TITLE:
            if banned in title:
                reasons.append(f"عنوان الشورت ممنوع فيه: {banned}")
        if PART_NUMBER_RE.search(title):
            reasons.append("عنوان الشورت ممنوع فيه رقم الجزء")
    if reasons:
        return False, reasons, info
    receipt = probe_via_connector(path, timeout_s, registry)
    if not receipt["ok"]:
        err = receipt["error"]
        info["connector"] = {"name": receipt["connector"], "ok": False,
                             "cost": receipt["cost"],
                             "timeout_s": receipt["timeout_s"],
                             "error": err}
        return False, [f"تعذر فحص الوسائط عبر ffprobe-local "
                       f"[{err['code']}]: {err['message']}"], info
    probe = receipt["result"]
    streams = probe.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(probe.get("duration_s") or 0)
    info = {"duration_s": round(duration, 3),
            "size_bytes": int(probe["size_bytes"]),
            "sha256": probe["sha256"],
            "format_name": probe.get("format_name"),
            "connector": {"name": receipt["connector"], "ok": True,
                          "cost": receipt["cost"],
                          "timeout_s": probe["timeout_s"],
                          "sha256": probe["sha256"]}}
    if video is None:
        reasons.append("لا مسار فيديو")
    else:
        w, h = int(video.get("width") or 0), int(video.get("height") or 0)
        fps = _fps(video)
        info.update({"width": w, "height": h, "fps": round(fps, 3),
                     "video_codec": video.get("codec_name"),
                     "orientation": "vertical" if h > w else "horizontal"})
        if min(w, h) < MIN_SHORT_SIDE:
            reasons.append(f"أبعاد صغيرة {w}x{h}؛ الحد الأدنى للضلع القصير {MIN_SHORT_SIDE}")
        if not (MIN_FPS <= fps <= MAX_FPS):
            reasons.append(f"fps خارج النطاق {fps:.2f}؛ المقبول {MIN_FPS}-{MAX_FPS}")
    if audio is None:
        reasons.append("لا مسار صوت؛ خام الراوي لازم يكون بصوت")
    else:
        info["audio_codec"] = audio.get("codec_name")
    if duration < MIN_DURATION_S:
        reasons.append(f"مدة قصيرة جدًا {duration:.2f}ث؛ الحد الأدنى {MIN_DURATION_S}ث")
    return not reasons, reasons, info


def slugify(title):
    slug = re.sub(r"[^\w\u0600-\u06FF]+", "-", (title or "قصة").strip(), flags=re.UNICODE)
    return slug.strip("-")[:60] or "قصة"


def pipeline_plan(kind):
    return [{"order": i + 1, "id": s[0], "step": s[1], "owner": s[2],
             "approval_gate": s[3], "output": s[4], "status": "pending"}
            for i, s in enumerate(PIPELINES[kind])]


def intake(src, kind, title="", root=None, dry_run=False, registry=None,
           timeout_s=PROBE_TIMEOUT_S):
    ok, reasons, info = validate_raw(src, kind, title, registry=registry,
                                     timeout_s=timeout_s)
    if not ok:
        return {"ok": False, "rejected": True, "reasons": reasons,
                "source": os.path.abspath(src), "kind": kind}
    now = datetime.now(ZoneInfo("Asia/Riyadh"))
    root = root or os.path.join(
        os.path.expanduser("~"), "workspace/goals/story-nox-2/files/استلام-فيديو")
    folder = os.path.join(root, f"{now:%Y-%m-%d}-{slugify(title)}-{kind}")
    if os.path.exists(folder) and not dry_run:
        return {"ok": False, "rejected": True,
                "reasons": [f"مجلد الاستلام موجود أصلًا، لا يُستبدل: {folder}"]}
    for d in DIRS:
        os.makedirs(os.path.join(folder, d), exist_ok=True)
    ext = os.path.splitext(src)[1].lower()
    original_copy = os.path.join(folder, "01-خام-أصلي", f"خام{ext}")
    if not os.path.exists(original_copy):
        shutil.copy2(src, original_copy)
        os.chmod(original_copy, 0o444)
    manifest = {
        "schema": SCHEMA, "kind": kind, "title": title,
        "received_at_riyadh": now.isoformat(),
        "source_name": os.path.basename(src),
        "original_copy": os.path.relpath(original_copy, folder),
        "original_readonly": True, "original_must_not_be_modified": True,
        "media": info, "dry_run": bool(dry_run),
        "original_sha256_verified": _sha256(original_copy) == info["sha256"],
        "connectors": {
            "probe": info.get("connector"),
            "broll_proposals": broll_proposals(registry=registry),
        },
        "real_raw_verified": False,
        "note": "لا اعتماد نشر ولا حذف آلي ولا B-roll بلا اعتماد صريح",
        "pipeline": pipeline_plan(kind),
    }
    manifest["pipeline"][0]["status"] = "done"
    with open(os.path.join(folder, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    with open(os.path.join(folder, "04-تقارير", "خطة-المسار.json"), "w",
              encoding="utf-8") as f:
        json.dump({"kind": kind, "steps": manifest["pipeline"]}, f,
                  ensure_ascii=False, indent=1)
    return {"ok": True, "folder": folder, "manifest": manifest}


def dry_run(src, out_root):
    """Dry-run للمسارين على عينة قائمة: استلام فعلي + خطة + فريم إثبات.
    لا يدّعي خامًا حقيقيًا ولا ينفذ قصًا أو نشرًا."""
    results = {}
    for kind in ("long", "short"):
        r = intake(src, kind, title="عينة-تجريبية", root=out_root, dry_run=True)
        if not r["ok"]:
            results[kind] = r
            continue
        frame = os.path.join(r["folder"], "04-تقارير", "فريم-إثبات.jpg")
        original = os.path.join(r["folder"], r["manifest"]["original_copy"])
        ff = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.5",
                             "-i", original, "-frames:v", "1", frame],
                            capture_output=True, text=True, timeout=120)
        results[kind] = {
            "ok": ff.returncode == 0 and os.path.isfile(frame),
            "folder": r["folder"], "steps": len(r["manifest"]["pipeline"]),
            "approval_gates": [s["id"] for s in r["manifest"]["pipeline"]
                               if s["approval_gate"]],
            "frame_proof": frame if os.path.isfile(frame) else None,
            "media": r["manifest"]["media"], "dry_run": True,
            "real_raw_verified": False}
    return {"ok": all(v.get("ok") for v in results.values()),
            "dry_run": True, "real_raw_verified": False, "paths": results}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="استلام", description="استلام خام Story Nox")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("intake", aliases=["استلام"])
    p.add_argument("file"); p.add_argument("--kind", choices=["long", "short"], required=True)
    p.add_argument("--title", default=""); p.add_argument("--root", default=None)
    p = sub.add_parser("dry-run", aliases=["تجربة"])
    p.add_argument("file"); p.add_argument("--out", required=True)
    p = sub.add_parser("plan", aliases=["خطة"])
    p.add_argument("--kind", choices=["long", "short"], required=True)
    args = ap.parse_args(argv)
    cmd = {"استلام": "intake", "تجربة": "dry-run", "خطة": "plan"}.get(args.cmd, args.cmd)
    if cmd == "intake":
        result = intake(args.file, args.kind, args.title, args.root)
    elif cmd == "dry-run":
        result = dry_run(args.file, args.out)
    else:
        result = {"kind": args.kind, "steps": pipeline_plan(args.kind)}
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if result.get("ok", True) else 2


if __name__ == "__main__":
    sys.exit(main())
