#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مهمة الإيجنت المحرر «محرر نوكس» (editor-01) على النسخة المطوّرة.

مشروع 0022 (قاعدة نظيفة 33.40ث بلا كابشن محروق) بأربعة كليبات، يُحرَّر
عبر HTTP API التحرير في البرنامج النهائي نفسه (127.0.0.1 فقط):
  1. إعادة ترتيب خطاف بارد: «لكن للأسف ولا واحد منهم رجع» أولًا ثم
     «تسعة طلاب…» — افتتاحية من قلب الحدث بلا حرق نهاية.
  2. قص 0.15ث من صمت مقاس 13.08–13.43ث (silencedetect -45dB) عند
     نهاية كليب «وسط»، وإغلاق الفجوة بإعادة ترتيب ripple.
  3. نقل كليبي الكابشن الصدمة لمواضعهما بعد التحرير + undo/redo إثباتًا.
ثم إعادة توقيت كلمات ASR الحقيقية (72/80 مباشرة، 8 مستوفاة معلّمة)
بتحويل قطعي موثق يطابق القص/الترتيب، وتصدير مقسّم + كابشن كلمة عبر
POST /api/export، ثم proof وQ1-Q7 عبر HTTP. لا نشر/إرسال/مدفوع.
التشغيل: python3 تشغيل-المهمة.py"""
import importlib.util
import json
import os
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
FINAL_DIR = os.path.join(STUDIO, "البرنامج-النهائي")
OUT = os.path.join(HERE, "ناتج")
PROJECT = os.path.join(HERE, "مشروع-0022-محرر-نوكس.json")
WORDS_SRC = os.path.join(STUDIO, "تطوير-كابشن-وتصدير", "كلمات",
                         "كلمات-0022-موقوتة.json")
WORDS_OUT = os.path.join(HERE, "كلمات-بعد-التحرير.json")
SRC_REL = "../../تطوير-كابشن-وتصدير/قاعدة-نظيفة-0022.mp4"

# حدود المقاطع على القاعدة النظيفة (جمل ASR + منتصف الصمت المقاس)
SEG = {"بداية": (0.0, 2.06), "صدمة": (2.06, 4.68),
       "وسط": (4.68, 13.25), "نهاية": (13.25, 33.40)}
TRIM = 0.15                      # من صمت 13.08–13.43، يبقى ~0.20ث نَفَس


def clip(cid, kind, start, dur, source="", text="", source_in=0.0,
         source_out=None):
    return {"id": cid, "kind": kind, "source": source,
            "timeline_start": start, "source_in": source_in,
            "source_out": source_out, "duration": dur, "text": text,
            "opacity": 1.0, "gain_db": 0.0, "scale": 1.0}


def initial_project():
    clips, cursor = [], 0.0
    for cid in ("بداية", "صدمة", "وسط", "نهاية"):
        a, b = SEG[cid]
        clips.append(clip(cid, "video", round(cursor, 3), round(b - a, 3),
                          source=SRC_REL, source_in=a, source_out=b))
        cursor += b - a
    return {
        "schema": "story-nox-unified/2",
        "name": "مهمة-النسخة-المطورة-0022-محرر-نوكس",
        "timeline": {"width": 720, "height": 1280, "fps": 30, "tracks": [
            {"id": "رئيسي", "kind": "video", "z_order": 0, "muted": False,
             "hidden": False, "clips": clips},
            {"id": "كابشن", "kind": "caption", "z_order": 20, "muted": False,
             "hidden": False, "clips": [
                 clip("ك-رجع", "text", 3.32, 1.36, text="ولا واحد **رجع**"),
                 clip("ك-موت", "text", 25.34, 0.84, text="جبل **الموت**"),
             ]},
        ]},
        "style": "horror_cold", "captions": {"font_scale": 1.0},
        "audio": {}, "export": {"targets": ["draft"]},
        "notes": [{"time": 0.0,
                   "text": "مسودة مراجعة فقط — لا نشر دون إذن صريح"}],
        "broll": [], "house_spec": {},
        "edit_requests": [{
            "text": "فحص بشري: هل الخطاف البارد وقص الصمت أبقيا التوتر؟",
            "at_seconds": 0.0, "target": "cut", "status": "open"}],
        "approvals": {},
        "provenance": {"converted_from": "editor-01-upgraded-mission",
                       "source": "قاعدة-نظيفة-0022.mp4 (33.40ث)"},
    }


def remap_time(t):
    """زمن القاعدة الأصلية ← زمن ما بعد الترتيب/القص (قطعي موثق)."""
    if 2.06 <= t < 4.68:
        return t - 2.06                    # صدمة أولًا
    if t < 2.06:
        return t + 2.62                    # بداية بعدها
    if t <= 13.25 - TRIM:
        return t                           # وسط كما هو
    return t - TRIM                        # نهاية بعد قص الصمت


def remap_words():
    with open(WORDS_SRC, encoding="utf-8") as _json_file:
        data = json.load(_json_file)
    words = []
    for w in data["words"]:
        a, b = remap_time(w["start"]), remap_time(w["end"])
        if b <= a:                         # كلمة تعبر حد القص (وتحديدًا)
            b = a + 0.08
        words.append({**w, "start": round(a, 3), "end": round(b, 3),
                      "orig_start": w["start"], "orig_end": w["end"]})
    words.sort(key=lambda w: w["start"])
    assert all(words[i]["start"] < words[i + 1]["start"]
               for i in range(len(words) - 1)), "كلمات غير رتيبة بعد التحويل"
    out = {"meta": {**data["meta"],
                    "تحويل_التحرير": "خطاف بارد: صدمة 2.06-4.68 أولًا ثم "
                    "بداية 0-2.06، وقص صمت 0.15ث عند 13.10-13.25؛ "
                    "التوقيت ASR الأصلي محفوظ في orig_start/orig_end",
                    "مدة_بعد_التحرير": round(33.40 - TRIM, 3)},
           "words": words}
    with open(WORDS_OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return out


def http(base, path, body=None):
    req = urllib.request.Request(
        base + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
        method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=1800) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(PROJECT, "w", encoding="utf-8") as f:
        json.dump(initial_project(), f, ensure_ascii=False, indent=1)
    words = remap_words()

    spec = importlib.util.spec_from_file_location(
        "final_program", os.path.join(FINAL_DIR, "برنامج.py"))
    prog = importlib.util.module_from_spec(spec)
    sys.modules["final_program"] = prog
    spec.loader.exec_module(prog)
    state = prog.UiState(PROJECT, OUT, base_dir=HERE)
    server = prog.make_server(state, 0)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log = {"editor": "محرر نوكس (editor-01)", "operations": []}
    try:
        def edit(body, label):
            code, r = http(base, "/api/edit", body)
            entry = {"label": label, "request": body, "http": code,
                     "ok": r.get("ok"), "detail": {
                         k: v for k, v in r.items()
                         if k not in ("timeline", "ok")}}
            log["operations"].append(entry)
            print(label, "→", code, entry["detail"], flush=True)
            if code != 200 or not r.get("ok"):
                raise RuntimeError(f"فشل تحرير {label}: {r}")
            return r

        order = ["صدمة", "بداية", "وسط", "نهاية"]
        edit({"op": "reorder", "track_id": "رئيسي", "order": order},
             "ترتيب خطاف بارد")
        edit({"op": "trim", "clip_id": "وسط", "edge": "end",
              "delta": -TRIM}, "قص صمت مقاس")
        edit({"op": "reorder", "track_id": "رئيسي", "order": order},
             "إغلاق فجوة القص ripple")
        edit({"op": "move", "clip_id": "ك-رجع", "start": 1.26},
             "نقل كابشن رجع لموضعه الجديد")
        edit({"op": "move", "clip_id": "ك-موت", "start": 25.19},
             "نقل كابشن جبل الموت بعد القص")
        edit({"op": "undo"}, "تراجع إثباتي")
        edit({"op": "redo"}, "إعادة إثباتية")

        code, tl = http(base, "/api/timeline")
        log["timeline_after_edit"] = {
            "duration": tl["duration"], "validation_errors":
                tl["validation_errors"],
            "clips": [(c["id"], c["start"], c["end"])
                      for t in tl["tracks"] for c in t["clips"]]}
        print("تايملاين بعد التحرير:", log["timeline_after_edit"], flush=True)

        print("تصدير مقسّم + كابشن كلمة…", flush=True)
        code, exp = http(base, "/api/export", {
            "chunked": True, "word_captions": True,
            "words_path": WORDS_OUT, "chunk_seconds": 6, "workers": 4,
            "preset": "medium", "crf": 18})
        log["export_http"] = code
        log["export"] = exp
        print("تصدير:", code, "ok=", exp.get("ok"),
              "encode=", exp.get("encode"), flush=True)
        if code != 200 or not exp.get("ok"):
            raise RuntimeError(f"فشل التصدير: {exp}")

        code, proof = http(base, "/api/proof", {})
        log["proof_http"], log["proof"] = code, proof
        print("proof:", code, proof.get("verdict"),
              proof.get("درجة_من_10"), flush=True)
        code, quality = http(base, "/api/quality", {})
        log["quality_http"], log["quality"] = code, quality
        gates = quality.get("gates") or quality.get("بوابات") or []
        if isinstance(gates, dict):
            gates = [{"id": k, **(v if isinstance(v, dict) else {})}
                     for k, v in gates.items()]
        print("Q1-Q7:", code,
              [(g.get("id") or g.get("gate"), g.get("pass", g.get("ناجح")))
               for g in gates if isinstance(g, dict)], flush=True)
    finally:
        server.shutdown()
        server.server_close()
        log["words"] = {"count": len(words["words"]),
                        "meta": words["meta"]}
        with open(os.path.join(HERE, "سجل-عمليات-المهمة.json"), "w",
                  encoding="utf-8") as f:
            json.dump(log, f, ensure_ascii=False, indent=1, default=str)
    ok = bool(log.get("export", {}).get("ok")
              and log.get("proof", {}).get("verdict") == "pass")
    print("المهمة:", "ناجحة" if ok else "غير مكتملة")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
