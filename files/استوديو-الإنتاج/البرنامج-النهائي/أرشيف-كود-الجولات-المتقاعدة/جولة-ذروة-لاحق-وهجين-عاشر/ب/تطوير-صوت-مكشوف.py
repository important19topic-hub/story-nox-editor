import importlib.util, json, os, sys
HERE=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def load(k,f):
    spec=importlib.util.spec_from_file_location(k,os.path.join(HERE,f));m=importlib.util.module_from_spec(spec);sys.modules[k]=m;spec.loader.exec_module(m);return m
gate=load("dev_peak_gate","بوابة-مرشح-ذروة-ضجيج-وهمس.py")
tenth=load("dev_tenth","مرشح-hybrid-العاشر.py")
ninth=load("dev_ninth","مرشح-hybrid-التاسع.py")
rows=[]
for spec in gate.CASES:
    x,truth,dur,lvl=gate.build_case(spec)
    info=tenth.analyze_tenth(x)
    spans,meta=tenth.propose_silence_tenth(x)
    eaten=gate._eaten(spans,truth)
    words,am=tenth.align_tenth(gate.LINES,x)
    met=gate._align_metrics(words,truth)
    rows.append({"case":spec[0],"cat":spec[2],"floor":info["fric_floor_p50_db"],"unsafe":info["unsafe_whisper_floor"],
      "sil_props":len(spans),"eaten":round(eaten,3),"rejected":am.get("alignment_rejected"),
      "margin":am.get("match_margin"),"normal_mae":met["normal_mae_s"],"normal_placed":met["normal_placed"],
      "whisper_placed":met["whisper_placed"],"anchors":len(am.get("anchors",[]))})
    print(rows[-1],flush=True)
json.dump(rows,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"تطوير-صوت-مكشوف.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
