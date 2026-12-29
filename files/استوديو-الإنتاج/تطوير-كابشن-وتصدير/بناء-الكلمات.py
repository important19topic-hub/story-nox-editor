#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بناء كلمات 0022 المصححة التوقيت + ASS كاراوكي + مسار كابشن شفاف."""
import importlib.util, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
SRC = os.path.join(STUDIO, "عينة-0022-النهائية/عينة-0022-النهائية.mp4")
spec = importlib.util.spec_from_file_location(
    "cap", os.path.join(HERE, "كابشن-كلمة.py"))
cap = importlib.util.module_from_spec(spec); spec.loader.exec_module(cap)


def main(size=48, cy=1046, tag=""):
    with open(os.path.join(HERE, "كلمات/تفريغ-asr-خام.json"),
                         encoding="utf-8") as _json_file:
        asr = json.load(_json_file)
    known = cap.read_known_ass(os.path.join(
        STUDIO, "عينة-0022-النهائية/كابشن-العينة.ass"))
    dur = asr["duration"]
    words = cap.build_words(asr, known, dur)
    chunks = cap.chunk_words(words)
    direct = sum(1 for w in words if w["source"] == "asr")
    meta = {"المصدر": SRC, "مدة_ثانية": dur,
            "نموذج": asr["model"], "زمن_تفريغ_ثانية": asr["elapsed_s"],
            "كلمات_مصححة": len(words), "كلمات_asr_خام": len(asr["words"]),
            "توقيت_مباشر_من_asr": direct,
            "مستوفاة_بين_مراسي": len(words) - direct,
            "مجموعات_عرض": len(chunks),
            "تصريح": "النص من كابشن الجملة المصحح بشريًا؛ التوقيت من ASR "
                      "لكل كلمة مطابقة، والمستوفاة معلّمة interpolated"}
    with open(os.path.join(HERE, "كلمات/كلمات-0022-موقوتة.json"), "w",
                   encoding="utf-8") as _f2_file:
        json.dump({"meta": meta, "words": words,
                       "chunks": [[w["word"] for w in c] for c in chunks]},
                      _f2_file, ensure_ascii=False, indent=1)
    cap.write_ass(chunks, os.path.join(HERE, "كلمات/كابشن-كلمة-0022.ass"))
    states = cap.render_states(chunks, dur,
                               os.path.join(HERE, f"صور-كابشن{tag}"),
                               size=size, cy=cy)
    track = os.path.join(HERE, f"مسار-كابشن{tag}.mov")
    cap.caption_track(states, track)
    print(json.dumps(meta, ensure_ascii=False))
    print(f"states={len(states)} track={track} "
          f"{os.path.getsize(track)/1e6:.1f}MB")
    for w in words:
        mark = "" if w["source"] == "asr" else " ~مستوفاة"
        print(f"{w['start']:6.2f}-{w['end']:6.2f} {w['word']}{mark}")


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:3]),
         tag=sys.argv[3] if len(sys.argv) > 3 else "")
