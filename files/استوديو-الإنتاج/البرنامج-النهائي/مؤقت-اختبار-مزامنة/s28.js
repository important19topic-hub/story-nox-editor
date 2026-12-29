
/* __CUT_TAPE_PRO__ Source Tape: شريط مصدر متسلسل + In/Out +
   Append/Insert/Overwrite/Ripple Overwrite عبر editOp القائم +
   Close-up + مؤشر متزامن مع المؤشر الأحمر */
(function(){
"use strict";
var CutTapeLogic={
 KIND_RANK:{video:0,image:1,audio:2},
 num:function(v){v=parseFloat(v);return isFinite(v)?v:0},
 r3:function(v){return Math.round(v*1000)/1000},
 collect:function(tl){
  var tracks=(tl&&(tl.tracks||tl.display_tracks))||[];
  var bySource={},order=[];
  tracks.forEach(function(tr){
   (tr.clips||[]).forEach(function(c){
    var src=String(c.source||'');
    if(!src)return;
    var start=CutTapeLogic.num(c.start);
    var end=(c.end===undefined||c.end===null)
     ?start+CutTapeLogic.num(c.duration)
     :CutTapeLogic.num(c.end);
    var item={key:String(c.track_id||tr.id||tr.slot||'')+'|'
      +c.id+'|'+start,
     id:String(c.id||''),kind:String(c.kind||''),
     label:String(c.label||c.id||''),source:src,
     trackId:String(c.track_id||tr.id||''),
     start:start,end:end,
     duration:Math.max(0,(c.duration===undefined
      ||c.duration===null)?end-start
      :CutTapeLogic.num(c.duration)),
     sourceIn:CutTapeLogic.num(c.source_in)};
    var rank=function(k){
     return CutTapeLogic.KIND_RANK[k]===undefined
      ?3:CutTapeLogic.KIND_RANK[k]};
    var prev=bySource[src];
    if(!prev){bySource[src]=item;order.push(src)}
    else if(rank(item.kind)<rank(prev.kind)
     ||(rank(item.kind)===rank(prev.kind)
      &&item.start<prev.start))bySource[src]=item})});
  return order.map(function(s){return bySource[s]})
   .filter(function(i){return i.duration>0})
   .sort(function(a,b){
    return a.start-b.start||a.id.localeCompare(b.id)})},
 layout:function(entries,pps){
  pps=Math.min(200,Math.max(12,CutTapeLogic.num(pps)||48));
  var t=0,items=entries.map(function(e){
   var it={entry:e,tapeStart:t,
    leftPx:Math.round(t*pps),
    widthPx:Math.max(26,Math.round(e.duration*pps))};
   t+=e.duration;return it});
  return {items:items,totalDur:CutTapeLogic.r3(t),
   totalPx:Math.max(0,Math.round(t*pps)),pps:pps}},
 entryAt:function(entries,tapeT){
  if(!entries.length)return null;
  var lay=CutTapeLogic.layout(entries,48),t=+tapeT||0;
  if(t<0)t=0;
  for(var i=0;i<lay.items.length;i++){
   var it=lay.items[i];
   if(t<it.tapeStart+it.entry.duration||i===lay.items.length-1)
    return {entry:it.entry,tapeStart:it.tapeStart,
     offset:Math.min(Math.max(t-it.tapeStart,0),
      it.entry.duration)}}
  return null},
 rangeOf:function(entry,inOff,outOff){
  if(!entry)return null;
  var d=entry.duration;
  var a=(inOff===null||inOff===undefined)?0
   :Math.min(Math.max(+inOff||0,0),d);
  var b=(outOff===null||outOff===undefined)?d
   :Math.min(Math.max(+outOff||0,0),d);
  if(b<=a)return null;
  return {inOff:CutTapeLogic.r3(a),outOff:CutTapeLogic.r3(b),
   sourceIn:entry.kind==='image'?0
    :CutTapeLogic.r3(entry.sourceIn+a),
   duration:CutTapeLogic.r3(b-a)}},
 editBody:function(op,entry,range,playhead,tlDur,selTrackId){
  if(!entry||!range)return null;
  var mode={append:'insert',insert:'insert',
   overwrite:'overwrite',ripple:'ripple_overwrite'}[op];
  if(!mode)return null;
  var start=(op==='append')
   ?CutTapeLogic.num(tlDur)
   :Math.max(CutTapeLogic.num(playhead),0);
  return {op:'add_clip',source:entry.source,
   track_id:selTrackId||entry.trackId||null,
   start:CutTapeLogic.r3(start),
   source_in:range.sourceIn,duration:range.duration,
   mode:mode}},
 markerFor:function(entries,programT){
  var t=+programT||0,lay=CutTapeLogic.layout(entries,48);
  for(var i=0;i<lay.items.length;i++){
   var it=lay.items[i],e=it.entry;
   if(t>=e.start&&(t<e.end
    ||(i===lay.items.length-1&&t<=e.end)))
    return CutTapeLogic.r3(it.tapeStart+(t-e.start))}
  return null},
 fmtTc:function(t,fps){
  fps=(fps>0)?fps:24;t=Math.max(+t||0,0);
  var q=Math.floor(t),f=Math.floor((t-q)*fps);
  function p(n){return (n<10?'0':'')+n}
  return p(Math.floor(q/3600))+':'+p(Math.floor(q/60)%60)
   +':'+p(q%60)+':'+p(f)}};
window.__rzCutTapeLogic=CutTapeLogic;
var host=document.getElementById('rzCutSoon');
if(!host)return;
var L=CutTapeLogic,LS='storynox.cutTape.v1';
var state={selKey:'',inOff:null,outOff:null,cursorTape:null,
 closeup:false,pps:48};
try{var saved=JSON.parse(localStorage.getItem(LS)||'null');
 if(saved){state.closeup=!!saved.closeup;
  if(saved.pps)state.pps=Math.min(200,
   Math.max(12,+saved.pps||48))}}catch(_){}
var pro=document.createElement('div');pro.id='rzCutPro';
pro.innerHTML='<b>Source Tape — شريط المصدر</b>'
 +'<small>الحد المعلن: كليبات المشروع/العينة القائمة ذات ملف '
 +'مصدر فقط، متسلسلة بترتيب بدايتها ومكرر المصدر مرة واحدة '
 +'(فيديو قبل صوت)؛ في المصدّر المضّمن بيانات عيّنة والتحرير '
 +'يحتاج تشغيل البرنامج محليًا. اسحب على الشريط للتنقل '
 +'والتمرير بالعجلة/الشريط، وحدّد In/Out ثم Append/Insert/'
 +'Overwrite/Ripple Overwrite عند المؤشر الأحمر. الصورة بلا '
 +'نطاق مصدر، والكابشن لا يُقسم في Ripple Overwrite.</small>'
 +'<div id="rzCutTape" aria-label="شريط مصدر صفحة Cut">'
 +'<div id="rzCutStrip"></div></div>'
 +'<div id="rzCutRangeLabel"></div>'
 +'<div class="rzCutBar">'
 +'<button type="button" id="rzCutIn">In عند المؤشر</button>'
 +'<button type="button" id="rzCutOut">Out عند المؤشر</button>'
 +'<button type="button" id="rzCutClear">مسح In/Out</button>'
 +'<button type="button" id="rzCutCloseup" '
 +'aria-pressed="false">Close-up</button></div>'
 +'<div class="rzCutBar">'
 +'<button type="button" id="rzCutAppend">Append</button>'
 +'<button type="button" id="rzCutInsert">Insert</button>'
 +'<button type="button" id="rzCutOverwrite">Overwrite</button>'
 +'<button type="button" id="rzCutRipple">'
 +'Ripple Overwrite</button></div>'
 +'<div class="rzCutBar"><label for="rzCutZoom">'
 +'زوم الشريط</label>'
 +'<input type="range" id="rzCutZoom" min="16" max="160" '
 +'value="48" aria-label="زوم شريط المصدر"></div>'
 +'<div id="rzCutStatus" aria-live="polite"></div>';
host.appendChild(pro);
function el(id){return document.getElementById(id)}
function esc(s){return String(s===undefined||s===null?'':s)
 .replace(/&/g,'&amp;').replace(/</g,'&lt;')
 .replace(/>/g,'&gt;').replace(/"/g,'&quot;')}
function timeline(){
 if(typeof TL!=='undefined'&&TL)return TL;
 return window.__EMBEDDED_TIMELINE__||null}
function fps(){var tl=timeline();return (tl&&tl.fps)||24}
function save(){try{localStorage.setItem(LS,JSON.stringify(
 {closeup:state.closeup,pps:state.pps}))}catch(_){}}
function say(m){el('rzCutStatus').textContent=m;
 if(typeof show==='function')show(m)}
var lastEntries=[],sig='',dragging=false,tickN=0;
function selected(){
 return lastEntries.filter(function(e){
  return e.key===state.selKey})[0]||null}
function playhead(){
 var v=el('vid');
 if(v&&v.src)return v.currentTime||0;
 return (typeof window.__playT==='number')
  ?window.__playT:0}
function rangeLabel(){
 var e=selected(),r=L.rangeOf(e,state.inOff,state.outOff);
 el('rzCutRangeLabel').textContent=e
  ?(e.id+' · In '+L.fmtTc(r?r.inOff:0,fps())
   +' → Out '+L.fmtTc(r?r.outOff:e.duration,fps())
   +' ('+(r?r.duration:0)+'s) · @'
   +L.fmtTc(playhead(),fps()))
  :'لا كليب مصدر محدد'}
function render(){
 var tl=timeline();
 lastEntries=L.collect(tl);
 if(!selected()&&lastEntries.length){
  state.selKey=lastEntries[0].key;
  state.inOff=null;state.outOff=null;
  if(state.cursorTape===null)state.cursorTape=0}
 var lay=L.layout(lastEntries,state.pps);
 var thumbs=window.__EMBEDDED_THUMBS__||{};
 var strip=el('rzCutStrip');
 strip.style.width=Math.max(lay.totalPx,1)+'px';
 strip.innerHTML=lastEntries.length?lay.items.map(function(it){
  var e=it.entry,th=thumbs[e.id];
  return '<div class="rzCutClip'
   +(e.key===state.selKey?' rzCutSel':'')
   +'" data-kind="'+esc(e.kind)+'" data-cut-key="'
   +esc(e.key)+'" style="left:'+it.leftPx+'px;width:'
   +it.widthPx+'px">'
   +(th?'<span class="rzCutThumb" style="background-image:url('
     +th+')"></span>':'')
   +'<b>'+esc(e.label)+'</b><small>'+esc(e.kind)+' · '
   +e.duration+'s · '+L.fmtTc(e.start,fps())+'</small></div>'})
  .join('')
  :'<small style="padding:8px;display:block">لا كليبات ذات ملف '
   +'مصدر في المشروع الحالي.</small>';
 var range=document.createElement('div');range.id='rzCutRange';
 var cursor=document.createElement('div');cursor.id='rzCutCursor';
 var marker=document.createElement('div');marker.id='rzCutMarker';
 marker.title='موضع المؤشر الأحمر داخل الشريط';
 strip.appendChild(range);strip.appendChild(cursor);
 strip.appendChild(marker);
 paintRange();paintCursor();paintMarker(false);rangeLabel();
 el('rzCutCloseup').setAttribute('aria-pressed',
  state.closeup?'true':'false');
 el('rzCutZoom').value=state.pps;
 if(document.body&&document.body.classList)
  document.body.classList.toggle('rz-cut-closeup',
   state.closeup)}
function paintRange(){
 var box=el('rzCutRange'),e=selected();
 if(!box)return;
 var r=L.rangeOf(e,state.inOff,state.outOff);
 if(!e||!r){box.style.display='none';return}
 var lay=L.layout(lastEntries,state.pps);
 var it=lay.items.filter(function(x){
  return x.entry.key===e.key})[0];
 if(!it){box.style.display='none';return}
 box.style.display='block';
 box.style.left=Math.round((it.tapeStart+r.inOff)
  *state.pps)+'px';
 box.style.width=Math.max(3,Math.round(r.duration
  *state.pps))+'px'}
function paintCursor(){
 var c=el('rzCutCursor');if(!c)return;
 if(state.cursorTape===null){c.style.display='none';return}
 c.style.display='block';
 c.style.left=Math.round(state.cursorTape*state.pps)+'px'}
function paintMarker(follow){
 var m=el('rzCutMarker');if(!m)return null;
 var tapeT=L.markerFor(lastEntries,playhead());
 if(tapeT===null){m.style.display='none';return null}
 m.style.display='block';
 var px=Math.round(tapeT*state.pps);
 m.style.left=px+'px';
 var tape=el('rzCutTape'),v=el('vid');
 if(follow&&tape&&v&&!v.paused&&!dragging
  &&tape.clientWidth){
  var left=tape.scrollLeft||0;
  if(px<left+8||px>left+tape.clientWidth-8)
   tape.scrollLeft=Math.max(0,px-tape.clientWidth/2)}
 return tapeT}
function refresh(force){
 var tl=timeline(),entries=L.collect(tl);
 var s=JSON.stringify([tl&&tl.name,tl&&tl.duration,
  entries.map(function(e){return e.key+e.duration})]);
 if(force||s!==sig){sig=s;render()}}
function selectEntry(entry,offset,clickTl){
 if(state.selKey!==entry.key){
  state.selKey=entry.key;state.inOff=null;state.outOff=null}
 var lay=L.layout(lastEntries,state.pps);
 var it=lay.items.filter(function(x){
  return x.entry.key===entry.key})[0];
 state.cursorTape=L.r3((it?it.tapeStart:0)+offset);
 var t=L.r3(entry.start+offset);
 if(typeof seek==='function')seek(t);
 else{window.__playT=t;
  if(window.syncPlayhead)syncPlayhead()}
 var src=el('rzSrcVid');
 if(src){try{src.currentTime=entry.sourceIn+offset}catch(_){}}
 if(clickTl&&document.querySelectorAll){
  var found=null;
  document.querySelectorAll('.clip').forEach(function(x){
   if(!found&&x.title&&x.title.indexOf(entry.id+' ')===0)
    found=x});
  if(found&&found.click)found.click()}
 render();
 say('Source Tape: '+entry.id+' عند '+L.fmtTc(t,fps())
  +' — حدّد In/Out أو حرّر مباشرة')}
function scrubTo(clientX,clickTl){
 var strip=el('rzCutStrip');
 if(!strip||!strip.getBoundingClientRect)return;
 var rect=strip.getBoundingClientRect();
 var tapeT=(clientX-rect.left)/state.pps;
 var hit=L.entryAt(lastEntries,tapeT);
 if(hit)selectEntry(hit.entry,hit.offset,clickTl)}
var stripEl=el('rzCutStrip');
stripEl.addEventListener('pointerdown',function(ev){
 dragging=true;
 if(stripEl.setPointerCapture&&ev.pointerId!==undefined){
  try{stripEl.setPointerCapture(ev.pointerId)}catch(_){}}
 if(ev.preventDefault)ev.preventDefault();
 scrubTo(ev.clientX,true)});
stripEl.addEventListener('pointermove',function(ev){
 if(dragging)scrubTo(ev.clientX,false)});
function endDrag(){dragging=false}
stripEl.addEventListener('pointerup',endDrag);
stripEl.addEventListener('pointercancel',endDrag);
function cursorOffset(){
 var e=selected();if(!e||state.cursorTape===null)return null;
 var lay=L.layout(lastEntries,state.pps);
 var it=lay.items.filter(function(x){
  return x.entry.key===e.key})[0];
 if(!it)return null;
 var off=state.cursorTape-it.tapeStart;
 if(off<0||off>e.duration)return null;
 return L.r3(off)}
el('rzCutIn').addEventListener('click',function(){
 var off=cursorOffset();
 if(off===null){say('حرّك مؤشر الشريط داخل الكليب المحدد '
  +'أولًا لتعيين In');return}
 state.inOff=off;
 if(state.outOff!==null&&state.outOff<=off)state.outOff=null;
 render();say('In الشريط عند '+L.fmtTc(off,fps())
  +' داخل '+selected().id)});
el('rzCutOut').addEventListener('click',function(){
 var off=cursorOffset();
 if(off===null){say('حرّك مؤشر الشريط داخل الكليب المحدد '
  +'أولًا لتعيين Out');return}
 if(state.inOff!==null&&off<=state.inOff){
  say('Out قبل In — حرّك المؤشر بعد In أولًا');return}
 state.outOff=off;render();
 say('Out الشريط عند '+L.fmtTc(off,fps())
  +' داخل '+selected().id)});
el('rzCutClear').addEventListener('click',function(){
 state.inOff=null;state.outOff=null;render();
 say('مُسح نطاق In/Out — النطاق كامل الكليب المحدد')});
el('rzCutCloseup').addEventListener('click',function(){
 state.closeup=!state.closeup;save();render();
 say(state.closeup
  ?'Close-up مفعّل: معاينة أكبر وتايملاين مضغوط في Cut'
  :'Close-up مطفأ: عادت أبعاد Cut المعتادة')});
el('rzCutZoom').addEventListener('input',function(ev){
 state.pps=Math.min(160,Math.max(16,+ev.target.value||48));
 save();render()});
function doEdit(op,label){
 var e=selected();
 if(!e){say('اختر كليبًا من شريط المصدر أولًا');return}
 var range=L.rangeOf(e,state.inOff,state.outOff);
 if(!range){say('نطاق In/Out غير صالح — صحّحه أولًا');return}
 var tl=timeline();
 var sel=(typeof SEL!=='undefined')?SEL:null;
 var body=L.editBody(op,e,range,playhead(),
  tl?tl.duration:0,sel?sel.track_id:null);
 if(typeof editOp!=='function'){
  say('الملف المصدّر بلا خادم — '+label
   +' يحتاج تشغيل البرنامج محليًا');return}
 editOp(body,label+' من Source Tape: '+e.id+' ('
  +range.duration+'s عند '+L.fmtTc(body.start,fps())+')');
 say(label+': أُرسل '+e.id+' بنطاق '+range.duration
  +'s إلى '+L.fmtTc(body.start,fps()))}
el('rzCutAppend').addEventListener('click',function(){
 doEdit('append','Append — إلحاق بنهاية التايملاين')});
el('rzCutInsert').addEventListener('click',function(){
 doEdit('insert','Insert — إدراج عند المؤشر')});
el('rzCutOverwrite').addEventListener('click',function(){
 doEdit('overwrite','Overwrite — استبدال تحت المؤشر')});
el('rzCutRipple').addEventListener('click',function(){
 doEdit('ripple','Ripple Overwrite — استبدال مقطع المؤشر '
  +'وإزاحة ما بعده')});
/* زر Source Tape القائم يفتح هذا الشريط في Cut بدل الانتقال
   لصفحة Photo؛ handler القائم لا يُحذف بل يُسبق بالتقاط */
var oldBtn=host.querySelector
 ?host.querySelector('[data-live="sourcetape"]'):null;
if(oldBtn)oldBtn.addEventListener('click',function(ev){
 if(ev.preventDefault)ev.preventDefault();
 if(ev.stopPropagation)ev.stopPropagation();
 if(typeof rzSwitchPage==='function')rzSwitchPage('cut');
 refresh(true);
 if(pro.scrollIntoView)pro.scrollIntoView({block:'nearest'});
 say('Source Tape: '+lastEntries.length
  +' كليب مصدر متسلسلة — اسحب للتنقل وحدّد In/Out')},true);
window.__rzCutTapeState=function(){
 return {state:JSON.parse(JSON.stringify(state)),
  total:lastEntries.length,
  ids:lastEntries.map(function(e){return e.id}),
  markerTape:L.markerFor(lastEntries,playhead()),
  range:L.rangeOf(selected(),state.inOff,state.outOff),
  status:el('rzCutStatus').textContent,
  rangeLabel:el('rzCutRangeLabel').textContent}};
window.__rzCutTapeRefresh=function(){refresh(true)};
refresh(true);
setInterval(function(){
 tickN++;
 if(tickN%10===0)refresh(false);
 paintMarker(true);
 if(tickN%4===0)rangeLabel()},150);
})();
