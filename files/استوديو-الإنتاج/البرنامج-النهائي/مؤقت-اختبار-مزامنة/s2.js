
/*__TRIM_GRAPH_V1__ سحب قص بسناب ومعاينة + Graph Editor كي فريمات.
   طبقة فوق القائم: القص فقط يُعترض (capture على .handle)، النقل لا يُلمس.
   يعتمد على globals الواجهة عند الاستدعاء فقط: TL, SEL, editOp, show, $. */
(function(){
'use strict';
var MIN_CLIP_JS=0.1;
var PROPS=['x','y','scale','opacity','speed'];
var PROP_DEF={x:0,y:0,scale:1,opacity:1,speed:1};
var PROP_RANGE={x:[-200,200],y:[-200,200],scale:[0.2,3],opacity:[0,1],speed:[0.1,4]};
var PROP_LABEL={x:'موضع X',y:'موضع Y',scale:'حجم scale',opacity:'شفافية',speed:'سرعة'};
function clamp(v,a,b){return Math.min(b,Math.max(a,v))}
function r3(v){return Math.round(v*1000)/1000}
/* منطق قص نقي — مرآة trim_delta في بايثون حرفيًا */
function computeTrimDelta(o){
 var duration=o.end-o.start;
 var edgeTime=o.edge==='start'?o.start:o.end;
 var target=edgeTime+o.rawDt,snappedTo=null,best=null;
 (o.snapTargets||[]).forEach(function(t){
  var d=Math.abs(t-target);
  if(d<=o.snapThreshold&&(best===null||d<best[0]))best=[d,t]});
 if(best){target=best[1];snappedTo=r3(best[1])}
 else if(o.grid)target=Math.round(target/o.grid)*o.grid;
 var lo,hi;
 if(o.edge==='start'){lo=Math.max(-o.start,-(o.sourceIn||0));hi=duration-MIN_CLIP_JS}
 else{lo=MIN_CLIP_JS-duration;
  hi=(o.timelineDur!=null)?o.timelineDur-o.end:Infinity}
 var delta=r3(clamp(target-edgeTime,lo,hi));
 var newStart=o.edge==='start'?r3(o.start+delta):o.start;
 var newEnd=o.edge==='end'?r3(o.end+delta):o.end;
 return{delta:delta,newStart:newStart,newEnd:newEnd,
  newDuration:r3(newEnd-newStart),snappedTo:snappedTo}}
/* منحنى بيزير — مرآة evaluate_curve في بايثون */
function bez(p0,p1,p2,p3,u){var v=1-u;
 return v*v*v*p0+3*v*v*u*p1+3*v*u*u*p2+u*u*u*p3}
function bezD(p0,p1,p2,p3,u){var v=1-u;
 return 3*v*v*(p1-p0)+6*v*u*(p2-p1)+3*u*u*(p3-p2)}
function solveU(xs,t){var lo=0,hi=1,
 u=clamp((t-xs[0])/Math.max(xs[3]-xs[0],1e-12),0,1);
 for(var k=0;k<50;k++){var x=bez(xs[0],xs[1],xs[2],xs[3],u)-t;
  if(Math.abs(x)<1e-10)break;
  if(x>0)hi=u;else lo=u;
  var d=bezD(xs[0],xs[1],xs[2],xs[3],u);
  var cand=d>1e-12?u-x/d:(lo+hi)/2;
  u=(cand>lo&&cand<hi)?cand:(lo+hi)/2}
 return u}
function normPoints(curve){var pts=curve.points.map(function(p){
  return{t:+p.t,value:+p.value,interp:p.interp||'bezier',
   'in':p['in']?[+p['in'][0],+p['in'][1]]:null,
   out:p.out?[+p.out[0],+p.out[1]]:null}});
 pts.sort(function(a,b){return a.t-b.t});
 pts.forEach(function(p,i){
  if(p.out)p.out[0]=clamp(p.out[0],0,
   i+1<pts.length?pts[i+1].t-p.t:0);
  if(p['in'])p['in'][0]=clamp(p['in'][0],
   i>0?-(p.t-pts[i-1].t):0,0)});
 return pts}
function slopeAt(pts,j){var a=pts[Math.max(0,j-1)],b=pts[Math.min(pts.length-1,j+1)];
 var dt=b.t-a.t;return dt>0?(b.value-a.value)/dt:0}
function evalCurve(curve,t){var pts=normPoints(curve);
 if(t<=pts[0].t)return pts[0].value;
 if(t>=pts[pts.length-1].t)return pts[pts.length-1].value;
 for(var i=0;i<pts.length-1;i++){var a=pts[i],b=pts[i+1];
  if(a.t<=t&&t<b.t){
   if(a.interp==='hold')return a.value;
   if(a.interp==='linear')return a.value+(b.value-a.value)*(t-a.t)/(b.t-a.t);
   var span=b.t-a.t;
   var oh=a.out||[span/3,slopeAt(pts,i)*span/3];
   var ih=b['in']||[-span/3,-slopeAt(pts,i+1)*span/3];
   var u=solveU([a.t,a.t+oh[0],b.t+ih[0],b.t],t);
   return bez(a.value,a.value+oh[1],b.value+ih[1],b.value,u)}}
 return pts[pts.length-1].value}
var API={computeTrimDelta:computeTrimDelta,evalCurve:evalCurve,
 MIN_CLIP:MIN_CLIP_JS,PROPS:PROPS};
if(typeof module!=='undefined'&&module.exports)module.exports=API;
if(typeof document==='undefined')return;
window.__trimGraph=API;
function getTL(){return (typeof TL!=='undefined')?TL:null}
function findClip(el,lane){
 var tl=getTL();if(!tl)return null;
 var id=el.dataset?el.dataset.clipId:null;
 var all=[];tl.tracks.forEach(function(tr){tr.clips.forEach(function(c){all.push(c)})});
 if(id){var f=all.filter(function(c){return c.id===id})[0];if(f)return f}
 /* احتياط هندسي إن غاب dataset (باتش مرساة لم يجد مكانه) */
 var dur=Math.max(tl.duration,0.1);
 var right=parseFloat(el.style.right)||0,width=parseFloat(el.style.width)||0;
 var trackId=lane&&lane.dataset?lane.dataset.trackId:null;
 var best=null,bestD=1e9;
 all.forEach(function(c){if(trackId&&c.track_id!==trackId)return;
  var d=Math.abs(c.start/dur*100-right)+Math.abs(c.duration/dur*100-width);
  if(d<bestD){bestD=d;best=c}});
 return bestD<2?best:null}
/* ---------- سحب القص ---------- */
var tip=null,snapLine=null;
function ensureHelpers(){
 if(!tip){tip=document.createElement('div');tip.id='trimTip';
  document.body.appendChild(tip)}
 if(!snapLine){snapLine=document.createElement('div');snapLine.id='snapLine'}}
document.addEventListener('pointerdown',function(e){
 var handle=e.target&&e.target.closest?e.target.closest('.handle'):null;
 if(!handle)return;
 var el=handle.closest('.clip'),lane=handle.closest('.lane');
 var tl=getTL();if(!el||!lane||!tl)return;
 var c=findClip(el,lane);if(!c)return;   /* لا بيانات: اترك القائم يعمل */
 if(e.button!==undefined&&e.button!==0)return;
 e.preventDefault();e.stopPropagation();
 ensureHelpers();
 var edge=handle.classList.contains('hstart')?'start':'end';
 var dur=Math.max(tl.duration,0.1);
 var laneW=Math.max(lane.getBoundingClientRect().width,1);
 var x0=e.clientX,pid=e.pointerId,done=false,result=null;
 SEL=c;
 document.querySelectorAll('.clip.sel').forEach(function(x){x.classList.remove('sel')});
 el.classList.add('sel');
 var orig={right:el.style.right,width:el.style.width};
 var targets=[0,dur];
 var vid=document.getElementById('vid');
 if(vid&&isFinite(vid.currentTime))targets.push(r3(vid.currentTime));
 tl.tracks.forEach(function(tr){tr.clips.forEach(function(o){
  if(o.id!==c.id){targets.push(o.start);targets.push(o.end)}})});
 try{handle.setPointerCapture(pid)}catch(_){}
 lane.appendChild(snapLine);
 function preview(ev){
  var rawDt=-(ev.clientX-x0)/laneW*dur;  /* RTL: يسار = لاحقًا زمنيًا */
  result=computeTrimDelta({edge:edge,start:c.start,end:c.end,rawDt:rawDt,
   sourceIn:c.source_in||0,timelineDur:dur,
   snapTargets:ev.altKey?[]:targets,
   snapThreshold:8/laneW*dur,grid:ev.altKey?0.01:0.05});
  el.style.right=(result.newStart/dur*100)+'%';
  el.style.width=(result.newDuration/dur*100)+'%';
  if(result.snappedTo!==null){snapLine.style.display='block';
   snapLine.style.right=(result.snappedTo/dur*100)+'%'}
  else snapLine.style.display='none';
  tip.style.display='block';
  tip.style.left=(ev.clientX+12)+'px';tip.style.top=(ev.clientY-34)+'px';
  tip.textContent=(edge==='start'?'قص بداية ':'قص نهاية ')+c.id+': '+
   result.newStart.toFixed(2)+'–'+result.newEnd.toFixed(2)+'ث · مدة '+
   result.newDuration.toFixed(2)+'ث · Δ '+
   (result.delta>=0?'+':'')+result.delta.toFixed(2)+
   (result.snappedTo!==null?' · سناب '+result.snappedTo.toFixed(2):'');
  var si=document.getElementById('selInfo');
  if(si)si.textContent='المحدد: '+c.id+' · '+result.newStart+'–'+
   result.newEnd+'ث (معاينة قص)'}
 function cleanup(){handle.removeEventListener('pointermove',mv);
  handle.removeEventListener('pointerup',up);
  handle.removeEventListener('pointercancel',cancel);
  document.removeEventListener('keydown',esc,true);
  tip.style.display='none';snapLine.style.display='none';
  if(snapLine.parentNode)snapLine.parentNode.removeChild(snapLine)}
 function restore(){el.style.right=orig.right;el.style.width=orig.width;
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
   editOp({op:'trim',clip_id:c.id,edge:edge,delta:result.delta},
    'قُصّ '+c.id)}
 handle.addEventListener('pointermove',mv);
 handle.addEventListener('pointerup',up);
 handle.addEventListener('pointercancel',cancel);
 document.addEventListener('keydown',esc,true);
 preview(e);
},true);
/* ---------- Graph Editor ---------- */
var G={curves:{},prop:'scale',sel:0,clipId:null};
function clipDur(){var c=(typeof SEL!=='undefined')?SEL:null;
 return c?Math.max(c.duration,0.1):10}
function defaultCurve(prop,dur){
 var end={x:20,y:0,scale:1.08,opacity:1,speed:1}[prop];
 var span=dur;
 return{property:prop,points:[
  {t:0,value:PROP_DEF[prop],interp:'bezier',out:[0.42*span,0],'in':null},
  {t:dur,value:end,interp:'bezier',out:null,'in':[-0.42*span,0]}]}}
function curCurve(){
 var c=(typeof SEL!=='undefined')?SEL:null;
 var id=c?c.id:'_none';G.clipId=id;
 var key=id+'|'+G.prop;
 if(!G.curves[key]){
  var saved=c&&c.graph_curves?c.graph_curves[G.prop]:null;
  G.curves[key]=saved?JSON.parse(JSON.stringify(saved))
   :defaultCurve(G.prop,clipDur())}
 return G.curves[key]}
var svg=null,readout=null;
var VW=720,VH=200,PL=46,PR=674,PT=18,PB=172;
function xOf(t,T){return PR-(t/T)*(PR-PL)}       /* RTL كالتايملاين */
function tOf(x,T){return (PR-x)/(PR-PL)*T}
function yOf(v,rg){return PB-(v-rg[0])/(rg[1]-rg[0])*(PB-PT)}
function vOf(y,rg){return rg[0]+(PB-y)/(PB-PT)*(rg[1]-rg[0])}
function renderGraph(){
 if(!svg)return;
 var curve=curCurve(),T=clipDur(),rg=PROP_RANGE[G.prop];
 var pts=normPoints(curve);curve.points=pts;
 if(G.sel>=pts.length)G.sel=pts.length-1;
 var d='';
 for(var i=0;i<=120;i++){var t=T*i/120;
  d+=(i?'L':'M')+xOf(t,T).toFixed(1)+' '+yOf(evalCurve(curve,t),rg).toFixed(1)+' '}
 var s='<path class="gline" d="'+d+'"/>';
 for(var g=0;g<=4;g++){var gv=rg[0]+(rg[1]-rg[0])*g/4,gy=yOf(gv,rg);
  s+='<text x="2" y="'+(gy+3)+'">'+gv.toFixed(2)+'</text>'+
     '<line x1="'+PL+'" x2="'+PR+'" y1="'+gy+'" y2="'+gy+
     '" stroke="rgba(255,255,255,.08)"/>'}
 s+='<text x="'+(PR-30)+'" y="'+(VH-6)+'">0ث</text>'+
    '<text x="'+PL+'" y="'+(VH-6)+'">'+T.toFixed(1)+'ث</text>';
 pts.forEach(function(p,i){
  var px=xOf(p.t,T),py=yOf(p.value,rg);
  [['in',p['in']],['out',p.out]].forEach(function(pair){
   if(!pair[1])return;
   var hx=xOf(p.t+pair[1][0],T),hy=yOf(p.value+pair[1][1],rg);
   s+='<line class="ghandle" x1="'+px+'" y1="'+py+'" x2="'+hx+'" y2="'+hy+'"/>'+
      '<circle class="gh" data-kind="h-'+pair[0]+'" data-i="'+i+
      '" cx="'+hx+'" cy="'+hy+'" r="5"/>'});
  s+='<circle class="gpt'+(i===G.sel?' sel':'')+'" data-kind="pt" data-i="'+i+
     '" cx="'+px+'" cy="'+py+'" r="7"/>'});
 svg.innerHTML=s;
 var p=pts[G.sel];
 if(readout&&p)readout.textContent=PROP_LABEL[G.prop]+' · نقطة '+(G.sel+1)+
  '/'+pts.length+': t='+p.t.toFixed(2)+'ث قيمة='+p.value.toFixed(3)+
  ' interp='+p.interp+' — اسحب النقطة/المقبض، نقر مزدوج يضيف، Escape يلغي السحب'}
function svgPos(ev){var r=svg.getBoundingClientRect();
 return{x:(ev.clientX-r.left)/r.width*VW,y:(ev.clientY-r.top)/r.height*VH}}
function initGraph(){
 var tlEl=document.getElementById('tl');
 if(!tlEl||document.getElementById('graphCard'))return;
 var card=document.createElement('div');card.className='card';card.id='graphCard';
 card.innerHTML='<div class="bar"><b>Graph Editor — كي فريمات</b>'+
  '<select id="gProp">'+PROPS.map(function(p){
   return '<option value="'+p+'"'+(p===G.prop?' selected':'')+'>'+
    PROP_LABEL[p]+'</option>'}).join('')+'</select>'+
  '<button id="gAdd" class="alt">نقطة عند المؤشر</button>'+
  '<button id="gDel" class="alt">حذف النقطة</button>'+
  '<button id="gInterp" class="alt">interp: bezier/linear/hold</button>'+
  '<button id="gSave" class="alt">تنزيل JSON</button>'+
  '<label class="alt" style="font-size:13px">رفع JSON '+
  '<input id="gLoad" type="file" accept=".json" style="width:150px"></label>'+
  '<button id="gSend">إرسال graph_curve للخادم</button></div>'+
  '<svg id="graphSvg" viewBox="0 0 '+VW+' '+VH+'"></svg>'+
  '<small id="gRead"></small>';
 var host=tlEl.closest?tlEl.closest('.card'):null;
 if(host&&host.parentNode)host.parentNode.insertBefore(card,host.nextSibling);
 else document.body.appendChild(card);
 svg=document.getElementById('graphSvg');
 readout=document.getElementById('gRead');
 document.getElementById('gProp').onchange=function(){
  G.prop=this.value;G.sel=0;renderGraph()};
 document.getElementById('gAdd').onclick=function(){
  var c=(typeof SEL!=='undefined')?SEL:null,vid=document.getElementById('vid');
  var t=c&&vid?clamp((vid.currentTime||0)-c.start,0,clipDur()):clipDur()/2;
  addPoint(t,evalCurve(curCurve(),t))};
 document.getElementById('gDel').onclick=function(){
  var pts=curCurve().points;
  if(pts.length<=2){if(typeof show==='function')show('المنحنى يحتاج نقطتين على الأقل');return}
  pts.splice(G.sel,1);G.sel=Math.max(0,G.sel-1);renderGraph()};
 document.getElementById('gInterp').onclick=function(){
  var p=curCurve().points[G.sel];if(!p)return;
  var order=['bezier','linear','hold'];
  p.interp=order[(order.indexOf(p.interp||'bezier')+1)%3];renderGraph()};
 document.getElementById('gSave').onclick=function(){
  var blob=new Blob([JSON.stringify(curCurve(),null,2)],
   {type:'application/json'});
  var a=document.createElement('a');a.href=URL.createObjectURL(blob);
  a.download='منحنى-'+G.prop+'-'+(G.clipId||'clip')+'.json';a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href)},1000)};
 document.getElementById('gLoad').onchange=function(){
  var f=this.files&&this.files[0];if(!f)return;
  f.text().then(function(txt){
   try{var data=JSON.parse(txt);
    if(!data||PROPS.indexOf(data.property)<0||!Array.isArray(data.points)
       ||data.points.length<2)throw new Error('بنية منحنى غير صالحة');
    G.prop=data.property;
    document.getElementById('gProp').value=G.prop;
    G.curves[(G.clipId||'_none')+'|'+G.prop]=data;G.sel=0;renderGraph()}
   catch(err){if(typeof show==='function')show('خطأ تحميل منحنى: '+err.message)}})};
 document.getElementById('gSend').onclick=function(){
  var c=(typeof SEL!=='undefined')?SEL:null;
  if(!c){if(typeof show==='function')show('اختر كليبًا أولًا');return}
  if(typeof editOp==='function')
   editOp({op:'graph_curve',clip_id:c.id,property:G.prop,curve:curCurve()},
    'حُفظ منحنى '+G.prop+' على '+c.id)};
 function addPoint(t,v){
  var curve=curCurve(),pts=normPoints(curve);
  if(pts.some(function(p){return Math.abs(p.t-t)<0.01}))t+=0.02;
  pts.push({t:r3(clamp(t,0,clipDur())),value:v,interp:'bezier',
   'in':null,out:null});
  curve.points=pts;G.sel=normPoints(curve).findIndex(function(p){
   return Math.abs(p.t-r3(clamp(t,0,clipDur())))<0.011});
  renderGraph()}
 svg.addEventListener('dblclick',function(ev){
  var pos=svgPos(ev),T=clipDur(),rg=PROP_RANGE[G.prop];
  addPoint(clamp(tOf(pos.x,T),0,T),clamp(vOf(pos.y,rg),rg[0],rg[1]))});
 svg.addEventListener('pointerdown',function(ev){
  var kind=ev.target.dataset?ev.target.dataset.kind:null;
  if(!kind)return;
  ev.preventDefault();
  var i=+ev.target.dataset.i;G.sel=i;
  var curve=curCurve(),T=clipDur(),rg=PROP_RANGE[G.prop];
  var snapshot=JSON.stringify(curve.points),done=false,pid=ev.pointerId;
  try{svg.setPointerCapture(pid)}catch(_){}
  function mv(e2){if(e2.pointerId!==pid)return;
   var pos=svgPos(e2),pts=normPoints(curve),p=pts[i];
   if(kind==='pt'){
    var lo=i>0?pts[i-1].t+0.01:0,
        hi=i<pts.length-1?pts[i+1].t-0.01:T;
    p.t=r3(clamp(tOf(pos.x,T),lo,hi));
    p.value=Math.round(clamp(vOf(pos.y,rg),rg[0],rg[1])*1000)/1000}
   else{var side=kind==='h-in'?'in':'out';
    var dt=tOf(pos.x,T)-p.t,dv=vOf(pos.y,rg)-p.value;
    if(side==='out')dt=clamp(dt,0,i<pts.length-1?pts[i+1].t-p.t:0);
    else dt=clamp(dt,i>0?-(p.t-pts[i-1].t):0,0);
    p[side]=[r3(dt),Math.round(dv*1000)/1000]}
   curve.points=pts;renderGraph()}
  function cleanup(){svg.removeEventListener('pointermove',mv);
   svg.removeEventListener('pointerup',up);
   svg.removeEventListener('pointercancel',cancel);
   document.removeEventListener('keydown',esc,true)}
  function cancel(e2){if(e2&&e2.pointerId!==undefined&&e2.pointerId!==pid)return;
   if(done)return;done=true;cleanup();
   curve.points=JSON.parse(snapshot);renderGraph()}
  function esc(e2){if(e2.key==='Escape'){e2.stopPropagation();cancel()}}
  function up(e2){if(e2.pointerId!==pid||done)return;done=true;cleanup()}
  svg.addEventListener('pointermove',mv);
  svg.addEventListener('pointerup',up);
  svg.addEventListener('pointercancel',cancel);
  document.addEventListener('keydown',esc,true);
  renderGraph()});
 /* إعادة رسم اللوحة عند تغيّر التحديد/التايملاين (مراقبة خفيفة) */
 var lastKey='';
 setInterval(function(){
  var c=(typeof SEL!=='undefined')?SEL:null;
  var key=(c?c.id:'')+'|'+(c?c.duration:'');
  if(key!==lastKey){lastKey=key;G.sel=0;renderGraph()}},600);
 renderGraph()}
if(document.readyState==='loading')
 document.addEventListener('DOMContentLoaded',initGraph);
else initGraph();
})();
