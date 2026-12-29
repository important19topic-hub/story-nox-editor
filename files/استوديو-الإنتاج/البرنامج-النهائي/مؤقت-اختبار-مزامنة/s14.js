
/* __PAGE_LAYOUT_PRESETS__ تخطيط خاص لكل صفحة + حفظ تفضيلها */
(function(){
"use strict";
var PageLayoutLogic={
 PAGES:['media','photo','cut','edit','fusion','color',
  'fairlight','deliver'],
 NAMES:{media:'Media',photo:'Photo',cut:'Cut',edit:'Edit',
  fusion:'Fusion',color:'Color',fairlight:'Fairlight',
  deliver:'Deliver'},
 PRESETS:{
  media:{colL:420,colR:260,colSide:340,dockRatio:0.22,
   previewScale:100,left:true,right:true,drawerLeft:false,
   drawerRight:false,out:false,label:'Media Pool واسع'},
  photo:{colL:230,colR:300,colSide:380,dockRatio:0.24,
   previewScale:100,left:true,right:true,drawerLeft:false,
   drawerRight:false,out:false,label:'Inspector الصورة'},
  cut:{colL:240,colR:280,colSide:300,dockRatio:0.40,
   previewScale:100,left:true,right:true,drawerLeft:false,
   drawerRight:false,out:false,label:'تايملاين بارز'},
  edit:{colL:270,colR:240,colSide:320,dockRatio:0.29,
   previewScale:100,left:true,right:true,drawerLeft:false,
   drawerRight:false,out:false,label:'قياسي متوازن'},
  fusion:{colL:300,colR:320,colSide:360,dockRatio:0.23,
   previewScale:88,left:true,right:true,drawerLeft:false,
   drawerRight:false,out:false,label:'عقد + Inspector'},
  color:{colL:240,colR:340,colSide:400,dockRatio:0.23,
   previewScale:92,left:true,right:true,drawerLeft:false,
   drawerRight:false,out:false,label:'Scopes + Wheels'},
  fairlight:{colL:240,colR:360,colSide:440,dockRatio:0.32,
   previewScale:84,left:true,right:true,drawerLeft:false,
   drawerRight:false,out:false,label:'Mixer واسع'},
  deliver:{colL:240,colR:360,colSide:420,dockRatio:0.22,
   previewScale:88,left:true,right:true,drawerLeft:false,
   drawerRight:false,out:false,label:'إعدادات + قائمة Render'}},
 clamp:function(v,lo,hi){v=+v;if(!isFinite(v))return lo;
  return Math.min(Math.max(v,lo),hi)},
 validPage:function(p){return PageLayoutLogic.PRESETS[p]?p:'edit'},
 sanitize:function(page,raw){
  var base=PageLayoutLogic.PRESETS[
   PageLayoutLogic.validPage(page)],out={},k;
  raw=(raw&&typeof raw==='object')?raw:{};
  for(k in base)out[k]=base[k];
  out.colL=Math.round(PageLayoutLogic.clamp(
   raw.colL===undefined?base.colL:raw.colL,160,520));
  out.colR=Math.round(PageLayoutLogic.clamp(
   raw.colR===undefined?base.colR:raw.colR,160,560));
  out.colSide=Math.round(PageLayoutLogic.clamp(
   raw.colSide===undefined?base.colSide:raw.colSide,220,560));
  out.dockRatio=Math.round(PageLayoutLogic.clamp(
   raw.dockRatio===undefined?base.dockRatio:raw.dockRatio,
   0.18,0.46)*1000)/1000;
  out.previewScale=Math.round(PageLayoutLogic.clamp(
   raw.previewScale===undefined?base.previewScale
    :raw.previewScale,50,100));
  ['left','right','drawerLeft','drawerRight','out']
   .forEach(function(f){
    if(typeof raw[f]==='boolean')out[f]=raw[f]});
  return out},
 resolve:function(page,prefs){
  page=PageLayoutLogic.validPage(page);
  return PageLayoutLogic.sanitize(page,
   prefs?prefs[page]:null)},
 withSaved:function(prefs,page,layout){
  page=PageLayoutLogic.validPage(page);
  var out={},k;for(k in (prefs||{}))out[k]=prefs[k];
  out[page]=PageLayoutLogic.sanitize(page,layout);return out},
 withoutPage:function(prefs,page){
  page=PageLayoutLogic.validPage(page);
  var out={},k;for(k in (prefs||{}))
   if(k!==page)out[k]=prefs[k];
  return out},
 cssVars:function(layout){
  return {colL:layout.left?layout.colL:0,
   colR:layout.right?layout.colR:0,
   colSide:layout.right?layout.colSide:0}},
 dockPx:function(layout,innerH){
  innerH=Math.max(+innerH||0,0);
  return Math.round(PageLayoutLogic.clamp(
   layout.dockRatio*innerH,120,Math.round(innerH*0.46)))}
};
globalThis.PageLayoutLogic=PageLayoutLogic;
window.__rzPageLayout=PageLayoutLogic;
if(typeof document==='undefined')return;
var LS_KEY='storynox.page-layout.v1';
function el(id){return document.getElementById(id)}
function readPrefs(){try{
  var p=JSON.parse(localStorage.getItem(LS_KEY));
  return (p&&typeof p==='object')?p:{}}catch(_){return{}}}
function writePrefs(){try{localStorage.setItem(LS_KEY,
  JSON.stringify(prefs))}catch(_){}}
var prefs=readPrefs();
var state={page:null,layout:null};
var dock=el('rzTimelineDock');
function activePage(){
 var s=document.querySelector('.rzPage.active');
 var p=s?s.getAttribute('data-rz-page'):null;
 return PageLayoutLogic.PRESETS[p]?p:null}
function applyLayout(page,layout){
 state={page:page,layout:layout};
 document.body.setAttribute('data-rz-layout-page',page);
 document.body.setAttribute('data-rz-layout-label',
  layout.label||'');
 var vars=PageLayoutLogic.cssVars(layout);
 var capL=Math.round(innerWidth*0.38),
     capR=Math.round(innerWidth*0.42);
 document.body.style.setProperty('--rz-col-l',
  Math.min(vars.colL,capL)+'px');
 document.body.style.setProperty('--rz-col-r',
  Math.min(vars.colR,capR)+'px');
 document.body.style.setProperty('--rz-col-side',
  Math.min(vars.colSide,capR)+'px');
 document.body.classList.toggle('rz-hide-left',!layout.left);
 document.body.classList.toggle('rz-hide-right',!layout.right);
 document.body.classList.toggle('rz-show-left',
  !!layout.drawerLeft);
 document.body.classList.toggle('rz-show-right',
  !!layout.drawerRight);
 document.body.classList.toggle('rz-show-out',!!layout.out);
 if(dock){
  dock.classList.toggle('expanded',layout.dockRatio>=0.36);
  dock.classList.toggle('compact',layout.dockRatio<=0.24);
  dock.style.height=PageLayoutLogic.dockPx(
   layout,innerHeight)+'px'}
 var wrap=el('previewWrap'),sel=el('rzPreviewScale');
 if(wrap){wrap.style.width=layout.previewScale+'%';
  wrap.style.marginInline='auto'}
 if(sel)sel.value=String(layout.previewScale);
 var btn=el('rzPageLayoutReset');
 if(btn){btn.textContent='↺ تخطيط '
   +PageLayoutLogic.NAMES[page];
  btn.title='إعادة تخطيط صفحة '+PageLayoutLogic.NAMES[page]
   +' لافتراضيها ('+layout.label+') دون مساس ببقية الصفحات';
  btn.setAttribute('aria-label',btn.title)}
 if(window.requestAnimationFrame)
  requestAnimationFrame(function(){
   if(window.syncPlayhead)syncPlayhead()});
 return layout}
function applyPage(page,force){
 page=PageLayoutLogic.validPage(page||activePage());
 if(state.page===page&&state.layout&&!force)
  return state.layout;
 return applyLayout(page,PageLayoutLogic.resolve(page,prefs))}
function resetPageLayout(){
 var page=state.page||activePage()||'edit';
 prefs=PageLayoutLogic.withoutPage(prefs,page);writePrefs();
 var layout=applyPage(page,true);
 var save=el('rzStatusSave'),dot=el('rzSaveDot');
 if(save)save.textContent='أُعيد تخطيط '
  +PageLayoutLogic.NAMES[page]+' للافتراضي ('
  +layout.label+')';
 if(dot)dot.classList.remove('dirty');
 return layout}
window.rzApplyPageLayout=applyPage;
window.rzResetPageLayout=resetPageLayout;
window.__rzPageLayoutState=function(){
 return {page:state.page,
  layout:state.layout?Object.assign({},state.layout):null,
  prefs:JSON.parse(JSON.stringify(prefs))}};
/* زر إعادة تخطيط الصفحة الحالية في شريط الحالة */
var resetBtn=document.createElement('button');
resetBtn.type='button';resetBtn.id='rzPageLayoutReset';
resetBtn.textContent='↺ تخطيط الصفحة';
resetBtn.addEventListener('click',resetPageLayout);
var statusBar=el('rzStatusBar'),globalReset=el('rzLayoutReset');
if(statusBar&&globalReset&&globalReset.parentNode===statusBar)
 statusBar.insertBefore(resetBtn,globalReset);
else if(statusBar)statusBar.appendChild(resetBtn);
else{var toggles=document.querySelector('.rzPanelToggles');
 if(toggles)toggles.appendChild(resetBtn);
 else if(el('rzTop'))el('rzTop').appendChild(resetBtn)}
/* حفظ تفضيل الصفحة الحالية عند أي تعديل يدوي للتخطيط */
function snapshot(why){
 if(!state.page||!state.layout)return;
 var l=Object.assign({},state.layout);
 var st=document.body.style;
 if(why==='splitter-l'){
  var vl=parseFloat(st.getPropertyValue('--rz-col-l'));
  if(vl>0)l.colL=vl}
 if(why==='splitter-r'){
  var vr=parseFloat(st.getPropertyValue('--rz-col-side'));
  if(vr>0){l.colSide=vr;l.colR=vr}}
 if(dock&&innerHeight>0)
  l.dockRatio=dock.offsetHeight/innerHeight;
 var sel=el('rzPreviewScale');
 if(sel&&sel.value)l.previewScale=+sel.value;
 l.left=!document.body.classList.contains('rz-hide-left');
 l.right=!document.body.classList.contains('rz-hide-right');
 l.drawerLeft=document.body.classList.contains('rz-show-left');
 l.drawerRight=document.body.classList
  .contains('rz-show-right');
 l.out=document.body.classList.contains('rz-show-out');
 l=PageLayoutLogic.sanitize(state.page,l);
 prefs=PageLayoutLogic.withSaved(prefs,state.page,l);
 writePrefs();applyLayout(state.page,l)}
[['rzSplitL','splitter-l'],['rzSplitR','splitter-r'],
 ['rzSplitDock','splitter-dock']].forEach(function(pair){
  var h=el(pair[0]);
  if(h)h.addEventListener('pointerup',function(){
   snapshot(pair[1])})});
document.querySelectorAll('[data-rz-panel-toggle]')
 .forEach(function(b){
  b.addEventListener('click',function(){snapshot('panels')})});
var scaleSel=el('rzPreviewScale');
if(scaleSel)scaleSel.addEventListener('change',function(){
 snapshot('preview')});
var sizeBtn=el('rzTimelineSize');
if(sizeBtn)sizeBtn.addEventListener('click',function(){
 snapshot('dock-size')});
/* إعادة التخطيط العامة تمسح تفضيلات الصفحات أيضًا ثم تطبق الافتراضي */
if(globalReset)globalReset.addEventListener('click',function(){
 prefs={};writePrefs();
 applyPage(state.page||activePage()||'edit',true)});
/* تطبيق تلقائي عند فتح أي صفحة: تغليف المبدّل البرمجي + رصد
   أزرار الصفحات/المفاتيح التي تبدّل داخل طبقتها الأصلية */
if(typeof window.rzSwitchPage==='function'
 &&!window.rzSwitchPage.__rzPageLayoutWrapped){
 var origSwitch=window.rzSwitchPage;
 var wrapped=function(name){
  var r=origSwitch.apply(this,arguments);
  applyPage(PageLayoutLogic.PRESETS[name]?name:activePage());
  return r};
 wrapped.__rzPageLayoutWrapped=true;
 window.rzSwitchPage=wrapped}
if(window.MutationObserver){
 var observer=new MutationObserver(function(){
  var p=activePage();
  if(p&&p!==state.page)applyPage(p)});
 document.querySelectorAll('.rzPage').forEach(function(s){
  observer.observe(s,{attributes:true,
   attributeFilter:['class']})})}
/* تغيير حجم النافذة يعيد حصر الأحجام داخل الشاشة دون حفظ جديد */
var resizeQueued=false;
window.addEventListener('resize',function(){
 if(resizeQueued||!state.page||!state.layout)return;
 resizeQueued=true;
 requestAnimationFrame(function(){resizeQueued=false;
  var l=Object.assign({},state.layout);
  l.left=!document.body.classList.contains('rz-hide-left');
  l.right=!document.body.classList.contains('rz-hide-right');
  l.drawerLeft=document.body.classList
   .contains('rz-show-left');
  l.drawerRight=document.body.classList
   .contains('rz-show-right');
  l.out=document.body.classList.contains('rz-show-out');
  applyLayout(state.page,
   PageLayoutLogic.sanitize(state.page,l))})},
 {passive:true});
applyPage(activePage()||'edit',true);
})();
