
/* __KEYFRAME_EDITOR_PRO__ كي فريم Scale/Rotation/Opacity بغراف
   يحرّك منزلقات الجرافيك القائمة فيركّبها Edit Inspector */
(function(){
"use strict";
var KeyframeEditorLogic={
 PROPS:{scale:{min:50,max:200,def:100,unit:'%',label:'Scale',
   slider:'rzGfxScale'},
  scaleX:{min:10,max:400,def:100,unit:'%',label:'Scale X',
   slider:'rzEi_zoomX'},
  scaleY:{min:10,max:400,def:100,unit:'%',label:'Scale Y',
   slider:'rzEi_zoomY'},
  rotation:{min:-45,max:45,def:0,unit:'deg',label:'Rotation',
   slider:'rzGfxRot'},
  opacity:{min:0,max:100,def:100,unit:'%',label:'Opacity',
   slider:'rzGfxOpacity'},
  positionX:{min:-100,max:100,def:0,unit:'%',label:'Pos X',
   slider:'rzEi_posX'},
  positionY:{min:-100,max:100,def:0,unit:'%',label:'Pos Y',
   slider:'rzEi_posY'},
  cropL:{min:0,max:45,def:0,unit:'%',label:'Crop L',
   slider:'rzEi_cropL'},
  cropR:{min:0,max:45,def:0,unit:'%',label:'Crop R',
   slider:'rzEi_cropR'},
  cropT:{min:0,max:45,def:0,unit:'%',label:'Crop T',
   slider:'rzEi_cropT'},
  cropB:{min:0,max:45,def:0,unit:'%',label:'Crop B',
   slider:'rzEi_cropB'},
  anchorX:{min:0,max:100,def:50,unit:'%',label:'Anchor X',
   slider:'rzEi_anchorX'},
  anchorY:{min:0,max:100,def:50,unit:'%',label:'Anchor Y',
   slider:'rzEi_anchorY'}},
 INTERPS:['linear','hold','easeIn','easeOut','easeInOut'],
 MAX:200,
 clamp:function(v,lo,hi,d){v=parseFloat(v);
  if(!isFinite(v))v=d;return Math.min(hi,Math.max(lo,v))},
 r3:function(v){return Math.round(v*1000)/1000},
 clampVal:function(prop,v){var p=KeyframeEditorLogic.PROPS[prop];
  return KeyframeEditorLogic.r3(
   KeyframeEditorLogic.clamp(v,p.min,p.max,p.def))},
 ease:function(name,u){u=KeyframeEditorLogic.clamp(u,0,1,0);
  if(name==='hold')return u>=1?1:0;
  if(name==='easeIn')return u*u*u;
  if(name==='easeOut')return 1-Math.pow(1-u,3);
  if(name==='easeInOut')return u<.5?4*u*u*u
   :1-Math.pow(-2*u+2,3)/2;
  return u},
 normalizeTrack:function(prop,arr){var L=KeyframeEditorLogic,
   out=[],seen={};
  (Array.isArray(arr)?arr:[]).forEach(function(k){
   if(!k||typeof k!=='object')return;
   var t=parseFloat(k.t);if(!isFinite(t)||t<0)return;
   t=L.r3(Math.min(3600,t));
   var kf={t:t,v:L.clampVal(prop,k.v),
    interp:L.INTERPS.indexOf(k.interp)>=0?k.interp:'linear'};
   if(seen[t]!==undefined)out[seen[t]]=kf;
   else{seen[t]=out.length;out.push(kf)}});
  out.sort(function(a,b){return a.t-b.t});
  return out.slice(0,L.MAX)},
 normalize:function(saved){var L=KeyframeEditorLogic,
   s=(saved&&typeof saved==='object')?saved:{},
   tr=(s.tracks&&typeof s.tracks==='object')?s.tracks:{};
  return {enabled:s.enabled!==false,tracks:{
   scale:L.normalizeTrack('scale',tr.scale),
   scaleX:L.normalizeTrack('scaleX',tr.scaleX),
   scaleY:L.normalizeTrack('scaleY',tr.scaleY),
   rotation:L.normalizeTrack('rotation',tr.rotation),
   opacity:L.normalizeTrack('opacity',tr.opacity),
   positionX:L.normalizeTrack('positionX',tr.positionX),
   positionY:L.normalizeTrack('positionY',tr.positionY),
   cropL:L.normalizeTrack('cropL',tr.cropL),
   cropR:L.normalizeTrack('cropR',tr.cropR),
   cropT:L.normalizeTrack('cropT',tr.cropT),
   cropB:L.normalizeTrack('cropB',tr.cropB),
   anchorX:L.normalizeTrack('anchorX',tr.anchorX),
   anchorY:L.normalizeTrack('anchorY',tr.anchorY)}}},
 defaults:function(){return KeyframeEditorLogic.normalize(null)},
 upsert:function(state,prop,t,v,interp){var L=KeyframeEditorLogic,
   track=state.tracks[prop];
  t=L.r3(L.clamp(t,0,3600,0));
  for(var i=0;i<track.length;i++)
   if(track[i].t===t){track[i].v=L.clampVal(prop,v);
    if(L.INTERPS.indexOf(interp)>=0)track[i].interp=interp;
    return {index:i,added:false,full:false}}
  if(track.length>=L.MAX)
   return {index:-1,added:false,full:true};
  track.push({t:t,v:L.clampVal(prop,v),
   interp:L.INTERPS.indexOf(interp)>=0?interp:'linear'});
  track.sort(function(a,b){return a.t-b.t});
  for(var j=0;j<track.length;j++)
   if(track[j].t===t)return {index:j,added:true,full:false};
  return {index:-1,added:true,full:false}},
 removeAt:function(state,prop,t){var L=KeyframeEditorLogic,
   track=state.tracks[prop];t=L.r3(parseFloat(t));
  for(var i=0;i<track.length;i++)
   if(track[i].t===t){track.splice(i,1);return true}
  return false},
 /* TINY17: تنقّل/حذف عبر كل المسارات (13 خاصية) منطق نقي */
 allStep:function(state,t,dir){var L=KeyframeEditorLogic,
   byT={},best=null;
  Object.keys(L.PROPS).forEach(function(p){
   (state.tracks[p]||[]).forEach(function(k){
    (byT[k.t]=byT[k.t]||[]).push(p)})});
  Object.keys(byT).forEach(function(key){
   var kt=parseFloat(key);
   if(dir<0&&kt<t-0.001&&(best===null||kt>best))best=kt;
   if(dir>0&&kt>t+0.001&&(best===null||kt<best))best=kt});
  if(best===null)return {found:false,t:null,count:0,props:[]};
  return {found:true,t:best,count:byT[best].length,
   props:byT[best].slice()}},
 removeNear:function(state,t,tol){var L=KeyframeEditorLogic,
   removed=0,props=[];
  tol=tol===undefined?0.021:tol;
  Object.keys(L.PROPS).forEach(function(p){
   var before=(state.tracks[p]||[]).length;
   state.tracks[p]=(state.tracks[p]||[]).filter(function(k){
    return Math.abs(k.t-t)>tol});
   var n=before-state.tracks[p].length;
   if(n>0){removed+=n;props.push(p)}});
  return {removed:removed,props:props,t:L.r3(t),tol:tol}},
 /* TINY21: مسار حركة Position على المعاينة: نقاط موحّدة من
    مساري X/Y (القيمة الناقصة مستوفاة بنفس valueAt/interp
    المحرر)، وسحب نقطة يكتب المحورين معًا عند زمنها نفسه
    فينشئ المحور الناقص بقيمته المستوفاة بدل قفزة، ويحفظ
    interp القائم، ويمتنع كليًا إن امتلأ مسار (لا نصف كتابة) */
 positionPoints:function(state){var L=KeyframeEditorLogic,
   tx=state.tracks.positionX||[],ty=state.tracks.positionY||[],
   seen={},times=[];
  tx.concat(ty).forEach(function(k){
   if(seen[k.t]===undefined){seen[k.t]=1;times.push(k.t)}});
  times.sort(function(a,b){return a-b});
  return times.map(function(t){return {t:t,
   posX:tx.length?L.valueAt(tx,t):0,
   posY:ty.length?L.valueAt(ty,t):0,
   hasX:tx.some(function(k){return k.t===t}),
   hasY:ty.some(function(k){return k.t===t})}})},
 movePosition:function(state,t,x,y){var L=KeyframeEditorLogic;
  t=L.r3(L.clamp(t,0,3600,0));
  var tx=state.tracks.positionX,ty=state.tracks.positionY,
   hasX=tx.some(function(k){return k.t===t}),
   hasY=ty.some(function(k){return k.t===t});
  if((!hasX&&tx.length>=L.MAX)||(!hasY&&ty.length>=L.MAX))
   return {t:t,full:true,addedX:false,addedY:false,
    posX:L.clampVal('positionX',x),
    posY:L.clampVal('positionY',y)};
  var rx=L.upsert(state,'positionX',t,x),
   ry=L.upsert(state,'positionY',t,y);
  return {t:t,full:false,addedX:rx.added,addedY:ry.added,
   posX:tx[rx.index].v,posY:ty[ry.index].v}},
 removePosition:function(state,t){var L=KeyframeEditorLogic;
  return {t:L.r3(parseFloat(t)),
   removedX:L.removeAt(state,'positionX',t),
   removedY:L.removeAt(state,'positionY',t)}},
 nearest:function(track,t){var best=-1,bd=1e9;
  track.forEach(function(k,i){var d=Math.abs(k.t-t);
   if(d<bd){bd=d;best=i}});
  return best},
 valueAt:function(track,t){var L=KeyframeEditorLogic;
  if(!track.length)return null;
  if(t<=track[0].t)return track[0].v;
  var last=track[track.length-1];
  if(t>=last.t)return last.v;
  for(var i=0;i<track.length-1;i++){
   var a=track[i],b=track[i+1];
   if(t>=a.t&&t<=b.t){var u=(t-a.t)/Math.max(.000001,b.t-a.t);
    return L.r3(a.v+(b.v-a.v)*L.ease(a.interp,u))}}
  return last.v},
 preset:function(name,t0){var L=KeyframeEditorLogic;
  t0=L.r3(L.clamp(t0,0,3600,0));
  function K(dt,v,interp){return {t:L.r3(t0+dt),v:v,
   interp:interp||'linear'}}
  if(name==='fadeIn')return {prop:'opacity',track:
   L.normalizeTrack('opacity',[K(0,10,'easeOut'),K(.5,100)])};
  if(name==='fadeOut')return {prop:'opacity',track:
   L.normalizeTrack('opacity',[K(0,100,'easeIn'),K(.5,10)])};
  if(name==='punch')return {prop:'scale',track:
   L.normalizeTrack('scale',[K(0,100,'easeOut'),
    K(.18,112,'easeInOut'),K(.55,100)])};
  if(name==='push')return {prop:'scale',track:
   L.normalizeTrack('scale',[K(0,100,'easeInOut'),K(4,108)])};
  if(name==='shake'){var pts=[K(0,0,'linear')],i;
   for(i=1;i<=8;i++)pts.push(K(i*.07,
    (i%2?1:-1)*L.r3(1.2*(1-i/9)),'linear'));
   pts.push(K(.63,0));
   return {prop:'rotation',
    track:L.normalizeTrack('rotation',pts)}}
  return null},
 count:function(state){var n=0;
  Object.keys(KeyframeEditorLogic.PROPS).forEach(function(p){
   n+=(state.tracks[p]||[]).length});return n},
 summary:function(state){var t=state.tracks;
  function n(p){return (t[p]||[]).length}
  return 'KF scale:'+n('scale')+' scaleX:'+n('scaleX')
  +' scaleY:'+n('scaleY')+' rotation:'+n('rotation')
  +' opacity:'+n('opacity')+' pos:'+n('positionX')+'/'
  +n('positionY')+' crop:'+n('cropL')+'/'+n('cropR')+'/'
  +n('cropT')+'/'+n('cropB')+' anchor:'+n('anchorX')+'/'
  +n('anchorY')+' '+(state.enabled?'ON':'BYPASS')},
 exportObj:function(state,clip){var L=KeyframeEditorLogic;
  return {tool:'Story Nox Keyframe Editor',clip:clip,
   previewOnly:true,enabled:state.enabled,
   timeBase:'clip-relative seconds',
   tracks:JSON.parse(JSON.stringify(state.tracks))}}};
window.__rzKeyframeLogic=KeyframeEditorLogic;
var L=KeyframeEditorLogic,LS='storynox.keyframes.v1';
var host=el('rzGfxInspector'),vid=el('vid');
if(!host||!vid)return;
var pro=document.createElement('div');pro.id='rzKeyframePro';
pro.innerHTML='<b>Keyframes — محرر كي فريم وغراف</b>'
 +'<small>حرّك المؤشر ثم ◆ لإضافة كي فريم بقيمة المنزلق '
 +'الحالية، واسحب النقاط في الغراف، واختر الاستيفاء لكل '
 +'مقطع. Presets: Fade وPunch Zoom وSlow Push وShake خفيف.</small>'
 +'<div id="rzKfClip"></div>'
 +'<div class="rzKfBar" id="rzKfProps"></div>'
 +'<canvas id="rzKfGraph" width="560" height="220" '
 +'aria-label="غراف الكي فريم"></canvas>'
 +'<div id="rzKfChips"></div>'
 +'<div class="rzKfBar">'
 +'<button type="button" id="rzKfAdd">◆ كي فريم عند المؤشر</button>'
 +'<button type="button" id="rzKfDelete">حذف المحدد</button>'
 +'<button type="button" id="rzKfPrev">⏮ السابق</button>'
 +'<button type="button" id="rzKfNext">التالي ⏭</button></div>'
 +'<div class="rzKfBar"><label>Interp</label>'
 +'<select id="rzKfInterp" aria-label="استيفاء المقطع">'
 +L.INTERPS.map(function(x){return '<option value="'+x+'">'
  +x+'</option>'}).join('')+'</select>'
 +'<label>t</label><input type="number" id="rzKfTime" '
 +'step="0.01" min="0" aria-label="وقت الكي فريم بالثواني">'
 +'<label>v</label><input type="number" id="rzKfVal" '
 +'step="0.1" aria-label="قيمة الكي فريم"></div>'
 +'<div class="rzKfBar" id="rzKfPresets"></div>'
 +'<div class="rzKfBar">'
 +'<label><input type="checkbox" id="rzKfEnabled" checked> '
 +'تفعيل الحركة</label>'
 +'<button type="button" id="rzKfClear">مسح مسار الخاصية</button>'
 +'<button type="button" id="rzKfExport">تصدير JSON</button></div>'
 +'<textarea id="rzKfOut" readonly '
 +'aria-label="JSON المصدّر من محرر الكي فريم"></textarea>'
 +'<div id="rzKfStatus" aria-live="polite"></div>'
 +'<div id="rzKfNote">الحد المعلن: معاينة Program حية فقط — '
 +'لا تغيّر التصدير تلقائيًا، وJSON للمراجعة والتطبيق اليدوي. '
 +'الحركة على Scale/Rotation/Opacity عبر منزلقات الجرافيك '
 +'القائمة وScale X/Y عبر Zoom X/Y في Inspector (الفعّال '
 +'ScaleX×Scale/100 وScaleY×Scale/100، فمسار scale القديم '
 +'وحده يعمل كما كان بلا فقد ومعهما لا يضيع تباين X/Y) '
 +'وPosition/Crop/Anchor عبر حقول Edit Inspector '
 +'القائمة، مركّبة مع Fusion. مقابض Crop ونقطة Anchor في '
 +'التحكم المباشر تكتب مساراتها عند ◆/Auto-Key، والإطار '
 +'والمقابض تعكس الاستيفاء عند التشغيل والتنقل. '
 +'الأزمنة نسبية لبداية الكليب المحدد. تحريك '
 +'منزلق خاصية لها كي فريم يكتب Auto-Key عند المؤشر؛ '
 +'أوقف «تفعيل الحركة» للتحكم اليدوي الكامل.</div>';
host.appendChild(pro);
var states={};
try{var saved=JSON.parse(localStorage.getItem(LS)||'null');
 if(saved&&saved.states)states=saved.states}catch(_){}
function clipKey(){return (typeof SEL!=='undefined'&&SEL&&SEL.id)
 ?String(SEL.id):'program'}
var curKey=clipKey(),prop='scale',selIdx=-1,applyingKf=false;
var state=L.normalize(states[curKey]);
function save(){states[curKey]=state;
 try{localStorage.setItem(LS,JSON.stringify({states:states}))}
 catch(_){}}
function clipStart(){return (typeof SEL!=='undefined'&&SEL
 &&isFinite(SEL.start))?SEL.start:0}
function clipDur(){if(typeof SEL!=='undefined'&&SEL
  &&isFinite(SEL.end)&&SEL.end>SEL.start)
  return SEL.end-SEL.start;
 return (vid.duration&&isFinite(vid.duration))?vid.duration:10}
function relTime(){return L.r3(Math.max(0,
 (vid.currentTime||0)-clipStart()))}
function sliderOf(p){return el(L.PROPS[p].slider)}
Object.keys(L.PROPS).forEach(function(p){
 var s=sliderOf(p);if(s)s.step='0.1'});
function applyAt(){if(!state.enabled
  ||window.__rzDmKfBatch)return;
 var t=relTime();
 /* ربط Zoom في Inspector لا يدهس تباين scaleX/Y المستوفى */
 if(state.tracks.scaleX.length||state.tracks.scaleY.length)
  window.__rzKfUnlink=true;
 try{Object.keys(L.PROPS).forEach(function(p){
  var track=state.tracks[p];if(!track.length)return;
  var v=L.valueAt(track,t),s=sliderOf(p);if(!s)return;
  if(Math.abs(parseFloat(s.value)-v)>0.01){
   applyingKf=true;s.value=String(v);
   try{s.dispatchEvent(new Event('input',{bubbles:true}))}
   catch(_){try{var ev=document.createEvent('Event');
    ev.initEvent('input',true,false);s.dispatchEvent(ev)}
    catch(__){}}
   applyingKf=false}})}
 finally{window.__rzKfUnlink=false}}
function status(msg){el('rzKfStatus').textContent=msg
 ||(L.summary(state)+' @'+relTime()+'s clip:'+curKey)}
function drawGraph(){var cv=el('rzKfGraph');if(!cv)return;
 var ctx=null;try{ctx=cv.getContext&&cv.getContext('2d')}
 catch(_){ctx=null}
 if(!ctx||!ctx.clearRect)return;
 var W=cv.width,H=cv.height,p=L.PROPS[prop],dur=Math.max(1,clipDur()),
  pad=(p.max-p.min)*.08,lo=p.min-pad,hi=p.max+pad;
 function X(t){return 8+(W-16)*Math.min(1,t/dur)}
 function Y(v){return H-8-(H-16)*(v-lo)/(hi-lo)}
 ctx.clearRect(0,0,W,H);
 ctx.strokeStyle='rgba(148,163,199,.25)';ctx.lineWidth=1;
 ctx.beginPath();ctx.moveTo(8,Y(p.def));ctx.lineTo(W-8,Y(p.def));
 ctx.stroke();
 var track=state.tracks[prop];
 if(track.length){ctx.strokeStyle='#ffd479';ctx.lineWidth=2;
  ctx.beginPath();
  for(var i=0;i<=90;i++){var t=dur*i/90,
    v=L.valueAt(track,t);
   if(i===0)ctx.moveTo(X(t),Y(v));else ctx.lineTo(X(t),Y(v))}
  ctx.stroke();
  track.forEach(function(k,i){
   ctx.fillStyle=i===selIdx?'#ff2e3e':'#ffd479';
   ctx.beginPath();ctx.arc(X(k.t),Y(k.v),i===selIdx?6:4.5,
    0,6.2832);ctx.fill()})}
 ctx.strokeStyle='#ff2e3e';ctx.lineWidth=1.5;
 ctx.beginPath();ctx.moveTo(X(relTime()),4);
 ctx.lineTo(X(relTime()),H-4);ctx.stroke()}
function renderChips(){var host2=el('rzKfChips');
 host2.innerHTML='';
 state.tracks[prop].forEach(function(k,i){
  var b=document.createElement('button');b.type='button';
  b.textContent='◆ '+k.t+'s '+k.v+L.PROPS[prop].unit;
  b.setAttribute('aria-pressed',i===selIdx?'true':'false');
  b.setAttribute('data-rz-kf-chip',String(i));
  b.addEventListener('click',function(){selectKf(i,true)});
  host2.appendChild(b)})}
function renderProps(){var host2=el('rzKfProps');
 host2.innerHTML='';
 Object.keys(L.PROPS).forEach(function(p){
  var b=document.createElement('button');b.type='button';
  b.textContent=L.PROPS[p].label+' ('+state.tracks[p].length+')';
  b.setAttribute('aria-pressed',p===prop?'true':'false');
  b.setAttribute('data-rz-kf-prop',p);
  b.addEventListener('click',function(){prop=p;selIdx=-1;
   render()});
  host2.appendChild(b)})}
function render(){renderProps();renderChips();drawGraph();
 el('rzKfEnabled').checked=state.enabled;
 el('rzKfClip').textContent='Clip: '+curKey+' · '+prop;
 var k=state.tracks[prop][selIdx];
 if(k){el('rzKfTime').value=String(k.t);
  el('rzKfVal').value=String(k.v);
  el('rzKfInterp').value=k.interp}
 status()}
function commit(){save();render();applyAt()}
function selectKf(i,seek){selIdx=i;
 var k=state.tracks[prop][i];
 if(k&&seek)vid.currentTime=clipStart()+k.t;
 render();applyAt()}
el('rzKfAdd').addEventListener('click',function(){
 var s=sliderOf(prop),v=s?parseFloat(s.value):L.PROPS[prop].def;
 var r=L.upsert(state,prop,relTime(),v,el('rzKfInterp').value);
 if(r.full){status('KF track full (max '+L.MAX+') — '
  +'احذف كي فريم أولًا');return}
 selIdx=r.index;commit();
 status((r.added?'added ':'updated ')+prop+' ◆ @'
  +relTime()+'s = '+v+L.PROPS[prop].unit+' · '+L.summary(state))});
el('rzKfDelete').addEventListener('click',function(){
 var track=state.tracks[prop];
 var i=selIdx>=0?selIdx:L.nearest(track,relTime());
 if(i<0||!track[i]){status('no keyframe to delete in '+prop);
  return}
 var t=track[i].t;L.removeAt(state,prop,t);selIdx=-1;commit();
 status('deleted '+prop+' ◆ @'+t+'s · '+L.summary(state))});
function stepKf(dir){var track=state.tracks[prop],t=relTime(),
  cand=-1;
 track.forEach(function(k,i){
  if(dir<0&&k.t<t-0.001&&(cand<0||k.t>track[cand].t))cand=i;
  if(dir>0&&k.t>t+0.001&&(cand<0||k.t<track[cand].t))cand=i});
 if(cand<0){status(dir<0?'no earlier keyframe in '+prop
   :'no later keyframe in '+prop);return}
 selectKf(cand,true);
 status(prop+' ◆ @'+track[cand].t+'s = '+track[cand].v
  +L.PROPS[prop].unit)}
el('rzKfPrev').addEventListener('click',function(){stepKf(-1)});
el('rzKfNext').addEventListener('click',function(){stepKf(1)});
el('rzKfInterp').addEventListener('change',function(){
 var k=state.tracks[prop][selIdx];
 if(k){k.interp=el('rzKfInterp').value;commit();
  status(prop+' ◆ @'+k.t+'s interp='+k.interp)}
 else status('interp for next keyframe: '
  +el('rzKfInterp').value)});
function editSelected(field,val){var k=state.tracks[prop][selIdx];
 if(!k){status('select a keyframe first');render();return}
 if(field==='t'){var old=k.t;
  L.removeAt(state,prop,old);
  var r=L.upsert(state,prop,val,k.v,k.interp);selIdx=r.index}
 else k.v=L.clampVal(prop,val);
 commit()}
el('rzKfTime').addEventListener('change',function(){
 editSelected('t',parseFloat(el('rzKfTime').value))});
el('rzKfVal').addEventListener('change',function(){
 editSelected('v',parseFloat(el('rzKfVal').value))});
[['fadeIn','Fade In'],['fadeOut','Fade Out'],
 ['punch','Punch Zoom'],['push','Slow Push'],
 ['shake','Shake خفيف']].forEach(function(pr){
 var b=document.createElement('button');b.type='button';
 b.textContent=pr[1];b.setAttribute('data-rz-kf-preset',pr[0]);
 b.addEventListener('click',function(){
  var made=L.preset(pr[0],relTime());if(!made)return;
  state.tracks[made.prop]=made.track;state.enabled=true;
  prop=made.prop;selIdx=0;commit();
  status('preset '+pr[0]+' replaced '+made.prop+' track ('
   +made.track.length+' ◆) @'+relTime()+'s · '
   +L.summary(state))});
 el('rzKfPresets').appendChild(b)});
el('rzKfEnabled').addEventListener('change',function(){
 state.enabled=!!el('rzKfEnabled').checked;commit();
 status(state.enabled?'keyframes ON — '+L.summary(state)
  :'keyframes BYPASS — تحكم يدوي بالمنزلقات')});
el('rzKfClear').addEventListener('click',function(){
 state.tracks[prop]=[];selIdx=-1;commit();
 status('cleared '+prop+' track · '+L.summary(state))});
el('rzKfExport').addEventListener('click',function(){
 var txt=JSON.stringify(L.exportObj(state,curKey),null,1);
 var out=el('rzKfOut');out.value=txt;out.style.display='block';
 try{if(typeof Blob!=='undefined'&&window.URL
   &&URL.createObjectURL){
  var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([txt],
   {type:'application/json'}));
  a.download='keyframes-'+curKey+'.json';a.click()}}catch(_){}
 status('JSON keyframes للكليب '+curKey
  +' — معاينة فقط، لا يغيّر التصدير تلقائيًا');
 if(typeof show==='function')show('صُدّر JSON كي فريم للكليب '
  +curKey)});
/* سحب نقاط الغراف: قرب نقطة = سحبها، غير ذلك انتقال بالمؤشر */
var dragIdx=-1;
function graphPos(ev){var cv=el('rzKfGraph'),
  rect=cv.getBoundingClientRect?cv.getBoundingClientRect():null,
  rw=rect&&rect.width?rect.width:cv.width,
  rh=rect&&rect.height?rect.height:cv.height,
  x=(ev.clientX-(rect?rect.left:0))*cv.width/rw,
  y=(ev.clientY-(rect?rect.top:0))*cv.height/rh,
  p=L.PROPS[prop],dur=Math.max(1,clipDur()),
  pad=(p.max-p.min)*.08,lo=p.min-pad,hi=p.max+pad;
 return {x:x,y:y,
  t:L.r3(Math.max(0,Math.min(dur,(x-8)/(cv.width-16)*dur))),
  v:L.clampVal(prop,lo+(1-(y-8)/(cv.height-16))*(hi-lo))}}
function graphXY(k){var cv=el('rzKfGraph'),p=L.PROPS[prop],
  dur=Math.max(1,clipDur()),pad=(p.max-p.min)*.08,
  lo=p.min-pad,hi=p.max+pad;
 return {x:8+(cv.width-16)*Math.min(1,k.t/dur),
  y:cv.height-8-(cv.height-16)*(k.v-lo)/(hi-lo)}}
el('rzKfGraph').addEventListener('pointerdown',function(ev){
 var pos=graphPos(ev),track=state.tracks[prop],best=-1,bd=14;
 track.forEach(function(k,i){var xy=graphXY(k),
  d=Math.sqrt(Math.pow(xy.x-pos.x,2)+Math.pow(xy.y-pos.y,2));
  if(d<bd){bd=d;best=i}});
 if(best>=0){dragIdx=best;selIdx=best;render()}
 else{vid.currentTime=clipStart()+pos.t;applyAt();drawGraph();
  status('playhead @'+pos.t+'s (clip-relative)')}});
el('rzKfGraph').addEventListener('pointermove',function(ev){
 if(dragIdx<0)return;var pos=graphPos(ev),
  k=state.tracks[prop][dragIdx];if(!k){dragIdx=-1;return}
 var interp=k.interp;L.removeAt(state,prop,k.t);
 var r=L.upsert(state,prop,pos.t,pos.v,interp);
 selIdx=r.index;dragIdx=r.index;save();render();applyAt()});
el('rzKfGraph').addEventListener('pointerup',function(){
 if(dragIdx>=0){var k=state.tracks[prop][dragIdx];
  if(k)status(prop+' ◆ moved to @'+k.t+'s = '+k.v
   +L.PROPS[prop].unit)}
 dragIdx=-1});
/* Auto-Key: تحريك منزلق خاصية متحركة يكتب عند المؤشر،
   وإطلاقنا الداخلي محروس فلا يكتب فوق المنحنى */
Object.keys(L.PROPS).forEach(function(p){
 var s=sliderOf(p);if(!s)return;
 s.addEventListener('input',function(){
  if(applyingKf||window.__rzDmDragging||!state.enabled
   ||!state.tracks[p].length)return;
  var r=L.upsert(state,p,relTime(),parseFloat(s.value));
  /* Zoom مربوط: المحور الآخر تغيّر بلا input فيُكتب مساره معه */
  var pair=p==='scaleX'?'scaleY':p==='scaleY'?'scaleX':null;
  if(pair&&state.tracks[pair].length){
   var ps=sliderOf(pair);
   if(ps)L.upsert(state,pair,relTime(),parseFloat(ps.value))}
  if(p===prop)selIdx=r.index;
  save();renderProps();renderChips();drawGraph();
  status('auto-key '+p+' ◆ @'+relTime()+'s = '+s.value
   +L.PROPS[p].unit)})});
['timeupdate','seeked','play'].forEach(function(type){
 vid.addEventListener(type,function(){applyAt();drawGraph()})});
/* TINY17: واجهة صغيرة من المحرر نفسه لشريط المعاينة: تعمل على
   state الداخلية نفسها ثم save/render/applyAt، فلا حالة قديمة
   تعيد كي فريم محذوفًا عند tick/applyAt التالي */
function stepAllKf(dir){var r=L.allStep(state,relTime(),dir);
 if(!r.found){status(dir<0
   ?'no earlier keyframe across all tracks @'+relTime()+'s'
   :'no later keyframe across all tracks @'+relTime()+'s');
  return r}
 vid.currentTime=clipStart()+r.t;
 selIdx=-1;
 state.tracks[prop].forEach(function(k,i){
  if(k.t===r.t)selIdx=i});
 render();applyAt();
 status('◆كل @'+r.t+'s · '+r.count+' خاصية: '
  +r.props.join('/'));
 return r}
function deleteAllAtPlayhead(){
 var r=L.removeNear(state,relTime(),0.021);
 if(!r.removed){status('no keyframe at playhead @'+r.t
   +'s within ±0.021s across all tracks — nothing deleted');
  return r}
 selIdx=-1;commit();
 status('deleted '+r.removed+' keyframe(s) @'+r.t+'s · '
  +r.props.length+' خاصية: '+r.props.join('/')
  +' · '+L.summary(state));
 return r}
window.__rzKeyframeAll={step:stepAllKf,
 deleteAt:deleteAllAtPlayhead};
/* TINY21: مسار الحركة من المعاينة يعمل على state الداخلية
   نفسها ثم commit (save/render/applyAt) فلا حالة قديمة تدهس
   نقطة محرّكة عند tick التالي، وapplyAt يحدّث Inspector
   بالاستيفاء الجديد عند المؤشر إن تأثر */
window.__rzKeyframePosition={
 points:function(){return L.positionPoints(state)},
 move:function(t,x,y){var r=L.movePosition(state,t,x,y);
  if(r.full){status('◆ مسار ممتلئ ('+L.MAX+') عند @'+r.t
   +'s — لم يُكتب محور واحد دون الآخر');return r}
  prop='positionX';selIdx=-1;
  state.tracks.positionX.forEach(function(k,i){
   if(k.t===r.t)selIdx=i});
  commit();
  status('◆ مسار @'+r.t+'s = '+r.posX+'/'+r.posY
   +'% Position'+(r.addedX||r.addedY
    ?' (أُنشئ المحور الناقص بقيمته المستوفاة)':''));
  return r},
 remove:function(t){var r=L.removePosition(state,t);
  if(r.removedX||r.removedY){selIdx=-1;commit();
   status('حُذفت نقطة مسار Position @'+r.t+'s (X/Y معًا)')}
  return r}};
window.__rzKeyframeState=function(){
 return {clip:curKey,prop:prop,selIdx:selIdx,
  state:JSON.parse(JSON.stringify(state)),
  relTime:relTime(),
  sliders:{scale:sliderOf('scale')?sliderOf('scale').value:null,
  scaleX:sliderOf('scaleX')?sliderOf('scaleX').value:null,
  scaleY:sliderOf('scaleY')?sliderOf('scaleY').value:null,
   rotation:sliderOf('rotation')
    ?sliderOf('rotation').value:null,
   opacity:sliderOf('opacity')
    ?sliderOf('opacity').value:null,
   positionX:sliderOf('positionX')
    ?sliderOf('positionX').value:null,
   positionY:sliderOf('positionY')
    ?sliderOf('positionY').value:null,
   cropL:sliderOf('cropL')?sliderOf('cropL').value:null,
   cropR:sliderOf('cropR')?sliderOf('cropR').value:null,
   cropT:sliderOf('cropT')?sliderOf('cropT').value:null,
   cropB:sliderOf('cropB')?sliderOf('cropB').value:null,
   anchorX:sliderOf('anchorX')
    ?sliderOf('anchorX').value:null,
   anchorY:sliderOf('anchorY')
    ?sliderOf('anchorY').value:null},
  status:el('rzKfStatus').textContent,
  clipLabel:el('rzKfClip').textContent}};
render();applyAt();
function tick(){var k=clipKey();
 if(k!==curKey){states[curKey]=state;curKey=k;
  state=L.normalize(states[curKey]);selIdx=-1;render()}
 applyAt()}
setInterval(tick,120);
if(typeof requestAnimationFrame==='function'){
 var rafLoop=function(){if(vid&&!vid.paused)applyAt();
  requestAnimationFrame(rafLoop)};
 requestAnimationFrame(rafLoop)}
})();
