
/* __COLOR_WHEELS__ Color Wheels: Lift/Gamma/Gain/Offset للمعاينة */
(function(){
"use strict";
var ColorWheelsLogic={
 WHEELS:['lift','gamma','gain','offset'],
 /* اتجاهات الأساسيات على العجلة (x يمين، y أعلى): الأحمر أعلى،
    والأخضر والأزرق بزاوية 120° كما في عجلة DaVinci */
 DIRS:{r:[0,1],g:[0.866,-0.5],b:[-0.866,-0.5]},
 r4:function(v){return Math.round(v*10000)/10000},
 clamp:function(v,lo,hi){v=parseFloat(v);
  if(!isFinite(v))return 0;
  return Math.min(hi,Math.max(lo,v))},
 clampPoint:function(x,y){
  x=ColorWheelsLogic.clamp(x,-1,1);
  y=ColorWheelsLogic.clamp(y,-1,1);
  var m=Math.sqrt(x*x+y*y);
  if(m>1){x/=m;y/=m}
  return {x:ColorWheelsLogic.r4(x),y:ColorWheelsLogic.r4(y)}},
 defaults:function(){var o={};
  ColorWheelsLogic.WHEELS.forEach(function(w){
   o[w]={x:0,y:0,master:0}});return o},
 normalizeWheel:function(c){c=c||{};
  var p=ColorWheelsLogic.clampPoint(c.x,c.y);
  return {x:p.x,y:p.y,
   master:Math.round(ColorWheelsLogic.clamp(c.master,-100,100))}},
 normalize:function(saved){var o={},d=ColorWheelsLogic.defaults();
  saved=saved||{};
  ColorWheelsLogic.WHEELS.forEach(function(w){
   o[w]=ColorWheelsLogic.normalizeWheel(saved[w]||d[w])});
  return o},
 /* إسقاط موضع العجلة على قنوات R/G/B: نحو الأحمر يرفع R
    ويخفض G/B بنصف القدر، والمركز محايد تمامًا */
 channels:function(c){var o={};
  ['r','g','b'].forEach(function(ch){
   var d=ColorWheelsLogic.DIRS[ch];
   o[ch]=ColorWheelsLogic.r4(c.x*d[0]+c.y*d[1])});
  return o},
 isNeutral:function(st){st=ColorWheelsLogic.normalize(st);
  return ColorWheelsLogic.WHEELS.every(function(w){
   var c=st[w];return !c.x&&!c.y&&!c.master})},
 /* معاملات SVG لكل قناة: Lift إزاحة سوداوات (slope=1-lift)،
    Gamma أسّ، Gain ميل، Offset إزاحة شاملة — كلها ملجومة */
 grade:function(st){st=ColorWheelsLogic.normalize(st);
  var L=ColorWheelsLogic,cl=L.clamp,r4=L.r4;
  var lc=L.channels(st.lift),gc=L.channels(st.gamma),
   nc=L.channels(st.gain),oc=L.channels(st.offset);
  var out={lift:{},gammaExp:{},gain:{},offset:{}};
  ['r','g','b'].forEach(function(ch){
   out.lift[ch]=r4(cl(0.18*lc[ch]
    +0.12*st.lift.master/100,-0.35,0.35));
   out.gammaExp[ch]=r4(cl(1/(1+0.45*gc[ch]
    +0.35*st.gamma.master/100),0.45,2.2));
   out.gain[ch]=r4(cl(1+0.45*nc[ch]
    +0.4*st.gain.master/100,0.2,2));
   out.offset[ch]=r4(cl(0.18*oc[ch]
    +0.15*st.offset.master/100,-0.35,0.35))});
  return out},
 /* تركيب فلتر العجلات مع منزلقات التلوين القائمة؛ المحايد
    لا يضيف url حتى تبقى المعاينة كما كانت تمامًا */
 filterValue:function(base,st){
  base=(base||'').trim();
  if(ColorWheelsLogic.isNeutral(st))return base;
  return (base?base+' ':'')+'url(#rzColorWheelsFilter)'},
 fmt:function(c){return 'x '+c.x.toFixed(2)+' y '+c.y.toFixed(2)
  +' Y '+(c.master>0?'+':'')+c.master}
};
window.__rzColorWheels=ColorWheelsLogic;
function el(id){return document.getElementById(id)}
var L=ColorWheelsLogic,LS='storynox.colorWheels.v1';
var panel=el('rzColorWheelsSoon'),vid=el('vid');
if(!panel||!vid)return;
var wheels=panel.querySelector('.rzWheels');
if(!wheels)return;
var saved=null;
try{saved=JSON.parse(localStorage.getItem(LS)||'null')}catch(_){}
var state=L.normalize(saved);
var DEFS=[['lift','Lift','الظلال'],['gamma','Gamma','الدرجات الوسطى'],
 ['gain','Gain','الإضاءات'],['offset','Offset','الإزاحة الشاملة']];
function cap(w){return w.charAt(0).toUpperCase()+w.slice(1)}
wheels.className='rzWheels rzWheelsPro';
wheels.setAttribute('role','group');
wheels.setAttribute('aria-label',
 'Color Wheels: عجلات Lift وGamma وGain وOffset');
wheels.innerHTML=DEFS.map(function(d){
 var w=d[0],id=cap(w);
 return '<div class="rzWheelPro" data-rz-cw="'+w+'"><b>'+d[1]
  +'</b><small>'+d[2]+'</small>'
  +'<div class="rzWheelPad" id="rzCw'+id+'Pad" tabindex="0" '
  +'role="slider" aria-label="عجلة '+d[1]
  +': اسحب أو الأسهم، نقر مزدوج أو Home للتصفير" '
  +'aria-valuemin="-1" aria-valuemax="1" aria-valuenow="0" '
  +'aria-valuetext="محايد"><span class="rzWheelPuck" id="rzCw'
  +id+'Puck"></span></div>'
  +'<div class="rzCwMasterRow"><span>Y</span>'
  +'<input type="range" class="rzCwMaster" id="rzCw'+id
  +'Master" min="-100" max="100" step="1" value="0" '
  +'aria-label="Master عجلة '+d[1]+' (نقر مزدوج للصفر)"></div>'
  +'<div class="rzWheelVal" id="rzCw'+id+'Val">x 0.00 y 0.00 Y 0'
  +'</div></div>'}).join('');
/* فلتر SVG فعلي بثلاث مراحل لكل قناة */
var svgHost=document.createElement('div');
svgHost.setAttribute('aria-hidden','true');
svgHost.style.cssText='position:absolute;width:0;height:0';
function funcs(stage,type){return ['R','G','B'].map(function(ch){
 return '<feFunc'+ch+' id="rzCw'+stage+ch+'" type="'+type+'"/>'
 }).join('')}
svgHost.innerHTML='<svg width="0" height="0"><defs>'
 +'<filter id="rzColorWheelsFilter" '
 +'color-interpolation-filters="sRGB">'
 +'<feComponentTransfer>'+funcs('Lift','linear')
 +'</feComponentTransfer>'
 +'<feComponentTransfer>'+funcs('Gamma','gamma')
 +'</feComponentTransfer>'
 +'<feComponentTransfer>'+funcs('Gain','linear')
 +'</feComponentTransfer>'
 +'</filter></defs></svg>';
if(document.body)document.body.appendChild(svgHost);
var note=document.createElement('div');
note.id='rzCwNote';
note.textContent='حدّ المعاينة: العجلات تُطبَّق فعليًا على معاينة '
 +'Program (Lift للظلال وGamma للوسط وGain للإضاءات وOffset '
 +'للإزاحة، وY هو Master) مركّبة مع منزلقات التلوين، ولا تغيّر '
 +'التصدير. Curves وQualifier وضعا معاينة منفصلان يطغيان مؤقتًا '
 +'حتى تحريك عجلة أو منزلق.';
wheels.after(note);
var status=document.createElement('div');
status.id='rzCwStatus';status.setAttribute('aria-live','polite');
note.after(status);
var bar=document.createElement('div');
bar.id='rzCwBar';
bar.innerHTML='<button type="button" id="rzCwReset" class="alt">'
 +'إعادة ضبط العجلات</button>'
 +'<button type="button" id="rzCwExport">تصدير الدرجة JSON</button>';
status.after(bar);
function save(){try{localStorage.setItem(LS,
 JSON.stringify(state))}catch(_){}}
function baseFilter(){
 var g=function(id,d){var e=el(id);
  return e&&e.value!==''?e.value:d};
 return 'brightness('+g('rzBright',100)+'%) contrast('
  +g('rzContrast',100)+'%) saturate('+g('rzSat',100)
  +'%) hue-rotate('+g('rzHue',0)+'deg)'}
function applyGrade(){
 var gr=L.grade(state);
 ['R','G','B'].forEach(function(ch){
  var k=ch.toLowerCase(),lift=el('rzCwLift'+ch),
   gamma=el('rzCwGamma'+ch),gain=el('rzCwGain'+ch);
  if(lift){lift.setAttribute('slope',
    String(L.r4(1-gr.lift[k])));
   lift.setAttribute('intercept',String(gr.lift[k]))}
  if(gamma){gamma.setAttribute('amplitude','1');
   gamma.setAttribute('exponent',String(gr.gammaExp[k]));
   gamma.setAttribute('offset','0')}
  if(gain){gain.setAttribute('slope',String(gr.gain[k]));
   gain.setAttribute('intercept',String(gr.offset[k]))}});
 vid.style.filter=L.filterValue(baseFilter(),state);
 status.textContent=L.isNeutral(state)
  ?'العجلات محايدة — المعاينة بمنزلقات التلوين فقط'
  :'درجة عجلات فعّالة على المعاينة: Lift '+L.fmt(state.lift)
   +' • Gamma '+L.fmt(state.gamma)+' • Gain '+L.fmt(state.gain)
   +' • Offset '+L.fmt(state.offset);
 return gr}
function syncUI(){
 DEFS.forEach(function(d){var w=d[0],id=cap(w),c=state[w];
  var puck=el('rzCw'+id+'Puck'),pad=el('rzCw'+id+'Pad');
  if(puck){puck.style.left=(50+c.x*42)+'%';
   puck.style.top=(50-c.y*42)+'%'}
  if(pad){pad.setAttribute('aria-valuenow',
    String(L.r4(Math.sqrt(c.x*c.x+c.y*c.y))));
   pad.setAttribute('aria-valuetext',
    L.isNeutral({lift:c,gamma:{},gain:{},offset:{}})
     ?'محايد':L.fmt(c))}
  var master=el('rzCw'+id+'Master');
  if(master)master.value=String(c.master);
  var val=el('rzCw'+id+'Val');
  if(val)val.textContent=L.fmt(c);
  var card=wheels.querySelector('[data-rz-cw="'+w+'"]');
  if(card)card.classList.toggle('active',
   !!(c.x||c.y||c.master))})}
function commit(){state=L.normalize(state);syncUI();save();
 applyGrade()}
DEFS.forEach(function(d){var w=d[0],id=cap(w);
 var pad=el('rzCw'+id+'Pad'),master=el('rzCw'+id+'Master');
 var dragging=false;
 function fromEvent(ev){
  var r=pad.getBoundingClientRect();
  if(!r||!r.width)return;
  var p=L.clampPoint(
   (ev.clientX-(r.left+r.width/2))/(r.width/2),
   -((ev.clientY-(r.top+r.height/2))/(r.height/2)));
  state[w].x=p.x;state[w].y=p.y;commit()}
 pad.addEventListener('pointerdown',function(ev){
  dragging=true;
  if(pad.setPointerCapture&&ev.pointerId!==undefined){
   try{pad.setPointerCapture(ev.pointerId)}catch(_){}}
  if(ev.preventDefault)ev.preventDefault();
  fromEvent(ev)});
 pad.addEventListener('pointermove',function(ev){
  if(dragging)fromEvent(ev)});
 pad.addEventListener('pointerup',function(){dragging=false});
 pad.addEventListener('pointercancel',function(){
  dragging=false});
 pad.addEventListener('dblclick',function(){
  state[w].x=0;state[w].y=0;commit()});
 pad.addEventListener('keydown',function(ev){
  var step=ev.shiftKey?0.2:0.05,c=state[w],used=true;
  if(ev.key==='ArrowRight')c.x+=step;
  else if(ev.key==='ArrowLeft')c.x-=step;
  else if(ev.key==='ArrowUp')c.y+=step;
  else if(ev.key==='ArrowDown')c.y-=step;
  else if(ev.key==='Home'){c.x=0;c.y=0}
  else used=false;
  if(used){if(ev.preventDefault)ev.preventDefault();
   var p=L.clampPoint(c.x,c.y);c.x=p.x;c.y=p.y;commit()}});
 master.addEventListener('input',function(){
  state[w].master=L.clamp(master.value,-100,100);commit()});
 master.addEventListener('dblclick',function(){
  state[w].master=0;commit()});
});
el('rzCwReset').addEventListener('click',function(){
 state=L.defaults();commit()});
el('rzCwExport').addEventListener('click',function(){
 var payload={tool:'Story Nox Color Wheels',version:1,
  wheels:state,grade:L.grade(state),
  note:'درجة معاينة محفوظة محليًا؛ لا تغيّر التصدير تلقائيًا'};
 try{
  var blob=new Blob([JSON.stringify(payload,null,2)],
   {type:'application/json'});
  var a=document.createElement('a');
  a.href=URL.createObjectURL(blob);
  a.download='story-nox-color-wheels.json';
  a.click();
  if(URL.revokeObjectURL)URL.revokeObjectURL(a.href);
  status.textContent='صُدّرت الدرجة JSON: '
   +'story-nox-color-wheels.json';
 }catch(_){
  status.textContent='تعذّر تصدير JSON في هذا المتصفح؛ '
   +'الدرجة محفوظة محليًا كما هي'}});
/* تركيب مع منزلقات التلوين القائمة وإعادة ضبطها: handlers
   القائمة تعمل أولًا ثم نعيد التركيب فوقها بلا استبدالها */
['rzBright','rzContrast','rzSat','rzHue'].forEach(function(id){
 var e=el(id);
 if(e)e.addEventListener('input',function(){applyGrade()})});
var colorReset=el('rzColorReset');
if(colorReset)colorReset.addEventListener('click',
 function(){applyGrade()});
window.__rzColorWheelsState=function(){
 return {state:JSON.parse(JSON.stringify(state)),
  grade:L.grade(state),neutral:L.isNeutral(state),
  filter:vid.style.filter||''}};
commit();
})();
