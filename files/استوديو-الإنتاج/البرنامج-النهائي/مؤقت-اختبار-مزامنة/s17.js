
/* __VIEWER_OVERLAYS__ Safe Area / Grid thirds / Center cross */
(function(){
"use strict";
var wrap=document.getElementById('previewWrap');
var bar=document.getElementById('rzMonitors');
if(!wrap||!bar)return;
var LS='storynox.viewerOverlay.v1';
var state={safe:false,grid:false,center:false};
try{var saved=JSON.parse(localStorage.getItem(LS)||'{}');
 ['safe','grid','center'].forEach(function(k){
  if(typeof saved[k]==='boolean')state[k]=saved[k]})}catch(_){}
var ov=document.createElement('div');ov.id='rzViewerOverlay';
ov.setAttribute('aria-hidden','true');
ov.innerHTML='<div class="rzGuide rzGuideSafe"></div>'+
 '<div class="rzGuide rzGuideSafeInner"></div>'+
 '<div class="rzGuideLine rzGV1"></div>'+
 '<div class="rzGuideLine rzGV2"></div>'+
 '<div class="rzGuideLine rzGH1"></div>'+
 '<div class="rzGuideLine rzGH2"></div>'+
 '<div class="rzCenter"></div>';
wrap.appendChild(ov);
var btns=document.createElement('span');btns.id='rzOverlayBtns';
btns.setAttribute('role','group');
btns.setAttribute('aria-label','أدلة عرض المعاينة');
[['safe','Safe','منطقة آمنة 90/80٪'],
 ['grid','Grid','شبكة أثلاث'],
 ['center','Center','علامة مركز']].forEach(function(cfg){
 var b=document.createElement('button');b.type='button';
 b.id='rzOverlay-'+cfg[0];b.textContent=cfg[1];b.title=cfg[2];
 b.setAttribute('aria-pressed','false');
 b.addEventListener('click',function(){
  state[cfg[0]]=!state[cfg[0]];apply()});
 btns.appendChild(b)});
bar.appendChild(btns);
function apply(){
 ov.classList.toggle('show-safe',!!state.safe);
 ov.classList.toggle('show-grid',!!state.grid);
 ov.classList.toggle('show-center',!!state.center);
 ['safe','grid','center'].forEach(function(k){
  var b=document.getElementById('rzOverlay-'+k);
  if(b)b.setAttribute('aria-pressed',state[k]?'true':'false')});
 try{localStorage.setItem(LS,JSON.stringify(state))}catch(_){}}
window.__rzViewerOverlayState=function(){
 return {safe:!!state.safe,grid:!!state.grid,center:!!state.center}};
apply();
})();
