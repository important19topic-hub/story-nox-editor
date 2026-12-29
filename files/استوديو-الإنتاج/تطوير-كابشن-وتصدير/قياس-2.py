import importlib.util, json, os, shutil
HERE=os.path.dirname(os.path.abspath(__file__))
s=importlib.util.spec_from_file_location("exp",os.path.join(HERE,"وحدة-تصدير.py"))
exp=importlib.util.module_from_spec(s); s.loader.exec_module(exp)
SRC=os.path.join(HERE,"قاعدة-نظيفة-0022.mp4"); TRACK=os.path.join(HERE,"مسار-كابشن.mov")
KW=dict(overlay=TRACK,preset="medium",crf=18,audio="copy")
with open(os.path.join(HERE,"قياسات/تقرير-قياس-التصدير.json"),encoding="utf-8") as _json_file:
    rep=json.load(_json_file)
print("== مسار واحد مصحح المدة ==",flush=True)
rep["baseline"]=exp.baseline_single_pass(SRC,os.path.join(HERE,"قياسات/مسار-واحد.mp4"),**KW)
print(rep["baseline"],flush=True)
work=os.path.join(HERE,"أجزاء-تصدير-8"); shutil.rmtree(work,ignore_errors=True)
final=os.path.join(HERE,"عينة-0022-كابشن-كلمة.mp4")
print("== مقسّم 8 أجزاء ==",flush=True)
rep["chunked_8"]=exp.ChunkedExport(SRC,final,work,chunk_s=4.175,workers=4,**KW).run()
print(rep["chunked_8"],flush=True)
rep["ssim_chunked_vs_baseline"]=exp.ssim(final,os.path.join(HERE,"قياسات/مسار-واحد.mp4"))
b=rep["baseline"]
for k in ("chunked_full","chunked_8"):
    rep[k+"_speedup"]=round(b["elapsed_s"]/rep[k]["elapsed_s"],2)
rep["size_ratio"]=round(rep["chunked_8"]["out_size"]/b["out_size"],3)
with open(os.path.join(HERE,"قياسات/تقرير-قياس-التصدير.json"),"w",encoding="utf-8") as _f2_file:
    json.dump(rep,_f2_file,ensure_ascii=False,indent=1)
print({k:rep[k] for k in ("ssim_chunked_vs_baseline","chunked_full_speedup","chunked_8_speedup","size_ratio")})
