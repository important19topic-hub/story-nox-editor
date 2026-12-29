
/* __SCOPES_PRO__ Scopes: قياس حقيقي من فريم Program الحالي */
(function(){
"use strict";
var ScopesLogic={
 KINDS:['waveform','vectorscope','parade','histogram','cie'],
 LABELS:{waveform:'Waveform',vectorscope:'Vectorscope',
  parade:'RGB Parade',histogram:'Histogram',
  cie:'CIE Chromaticity'},
 clamp:function(v,lo,hi){v=+v;if(!isFinite(v))return lo;
  return Math.min(Math.max(v,lo),hi)},
 r4:function(v){return Math.round(v*10000)/10000},
 /* Luma ‏Rec.709 على مقياس 0..255 */
 luma:function(r,g,b){return 0.2126*r+0.7152*g+0.0722*b},
 /* Pb/Pr ‏Rec.709 من RGB ‏0..1 */
 chroma:function(r,g,b){
  var y=0.2126*r+0.7152*g+0.0722*b;
  return {cb:0.5389*(b-y),cr:0.6350*(r-y)}},
 /* أهداف Vectorscope القياسية لأشرطة 75% */
 targets:function(){
  var bars=[['R',.75,0,0],['Mg',.75,0,.75],['B',0,0,.75],
   ['Cy',0,.75,.75],['G',0,.75,0],['Yl',.75,.75,0]];
  return bars.map(function(t){
   var c=ScopesLogic.chroma(t[1],t[2],t[3]);
   return {name:t[0],cb:ScopesLogic.r4(c.cb),
    cr:ScopesLogic.r4(c.cr)}})},
 /* عينة مخفضة داخل صندوق max×max مع حفظ النسبة */
 sampleSize:function(vw,vh,max){
  max=ScopesLogic.clamp(max||192,16,512);
  vw=+vw;vh=+vh;
  if(!isFinite(vw)||!isFinite(vh)||vw<1||vh<1)
   return {w:0,h:0};
  var s=Math.min(1,max/vw,max/vh);
  return {w:Math.max(2,Math.round(vw*s)),
   h:Math.max(2,Math.round(vh*s))}},
 normalize:function(saved){
  saved=(saved&&typeof saved==='object')?saved:{};
  return {kind:ScopesLogic.KINDS.indexOf(saved.kind)>=0
    ?saved.kind:'waveform',
   auto:saved.auto!==false}},
 throttleDue:function(last,now,interval){
  return !last||(now-last)>=(interval||150)},
 alpha:function(count,max){
  if(!count||!max)return 0;
  return ScopesLogic.r4(Math.min(1,
   0.22+0.78*Math.log1p(count)/Math.log1p(max)))},
 fmtTime:function(t){
  t=Math.max(0,+t||0);
  var m=Math.floor(t/60),s=t-m*60;
  return (m<10?'0':'')+m+':'+(s<10?'0':'')+s.toFixed(2)},
 /* تجميع نقي: Histogram وWaveform وParade وVectorscope وCIE
    وإحصاءات من مصفوفة RGBA معلومة — يُفحص بـnode بلا DOM */
 aggregate:function(data,w,h,cols,rows,bins){
  var L=ScopesLogic;
  cols=Math.round(L.clamp(cols||128,8,512));
  rows=Math.round(L.clamp(rows||64,8,256));
  bins=Math.round(L.clamp(bins||64,8,256));
  w=Math.max(0,Math.floor(+w||0));
  h=Math.max(0,Math.floor(+h||0));
  var vs=64;
  function zeros(n){return new Array(n).fill(0)}
  var agg={count:0,cols:cols,rows:rows,bins:bins,vsize:vs,
   histR:zeros(bins),histG:zeros(bins),histB:zeros(bins),
   histY:zeros(bins),wave:zeros(cols*rows),
   parade:[zeros(cols*rows),zeros(cols*rows),
    zeros(cols*rows)],
   vector:zeros(vs*vs),cie:zeros(vs*vs),
   maxHist:0,maxWave:0,maxParade:0,maxVector:0,maxCie:0,
   mean:{r:0,g:0,b:0,y:0},minY:255,maxY:0,
   clipLow:0,clipHigh:0};
  if(!data||!w||!h){agg.minY=0;return agg}
  var sr=0,sg=0,sb=0,sy=0,low=0,high=0;
  for(var py=0;py<h;py++)for(var px=0;px<w;px++){
   var i=(py*w+px)*4;
   if(i+2>=data.length)continue;
   var r=data[i],g=data[i+1],b=data[i+2];
   var y=L.luma(r,g,b);
   agg.count++;sr+=r;sg+=g;sb+=b;sy+=y;
   if(y<agg.minY)agg.minY=y;
   if(y>agg.maxY)agg.maxY=y;
   if(y<=1)low++;if(y>=254)high++;
   var hb=function(v){
    return Math.min(bins-1,Math.floor(v/256*bins))};
   agg.histR[hb(r)]++;agg.histG[hb(g)]++;
   agg.histB[hb(b)]++;agg.histY[hb(y)]++;
   var col=Math.min(cols-1,Math.floor(px/w*cols));
   var lv=function(v){
    return Math.min(rows-1,Math.floor(v/256*rows))};
   agg.wave[col*rows+lv(y)]++;
   agg.parade[0][col*rows+lv(r)]++;
   agg.parade[1][col*rows+lv(g)]++;
   agg.parade[2][col*rows+lv(b)]++;
   var c=L.chroma(r/255,g/255,b/255);
   var gx=Math.round(L.clamp(
     Math.floor((c.cb+0.5)*vs),0,vs-1));
   var gy=Math.round(L.clamp(
     Math.floor((c.cr+0.5)*vs),0,vs-1));
   agg.vector[gy*vs+gx]++;
   var sum=r+g+b;
   if(sum>0){
    var cx=Math.min(vs-1,Math.floor(r/sum*vs));
    var cy=Math.min(vs-1,Math.floor(g/sum*vs));
    agg.cie[cy*vs+cx]++}}
  if(!agg.count){agg.minY=0;return agg}
  var peak=function(a){
   var m=0;for(var k=0;k<a.length;k++)
    if(a[k]>m)m=a[k];return m};
  agg.maxHist=Math.max(peak(agg.histR),peak(agg.histG),
   peak(agg.histB),peak(agg.histY));
  agg.maxWave=peak(agg.wave);
  agg.maxParade=Math.max(peak(agg.parade[0]),
   peak(agg.parade[1]),peak(agg.parade[2]));
  agg.maxVector=peak(agg.vector);
  agg.maxCie=peak(agg.cie);
  agg.mean={r:L.r4(sr/agg.count),g:L.r4(sg/agg.count),
   b:L.r4(sb/agg.count),y:L.r4(sy/agg.count)};
  agg.minY=L.r4(agg.minY);agg.maxY=L.r4(agg.maxY);
  agg.clipLow=L.r4(low/agg.count);
  agg.clipHigh=L.r4(high/agg.count);
  return agg},
 fmtStats:function(agg){
  if(!agg||!agg.count)return 'Y avg — • no frame';
  return 'Y avg '+agg.mean.y.toFixed(1)
   +' min '+agg.minY.toFixed(0)+' max '+agg.maxY.toFixed(0)
   +' • black clip '+(agg.clipLow*100).toFixed(1)+'%'
   +' • white clip '+(agg.clipHigh*100).toFixed(1)+'%'}
};
window.__rzScopes=ScopesLogic;
function el(id){return document.getElementById(id)}
var L=ScopesLogic,LS='storynox.scopes.v1';
var panel=el('rzScopesSoon'),vid=el('vid');
var cv=el('rzScopeCanvas'),insp=el('rzScopes');
if(!panel||!vid||!cv)return;
var saved=null;
try{saved=JSON.parse(localStorage.getItem(LS)||'null')}catch(_){}
var state=L.normalize(saved);
var lastDraw=0,draws=0,lastAgg=null,lastSample=null;
function save(){try{localStorage.setItem(LS,
 JSON.stringify(state))}catch(_){}}
/* تبويبات: الأزرار القائمة نفسها (handlersها تعمل أولًا) + Histogram */
var btnsWrap=panel.querySelector('.rzScopeBtns');
var tabs=[];
function addTab(kind,btn){
 btn.setAttribute('data-rz-scope',kind);
 btn.addEventListener('click',function(){
  state.kind=kind;save();syncTabs();refresh(true)});
 tabs.push(btn);return btn}
if(btnsWrap){
 var existing=btnsWrap.querySelectorAll('[data-live]');
 for(var bi=0;bi<existing.length;bi++){
  var k=existing[bi].getAttribute('data-live')||'';
  if(k.indexOf('scope-')===0)
   addTab(k.slice(6),existing[bi])}
 var histBtn=document.createElement('button');
 histBtn.type='button';histBtn.className='rzLiveBtn';
 histBtn.textContent='Histogram';
 btnsWrap.appendChild(histBtn);
 addTab('histogram',histBtn)}
function syncTabs(){
 tabs.forEach(function(b){
  var on=b.getAttribute('data-rz-scope')===state.kind;
  b.classList.toggle('active',on);
  b.setAttribute('aria-pressed',on?'true':'false')})}
/* شريط تحكم وحالة وحدّ معلن بعد الكانفس */
var bar=document.createElement('div');
bar.className='rzScopeBar';
bar.innerHTML='<button type="button" id="rzScopeAuto" '
 +'aria-pressed="true">تحديث حي مع التشغيل</button>'
 +'<button type="button" id="rzScopeNow" class="alt">'
 +'قياس الفريم الآن</button>';
var status=document.createElement('div');
status.id='rzScopeStatus';status.setAttribute('aria-live','polite');
var stats=document.createElement('div');
stats.id='rzScopeStats';
var note=document.createElement('div');
note.id='rzScopeNote';
note.textContent='حدّ القياس: Scopes حقيقية من بكسلات فريم '
 +'Program الحالي بعينة مخفضة حتى 192×192 للأداء '
 +'(getImageData) وتحديث حي مقيد المعدل؛ تقيس الفريم الخام '
 +'قبل فلاتر CSS للمعاينة (العجلات والمنحنيات لا تدخل '
 +'القياس)، وليست بديلًا عن قياس ملف التصدير النهائي.';
if(cv.after){cv.after(bar);bar.after(status);
 status.after(stats);stats.after(note)}
var autoBtn=el('rzScopeAuto'),nowBtn=el('rzScopeNow');
function syncAuto(){
 if(autoBtn)autoBtn.setAttribute('aria-pressed',
  state.auto?'true':'false')}
if(autoBtn)autoBtn.addEventListener('click',function(){
 state.auto=!state.auto;save();syncAuto();
 status.textContent='التحديث الحي '+(state.auto
  ?'مفعّل — يُقاس الفريم مع الزمن والتشغيل':'مطفأ — قياس يدوي');
 if(state.auto)refresh(true)});
if(nowBtn)nowBtn.addEventListener('click',function(){
 refresh(true)});
/* رسم الكثافة: شبكة عدّادات إلى ImageData ثم تمديد على الكانفس */
function densityCanvas(grid,cols,rows,max,colorFn){
 var off=document.createElement('canvas');
 off.width=cols;off.height=rows;
 var ox=off.getContext('2d');
 var img=ox.createImageData(cols,rows);
 for(var y=0;y<rows;y++)for(var x=0;x<cols;x++){
  var c=grid[x*rows+(rows-1-y)];
  var a=L.alpha(c,max);
  if(!a)continue;
  var rgb=colorFn(x,y),i=(y*cols+x)*4;
  img.data[i]=rgb[0];img.data[i+1]=rgb[1];
  img.data[i+2]=rgb[2];img.data[i+3]=Math.round(a*255)}
 ox.putImageData(img,0,0);return off}
function gridCanvas(grid,size,max,colorFn){
 var off=document.createElement('canvas');
 off.width=size;off.height=size;
 var ox=off.getContext('2d');
 var img=ox.createImageData(size,size);
 for(var y=0;y<size;y++)for(var x=0;x<size;x++){
  var c=grid[(size-1-y)*size+x];
  var a=L.alpha(c,max);
  if(!a)continue;
  var rgb=colorFn(x/size-0.5,(size-1-y)/size-0.5);
  var i=(y*size+x)*4;
  img.data[i]=rgb[0];img.data[i+1]=rgb[1];
  img.data[i+2]=rgb[2];img.data[i+3]=Math.round(a*255)}
 ox.putImageData(img,0,0);return off}
function graticuleY(x,px,py,pw,ph){
 x.strokeStyle='rgba(150,170,200,.28)';
 x.fillStyle='rgba(190,205,230,.75)';
 x.font='10px sans-serif';x.textAlign='left';
 [0,25,50,75,100].forEach(function(v){
  var yy=py+ph-(v/100)*ph;
  x.beginPath();x.moveTo(px,yy);x.lineTo(px+pw,yy);x.stroke();
  x.fillText(String(v),2,yy+3)});
 x.strokeStyle='rgba(150,170,200,.14)';
 [0.25,0.5,0.75].forEach(function(f){
  x.beginPath();x.moveTo(px+pw*f,py);
  x.lineTo(px+pw*f,py+ph);x.stroke()})}
function drawHistogram(x,agg,px,py,pw,ph){
 graticuleY(x,px,py,pw,ph);
 var series=[[agg.histR,'rgba(230,60,60,.55)'],
  [agg.histG,'rgba(60,220,90,.5)'],
  [agg.histB,'rgba(80,120,250,.55)']];
 series.forEach(function(s){
  x.fillStyle=s[1];x.beginPath();x.moveTo(px,py+ph);
  s[0].forEach(function(v,b){
   var xx=px+(b+0.5)/agg.bins*pw;
   var yy=py+ph-Math.sqrt(v/(agg.maxHist||1))*ph;
   x.lineTo(xx,yy)});
  x.lineTo(px+pw,py+ph);x.closePath();x.fill()});
 x.strokeStyle='rgba(240,245,255,.9)';x.beginPath();
 agg.histY.forEach(function(v,b){
  var xx=px+(b+0.5)/agg.bins*pw;
  var yy=py+ph-Math.sqrt(v/(agg.maxHist||1))*ph;
  if(b===0)x.moveTo(xx,yy);else x.lineTo(xx,yy)});
 x.stroke()}
function drawKind(canvas,kind,agg){
 if(!canvas||!canvas.getContext)return;
 var x=canvas.getContext('2d');
 var W=canvas.width,H=canvas.height;
 x.fillStyle='#05070a';x.fillRect(0,0,W,H);
 var px=26,py=8,pw=W-px-8,ph=H-py-16;
 if(!agg||!agg.count){
  x.fillStyle='#8a94a6';x.font='13px sans-serif';
  x.textAlign='center';
  x.fillText('لا فريم جاهز بعد — شغّل المعاينة',W/2,H/2);
  return}
 if(kind==='waveform'){
  graticuleY(x,px,py,pw,ph);
  x.drawImage(densityCanvas(agg.wave,agg.cols,agg.rows,
   agg.maxWave,function(){return [90,230,130]}),
   px,py,pw,ph)}
 else if(kind==='parade'){
  graticuleY(x,px,py,pw,ph);
  var cols=[[235,70,70],[70,225,100],[85,125,250]];
  for(var ch=0;ch<3;ch++){
   var sw=pw/3;
   x.drawImage(densityCanvas(agg.parade[ch],agg.cols,
    agg.rows,agg.maxParade,
    (function(c){return function(){return c}})(cols[ch])),
    px+ch*sw+2,py,sw-4,ph);
   x.fillStyle='rgba(230,238,250,.85)';
   x.font='bold 11px sans-serif';x.textAlign='center';
   x.fillText('RGB'[ch],px+ch*sw+sw/2,py+ph+13)}}
 else if(kind==='histogram')drawHistogram(x,agg,px,py,pw,ph);
 else if(kind==='vectorscope'){
  var side=Math.min(pw,ph),cx=px+pw/2,cy=py+ph/2,r=side/2;
  x.strokeStyle='rgba(150,170,200,.35)';
  [0.25,0.5,0.75,1].forEach(function(f){
   x.beginPath();x.arc(cx,cy,r*f,0,7);x.stroke()});
  x.beginPath();x.moveTo(cx-r,cy);x.lineTo(cx+r,cy);
  x.moveTo(cx,cy-r);x.lineTo(cx,cy+r);x.stroke();
  /* خط لون الجلد التقريبي */
  x.strokeStyle='rgba(255,190,130,.55)';
  x.beginPath();x.moveTo(cx,cy);
  x.lineTo(cx+r*0.62,cy-r*0.78);x.stroke();
  x.drawImage(gridCanvas(agg.vector,agg.vsize,agg.maxVector,
   function(cb,cr){
    var cl=function(v){
     return Math.round(L.clamp(v,0,1)*255)};
    return [cl(0.5+1.5748*cr),
     cl(0.5-0.1873*cb-0.4681*cr),cl(0.5+1.8556*cb)]}),
   cx-r,cy-r,side,side);
  x.font='bold 10px sans-serif';x.textAlign='center';
  L.targets().forEach(function(t){
   var tx=cx+t.cb*2*r,ty=cy-t.cr*2*r;
   x.strokeStyle='rgba(255,212,121,.9)';
   x.strokeRect(tx-5,ty-5,10,10);
   x.fillStyle='rgba(255,212,121,.95)';
   x.fillText(t.name,tx,ty-8)})}
 else{ /* CIE */
  x.strokeStyle='rgba(150,170,200,.35)';
  x.strokeRect(px,py,pw,ph);
  x.drawImage(gridCanvas(agg.cie,agg.vsize,agg.maxCie,
   function(){return [140,190,255]}),px,py,pw,ph);
  x.fillStyle='rgba(230,238,250,.85)';
  x.font='bold 11px sans-serif';
  x.textAlign='right';x.fillText('R',px+pw-3,py+ph-4);
  x.textAlign='left';x.fillText('G',px+3,py+13);
  x.fillText('B',px+3,py+ph-4)}
 x.fillStyle='rgba(230,238,250,.9)';
 x.font='bold 11px sans-serif';x.textAlign='left';
 x.fillText(L.LABELS[kind]||kind,px,py+11)}
function visible(){
 try{return !cv.getClientRects
  ||cv.getClientRects().length>0}catch(_){return true}}
function refresh(force){
 try{
  var now=(window.performance&&performance.now)
   ?performance.now():Date.now();
  if(!force&&!L.throttleDue(lastDraw,now,150))return;
  if(!force&&!visible())return;
  lastDraw=now;
  if(!vid||vid.readyState<2||!vid.videoWidth){
   drawKind(cv,state.kind,null);
   if(insp)drawKind(insp,'histogram',null);
   status.textContent=L.LABELS[state.kind]
    +' • لا فريم جاهز بعد';
   stats.textContent=L.fmtStats(null);return}
  var size=L.sampleSize(vid.videoWidth,vid.videoHeight,192);
  var t=document.createElement('canvas');
  t.width=size.w;t.height=size.h;
  var tx=t.getContext('2d');
  tx.drawImage(vid,0,0,size.w,size.h);
  var data=tx.getImageData(0,0,size.w,size.h).data;
  lastAgg=L.aggregate(data,size.w,size.h,128,64,64);
  lastSample=size;draws++;
  drawKind(cv,state.kind,lastAgg);
  if(insp)drawKind(insp,'histogram',lastAgg);
  status.textContent=L.LABELS[state.kind]+' • '
   +L.fmtTime(vid.currentTime)+' • sample '
   +size.w+'×'+size.h+' • '+(state.auto?'live':'manual');
  stats.textContent=L.fmtStats(lastAgg);
 }catch(_){/* القياس لا يحجب التشغيل أبدًا */}}
/* تحديث حي مقيد المعدل مع الزمن/التشغيل/التنقل */
vid.addEventListener('timeupdate',function(){
 if(state.auto)refresh(false)});
['seeked','play','pause','loadeddata'].forEach(function(ev){
 vid.addEventListener(ev,function(){
  if(state.auto)refresh(true)})});
var inspBtn=el('rzScopesBtn');
if(inspBtn)inspBtn.addEventListener('click',function(){
 refresh(true)});
if(window.MutationObserver&&document.body){
 new MutationObserver(function(){
  if(state.auto)refresh(true)}).observe(document.body,
  {attributes:true,attributeFilter:['data-rz-layout-page']})}
cv.width=640;cv.height=320;
if(insp){insp.width=560;insp.height=240}
syncTabs();syncAuto();refresh(true);
window.__rzScopesState=function(){
 return {kind:state.kind,auto:state.auto,draws:draws,
  sample:lastSample,
  stats:lastAgg?{count:lastAgg.count,mean:lastAgg.mean,
   minY:lastAgg.minY,maxY:lastAgg.maxY,
   clipLow:lastAgg.clipLow,clipHigh:lastAgg.clipHigh,
   maxWave:lastAgg.maxWave,maxHist:lastAgg.maxHist}:null,
  status:status.textContent}};
})();
