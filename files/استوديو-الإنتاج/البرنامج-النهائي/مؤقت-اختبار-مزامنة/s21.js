
/* __FAIRLIGHT_EQ_DYN__ EQ ستة نطاقات + Compressor/Gate/Limiter */
(function(){
"use strict";
var FairlightEqDynLogic={
 TYPES:['lowshelf','peaking','peaking','peaking','peaking',
  'highshelf'],
 NAMES:['Low Shelf','Peak 1','Peak 2','Peak 3','Peak 4',
  'High Shelf'],
 FMIN:20,FMAX:20000,GMAX:15,
 clamp:function(v,lo,hi,fb){v=parseFloat(v);
  if(!isFinite(v))return fb;
  return Math.min(hi,Math.max(lo,v))},
 clampFreq:function(v){return Math.round(
  FairlightEqDynLogic.clamp(v,20,20000,1000))},
 clampGain:function(v){return Math.round(
  FairlightEqDynLogic.clamp(v,-15,15,0)*10)/10},
 clampQ:function(v){return Math.round(
  FairlightEqDynLogic.clamp(v,0.3,10,1)*10)/10},
 band:function(i,f,g,q,on){return {
  type:FairlightEqDynLogic.TYPES[i],
  freq:FairlightEqDynLogic.clampFreq(f),
  gain:FairlightEqDynLogic.clampGain(g),
  q:FairlightEqDynLogic.clampQ(q),on:on!==false}},
 defaults:function(){var L=FairlightEqDynLogic;return {
  eqOn:true,dynOn:true,
  bands:[L.band(0,80,0,0.7),L.band(1,250,0,1),
   L.band(2,1000,0,1),L.band(3,3500,0,1),
   L.band(4,8000,0,1),L.band(5,12000,0,0.7)],
  comp:{on:false,threshold:-18,ratio:3,attack:0.01,
   release:0.25,makeup:0},
  gate:{on:false,threshold:-45,attack:5,release:200,
   range:-40},
  limiter:{on:true,ceiling:-1}}},
 normalize:function(saved){var L=FairlightEqDynLogic,
   d=L.defaults(),s=(saved&&typeof saved==='object')?saved:{},
   out={eqOn:s.eqOn!==false,dynOn:s.dynOn!==false,bands:[],
    comp:{},gate:{},limiter:{}},i,b;
  for(i=0;i<6;i++){b=(s.bands&&s.bands[i])||d.bands[i];
   out.bands.push(L.band(i,b.freq,b.gain,b.q,b.on))}
  var c=s.comp||{},g=s.gate||{},m=s.limiter||{};
  out.comp={on:!!c.on,
   threshold:Math.round(L.clamp(c.threshold,-60,0,-18)*10)/10,
   ratio:Math.round(L.clamp(c.ratio,1,20,3)*10)/10,
   attack:Math.round(L.clamp(c.attack,0.001,0.5,0.01)*1000)
    /1000,
   release:Math.round(L.clamp(c.release,0.01,1,0.25)*1000)
    /1000,
   makeup:Math.round(L.clamp(c.makeup,0,24,0)*10)/10};
  out.gate={on:!!g.on,
   threshold:Math.round(L.clamp(g.threshold,-80,-10,-45)*10)/10,
   attack:Math.round(L.clamp(g.attack,1,100,5)),
   release:Math.round(L.clamp(g.release,50,1000,200)),
   range:Math.round(L.clamp(g.range,-60,0,-40)*10)/10};
  out.limiter={on:m.on!==false,
   ceiling:Math.round(L.clamp(m.ceiling,-12,0,-1)*10)/10};
  return out},
 /* presets EQ فقط؛ Dynamics لا تُمس */
 preset:function(name){var L=FairlightEqDynLogic,
   T={flat:[[80,0,0.7],[250,0,1],[1000,0,1],[3500,0,1],
     [8000,0,1],[12000,0,0.7]],
    narrator:[[90,-4,0.7],[250,-2,1],[1000,1.5,0.9],
     [3500,3,0.9],[8000,2,1],[12000,1.5,0.7]],
    hum:[[70,-8,0.7],[100,-7,6],[200,-4,6],[300,-2,4],
     [3500,1,1],[12000,0,0.7]],
    warm:[[100,3,0.7],[250,1.5,1],[1000,-1,1],[3500,2,1],
     [8000,1.5,1],[12000,2,0.7]]}[name];
  if(!T)return null;
  return T.map(function(r,i){return L.band(i,r[0],r[1],r[2])})},
 freqToX:function(f,w){var L=FairlightEqDynLogic;
  f=L.clampFreq(f);
  return Math.round(w*Math.log10(f/20)/3*100)/100},
 xToFreq:function(x,w){if(!w||w<=0)return 1000;
  var frac=Math.min(1,Math.max(0,x/w));
  return FairlightEqDynLogic.clampFreq(20*Math.pow(10,3*frac))},
 gainToY:function(g,h){g=FairlightEqDynLogic.clampGain(g);
  return Math.round(h*(0.5-g/30)*100)/100},
 yToGain:function(y,h){if(!h||h<=0)return 0;
  return FairlightEqDynLogic.clampGain((0.5-y/h)*30)},
 /* استجابة تقريبية للعرض فقط؛ التطبيق الفعلي BiquadFilter */
 bandResponseDb:function(band,f){if(!band||!band.on)return 0;
  var oct=Math.log2(Math.max(20,f)/band.freq),g=band.gain;
  if(band.type==='lowshelf')
   return g/(1+Math.exp(oct*(1.6+band.q)));
  if(band.type==='highshelf')
   return g/(1+Math.exp(-oct*(1.6+band.q)));
  var bw=Math.max(0.12,1.6/band.q);
  return g*Math.exp(-0.5*Math.pow(oct/bw,2))},
 responseDb:function(st,f){st=FairlightEqDynLogic.normalize(st);
  if(!st.eqOn)return 0;var sum=0,i;
  for(i=0;i<6;i++)sum+=FairlightEqDynLogic
   .bandResponseDb(st.bands[i],f);
  return Math.round(sum*100)/100},
 dbToGain:function(db){db=parseFloat(db);
  if(!isFinite(db))return 1;
  if(db<=-59.95)return 0;
  return Math.round(Math.pow(10,db/20)*10000)/10000},
 /* خفض كسب نظري للضاغط عند مستوى دخل معلوم (للفحص والعرض) */
 gainReductionDb:function(inputDb,comp){
  if(!comp||!comp.on)return 0;
  inputDb=parseFloat(inputDb);if(!isFinite(inputDb))return 0;
  if(inputDb<=comp.threshold)return 0;
  return Math.round(-(inputDb-comp.threshold)
   *(1-1/Math.max(1,comp.ratio))*100)/100},
 gateTargetGain:function(levelDb,gate,dynOn){
  if(!dynOn||!gate||!gate.on)return 1;
  levelDb=parseFloat(levelDb);
  if(!isFinite(levelDb))levelDb=-90;
  return levelDb>=gate.threshold?1
   :FairlightEqDynLogic.dbToGain(gate.range)},
 /* معاملات العقد الفعلية بعد التجاوزات: متجاوز = محايد تمامًا */
 effectiveDyn:function(st){st=FairlightEqDynLogic.normalize(st);
  var L=FairlightEqDynLogic,
   compOn=st.dynOn&&st.comp.on,limOn=st.dynOn&&st.limiter.on;
  return {
   comp:{threshold:compOn?st.comp.threshold:0,
    ratio:compOn?st.comp.ratio:1,
    attack:compOn?st.comp.attack:0.003,
    release:compOn?st.comp.release:0.25,knee:compOn?12:0,
    makeupGain:compOn?L.dbToGain(st.comp.makeup):1},
   gate:{active:st.dynOn&&st.gate.on,
    threshold:st.gate.threshold,attackMs:st.gate.attack,
    releaseMs:st.gate.release,
    floorGain:L.dbToGain(st.gate.range)},
   limiter:{threshold:limOn?st.limiter.ceiling:0,
    ratio:limOn?20:1,attack:0.001,release:0.1,knee:0}}},
 fmtFreq:function(f){f=FairlightEqDynLogic.clampFreq(f);
  return f<1000?f+' Hz'
   :(Math.round(f/100)/10)+' kHz'},
 fmtDb:function(db){db=Math.round(parseFloat(db)*10)/10;
  if(!isFinite(db))db=0;
  return (db>0?'+':'')+db.toFixed(1)+' dB'}
};
window.__rzFairlightEqDyn=FairlightEqDynLogic;
function el(id){return document.getElementById(id)}
var L=FairlightEqDynLogic,LS='storynox.fairlightEqDyn.v1';
var panel=el('rzMixerSoon');
if(!panel)return;
var saved=null;
try{saved=JSON.parse(localStorage.getItem(LS)||'null')}catch(_){}
var state=L.normalize(saved),sel=3;
var DYN=[
 ['rzDynCompThreshold','Threshold',-60,0,0.5,'comp.threshold',
  function(v){return L.fmtDb(v)}],
 ['rzDynCompRatio','Ratio',1,20,0.1,'comp.ratio',
  function(v){return v.toFixed(1)+' : 1'}],
 ['rzDynCompAttack','Attack',0.001,0.5,0.001,'comp.attack',
  function(v){return Math.round(v*1000)+' ms'}],
 ['rzDynCompRelease','Release',0.01,1,0.01,'comp.release',
  function(v){return Math.round(v*1000)+' ms'}],
 ['rzDynCompMakeup','Makeup',0,24,0.5,'comp.makeup',
  function(v){return L.fmtDb(v)}],
 ['rzDynGateThreshold','Threshold',-80,-10,0.5,'gate.threshold',
  function(v){return L.fmtDb(v)}],
 ['rzDynGateAttack','Attack',1,100,1,'gate.attack',
  function(v){return Math.round(v)+' ms'}],
 ['rzDynGateRelease','Release',50,1000,10,'gate.release',
  function(v){return Math.round(v)+' ms'}],
 ['rzDynGateRange','Range',-60,0,1,'gate.range',
  function(v){return L.fmtDb(v)}],
 ['rzDynLimiterCeiling','Ceiling',-12,0,0.1,'limiter.ceiling',
  function(v){return L.fmtDb(v)}]];
function dynRows(from,to){return DYN.slice(from,to).map(
 function(d){return '<div class="rzEqCtl"><label for="'+d[0]
  +'">'+d[1]+'</label><input type="range" id="'+d[0]
  +'" min="'+d[2]+'" max="'+d[3]+'" step="'+d[4]
  +'" aria-label="'+d[1]+'"><output id="'+d[0]
  +'Val"></output></div>'}).join('')}
var sec=document.createElement('section');
sec.id='rzEqDyn';
sec.setAttribute('aria-label',
 'Parametric EQ وDynamics لمعاينة Fairlight');
var grid='';
[50,100,250,500,1000,2500,5000,10000].forEach(function(f){
 var x=L.freqToX(f,320);
 grid+='<line class="rzEqGrid" x1="'+x+'" y1="0" x2="'+x
  +'" y2="150"/><text class="rzEqLbl" x="'+(x+2)
  +'" y="146">'+(f<1000?f:(f/1000)+'k')+'</text>'});
[15,7.5,-7.5,-15].forEach(function(g){
 var y=L.gainToY(g,150);
 grid+='<line class="rzEqGrid" x1="0" y1="'+y+'" x2="320" y2="'
  +y+'"/><text class="rzEqLbl" x="3" y="'+(y-2)+'">'
  +(g>0?'+':'')+g+'</text>'});
sec.innerHTML=
 '<div class="rzEqHead"><b>Parametric EQ — ستة نطاقات</b>'
 +'<button type="button" id="rzEqToggle" aria-pressed="true" '
 +'title="تفعيل أو تجاوز EQ كله في المعاينة">EQ يعمل</button></div>'
 +'<svg id="rzEqSvg" viewBox="0 0 320 150" role="group" '
 +'aria-label="منحنى تردد EQ: اسحب النقاط أو حرّكها بالأسهم" '
 +'preserveAspectRatio="none">'+grid
 +'<line class="rzEqZero" x1="0" y1="75" x2="320" y2="75"/>'
 +'<path id="rzEqCurve" d=""/>'
 +L.NAMES.map(function(n,i){
   return '<circle class="rzEqPoint" id="rzEqPoint'+i
    +'" r="11" tabindex="0" role="slider" '
    +'aria-label="نطاق '+n+': أسهم يمين/يسار للتردد، '
    +'أعلى/أسفل للكسب، Home لتصفير الكسب"/>'}).join('')
 +'</svg>'
 +'<div class="rzEqChips" role="group" '
 +'aria-label="اختيار نطاق EQ (نقر مزدوج لتفعيل/تجاوز النطاق)">'
 +L.NAMES.map(function(n,i){
   return '<button type="button" id="rzEqBand'+i
    +'" aria-pressed="false" title="اختيار '+n
    +' — نقر مزدوج: تفعيل/تجاوز النطاق">'+n+'</button>'}).join('')
 +'</div>'
 +'<div class="rzEqCtl"><label for="rzEqFreq">التردد</label>'
 +'<input type="range" id="rzEqFreq" min="0" max="1000" step="1" '
 +'aria-label="تردد النطاق المحدد (لوغاريتمي)">'
 +'<output id="rzEqFreqVal"></output></div>'
 +'<div class="rzEqCtl"><label for="rzEqGain">الكسب</label>'
 +'<input type="range" id="rzEqGain" min="-15" max="15" '
 +'step="0.1" aria-label="كسب النطاق المحدد بالديسيبل">'
 +'<output id="rzEqGainVal"></output></div>'
 +'<div class="rzEqCtl"><label for="rzEqQ">Q</label>'
 +'<input type="range" id="rzEqQ" min="0.3" max="10" step="0.1" '
 +'aria-label="عامل Q للنطاق المحدد">'
 +'<output id="rzEqQVal"></output></div>'
 +'<div class="rzEqRow">'
 +'<button type="button" id="rzEqBandOn" aria-pressed="true" '
 +'title="تفعيل أو تجاوز النطاق المحدد وحده">النطاق يعمل</button>'
 +'<button type="button" id="rzEqPresetFlat">مسطح</button>'
 +'<button type="button" id="rzEqPresetNarrator">صوت راوٍ</button>'
 +'<button type="button" id="rzEqPresetHum">تقليل همهمة</button>'
 +'<button type="button" id="rzEqPresetWarm">دفء وحضور</button>'
 +'<button type="button" id="rzEqReset" '
 +'title="تصفير كسب كل النطاقات مع إبقاء التردد وQ">تصفير EQ</button>'
 +'</div>'
 +'<div class="rzDynHead"><b>Dynamics — ضغط وبوابة وتحديد</b>'
 +'<button type="button" id="rzDynToggle" aria-pressed="true" '
 +'title="تفعيل أو تجاوز Dynamics كلها في المعاينة">'
 +'Dynamics تعمل</button></div>'
 +'<div class="rzDynGroup"><div class="rzEqHead">'
 +'<b>Compressor</b>'
 +'<button type="button" id="rzDynCompToggle" '
 +'aria-pressed="false" title="تفعيل أو تجاوز الضاغط">'
 +'متجاوز</button></div>'+dynRows(0,5)
 +'<div class="rzDynGr"><span>خفض الكسب</span>'
 +'<div class="rzDynGrBar"><div id="rzDynGrFill"></div></div>'
 +'<span id="rzDynGrVal">يُقاس بعد WebAudio</span></div>'
 +'<div class="rzDynGr"><span>مستوى الدخل RMS</span>'
 +'<span id="rzDynLevelVal">يُقاس بعد WebAudio</span></div></div>'
 +'<div class="rzDynGroup"><div class="rzEqHead"><b>Gate</b>'
 +'<button type="button" id="rzDynGateToggle" '
 +'aria-pressed="false" title="تفعيل أو تجاوز البوابة">'
 +'متجاوزة</button></div>'+dynRows(5,9)+'</div>'
 +'<div class="rzDynGroup"><div class="rzEqHead"><b>Limiter</b>'
 +'<button type="button" id="rzDynLimiterToggle" '
 +'aria-pressed="true" title="تفعيل أو تجاوز المحدّد">'
 +'يعمل</button></div>'+dynRows(9,10)+'</div>'
 +'<div class="rzEqRow">'
 +'<button type="button" id="rzDynReset" '
 +'title="إعادة Dynamics لافتراضيها المحايد">تصفير Dynamics</button>'
 +'<button type="button" id="rzEqDynExport" '
 +'title="تنزيل إعدادات EQ وDynamics ملف JSON">'
 +'تصدير EQ/Dynamics JSON</button></div>'
 +'<div id="rzEqDynNote">حدّ معلن: معاينة فقط على مصدر '
 +'Program المخلوط الواحد، فلا EQ أو Dynamics منفصلة لكل قناة '
 +'A1/A2، ولا تغيّر هذه الإعدادات التصدير تلقائيًا. منحنى EQ '
 +'المعروض تقريبي للعرض والتطبيق الفعلي بعقد BiquadFilter، '
 +'وخفض الكسب يُقاس من عقدة Compressor بعد تفعيل WebAudio '
 +'وقبلها لا يُدّعى قياس.</div>'
 +'<div id="rzEqDynStatus" aria-live="polite"></div>';
var anchor=el('rzMixerReset');
if(anchor&&anchor.after)anchor.after(sec);
else panel.appendChild(sec);
function save(){try{localStorage.setItem(LS,
 JSON.stringify(state))}catch(_){}}
function setStatus(t){var s=el('rzEqDynStatus');
 if(s)s.textContent=t}
/* عقد WebAudio تُبنى عند إدراجها في سلسلة الميكسر القائمة */
var nodes=null,gateCur=1,lastTick=0;
function paramSet(p,v,ctx){if(!p)return;
 if(p.setTargetAtTime&&ctx)p.setTargetAtTime(v,ctx.currentTime,0.02);
 else p.value=v}
function applyParams(){if(!nodes)return;
 var ctx=nodes.ctx,eff=L.effectiveDyn(state),i;
 for(i=0;i<6;i++){var f=nodes.filters[i],b=state.bands[i];
  f.type=b.type;
  paramSet(f.frequency,b.freq,ctx);
  paramSet(f.Q,b.q,ctx);
  paramSet(f.gain,(state.eqOn&&b.on)?b.gain:0,ctx)}
 paramSet(nodes.comp.threshold,eff.comp.threshold,ctx);
 paramSet(nodes.comp.ratio,eff.comp.ratio,ctx);
 paramSet(nodes.comp.attack,eff.comp.attack,ctx);
 paramSet(nodes.comp.release,eff.comp.release,ctx);
 paramSet(nodes.comp.knee,eff.comp.knee,ctx);
 paramSet(nodes.makeup.gain,eff.comp.makeupGain,ctx);
 paramSet(nodes.limiter.threshold,eff.limiter.threshold,ctx);
 paramSet(nodes.limiter.ratio,eff.limiter.ratio,ctx);
 paramSet(nodes.limiter.attack,eff.limiter.attack,ctx);
 paramSet(nodes.limiter.release,eff.limiter.release,ctx);
 paramSet(nodes.limiter.knee,eff.limiter.knee,ctx);
 if(!eff.gate.active){gateCur=1;nodes.gate.gain.value=1}}
window.__rzFairlightInsertChain=function(ctx,src,dest){
 if(nodes||!ctx||!src||!dest)return;
 var filters=L.TYPES.map(function(t){
   var f=ctx.createBiquadFilter();f.type=t;return f});
 var analyser=ctx.createAnalyser();analyser.fftSize=2048;
 var gate=ctx.createGain(),comp=ctx.createDynamicsCompressor(),
  makeup=ctx.createGain(),
  limiter=ctx.createDynamicsCompressor();
 if(src.disconnect)src.disconnect();
 src.connect(filters[0]);
 for(var i=0;i<5;i++)filters[i].connect(filters[i+1]);
 filters[5].connect(analyser);
 filters[5].connect(gate);
 gate.connect(comp);comp.connect(makeup);
 makeup.connect(limiter);limiter.connect(dest);
 nodes={ctx:ctx,filters:filters,analyser:analyser,gate:gate,
  comp:comp,makeup:makeup,limiter:limiter,
  buf:new Float32Array(analyser.fftSize||2048)};
 applyParams();
 setStatus('WebAudio فعلي: EQ ‏(6 Biquad) ثم Gate ثم '
  +'Compressor ثم Makeup ثم Limiter ثم Mixer Gain/Pan، '
  +'على معاينة Program فقط.');
 if(window.requestAnimationFrame)
  window.requestAnimationFrame(tick)};
function tick(ts){if(!nodes)return;
 var dt=lastTick?Math.min(100,Math.max(1,ts-lastTick)):16.7;
 lastTick=ts||0;
 var an=nodes.analyser,buf=nodes.buf,rms=0,i;
 if(an.getFloatTimeDomainData){an.getFloatTimeDomainData(buf);
  for(i=0;i<buf.length;i++)rms+=buf[i]*buf[i];
  rms=Math.sqrt(rms/Math.max(1,buf.length))}
 var levelDb=rms>0?Math.max(-90,20*Math.log10(rms)):-90;
 var eff=L.effectiveDyn(state);
 var target=L.gateTargetGain(levelDb,state.gate,state.dynOn);
 var tau=target>gateCur?eff.gate.attackMs:eff.gate.releaseMs;
 gateCur+=(target-gateCur)*(1-Math.exp(-dt/Math.max(1,tau)));
 nodes.gate.gain.value=Math.round(gateCur*10000)/10000;
 var red=nodes.comp.reduction;
 if(red&&typeof red==='object')red=red.value;
 red=parseFloat(red);if(!isFinite(red))red=0;
 var fill=el('rzDynGrFill'),gv=el('rzDynGrVal'),
  lv=el('rzDynLevelVal');
 if(fill)fill.style.width
  =Math.min(100,Math.abs(red)/24*100)+'%';
 if(gv)gv.textContent=red.toFixed(1)+' dB من العقدة';
 if(lv)lv.textContent=levelDb.toFixed(1)+' dB';
 if(window.requestAnimationFrame)
  window.requestAnimationFrame(tick)}
function touch(){if(nodes)return true;
 if(window.__rzFairlightEnsureAudio
    &&window.__rzFairlightEnsureAudio())return !!nodes;
 setStatus('WebAudio غير متاح هنا: EQ وDynamics محفوظة '
  +'بلا تطبيق على المعاينة، والميكسر على كسب volume الاحتياطي.');
 return false}
function curvePath(){var d='',i,f,x,y;
 for(i=0;i<=48;i++){f=20*Math.pow(10,3*i/48);
  x=L.freqToX(f,320);
  y=L.gainToY(Math.max(-15,Math.min(15,
   L.responseDb(state,f))),150);
  d+=(i?'L':'M')+x+' '+y}
 return d+'L320 150L0 150Z'}
function syncUI(){
 var curve=el('rzEqCurve');
 if(curve)curve.setAttribute('d',curvePath());
 L.NAMES.forEach(function(n,i){var b=state.bands[i];
  var p=el('rzEqPoint'+i);
  if(p){p.setAttribute('cx',L.freqToX(b.freq,320));
   p.setAttribute('cy',L.gainToY(b.gain,150));
   p.setAttribute('class','rzEqPoint'
    +(i===sel?' sel':'')+(b.on?'':' off'));
   p.setAttribute('aria-valuetext',n+' '+L.fmtFreq(b.freq)
    +' '+L.fmtDb(b.gain)+' Q '+b.q.toFixed(1)
    +(b.on?' يعمل':' متجاوز'))}
  var chip=el('rzEqBand'+i);
  if(chip){chip.setAttribute('aria-pressed',
    i===sel?'true':'false');
   chip.className=b.on?'':'bandoff'}});
 var b=state.bands[sel];
 el('rzEqFreq').value=String(Math.round(
  1000*Math.log10(b.freq/20)/3));
 el('rzEqFreqVal').textContent=L.NAMES[sel]+' '
  +L.fmtFreq(b.freq);
 el('rzEqGain').value=String(b.gain);
 el('rzEqGainVal').textContent=L.fmtDb(b.gain);
 el('rzEqQ').value=String(b.q);
 el('rzEqQVal').textContent='Q '+b.q.toFixed(1);
 var bo=el('rzEqBandOn');
 bo.setAttribute('aria-pressed',b.on?'true':'false');
 bo.textContent=b.on?'النطاق يعمل':'النطاق متجاوز';
 var et=el('rzEqToggle');
 et.setAttribute('aria-pressed',state.eqOn?'true':'false');
 et.textContent=state.eqOn?'EQ يعمل':'EQ متجاوز';
 var dt=el('rzDynToggle');
 dt.setAttribute('aria-pressed',state.dynOn?'true':'false');
 dt.textContent=state.dynOn?'Dynamics تعمل'
  :'Dynamics متجاوزة';
 [['rzDynCompToggle',state.comp.on,'يعمل','متجاوز'],
  ['rzDynGateToggle',state.gate.on,'تعمل','متجاوزة'],
  ['rzDynLimiterToggle',state.limiter.on,'يعمل','متجاوز']]
 .forEach(function(r){var btn=el(r[0]);
  btn.setAttribute('aria-pressed',r[1]?'true':'false');
  btn.textContent=r[1]?r[2]:r[3]});
 DYN.forEach(function(d){var parts=d[5].split('.'),
   v=state[parts[0]][parts[1]],inp=el(d[0]);
  if(inp)inp.value=String(v);
  var out=el(d[0]+'Val');
  if(out)out.textContent=d[6](v)})}
function commit(){state=L.normalize(state);syncUI();save();
 applyParams()}
/* سحب النقاط: لمس/فأرة عبر Pointer Events + أسهم لوحة مفاتيح */
var svg=el('rzEqSvg'),drag=-1;
function dragTo(ev){var r=svg.getBoundingClientRect
   ?svg.getBoundingClientRect():null;
  if(!r||!r.width||!r.height)return;
  var x=(ev.clientX-r.left)/r.width*320,
   y=(ev.clientY-r.top)/r.height*150;
  state.bands[drag].freq=L.xToFreq(x,320);
  state.bands[drag].gain=L.yToGain(y,150);commit()}
L.NAMES.forEach(function(n,i){
 var p=el('rzEqPoint'+i),chip=el('rzEqBand'+i);
 p.addEventListener('pointerdown',function(ev){
  touch();sel=i;drag=i;
  if(p.setPointerCapture&&ev.pointerId!==undefined)
   try{p.setPointerCapture(ev.pointerId)}catch(_){}
  if(ev.preventDefault)ev.preventDefault();dragTo(ev)});
 p.addEventListener('pointermove',function(ev){
  if(drag===i)dragTo(ev)});
 p.addEventListener('pointerup',function(){drag=-1});
 p.addEventListener('pointercancel',function(){drag=-1});
 p.addEventListener('keydown',function(ev){
  var b=state.bands[i],used=true,step=ev.shiftKey?1.25:1.05;
  if(ev.key==='ArrowRight')b.freq=L.clampFreq(b.freq*step);
  else if(ev.key==='ArrowLeft')b.freq=L.clampFreq(b.freq/step);
  else if(ev.key==='ArrowUp')b.gain=L.clampGain(b.gain+0.5);
  else if(ev.key==='ArrowDown')b.gain=L.clampGain(b.gain-0.5);
  else if(ev.key==='Home')b.gain=0;
  else used=false;
  if(used){touch();sel=i;
   if(ev.preventDefault)ev.preventDefault();commit()}});
 chip.addEventListener('click',function(){sel=i;syncUI()});
 chip.addEventListener('dblclick',function(){touch();sel=i;
  state.bands[i].on=!state.bands[i].on;commit()})});
el('rzEqFreq').addEventListener('input',function(){touch();
 state.bands[sel].freq=L.xToFreq(
  parseFloat(el('rzEqFreq').value)/1000*320,320);commit()});
el('rzEqGain').addEventListener('input',function(){touch();
 state.bands[sel].gain=L.clampGain(el('rzEqGain').value);
 commit()});
el('rzEqQ').addEventListener('input',function(){touch();
 state.bands[sel].q=L.clampQ(el('rzEqQ').value);commit()});
el('rzEqBandOn').addEventListener('click',function(){touch();
 state.bands[sel].on=!state.bands[sel].on;commit()});
el('rzEqToggle').addEventListener('click',function(){touch();
 state.eqOn=!state.eqOn;commit()});
el('rzDynToggle').addEventListener('click',function(){touch();
 state.dynOn=!state.dynOn;commit()});
[['rzEqPresetFlat','flat'],['rzEqPresetNarrator','narrator'],
 ['rzEqPresetHum','hum'],['rzEqPresetWarm','warm']]
.forEach(function(r){
 el(r[0]).addEventListener('click',function(){touch();
  state.bands=L.preset(r[1]);state.eqOn=true;commit()})});
el('rzEqReset').addEventListener('click',function(){touch();
 state.bands.forEach(function(b){b.gain=0;b.on=true});
 state.eqOn=true;commit()});
[['rzDynCompToggle','comp'],['rzDynGateToggle','gate'],
 ['rzDynLimiterToggle','limiter']].forEach(function(r){
 el(r[0]).addEventListener('click',function(){touch();
  state[r[1]].on=!state[r[1]].on;commit()})});
DYN.forEach(function(d){
 el(d[0]).addEventListener('input',function(){touch();
  var parts=d[5].split('.');
  state[parts[0]][parts[1]]=parseFloat(el(d[0]).value);
  commit()})});
el('rzDynReset').addEventListener('click',function(){touch();
 var d=L.defaults();state.comp=d.comp;state.gate=d.gate;
 state.limiter=d.limiter;state.dynOn=true;commit()});
el('rzEqDynExport').addEventListener('click',function(){
 var payload={tool:'Story Nox Fairlight EQ + Dynamics',
  version:1,eq:{on:state.eqOn,bands:state.bands},
  dynamics:{on:state.dynOn,comp:state.comp,gate:state.gate,
   limiter:state.limiter},
  note:'إعدادات معاينة Program المخلوطة فقط؛ '
   +'لا تغيّر التصدير تلقائيًا'};
 try{
  var blob=new Blob([JSON.stringify(payload,null,2)],
   {type:'application/json'});
  var a=document.createElement('a');
  a.href=URL.createObjectURL(blob);
  a.download='story-nox-fairlight-eq-dynamics.json';
  a.click();
  if(URL.revokeObjectURL)URL.revokeObjectURL(a.href);
  setStatus('صُدّرت الإعدادات JSON: '
   +'story-nox-fairlight-eq-dynamics.json');
 }catch(_){
  setStatus('تعذّر تصدير JSON في هذا المتصفح؛ '
   +'الإعدادات محفوظة محليًا كما هي')}});
window.__rzFairlightEqDynState=function(){
 return {state:JSON.parse(JSON.stringify(state)),
  selected:sel,webaudio:!!nodes,
  effectiveDyn:L.effectiveDyn(state),
  response1k:L.responseDb(state,1000)}};
commit();
setStatus('أول تفاعل مع EQ أو Dynamics أو الميكسر يفعّل '
 +'WebAudio ويطبّقها على معاينة Program؛ قبلها محفوظة فقط.');
})();
