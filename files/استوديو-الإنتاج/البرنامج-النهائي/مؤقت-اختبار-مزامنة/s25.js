
/* __QUALIFIER_HSL__ Qualifier HSL: اختيار وتصحيح للمعاينة */
(function(){
"use strict";
var QualifierLogic={
 r4:function(v){return Math.round(v*10000)/10000},
 clamp:function(v,lo,hi){v=parseFloat(v);
  if(!isFinite(v))return lo;
  return Math.min(hi,Math.max(lo,v))},
 defaults:function(){return {enabled:false,highlight:false,
  invert:false,hueCenter:20,hueWidth:60,hueSoft:25,
  satLo:10,satHi:100,lumLo:0,lumHi:100,
  hueShift:0,satGain:0,lumGain:0}},
 normalize:function(saved){var L=QualifierLogic,
  d=L.defaults(),o={},s=saved||{};
  o.enabled=!!s.enabled;o.highlight=!!s.highlight;
  o.invert=!!s.invert;
  o.hueCenter=Math.round(((L.clamp(s.hueCenter,0,360)
   %360)+360)%360);
  if(s.hueCenter===undefined)o.hueCenter=d.hueCenter;
  o.hueWidth=Math.round(L.clamp(
   s.hueWidth===undefined?d.hueWidth:s.hueWidth,0,360));
  o.hueSoft=Math.round(L.clamp(
   s.hueSoft===undefined?d.hueSoft:s.hueSoft,0,180));
  o.satLo=Math.round(L.clamp(
   s.satLo===undefined?d.satLo:s.satLo,0,100));
  o.satHi=Math.round(L.clamp(
   s.satHi===undefined?d.satHi:s.satHi,0,100));
  o.lumLo=Math.round(L.clamp(
   s.lumLo===undefined?d.lumLo:s.lumLo,0,100));
  o.lumHi=Math.round(L.clamp(
   s.lumHi===undefined?d.lumHi:s.lumHi,0,100));
  if(o.satLo>o.satHi){var t=o.satLo;o.satLo=o.satHi;o.satHi=t}
  if(o.lumLo>o.lumHi){var u=o.lumLo;o.lumLo=o.lumHi;o.lumHi=u}
  o.hueShift=Math.round(L.clamp(s.hueShift||0,-180,180));
  o.satGain=Math.round(L.clamp(s.satGain||0,-100,100));
  o.lumGain=Math.round(L.clamp(s.lumGain||0,-50,50));
  return o},
 rgbToHsl:function(r,g,b){r/=255;g/=255;b/=255;
  var mx=Math.max(r,g,b),mn=Math.min(r,g,b),l=(mx+mn)/2,
   d=mx-mn,h=0,s=0;
  if(d>0){s=l>0.5?d/(2-mx-mn):d/(mx+mn);
   if(mx===r)h=((g-b)/d+(g<b?6:0))*60;
   else if(mx===g)h=((b-r)/d+2)*60;
   else h=((r-g)/d+4)*60}
  return {h:QualifierLogic.r4(h),s:QualifierLogic.r4(s),
   l:QualifierLogic.r4(l)}},
 hslToRgb:function(h,s,l){
  h=(((h%360)+360)%360)/360;
  s=QualifierLogic.clamp(s,0,1);l=QualifierLogic.clamp(l,0,1);
  if(s===0){var v=Math.round(l*255);return [v,v,v]}
  var q=l<0.5?l*(1+s):l+s-l*s,p=2*l-q;
  function f(t){if(t<0)t+=1;if(t>1)t-=1;
   if(t<1/6)return p+(q-p)*6*t;
   if(t<1/2)return q;
   if(t<2/3)return p+(q-p)*(2/3-t)*6;
   return p}
  return [Math.round(f(h+1/3)*255),Math.round(f(h)*255),
   Math.round(f(h-1/3)*255)]},
 hueDist:function(a,b){var d=Math.abs(
   (((a-b)%360)+360)%360);return d>180?360-d:d},
 /* وزن نطاق شبه منحرف: 1 داخل [lo,hi] ويهبط خطيًا عبر soft */
 rangeWeight:function(v,lo,hi,soft){var w=1;
  if(v<lo)w=Math.min(w,soft>0?1-(lo-v)/soft:0);
  if(v>hi)w=Math.min(w,soft>0?1-(v-hi)/soft:0);
  return QualifierLogic.r4(
   QualifierLogic.clamp(w,0,1))},
 weight:function(hsl,st){
  return QualifierLogic._weight(hsl,
   QualifierLogic.normalize(st))},
 _weight:function(hsl,st){
  var hw=1;
  if(st.hueWidth<360){var d=QualifierLogic.hueDist(
    hsl.h,st.hueCenter),half=st.hueWidth/2;
   hw=d<=half?1:(st.hueSoft>0
    ?QualifierLogic.clamp(1-(d-half)/st.hueSoft,0,1):0)}
  var w=hw*QualifierLogic.rangeWeight(
    hsl.s,st.satLo/100,st.satHi/100,0.15)
   *QualifierLogic.rangeWeight(
    hsl.l,st.lumLo/100,st.lumHi/100,0.15);
  if(st.invert)w=1-w;
  return QualifierLogic.r4(w)},
 applyPixel:function(r,g,b,st){
  return QualifierLogic._apply(r,g,b,
   QualifierLogic.normalize(st))},
 _apply:function(r,g,b,st){
  var hsl=QualifierLogic.rgbToHsl(r,g,b),
   w=QualifierLogic._weight(hsl,st);
  if(w===0&&!st.highlight)return [r,g,b,0];
  if(w===1&&!st.highlight&&!st.hueShift&&!st.satGain
   &&!st.lumGain)return [r,g,b,1];
  var cor=QualifierLogic.hslToRgb(hsl.h+st.hueShift,
    hsl.s*(1+st.satGain/100),
    hsl.l*(1+st.lumGain/100)),
   base=st.highlight
    ?[Math.round(hsl.l*255),Math.round(hsl.l*255),
      Math.round(hsl.l*255)]:[r,g,b];
  return [Math.round(base[0]+(cor[0]-base[0])*w),
   Math.round(base[1]+(cor[1]-base[1])*w),
   Math.round(base[2]+(cor[2]-base[2])*w),
   w]},
 /* معالجة في المكان لمصفوفة RGBA؛ الألفا لا تُمس */
 process:function(data,st){st=QualifierLogic.normalize(st);
  var count=Math.floor(data.length/4),sel=0,sum=0,i,out;
  for(i=0;i<count;i++){out=QualifierLogic._apply(
    data[i*4],data[i*4+1],data[i*4+2],st);
   data[i*4]=out[0];data[i*4+1]=out[1];data[i*4+2]=out[2];
   sum+=out[3];if(out[3]>0.5)sel++}
  return {count:count,selected:sel,
   meanWeight:count?QualifierLogic.r4(sum/count):0,
   selectedPct:count?QualifierLogic.r4(sel/count*100):0}},
 preset:function(name,st){var o=QualifierLogic.normalize(st);
  var P={reds:{hueCenter:0,hueWidth:50},
   warm:{hueCenter:20,hueWidth:45,satLo:15,satHi:85,
    lumLo:20,lumHi:85},
   greens:{hueCenter:120,hueWidth:70},
   cyans:{hueCenter:190,hueWidth:60},
   blues:{hueCenter:240,hueWidth:70}};
  if(name==='reset'){var en=o.enabled;
   o=QualifierLogic.defaults();o.enabled=en;return o}
  if(P[name]){Object.keys(P[name]).forEach(function(k){
    o[k]=P[name][k]});
   if(!P[name].satLo){o.satLo=10;o.satHi=100;
    o.lumLo=0;o.lumHi=100}
   o.hueSoft=25;o.enabled=true}
  return QualifierLogic.normalize(o)},
 pickState:function(st,r,g,b){var o=QualifierLogic.normalize(st),
   hsl=QualifierLogic.rgbToHsl(r,g,b);
  o.hueCenter=Math.round(hsl.h);o.hueWidth=50;o.hueSoft=25;
  o.satLo=Math.max(0,Math.round(hsl.s*100)-25);
  o.satHi=Math.min(100,Math.round(hsl.s*100)+25);
  o.lumLo=Math.max(0,Math.round(hsl.l*100)-25);
  o.lumHi=Math.min(100,Math.round(hsl.l*100)+25);
  o.enabled=true;return QualifierLogic.normalize(o)},
 /* مستطيل المحتوى الفعلي داخل عنصر object-fit:contain */
 contentRect:function(rw,rh,vw,vh){
  if(!(rw>0&&rh>0&&vw>0&&vh>0))
   return {x:0,y:0,w:0,h:0};
  var sc=Math.min(rw/vw,rh/vh),w=vw*sc,h=vh*sc;
  return {x:QualifierLogic.r4((rw-w)/2),
   y:QualifierLogic.r4((rh-h)/2),
   w:QualifierLogic.r4(w),h:QualifierLogic.r4(h)}},
 sampleSize:function(vw,vh,maxW){
  if(!(vw>0&&vh>0))return {w:0,h:0};
  var w=Math.min(maxW||320,vw);
  return {w:w,h:Math.max(2,Math.round(w*vh/vw))}},
 fmt:function(st,stats){st=QualifierLogic.normalize(st);
  return 'H '+st.hueCenter+'±'+Math.round(st.hueWidth/2)
   +' soft '+st.hueSoft+' | S '+st.satLo+'-'+st.satHi
   +' | L '+st.lumLo+'-'+st.lumHi
   +(stats?' | selected '+stats.selectedPct+'%':'')},
 throttleDue:function(last,now,gap){
  return !last||now-last>=gap}
};
window.__rzQualifier=QualifierLogic;
function el(id){return document.getElementById(id)}
var L=QualifierLogic,LS='storynox.qualifier.v1';
var panel=el('rzColorWheelsSoon'),vid=el('vid'),
 wrap=el('previewWrap');
if(!panel||!vid||!wrap)return;
var saved=null;
try{saved=JSON.parse(localStorage.getItem(LS)||'null')}catch(_){}
var state=L.normalize(saved),picking=false,lastDraw=0,draws=0,
 lastStats=null;
var SLIDERS=[
 ['hueCenter','Hue Center',0,359,'°'],
 ['hueWidth','Hue Width',0,360,'°'],
 ['hueSoft','Hue Soft',0,180,'°'],
 ['satLo','Sat Min',0,100,'%'],['satHi','Sat Max',0,100,'%'],
 ['lumLo','Lum Min',0,100,'%'],['lumHi','Lum Max',0,100,'%'],
 ['hueShift','Hue Shift',-180,180,'°'],
 ['satGain','Sat Gain',-100,100,'%'],
 ['lumGain','Lum Gain',-50,50,'%']];
var box=document.createElement('div');
box.id='rzQualifierPro';
box.innerHTML='<b>Qualifier — اختيار HSL</b>'
 +'<small>اختر نطاق لون بمركز/عرض/نعومة Hue ونطاقي '
 +'Saturation وLuminance، وصحّح داخله فقط؛ اسحب شريط '
 +'الألوان أو حرّك المنزلقات باللمس والفأرة والأسهم، أو '
 +'فعّل Pick وانقر لونًا على Program لالتقاطه.</small>'
 +'<div class="rzQualBar" role="group" '
 +'aria-label="أوضاع Qualifier">'
 +'<button type="button" class="alt" id="rzQualEnable" '
 +'aria-pressed="false">تفعيل</button>'
 +'<button type="button" class="alt" id="rzQualHighlight" '
 +'aria-pressed="false">Highlight</button>'
 +'<button type="button" class="alt" id="rzQualInvert" '
 +'aria-pressed="false">Invert</button>'
 +'<button type="button" class="alt" id="rzQualPick" '
 +'aria-pressed="false">Pick — التقاط لون</button></div>'
 +'<div id="rzQualHueBar" tabindex="0" role="slider" '
 +'aria-label="مركز Hue: اسحب أو استخدم الأسهم" '
 +'aria-valuemin="0" aria-valuemax="359" aria-valuenow="20">'
 +'<span id="rzQualHueWin"></span>'
 +'<span id="rzQualHueMark"></span></div>'
 +'<div class="rzQualGrid">'
 +SLIDERS.map(function(s){
   return '<div class="rzQualRow"><label for="rzQual-'+s[0]
    +'">'+s[1]+'</label><input type="range" id="rzQual-'+s[0]
    +'" min="'+s[2]+'" max="'+s[3]+'" step="1">'
    +'<output id="rzQualVal-'+s[0]+'"></output></div>'
  }).join('')+'</div>'
 +'<div class="rzQualBar" role="group" '
 +'aria-label="نطاقات لون جاهزة">'
 +[['reds','أحمر'],['warm','درجات دافئة'],['greens','أخضر'],
   ['cyans','سماوي'],['blues','أزرق']]
  .map(function(p){return '<button type="button" class="alt" '
   +'data-rz-qual-preset="'+p[0]+'">'+p[1]+'</button>'})
  .join('')
 +'<button type="button" class="alt" id="rzQualReset">'
 +'تصفير</button>'
 +'<button type="button" id="rzQualJson">تصدير JSON</button>'
 +'</div>'
 +'<div id="rzQualNote">حدّ المعاينة: الاختيار والتصحيح '
 +'يُطبَّقان فعليًا على معاينة Program بطبقة Canvas بعرض حتى '
 +'320px فوق الفريم الخام مع نسخ فلتر المنزلقات والعجلات '
 +'والمنحنيات القائم، ولا يغيّران التصدير تلقائيًا؛ الشريط '
 +'السفلي 40px يبقى مكشوفًا لأزرار التشغيل، وJSON المصدّر '
 +'هو طريق التطبيق باعتمادك.</div>'
 +'<div id="rzQualStatus" aria-live="polite"></div>';
var anchor=el('rzCurvesPro');
if(anchor&&anchor.after)anchor.after(box);
else panel.appendChild(box);
var canvas=document.createElement('canvas');
canvas.id='rzQualCanvas';
canvas.setAttribute('aria-hidden','true');
wrap.appendChild(canvas);
var off=document.createElement('canvas');
var status=el('rzQualStatus'),hueBar=el('rzQualHueBar');
function save(){try{localStorage.setItem(LS,
 JSON.stringify(state))}catch(_){}}
function syncUi(){
 [['rzQualEnable',state.enabled],
  ['rzQualHighlight',state.highlight],
  ['rzQualInvert',state.invert],
  ['rzQualPick',picking]].forEach(function(p){
   var b=el(p[0]);
   if(b)b.setAttribute('aria-pressed',p[1]?'true':'false')});
 SLIDERS.forEach(function(s){
  var inp=el('rzQual-'+s[0]),out=el('rzQualVal-'+s[0]);
  if(inp)inp.value=state[s[0]];
  if(out)out.textContent=state[s[0]]+s[4]});
 var mark=el('rzQualHueMark'),win=el('rzQualHueWin');
 if(mark)mark.style.left=(state.hueCenter/360*100)+'%';
 if(win){var half=state.hueWidth/2;
  win.style.left=(Math.max(0,state.hueCenter-half)
   /360*100)+'%';
  win.style.width=(Math.min(360,state.hueWidth)/360*100)+'%'}
 if(hueBar)hueBar.setAttribute('aria-valuenow',
  String(state.hueCenter));
 if(canvas.classList)canvas.classList.toggle(
  'rzQualPicking',picking);
 status.textContent=(state.enabled
  ?(picking?'pick: click a color on Program':'qualifier on')
  :'qualifier off — preview unchanged')
  +' | '+L.fmt(state,lastStats)}
function refresh(force){
 if(!state.enabled){canvas.style.display='none';return}
 var now=Date.now();
 if(!force&&!L.throttleDue(lastDraw,now,120))return;
 if(!(vid.videoWidth>0&&vid.videoHeight>0
      &&vid.readyState>=2)){
  status.textContent='qualifier waiting for Program frame'
   +' | '+L.fmt(state,null);return}
 try{
  var vr=vid.getBoundingClientRect(),
   wr=wrap.getBoundingClientRect(),
   cr=L.contentRect(vr.width,vr.height,
    vid.videoWidth,vid.videoHeight),
   visH=Math.max(10,cr.h-40),frac=visH/cr.h,
   size=L.sampleSize(vid.videoWidth,vid.videoHeight,320),
   ch=Math.max(2,Math.round(size.h*frac));
  canvas.width=size.w;canvas.height=ch;
  off.width=size.w;off.height=ch;
  canvas.style.left=(vr.left-wr.left+cr.x)+'px';
  canvas.style.top=(vr.top-wr.top+cr.y)+'px';
  canvas.style.width=cr.w+'px';
  canvas.style.height=visH+'px';
  canvas.style.display='block';
  canvas.style.filter=vid.style.filter||'';
  var octx=off.getContext('2d'),ctx=canvas.getContext('2d');
  octx.drawImage(vid,0,0,vid.videoWidth,
   vid.videoHeight*frac,0,0,size.w,ch);
  var img=octx.getImageData(0,0,size.w,ch);
  lastStats=L.process(img.data,state);
  ctx.putImageData(img,0,0);
  lastDraw=Date.now();draws++;syncUi();
 }catch(_){
  canvas.style.display='none';
  status.textContent='qualifier frame unreadable in this '
   +'browser; settings saved locally | '+L.fmt(state,null)}}
function commit(){state=L.normalize(state);save();syncUi();
 refresh(true)}
SLIDERS.forEach(function(s){
 var inp=el('rzQual-'+s[0]);
 if(inp)inp.addEventListener('input',function(){
  state[s[0]]=parseFloat(inp.value);
  state.enabled=true;commit()})});
function toggleBtn(id,key){
 var b=el(id);
 if(b)b.addEventListener('click',function(){
  state[key]=!state[key];
  if(key!=='enabled'&&state[key])state.enabled=true;
  commit()})}
toggleBtn('rzQualEnable','enabled');
toggleBtn('rzQualHighlight','highlight');
toggleBtn('rzQualInvert','invert');
var pickBtn=el('rzQualPick');
if(pickBtn)pickBtn.addEventListener('click',function(){
 picking=!picking;
 if(picking)state.enabled=true;
 commit()});
function hueFromEvent(ev){
 var r=hueBar.getBoundingClientRect();
 if(!r||!r.width)return null;
 return Math.round(L.clamp(
  (ev.clientX-r.left)/r.width,0,1)*359)}
var hueDrag=false;
hueBar.addEventListener('pointerdown',function(ev){
 var h=hueFromEvent(ev);if(h===null)return;
 if(ev.preventDefault)ev.preventDefault();
 hueDrag=true;state.hueCenter=h;state.enabled=true;
 if(hueBar.setPointerCapture&&ev.pointerId!==undefined){
  try{hueBar.setPointerCapture(ev.pointerId)}catch(_){}}
 commit()});
hueBar.addEventListener('pointermove',function(ev){
 if(!hueDrag)return;
 var h=hueFromEvent(ev);if(h===null)return;
 state.hueCenter=h;commit()});
hueBar.addEventListener('pointerup',function(){hueDrag=false});
hueBar.addEventListener('pointercancel',function(){
 hueDrag=false});
hueBar.addEventListener('keydown',function(ev){
 var step=ev.shiftKey?10:1,used=true;
 if(ev.key==='ArrowRight')state.hueCenter+=step;
 else if(ev.key==='ArrowLeft')state.hueCenter-=step;
 else if(ev.key==='Home')state.hueCenter=0;
 else if(ev.key==='End')state.hueCenter=359;
 else used=false;
 if(used){if(ev.preventDefault)ev.preventDefault();
  state.enabled=true;commit()}});
canvas.addEventListener('click',function(ev){
 if(!picking)return;
 try{
  var r=canvas.getBoundingClientRect(),
   size=L.sampleSize(vid.videoWidth,vid.videoHeight,320);
  off.width=size.w;off.height=size.h;
  var octx=off.getContext('2d');
  octx.drawImage(vid,0,0,size.w,size.h);
  var x=Math.min(size.w-1,Math.max(0,Math.floor(
    (ev.clientX-r.left)/r.width*size.w))),
   y=Math.min(size.h-1,Math.max(0,Math.floor(
    (ev.clientY-r.top)/r.height*size.h))),
   px=octx.getImageData(x,y,1,1).data;
  state=L.pickState(state,px[0],px[1],px[2]);
  picking=false;commit();
 }catch(_){
  status.textContent='pick failed: frame unreadable; '
   +'settings saved locally'}});
var presetBtns=box.querySelectorAll
 ?box.querySelectorAll('[data-rz-qual-preset]'):[];
Array.prototype.forEach.call(presetBtns,function(b){
 b.addEventListener('click',function(){
  state=L.preset(b.getAttribute('data-rz-qual-preset'),
   state);commit()})});
var resetBtn=el('rzQualReset');
if(resetBtn)resetBtn.addEventListener('click',function(){
 state=L.preset('reset',state);picking=false;commit()});
var jsonBtn=el('rzQualJson');
if(jsonBtn)jsonBtn.addEventListener('click',function(){
 var text=JSON.stringify({tool:'Story Nox Qualifier HSL',
  version:1,qualifier:state,stats:lastStats,
  note:'اختيار HSL للمعاينة محفوظ محليًا؛ لا يغيّر التصدير '
   +'تلقائيًا'},null,2);
 try{
  var blob=new Blob([text],{type:'application/json'});
  var a=document.createElement('a');
  a.href=URL.createObjectURL(blob);
  a.download='story-nox-qualifier.json';a.click();
  if(URL.revokeObjectURL)URL.revokeObjectURL(a.href);
  status.textContent='exported story-nox-qualifier.json | '
   +L.fmt(state,lastStats);
 }catch(_){
  status.textContent='export failed in this browser; '
   +'qualifier saved locally | '+L.fmt(state,lastStats)}});
/* زر Qualifier القائم يبدّل هذه الطبقة بدل الفلتر الثابت الذي
   كان يدهس العجلات/المنحنيات؛ الالتقاط يسبق الـhandler القائم */
var oldBtn=panel.querySelector
 ?panel.querySelector('[data-live="qualifier"]'):null;
if(oldBtn)oldBtn.addEventListener('click',function(ev){
 if(ev.preventDefault)ev.preventDefault();
 if(ev.stopPropagation)ev.stopPropagation();
 state.enabled=!state.enabled;commit();
 var out=panel.querySelector
  ?panel.querySelector('.rzLiveOut'):null;
 if(out)out.textContent='Qualifier HSL '
  +(state.enabled?'مفعّل — اختيار فعلي في البانل أسفله'
   :'مطفأ');
 if(box.scrollIntoView)box.scrollIntoView({block:'nearest'});
},true);
vid.addEventListener('timeupdate',function(){refresh(false)});
['seeked','play','pause','loadeddata'].forEach(function(ev){
 vid.addEventListener(ev,function(){refresh(true)})});
if(window.addEventListener)window.addEventListener('resize',
 function(){refresh(true)});
if(window.MutationObserver&&document.body){
 new MutationObserver(function(){refresh(true)})
  .observe(document.body,{attributes:true,
   attributeFilter:['data-rz-layout-page']})}
window.__rzQualifierState=function(){
 return {state:JSON.parse(JSON.stringify(state)),
  picking:picking,draws:draws,stats:lastStats,
  canvas:canvas.style.display||'',
  filter:canvas.style.filter||'',
  status:status.textContent}};
commit();
})();
