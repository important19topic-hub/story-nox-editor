
/*__TIMELINE_EXTEND_V1__ تمديد مدة التايملاين بسحب حافة نهاية الكليب.
   يعترض .handle.hend فقط بمستمع window capture فيسبق سحب القص
   الملجوم عند مدة التايملاين؛ hstart/النقل لا يُلمسان. السقف المعلن
   MAX_TIMELINE_SEC. يعتمد على globals الواجهة عند الاستدعاء: TL, SEL,
   editOp, show. RTL: التمديد سحب لليسار على الشاشة (زمن لاحق). */
(function(){
'use strict';
var MAX_TIMELINE_SEC=7200,MIN_CLIP_JS=0.1;
function clamp(v,a,b){return Math.min(b,Math.max(a,v))}
function r3(v){return Math.round(v*1000)/1000}
/* منطق تمديد نقي — مرآة extend_trim في بايثون حرفيًا */
function computeExtendTrim(o){
 var duration=o.end-o.start,target=o.end+o.rawDt,snappedTo=null,best=null;
 (o.snapTargets||[]).forEach(function(t){
  var d=Math.abs(t-target);
  if(d<=o.snapThreshold&&(best===null||d<best[0]))best=[d,t]});
 if(best){target=best[1];snappedTo=r3(best[1])}
 else if(o.grid)target=Math.round(target/o.grid)*o.grid;
 var lo=(o.minClip||MIN_CLIP_JS)-duration;
 var hi=(o.maxTimeline||MAX_TIMELINE_SEC)-o.end;
 var rawDelta=target-o.end;
 var delta=r3(clamp(rawDelta,lo,hi));
 var newEnd=r3(o.end+delta);
 var other=(o.otherMaxEnd!=null?o.otherMaxEnd:o.timelineDur);
 var timelineAfter=r3(Math.max(other,newEnd));
 return{delta:delta,newStart:o.start,newEnd:newEnd,
  newDuration:r3(newEnd-o.start),timelineBefore:o.timelineDur,
  timelineAfter:timelineAfter,
  extendedBy:r3(Math.max(0,timelineAfter-o.timelineDur)),
  clampedToMax:rawDelta>hi,snappedTo:snappedTo,
  previewDur:r3(Math.max(o.timelineDur,timelineAfter)),
  maxTimeline:o.maxTimeline||MAX_TIMELINE_SEC}}
var API={computeExtendTrim:computeExtendTrim,
 MAX_TIMELINE_SEC:MAX_TIMELINE_SEC,MIN_CLIP:MIN_CLIP_JS};
if(typeof module!=='undefined'&&module.exports)module.exports=API;
if(typeof document==='undefined')return;
window.__timelineExtend=API;
function getTL(){return (typeof TL!=='undefined')?TL:null}
function findClip(el,lane){
 var tl=getTL();if(!tl)return null;
 var id=el.dataset?el.dataset.clipId:null;
 var all=[];tl.tracks.forEach(function(tr){tr.clips.forEach(function(c){all.push(c)})});
 if(id){var f=all.filter(function(c){return c.id===id})[0];if(f)return f}
 var dur=Math.max(tl.duration,0.1);
 var right=parseFloat(el.style.right)||0,width=parseFloat(el.style.width)||0;
 var trackId=lane&&lane.dataset?lane.dataset.trackId:null;
 var best=null,bestD=1e9;
 all.forEach(function(c){if(trackId&&c.track_id!==trackId)return;
  var d=Math.abs(c.start/dur*100-right)+Math.abs(c.duration/dur*100-width);
  if(d<bestD){bestD=d;best=c}});
 return bestD<2?best:null}
var tip=null,snapLine=null;
function ensureHelpers(){
 if(!tip){tip=document.createElement('div');tip.id='extendTip';
  document.body.appendChild(tip)}
 if(!snapLine){snapLine=document.createElement('div');snapLine.id='extendSnap'}}
window.addEventListener('pointerdown',function(e){
 var handle=e.target&&e.target.closest?e.target.closest('.handle.hend'):null;
 if(!handle)return;
 var el=handle.closest('.clip'),lane=handle.closest('.lane');
 var tl=getTL();if(!el||!lane||!tl)return;
 var c=findClip(el,lane);if(!c)return;   /* لا بيانات: اترك القائم يعمل */
 if(e.button!==undefined&&e.button!==0)return;
 e.preventDefault();e.stopPropagation();
 if(e.stopImmediatePropagation)e.stopImmediatePropagation();
 ensureHelpers();
 var dur0=Math.max(tl.duration,0.1);
 var laneW=Math.max(lane.getBoundingClientRect().width,1);
 /* هامش معاينة: للكليب الأخير من الإمساك (نهايته عند حافة المسار
    فلا مكان للتمديد بلا تحجيم)، ولغيره يبدأ viewDur=dur0 ويكبر عند
    تجاوز المدة الحالية فقط — فقصّ كليب داخلي لا يغيّر التحجيم. */
 var isLast=c.end>=dur0-0.001;
 var viewDur=isLast?Math.min(MAX_TIMELINE_SEC,
   dur0+Math.max(0,Math.min(MAX_TIMELINE_SEC-dur0,Math.max(5,dur0*0.35))))
   :dur0;
 var x0=e.clientX,pid=e.pointerId,done=false,result=null;
 SEL=c;
 document.querySelectorAll('.clip.sel').forEach(function(x){x.classList.remove('sel')});
 el.classList.add('sel');
 var clipEls=[];
 document.querySelectorAll('.clip').forEach(function(x){
  clipEls.push({el:x,clip:findClip(x,x.closest?x.closest('.lane'):null),
   right:x.style.right,width:x.style.width})});
 var targets=[dur0],otherMax=0;
 var vid=document.getElementById('vid');
 if(vid&&isFinite(vid.currentTime))targets.push(r3(vid.currentTime));
 tl.tracks.forEach(function(tr){tr.clips.forEach(function(o){
  if(o.id!==c.id){targets.push(o.start);targets.push(o.end);
   if(o.end>otherMax)otherMax=o.end}})});
 try{handle.setPointerCapture(pid)}catch(_){}
 lane.appendChild(snapLine);
 function compute(ev){
  var rawDt=-(ev.clientX-x0)/laneW*viewDur; /* RTL: يسار = لاحقًا */
  return computeExtendTrim({start:c.start,end:c.end,rawDt:rawDt,
   timelineDur:dur0,otherMaxEnd:otherMax,
   snapTargets:ev.altKey?[]:targets,
   snapThreshold:8/laneW*viewDur,grid:ev.altKey?0.01:0.05,
   maxTimeline:MAX_TIMELINE_SEC})}
 function preview(ev){
  result=compute(ev);
  /* نمو التحجيم عند الاقتراب من حافة العرض أثناء تمديد فعلي، مع
     إعادة تثبيت x0 حتى يبقى rawDt نفسه وتبقى الحافة تحت المؤشر */
  if(result.extendedBy>0&&result.newEnd>viewDur*0.92
     &&viewDur<MAX_TIMELINE_SEC){
   var newView=Math.min(MAX_TIMELINE_SEC,
     Math.max(viewDur*1.6,result.newEnd*1.25));
   if(newView>viewDur){
    x0=ev.clientX-(ev.clientX-x0)*viewDur/newView;
    viewDur=newView;result=compute(ev)}}
  clipEls.forEach(function(it){if(!it.clip)return;
   var s=it.clip.id===c.id?result.newStart:it.clip.start;
   var d=it.clip.id===c.id?result.newDuration:it.clip.duration;
   it.el.style.right=(s/viewDur*100)+'%';
   it.el.style.width=Math.max(d/viewDur*100,0.5)+'%'});
  if(result.snappedTo!==null&&result.snappedTo<=viewDur){
   snapLine.style.display='block';
   snapLine.style.right=(result.snappedTo/viewDur*100)+'%'}
  else snapLine.style.display='none';
  tip.style.display='block';
  tip.style.left=(ev.clientX+12)+'px';tip.style.top=(ev.clientY-34)+'px';
  tip.textContent=(result.extendedBy>0?'تمديد نهاية ':'قص نهاية ')+c.id+': '+
   result.newStart.toFixed(2)+'–'+result.newEnd.toFixed(2)+'ث · كليب '+
   result.newDuration.toFixed(2)+'ث · تايملاين '+dur0.toFixed(2)+'←'+
   result.timelineAfter.toFixed(2)+'ث'+
   (result.extendedBy>0?' (+'+result.extendedBy.toFixed(2)+')':'')+
   ' · Δ '+(result.delta>=0?'+':'')+result.delta.toFixed(2)+
   (result.snappedTo!==null?' · سناب '+result.snappedTo.toFixed(2):'')+
   (result.clampedToMax?' · سقف '+MAX_TIMELINE_SEC+'ث':'');
  var si=document.getElementById('selInfo');
  if(si)si.textContent='المحدد: '+c.id+' · '+result.newStart+'–'+
   result.newEnd+'ث (معاينة '+(result.extendedBy>0?'تمديد':'قص')+
   '، تايملاين '+result.timelineAfter+'ث)'}
 function cleanup(){handle.removeEventListener('pointermove',mv);
  handle.removeEventListener('pointerup',up);
  handle.removeEventListener('pointercancel',cancel);
  document.removeEventListener('keydown',esc,true);
  tip.style.display='none';snapLine.style.display='none';
  if(snapLine.parentNode)snapLine.parentNode.removeChild(snapLine)}
 function restore(){clipEls.forEach(function(it){
   it.el.style.right=it.right;it.el.style.width=it.width});
  var si=document.getElementById('selInfo');
  if(si)si.textContent='المحدد: '+c.id+' · '+c.start+'–'+c.end+'ث'}
 function mv(ev){if(ev.pointerId===pid)preview(ev)}
 function cancel(ev){if(ev&&ev.pointerId!==undefined&&ev.pointerId!==pid)return;
  if(done)return;done=true;cleanup();restore()}
 function esc(ev){if(ev.key==='Escape'){ev.stopPropagation();cancel()}}
 function up(ev){if(ev.pointerId!==pid||done)return;done=true;
  preview(ev);cleanup();restore();
  window.__suppressClickUntil=Date.now()+350;
  if(result&&result.delta!==0&&typeof editOp==='function')
   editOp({op:'trim',clip_id:c.id,edge:'end',delta:result.delta},
    (result.extendedBy>0?'مُدّد التايملاين إلى '
     +result.timelineAfter+'ث بقص ':'قُصّ ')+c.id)}
 handle.addEventListener('pointermove',mv);
 handle.addEventListener('pointerup',up);
 handle.addEventListener('pointercancel',cancel);
 document.addEventListener('keydown',esc,true);
 preview(e);
},true);
})();
