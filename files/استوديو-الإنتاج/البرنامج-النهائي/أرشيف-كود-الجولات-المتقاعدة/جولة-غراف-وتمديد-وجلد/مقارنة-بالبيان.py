# -*- coding: utf-8 -*-
"""مقارنة موضوعية بالبيان المرجعي: كاشف صمت ffmpeg على الخام،
مستوى RMS لكل جملة محفوظة في النهائي، ومحاذاة كلمات إن وُجدت.
الاستخدام: python3 مقارنة-بالبيان.py [نهائي.mp4]"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import json, math, os, re, subprocess, sys
HERE=os.path.dirname(os.path.abspath(__file__))
man=read_json(os.path.join(HERE,"بيان-مرجعي.json"))
raw=os.path.join(HERE,"خام-مركب-أصعب.mp4")
final=sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,"نهائي-قبل-تنظيف-الصوت.mp4")

def silences(path,noise="-35dB",d=0.35):
    p=subprocess.run(["ffmpeg","-i",path,"-af",f"silencedetect=noise={noise}:d={d}","-f","null","-"],
                     capture_output=True,text=True)
    starts=[float(x) for x in re.findall(r"silence_start: ([\d.]+)",p.stderr)]
    ends=[float(x) for x in re.findall(r"silence_end: ([\d.]+)",p.stderr)]
    return list(zip(starts,ends))

def overlap(a,b,c,d): return max(0.0,min(b,d)-max(a,c))

sil=silences(raw)
rows=[]
for s in man["segments"]:
    sil_in=sum(overlap(s["start"],s["end"],a,b) for a,b in sil)
    frac=sil_in/s["duration"]
    # كاشف صمت بسيط: يبقي المقطع إن لم يكن صامتًا أغلبه
    detector_keep = frac < 0.6
    truth_keep = s["decision"]=="keep"
    rows.append(dict(id=s["id"],kind=s["kind"],truth=s["decision"],
        silence_frac=round(frac,3),detector_keep=detector_keep,
        correct=detector_keep==truth_keep))
fp=[r for r in rows if r["detector_keep"] and r["truth"]=="cut"]
fn=[r for r in rows if not r["detector_keep"] and r["truth"]=="keep"]

def rms_db(path,a,b):
    p=subprocess.run(["ffmpeg","-ss",str(a),"-t",str(b-a),"-i",path,
        "-af","astats=metadata=1:reset=0","-f","null","-"],capture_output=True,text=True)
    m=re.findall(r"RMS level dB: (-?[\d.]+|-inf)",p.stderr)
    return float(m[-1]) if m and m[-1]!="-inf" else None

levels=[]
if os.path.isfile(final):
    for k in man["kept_map"]:
        levels.append(dict(manifest_id=k["manifest_id"],kind=k["kind"],gain_db=k["gain_db"],
            timeline=[k["timeline_start"],k["timeline_end"]],
            rms_db=rms_db(final,k["timeline_start"]+0.2,k["timeline_end"]-0.2)))
    vals=[l["rms_db"] for l in levels if l["rms_db"] is not None]
    spread=round(max(vals)-min(vals),2) if vals else None
else:
    spread=None

out=dict(silence_detector=dict(threshold="-35dB d=0.35",intervals=len(sil),
        segment_accuracy=f"{sum(r['correct'] for r in rows)}/{len(rows)}",
        false_keep=fp,false_cut=fn,rows=rows),
    final_levels=dict(file=final,spread_db=spread,per_sentence=levels),
    editorial_cut=dict(kept_clips=len(man["kept_map"]),
        kept_duration=man["kept_duration"],raw_duration=man["total_duration"],
        note="قص المشروع مطابق للبيان بالبناء؛ قيمة الاختبار في الكاشف والمحاذاة والصوت لا في قص يدوي معلوم"))
with open(os.path.join(HERE,"مقارنة-بالبيان.json"),"w",encoding="utf-8") as f:
    json.dump(out,f,ensure_ascii=False,indent=2)
print(json.dumps(dict(accuracy=out["silence_detector"]["segment_accuracy"],
  false_keep=[(r["id"],r["kind"]) for r in fp],
  false_cut=[(r["id"],r["kind"]) for r in fn],
  spread_db=spread,
  levels=[(l["manifest_id"],l["kind"],l["rms_db"]) for l in levels]),ensure_ascii=False))
