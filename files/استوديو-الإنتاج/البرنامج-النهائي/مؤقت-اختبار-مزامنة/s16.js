
/* __TIMELINE_ZOOM_NAV__ زوم التايملاين والملّاح */
(function(){
"use strict";
var TlZoomLogic={
 MIN:1,MAX:8,
 clampZoom:function(z){z=+z;if(!isFinite(z))return 1;
  return Math.min(8,Math.max(1,z))},
 zoomStep:function(z,dir){
  return TlZoomLogic.clampZoom(
   TlZoomLogic.clampZoom(z)*(dir>0?1.5:1/1.5))},
 sliderFromZoom:function(z){
  return Math.round(Math.log2(TlZoomLogic.clampZoom(z))/3*100)},
 zoomFromSlider:function(v){v=Math.min(100,Math.max(0,+v||0));
  return TlZoomLogic.clampZoom(Math.pow(2,3*v/100))},
 windowFrac:function(z){return 1/TlZoomLogic.clampZoom(z)},
 /* نافذة مرئية [start,end] ككسور زمن: scrollFrac=0 بداية القصة */
 windowFromScroll:function(z,scrollFrac){
  var w=TlZoomLogic.windowFrac(z);
  var sf=Math.min(1,Math.max(0,+scrollFrac||0));
  var s=sf*(1-w);return {start:s,end:s+w,window:w}},
 scrollForWindow:function(start,end){
  start=Math.min(1,Math.max(0,+start||0));
  end=Math.min(1,Math.max(0,+end||0));
  if(end<start){var t=start;start=end;end=t}
  var w=Math.min(1,Math.max(1/8,end-start));
  var z=TlZoomLogic.clampZoom(1/w);w=1/z;
  var s=Math.min(Math.max(start,0),1-w);
  return {zoom:z,start:s,end:s+w,
   scrollFrac:w>=1?0:s/(1-w)}},
 /* تكبير يبقي كسر الزمن anchor عند موضعه p من يمين العرض */
 zoomAround:function(oldZoom,scrollFrac,newZoom,anchor,p){
  var nz=TlZoomLogic.clampZoom(newZoom);
  var w=1/nz;
  p=Math.min(1,Math.max(0,+p||0));
  anchor=Math.min(1,Math.max(0,+anchor||0));
  var s=Math.min(Math.max(anchor-p*w,0),1-w);
  return {zoom:nz,start:s,end:s+w,
   scrollFrac:w>=1?0:s/(1-w)}},
 selectionZoom:function(dur,clipDur){
  dur=Math.max(+dur||0,0.1);clipDur=Math.max(+clipDur||0,0.01);
  return TlZoomLogic.clampZoom(dur/(clipDur*1.25))},
 centerOn:function(z,midFrac){
  var zz=TlZoomLogic.clampZoom(z),w=1/zz;
  var s=Math.min(Math.max((+midFrac||0)-w/2,0),1-w);
  return {zoom:zz,start:s,end:s+w,
   scrollFrac:w>=1?0:s/(1-w)}}
};
window.__rzTlZoom=TlZoomLogic;
if(typeof document==='undefined')return;
var L=TlZoomLogic;
function el(id){return document.getElementById(id)}
var dual=el('dualTl'),vid=el('vid');
if(!dual||!vid||el('rzTlZoomBar'))return;
var LS_KEY='storynox.tlzoom.v1';
var prefs={zoom:1,scrollFrac:0};
try{var saved=JSON.parse(localStorage.getItem(LS_KEY)||'{}');
 prefs.zoom=L.clampZoom(saved.zoom);
 prefs.scrollFrac=Math.min(1,Math.max(0,+saved.scrollFrac||0));
}catch(_){}
function savePrefs(){try{localStorage.setItem(LS_KEY,
 JSON.stringify(prefs))}catch(_){}}
function dur(){var d=(typeof TL!=='undefined'&&TL&&TL.duration)
  ||vid.duration||0;return Math.max(d,0.1)}
function cur(){return vid.src?(vid.currentTime||0)
  :(window.__playT||0)}
function say(m){if(typeof show==='function')show(m)}
/* حاوية داخلية واحدة: Overview+علامات+مسطرة+تفصيلي+مؤشر */
var inner=document.createElement('div');inner.id='rzTlZoomInner';
while(dual.firstChild)inner.appendChild(dual.firstChild);
dual.appendChild(inner);
/* شريط الزوم والملّاح في رأس الـDock الثابت: ظاهر في كل صفحة */
var bar=document.createElement('div');bar.id='rzTlZoomBar';
bar.setAttribute('role','toolbar');
bar.setAttribute('aria-label','تكبير التايملاين والتنقل فيه');
bar.innerHTML=
 '<span class="rzTlZoomLabel">Zoom تكبير</span>'
 +'<button type="button" id="rzTlZoomFit"'
 +' title="ملاءمة التايملاين كله في العرض (\\\\)">⤢ Fit ملاءمة</button>'
 +'<button type="button" id="rzTlZoomOut"'
 +' title="تصغير التايملاين (−)">−</button>'
 +'<input type="range" id="rzTlZoomSlider" min="0" max="100"'
 +' step="1" aria-label="مستوى تكبير التايملاين"'
 +' title="اسحب لتكبير التايملاين حول المؤشر">'
 +'<button type="button" id="rzTlZoomIn"'
 +' title="تكبير التايملاين (=)">+</button>'
 +'<span id="rzTlZoomPct" role="status">100%</span>'
 +'<button type="button" id="rzTlZoomSel"'
 +' title="تكبير على الكليب المحدد (Shift+Z)">'
 +'⌖ Selection المحدد</button>'
 +'<div id="rzTlNav" role="slider" tabindex="0"'
 +' aria-label="ملّاح التايملاين: اسحب النافذة للتمرير وحافتيها'
 +' للتكبير" aria-valuemin="0" aria-valuemax="100"'
 +' title="ملّاح: اسحب النافذة للتمرير، وحافتيها للتكبير">'
 +'<div id="rzTlNavWin">'
 +'<span class="rzTlNavEdge" data-edge="start"></span>'
 +'<span class="rzTlNavEdge" data-edge="end"></span>'
 +'</div></div>';
var dockHead=el('rzTimelineDockHead');
if(dockHead)dockHead.appendChild(bar);
else dual.parentNode.insertBefore(bar,dual.nextSibling);
var slider=el('rzTlZoomSlider'),pct=el('rzTlZoomPct'),
    nav=el('rzTlNav'),navWin=el('rzTlNavWin');
function scrollRange(){
 return Math.max(dual.scrollWidth-dual.clientWidth,0)}
function readScrollFrac(){
 var r=scrollRange();
 return r>0?Math.min(1,Math.abs(dual.scrollLeft)/r):0}
function updateNav(){
 var w=L.windowFromScroll(prefs.zoom,readScrollFrac());
 navWin.style.right=(w.start*100)+'%';
 navWin.style.width=(w.window*100)+'%';
 nav.setAttribute('aria-valuenow',
  String(Math.round(w.start*100)));
 pct.textContent=Math.round(prefs.zoom*100)+'%';
 slider.value=String(L.sliderFromZoom(prefs.zoom));
 dual.setAttribute('data-rz-tl-zoom',
  String(Math.round(prefs.zoom*100)/100))}
function apply(zoom,scrollFrac,why){
 prefs.zoom=L.clampZoom(zoom);
 prefs.scrollFrac=Math.min(1,Math.max(0,+scrollFrac||0));
 inner.style.width=(prefs.zoom*100)+'%';
 var r=scrollRange(); /* قراءة تجبر reflow قبل ضبط التمرير */
 dual.scrollLeft=-prefs.scrollFrac*r;
 savePrefs();updateNav();
 if(window.syncPlayhead)syncPlayhead();
 if(why)say(why+' — تكبير التايملاين '
  +Math.round(prefs.zoom*100)+'%')}
function zoomAroundPlayhead(newZoom,why){
 var a=cur()/dur();
 var w=L.windowFromScroll(prefs.zoom,readScrollFrac());
 var p=w.window>0?(a-w.start)/w.window:0;
 var r=L.zoomAround(prefs.zoom,readScrollFrac(),newZoom,a,p);
 apply(r.zoom,r.scrollFrac,why)}
function fit(why){apply(1,0,why||'Fit')}
function zoomSelection(){
 if(typeof SEL==='undefined'||!SEL){
  say('اختر كليبًا في التايملاين أولًا ثم Zoom to Selection');
  return}
 var z=L.selectionZoom(dur(),SEL.end-SEL.start);
 var mid=((SEL.start+SEL.end)/2)/dur();
 var r=L.centerOn(z,mid);
 apply(r.zoom,r.scrollFrac,
  'Zoom to Selection على '+SEL.id)}
el('rzTlZoomFit').addEventListener('click',function(){fit()});
el('rzTlZoomIn').addEventListener('click',function(){
 zoomAroundPlayhead(L.zoomStep(prefs.zoom,1),'تكبير')});
el('rzTlZoomOut').addEventListener('click',function(){
 zoomAroundPlayhead(L.zoomStep(prefs.zoom,-1),'تصغير')});
el('rzTlZoomSel').addEventListener('click',zoomSelection);
slider.addEventListener('input',function(){
 zoomAroundPlayhead(L.zoomFromSlider(+slider.value))});
/* Ctrl/Cmd+عجلة: تكبير حول موضع المؤشر، ولا يوقف المتابعة */
dual.addEventListener('wheel',function(e){
 if(!(e.ctrlKey||e.metaKey))return;
 e.preventDefault();e.stopPropagation();
 var dr=dual.getBoundingClientRect();
 var ir=inner.getBoundingClientRect();
 var anchor=ir.width>0
  ?1-(e.clientX-ir.left)/ir.width:cur()/dur();
 var p=dr.width>0?1-(e.clientX-dr.left)/dr.width:0.5;
 var r=L.zoomAround(prefs.zoom,readScrollFrac(),
  L.zoomStep(prefs.zoom,e.deltaY<0?1:-1),anchor,p);
 apply(r.zoom,r.scrollFrac);
},{passive:false,capture:true});
/* تمرير يدوي/متابعة المؤشر: حدّث الملّاح واحفظ الموضع */
var saveT=null;
dual.addEventListener('scroll',function(){
 prefs.scrollFrac=readScrollFrac();updateNav();
 if(saveT)clearTimeout(saveT);
 saveT=setTimeout(savePrefs,250)},{passive:true});
/* الملّاح: سحب النافذة تمرير، سحب حافة تكبير، نقر المسار قفز */
function navFrac(e){var r=nav.getBoundingClientRect();
 return r.width>0?Math.min(1,Math.max(0,
  1-(e.clientX-r.left)/r.width)):0}
nav.addEventListener('pointerdown',function(e){
 e.preventDefault();
 var edge=e.target&&e.target.dataset
  ?e.target.dataset.edge:null;
 var onWin=!!(e.target&&e.target.closest
  &&e.target.closest('#rzTlNavWin'));
 var w0=L.windowFromScroll(prefs.zoom,readScrollFrac());
 var f0=navFrac(e);
 if(!onWin&&!edge){ /* نقر المسار: مركّز النافذة عند النقر */
  var c=L.centerOn(prefs.zoom,f0);
  apply(c.zoom,c.scrollFrac);return}
 try{nav.setPointerCapture(e.pointerId)}catch(_){}
 var move=function(ev){
  var f=navFrac(ev);
  if(edge==='start'){
   var r1=L.scrollForWindow(f,w0.end);
   apply(r1.zoom,r1.scrollFrac)}
  else if(edge==='end'){
   var r2=L.scrollForWindow(w0.start,f);
   apply(r2.zoom,r2.scrollFrac)}
  else{
   var mid=(w0.start+w0.end)/2+(f-f0);
   var r3=L.centerOn(prefs.zoom,mid);
   apply(r3.zoom,r3.scrollFrac)}};
 var up=function(){
  nav.removeEventListener('pointermove',move);
  nav.removeEventListener('pointerup',up);
  nav.removeEventListener('pointercancel',up);
  savePrefs()};
 nav.addEventListener('pointermove',move);
 nav.addEventListener('pointerup',up);
 nav.addEventListener('pointercancel',up)});
nav.addEventListener('keydown',function(e){
 var w=L.windowFromScroll(prefs.zoom,readScrollFrac());
 var mid=(w.start+w.end)/2;
 if(e.key==='ArrowLeft'){e.preventDefault();
  var r=L.centerOn(prefs.zoom,mid+w.window/4);
  apply(r.zoom,r.scrollFrac)}
 else if(e.key==='ArrowRight'){e.preventDefault();
  var r2=L.centerOn(prefs.zoom,mid-w.window/4);
  apply(r2.zoom,r2.scrollFrac)}
 else if(e.key==='Home'){e.preventDefault();fit()}
 else if(e.key==='End'){e.preventDefault();
  apply(prefs.zoom,1)}});
/* مفاتيح المحررات: =/+ تكبير، − تصغير، \\ ملاءمة، Shift+Z محدد */
document.addEventListener('keydown',function(e){
 var tg=e.target||{};
 if(/INPUT|TEXTAREA|SELECT/.test(tg.tagName||'')
    ||tg.isContentEditable||tg.id==='capoverlay'
    ||tg.id==='rzTlNav')return;
 if(e.ctrlKey||e.metaKey||e.altKey)return;
 if(e.key==='='||e.key==='+'){e.preventDefault();
  zoomAroundPlayhead(L.zoomStep(prefs.zoom,1),'تكبير')}
 else if(e.key==='-'||e.key==='_'){e.preventDefault();
  zoomAroundPlayhead(L.zoomStep(prefs.zoom,-1),'تصغير')}
 else if(e.key==='\\'){e.preventDefault();fit()}
 else if(e.shiftKey&&e.code==='KeyZ'){e.preventDefault();
  zoomSelection()}
});
window.addEventListener('resize',function(){
 apply(prefs.zoom,prefs.scrollFrac)});
window.__rzTlZoomState=function(){
 return {zoom:prefs.zoom,scrollFrac:readScrollFrac(),
  window:L.windowFromScroll(prefs.zoom,readScrollFrac())}};
apply(prefs.zoom,prefs.scrollFrac);
})();
