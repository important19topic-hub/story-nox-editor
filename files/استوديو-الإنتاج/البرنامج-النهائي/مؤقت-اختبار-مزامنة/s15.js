
/* __CMD_PALETTE__ لوحة أوامر: بحث وتنفيذ أزرار قائمة فعليًا */
(function(){
"use strict";
var CmdPaletteLogic={
 normalize:function(s){
  return String(s||'').toLowerCase()
   .replace(/[ً-ٰٟ]/g,'').replace(/ـ/g,'')
   .replace(/[إأآ]/g,'ا').replace(/ة/g,'ه')
   .replace(/ى/g,'ي').replace(/\s+/g,' ').trim()},
 score:function(label,query){
  var l=CmdPaletteLogic.normalize(label),
      q=CmdPaletteLogic.normalize(query);
  if(!q)return 1;
  if(l===q)return 100;
  if(l.indexOf(q)===0)return 80;
  var at=l.indexOf(q);
  if(at>0)return 60-Math.min(at,20);
  var i=0,j=0;
  while(i<l.length&&j<q.length){
   if(l[i]===q[j])j++;i++}
  return j===q.length?30:0},
 filter:function(items,query,recent,cap){
  cap=cap||40;recent=recent||[];
  var scored=[];
  (items||[]).forEach(function(it,idx){
   var s=CmdPaletteLogic.score(
    it.label+' '+(it.group||''),query);
   if(s>0)scored.push({item:it,score:s,idx:idx,
    recentAt:recent.indexOf(it.label)})});
  scored.sort(function(a,b){
   if(!CmdPaletteLogic.normalize(query)){
    var ra=a.recentAt<0?999:a.recentAt,
        rb=b.recentAt<0?999:b.recentAt;
    if(ra!==rb)return ra-rb}
   return b.score-a.score||a.idx-b.idx});
  return scored.slice(0,cap).map(function(x){return x.item})},
 pushRecent:function(recent,label,cap){
  cap=cap||8;
  var out=[label];
  (recent||[]).forEach(function(x){
   if(x!==label&&out.length<cap)out.push(x)});
  return out}
};
globalThis.CmdPaletteLogic=CmdPaletteLogic;
window.__rzCmdPalette=CmdPaletteLogic;
if(typeof document==='undefined')return;
var LS_KEY='storynox.cmd-recent.v1';
function readRecent(){try{
  var r=JSON.parse(localStorage.getItem(LS_KEY));
  return Array.isArray(r)?r.filter(function(x){
   return typeof x==='string'}):[]}catch(_){return[]}}
var recent=readRecent(),items=[],shown=[],sel=0,lastFocus=null;
var overlay=document.createElement('div');
overlay.id='rzCmdPalette';
overlay.setAttribute('role','dialog');
overlay.setAttribute('aria-label','لوحة أوامر البرنامج');
overlay.innerHTML='<div class="rzCmdBox">'
 +'<div class="rzCmdHead"><input id="rzCmdInput" type="search" '
 +'placeholder="ابحث عن أمر في الشاشة الحالية…" '
 +'aria-label="بحث أوامر"><kbd>Esc</kbd></div>'
 +'<ul id="rzCmdList" role="listbox"></ul>'
 +'<div class="rzCmdFoot">↑↓ للتنقل · Enter لتنفيذ الزر '
 +'الحقيقي · Ctrl+K للفتح والإغلاق</div></div>';
document.body.appendChild(overlay);
var input=overlay.querySelector('#rzCmdInput'),
    list=overlay.querySelector('#rzCmdList');
function groupOf(b){
 var page=b.closest?b.closest('[data-rz-page]'):null;
 if(page)return page.getAttribute('data-rz-page');
 if(b.closest&&b.closest('#rzTimelineDock'))return 'Timeline';
 if(b.closest&&b.closest('#rzMenuBar'))return 'القوائم';
 if(b.closest&&b.closest('#rzStatusBar'))return 'شريط الحالة';
 if(b.closest&&b.closest('#rzPageBar'))return 'الصفحات';
 if(b.closest&&b.closest('#rzSubmenu'))return 'أدوات مفتوحة';
 return 'الشاشة'}
function collect(){
 items=[];var seen={};
 document.querySelectorAll('button').forEach(function(b){
  if(b.id==='rzCmdBtn'||overlay.contains(b))return;
  if(!b.getClientRects().length)return;
  var label=(b.textContent||'').replace(/\s+/g,' ').trim()
   ||b.getAttribute('aria-label')||b.title||'';
  if(!label)return;
  var key=label+'|'+groupOf(b);
  if(seen[key])return;seen[key]=1;
  items.push({label:label,group:groupOf(b),el:b})});
 return items}
function render(){
 shown=CmdPaletteLogic.filter(items,input.value,recent,40);
 if(sel>=shown.length)sel=Math.max(shown.length-1,0);
 list.innerHTML='';
 if(!shown.length){
  var li=document.createElement('li');
  li.className='rzCmdEmpty';
  li.textContent='لا أمر مطابق في الشاشة الحالية — '
   +'جرّب كلمة أخرى أو افتح صفحة/أدوات أخرى';
  list.appendChild(li);return}
 shown.forEach(function(it,i){
  var li=document.createElement('li');
  li.setAttribute('role','option');
  li.setAttribute('aria-selected',i===sel?'true':'false');
  if(i===sel)li.className='sel';
  var name=document.createElement('span');
  name.textContent=it.label;
  var grp=document.createElement('span');
  grp.className='rzCmdGroup';grp.textContent=it.group;
  li.appendChild(name);li.appendChild(grp);
  li.addEventListener('click',function(){activate(i)});
  li.addEventListener('mousemove',function(){
   if(sel!==i){sel=i;render()}});
  list.appendChild(li)});
 var cur=list.children[sel];
 if(cur&&cur.scrollIntoView)
  cur.scrollIntoView({block:'nearest'})}
function openPalette(){
 collect();sel=0;input.value='';
 lastFocus=document.activeElement;
 overlay.classList.add('open');render();input.focus()}
function closePalette(){
 overlay.classList.remove('open');
 if(lastFocus&&lastFocus.focus)lastFocus.focus()}
function isOpen(){return overlay.classList.contains('open')}
function activate(i){
 var it=shown[i];
 if(!it||!it.el)return;
 recent=CmdPaletteLogic.pushRecent(recent,it.label,8);
 try{localStorage.setItem(LS_KEY,JSON.stringify(recent))}
 catch(_){}
 closePalette();
 it.el.click()}
window.rzOpenCommandPalette=openPalette;
window.__rzCmdPaletteState=function(){
 return {open:isOpen(),items:items.length,
  shown:shown.length,recent:recent.slice()}};
var btn=document.createElement('button');
btn.type='button';btn.id='rzCmdBtn';
btn.textContent='⌘ بحث أوامر';
btn.title='لوحة أوامر: بحث وتنفيذ أي زر في الشاشة الحالية (Ctrl+K)';
btn.setAttribute('aria-label',btn.title);
btn.addEventListener('click',function(){
 if(isOpen())closePalette();else openPalette()});
var menu=document.getElementById('rzMenuBar');
if(menu)menu.appendChild(btn);
else{var top=document.getElementById('rzTop');
 if(top)top.appendChild(btn)}
input.addEventListener('input',function(){sel=0;render()});
input.addEventListener('keydown',function(e){
 if(e.key==='ArrowDown'){e.preventDefault();
  sel=Math.min(sel+1,Math.max(shown.length-1,0));render()}
 else if(e.key==='ArrowUp'){e.preventDefault();
  sel=Math.max(sel-1,0);render()}
 else if(e.key==='Enter'){e.preventDefault();activate(sel)}
 else if(e.key==='Escape'){e.preventDefault();closePalette()}});
overlay.addEventListener('click',function(e){
 if(e.target===overlay)closePalette()});
document.addEventListener('keydown',function(e){
 if((e.ctrlKey||e.metaKey)&&e.code==='KeyK'){
  e.preventDefault();
  if(isOpen())closePalette();else openPalette()}});
})();
