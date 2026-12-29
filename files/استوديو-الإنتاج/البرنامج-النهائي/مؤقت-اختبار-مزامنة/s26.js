
/* __POWER_WINDOW__ Power Windows: قناع هندسي وتصحيح داخل/خارج */
(function(){
"use strict";
var PowerWindowLogic={
 r4:function(v){return Math.round(v*10000)/10000},
 clamp:function(v,lo,hi){v=parseFloat(v);
  if(!isFinite(v))return lo;
  return Math.min(hi,Math.max(lo,v))},
 smooth:function(t){t=PowerWindowLogic.clamp(t,0,1);
  return PowerWindowLogic.r4(t*t*(3-2*t))},
 defaults:function(){return {enabled:false,highlight:false,
  invert:false,showHandles:true,shape:'ellipse',
  cx:0.5,cy:0.5,w:0.55,h:0.55,rotation:0,
  feather:20,opacity:100,selPoint:0,
  points:[{x:0.32,y:0.28},{x:0.68,y:0.28},{x:0.78,y:0.55},
   {x:0.62,y:0.78},{x:0.38,y:0.78},{x:0.22,y:0.55}],
  inside:{exposure:0,contrast:0,saturation:0},
  outside:{exposure:0,contrast:0,saturation:0}}},
 _corr:function(c){var L=PowerWindowLogic;c=c||{};
  return {exposure:Math.round(L.clamp(c.exposure||0,-100,100)),
   contrast:Math.round(L.clamp(c.contrast||0,-100,100)),
   saturation:Math.round(L.clamp(c.saturation||0,-100,100))}},
 normalize:function(saved){var L=PowerWindowLogic,
  d=L.defaults(),o={},s=saved||{};
  o.enabled=!!s.enabled;o.highlight=!!s.highlight;
  o.invert=!!s.invert;
  o.showHandles=s.showHandles===undefined?true:!!s.showHandles;
  o.shape=['ellipse','rect','polygon'].indexOf(s.shape)>=0
   ?s.shape:d.shape;
  o.cx=L.r4(L.clamp(s.cx===undefined?d.cx:s.cx,0,1));
  o.cy=L.r4(L.clamp(s.cy===undefined?d.cy:s.cy,0,1));
  o.w=L.r4(L.clamp(s.w===undefined?d.w:s.w,0.05,1));
  o.h=L.r4(L.clamp(s.h===undefined?d.h:s.h,0.05,1));
  o.rotation=Math.round(L.clamp(s.rotation||0,-180,180));
  o.feather=Math.round(L.clamp(
   s.feather===undefined?d.feather:s.feather,0,50));
  o.opacity=Math.round(L.clamp(
   s.opacity===undefined?d.opacity:s.opacity,0,100));
  var pts=Array.isArray(s.points)?s.points:d.points;
  o.points=pts.filter(function(p){return p
   &&isFinite(parseFloat(p.x))&&isFinite(parseFloat(p.y))})
   .slice(0,32).map(function(p){
    return {x:L.r4(L.clamp(p.x,0,1)),
     y:L.r4(L.clamp(p.y,0,1))}});
  if(o.points.length<3)o.points=d.points;
  o.selPoint=Math.round(L.clamp(s.selPoint||0,
   0,o.points.length-1));
  o.inside=L._corr(s.inside);o.outside=L._corr(s.outside);
  return o},
 centroid:function(st){var pts=st.points,n=pts.length||1,
  sx=0,sy=0;
  pts.forEach(function(p){sx+=p.x;sy+=p.y});
  return {x:PowerWindowLogic.r4(sx/n),
   y:PowerWindowLogic.r4(sy/n)}},
 bounds:function(st){var xs=st.points.map(function(p){return p.x}),
  ys=st.points.map(function(p){return p.y});
  var x0=Math.min.apply(null,xs),x1=Math.max.apply(null,xs),
   y0=Math.min.apply(null,ys),y1=Math.max.apply(null,ys);
  return {x0:PowerWindowLogic.r4(x0),y0:PowerWindowLogic.r4(y0),
   x1:PowerWindowLogic.r4(x1),y1:PowerWindowLogic.r4(y1),
   w:PowerWindowLogic.r4(Math.max(0.01,x1-x0)),
   h:PowerWindowLogic.r4(Math.max(0.01,y1-y0))}},
 center:function(st){return st.shape==='polygon'
  ?PowerWindowLogic.centroid(st):{x:st.cx,y:st.cy}},
 size:function(st){if(st.shape!=='polygon')
   return {w:st.w,h:st.h};
  var b=PowerWindowLogic.bounds(st);return {w:b.w,h:b.h}},
 /* نقطة في إحداثيات الشكل المحلية بعد فك التدوير حول المركز */
 _local:function(x,y,st){
  var a=-st.rotation*Math.PI/180,dx=x-st.cx,dy=y-st.cy;
  return {x:dx*Math.cos(a)-dy*Math.sin(a),
   y:dx*Math.sin(a)+dy*Math.cos(a)}},
 pointInPolygon:function(x,y,pts){var inside=false,i,j;
  for(i=0,j=pts.length-1;i<pts.length;j=i++){
   var xi=pts[i].x,yi=pts[i].y,xj=pts[j].x,yj=pts[j].y;
   if(((yi>y)!==(yj>y))
    &&x<(xj-xi)*(y-yi)/(yj-yi)+xi)inside=!inside}
  return inside},
 distSeg:function(px,py,a,b){
  var vx=b.x-a.x,vy=b.y-a.y,len2=vx*vx+vy*vy,
   t=len2?((px-a.x)*vx+(py-a.y)*vy)/len2:0;
  t=PowerWindowLogic.clamp(t,0,1);
  var dx=px-(a.x+t*vx),dy=py-(a.y+t*vy);
  return Math.sqrt(dx*dx+dy*dy)},
 /* احتواء هندسي صرف: بلا Feather وبلا Invert */
 contains:function(x,y,st){st=PowerWindowLogic.normalize(st);
  if(st.shape==='polygon')
   return PowerWindowLogic.pointInPolygon(x,y,st.points);
  var p=PowerWindowLogic._local(x,y,st),
   qx=Math.abs(p.x)/(st.w/2),qy=Math.abs(p.y)/(st.h/2);
  return st.shape==='rect'?Math.max(qx,qy)<=1
   :qx*qx+qy*qy<=1},
 /* وزن القناع 0..1: Feather ينعّم الحافة وInvert يعكس */
 weight:function(x,y,st){
  return PowerWindowLogic._weight(x,y,
   PowerWindowLogic.normalize(st))},
 _weight:function(x,y,st){var L=PowerWindowLogic,w;
  if(st.shape==='polygon'){
   var d=Infinity,i;
   for(i=0;i<st.points.length;i++)
    d=Math.min(d,L.distSeg(x,y,st.points[i],
     st.points[(i+1)%st.points.length]));
   if(!L.pointInPolygon(x,y,st.points))d=-d;
   var fw=st.feather/100*0.25;
   w=fw<=0?(d>=0?1:0):L.smooth(0.5+d/(2*fw));
  }else{
   var p=L._local(x,y,st),
    qx=Math.abs(p.x)/(st.w/2),qy=Math.abs(p.y)/(st.h/2),
    r=st.shape==='rect'?Math.max(qx,qy)
     :Math.sqrt(qx*qx+qy*qy),
    f=st.feather/100;
   w=f<=0?(r<=1?1:0):L.smooth((1+f/2-r)/f);
  }
  if(st.invert)w=1-w;
  return L.r4(w)},
 correct:function(r,g,b,c){
  var e=1+c.exposure/100,k=1+c.contrast/100,
   s=1+c.saturation/100,
   v=[r*e,g*e,b*e].map(function(x){return (x-128)*k+128}),
   l=0.2126*v[0]+0.7152*v[1]+0.0722*v[2];
  return v.map(function(x){
   return Math.round(PowerWindowLogic.clamp(
    l+(x-l)*s,0,255))})},
 /* Opacity تمزج النتيجة المصححة بالأصل؛ Highlight يعرض
    الداخل ملوّنًا والخارج رماديًا بوزن القناع نفسه */
 applyPixel:function(r,g,b,st,x,y){
  return PowerWindowLogic._apply(r,g,b,
   PowerWindowLogic.normalize(st),x,y)},
 _apply:function(r,g,b,st,x,y){var L=PowerWindowLogic,
  w=L._weight(x,y,st),
  ci=L.correct(r,g,b,st.inside),
  co=L.correct(r,g,b,st.outside),base=[r,g,b],i,out=[];
  if(st.highlight){
   var gray=Math.round(0.2126*r+0.7152*g+0.0722*b);
   for(i=0;i<3;i++)out.push(Math.round(
    gray+(ci[i]-gray)*w));
   return [out[0],out[1],out[2],w]}
  var op=st.opacity/100;
  for(i=0;i<3;i++){
   var corr=co[i]+(ci[i]-co[i])*w;
   out.push(Math.round(base[i]+(corr-base[i])*op))}
  return [out[0],out[1],out[2],w]},
 process:function(data,w,h,st){
  st=PowerWindowLogic.normalize(st);
  var count=Math.floor(data.length/4),sel=0,sum=0,i,out;
  for(i=0;i<count;i++){
   var px=w?(i%w+0.5)/w:0.5,
    py=h?(Math.floor(i/w)+0.5)/h:0.5;
   out=PowerWindowLogic._apply(data[i*4],data[i*4+1],
    data[i*4+2],st,px,py);
   data[i*4]=out[0];data[i*4+1]=out[1];data[i*4+2]=out[2];
   sum+=out[3];if(out[3]>0.5)sel++}
  return {count:count,selected:sel,
   meanWeight:count?PowerWindowLogic.r4(sum/count):0,
   selectedPct:count?PowerWindowLogic.r4(sel/count*100):0}},
 moveShape:function(st,dx,dy){var L=PowerWindowLogic,
  o=L.normalize(st);
  if(o.shape==='polygon'){
   var b=L.bounds(o);
   dx=L.clamp(dx,-b.x0,1-b.x1);dy=L.clamp(dy,-b.y0,1-b.y1);
   o.points=o.points.map(function(p){
    return {x:L.r4(p.x+dx),y:L.r4(p.y+dy)}});
   var c=L.centroid(o);o.cx=c.x;o.cy=c.y;
  }else{
   o.cx=L.r4(L.clamp(o.cx+dx,0,1));
   o.cy=L.r4(L.clamp(o.cy+dy,0,1))}
  return L.normalize(o)},
 scaleShape:function(st,fx,fy){var L=PowerWindowLogic,
  o=L.normalize(st);
  fx=L.clamp(fx,0.1,4);fy=L.clamp(fy===undefined?fx:fy,0.1,4);
  if(o.shape==='polygon'){
   var c=L.centroid(o);
   o.points=o.points.map(function(p){
    return {x:L.r4(L.clamp(c.x+(p.x-c.x)*fx,0,1)),
     y:L.r4(L.clamp(c.y+(p.y-c.y)*fy,0,1))}});
  }else{
   o.w=L.r4(L.clamp(o.w*fx,0.05,1));
   o.h=L.r4(L.clamp(o.h*fy,0.05,1))}
  return L.normalize(o)},
 rotateShape:function(st,deg){var L=PowerWindowLogic,
  o=L.normalize(st);
  o.rotation=Math.round(L.clamp(o.rotation+deg,-180,180));
  if(o.shape==='polygon'){
   var c=L.centroid(o),a=deg*Math.PI/180,
    cos=Math.cos(a),sin=Math.sin(a);
   o.points=o.points.map(function(p){
    var dx=p.x-c.x,dy=p.y-c.y;
    return {x:L.r4(L.clamp(c.x+dx*cos-dy*sin,0,1)),
     y:L.r4(L.clamp(c.y+dx*sin+dy*cos,0,1))}})}
  return L.normalize(o)},
 /* إضافة نقطة على أقرب ضلع حتى يبقى المضلع مرتبًا */
 addPoint:function(st,x,y){var L=PowerWindowLogic,
  o=L.normalize(st),best=0,bd=Infinity,i;
  for(i=0;i<o.points.length;i++){
   var d=L.distSeg(x,y,o.points[i],
    o.points[(i+1)%o.points.length]);
   if(d<bd){bd=d;best=i}}
  o.points.splice(best+1,0,
   {x:L.r4(L.clamp(x,0,1)),y:L.r4(L.clamp(y,0,1))});
  o.selPoint=best+1;o.shape='polygon';
  return L.normalize(o)},
 movePoint:function(st,idx,x,y){var L=PowerWindowLogic,
  o=L.normalize(st);
  idx=Math.round(L.clamp(idx,0,o.points.length-1));
  o.points[idx]={x:L.r4(L.clamp(x,0,1)),
   y:L.r4(L.clamp(y,0,1))};
  o.selPoint=idx;return L.normalize(o)},
 deletePoint:function(st,idx){var L=PowerWindowLogic,
  o=L.normalize(st);
  if(o.points.length<=3)return o;
  idx=Math.round(L.clamp(
   idx===undefined?o.selPoint:idx,0,o.points.length-1));
  o.points.splice(idx,1);
  o.selPoint=Math.min(idx,o.points.length-1);
  return L.normalize(o)},
 preset:function(name,st){var L=PowerWindowLogic,
  o=L.normalize(st);
  if(name==='reset'){var en=o.enabled;
   o=L.defaults();o.enabled=en;return L.normalize(o)}
  var P={
   portrait:{shape:'ellipse',cx:0.5,cy:0.45,w:0.5,h:0.65,
    rotation:0,feather:30,invert:false,
    inside:{exposure:12,contrast:5,saturation:5},
    outside:{exposure:-12,contrast:0,saturation:-10}},
   vignette:{shape:'ellipse',cx:0.5,cy:0.5,w:0.85,h:0.85,
    rotation:0,feather:45,invert:true,
    inside:{exposure:0,contrast:0,saturation:0},
    outside:{exposure:-35,contrast:8,saturation:-15}},
   lower:{shape:'rect',cx:0.5,cy:0.8,w:0.9,h:0.3,
    rotation:0,feather:25,invert:false,
    inside:{exposure:-15,contrast:10,saturation:-20},
    outside:{exposure:0,contrast:0,saturation:0}},
   spot:{shape:'ellipse',cx:0.5,cy:0.5,w:0.35,h:0.35,
    rotation:0,feather:35,invert:false,
    inside:{exposure:18,contrast:8,saturation:10},
    outside:{exposure:-25,contrast:0,saturation:-25}},
   poly:{shape:'polygon',feather:15,invert:false,
    inside:{exposure:10,contrast:5,saturation:0},
    outside:{exposure:-10,contrast:0,saturation:0}}};
  if(P[name]){Object.keys(P[name]).forEach(function(k){
    o[k]=P[name][k]});o.enabled=true;o.highlight=false}
  return L.normalize(o)},
 contentRect:function(rw,rh,vw,vh){
  if(!(rw>0&&rh>0&&vw>0&&vh>0))
   return {x:0,y:0,w:0,h:0};
  var sc=Math.min(rw/vw,rh/vh),w=vw*sc,h=vh*sc;
  return {x:PowerWindowLogic.r4((rw-w)/2),
   y:PowerWindowLogic.r4((rh-h)/2),
   w:PowerWindowLogic.r4(w),h:PowerWindowLogic.r4(h)}},
 sampleSize:function(vw,vh,maxW){
  if(!(vw>0&&vh>0))return {w:0,h:0};
  var w=Math.min(maxW||320,vw);
  return {w:w,h:Math.max(2,Math.round(w*vh/vw))}},
 fmt:function(st,stats){st=PowerWindowLogic.normalize(st);
  var c=PowerWindowLogic.center(st),
   s=PowerWindowLogic.size(st);
  return st.shape+' c '+Math.round(c.x*100)+','
   +Math.round(c.y*100)+' size '+Math.round(s.w*100)+'x'
   +Math.round(s.h*100)+' rot '+st.rotation
   +' feather '+st.feather+' opacity '+st.opacity
   +(st.shape==='polygon'?' pts '+st.points.length:'')
   +(stats?' | selected '+stats.selectedPct+'%':'')},
 throttleDue:function(last,now,gap){
  return !last||now-last>=gap}
};
window.__rzPowerWindow=PowerWindowLogic;
function el(id){return document.getElementById(id)}
var L=PowerWindowLogic,LS='storynox.powerwindow.v1';
var panel=el('rzColorWheelsSoon'),vid=el('vid'),
 wrap=el('previewWrap');
if(!panel||!vid||!wrap)return;
var saved=null;
try{saved=JSON.parse(localStorage.getItem(LS)||'null')}catch(_){}
var state=L.normalize(saved),addMode=false,lastDraw=0,draws=0,
 lastStats=null,drag=null;
var SLIDERS=[
 ['feather','Feather',0,50,'%'],
 ['opacity','Opacity',0,100,'%'],
 ['rotation','Rotation',-180,180,'°'],
 ['width','Width',5,100,'%'],['height','Height',5,100,'%'],
 ['cx','Center X',0,100,'%'],['cy','Center Y',0,100,'%']];
var CORR=[
 ['in-exposure','In Exposure',-100,100],
 ['in-contrast','In Contrast',-100,100],
 ['in-saturation','In Saturation',-100,100],
 ['out-exposure','Out Exposure',-100,100],
 ['out-contrast','Out Contrast',-100,100],
 ['out-saturation','Out Saturation',-100,100]];
function rowHtml(s,unit){
 return '<div class="rzPwRow"><label for="rzPw-'+s[0]
  +'">'+s[1]+'</label><input type="range" id="rzPw-'+s[0]
  +'" min="'+s[2]+'" max="'+s[3]+'" step="1">'
  +'<output id="rzPwVal-'+s[0]+'"></output></div>'}
var box=document.createElement('div');
box.id='rzPowerWindowPro';
box.innerHTML='<b>Power Windows — نوافذ تلوين</b>'
 +'<small>اسحب الشكل فوق Program وحجّمه من المقابض ودوّره '
 +'من المقبض الذهبي، باللمس والفأرة؛ الأسهم تحرّك و'
 +'Shift+الأسهم تحجّم وAlt+يمين/يسار تدوّر. المضلع: اسحب '
 +'نقاطه، وانقر + على ضلع للإضافة، وحدّد نقطة ثم احذفها.</small>'
 +'<div class="rzPwBar" role="group" '
 +'aria-label="أوضاع Power Window">'
 +'<button type="button" class="alt" id="rzPwEnable" '
 +'aria-pressed="false">تفعيل</button>'
 +'<button type="button" class="alt" id="rzPwHighlight" '
 +'aria-pressed="false">Highlight</button>'
 +'<button type="button" class="alt" id="rzPwInvert" '
 +'aria-pressed="false">Invert</button>'
 +'<button type="button" class="alt" id="rzPwHandles" '
 +'aria-pressed="true">المقابض</button></div>'
 +'<div class="rzPwBar" role="group" aria-label="شكل النافذة">'
 +'<button type="button" class="alt" id="rzPwShape-ellipse" '
 +'aria-pressed="false">Ellipse بيضاوي</button>'
 +'<button type="button" class="alt" id="rzPwShape-rect" '
 +'aria-pressed="false">Rectangle مستطيل</button>'
 +'<button type="button" class="alt" id="rzPwShape-polygon" '
 +'aria-pressed="false">Polygon مضلع</button></div>'
 +'<div class="rzPwBar" role="group" '
 +'aria-label="نقاط المضلع">'
 +'<button type="button" class="alt" id="rzPwAddPoint" '
 +'aria-pressed="false">إضافة نقطة بالنقر</button>'
 +'<button type="button" class="alt" id="rzPwDelPoint">'
 +'حذف النقطة المحددة</button></div>'
 +'<div class="rzPwGrid">'
 +SLIDERS.map(function(s){return rowHtml(s)}).join('')
 +'</div>'
 +'<div class="rzPwHead">Correction — داخل / خارج</div>'
 +'<div class="rzPwGrid">'
 +CORR.map(function(s){return rowHtml(s)}).join('')
 +'</div>'
 +'<div class="rzPwBar" role="group" '
 +'aria-label="نوافذ جاهزة">'
 +[['portrait','بورتريه'],['vignette','فينييت'],
   ['lower','شريط سفلي'],['spot','بقعة ضوء'],
   ['poly','مضلع']]
  .map(function(p){return '<button type="button" class="alt" '
   +'id="rzPwPreset-'+p[0]+'">'+p[1]+'</button>'})
  .join('')
 +'<button type="button" class="alt" id="rzPwReset">'
 +'تصفير</button>'
 +'<button type="button" id="rzPwJson">تصدير JSON</button>'
 +'</div>'
 +'<div id="rzPwNote">حدّ المعاينة: النافذة وتصحيحها '
 +'يُطبَّقان فعليًا على معاينة Program بطبقة Canvas بعرض حتى '
 +'320px فوق طبقة Qualifier إن فُعّلت، مع نسخ فلتر المنزلقات '
 +'والعجلات والمنحنيات القائم، ولا يغيّران التصدير تلقائيًا؛ '
 +'الشريط السفلي 40px يبقى مكشوفًا لأزرار التشغيل، وJSON '
 +'المصدّر هو طريق التطبيق باعتمادك.</div>'
 +'<div id="rzPwStatus" aria-live="polite"></div>';
var anchor=el('rzQualifierPro')||el('rzCurvesPro');
if(anchor&&anchor.after)anchor.after(box);
else panel.appendChild(box);
var canvas=document.createElement('canvas');
canvas.id='rzPwCanvas';
canvas.setAttribute('aria-hidden','true');
wrap.appendChild(canvas);
var overlay=document.createElement('div');
overlay.id='rzPwOverlay';
overlay.setAttribute('tabindex','0');
overlay.setAttribute('role','application');
overlay.setAttribute('aria-label',
 'Power Window: اسحب الشكل، الأسهم تحرك، Shift تحجم، Alt تدور');
wrap.appendChild(overlay);
var off=document.createElement('canvas');
var status=el('rzPwStatus');
function save(){try{localStorage.setItem(LS,
 JSON.stringify(state))}catch(_){}}
function sliderVal(key){
 var c=L.center(state),s=L.size(state);
 if(key==='width')return Math.round(s.w*100);
 if(key==='height')return Math.round(s.h*100);
 if(key==='cx')return Math.round(c.x*100);
 if(key==='cy')return Math.round(c.y*100);
 return state[key]}
function corrVal(key){
 var p=key.split('-');
 return (p[0]==='in'?state.inside:state.outside)[p[1]]}
function syncUi(){
 [['rzPwEnable',state.enabled],
  ['rzPwHighlight',state.highlight],
  ['rzPwInvert',state.invert],
  ['rzPwHandles',state.showHandles],
  ['rzPwAddPoint',addMode],
  ['rzPwShape-ellipse',state.shape==='ellipse'],
  ['rzPwShape-rect',state.shape==='rect'],
  ['rzPwShape-polygon',state.shape==='polygon']]
 .forEach(function(p){var b=el(p[0]);
   if(b)b.setAttribute('aria-pressed',p[1]?'true':'false')});
 SLIDERS.forEach(function(s){
  var inp=el('rzPw-'+s[0]),out=el('rzPwVal-'+s[0]),
   v=sliderVal(s[0]);
  if(inp)inp.value=v;
  if(out)out.textContent=v+s[4]});
 CORR.forEach(function(s){
  var inp=el('rzPw-'+s[0]),out=el('rzPwVal-'+s[0]),
   v=corrVal(s[0]);
  if(inp)inp.value=v;
  if(out)out.textContent=(v>0?'+':'')+v});
 status.textContent=(state.enabled
  ?(addMode?'add point: click on Program':'power window on')
  :'power window off — preview unchanged')
  +' | '+L.fmt(state,lastStats)}
function pct(v){return (v*100).toFixed(2)+'%'}
function handleHtml(kind,x,y,label,extra){
 return '<div class="rzPwHandle '+extra+'" data-pw="'+kind
  +'" title="'+label+'" style="left:'+pct(x)+';top:'
  +pct(y)+'"></div>'}
function renderOverlay(){
 if(!state.enabled){overlay.style.display='none';return}
 overlay.style.display='block';
 var c=L.center(state),s=L.size(state),html='';
 var shape='';
 if(state.shape==='polygon'){
  var pts=state.points.map(function(p){
   return (p.x*1000)+','+(p.y*1000)}).join(' ');
  shape='<polygon points="'+pts+'" fill="rgba(255,212,121,.10)"'
   +' stroke="#ffd479" stroke-width="2"'
   +' vector-effect="non-scaling-stroke"/>';
 }else{
  var f=state.feather/100,tag=state.shape==='rect'
   ?'rect':'ellipse';
  function one(scale,dash,op){
   if(tag==='rect')
    return '<rect x="'+((state.cx-state.w*scale/2)*1000)
     +'" y="'+((state.cy-state.h*scale/2)*1000)
     +'" width="'+(state.w*scale*1000)+'" height="'
     +(state.h*scale*1000)+'" fill="rgba(255,212,121,'
     +op+')" stroke="#ffd479" stroke-width="2"'
     +(dash?' stroke-dasharray="6 5"':'')
     +' vector-effect="non-scaling-stroke" transform="rotate('
     +state.rotation+' '+(state.cx*1000)+' '
     +(state.cy*1000)+')"/>';
   return '<ellipse cx="'+(state.cx*1000)+'" cy="'
    +(state.cy*1000)+'" rx="'+(state.w*scale*500)
    +'" ry="'+(state.h*scale*500)
    +'" fill="rgba(255,212,121,'+op+')" stroke="#ffd479"'
    +' stroke-width="2"'+(dash?' stroke-dasharray="6 5"':'')
    +' vector-effect="non-scaling-stroke" transform="rotate('
    +state.rotation+' '+(state.cx*1000)+' '
    +(state.cy*1000)+')"/>'}
  shape=(f>0?one(1+f,true,0):'')+one(1,false,.10)
   +(f>0?one(Math.max(.05,1-f),true,0):'');
 }
 html='<svg viewBox="0 0 1000 1000" '
  +'preserveAspectRatio="none" aria-hidden="true">'
  +shape+'</svg>';
 if(state.showHandles){
  var a=state.shape==='polygon'?0
   :state.rotation*Math.PI/180,
   cos=Math.cos(a),sin=Math.sin(a);
  [[-1,-1],[1,-1],[1,1],[-1,1]].forEach(function(q,i){
   var dx=q[0]*s.w/2,dy=q[1]*s.h/2;
   html+=handleHtml('scale',c.x+dx*cos-dy*sin,
    c.y+dx*sin+dy*cos,'تحجيم النافذة','')});
  var upx=c.x+(s.h/2+0.07)*sin,upy=c.y-(s.h/2+0.07)*cos;
  html+=handleHtml('rotate',upx,upy,'تدوير النافذة',
   'rzPwRotate');
  html+=handleHtml('move',c.x,c.y,'تحريك النافذة','');
  if(state.shape==='polygon'){
   state.points.forEach(function(p,i){
    var q=state.points[(i+1)%state.points.length];
    html+='<div class="rzPwHandle rzPwMid" data-pw="mid"'
     +' data-pw-idx="'+i+'" title="إضافة نقطة على هذا الضلع"'
     +' style="left:'+pct((p.x+q.x)/2)+';top:'
     +pct((p.y+q.y)/2)+'">+</div>';
    html+='<div class="rzPwHandle rzPwVertex'
     +(i===state.selPoint?' sel':'')
     +'" data-pw="vertex" data-pw-idx="'+i
     +'" title="نقطة مضلع: اسحبها" style="left:'+pct(p.x)
     +';top:'+pct(p.y)+'"></div>'})}
 }
 overlay.innerHTML=html}
function refresh(force){
 renderOverlay();
 if(!state.enabled){canvas.style.display='none';return}
 var now=Date.now();
 if(!force&&!L.throttleDue(lastDraw,now,120))return;
 if(!(vid.videoWidth>0&&vid.videoHeight>0
      &&vid.readyState>=2)){
  status.textContent='power window waiting for Program frame'
   +' | '+L.fmt(state,null);return}
 try{
  var vr=vid.getBoundingClientRect(),
   wr=wrap.getBoundingClientRect(),
   cr=L.contentRect(vr.width,vr.height,
    vid.videoWidth,vid.videoHeight),
   visH=Math.max(10,cr.h-40),frac=visH/cr.h,
   size=L.sampleSize(vid.videoWidth,vid.videoHeight,320),
   ch=Math.max(2,Math.round(size.h*frac));
  canvas.width=size.w;canvas.height=ch;
  off.width=size.w;off.height=ch;
  var left=(vr.left-wr.left+cr.x)+'px',
   top=(vr.top-wr.top+cr.y)+'px';
  canvas.style.left=left;canvas.style.top=top;
  canvas.style.width=cr.w+'px';
  canvas.style.height=visH+'px';
  canvas.style.display='block';
  canvas.style.filter=vid.style.filter||'';
  overlay.style.left=left;overlay.style.top=top;
  overlay.style.width=cr.w+'px';
  overlay.style.height=visH+'px';
  var qual=el('rzQualCanvas'),
   useQual=qual&&qual.style.display==='block'
    &&qual.width>0&&qual.height>0,
   octx=off.getContext('2d'),ctx=canvas.getContext('2d');
  if(useQual)octx.drawImage(qual,0,0,qual.width,qual.height,
   0,0,size.w,ch);
  else octx.drawImage(vid,0,0,vid.videoWidth,
   vid.videoHeight*frac,0,0,size.w,ch);
  var img=octx.getImageData(0,0,size.w,ch);
  lastStats=L.process(img.data,size.w,ch,state);
  ctx.putImageData(img,0,0);
  lastDraw=Date.now();draws++;syncUi();
 }catch(_){
  canvas.style.display='none';
  status.textContent='power window frame unreadable in this '
   +'browser; settings saved locally | '+L.fmt(state,null)}}
function commit(){state=L.normalize(state);save();syncUi();
 refresh(true)}
SLIDERS.forEach(function(s){
 var inp=el('rzPw-'+s[0]);
 if(inp)inp.addEventListener('input',function(){
  var v=parseFloat(inp.value),key=s[0];
  state.enabled=true;
  if(key==='rotation'){
   state=L.rotateShape(state,v-state.rotation);
   state.rotation=Math.round(v)}
  else if(key==='width'||key==='height'){
   var sz=L.size(state),cur=key==='width'?sz.w:sz.h,
    ratio=cur>0?(v/100)/cur:1;
   state=L.scaleShape(state,
    key==='width'?ratio:1,key==='height'?ratio:1)}
  else if(key==='cx'||key==='cy'){
   var c=L.center(state);
   state=L.moveShape(state,
    key==='cx'?v/100-c.x:0,key==='cy'?v/100-c.y:0)}
  else state[key]=v;
  commit()})});
CORR.forEach(function(s){
 var inp=el('rzPw-'+s[0]);
 if(inp)inp.addEventListener('input',function(){
  var p=s[0].split('-');
  (p[0]==='in'?state.inside:state.outside)[p[1]]
   =parseFloat(inp.value);
  state.enabled=true;commit()})});
function toggleBtn(id,key){
 var b=el(id);
 if(b)b.addEventListener('click',function(){
  state[key]=!state[key];
  if(key!=='enabled'&&key!=='showHandles'&&state[key])
   state.enabled=true;
  commit()})}
toggleBtn('rzPwEnable','enabled');
toggleBtn('rzPwHighlight','highlight');
toggleBtn('rzPwInvert','invert');
toggleBtn('rzPwHandles','showHandles');
['ellipse','rect','polygon'].forEach(function(shape){
 var b=el('rzPwShape-'+shape);
 if(b)b.addEventListener('click',function(){
  state.shape=shape;state.enabled=true;commit()})});
var addBtn=el('rzPwAddPoint');
if(addBtn)addBtn.addEventListener('click',function(){
 addMode=!addMode;
 if(addMode){state.shape='polygon';state.enabled=true}
 commit()});
var delBtn=el('rzPwDelPoint');
if(delBtn)delBtn.addEventListener('click',function(){
 if(state.shape!=='polygon'){
  status.textContent='delete point: switch to Polygon first'
   +' | '+L.fmt(state,lastStats);return}
 if(state.points.length<=3){
  status.textContent='delete point: polygon needs 3+ points'
   +' | '+L.fmt(state,lastStats);return}
 state=L.deletePoint(state);commit()});
['portrait','vignette','lower','spot','poly'].forEach(
 function(name){
  var b=el('rzPwPreset-'+name);
  if(b)b.addEventListener('click',function(){
   state=L.preset(name,state);addMode=false;commit()})});
var resetBtn=el('rzPwReset');
if(resetBtn)resetBtn.addEventListener('click',function(){
 state=L.preset('reset',state);addMode=false;commit()});
var jsonBtn=el('rzPwJson');
if(jsonBtn)jsonBtn.addEventListener('click',function(){
 var text=JSON.stringify({tool:'Story Nox Power Window',
  version:1,powerWindow:state,stats:lastStats,
  note:'نافذة تلوين للمعاينة محفوظة محليًا؛ لا تغيّر '
   +'التصدير تلقائيًا'},null,2);
 try{
  var blob=new Blob([text],{type:'application/json'});
  var a=document.createElement('a');
  a.href=URL.createObjectURL(blob);
  a.download='story-nox-powerwindow.json';a.click();
  if(URL.revokeObjectURL)URL.revokeObjectURL(a.href);
  status.textContent='exported story-nox-powerwindow.json | '
   +L.fmt(state,lastStats);
 }catch(_){
  status.textContent='export failed in this browser; '
   +'power window saved locally | '+L.fmt(state,lastStats)}});
/* سحب/تحجيم/تدوير/نقاط: pointer واحد على طبقة التحرير */
function posFromEvent(ev){
 var r=overlay.getBoundingClientRect();
 if(!r||!r.width||!r.height)return null;
 return {x:L.clamp((ev.clientX-r.left)/r.width,0,1),
  y:L.clamp((ev.clientY-r.top)/r.height,0,1)}}
overlay.addEventListener('pointerdown',function(ev){
 if(!state.enabled)return;
 var pos=posFromEvent(ev);if(!pos)return;
 if(ev.preventDefault)ev.preventDefault();
 if(overlay.focus)overlay.focus();
 var t=ev.target||{},
  kind=t.getAttribute?t.getAttribute('data-pw'):null,
  idx=t.getAttribute?parseInt(
   t.getAttribute('data-pw-idx'),10):NaN;
 if(addMode){
  state=L.addPoint(state,pos.x,pos.y);
  addMode=false;commit();return}
 if(kind==='mid'&&state.shape==='polygon'
    &&isFinite(idx)){
  var p=state.points[idx],
   q=state.points[(idx+1)%state.points.length];
  state=L.addPoint(state,(p.x+q.x)/2,(p.y+q.y)/2);
  commit();return}
 if(kind==='vertex'&&isFinite(idx))
  state.selPoint=idx;
 drag={mode:kind==='scale'?'scale'
   :kind==='rotate'?'rotate'
   :kind==='vertex'?'vertex':'move',
  idx:isFinite(idx)?idx:state.selPoint,
  start:pos,orig:JSON.parse(JSON.stringify(state)),
  center:L.center(state)};
 if(overlay.setPointerCapture&&ev.pointerId!==undefined){
  try{overlay.setPointerCapture(ev.pointerId)}catch(_){}}
 commit()});
overlay.addEventListener('pointermove',function(ev){
 if(!drag)return;
 var pos=posFromEvent(ev);if(!pos)return;
 if(ev.preventDefault)ev.preventDefault();
 var o=drag.orig;
 if(drag.mode==='move')
  state=L.moveShape(o,pos.x-drag.start.x,
   pos.y-drag.start.y);
 else if(drag.mode==='vertex')
  state=L.movePoint(o,drag.idx,pos.x,pos.y);
 else if(drag.mode==='scale'){
  var d0=Math.hypot(drag.start.x-drag.center.x,
    drag.start.y-drag.center.y),
   d1=Math.hypot(pos.x-drag.center.x,
    pos.y-drag.center.y);
  state=L.scaleShape(o,d0>0.001?d1/d0:1)}
 else if(drag.mode==='rotate'){
  var a0=Math.atan2(drag.start.y-drag.center.y,
    drag.start.x-drag.center.x),
   a1=Math.atan2(pos.y-drag.center.y,
    pos.x-drag.center.x);
  state=L.rotateShape(o,(a1-a0)*180/Math.PI)}
 commit()});
function endDrag(){drag=null}
overlay.addEventListener('pointerup',endDrag);
overlay.addEventListener('pointercancel',endDrag);
overlay.addEventListener('keydown',function(ev){
 var step=0.01,used=true;
 if(ev.key==='Delete'||ev.key==='Backspace'){
  if(state.shape==='polygon'
   &&state.points.length>3)
   state=L.deletePoint(state);
 }else if(ev.altKey&&(ev.key==='ArrowRight'
   ||ev.key==='ArrowLeft')){
  state=L.rotateShape(state,
   (ev.key==='ArrowRight'?1:-1)*(ev.shiftKey?10:1));
 }else if(ev.shiftKey&&ev.key.indexOf('Arrow')===0){
  var f=(ev.key==='ArrowRight'||ev.key==='ArrowUp')
   ?1.05:0.95;
  state=L.scaleShape(state,
   (ev.key==='ArrowRight'||ev.key==='ArrowLeft')?f:1,
   (ev.key==='ArrowUp'||ev.key==='ArrowDown')?f:1);
 }else if(ev.key==='ArrowRight')
  state=L.moveShape(state,step,0);
 else if(ev.key==='ArrowLeft')
  state=L.moveShape(state,-step,0);
 else if(ev.key==='ArrowDown')
  state=L.moveShape(state,0,step);
 else if(ev.key==='ArrowUp')
  state=L.moveShape(state,0,-step);
 else used=false;
 if(used){if(ev.preventDefault)ev.preventDefault();
  state.enabled=true;commit()}});
/* زر Power Window القائم يبدّل هذه الأداة بدل قناع ellipse
   الثابت الذي كان يقص المعاينة؛ الالتقاط يسبق handler القائم
   ولا يمس منزلقات/عجلات/منحنيات/Qualifier */
var oldBtn=panel.querySelector
 ?panel.querySelector('[data-live="powerwindow"]'):null;
if(oldBtn)oldBtn.addEventListener('click',function(ev){
 if(ev.preventDefault)ev.preventDefault();
 if(ev.stopPropagation)ev.stopPropagation();
 state.enabled=!state.enabled;
 if(vid.style.clipPath
  &&vid.style.clipPath.indexOf('ellipse')>=0)
  vid.style.clipPath='';
 commit();
 var out=panel.querySelector
  ?panel.querySelector('.rzLiveOut'):null;
 if(out)out.textContent='Power Window '
  +(state.enabled?'مفعّل — اسحب الشكل فوق Program'
   :'مطفأ');
 if(box.scrollIntoView)box.scrollIntoView({block:'nearest'});
},true);
vid.addEventListener('timeupdate',function(){refresh(false)});
['seeked','play','pause','loadeddata'].forEach(function(ev){
 vid.addEventListener(ev,function(){refresh(true)})});
if(window.addEventListener)window.addEventListener('resize',
 function(){refresh(true)});
if(window.MutationObserver&&document.body){
 new MutationObserver(function(){refresh(true)})
  .observe(document.body,{attributes:true,
   attributeFilter:['data-rz-layout-page']});
 new MutationObserver(function(){
  if(state.enabled)canvas.style.filter=vid.style.filter||''})
  .observe(vid,{attributes:true,attributeFilter:['style']})}
window.__rzPowerWindowState=function(){
 return {state:JSON.parse(JSON.stringify(state)),
  addMode:addMode,draws:draws,stats:lastStats,
  canvas:canvas.style.display||'',
  overlay:overlay.style.display||'',
  filter:canvas.style.filter||'',
  status:status.textContent}};
commit();
})();
