
/* __PRO_DOCK_DENSITY__ طي بانلات + تبويبات أدوات + كثافة */
(function(){
"use strict";
function el(id){return document.getElementById(id)}
var LS_C='storynox.collapsed.v1',LS_D='storynox.density.v1';
function read(k){try{return JSON.parse(localStorage.getItem(k))||{}}
 catch(_){return{}}}
function write(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(_){}}
/* ---- كثافة: مدمجة افتراضيًا للكمبيوتر، مريحة للمس/الهاتف ---- */
var density=read(LS_D).mode;
if(density!=='compact'&&density!=='comfort')
 density=(window.matchMedia('(pointer:fine)').matches
  &&innerWidth>900)?'compact':'comfort';
var densityBtn=document.createElement('button');
densityBtn.type='button';densityBtn.id='rzDensityBtn';
densityBtn.title='تبديل كثافة الواجهة: مدمجة احترافية / مريحة للمس';
var menu=el('rzMenuBar');
if(menu)menu.appendChild(densityBtn);
function applyDensity(mode){
 density=mode;
 document.body.classList.toggle('rz-density-compact',mode==='compact');
 document.body.classList.toggle('rz-density-comfort',mode==='comfort');
 densityBtn.textContent='كثافة: '+(mode==='compact'?'مدمجة':'مريحة');
 densityBtn.setAttribute('aria-pressed',mode==='compact'?'true':'false');
 write(LS_D,{mode:mode});
 if(window.syncPlayhead)syncPlayhead()}
densityBtn.addEventListener('click',function(){
 applyDensity(density==='compact'?'comfort':'compact')});
applyDensity(density);
/* ---- طي كل بطاقة جانبية من رأسها (عدا المعاينة والتايملاين) ---- */
var collapsed=read(LS_C);
function cardKey(card){
 if(card.id)return card.id;
 var h=card.querySelector(':scope > b,:scope > strong,'
  +':scope > h2,:scope > h3');
 return h?h.textContent.trim().slice(0,48):''}
function setCollapsed(card,on,save){
 card.classList.toggle('rz-collapsed',!!on);
 var b=card.querySelector(':scope > .rzCollapseBtn');
 if(b){b.textContent=on?'▸':'▾';
  b.setAttribute('aria-expanded',on?'false':'true');
  b.title=on?'فتح البانل':'طي البانل'}
 if(save){var k=cardKey(card);if(k){collapsed[k]=!!on;
  write(LS_C,collapsed)}}}
var collapsible=[];
document.querySelectorAll('.card').forEach(function(card){
 if(card.id==='rzGfxToolsCard'||card.querySelector('#vid')
  ||card.querySelector('#dualTl')||card.querySelector('#tl'))return;
 var head=card.querySelector(':scope > b,:scope > strong,'
  +':scope > h2,:scope > h3');
 if(!head)return;
 head.classList.add('rzCardHead');
 var b=document.createElement('button');
 b.type='button';b.className='rzCollapseBtn rzCardHead';
 b.setAttribute('aria-label','طي/فتح بانل '+head.textContent.trim());
 b.addEventListener('click',function(){
  setCollapsed(card,!card.classList.contains('rz-collapsed'),true);
  if(window.syncPlayhead)syncPlayhead()});
 card.insertBefore(b,head);
 collapsible.push(card);
 if(collapsed[cardKey(card)])setCollapsed(card,true,false)});
window.__rzCollapsibleCount=collapsible.length;
/* طي/فتح كل البانلات الجانبية بزر واحد في شريط العنوان */
var toggles=document.querySelector('.rzPanelToggles');
if(toggles){
 var allBtn=document.createElement('button');
 allBtn.type='button';allBtn.id='rzCollapseAll';
 allBtn.textContent='طي البانلات';
 allBtn.title='طي أو فتح كل بانلات الأدوات الجانبية دفعة واحدة';
 allBtn.setAttribute('aria-pressed','false');
 allBtn.addEventListener('click',function(){
  var anyOpen=collapsible.some(function(c){
   return !c.classList.contains('rz-collapsed')});
  collapsible.forEach(function(c){setCollapsed(c,anyOpen,true)});
  allBtn.textContent=anyOpen?'فتح البانلات':'طي البانلات';
  allBtn.setAttribute('aria-pressed',anyOpen?'true':'false');
  if(window.syncPlayhead)syncPlayhead()});
 toggles.appendChild(allBtn)}
/* ---- Inspector/Scopes/Mixer مدمجة في رأس التايملاين ---- */
var UTIL={
 inspector:{label:'Inspector',page:'fusion',panel:'rzGfxInspector'},
 scopes:{label:'Scopes',page:'color',panel:'rzInspector',
  action:'rzScopesBtn'},
 mixer:{label:'Mixer',page:'fairlight',panel:'rzMixerSoon'}};
var dockHead=el('rzTimelineDockHead');
if(dockHead){
 var util=document.createElement('span');util.id='rzUtilDock';
 util.setAttribute('role','group');
 util.setAttribute('aria-label','أدوات مدمجة: Inspector وScopes وMixer');
 Object.keys(UTIL).forEach(function(key){
  var spec=UTIL[key];
  var b=document.createElement('button');
  b.type='button';b.textContent=spec.label;
  b.setAttribute('data-rz-util',key);
  b.setAttribute('aria-pressed','false');
  b.title='فتح '+spec.label+' (البانل القائم نفسه)';
  b.addEventListener('click',function(){
   util.querySelectorAll('[data-rz-util]').forEach(function(x){
    x.setAttribute('aria-pressed',x===b?'true':'false')});
   if(window.rzSwitchPage)rzSwitchPage(spec.page);
   var panel=el(spec.panel);
   if(panel){
    if(window.rzRevealPanelFor)rzRevealPanelFor(panel);
    setCollapsed(panel,false,true);
    panel.scrollIntoView({block:'nearest',behavior:'smooth'});
    panel.classList.add('rzCardFlash');
    setTimeout(function(){panel.classList.remove('rzCardFlash')},900)}
   if(spec.action){var act=el(spec.action);if(act)act.click()}
   if(window.syncPlayhead)syncPlayhead()});
  util.appendChild(b)});
 var sizeBtn=el('rzTimelineSize');
 if(sizeBtn)dockHead.insertBefore(util,sizeBtn);
 else dockHead.appendChild(util)}
})();
