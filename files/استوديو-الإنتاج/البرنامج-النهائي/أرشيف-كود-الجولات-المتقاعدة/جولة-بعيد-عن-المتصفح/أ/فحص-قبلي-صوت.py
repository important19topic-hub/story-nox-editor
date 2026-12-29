#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص قبلي يصلح فخًا صامتًا في المشغّل الموحّد (دمج-موحد/أ/مشغّل-موحد.py):
العكس الضمني لصوت الخام يعمل فقط إن غاب أي مسار صوت. فمشروع فيه مسار
SFX فقط يُسقط سرد الخام كله بصمت، وقد تنجح البوابات لأن SFX مسموع.
هذا الفحص (داخل مجلد الجولة فقط، لا يعدّل الأصل):
  فحص  مشروع.json            → تقرير JSON؛ خروج 1 عند خطر سقوط سرد
  إصلاح مشروع.json مخرج.json → يعكس كليبات الفيديو صوتًا صريحًا ويحفظ SFX
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import copy, json, sys

def analyze(proj):
    tracks = proj["timeline"]["tracks"]
    video = [c for t in tracks if t["kind"]=="video" and not t.get("hidden")
             for c in t["clips"] if c["kind"]=="video"]
    audio_tracks = [t for t in tracks if t["kind"]=="audio"
                    and not t.get("muted") and t["clips"]]
    audio = [c for t in audio_tracks for c in t["clips"]]
    def covers(v):
        return any(a["source"]==v["source"]
                   and abs(a["timeline_start"]-v["timeline_start"])<0.05
                   and abs((a.get("source_in") or 0)-(v.get("source_in") or 0))<0.05
                   for a in audio)
    uncovered = [v["id"] for v in video if not covers(v)]
    risk = bool(audio_tracks and uncovered)
    return {"video_clips":len(video),"audio_clips":len(audio),
            "audio_tracks":[t["id"] for t in audio_tracks],
            "uncovered_video_clips":uncovered,
            "narration_drop_risk":risk,
            "explanation":("مسار صوت موجود وكليبات فيديو بلا صوت صريح: "
              "المشغّل لن يعكس صوت الخام، فيسقط السرد بصمت" if risk else
              "لا خطر: إما لا مسار صوت (عكس ضمني) أو كل فيديو مغطى صوتًا")}

def fix(proj):
    proj = copy.deepcopy(proj); rep = analyze(proj)
    if not rep["narration_drop_risk"]:
        return proj, rep, 0
    tracks = proj["timeline"]["tracks"]
    audio = [c for t in tracks if t["kind"]=="audio" for c in t["clips"]]
    added = []
    for t in tracks:
        if t["kind"]!="video" or t.get("hidden"): continue
        for v in t["clips"]:
            if v["kind"]!="video": continue
            if any(a["source"]==v["source"]
                   and abs(a["timeline_start"]-v["timeline_start"])<0.05
                   and abs((a.get("source_in") or 0)-(v.get("source_in") or 0))<0.05
                   for a in audio): continue
            added.append({"id":"صوت-مصلح-"+v["id"],"kind":"audio",
              "source":v["source"],"timeline_start":v["timeline_start"],
              "source_in":v.get("source_in"),"source_out":v.get("source_out"),
              "duration":v.get("duration"),"text":"","opacity":1.0,
              "gain_db":v.get("gain_db",0.0),"scale":1.0})
    tracks.append({"id":"صوت-سرد-مصلح","kind":"audio","z_order":0,
                   "muted":False,"hidden":False,"clips":added})
    return proj, rep, len(added)

if __name__ == "__main__":
    cmd = sys.argv[1]
    proj = read_json(sys.argv[2])
    if cmd in ("فحص","check"):
        rep = analyze(proj); print(json.dumps(rep,ensure_ascii=False,indent=1))
        sys.exit(1 if rep["narration_drop_risk"] else 0)
    if cmd in ("إصلاح","fix"):
        fixed, rep, n = fix(proj)
        json.dump(fixed, open(sys.argv[3],"w",encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print(json.dumps({"before":rep,"added_audio_clips":n,
                          "after":analyze(fixed)},ensure_ascii=False,indent=1))
        sys.exit(0)
    print("استخدام: فحص|إصلاح مشروع.json [مخرج.json]"); sys.exit(2)
