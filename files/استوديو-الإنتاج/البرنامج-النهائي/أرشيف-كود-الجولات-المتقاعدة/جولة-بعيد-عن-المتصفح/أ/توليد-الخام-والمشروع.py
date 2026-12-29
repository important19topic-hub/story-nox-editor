#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""خام مركّب صعب جديد (مختلف عن دمج-موحد/ج) + مشروع موحّد بمونتاج محرر.
صعوبات مقصودة: صمت بداية/طويل/ذيل، محاولة ناقصة، تعثر، تجميد+سواد،
جملة هادئة -14dB مع همهمة 50Hz، جملة صاخبة مع نقرة، عدم توازن ستيريو،
ضجيج أرضية، صوت باب في الذيل يجب قصه. الصوت تركيبي شبيه بالكلام (لا TTS مدفوع).
"""
import json, math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SR, W, H, FPS, DUR = 44100, 720, 1280, 24, 26.0
rng = np.random.default_rng(7)

# (بداية, نهاية, نوع, نص, كسب_dB, فيديو, حكم)
SEG = [
 (0.0,1.0,"صمت+دفقة ضجيج","",0,"شبه سواد","قص"),
 (1.0,2.6,"محاولة ناقصة","الطرقة جت من",0,"داكن","قص"),
 (2.6,3.1,"صمت","",0,"داكن","قص"),
 (3.1,6.1,"جملة1 هادئة+همهمة","الطرقة جت من داخل البيت",-14,"متحرك","إبقاء +10dB"),
 (6.1,8.6,"صمت طويل","",0,"متحرك","قص إلا نَفَس 0.25"),
 (8.6,9.2,"تعثر","ما ما",0,"متحرك","قص"),
 (9.2,9.35,"نَفَس","",0,"متحرك","قص"),
 (9.35,12.35,"جملة2 صاخبة+نقرة","ما كان فيه أحد غيري",6,"متحرك","إبقاء -6dB"),
 (12.35,13.0,"صمت","",0,"متحرك","قص إلا 0.3"),
 (13.0,15.8,"جملة3 تجميد","الباب كان مقفول من جوا",0,"تجميد","قص (إعادة)"),
 (15.8,16.3,"صمت","",0,"متحرك","قص"),
 (16.3,19.1,"جملة3 متحركة","الباب كان مقفول من جوا",0,"متحرك","إبقاء"),
 (19.1,19.6,"صمت","",0,"متحرك","قص إلا 0.3"),
 (19.6,23.1,"جملة4 ختام","ومن يومها ما أنام إلا والنور شغال",-3,"متحرك","إبقاء +3dB"),
 (23.1,26.0,"ذيل+ضربة باب 24.0","",0,"متحرك","قص"),
]

def speech(dur, gain_db, f0=110.0, n=None):
    """مقاطع صوتية شبيهة بالكلام: أساسي+توافقيات بغلاف مقطعي."""
    n = n or int(round(dur*SR)); t = np.arange(n)/SR
    syl = max(3, int(dur/0.28)); env = np.zeros(n)
    for i in range(syl):
        a, b = int(i*n/syl), int((i+0.82)*n/syl)
        env[a:b] = np.hanning(b-a)**0.7
    f = f0*(1+0.12*np.sin(2*np.pi*0.7*t))
    ph = np.cumsum(2*np.pi*f/SR)
    sig = (np.sin(ph)+0.55*np.sin(2*ph)+0.28*np.sin(3*ph+0.4)+0.12*np.sin(5*ph))*env
    return sig*10**(gain_db/20)*0.5

def build_audio():
    n = int(DUR*SR); L = rng.normal(0, 0.004, n)  # ضجيج أرضية
    for a,b,kind,text,gain,vid,verdict in SEG:
        i0,i1 = int(a*SR), int(b*SR)
        if text:
            L[i0:i1] += speech(b-a, gain, f0=105+(a%5)*4, n=i1-i0)
        if "همهمة" in kind:
            t = np.arange(i1-i0)/SR; L[i0:i1] += 0.02*np.sin(2*np.pi*50*t)
        if "دفقة" in kind:
            L[i0+int(.3*SR):i0+int(.45*SR)] += rng.normal(0,0.25,int(.15*SR))
        if "نقرة" in kind:
            j = i0+int(1.15*SR); L[j:j+200] += np.linspace(0.9,0,200)
    j = int(24.0*SR)  # ضربة باب في الذيل
    t = np.arange(int(.5*SR))/SR
    L[j:j+len(t)] += 0.8*np.sin(2*np.pi*65*t)*np.exp(-t*9)
    R = L*0.55 + rng.normal(0,0.002,n)  # ستيريو غير متوازن
    st = np.clip(np.stack([L,R],1),-0.98,0.98)
    return (st*32767).astype(np.int16)

def build_video_frames():
    """فريمات خام: غرفة داكنة + باب + ضوء متحرك؛ لون يميز كل مقطع."""
    hues = [(10,10,14),(30,16,16),(26,14,14),(24,34,52),(24,34,52),
            (52,40,20),(52,40,20),(58,30,34),(40,30,30),(18,18,18),
            (30,44,40),(30,52,44),(36,44,36),(64,52,28),(20,20,26)]
    frames = []
    for fi in range(int(DUR*FPS)):
        t = fi/FPS
        si = next(i for i,s in enumerate(SEG) if s[0]<=t<s[1])
        a,b,kind,text,gain,vid,verdict = SEG[si]
        base = hues[si]
        img = Image.new("RGB",(W,H),base); d = ImageDraw.Draw(img)
        # باب
        d.rectangle([W*0.32,H*0.16,W*0.68,H*0.86], fill=(base[0]+38,base[1]+26,base[2]+18),
                    outline=(200,170,110), width=5)
        d.ellipse([W*0.60,H*0.48,W*0.645,H*0.515], fill=(230,200,130))
        # شق ضوء يتحرك (إلا التجميد/السواد)
        if vid == "متحرك":
            x = W*0.32 + (W*0.36)*((t-a)/max(b-a,0.01))
            d.rectangle([x,H*0.16,x+7,H*0.86], fill=(255,236,180))
            d.ellipse([W*0.5+120*math.sin(t*1.7)-26,H*0.90-26,
                       W*0.5+120*math.sin(t*1.7)+26,H*0.90+26], fill=(240,240,255))
        if vid == "شبه سواد":
            img = Image.new("RGB",(W,H),(4,4,6))
        frames.append(np.asarray(img))
    return frames

def main():
    wav = os.path.join(HERE,"خام-صوت.wav")
    with wave.open(wav,"wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(build_audio().tobytes())
    raw = os.path.join(HERE,"خام-مركب-صعب-جديد.mp4")
    p = subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo",
        "-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-i",wav,"-c:v","libx264","-preset","veryfast","-crf","20",
        "-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest",raw],
        stdin=subprocess.PIPE)
    for fr in build_video_frames():
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    assert p.returncode == 0, "ffmpeg raw failed"
    # بطاقة تراكب + SFX هبّة هواء عضوية
    card = Image.new("RGBA",(560,700),(12,14,22,235)); d = ImageDraw.Draw(card)
    d.rectangle([70,60,490,640], outline=(220,60,60), width=8)
    d.rectangle([250,60,310,640], fill=(255,226,160))
    d.ellipse([400,330,445,375], fill=(240,210,140))
    card.save(os.path.join(HERE,"بطاقة-باب-أحمر.png"))
    n = int(0.9*SR); t = np.arange(n)/SR
    noise = rng.normal(0,1,n); k = np.ones(400)/400
    whoosh = np.convolve(noise,k,"same")*np.sin(np.pi*t/0.9)**2*3.0
    whoosh = np.clip(whoosh,-0.7,0.7)
    with wave.open(os.path.join(HERE,"هبة-هواء.wav"),"wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((whoosh*32767).astype(np.int16).tobytes())
    manifest = {"الملف":raw,"المدة":DUR,"المقاس":f"{W}x{H}","fps":FPS,
      "ملحوظة":"صوت تركيبي شبيه بالكلام لا راوٍ حقيقي؛ للاختبار الهندسي فقط",
      "المقاطع":[{"بداية":s[0],"نهاية":s[1],"نوع":s[2],"نص":s[3],
                   "كسب_dB":s[4],"فيديو":s[5],"حكم_المحرر":s[6]} for s in SEG]}
    json.dump(manifest, open(os.path.join(HERE,"بيان-الخام.json"),"w",encoding="utf-8"),
              ensure_ascii=False, indent=1)
    # مشروع المحرر: قص المحاولات/الصمت/التجميد/الذيل، موازنة كسب،
    # مسار صوت صريح (سرد معكوس يدويًا + SFX) — لا اعتماد على العكس الضمني
    keeps = [  # (id, src_in, src_out, gain_db, كابشن)
      ("ج1",3.1,6.1,10,"الطرقة جت من **داخل** البيت"),
      ("نفس1",6.1,6.35,0,""),
      ("ج2",9.35,12.35,-6,"ما كان فيه **أحد** غيري"),
      ("نفس2",12.35,12.65,0,""),
      ("ج3",16.3,19.1,0,"الباب كان **مقفول** من جوا"),
      ("نفس3",19.1,19.4,0,""),
      ("ج4",19.6,23.1,3,"ومن يومها ما أنام إلا **والنور** شغال"),
    ]
    vclips, aclips, cclips, tcur = [], [], [], 0.0
    for cid,a,b,g,cap in keeps:
        dur = round(b-a,3)
        vclips.append({"id":cid,"kind":"video","source":"خام-مركب-صعب-جديد.mp4",
          "timeline_start":round(tcur,3),"source_in":a,"source_out":b,
          "duration":dur,"text":"","opacity":1.0,"gain_db":float(g),"scale":1.0})
        aclips.append({"id":"صوت-"+cid,"kind":"audio","source":"خام-مركب-صعب-جديد.mp4",
          "timeline_start":round(tcur,3),"source_in":a,"source_out":b,
          "duration":dur,"text":"","opacity":1.0,"gain_db":float(g),"scale":1.0})
        if cap:
            # بوابة الكابشن ترفض الحدث فوق 3 كلمات: تقسيم هرمي ≤3 كلمات
            # بتوقيت متناسب مع عدد الكلمات، وكلمة الصدمة تبقى في مقطعها
            words = cap.split(); chunks = [words[i:i+3] for i in range(0,len(words),3)]
            span, ct = dur-0.3, tcur+0.15
            for ci,ch in enumerate(chunks):
                cdur = span*len(ch)/len(words)
                cclips.append({"id":f"كابشن-{cid}-{ci+1}","kind":"text","source":"",
                  "timeline_start":round(ct,3),"source_in":0.0,"source_out":None,
                  "duration":round(cdur-0.02,3),"text":" ".join(ch),"opacity":1.0,
                  "gain_db":0.0,"scale":1.0})
                ct += cdur
        tcur += dur
    aclips.append({"id":"هبة","kind":"audio","source":"هبة-هواء.wav",
      "timeline_start":3.05,"source_in":0.0,"source_out":0.9,"duration":0.9,
      "text":"","opacity":1.0,"gain_db":-8.0,"scale":1.0})
    proj = {"schema":"story-nox-unified/2","name":"جولة-أ-خام-صعب-جديد",
      "timeline":{"width":W,"height":H,"fps":FPS,"tracks":[
        {"id":"رئيسي","kind":"video","z_order":0,"muted":False,"hidden":False,"clips":vclips},
        {"id":"تراكب","kind":"video","z_order":10,"muted":False,"hidden":False,"clips":[
          {"id":"بطاقة","kind":"image","source":"بطاقة-باب-أحمر.png",
           "timeline_start":0.25,"source_in":0.0,"source_out":None,"duration":2.6,
           "text":"","opacity":0.94,"gain_db":0.0,"scale":0.6}]},
        {"id":"صوت","kind":"audio","z_order":0,"muted":False,"hidden":False,"clips":aclips},
        {"id":"كابشن","kind":"caption","z_order":20,"muted":False,"hidden":False,"clips":cclips}]},
      "style":"horror_cold","captions":{"font_scale":1.0},"audio":{},
      "export":{"targets":["draft"]},"notes":[{"time":0.0,"text":"مسودة مراجعة — لا نشر"}],
      "broll":[],"house_spec":{},
      "edit_requests":[{"text":"راجع كسب الجملة الهادئة بعد +10dB","at_seconds":0.2,
                        "target":"audio","status":"open"}],
      "approvals":{},"provenance":{"converted_from":"جولة-بعيد-عن-المتصفح/أ خام مركب جديد"}}
    json.dump(proj, open(os.path.join(HERE,"مشروع-المحرر.json"),"w",encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({"raw":raw,"project_duration_s":round(tcur,2),
                      "keeps":len(keeps)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
