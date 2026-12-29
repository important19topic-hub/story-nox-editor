
/* __APP_SHELL_RESOLVE__ هيكل تطبيق: حالة/مقابض/تبويبات/سياق/اختصارات */
(function(){
"use strict";
var LS_KEY='storynox.layout.v1';
function clamp(v,lo,hi){v=+v||0;return Math.min(Math.max(v,lo),hi)}
function fmtTc(t,fps){t=Math.max(+t||0,0);fps=fps||24;var q=Math.floor(t);
 function p(n){return (n<10?'0':'')+n}
 return p(Math.floor(q/3600))+':'+p(Math.floor(q/60)%60)+':'+p(q%60)
  +':'+p(Math.floor((t-q)*fps))}
window.__rzAppShell={clamp:clamp,fmtTc:fmtTc,lsKey:LS_KEY};
function layout(){try{return JSON.parse(localStorage.getItem(LS_KEY))
 ||{}}catch(_){return{}}}
function saveLayout(patch){var l=layout();for(var k in patch)l[k]=patch[k];
 try{localStorage.setItem(LS_KEY,JSON.stringify(l))}catch(_){}
 return l}
function el(id){return document.getElementById(id)}
function clickId(id){var b=el(id);if(b&&!b.disabled)b.click();
 else if(typeof show==='function')show('الزر '+id+' غير متاح حاليًا')}
var main=el('rzMain'),workspace=el('rzWorkspace'),dock=el('rzTimelineDock'),
 submenu=el('rzSubmenu'),pageBar=el('rzPageBar');
if(!main||!dock)return;
/* ---- استعادة تخطيط محفوظ ---- */
var saved=layout();
if(saved.colL)document.body.style.setProperty('--rz-col-l',
 clamp(saved.colL,140,520)+'px');
if(saved.colR){var cr=clamp(saved.colR,150,560)+'px';
 document.body.style.setProperty('--rz-col-r',cr);
 document.body.style.setProperty('--rz-col-side',cr)}
if(saved.dockH)dock.style.height=clamp(saved.dockH,120,
 Math.round(innerHeight*0.62))+'px';
/* ---- شريط حالة سفلي كتطبيق ---- */
var bar=document.createElement('footer');bar.id='rzStatusBar';
bar.setAttribute('aria-label','شريط حالة البرنامج');
bar.innerHTML=
 '<span class="rzStat"><span class="rzDot" id="rzSaveDot"></span>'
 +'<b id="rzStatusProject">Story Nox</b></span>'
 +'<span class="rzStat" id="rzStatusSave">محفوظ ذرّيًا</span>'
 +'<button type="button" id="rzStatusSaveBtn" '
 +'title="حفظ فوري عبر autosave (Ctrl+S)">💾 حفظ</button>'
 +'<span class="rzStat" id="rzStatusTc">00:00:00:00</span>'
 +'<span class="rzStat" id="rzStatusDur"></span>'
 +'<span class="rzStat" id="rzStatusRes"></span>'
 +'<label class="rzStat">معاينة <select id="rzPreviewScale" '
 +'title="حجم المعاينة">'
 +'<option value="100">100%</option><option value="75">75%</option>'
 +'<option value="50">50%</option></select></label>'
 +'<span class="rzStat" id="rzStatusSel"></span>'
 +'<span class="rzSpacer"></span>'
 +'<span class="rzStat" id="rzStatusPage"></span>'
 +'<button type="button" id="rzFocusBtn" aria-pressed="false" '
 +'title="تركيز المعاينة وإخفاء البانلات (`)">🎯 تركيز</button>'
 +'<button type="button" id="rzFullBtn" '
 +'title="ملء الشاشة (Alt+F)">⛶ ملء شاشة</button>'
 +'<button type="button" id="rzLayoutReset" '
 +'title="إعادة أحجام البانلات والتايملاين للافتراضي">↺ تخطيط</button>'
 +'<button type="button" id="rzShortBtn" '
 +'title="اختصارات لوحة المفاتيح (?)">⌨ اختصارات</button>';
if(pageBar&&pageBar.parentNode===document.body)
 document.body.insertBefore(bar,pageBar);
else document.body.appendChild(bar);
var saveState=el('rzStatusSave'),saveDot=el('rzSaveDot');
function setSave(txt,dirty){saveState.textContent=txt;
 saveDot.classList.toggle('dirty',!!dirty)}
function doSave(){
 setSave('جارٍ الحفظ…',true);
 function localFallback(why){saveLayout({savedAt:Date.now()});
  setSave('وضع ملف: حُفظ التخطيط محليًا ('+why+')',false)}
 if(typeof api!=='function'){localFallback('بلا خادم');return}
 api('/api/autosave',{reason:'statusbar'}).then(function(){
  var d=new Date();
  setSave('حُفظ '+d.toLocaleTimeString('ar-SA',{hour:'2-digit',
   minute:'2-digit',second:'2-digit'}),false);
 }).catch(function(){localFallback('تعذّر الخادم')})}
el('rzStatusSaveBtn').addEventListener('click',doSave);
document.addEventListener('input',function(){setSave('تعديلات غير محفوظة',
 true)},true);
/* حجم المعاينة: فعلي على previewWrap ومحفوظ */
var scaleSel=el('rzPreviewScale');
function applyScale(v){var w=el('previewWrap');if(!w)return;
 v=clamp(v,50,100);w.style.width=v+'%';w.style.marginInline='auto';
 scaleSel.value=String(v)}
scaleSel.addEventListener('change',function(){
 applyScale(+scaleSel.value);saveLayout({previewScale:+scaleSel.value})});
if(saved.previewScale)applyScale(saved.previewScale);
/* ---- تركيز Preview + ملء شاشة ---- */
var focusBtn=el('rzFocusBtn');
function setFocus(on){document.body.classList.toggle(
 'rz-focus-preview',!!on);
 focusBtn.setAttribute('aria-pressed',on?'true':'false');
 focusBtn.textContent=on?'🎯 خروج من التركيز':'🎯 تركيز';
 if(window.syncPlayhead)syncPlayhead()}
focusBtn.addEventListener('click',function(){
 setFocus(!document.body.classList.contains('rz-focus-preview'))});
function toggleFull(){
 if(document.fullscreenElement){document.exitFullscreen().catch(
  function(){});return}
 var p=document.documentElement.requestFullscreen
  ?document.documentElement.requestFullscreen():null;
 if(p&&p.catch)p.catch(function(){setFocus(true);
  setSave('ملء الشاشة غير متاح هنا — فُعّل التركيز',false)})}
el('rzFullBtn').addEventListener('click',toggleFull);
el('rzLayoutReset').addEventListener('click',function(){
 try{localStorage.removeItem(LS_KEY)}catch(_){}
 document.body.style.removeProperty('--rz-col-l');
 document.body.style.removeProperty('--rz-col-r');
 document.body.style.removeProperty('--rz-col-side');
 dock.style.height='';applyScale(100);setFocus(false);
 setSave('أُعيد التخطيط للافتراضي',false);positionSplitters()});
/* ---- مقابض سحب: تايملاين أفقي + بانلات عمودية ---- */
var splitDock=document.createElement('div');splitDock.id='rzSplitDock';
splitDock.title='اسحب لتغيير ارتفاع التايملاين (يُحفظ محليًا)';
splitDock.setAttribute('role','separator');
splitDock.setAttribute('aria-label','مقبض ارتفاع التايملاين');
main.insertBefore(splitDock,dock);
function dragify(handle,onMove,onDone){
 handle.addEventListener('pointerdown',function(e){
  e.preventDefault();handle.classList.add('dragging');
  try{handle.setPointerCapture(e.pointerId)}catch(_){}
  var x0=e.clientX,y0=e.clientY;
  function mv(ev){onMove(ev.clientX-x0,ev.clientY-y0,ev)}
  function up(){handle.classList.remove('dragging');
   handle.removeEventListener('pointermove',mv);
   handle.removeEventListener('pointerup',up);
   handle.removeEventListener('pointercancel',up);
   if(onDone)onDone()}
  handle.addEventListener('pointermove',mv);
  handle.addEventListener('pointerup',up);
  handle.addEventListener('pointercancel',up)})}
var dockH0=0;
splitDock.addEventListener('pointerdown',function(){
 dockH0=dock.getBoundingClientRect().height;
 dock.classList.remove('compact','expanded')},true);
dragify(splitDock,function(dx,dy){
 var h=clamp(dockH0-dy,120,Math.round(innerHeight*0.62));
 dock.style.height=h+'px';
 if(window.syncPlayhead)syncPlayhead()},
 function(){saveLayout({dockH:Math.round(
  dock.getBoundingClientRect().height)})});
var sizeBtn=el('rzTimelineSize');
if(sizeBtn)sizeBtn.addEventListener('click',function(){
 dock.style.height='';saveLayout({dockH:null})});
function mkSplitV(id,title){var h=document.createElement('div');
 h.className='rzSplitV';h.id=id;h.title=title;
 h.setAttribute('role','separator');h.setAttribute('aria-label',title);
 if(workspace)workspace.appendChild(h);return h}
var splitL=mkSplitV('rzSplitL','اسحب لتغيير عرض بانل اليسار (يُحفظ)'),
 splitR=mkSplitV('rzSplitR','اسحب لتغيير عرض بانل اليمين (يُحفظ)');
var colL0=0,colR0=0;
function slotVisible(names){var page=document.querySelector(
 '.rzPage.active');if(!page)return null;
 for(var i=0;i<names.length;i++){var s=page.querySelector(
  '.rzSlot[data-slot="'+names[i]+'"]');
  if(s&&s.getBoundingClientRect().width>40)return s}return null}
function positionSplitters(){
 if(!workspace||innerWidth<=900
  ||document.body.classList.contains('rz-focus-preview')){
  splitL.style.display='none';splitR.style.display='none';return}
 var wr=workspace.getBoundingClientRect();
 var left=slotVisible(['pool','layers']);
 var right=slotVisible(['effects','inspector','side']);
 if(left){var lr=left.getBoundingClientRect();
  splitL.style.display='block';
  splitL.style.left=(lr.left-wr.left-4)+'px'}
 else splitL.style.display='none';
 if(right){var rr=right.getBoundingClientRect();
  splitR.style.display='block';
  splitR.style.left=(rr.right-wr.left-4)+'px'}
 else splitR.style.display='none'}
splitL.addEventListener('pointerdown',function(){
 var s=slotVisible(['pool','layers']);
 colL0=s?s.getBoundingClientRect().width:260},true);
dragify(splitL,function(dx){ /* بانل البداية يمين الشاشة في RTL */
 var w=clamp(colL0-dx,140,520);
 document.body.style.setProperty('--rz-col-l',w+'px');
 positionSplitters()},
 function(){saveLayout({colL:Math.round(clamp(
  parseFloat(getComputedStyle(document.body)
   .getPropertyValue('--rz-col-l'))||colL0,140,520))});
  positionSplitters()});
splitR.addEventListener('pointerdown',function(){
 var s=slotVisible(['effects','inspector','side']);
 colR0=s?s.getBoundingClientRect().width:300},true);
dragify(splitR,function(dx){
 var w=clamp(colR0+dx,150,560)+'px';
 document.body.style.setProperty('--rz-col-r',w);
 document.body.style.setProperty('--rz-col-side',w);
 positionSplitters()},
 function(){saveLayout({colR:Math.round(clamp(
  parseFloat(getComputedStyle(document.body)
   .getPropertyValue('--rz-col-side'))||colR0,150,560))});
  positionSplitters()});
window.addEventListener('resize',positionSplitters,{passive:true});
/* ---- تبويبات بانلات بأسلوب Resolve (تنقّل فعلي لبطاقات البانل) ---- */
function cardTitle(card,i){var b=card.querySelector(
 ':scope > b, :scope > strong, :scope > h2, :scope > h3');
 var t=b?b.textContent.trim():'';
 return (t||('قسم '+(i+1))).slice(0,34)}
document.querySelectorAll('.rzPage .rzSlot').forEach(function(slot){
 var cards=Array.prototype.filter.call(slot.children,function(c){
  return c.classList&&c.classList.contains('card')});
 if(cards.length<2)return;
 var tabs=document.createElement('div');tabs.className='rzPanelTabs';
 tabs.setAttribute('role','tablist');
 cards.forEach(function(card,i){
  var t=document.createElement('button');t.type='button';
  t.className='rzPanelTab'+(i===0?' active':'');
  t.textContent=cardTitle(card,i);t.title='الانتقال إلى: '+t.textContent;
  t.setAttribute('role','tab');
  t.addEventListener('click',function(){
   tabs.querySelectorAll('.rzPanelTab').forEach(function(x){
    x.classList.remove('active')});
   t.classList.add('active');
   card.scrollIntoView({block:'nearest',behavior:'smooth'});
   card.classList.add('rzCardFlash');
   setTimeout(function(){card.classList.remove('rzCardFlash')},900)});
  tabs.appendChild(t)});
 slot.insertBefore(tabs,slot.firstChild)});
/* تبويبا التايملاين في رأس الدوك: نظرة عامة / تفصيلي */
var dockHead=el('rzTimelineDockHead');
if(dockHead){var dt=document.createElement('span');
 dt.className='rzPanelTabs';dt.style.cssText=
  'display:inline-flex;margin:0;border:0;background:transparent;'
  +'position:static;padding:0';
 [['نظرة عامة','tlOverview'],['تفصيلي','tlDetail']].forEach(
  function(pair,i){var t=document.createElement('button');
   t.type='button';t.className='rzPanelTab'+(i===1?' active':'');
   t.textContent=pair[0];
   t.addEventListener('click',function(){
    dt.querySelectorAll('.rzPanelTab').forEach(function(x){
     x.classList.remove('active')});
    t.classList.add('active');
    var target=el(pair[1]);
    if(target)target.scrollIntoView({block:'start',
     behavior:'smooth'})});
   dt.appendChild(t)});
 dockHead.insertBefore(dt,dockHead.children[1]||null)}
/* ---- قائمة سياق للكليبات والمسارات ---- */
var ctx=document.createElement('div');ctx.id='rzCtxMenu';
ctx.setAttribute('role','menu');document.body.appendChild(ctx);
function closeCtx(){ctx.classList.remove('open');ctx.innerHTML=''}
function openCtx(x,y,head,items){
 ctx.innerHTML='<div class="rzCtxHead"></div>';
 ctx.firstChild.textContent=head;
 items.forEach(function(it){var b=document.createElement('button');
  b.type='button';b.disabled=!!it.disabled;
  b.innerHTML='<span></span>'+(it.key?'<kbd></kbd>':'');
  b.firstChild.textContent=it.label;
  if(it.key)b.lastChild.textContent=it.key;
  b.addEventListener('click',function(){closeCtx();it.fn()});
  ctx.appendChild(b)});
 ctx.classList.add('open');
 var r=ctx.getBoundingClientRect();
 ctx.style.left=clamp(x,4,Math.max(innerWidth-r.width-4,4))+'px';
 ctx.style.top=clamp(y,4,Math.max(innerHeight-r.height-4,4))+'px'}
function findClip(id){if(typeof TL==='undefined'||!TL)return null;
 var all=(TL.tracks||[]).concat(TL.display_tracks||[]);
 for(var i=0;i<all.length;i++){var cs=all[i].clips||[];
  for(var j=0;j<cs.length;j++)if(cs[j].id===id)return cs[j]}return null}
function selectClip(c){if(!c)return;
 try{SEL=c}catch(_){}
 document.querySelectorAll('.clip.sel').forEach(function(x){
  x.classList.toggle('sel',x.dataset.clipId===c.id)});
 var si=el('selInfo');if(si)si.textContent='المحدد: '+c.id+' · '
  +c.start+'–'+c.end+'ث'}
document.addEventListener('contextmenu',function(e){
 var clipEl=e.target.closest?e.target.closest(
  '.clip[data-clip-id],.ovClip[data-clip-id]'):null;
 var trackEl=e.target.closest?e.target.closest('.track'):null;
 if(clipEl){e.preventDefault();
  var c=findClip(clipEl.dataset.clipId);
  var head=c?(c.id+' · '+c.kind+' · '+c.start+'–'+c.end+'ث')
   :clipEl.dataset.clipId;
  openCtx(e.clientX,e.clientY,head,[
   {label:'▶ تشغيل من بداية الكليب',fn:function(){
     if(c&&typeof seek==='function')seek(c.start)}},
   {label:'✂ قصّ عند المؤشر',key:'C',fn:function(){
     selectClip(c);clickId('bSplit')}},
   {label:'🔊 فصل/ربط الصوت',fn:function(){
     selectClip(c);clickId('bUnlink')}},
   {label:'✏ تحرير نص الكابشن',fn:function(){
     selectClip(c);clickId('bCapText')}},
   {label:'⧉ نسخ معرّف الكليب',fn:function(){
     var id=clipEl.dataset.clipId;
     if(navigator.clipboard)navigator.clipboard.writeText(id)
      .then(function(){if(typeof show==='function')
       show('نُسخ المعرّف: '+id)});
     else if(typeof show==='function')show('المعرّف: '+id)}},
   {label:'🗑 حذف الكليب',key:'Del',fn:function(){
     selectClip(c);clickId('bDelete')}}]);
  return}
 if(trackEl){e.preventDefault();
  var btns=trackEl.querySelectorAll('.trackBtn');
  var slot=trackEl.dataset.slot||'مسار';
  var labels=['🔒 قفل/فتح المسار','🔇 كتم/إلغاء كتم المسار',
   '👁 إخفاء/إظهار المسار'];
  var items=labels.map(function(label,i){return{label:label,
   disabled:!btns[i]||btns[i].disabled,
   fn:(function(b){return function(){if(b)b.click()}})(btns[i])}});
  items.push({label:'⏮ الذهاب لبداية التايملاين',key:'Home',
   fn:function(){if(typeof seek==='function')seek(0)}});
  openCtx(e.clientX,e.clientY,'مسار '+slot,items)}});
document.addEventListener('pointerdown',function(e){
 if(ctx.classList.contains('open')&&!ctx.contains(e.target))closeCtx()},
 true);
window.addEventListener('resize',closeCtx);
/* ---- اختصارات معلنة + مفاتيح جديدة بلا تعارض مع القائمة ---- */
var SHORTCUTS=[
 ['Space','تشغيل / إيقاف'],['J / K / L','Shuttle عكسي/إيقاف/أمامي'],
 ['← / →','فريم (Shift = ثانية)'],['Home / End','بداية / نهاية'],
 ['I / O','حلقة تشغيل (Alt+I/O مسح)'],['F','متابعة المؤشر'],
 ['1–8','صفحات Media…Deliver'],['C','قصّ المحدد عند المؤشر'],
 ['Delete','حذف الكليب المحدد'],['Ctrl+Z / Ctrl+Shift+Z','تراجع/إعادة'],
 ['Ctrl+S','حفظ فوري (autosave)'],['`','تركيز المعاينة'],
 ['Alt+F','ملء الشاشة'],['?','هذه القائمة'],['Esc','إغلاق/خروج']];
var sh=document.createElement('div');sh.id='rzShortcuts';
sh.innerHTML='<div class="rzShortBox" role="dialog" '
 +'aria-label="اختصارات لوحة المفاتيح"><h2>⌨ اختصارات المونتاج</h2>'
 +'<table>'+SHORTCUTS.map(function(s){
   return '<tr><td><kbd>'+s[0]+'</kbd></td><td>'+s[1]+'</td></tr>'})
  .join('')+'</table>'
 +'<button type="button" id="rzShortClose">إغلاق (Esc)</button></div>';
document.body.appendChild(sh);
function setShortcuts(on){sh.classList.toggle('open',!!on)}
el('rzShortBtn').addEventListener('click',function(){
 setShortcuts(true)});
el('rzShortClose').addEventListener('click',function(){
 setShortcuts(false)});
sh.addEventListener('pointerdown',function(e){
 if(e.target===sh)setShortcuts(false)});
document.addEventListener('keydown',function(e){
 var tg=e.target||{};
 if(/INPUT|TEXTAREA|SELECT/.test(tg.tagName||'')
  ||tg.isContentEditable)return;
 if((e.ctrlKey||e.metaKey)&&(e.code==='KeyS'
  ||(e.key||'').toLowerCase()==='s')){
  e.preventDefault();doSave();return}
 if(e.ctrlKey||e.metaKey)return;
 if(e.altKey&&(e.code==='KeyF')){e.preventDefault();toggleFull();return}
 if(e.key==='Escape'){closeCtx();setShortcuts(false);
  if(document.body.classList.contains('rz-focus-preview'))
   setFocus(false);return}
 if(e.key==='`'){e.preventDefault();
  setFocus(!document.body.classList.contains(
   'rz-focus-preview'));return}
 if(e.key==='?'){e.preventDefault();
  setShortcuts(!sh.classList.contains('open'));return}
 if(e.code==='KeyC'&&!e.altKey){e.preventDefault();
  clickId('bSplit');return}
 if(e.key==='Delete'){e.preventDefault();clickId('bDelete')}});
/* ---- تحديث شريط الحالة من نفس حالة الواجهة ---- */
function tick(){
 var vid=el('vid');
 var fps=(typeof TL!=='undefined'&&TL&&TL.fps)||24;
 var dur=(typeof TL!=='undefined'&&TL&&TL.duration)||0;
 el('rzStatusTc').textContent=fmtTc(vid?vid.currentTime||0:0,fps);
 el('rzStatusDur').textContent=dur?('المدة '+fmtTc(dur,fps)):'';
 if(typeof TL!=='undefined'&&TL){
  el('rzStatusProject').textContent=TL.name||'Story Nox';
  el('rzStatusRes').textContent=TL.width&&TL.height
   ?(TL.width+'×'+TL.height+' · '+fps+'fps'):'';
  el('rzStatusSel').textContent=(typeof SEL!=='undefined'&&SEL)
   ?('المحدد: '+SEL.id):''}
 var active=document.querySelector('.rzPageBtn.active');
 el('rzStatusPage').textContent=active
  ?active.textContent.trim():'';
 positionSplitters()}
setInterval(tick,300);tick();
})();
