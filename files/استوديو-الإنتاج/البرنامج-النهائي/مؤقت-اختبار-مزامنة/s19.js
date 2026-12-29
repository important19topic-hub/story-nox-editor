
/* __VIEWER_ZOOM__ زوم عارضي Source/Program: Fit/نسب/عجلة/سحب */
(function(){
"use strict";
var ViewerZoomLogic={
 PRESETS:[0.25,0.5,0.75,1,1.5,2],MIN:0.25,MAX:2,
 clampScale:function(s){s=parseFloat(s);
  if(!isFinite(s))return 1;
  return Math.min(2,Math.max(0.25,s))},
 fitState:function(){return {mode:'fit',scale:1,tx:0,ty:0}},
 stateFor:function(v){
  if(v==='fit'||v===null||v===undefined)
   return ViewerZoomLogic.fitState();
  return {mode:'zoom',
   scale:ViewerZoomLogic.clampScale(v),tx:0,ty:0}},
 effScale:function(st){
  return (st&&st.mode==='zoom')
   ?ViewerZoomLogic.clampScale(st.scale):1},
 labelOf:function(st){
  if(!st||st.mode==='fit')return 'Fit';
  return Math.round(
   ViewerZoomLogic.clampScale(st.scale)*100)+'%'},
 presetValue:function(st){
  if(!st||st.mode==='fit')return 'fit';
  var s=ViewerZoomLogic.clampScale(st.scale),P=
   ViewerZoomLogic.PRESETS;
  for(var i=0;i<P.length;i++)
   if(Math.abs(P[i]-s)<0.001)return String(P[i]);
  return 'custom'},
 stepPreset:function(scale,dir){
  var s=ViewerZoomLogic.clampScale(scale),
      P=ViewerZoomLogic.PRESETS,i;
  if(dir>0){for(i=0;i<P.length;i++)
    if(P[i]>s+0.001)return P[i];return 2}
  for(i=P.length-1;i>=0;i--)
   if(P[i]<s-0.001)return P[i];
  return 0.25},
 wheelScale:function(scale,deltaY){
  var s=ViewerZoomLogic.clampScale(scale),d=+deltaY||0;
  if(!d)return s;
  return Math.round(ViewerZoomLogic.clampScale(
   s*Math.exp(-d*0.0015))*1000)/1000},
 maxPan:function(scale,w,h){
  var s=ViewerZoomLogic.clampScale(scale);
  if(s<=1)return {x:0,y:0};
  return {x:(s-1)*(+w||0)/2,y:(s-1)*(+h||0)/2}},
 clampPan:function(st,w,h){
  if(!st||st.mode==='fit')
   return ViewerZoomLogic.fitState();
  var s=ViewerZoomLogic.clampScale(st.scale),
      m=ViewerZoomLogic.maxPan(s,w,h);
  function c(v,lim){v=+v;if(!isFinite(v))v=0;
   return Math.min(lim,Math.max(-lim,v))}
  return {mode:'zoom',scale:s,
   tx:c(st.tx,m.x),ty:c(st.ty,m.y)}},
 panBy:function(st,dx,dy,w,h){
  if(!ViewerZoomLogic.isPannable(st))
   return ViewerZoomLogic.clampPan(
    st&&st.mode==='zoom'?st
     :ViewerZoomLogic.fitState(),w,h);
  return ViewerZoomLogic.clampPan({mode:'zoom',
   scale:st.scale,tx:(+st.tx||0)+(+dx||0),
   ty:(+st.ty||0)+(+dy||0)},w,h)},
 zoomAt:function(st,newScale,px,py,w,h){
  var ns=ViewerZoomLogic.clampScale(newScale);
  w=+w||0;h=+h||0;
  if(ns<=1)return {mode:'zoom',scale:ns,tx:0,ty:0};
  var s=ViewerZoomLogic.effScale(st),
      tx=(st&&st.mode==='zoom'&&isFinite(+st.tx))?+st.tx:0,
      ty=(st&&st.mode==='zoom'&&isFinite(+st.ty))?+st.ty:0,
      cx=(isFinite(+px)?+px:w/2)-w/2,
      cy=(isFinite(+py)?+py:h/2)-h/2;
  return ViewerZoomLogic.clampPan({mode:'zoom',scale:ns,
   tx:cx-(cx-tx)/s*ns,ty:cy-(cy-ty)/s*ns},w,h)},
 isPannable:function(st){
  return !!st&&st.mode==='zoom'
   &&ViewerZoomLogic.clampScale(st.scale)>1.001},
 transformOf:function(st){
  if(!st||st.mode==='fit')
   return 'translate(0px,0px) scale(1)';
  function r(v){v=+v;return isFinite(v)
   ?Math.round(v*100)/100:0}
  return 'translate('+r(st.tx)+'px,'+r(st.ty)+'px) scale('
   +ViewerZoomLogic.clampScale(st.scale)+')'},
 normalize:function(saved){
  if(!saved||saved.mode!=='zoom')
   return ViewerZoomLogic.fitState();
  return {mode:'zoom',
   scale:ViewerZoomLogic.clampScale(saved.scale),
   tx:isFinite(+saved.tx)?+saved.tx:0,
   ty:isFinite(+saved.ty)?+saved.ty:0}}
};
window.__rzViewerZoom=ViewerZoomLogic;
function el(id){return document.getElementById(id)}
var L=ViewerZoomLogic,LS='storynox.viewerZoom.v1';
var progVid=el('vid'),srcVid=el('rzSrcVid'),
 wrap=el('previewWrap'),progMon=el('rzProgramMonitor'),
 srcMon=el('rzSourceMonitor');
if(!progVid||!srcVid||!wrap||!progMon||!srcMon)return;
var saved={};
try{saved=JSON.parse(localStorage.getItem(LS)||'{}')||{}}
catch(_){saved={}}
var states={source:L.normalize(saved.source),
 program:L.normalize(saved.program)};
var views={};
function save(){
 try{localStorage.setItem(LS,JSON.stringify(states))}
 catch(_){}}
function apply(key){
 var v=views[key];if(!v)return;
 var w=v.viewport.clientWidth,h=v.viewport.clientHeight;
 if(w>0&&h>0)states[key]=L.clampPan(states[key],w,h);
 var st=states[key],label=L.labelOf(st);
 v.stage.style.transform=L.transformOf(st);
 v.pct.textContent=label;
 v.badge.textContent=label;
 v.badge.classList.toggle('on',st.mode==='zoom');
 v.sel.value=L.presetValue(st);
 v.viewport.classList.toggle('rzPannable',L.isPannable(st));
 v.viewport.setAttribute('data-rz-zoom',label);
 save()}
function setState(key,st){states[key]=st;apply(key)}
function build(key,video,viewport,tools,name){
 var stage=document.createElement('div');
 stage.className='rzZoomStage';
 stage.id='rzZoomStage'+name;
 viewport.insertBefore(stage,video);
 stage.appendChild(video);
 var badge=document.createElement('span');
 badge.className='rzZoomBadge';badge.id='rzZoom'+name+'Badge';
 badge.setAttribute('aria-hidden','true');
 viewport.appendChild(badge);
 var ctl=document.createElement('span');
 ctl.className='rzZoomCtl';
 ctl.setAttribute('role','group');
 ctl.setAttribute('aria-label','زوم عارض '+name);
 ctl.innerHTML=
  '<button type="button" id="rzZoom'+name+'Out" '
  +'title="تصغير عارض '+name+' للدرجة السابقة">−</button>'
  +'<select id="rzZoom'+name+'Sel" '
  +'title="زوم عارض '+name+': Fit أو نسبة، '
  +'وعجلة مع Ctrl فوق المعاينة، وسحب عند التكبير" '
  +'aria-label="نسبة زوم عارض '+name+'">'
  +'<option value="fit">Fit</option>'
  +'<option value="0.25">25%</option>'
  +'<option value="0.5">50%</option>'
  +'<option value="0.75">75%</option>'
  +'<option value="1">100%</option>'
  +'<option value="1.5">150%</option>'
  +'<option value="2">200%</option>'
  +'<option value="custom">Custom</option></select>'
  +'<button type="button" id="rzZoom'+name+'In" '
  +'title="تكبير عارض '+name+' للدرجة التالية">+</button>'
  +'<span class="rzZoomPct" id="rzZoom'+name+'Pct" '
  +'aria-live="polite">Fit</span>'
  +'<button type="button" id="rzZoom'+name+'Fit" '
  +'title="إعادة عارض '+name+' إلى Fit">⟲ Fit</button>';
 tools.appendChild(ctl);
 views[key]={viewport:viewport,stage:stage,badge:badge,
  sel:el('rzZoom'+name+'Sel'),pct:el('rzZoom'+name+'Pct')};
 var sel=views[key].sel;
 sel.addEventListener('change',function(){
  if(sel.value==='custom'){apply(key);return}
  setState(key,L.stateFor(sel.value))});
 el('rzZoom'+name+'Fit').addEventListener('click',
  function(){setState(key,L.fitState())});
 function step(dir){
  var w=viewport.clientWidth,h=viewport.clientHeight,
      ns=L.stepPreset(L.effScale(states[key]),dir);
  setState(key,L.zoomAt(states[key],ns,w/2,h/2,w,h))}
 el('rzZoom'+name+'In').addEventListener('click',
  function(){step(1)});
 el('rzZoom'+name+'Out').addEventListener('click',
  function(){step(-1)});
 /* عجلة مع Ctrl/Meta فقط: زوم حول المؤشر ومنع زوم المتصفح */
 viewport.addEventListener('wheel',function(e){
  if(!e.ctrlKey&&!e.metaKey)return;
  e.preventDefault();
  var r=viewport.getBoundingClientRect(),
      ns=L.wheelScale(L.effScale(states[key]),e.deltaY);
  setState(key,L.zoomAt(states[key],ns,
   e.clientX-r.left,e.clientY-r.top,r.width,r.height))},
  {passive:false});
 /* سحب pan عند التكبير بعتبة حركة: النقر العادي يمر للفيديو،
    والكابشن والأزرار وشريط تحكم الفيديو خارج السحب */
 var drag=null,suppressClick=false;
 viewport.addEventListener('pointerdown',function(e){
  if(!L.isPannable(states[key]))return;
  if(e.button!==0&&e.button!==1)return;
  var t=e.target;
  if(t&&t.closest&&t.closest(
   '#capoverlay,button,select,input,a,.rzZoomCtl'))return;
  var vr=video.getBoundingClientRect();
  if(e.clientY>=vr.bottom-48&&e.clientY<=vr.bottom
     &&e.clientX>=vr.left&&e.clientX<=vr.right)return;
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,moved:false};
  if(e.button===1)e.preventDefault()});
 viewport.addEventListener('pointermove',function(e){
  if(!drag||e.pointerId!==drag.id)return;
  var dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(!drag.moved&&Math.hypot(dx,dy)<4)return;
  if(!drag.moved){drag.moved=true;
   viewport.classList.add('rzPanning');
   try{viewport.setPointerCapture(drag.id)}catch(_){}}
  e.preventDefault();
  setState(key,L.panBy(states[key],dx,dy,
   viewport.clientWidth,viewport.clientHeight));
  drag.x=e.clientX;drag.y=e.clientY});
 function endDrag(e){
  if(!drag||e.pointerId!==drag.id)return;
  if(drag.moved)suppressClick=true;
  drag=null;viewport.classList.remove('rzPanning')}
 viewport.addEventListener('pointerup',endDrag);
 viewport.addEventListener('pointercancel',endDrag);
 viewport.addEventListener('click',function(e){
  if(!suppressClick)return;
  suppressClick=false;e.preventDefault();
  e.stopPropagation()},true);
 viewport.addEventListener('dragstart',function(e){
  if(L.isPannable(states[key]))e.preventDefault()});
 apply(key)}
/* Program: إطار المعاينة القائم نفسه هو منفذ الزوم، والكابشن
   والأدلة فوق المسرح خارج التحويل */
wrap.classList.add('rzZoomViewport');
var progTools=el('rzProgTools');
if(progTools)build('program',progVid,wrap,progTools,'Program');
/* Source: منفذ زوم مرن يحل محل الفيديو في عمود العارض */
var srcTools=srcMon.querySelector('.rzMonitorTools');
if(srcTools){
 var srcView=document.createElement('div');
 srcView.className='rzZoomViewport rzZoomViewportSrc';
 srcView.id='rzSrcZoomView';
 srcMon.insertBefore(srcView,srcVid);
 srcView.appendChild(srcVid);
 build('source',srcVid,srcView,srcTools,'Source')}
window.addEventListener('resize',function(){
 apply('program');apply('source')});
if(window.requestAnimationFrame)window.requestAnimationFrame(
 function(){apply('program');apply('source')});
window.__rzViewerZoomState=function(){
 return {source:Object.assign({},states.source),
  program:Object.assign({},states.program)}};
})();
