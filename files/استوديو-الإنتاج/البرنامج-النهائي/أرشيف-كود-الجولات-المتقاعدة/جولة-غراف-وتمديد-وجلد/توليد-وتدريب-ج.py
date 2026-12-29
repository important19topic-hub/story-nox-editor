# -*- coding: utf-8 -*-
"""عامل ج: خام مركب أصعب 120-180ث + بيان مرجعي + مشروع قص/كابشن.
لا يعدّل البرنامج النهائي. الصوت نغمات شبيهة بالكلام (طاقة/مقاطع) لا راوٍ حقيقي.
إعادة التشغيل: python3 توليد-وتدريب-ج.py  (يولّد الخام والبيان والمشروع فقط)"""
import json, math, os, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
rng = np.random.default_rng(42)

# (النوع, المدة, النص, كسب_dB, ملاحظة)  النوع: keep/cut-*
SEG = [
 ("cut-silence",2.0,"",0,"صمت بداية"),
 ("keep",5.0,"في آخر الليل سمعت صوت الباب يتحرك وحده",0,"خطاف"),
 ("cut-silence",1.0,"",0,""),
 ("cut-retake-stutter",3.0,"كنت كنت أظن أن الصوت من الشارع",0,"محاولة متعثرة مكررة البداية"),
 ("keep",5.0,"كنت أظن أن الصوت من الشارع لكن الشارع كان فارغا",0,"المحاولة الصحيحة"),
 ("cut-silence-long",6.0,"",0,"صمت طويل"),
 ("keep-quiet",5.0,"اقتربت من الباب وقلبي يدق بسرعة كبيرة",-18,"خفت شديد يجب رفعه لا قصه"),
 ("cut-noise",4.0,"",0,"ضجيج مروحة وهمهمة بلا كلام"),
 ("keep-loud",5.0,"وفجأة انطفأ النور في كل البيت دفعة واحدة",7,"علو قريب من القص"),
 ("keep-faint-sfx",5.0,"سمعت ثلاث طرقات خفيفة من خلف الجدار",0,"مؤثر طرق خافت تحت الكلام"),
 ("cut-black",3.0,"",0,"سواد كامل بلا كلام"),
 ("keep-dark",5.0,"في الظلمة رأيت ظلا يقف عند نهاية الممر",0,"ظلمة بصرية مع كلام صحيح"),
 ("cut-retake-duplicate",5.0,"لم أتحرك ولم أستطع أن أنادي أحدا أبدا",0,"محاولة أولى ستعاد"),
 ("keep",5.0,"لم أتحرك ولم أستطع أن أنادي أحدا أبدا",0,"إعادة صحيحة مطابقة"),
 ("cut-stutter",2.5,"أ أ أ أنا أنا",0,"تعثر مقاطع"),
 ("keep",5.0,"أنا متأكد أن الظل كان ينظر إلي مباشرة",0,""),
 ("cut-silence",4.0,"",0,""),
 ("keep-ramp",5.0,"بدأ الصوت يقترب خطوة بعد خطوة ببطء",-12,"يبدأ خافتا ويرتفع"),
 ("keep-noise-under",5.0,"حاولت فتح هاتفي لكن الشاشة بقيت سوداء",0,"ضجيج خفيف تحت الكلام"),
 ("cut-retake-wrong",3.0,"ركضت نحو المطبخ ثم توقفت فجأة",0,"كلمة خاطئة وتوقف"),
 ("keep",5.0,"ركضت نحو الباب ثم توقفت فجأة عند المقبض",0,"الصحيحة"),
 ("cut-silence",2.0,"",0,""),
 ("keep-loud",4.5,"كان المقبض باردا كأنه قطعة من الثلج",6,"علو"),
 ("keep",5.0,"ومن خلف الباب سمعت اسمي بصوت أمي",0,"ذروة"),
 ("cut-faint-sfx-only",3.0,"",0,"طرق خافت وحده بلا كلام: فخ كاشف الطاقة"),
 ("keep",5.0,"لكن أمي كانت نائمة في الغرفة المجاورة",0,""),
 ("cut-retake-after-good",5.0,"لكن أمي كانت نائمة في الغرفة المجاورة",0,"تكرار بعد الصحيحة يجب قصه"),
 ("cut-silence-long",7.0,"",0,"صمت طويل جدا"),
 ("keep",5.0,"عندها عرفت أن الصوت لم يكن صوتها أبدا",0,""),
 ("keep-quiet",5.0,"فتحت الباب ببطء ولم أجد أحدا هناك",-16,"خفت"),
 ("keep",5.0,"إلا آثار أقدام مبللة تتجه نحو غرفتي",0,"خاتمة"),
 ("cut-silence",2.0,"",0,"ذيل"),
]

