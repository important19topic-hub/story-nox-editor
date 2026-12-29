
/* __TIMELINE_TOOLS_PRO__ أدوات تايملاين: Selection/Blade/Trim/Snap/Linked */
(function(){
"use strict";
var TimelineToolsLogic={
 snapTime:function(t,targets,threshold){
  var best=null,bd=Infinity;
  (targets||[]).forEach(function(x){
   if(typeof x!=='number'||isNaN(x))return;
   var d=Math.abs(x-t);if(d<bd){bd=d;best=x}});
  if(best!==null&&bd<=Math.max(threshold||0,0))
   return {time:best,snapped:true,target:best};
  return {time:t,snapped:false,target:null}},
 parseTc:function(s,fps){
  fps=fps||24;s=String(s==null?'':s).trim();
  if(!s)return null;
  if(/^\d+(\.\d+)?$/.test(s))return parseFloat(s);
  var p=s.split(':');
  if(p.length<2||p.length>4)return null;
  for(var i=0;i<p.length;i++)
   if(!/^\d+$/.test(p[i]))return null;
  var n=p.map(function(x){return parseInt(x,10)});
  var frames=0,sec=0;
  if(p.length===4){frames=n[3];sec=n[0]*3600+n[1]*60+n[2];
   if(n[1]>=60||n[2]>=60||frames>=fps)return null}
  else if(p.length===3){sec=n[0]*3600+n[1]*60+n[2];
   if(n[1]>=60||n[2]>=60)return null}
  else{sec=n[0]*60+n[1];if(n[1]>=60)return null}
  return sec+frames/fps},
 fmtTc:function(t,fps){t=Math.max(+t||0,0);fps=fps||24;
  var q=Math.floor(t),f=Math.floor((t-q)*fps);
  function p(n){return (n<10?'0':'')+n}
  return p(Math.floor(q/3600))+':'+p(Math.floor(q/60)%60)+':'
   +p(q%60)+':'+p(f)},
 nearestEdge:function(clip,t){
  return Math.abs(t-clip.start)<=Math.abs(t-clip.end)
   ?'start':'end'},
 markerNav:function(times,cur,dir){
  var sorted=(times||[]).slice().sort(function(a,b){return a-b});
  if(dir>0){for(var i=0;i<sorted.length;i++)
   if(sorted[i]>cur+0.01)return sorted[i];return null}
  for(var j=sorted.length-1;j>=0;j--)
   if(sorted[j]<cur-0.01)return sorted[j];
  return null},
 clampScale:function(v){v=+v||1;
  return Math.min(1.6,Math.max(0.7,v))}
};
window.__rzTlTools=TimelineToolsLogic;
var L=TimelineToolsLogic;
function el(id){return document.getElementById(id)}
var dockHead=el('rzTimelineDockHead'),dual=el('dualTl'),vid=el('vid');
if(!dockHead||!dual||!vid)return;
var LS_KEY='storynox.tltools.v1';
var prefs={snap:true,linked:true,laneScale:1};
try{var saved=JSON.parse(localStorage.getItem(LS_KEY)||'{}');
 if(typeof saved.snap==='boolean')prefs.snap=saved.snap;
 if(typeof saved.linked==='boolean')prefs.linked=saved.linked;
 prefs.laneScale=L.clampScale(saved.laneScale)}catch(_){}
function savePrefs(){try{localStorage.setItem(LS_KEY,
 JSON.stringify(prefs))}catch(_){}}
var tool='selection',markerTimes=[],markers=[];
function say(m){if(typeof show==='function')show(m)}
function dur(){var d=(typeof TL!=='undefined'&&TL&&TL.duration)
  ||vid.duration||0;return Math.max(d,0.1)}
function fps(){return (typeof TL!=='undefined'&&TL&&TL.fps)||24}
function cur(){return vid.src?(vid.currentTime||0)
  :(window.__playT||0)}
function clipsAll(){var out=[];
 if(typeof TL==='undefined'||!TL)return out;
 (TL.display_tracks||TL.tracks||[]).forEach(function(tr){
  (tr.clips||[]).forEach(function(c){out.push(c)})});
 return out}
function findClip(id){var cs=clipsAll();
 for(var i=0;i<cs.length;i++)if(cs[i].id===id)return cs[i];
 return null}
function partnerOf(c){if(!c||!c.link_id)return null;
 var cs=clipsAll();
 for(var i=0;i<cs.length;i++)
  if(cs[i].link_id===c.link_id&&cs[i].id!==c.id&&!cs[i].derived)
   return cs[i];
 return null}
function snapTargets(excludeId){
 var out=[cur()];
 clipsAll().forEach(function(c){
  if(c.id!==excludeId){out.push(c.start);out.push(c.end)}});
 markerTimes.forEach(function(t){out.push(t)});
 if(window.__syncState){var st=window.__syncState();
  if(st.loopIn!==null&&st.loopIn!==undefined)out.push(st.loopIn);
  if(st.loopOut!==null&&st.loopOut!==undefined)out.push(st.loopOut)}
 return out}
function thresholdFor(lane){
 var w=lane?lane.getBoundingClientRect().width:0;
 return w>0?Math.min(0.5,Math.max(0.04,8/w*dur())):0.12}
function timeFromEvent(e,lane){
 var r=lane.getBoundingClientRect();
 if(!r.width)return 0;
 var t=(1-(e.clientX-r.left)/r.width)*dur();
 return Math.min(Math.max(t,0),dur())}
/* ---- شريط الأدوات داخل رأس الـDock الثابت ---- */
var bar=document.createElement('div');bar.id='rzTlToolbar';
bar.setAttribute('role','toolbar');
bar.setAttribute('aria-label','أدوات التايملاين');
bar.innerHTML=
 '<span class="rzTlGroupLabel">Timeline</span>'
 +'<button type="button" id="rzToolSelect" aria-pressed="true"'
 +' title="أداة التحديد والنقل (V)">↖ Selection تحديد</button>'
 +'<button type="button" id="rzToolBlade" aria-pressed="false"'
 +' title="شفرة: انقر كليبًا لقصّه عند موضع النقر (B)">✂ Blade قص</button>'
 +'<button type="button" id="rzToolTrim" aria-pressed="false"'
 +' title="تقليم: اسحب الكليب لتعديل أقرب حافة (T)">↔ Trim تقليم</button>'
 +'<span class="rzTlSep"></span>'
 +'<button type="button" id="rzToolSnap" title="لقط مغناطيسي للمؤشر'
 +' وحواف الكليبات والعلامات (S)">⌁ Snapping مغناطيس</button>'
 +'<button type="button" id="rzToolLinked" title="تحديد مرتبط:'
 +' الشريك المرتبط يُميَّز ويُقص/يُقلَّم مع المحدد">🔗 Linked ربط</button>'
 +'<span class="rzTlSep"></span>'
 +'<span class="rzTlGroupLabel">Markers</span>'
 +'<button type="button" id="rzMarkPrev"'
 +' title="العلامة السابقة (Alt+M)">⏮</button>'
 +'<button type="button" id="rzMarkAdd"'
 +' title="إضافة علامة عند المؤشر (M)">◆ علامة</button>'
 +'<button type="button" id="rzMarkNext"'
 +' title="العلامة التالية (Shift+M)">⏭</button>'
 +'<span class="rzTlSep"></span>'
 +'<span class="rzTlGroupLabel">Region</span>'
 +'<button type="button" id="rzRegionIn"'
 +' title="بداية منطقة الحلقة (I)">[ بداية</button>'
 +'<button type="button" id="rzRegionOut"'
 +' title="نهاية منطقة الحلقة (O)">نهاية ]</button>'
 +'<button type="button" id="rzRegionClear"'
 +' title="مسح منطقة الحلقة (Alt+I/O)">مسح المنطقة</button>'
 +'<span class="rzTlSep"></span>'
 +'<label class="rzTlGroupLabel" for="rzTcEntry">TC</label>'
 +'<input id="rzTcEntry" dir="ltr" autocomplete="off"'
 +' title="اكتب تايم كود HH:MM:SS:FF أو ثوانٍ ثم Enter للانتقال"'
 +' aria-label="إدخال التايم كود">'
 +'<span class="rzTlSep"></span>'
 +'<label class="rzTlGroupLabel" for="rzLaneScale">ارتفاع المسارات</label>'
 +'<input type="range" id="rzLaneScale" min="70" max="160" step="5"'
 +' title="ارتفاع مسارات التايملاين التفصيلي">'
 +'<button type="button" id="rzLaneFit"'
 +' title="إعادة ارتفاع المسارات للافتراضي">ملاءمة</button>'
 +'<span id="rzTlToolState" role="status"></span>';
dockHead.appendChild(bar);
var guide=document.createElement('div');guide.id='rzSnapGuide';
dual.appendChild(guide);
function showGuide(t,lane){
 if(!lane){guide.style.display='none';return}
 var r=lane.getBoundingClientRect(),
  dr=(guide.offsetParent||dual).getBoundingClientRect();
 guide.style.left=((r.left-dr.left)+r.width*(1-t/dur()))+'px';
 guide.style.display='block'}
function hideGuide(){guide.style.display='none'}
function stateText(){
 var names={selection:'Selection — اسحب للنقل والحواف للقص',
  blade:'Blade — انقر كليبًا لقصّه عند النقر',
  trim:'Trim — اسحب لتعديل أقرب حافة'};
 el('rzTlToolState').textContent=names[tool]
  +' · مغناطيس '+(prefs.snap?'مفعّل':'مطفأ')
  +' · ربط '+(prefs.linked?'مفعّل':'مطفأ')}
function applyLinked(){
 dual.querySelectorAll('.clip.linked-sel').forEach(function(x){
  x.classList.remove('linked-sel')});
 if(!prefs.linked)return;
 if(typeof SEL==='undefined'||!SEL||!SEL.link_id)return;
 dual.querySelectorAll('#tlDetail .clip').forEach(function(x){
  if(x.dataset.linkId===SEL.link_id&&x.dataset.clipId!==SEL.id)
   x.classList.add('linked-sel')})}
function setTool(name){
 tool=name;document.body.setAttribute('data-rz-tl-tool',name);
 [['rzToolSelect','selection'],['rzToolBlade','blade'],
  ['rzToolTrim','trim']].forEach(function(pair){
  el(pair[0]).setAttribute('aria-pressed',
   pair[1]===name?'true':'false')});
 hideGuide();stateText()}
function syncToggles(){
 el('rzToolSnap').setAttribute('aria-pressed',
  prefs.snap?'true':'false');
 el('rzToolLinked').setAttribute('aria-pressed',
  prefs.linked?'true':'false');stateText()}
el('rzToolSelect').addEventListener('click',function(){
 setTool('selection')});
el('rzToolBlade').addEventListener('click',function(){
 setTool('blade');say('Blade: انقر أي كليب لقصّه عند موضع النقر')});
el('rzToolTrim').addEventListener('click',function(){
 setTool('trim');say('Trim: اسحب الكليب لتعديل أقرب حافة')});
el('rzToolSnap').addEventListener('click',function(){
 prefs.snap=!prefs.snap;savePrefs();syncToggles();
 say('اللقط المغناطيسي '+(prefs.snap?'مفعّل':'مطفأ'))});
el('rzToolLinked').addEventListener('click',function(){
 prefs.linked=!prefs.linked;savePrefs();syncToggles();applyLinked();
 say('التحديد المرتبط '+(prefs.linked?'مفعّل':'مطفأ'))});
/* ---- مسطرة العلامات فوق مسطرة الزمن ---- */
var lane=document.createElement('div');lane.id='rzMarkerLane';
lane.setAttribute('aria-label','مسطرة العلامات');
lane.title='علامات المشروع — انقر علامة للانتقال إليها';
var ruler=el('ruler');
if(ruler&&ruler.parentNode===dual)dual.insertBefore(lane,ruler);
else dual.appendChild(lane);
function renderMarkers(){
 lane.innerHTML='';markerTimes=markers.map(function(m){return m.time});
 if(!markers.length){
  var empty=document.createElement('span');
  empty.className='rzMarkerEmpty';
  empty.textContent='لا علامات بعد — ◆ أو M لإضافة علامة عند المؤشر';
  lane.appendChild(empty);return}
 markers.forEach(function(m){
  var b=document.createElement('button');b.type='button';
  b.className='rzMarker';b.textContent='◆';
  b.style.right=(Math.min(m.time/dur(),1)*100)+'%';
  b.title=L.fmtTc(m.time,fps())+' — '+m.text;
  b.setAttribute('aria-label','علامة عند '+L.fmtTc(m.time,fps())
   +': '+m.text);
  b.addEventListener('click',function(){
   if(typeof seek==='function')seek(m.time);
   say('علامة '+L.fmtTc(m.time,fps())+' — '+m.text)});
  lane.appendChild(b)})}
function refreshMarkers(){
 function fromCards(){
  var cards=(typeof TL!=='undefined'&&TL&&TL.cards)||[];
  markers=cards.filter(function(c){
   return typeof c.start==='number'}).map(function(c){
   return {time:c.start,text:c.label||c.kind||'بطاقة'}});
  renderMarkers()}
 if(/^https?:$/.test(window.location.protocol)
    &&typeof api==='function'){
  api('/api/notes').then(function(ns){
   if(ns&&ns.length){markers=ns.map(function(n){
     return {time:n.time,text:n.text||'علامة'}});
    renderMarkers()}
   else fromCards()}).catch(fromCards)}
 else fromCards()}
function addMarker(){
 var t=Math.round(cur()*1000)/1000;
 var txtEl=el('noteText');
 var text=(txtEl&&txtEl.value.trim())
  ||('علامة '+L.fmtTc(t,fps()));
 if(typeof api!=='function'){say('إضافة العلامة تحتاج الخادم المحلي');
  return}
 api('/api/notes',{time:t,text:text}).then(function(){
  if(txtEl)txtEl.value='';
  say('أُضيفت علامة عند '+L.fmtTc(t,fps())+' — '+text);
  refreshMarkers();
  if(typeof loadNotes==='function')loadNotes().catch(function(){});
 }).catch(function(e){
  say('تعذّرت إضافة العلامة (الملف المصدّر بلا خادم): '+e.message)})}
function navMarker(dir){
 var t=L.markerNav(markerTimes,cur(),dir);
 if(t===null){say(dir>0?'لا علامة تالية':'لا علامة سابقة');return}
 if(typeof seek==='function')seek(t);
 say('علامة '+L.fmtTc(t,fps()))}
el('rzMarkAdd').addEventListener('click',addMarker);
el('rzMarkPrev').addEventListener('click',function(){navMarker(-1)});
el('rzMarkNext').addEventListener('click',function(){navMarker(1)});
/* ---- منطقة الحلقة: نفس مفاتيح I/O القائمة في طبقة المزامنة ---- */
function pressKey(code,alt){
 document.body.dispatchEvent(new KeyboardEvent('keydown',
  {code:code,key:code.replace('Key','').toLowerCase(),
   altKey:!!alt,bubbles:true,cancelable:true}))}
el('rzRegionIn').addEventListener('click',function(){
 pressKey('KeyI',false);say('بداية المنطقة عند '+L.fmtTc(cur(),fps()))});
el('rzRegionOut').addEventListener('click',function(){
 pressKey('KeyO',false);say('نهاية المنطقة عند '+L.fmtTc(cur(),fps()))});
el('rzRegionClear').addEventListener('click',function(){
 pressKey('KeyI',true);pressKey('KeyO',true);
 say('مُسحت منطقة الحلقة')});
/* ---- إدخال التايم كود ---- */
var tcEntry=el('rzTcEntry');
tcEntry.addEventListener('keydown',function(e){
 if(e.key==='Enter'){
  var t=L.parseTc(tcEntry.value,fps());
  if(t===null){say('تايم كود غير صالح — HH:MM:SS:FF أو ثوانٍ');
   tcEntry.value=L.fmtTc(cur(),fps());return}
  t=Math.min(t,dur());
  if(typeof seek==='function')seek(t);
  say('انتقال إلى '+L.fmtTc(t,fps()));tcEntry.blur()}
 else if(e.key==='Escape'){tcEntry.value=L.fmtTc(cur(),fps());
  tcEntry.blur()}
 e.stopPropagation()});
setInterval(function(){
 if(document.activeElement!==tcEntry)
  tcEntry.value=L.fmtTc(cur(),fps())},300);
tcEntry.value=L.fmtTc(cur(),fps());
/* ---- ارتفاع المسارات ---- */
var scaleInput=el('rzLaneScale');
function applyScale(v){
 prefs.laneScale=L.clampScale(v);
 document.body.style.setProperty('--rz-lane-scale',
  String(prefs.laneScale));
 scaleInput.value=String(Math.round(prefs.laneScale*100));
 if(window.syncPlayhead)syncPlayhead()}
scaleInput.addEventListener('input',function(){
 applyScale(scaleInput.value/100)});
scaleInput.addEventListener('change',function(){
 savePrefs();say('ارتفاع المسارات '
  +Math.round(prefs.laneScale*100)+'%')});
el('rzLaneFit').addEventListener('click',function(){
 applyScale(1);savePrefs();say('ارتفاع المسارات افتراضي 100%')});
applyScale(prefs.laneScale);
/* ---- سلوك Blade/Trim على الكليبات التفصيلية ---- */
function selectClip(clipEl,c){
 SEL=c;
 dual.querySelectorAll('.clip.sel').forEach(function(x){
  x.classList.remove('sel')});
 clipEl.classList.add('sel');
 var info=el('selInfo');
 if(info)info.textContent='المحدد: '+c.id+' · '+c.start+'–'+c.end+'ث';
 applyLinked()}
dual.addEventListener('pointermove',function(e){
 if(tool!=='blade'||!e.target.closest)return;
 var clipEl=e.target.closest('#tlDetail .clip');
 if(!clipEl){hideGuide();return}
 var laneEl=clipEl.closest('.lane');if(!laneEl)return;
 var t=timeFromEvent(e,laneEl);
 if(prefs.snap)t=L.snapTime(t,snapTargets(
  clipEl.dataset.clipId),thresholdFor(laneEl)).time;
 showGuide(t,laneEl)},{passive:true});
dual.addEventListener('pointerdown',function(e){
 if(tool==='selection')return;
 if(e.button!==undefined&&e.button!==0)return;
 if(!e.target.closest)return;
 var clipEl=e.target.closest('#tlDetail .clip');
 if(!clipEl)return;
 var c=findClip(clipEl.dataset.clipId);
 var laneEl=clipEl.closest('.lane');
 if(!c||!laneEl)return;
 e.preventDefault();e.stopPropagation();
 var t=timeFromEvent(e,laneEl);
 selectClip(clipEl,c);
 if(tool==='blade'){
  var at=t;
  if(prefs.snap)at=L.snapTime(at,snapTargets(c.id),
   thresholdFor(laneEl)).time;
  at=Math.round(at*1000)/1000;
  if(at<=c.start+0.05||at>=c.end-0.05){
   say('Blade: موضع القص داخل الكليب بعيدًا عن حافتيه');
   hideGuide();return}
  window.__playT=at;
  if(vid.src)vid.currentTime=at;
  if(window.syncPlayhead)syncPlayhead();
  hideGuide();
  var partner=prefs.linked?partnerOf(c):null;
  Promise.resolve(editOp({op:'split',clip_id:c.id,at:at},
   'Blade: قُصّ '+c.id+' عند '+L.fmtTc(at,fps())))
   .then(function(){
    if(partner&&at>partner.start+0.05&&at<partner.end-0.05)
     return editOp({op:'split',clip_id:partner.id,at:at},
      'Blade مرتبط: قُصّ '+partner.id+' عند نفس الموضع')});
  return}
 /* Trim: سحب يعدّل أقرب حافة، مع لقط مغناطيسي اختياري */
 var edge=L.nearestEdge(c,t);
 var x0=e.clientX,laneW=laneEl.getBoundingClientRect().width;
 var dtAdj=0,moved=false;
 try{clipEl.setPointerCapture(e.pointerId)}catch(_){}
 function mv(ev){
  var dx=ev.clientX-x0;
  if(Math.abs(dx)>3)moved=true;
  var dt=laneW>0?(-dx/laneW*dur()):0;
  var base=edge==='start'?c.start:c.end;
  var raw=base+dt,snapped=false;
  if(prefs.snap){var s=L.snapTime(raw,snapTargets(c.id),
    thresholdFor(laneEl));
   raw=s.time;snapped=s.snapped}
  dtAdj=Math.round((raw-base)*1000)/1000;
  if(edge==='start'){
   var ns=Math.max(0,c.start+dtAdj);
   clipEl.style.right=(ns/dur()*100)+'%';
   clipEl.style.width=(Math.max(0.1,c.duration-(ns-c.start))
    /dur()*100)+'%'}
  else clipEl.style.width=(Math.max(0.1,c.duration+dtAdj)
   /dur()*100)+'%';
  if(snapped)showGuide(raw,laneEl);else hideGuide()}
 function up(){
  clipEl.removeEventListener('pointermove',mv);
  clipEl.removeEventListener('pointerup',up);
  clipEl.removeEventListener('pointercancel',up);
  hideGuide();
  if(!moved||Math.abs(dtAdj)<0.01){
   if(typeof load==='function')load().catch(function(){});
   return}
  var partner=prefs.linked?partnerOf(c):null;
  Promise.resolve(editOp({op:'trim',clip_id:c.id,edge:edge,
   delta:dtAdj},'Trim: قُصّت حافة '+edge+' من '+c.id))
   .then(function(){
    if(partner)return editOp({op:'trim',clip_id:partner.id,
     edge:edge,delta:dtAdj},
     'Trim مرتبط: قُصّت حافة '+partner.id)})}
 clipEl.addEventListener('pointermove',mv);
 clipEl.addEventListener('pointerup',up);
 clipEl.addEventListener('pointercancel',up);
},true);
/* ---- مفاتيح الأدوات + إعلانها في قائمة الاختصارات القائمة ---- */
document.addEventListener('keydown',function(e){
 var tg=e.target||{};
 if(/INPUT|TEXTAREA|SELECT/.test(tg.tagName||'')
    ||tg.isContentEditable)return;
 if(e.ctrlKey||e.metaKey)return;
 if(e.code==='KeyM'&&e.altKey){e.preventDefault();navMarker(-1);
  return}
 if(e.altKey)return;
 if(e.code==='KeyV'){e.preventDefault();setTool('selection')}
 else if(e.code==='KeyB'){e.preventDefault();setTool('blade')}
 else if(e.code==='KeyT'){e.preventDefault();setTool('trim')}
 else if(e.code==='KeyS'){e.preventDefault();
  el('rzToolSnap').click()}
 else if(e.code==='KeyM'&&e.shiftKey){e.preventDefault();
  navMarker(1)}
 else if(e.code==='KeyM'){e.preventDefault();addMarker()}});
var shTable=document.querySelector('#rzShortcuts table');
if(shTable&&!shTable.querySelector('[data-rz-tl-keys]')){
 [['V / B / T','Selection / Blade / Trim'],
  ['S','اللقط المغناطيسي Snapping'],
  ['M','علامة عند المؤشر (Shift+M تالية، Alt+M سابقة)']
 ].forEach(function(row){
  var tr=document.createElement('tr');
  tr.setAttribute('data-rz-tl-keys','1');
  var k=document.createElement('td'),d=document.createElement('td');
  var kb=document.createElement('kbd');kb.textContent=row[0];
  k.appendChild(kb);d.textContent=row[1];tr.append(k,d);
  shTable.appendChild(tr)})}
/* تحديث العلامات والربط بعد كل load قائم */
if(typeof load==='function'){var _tlToolsLoad=load;
 load=async function(){var r=await _tlToolsLoad.apply(this,arguments);
  refreshMarkers();applyLinked();return r}}
if(window.MutationObserver){
 var detail=el('tlDetail');
 if(detail)new MutationObserver(function(){applyLinked()})
  .observe(detail,{childList:true})}
setTool('selection');syncToggles();
setTimeout(refreshMarkers,600);
window.__rzTlToolsState=function(){
 return {tool:tool,snap:prefs.snap,linked:prefs.linked,
  laneScale:prefs.laneScale,markers:markerTimes.slice()}};
})();
