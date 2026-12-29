
/* __COLOR_CURVES__ Color Curves: منحنيات Y/R/G/B للمعاينة */
(function(){
"use strict";
var ColorCurvesLogic={
 CHANNELS:['y','r','g','b'],
 r4:function(v){return Math.round(v*10000)/10000},
 clamp:function(v,lo,hi){v=parseFloat(v);
  if(!isFinite(v))return lo;
  return Math.min(hi,Math.max(lo,v))},
 defaults:function(){var o={};
  ColorCurvesLogic.CHANNELS.forEach(function(c){
   o[c]=[[0,0],[1,1]]});return o},
 /* تطبيع صارم: لجم [0,1]، فرز، دمج x المتقارب، طرفان x=0 وx=1
    دائمًا (y الطرف حر كما في DaVinci)، سقف 12 نقطة */
 normalizePoints:function(pts){
  var L=ColorCurvesLogic,out=[];
  if(!Array.isArray(pts))pts=[];
  pts.forEach(function(p){
   if(!Array.isArray(p)||p.length<2)return;
   var x=parseFloat(p[0]),y=parseFloat(p[1]);
   if(!isFinite(x)||!isFinite(y))return;
   out.push([L.r4(L.clamp(x,0,1)),L.r4(L.clamp(y,0,1))])});
  out.sort(function(a,b){return a[0]-b[0]});
  var ded=[];
  out.forEach(function(p){
   var last=ded[ded.length-1];
   if(last&&p[0]-last[0]<0.01)last[1]=p[1];
   else ded.push([p[0],p[1]])});
  if(!ded.length||ded[0][0]>0.01)ded.unshift([0,0]);
  else ded[0][0]=0;
  if(ded[ded.length-1][0]<0.99)ded.push([1,1]);
  else ded[ded.length-1][0]=1;
  if(ded.length>12){
   ded=[ded[0]].concat(ded.slice(1,-1).slice(0,10),
    [ded[ded.length-1]])}
  return ded},
 normalize:function(saved){var o={},d=ColorCurvesLogic.defaults();
  saved=saved||{};
  ColorCurvesLogic.CHANNELS.forEach(function(c){
   o[c]=ColorCurvesLogic.normalizePoints(saved[c]||d[c])});
  return o},
 /* استيفاء PCHIP (Fritsch-Carlson): رتيب حيث النقاط رتيبة،
    بلا تجاوز لقيم الجيران، ويمر بكل نقطة تمامًا */
 evalCurve:function(pts,x){
  var L=ColorCurvesLogic,p=L.normalizePoints(pts);
  x=L.clamp(x,0,1);
  var n=p.length,h=[],d=[],m=[],i;
  for(i=0;i<n-1;i++){h.push(p[i+1][0]-p[i][0]);
   d.push((p[i+1][1]-p[i][1])/h[i])}
  m.push(d[0]);
  for(i=1;i<n-1;i++){
   if(d[i-1]*d[i]<=0)m.push(0);
   else{var w1=2*h[i]+h[i-1],w2=h[i]+2*h[i-1];
    m.push((w1+w2)/(w1/d[i-1]+w2/d[i]))}}
  m.push(d[n-2]);
  var k=0;
  while(k<n-2&&x>p[k+1][0])k++;
  var t=(x-p[k][0])/h[k],t2=t*t,t3=t2*t;
  var y=(2*t3-3*t2+1)*p[k][1]+(t3-2*t2+t)*h[k]*m[k]
   +(-2*t3+3*t2)*p[k+1][1]+(t3-t2)*h[k]*m[k+1];
  return L.r4(L.clamp(y,0,1))},
 lut:function(pts,size){size=size||17;var out=[],i;
  for(i=0;i<size;i++)
   out.push(ColorCurvesLogic.evalCurve(pts,i/(size-1)));
  return out},
 /* تركيب DaVinci: منحنى Y على كل قناة أولًا ثم منحنى القناة */
 channelLuts:function(st,size){size=size||17;
  var L=ColorCurvesLogic;s=L.normalize(st);var out={};
  ['r','g','b'].forEach(function(c){out[c]=[];
   for(var i=0;i<size;i++){
    var v=L.evalCurve(s.y,i/(size-1));
    out[c].push(L.evalCurve(s[c],v))}});
  return out},
 isNeutral:function(st){var s=ColorCurvesLogic.normalize(st);
  return ColorCurvesLogic.CHANNELS.every(function(c){
   return s[c].length===2&&s[c][0][1]===0&&s[c][1][1]===1})},
 filterValue:function(base,st){
  base=(base||'').replace(/\s*url\(#rzColorCurvesFilter\)/g,'')
   .trim();
  if(ColorCurvesLogic.isNeutral(st))return base;
  return (base?base+' ':'')+'url(#rzColorCurvesFilter)'},
 addPoint:function(pts,x,y){
  var L=ColorCurvesLogic,p=L.normalizePoints(pts);
  x=L.clamp(x,0.02,0.98);y=L.clamp(y,0,1);
  for(var i=0;i<p.length;i++)
   if(Math.abs(p[i][0]-x)<0.02)return {points:p,index:i};
  p.push([L.r4(x),L.r4(y)]);
  p=L.normalizePoints(p);
  var idx=0;
  p.forEach(function(q,i){if(Math.abs(q[0]-x)<0.011)idx=i});
  return {points:p,index:idx}},
 movePoint:function(pts,index,x,y){
  var L=ColorCurvesLogic,p=L.normalizePoints(pts);
  if(index<0||index>=p.length)return p;
  var lo=index===0?0:p[index-1][0]+0.01;
  var hi=index===p.length-1?1:p[index+1][0]-0.01;
  p[index]=[index===0?0:index===p.length-1?1
    :L.r4(L.clamp(x,lo,hi)),
   L.r4(L.clamp(y,0,1))];
  return p},
 removePoint:function(pts,index){
  var p=ColorCurvesLogic.normalizePoints(pts);
  if(index<=0||index>=p.length-1)return p;
  p.splice(index,1);return p},
 preset:function(name,base){
  var d=ColorCurvesLogic.normalize(base);
  if(name==='s')d.y=[[0,0],[0.25,0.18],[0.5,0.5],
   [0.75,0.82],[1,1]];
  else if(name==='faded')d.y=[[0,0.08],[0.5,0.52],[1,0.94]];
  else if(name==='soft')d.y=[[0,0.03],[0.3,0.27],
   [0.7,0.73],[1,0.98]];
  return ColorCurvesLogic.normalize(d)},
 /* LUT ‏.cube ثلاثي 17^3 بترتيب B ثم G ثم R كما يفرضه
    ffmpeg lut3d، من نفس تركيب Y ثم القناة */
 cube:function(st,size){size=size||17;
  var L=ColorCurvesLogic,luts=L.channelLuts(st,size);
  var lines=['TITLE "Story Nox Color Curves"',
   'LUT_3D_SIZE '+size,'DOMAIN_MIN 0.0 0.0 0.0',
   'DOMAIN_MAX 1.0 1.0 1.0'];
  for(var b=0;b<size;b++)for(var g=0;g<size;g++)
   for(var r=0;r<size;r++)
    lines.push(luts.r[r].toFixed(6)+' '+luts.g[g].toFixed(6)
     +' '+luts.b[b].toFixed(6));
  return lines.join('\n')+'\n'},
 fmt:function(st){var s=ColorCurvesLogic.normalize(st);
  return ColorCurvesLogic.CHANNELS.map(function(c){
   return c.toUpperCase()+':'+s[c].length}).join(' ')}
};
window.__rzColorCurves=ColorCurvesLogic;
function el(id){return document.getElementById(id)}
var L=ColorCurvesLogic,LS='storynox.colorCurves.v1';
var panel=el('rzColorWheelsSoon'),vid=el('vid');
if(!panel||!vid)return;
var saved=null;
try{saved=JSON.parse(localStorage.getItem(LS)||'null')}catch(_){}
var state=L.normalize(saved),active='y',sel=-1;
var box=document.createElement('div');
box.id='rzCurvesPro';
box.innerHTML='<b>Curves — منحنيات التلوين</b>'
 +'<small>انقر داخل الشبكة لإضافة نقطة، اسحبها باللمس أو الفأرة، '
 +'الأسهم تحرك المحددة، نقر مزدوج أو Delete يحذف الداخلية، '
 +'وطرفا المنحنى ثابتا x وحرا y.</small>'
 +'<div class="rzCurveTabs" role="group" '
 +'aria-label="قنوات المنحنى">'
 +[['y','Y'],['r','R'],['g','G'],['b','B']].map(function(c){
   return '<button type="button" class="alt" id="rzCurveTab'
    +c[1]+'" data-rz-curve-ch="'+c[0]+'" aria-pressed="false">'
    +c[1]+'</button>'}).join('')+'</div>'
 +'<svg id="rzCurveStage" viewBox="0 0 100 100" '
 +'preserveAspectRatio="none" role="application" '
 +'aria-label="محرر منحنى القناة النشطة"></svg>'
 +'<div class="rzCurveBar">'
 +'<button type="button" class="alt" id="rzCurveLinear">خطي</button>'
 +'<button type="button" class="alt" id="rzCurveS">منحنى S</button>'
 +'<button type="button" class="alt" id="rzCurveFaded">'
 +'باهت سينمائي</button>'
 +'<button type="button" class="alt" id="rzCurveSoft">ناعم</button>'
 +'<button type="button" class="alt" id="rzCurveResetCh">'
 +'تصفير القناة</button>'
 +'<button type="button" class="alt" id="rzCurveReset">'
 +'تصفير الكل</button>'
 +'<button type="button" id="rzCurveCube">تصدير LUT ‏.cube</button>'
 +'<button type="button" id="rzCurveJson">تصدير JSON</button>'
 +'</div>'
 +'<div id="rzCurveNote">حدّ المعاينة: المنحنيات تُطبَّق فعليًا '
 +'على معاينة Program مركّبة بعد منزلقات التلوين والعجلات، ولا '
 +'تغيّر التصدير تلقائيًا؛ ملف .cube المصدّر يطبَّق باعتمادك '
 +'(ffmpeg lut3d).</div>'
 +'<div id="rzCurveStatus" aria-live="polite"></div>';
var anchor=el('rzCwBar');
if(anchor&&anchor.after)anchor.after(box);
else panel.appendChild(box);
/* فلتر SVG بجداول قنوات مركبة */
var svgHost=document.createElement('div');
svgHost.setAttribute('aria-hidden','true');
svgHost.style.cssText='position:absolute;width:0;height:0';
svgHost.innerHTML='<svg width="0" height="0"><defs>'
 +'<filter id="rzColorCurvesFilter" '
 +'color-interpolation-filters="sRGB"><feComponentTransfer>'
 +['R','G','B'].map(function(ch){
   return '<feFunc'+ch+' id="rzCurveFunc'+ch
    +'" type="table"/>'}).join('')
 +'</feComponentTransfer></filter></defs></svg>';
if(document.body)document.body.appendChild(svgHost);
var stage=el('rzCurveStage'),status=el('rzCurveStatus');
var COLORS={y:'#f2f2f2',r:'#ff5b5b',g:'#5bff8a',b:'#5b8aff'};
function save(){try{localStorage.setItem(LS,
 JSON.stringify(state))}catch(_){}}
function pathOf(pts){var d='';
 for(var i=0;i<=40;i++){var x=i/40;
  d+=(i?'L':'M')+(x*100).toFixed(1)+' '
   +((1-L.evalCurve(pts,x))*100).toFixed(1)}
 return d}
function draw(){
 var grid='';
 [25,50,75].forEach(function(v){
  grid+='<line x1="'+v+'" y1="0" x2="'+v+'" y2="100" '
   +'stroke="rgba(255,255,255,.12)" stroke-width=".4"/>'
   +'<line x1="0" y1="'+v+'" x2="100" y2="'+v+'" '
   +'stroke="rgba(255,255,255,.12)" stroke-width=".4"/>'});
 grid+='<line x1="0" y1="100" x2="100" y2="0" '
  +'stroke="rgba(255,255,255,.25)" stroke-width=".5" '
  +'stroke-dasharray="2 2"/>';
 var paths=L.CHANNELS.map(function(c){
  var on=c===active;
  return '<path d="'+pathOf(state[c])+'" fill="none" stroke="'
   +COLORS[c]+'" stroke-width="'+(on?1.8:0.9)
   +'" opacity="'+(on?1:0.45)+'"/>'}).join('');
 var pts=state[active].map(function(p,i){
  return '<circle class="rzCurvePt" data-rz-curve-pt="'+i
   +'" cx="'+(p[0]*100)+'" cy="'+((1-p[1])*100)
   +'" r="'+(i===sel?3.4:2.7)+'" fill="'+COLORS[active]
   +'" stroke="#0b0e14" stroke-width="1" tabindex="0" '
   +'role="slider" aria-label="نقطة منحنى '+(i+1)
   +': الأسهم للتحريك وDelete للحذف" aria-valuemin="0" '
   +'aria-valuemax="1" aria-valuenow="'+p[1]
   +'" aria-valuetext="x '+p[0].toFixed(2)
   +' y '+p[1].toFixed(2)+'"/>'}).join('');
 stage.innerHTML=grid+paths+pts;
 L.CHANNELS.forEach(function(c){
  var t=el('rzCurveTab'+c.toUpperCase());
  if(t){t.classList.toggle('active',c===active);
   t.setAttribute('aria-pressed',c===active?'true':'false')}});
 status.textContent=(L.isNeutral(state)
  ?'curves neutral — preview unchanged'
  :'curves active on preview')+' | '+L.fmt(state)
  +' | channel '+active.toUpperCase()
  +(sel>=0&&state[active][sel]
    ?' pt '+(sel+1)+' x '+state[active][sel][0].toFixed(2)
     +' y '+state[active][sel][1].toFixed(2):'')}
function applyFilter(){
 var luts=L.channelLuts(state,17);
 ['R','G','B'].forEach(function(ch){
  var f=el('rzCurveFunc'+ch);
  if(f)f.setAttribute('tableValues',
   luts[ch.toLowerCase()].join(' '))});
 vid.style.filter=L.filterValue(vid.style.filter||'',state)}
function commit(){state=L.normalize(state);save();draw();
 applyFilter()}
function stageXY(ev){
 var r=stage.getBoundingClientRect();
 if(!r||!r.width||!r.height)return null;
 return {x:L.clamp((ev.clientX-r.left)/r.width,0,1),
  y:L.clamp(1-(ev.clientY-r.top)/r.height,0,1)}}
var dragging=-1;
stage.addEventListener('pointerdown',function(ev){
 var pos=stageXY(ev);if(!pos)return;
 if(ev.preventDefault)ev.preventDefault();
 var best=-1,bd=0.09;
 state[active].forEach(function(p,i){
  var dd=Math.sqrt(Math.pow(p[0]-pos.x,2)
   +Math.pow(p[1]-pos.y,2));
  if(dd<bd){bd=dd;best=i}});
 if(best<0){
  var added=L.addPoint(state[active],pos.x,pos.y);
  state[active]=added.points;best=added.index}
 sel=best;dragging=best;
 if(stage.setPointerCapture&&ev.pointerId!==undefined){
  try{stage.setPointerCapture(ev.pointerId)}catch(_){}}
 state[active]=L.movePoint(state[active],dragging,
  pos.x,pos.y);
 commit()});
stage.addEventListener('pointermove',function(ev){
 if(dragging<0)return;
 var pos=stageXY(ev);if(!pos)return;
 state[active]=L.movePoint(state[active],dragging,
  pos.x,pos.y);
 sel=dragging;commit()});
stage.addEventListener('pointerup',function(){dragging=-1});
stage.addEventListener('pointercancel',function(){dragging=-1});
stage.addEventListener('dblclick',function(ev){
 var pos=stageXY(ev);if(!pos)return;
 var best=-1,bd=0.09;
 state[active].forEach(function(p,i){
  var dd=Math.sqrt(Math.pow(p[0]-pos.x,2)
   +Math.pow(p[1]-pos.y,2));
  if(dd<bd){bd=dd;best=i}});
 if(best>0&&best<state[active].length-1){
  state[active]=L.removePoint(state[active],best);
  sel=-1;commit()}});
stage.addEventListener('keydown',function(ev){
 var t=ev.target;
 var idx=t&&t.getAttribute
  ?parseInt(t.getAttribute('data-rz-curve-pt'),10):NaN;
 if(isNaN(idx)||!state[active][idx])return;
 var step=ev.shiftKey?0.1:0.02,p=state[active][idx],
  x=p[0],y=p[1],used=true;
 if(ev.key==='ArrowRight')x+=step;
 else if(ev.key==='ArrowLeft')x-=step;
 else if(ev.key==='ArrowUp')y+=step;
 else if(ev.key==='ArrowDown')y-=step;
 else if(ev.key==='Delete'||ev.key==='Backspace'){
  state[active]=L.removePoint(state[active],idx);
  sel=-1;commit();
  if(ev.preventDefault)ev.preventDefault();return}
 else used=false;
 if(used){if(ev.preventDefault)ev.preventDefault();
  state[active]=L.movePoint(state[active],idx,x,y);
  sel=idx;commit();
  var pts=stage.querySelectorAll
   ?stage.querySelectorAll('.rzCurvePt'):[];
  if(pts[idx]&&pts[idx].focus)pts[idx].focus()}});
L.CHANNELS.forEach(function(c){
 var t=el('rzCurveTab'+c.toUpperCase());
 if(t)t.addEventListener('click',function(){
  active=c;sel=-1;draw()})});
[['rzCurveLinear','linear'],['rzCurveS','s'],
 ['rzCurveFaded','faded'],['rzCurveSoft','soft']]
 .forEach(function(pair){
  var b=el(pair[0]);
  if(b)b.addEventListener('click',function(){
   state=L.preset(pair[1],state);sel=-1;commit()})});
el('rzCurveResetCh').addEventListener('click',function(){
 state[active]=[[0,0],[1,1]];sel=-1;commit()});
el('rzCurveReset').addEventListener('click',function(){
 state=L.defaults();sel=-1;commit()});
function download(name,text,type){
 try{
  var blob=new Blob([text],{type:type});
  var a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download=name;a.click();
  if(URL.revokeObjectURL)URL.revokeObjectURL(a.href);
  status.textContent='exported '+name+' | '+L.fmt(state);
 }catch(_){
  status.textContent='export failed in this browser; '
   +'curves saved locally | '+L.fmt(state)}}
el('rzCurveCube').addEventListener('click',function(){
 download('story-nox-color-curves.cube',L.cube(state,17),
  'text/plain')});
el('rzCurveJson').addEventListener('click',function(){
 download('story-nox-color-curves.json',
  JSON.stringify({tool:'Story Nox Color Curves',version:1,
   curves:state,channel_luts:L.channelLuts(state,17),
   note:'منحنيات معاينة محفوظة محليًا؛ لا تغيّر التصدير '
    +'تلقائيًا'},null,2),'application/json')});
/* إعادة تركيب بعد أي تحريك منزلق/عجلة: handlers القائمة تعمل
   أولًا (تدهس vid.style.filter) ثم نعيد إلحاق منحنياتنا فوقها */
['input','click','pointerup','keyup'].forEach(function(type){
 document.addEventListener(type,function(){
  setTimeout(applyFilter,0)})});
window.__rzColorCurvesState=function(){
 return {state:JSON.parse(JSON.stringify(state)),
  active:active,neutral:L.isNeutral(state),
  channel_luts:L.channelLuts(state,17),
  filter:vid.style.filter||''}};
commit();
})();