def speech(dur, text, gain_db, ramp=False):
    n = int(dur*SR); y = np.zeros(n)
    words = text.split() or ["كلمة"]
    # فترات كلمات متساوية مع فجوات قصيرة؛ بيان الكلمات من هنا
    slot = dur/len(words); times=[]
    base = 105 + (abs(hash(text)) % 40)
    for i,w in enumerate(words):
        s = i*slot + 0.06; e = (i+1)*slot - 0.09
        times.append((w, round(s,3), round(e,3)))
        a,b = int(s*SR), int(e*SR); t = np.arange(b-a)/SR
        f0 = base*(1+0.08*math.sin(i*1.7))*(1-0.12*t/max(e-s,0.01))
        ph = 2*np.pi*np.cumsum(f0)/SR
        env = np.sin(np.pi*np.arange(b-a)/(b-a))**1.5
        # مقاطع داخل الكلمة حتى لا تكون نغمة ثابتة
        env *= 0.75+0.25*np.sin(2*np.pi*7*t)
        sig = (np.sin(ph)+0.55*np.sin(2*ph+0.4)+0.25*np.sin(3*ph)+0.12*np.sin(5*ph))
        y[a:b] += 0.30*env*sig
    if ramp:
        y *= np.linspace(0.35,1.6,n)
    y *= 10**(gain_db/20)
    return np.clip(y,-0.98,0.98), times

def knock(dur, at, amp):
    n=int(dur*SR); y=np.zeros(n)
    for k in range(3):
        a=int((at+k*0.45)*SR); m=int(0.18*SR)
        if a+m<n:
            t=np.arange(m)/SR
            y[a:a+m]+= amp*np.exp(-t*28)*np.sin(2*np.pi*72*t)
    return y

def noise(dur, amp, hum=0.0):
    n=int(dur*SR); t=np.arange(n)/SR
    x=rng.normal(0,1,n); x=np.convolve(x,np.ones(240)/240,mode="same")*8
    return amp*x + hum*np.sin(2*np.pi*100*t)

manifest=[]; chunks=[]; tcur=0.0
for idx,(kind,dur,text,gain,note) in enumerate(SEG):
    if kind.startswith("keep") or kind.startswith("cut-retake") or kind=="cut-stutter":
        y,wt = speech(dur,text,gain,ramp=(kind=="keep-ramp"))
    else:
        y,wt = np.zeros(int(dur*SR)),[]
    if kind=="cut-noise": y=noise(dur,0.16,hum=0.05)
    if kind=="keep-noise-under": y=y+noise(dur,0.035,hum=0.012)
    if kind=="keep-faint-sfx": y=y+knock(dur,2.0,0.10)
    if kind=="cut-faint-sfx-only": y=knock(dur,0.6,0.06)
    # أرضية ضجيج غرفة خفيفة جدا في كل الخام
    y = y + rng.normal(0,0.0012,len(y))
    chunks.append(np.clip(y,-0.98,0.98))
    manifest.append(dict(id=idx+1,kind=kind,start=round(tcur,3),end=round(tcur+dur,3),
        duration=dur,text=text,gain_db=gain,note=note,
        decision="keep" if kind.startswith("keep") else "cut",
        words=[dict(word=w,start=round(tcur+s,3),end=round(tcur+e,3)) for w,s,e in wt]))
    tcur+=dur

