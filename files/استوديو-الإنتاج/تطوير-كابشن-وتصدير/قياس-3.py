import importlib.util, json, os, shutil
HERE=os.path.dirname(os.path.abspath(__file__))
s=importlib.util.spec_from_file_location("exp",os.path.join(HERE,"وحدة-تصدير.py"))
exp=importlib.util.module_from_spec(s); s.loader.exec_module(exp)
SRC=os.path.join(HERE,"قاعدة-نظيفة-0022.mp4"); TRACK=os.path.join(HERE,"مسار-كابشن.mov")
KW=dict(overlay=TRACK,preset="medium",crf=18,audio="copy")
with open(os.path.join(HERE,"قياسات/تقرير-قياس-التصدير.json"),encoding="utf-8") as _json_file:
    rep=json.load(_json_file)
final=os.path.join(HERE,"عينة-0022-كابشن-كلمة.mp4")
print("== مسار واحد ==",flush=True)
rep["baseline"]=exp.baseline_single_pass(SRC,os.path.join(HERE,"قياسات/مسار-واحد.mp4"),**KW); print(rep["baseline"],flush=True)
for name,cs in (("chunked_6_t2",6.0),("chunked_8_t2",4.2)):
    work=os.path.join(HERE,"أجزاء-"+name); shutil.rmtree(work,ignore_errors=True)
    print(f"== {name} ==",flush=True)
    rep[name]=exp.ChunkedExport(SRC,final,work,chunk_s=cs,workers=4,threads=2,**KW).run()
    print(rep[name],flush=True)
    rep[name+"_ssim"]=exp.ssim(final,os.path.join(HERE,"قياسات/مسار-واحد.mp4"))
    rep[name+"_speedup"]=round(rep["baseline"]["elapsed_s"]/rep[name]["elapsed_s"],2)
with open(os.path.join(HERE,"قياسات/تقرير-قياس-التصدير.json"),"w",encoding="utf-8") as _f2_file:
    json.dump(rep,_f2_file,ensure_ascii=False,indent=1)
print({k:rep[k] for k in rep if k.endswith(("_ssim","_speedup"))})