audio=np.concatenate(chunks)
wav_path=os.path.join(HERE,"خام-صوت-مركب.wav")
with wave.open(wav_path,"wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((audio*32767).astype("<i2").tobytes())

total=tcur
black=[m for m in manifest if m["kind"]=="cut-black"][0]
dark=[m for m in manifest if m["kind"]=="keep-dark"][0]
# فيديو: خلفية داكنة حية متحركة + كتلة راوٍ ملثم تجريدية + سواد/ظلمة مزروعة
vf=(f"gradients=s=720x1280:c0=0x2a3a5c:c1=0x4a2432:c2=0x1c3448:c3=0x33455e:"
    f"speed=0.06:r=24:d={total:.3f},"
    f"drawbox=x='300+18*sin(t*0.7)':y=330:w=120:h=430:color=0x05070a@0.92:t=fill,"
    f"drawbox=x='322+18*sin(t*0.7)':y=360:w=76:h=90:color=0x2a2018@0.95:t=fill,"
    f"drawbox=x='80+520*abs(sin(t*0.35))':y=180:w=90:h=90:color=0x8a6a3a@0.55:t=fill,"
    f"drawbox=x=0:y=1080:w=720:h=200:color=0x000000@0.35:t=fill,"
    f"eq=brightness=-0.04:saturation=0.85,"
    f"eq=brightness=-0.85:enable='between(t,{dark['start']},{dark['end']})',"
    f"drawbox=x=0:y=0:w=720:h=1280:color=black@1:t=fill:enable='between(t,{black['start']},{black['end']})',"
    f"format=yuv420p")
raw=os.path.join(HERE,"خام-مركب-أصعب.mp4")
subprocess.run(["ffmpeg","-y","-v","error","-f","lavfi","-i",vf,"-i",wav_path,
  "-c:v","libx264","-preset","veryfast","-crf","20","-r","24",
  "-c:a","aac","-b:a","160k","-ar","48000","-ac","2","-shortest",raw],check=True)

kept=[m for m in manifest if m["decision"]=="keep"]
# مشروع: كليبات المحفوظ فقط، مع هامش 0.12ث حول كل جملة (قص صمت عملي)
clips=[]; tline=0.0; kept_map=[]
for i,m in enumerate(kept):
    a=max(0,m["start"]-0.0); b=min(total,m["end"]-0.0)  # حدود البيان بالضبط للمقارنة
    # تقليص صمت داخلي: الكلمات تبدأ +0.06 وتنتهي قبل الحد؛ نبقي 0.10 رأس/ذيل
    a=m["start"]+0.0; b=m["end"]-0.15
    d=round(b-a,3)
    clips.append(dict(id=f"جملة-{i+1:02d}",kind="video",source=raw,timeline_start=round(tline,3),
        source_in=round(a,3),source_out=round(b,3),duration=d,text="",
        opacity=1,gain_db=round(max(-8,min(15,-m["gain_db"]*0.8 if m["kind"]!="keep-ramp" else 6.0)),2),scale=1))
    kept_map.append(dict(manifest_id=m["id"],kind=m["kind"],raw_start=m["start"],raw_end=m["end"],
        timeline_start=round(tline,3),timeline_end=round(tline+d,3),text=m["text"],gain_db=m["gain_db"],
        words=[dict(word=w["word"],
                    timeline_start=round(tline+(w["start"]-a),3),
                    timeline_end=round(tline+(w["end"]-a),3)) for w in m["words"]]))
    tline+=d

# كابشن متفرق: 6 لحظات مفتاحية فقط
key_ids=[2,10,12,24,29,31]  # manifest ids (1-based in SEG order kept ones)
caps=[]; ratio=0
for j,km in enumerate([k for k in kept_map if k["manifest_id"] in key_ids]):
    txt=km["text"]; ws=txt.split(); hl=ws[-1]
    caps.append(dict(id=f"ك{j+1}",kind="text",source="",timeline_start=round(km["words"][-3]["timeline_start"],3),  # توقيت الكلمات الفعلي لا بداية الجملة
        source_in=0,source_out=None,duration=round(min(km["words"][-1]["timeline_end"]+0.3,tline)-km["words"][-3]["timeline_start"],3),
        text=" ".join(ws[-3:-1])+f" **{hl}**",opacity=1,gain_db=0,scale=1))  # بوابة الكابشن: حدث <=3 كلمات
    ratio+=caps[-1]["duration"]
project=dict(schema="story-nox-unified/2",name="تدريب-خام-مركب-أصعب-ج",
  timeline=dict(width=720,height=1280,fps=24,tracks=[
    dict(id="رئيسي",kind="video",z_order=0,muted=False,hidden=False,clips=clips),
    dict(id="كابشن",kind="caption",z_order=20,muted=False,hidden=False,clips=caps)]),
  style="horror_cold",captions=dict(font_scale=1.0),audio={},export=dict(targets=["draft"]),
  notes=[dict(time=0,text="مسودة تدريب خام مركب — لا نشر دون إذن، لا B-roll بلا اعتماد")],
  broll=[],house_spec={},edit_requests=[],approvals={},
  provenance=dict(source="خام مركب أصعب عامل ج — لا راوٍ حقيقي"))

with open(os.path.join(HERE,"بيان-مرجعي.json"),"w",encoding="utf-8") as f:
    json.dump(dict(total_duration=round(total,3),kept_duration=round(tline,3),
      kept_count=len(kept),cut_count=len(manifest)-len(kept),
      caption_sparse_ratio=round(ratio/tline,3),segments=manifest,kept_map=kept_map),
      f,ensure_ascii=False,indent=2)
with open(os.path.join(HERE,"مشروع-التدريب.json"),"w",encoding="utf-8") as f:
    json.dump(project,f,ensure_ascii=False,indent=2)
with open(os.path.join(HERE,"سكربت-المحفوظ.txt"),"w",encoding="utf-8") as f:
    f.write(" ".join(k["text"] for k in kept_map)+"\n")
print(json.dumps(dict(raw=raw,total=round(total,2),kept=round(tline,2),
  kept_clips=len(clips),captions=len(caps),caption_ratio=round(ratio/tline,3)),ensure_ascii=False))
