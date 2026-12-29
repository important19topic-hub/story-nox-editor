
/* __DUAL_VIEWER_PRO__ عارضا مصدر/برنامج وعدادات L/R */
(function(){
"use strict";
var DualViewerLogic={
 DUAL_PAGES:{edit:1,cut:1},
 modeFor:function(page,forced){
  if(forced==='dual'||forced==='single')return forced;
  return DualViewerLogic.DUAL_PAGES[page]?'dual':'single'},
 frameStep:function(t,dir,fps,dur){
  fps=(fps>0)?fps:24;var n=(+t||0)+dir/fps;
  if(n<0)n=0;if(dur>0&&n>dur)n=dur;
  return Math.round(n*1000)/1000},
 fmtTc:function(t,fps){
  fps=(fps>0)?fps:24;t=Math.max(+t||0,0);
  var q=Math.floor(t),f=Math.floor((t-q)*fps);
  function p(n){return (n<10?'0':'')+n}
  return p(Math.floor(q/3600))+':'+p(Math.floor(q/60)%60)+':'
   +p(q%60)+':'+p(f)},
 rangeOf:function(inT,outT,cur,dur){
  var a=(inT===null||inT===undefined)?(+cur||0):+inT;
  var b=(outT===null||outT===undefined)
   ?((dur>0)?+dur:null):+outT;
  if(b!==null&&b<=a)return null;
  return {in:a,out:b,
   duration:(b===null)?null:Math.round((b-a)*1000)/1000}},
 insertBody:function(src,trackId,playhead,range,mode){
  if(!src)return null;
  var b={op:'add_clip',source:src,track_id:trackId||null,
   start:Math.round(Math.max(+playhead||0,0)*1000)/1000,
   mode:(mode==='overwrite')?'overwrite':'insert'};
  if(range){b.source_in=Math.round(range.in*1000)/1000;
   if(range.duration!==null&&range.duration!==undefined)
    b.duration=Math.round(range.duration*1000)/1000}
  return b},
 dbOf:function(v){
  v=Math.min(Math.max(+v||0,0),1);
  return v>0.001?Math.round(20*Math.log10(v)*10)/10:-60},
 fracOfDb:function(db){
  var f=((+db)+48)/48;
  return Math.min(Math.max(isFinite(f)?f:0,0),1)},
 stereoAt:function(peaks,t,dur,active){
  if(!active||!peaks||!peaks.length||!(dur>0))
   return {l:0,r:0};
  var i=Math.min(peaks.length-1,
   Math.max(0,Math.floor((+t||0)/dur*peaks.length)));
  var base=i-(i%2);
  function c(v){return Math.min(Math.max(+v||0,0),1)}
  var l=c(peaks[base]);
  var r=(base+1<peaks.length)?c(peaks[base+1]):l;
  return {l:l,r:r}},
 decay:function(prev,target,dtMs){
  prev=+prev||0;target=+target||0;
  if(target>=prev)return target;
  return Math.max(target,prev-(+dtMs||0)/1000*1.4)}
};
window.__rzDualViewer=DualViewerLogic;
function el(id){return document.getElementById(id)}
var vid=el('vid'),srcVid=el('rzSrcVid'),
 srcMon=el('rzSourceMonitor'),progMon=el('rzProgramMonitor');
if(!vid||!srcVid||!srcMon||!progMon)return;
var monitors=srcMon.parentNode;
if(!monitors)return;
/* إصلاح معرّف مكرر: شريط أزرار Source/Program يصير rzMonitorBar
   وشبكة العارضين وحدها rzMonitors */
var bar=null;
document.querySelectorAll('#rzMonitors').forEach(function(n){
 if(n!==monitors&&!bar)bar=n});
if(bar){bar.id='rzMonitorBar';bar.classList.add('rzMonitorBar')}
/* تبويبا الهاتف فوق العارضين */
var tabs=document.createElement('div');tabs.id='rzViewerTabs';
tabs.setAttribute('role','tablist');
tabs.setAttribute('aria-label','تبديل عارض المصدر والبرنامج');
tabs.innerHTML='<button type="button" id="rzTabSource" role="tab"'
 +' aria-selected="false">Source — المصدر</button>'
 +'<button type="button" id="rzTabProgram" role="tab"'
 +' aria-selected="true">Program — البرنامج</button>';
monitors.parentNode.insertBefore(tabs,monitors);
var phoneView='program',forced=null,lastPage=null;
function page(){
 var p=document.body.getAttribute('data-rz-layout-page');
 if(p)return p;
 var a=document.querySelector('.rzPage.active');
 return a?a.getAttribute('data-rz-page'):'edit'}
function applyMode(){
 var p=page();
 if(lastPage!==null&&p!==lastPage)forced=null;
 lastPage=p;
 var mode=DualViewerLogic.modeFor(p,forced);
 monitors.classList.remove('dual');
 monitors.classList.toggle('rz-dual-on',mode==='dual');
 monitors.classList.toggle('rz-dual-off',mode!=='dual');
 monitors.classList.toggle('show-source',phoneView==='source');
 monitors.classList.toggle('show-program',phoneView!=='source');
 var dualBtn=el('rzDualBtn');
 if(dualBtn){dualBtn.setAttribute('aria-pressed',
   mode==='dual'?'true':'false');
  dualBtn.title=(mode==='dual'
   ?'عارضان جنبًا لجنب — انقر لعارض برنامج واحد'
   :'عارض برنامج واحد — انقر لعارضي Source/Program')}
 var ts=el('rzTabSource'),tp=el('rzTabProgram');
 if(ts)ts.setAttribute('aria-selected',
  phoneView==='source'?'true':'false');
 if(tp)tp.setAttribute('aria-selected',
  phoneView==='source'?'false':'true');
 if(window.syncPlayhead)syncPlayhead();
 return mode}
function setPhoneView(v){
 phoneView=v;
 if(v==='source'
    &&DualViewerLogic.modeFor(page(),forced)!=='dual')
  forced='dual';
 applyMode()}
el('rzTabSource').addEventListener('click',function(){
 setPhoneView('source');setActive(srcMon)});
el('rzTabProgram').addEventListener('click',function(){
 setPhoneView('program');setActive(progMon)});
var dualBtn0=el('rzDualBtn');
if(dualBtn0)dualBtn0.addEventListener('click',function(e){
 e.preventDefault();e.stopPropagation();
 forced=(DualViewerLogic.modeFor(page(),forced)==='dual')
  ?'single':'dual';
 applyMode();
 if(typeof show==='function')show(forced==='dual'
  ?'عارضا Source/Program جنبًا لجنب':'عارض Program وحده')},true);
/* عارض نشط بإطار أحمر عند النقر داخله */
function setActive(mon){
 [srcMon,progMon].forEach(function(m){
  m.classList.toggle('rzActiveViewer',m===mon)})}
srcMon.addEventListener('pointerdown',function(){
 setActive(srcMon)});
progMon.addEventListener('pointerdown',function(){
 setActive(progMon)});
setActive(progMon);
function fps(){return (typeof TL!=='undefined'&&TL&&TL.fps)||24}
function say(m){if(typeof show==='function')show(m)}
function mkBtn(id,label,title){
 var b=document.createElement('button');b.type='button';
 b.id=id;b.textContent=label;b.title=title;return b}
function togglePlay(v,other){
 if(v.paused){if(other&&!other.paused)other.pause();
  var pr=v.play();if(pr&&pr.catch)pr.catch(function(){})}
 else v.pause()}
function stepFrame(v,dir){
 v.pause();
 if(v===vid&&!vid.src){
  window.__playT=DualViewerLogic.frameStep(
   window.__playT||0,dir,fps(),
   (typeof TL!=='undefined'&&TL)?TL.duration:0);
  if(window.syncPlayhead)syncPlayhead();return}
 v.currentTime=DualViewerLogic.frameStep(
  v.currentTime||0,dir,fps(),v.duration||0)}
/* شريط أدوات المصدر: إطار/تشغيل قبل In/Out القائمة،
   واستبدال/مسح/للبداية بعد زر الإدراج القائم */
var srcTools=srcMon.querySelector('.rzMonitorTools');
var srcIn=null,srcOut=null;
if(srcTools){
 var sPrev=mkBtn('rzSrcPrev','⏮|','إطار سابق في المصدر');
 var sPlay=mkBtn('rzSrcPlay','▶','تشغيل/إيقاف المصدر');
 sPlay.className='rzViewerPlay';
 var sNext=mkBtn('rzSrcNext','|⏭','إطار تالٍ في المصدر');
 var sGo=mkBtn('rzSrcGoIn','⏪ بداية','الذهاب لعلامة بداية المصدر');
 var sOver=mkBtn('rzSrcOverwrite','⧉ استبدال (.)',
  'استبدال ما تحت المؤشر بنطاق المصدر على مسار المحدد');
 var sClear=mkBtn('rzSrcClear','مسح In/Out',
  'مسح علامتي بداية ونهاية المصدر');
 srcTools.insertBefore(sNext,srcTools.firstChild);
 srcTools.insertBefore(sPlay,srcTools.firstChild);
 srcTools.insertBefore(sPrev,srcTools.firstChild);
 var insBtn=el('rzSrcInsert');
 if(insBtn){insBtn.textContent='⤓ إدراج (,)';
  insBtn.title='إدراج نطاق المصدر عند المؤشر مع إزاحة ما بعده';
  insBtn.after(sOver);sOver.after(sClear);sClear.after(sGo)}
 sPrev.addEventListener('click',function(){
  stepFrame(srcVid,-1)});
 sNext.addEventListener('click',function(){
  stepFrame(srcVid,1)});
 sPlay.addEventListener('click',function(){
  togglePlay(srcVid,vid)});
 sGo.addEventListener('click',function(){
  srcVid.pause();srcVid.currentTime=(srcIn===null?0:srcIn)});
 sClear.addEventListener('click',function(){
  srcIn=null;srcOut=null;rangeLabel();
  say('مُسحت علامتا In/Out للمصدر')});
 sOver.addEventListener('click',function(){
  doInsert('overwrite')});
 if(insBtn)insBtn.addEventListener('click',function(e){
  e.preventDefault();e.stopPropagation();doInsert('insert')},true)}
function rangeLabel(){
 var r=el('rzSrcRange');if(!r)return;
 r.textContent=(srcIn===null&&srcOut===null)
  ?'بلا علامات — من موضع المصدر'
  :('In '+(srcIn===null?'—':DualViewerLogic.fmtTc(srcIn,fps()))
   +' ← Out '+(srcOut===null?'—'
     :DualViewerLogic.fmtTc(srcOut,fps()))
   +((srcIn!==null&&srcOut!==null)
     ?' ('+(srcOut-srcIn).toFixed(2)+'ث)':''))}
var inBtn=el('rzSrcIn'),outBtn=el('rzSrcOut');
if(inBtn)inBtn.addEventListener('click',function(){
 srcIn=srcVid.currentTime||0;
 if(srcOut!==null&&srcOut<=srcIn)srcOut=null;rangeLabel()});
if(outBtn)outBtn.addEventListener('click',function(){
 var t=srcVid.currentTime||0;
 if(srcIn!==null&&t<=srcIn){srcOut=null;rangeLabel();return}
 srcOut=t;rangeLabel()});
rangeLabel();
srcVid.addEventListener('timeupdate',function(){
 if(srcOut!==null&&!srcVid.paused
    &&srcVid.currentTime>=srcOut){
  srcVid.pause();srcVid.currentTime=srcOut}});
/* مصدر الإدراج: مسار ملف الإضافة إن كُتب، وإلا مصدر الكليب
   المحدد؛ ومعاينة المصدر تبث ملف الكليب المحدد فعليًا */
function sourcePath(){
 var p=el('addClipPath');
 var typed=p?p.value.trim():'';
 if(typed)return typed;
 var c=(typeof SEL!=='undefined')?SEL:null;
 return (c&&c.source)?c.source:''}
function doInsert(mode){
 var src=sourcePath();
 if(!src){
  say('اختر كليبًا له مصدر من التايملاين أو اكتب مسار ملف '
   +'الكليب أولًا، ثم '+(mode==='overwrite'?'استبدل':'أدرج'));
  var p=el('addClipPath');if(p)p.focus();
  setPhoneView('program');return}
 var range=DualViewerLogic.rangeOf(
  srcIn,srcOut,srcVid.currentTime||0,srcVid.duration||0);
 if(!range){say('نهاية المصدر قبل بدايته — صحّح In/Out أولًا');
  return}
 var c=(typeof SEL!=='undefined')?SEL:null;
 var playhead=vid.src?(vid.currentTime||0)
  :((typeof window.__playT==='number')?window.__playT:0);
 var body=DualViewerLogic.insertBody(
  src,c?c.track_id:null,playhead,range,mode);
 if(typeof editOp!=='function'){
  say('الملف المصدّر بلا خادم — الإدراج يحتاج تشغيل البرنامج '
   +'محليًا');return}
 editOp(body,(mode==='overwrite'?'استُبدل عند المؤشر من '
  :'أُدرج عند المؤشر من ')
  +DualViewerLogic.fmtTc(range.in,fps())
  +(range.out!==null?' حتى '
    +DualViewerLogic.fmtTc(range.out,fps()):''));
 setPhoneView('program')}
document.addEventListener('keydown',function(e){
 if(e.ctrlKey||e.metaKey||e.altKey)return;
 if(/INPUT|TEXTAREA|SELECT/.test((e.target||{}).tagName||''))
  return;
 if(e.key===','){e.preventDefault();doInsert('insert')}
 else if(e.key==='.'){e.preventDefault();doInsert('overwrite')}});
/* شريط أدوات البرنامج + جسمه وعدادات L/R بجانبه */
var progBody=document.createElement('div');
progBody.className='rzProgBody';
var wrap=el('previewWrap');
progMon.appendChild(progBody);
if(wrap)progBody.appendChild(wrap);
var meter=document.createElement('div');meter.id='rzStereoMeter';
meter.title='عدادات L/R من قمم الموجة المقاسة القائمة: '
 +'شريحتا قمة متجاورتان زمنيًا عند موضع التشغيل';
meter.setAttribute('aria-label','عدادات صوت ستيريو L وR');
meter.innerHTML='<div class="rzStereoBars">'
 +'<div class="rzStereoScale" aria-hidden="true">'
 +'<span style="top:0%">0</span><span style="top:25%">-12</span>'
 +'<span style="top:50%">-24</span>'
 +'<span style="top:75%">-36</span>'
 +'<span style="top:100%">-48</span></div>'
 +'<div class="rzCh"><div class="rzChTrack">'
 +'<div class="rzChCover" id="rzMeterLCover"></div>'
 +'<div class="rzChPeak" id="rzMeterLPeak"></div></div>'
 +'<b>L</b></div>'
 +'<div class="rzCh"><div class="rzChTrack">'
 +'<div class="rzChCover" id="rzMeterRCover"></div>'
 +'<div class="rzChPeak" id="rzMeterRPeak"></div></div>'
 +'<b>R</b></div></div>'
 +'<div id="rzStereoDb">-inf dB</div>';
progBody.appendChild(meter);
var progTools=document.createElement('div');
progTools.className='rzMonitorTools';progTools.id='rzProgTools';
var pStart=mkBtn('rzProgStart','⏮','بداية التايملاين');
var pPrev=mkBtn('rzProgPrev','⏮|','إطار سابق في البرنامج');
var pPlay=mkBtn('rzProgPlay','▶','تشغيل/إيقاف البرنامج');
pPlay.className='rzViewerPlay';
var pNext=mkBtn('rzProgNext','|⏭','إطار تالٍ في البرنامج');
var pEnd=mkBtn('rzProgEnd','⏭','نهاية التايملاين');
[pStart,pPrev,pPlay,pNext,pEnd].forEach(function(b){
 progTools.appendChild(b)});
progMon.appendChild(progTools);
pStart.addEventListener('click',function(){
 vid.pause();vid.currentTime=0;window.__playT=0;
 if(window.syncPlayhead)syncPlayhead()});
pEnd.addEventListener('click',function(){
 vid.pause();
 var d=vid.duration||((typeof TL!=='undefined'&&TL)
  ?TL.duration:0);
 if(d){vid.currentTime=Math.max(d-1/fps(),0);
  window.__playT=Math.max(d-1/fps(),0)}
 if(window.syncPlayhead)syncPlayhead()});
pPrev.addEventListener('click',function(){stepFrame(vid,-1);
 if(window.syncPlayhead)syncPlayhead()});
pNext.addEventListener('click',function(){stepFrame(vid,1);
 if(window.syncPlayhead)syncPlayhead()});
pPlay.addEventListener('click',function(){
 togglePlay(vid,srcVid)});
/* اسم مصدر في رأس عارض المصدر */
var srcHead=srcMon.querySelector('.rzMonitorHead');
var srcName=document.createElement('span');
srcName.className='rzMonName';srcName.id='rzSrcName';
if(srcHead)srcHead.insertBefore(srcName,el('rzSrcTc'));
/* قمم الموجة القائمة: مضمّنة أو من /api/waveform مرة واحدة */
var peaks=[],waveDur=0;
if(window.__EMBEDDED_WAVE__){
 peaks=window.__EMBEDDED_WAVE__.peaks||[];
 waveDur=window.__EMBEDDED_WAVE__.duration||0}
else if(location.protocol!=='file:'&&typeof fetch==='function')
 fetch('/api/waveform').then(function(r){return r.json()})
  .then(function(w){peaks=w.peaks||[];
   waveDur=w.duration||0}).catch(function(){});
var lvl={l:0,r:0},peakHold={l:0,r:0},lastTick=Date.now();
var lastSrcKey='';
function syncSource(){
 var c=(typeof SEL!=='undefined')?SEL:null;
 var key='',url='';
 if(c&&c.source&&location.protocol!=='file:'){
  key='clip:'+c.id;url='/media/source?clip_id='
   +encodeURIComponent(c.id)}
 else{url=vid.currentSrc||vid.src||'';key='prog:'+url}
 if(url&&key!==lastSrcKey){
  lastSrcKey=key;srcVid.setAttribute('src',url);
  if(c&&key.indexOf('clip:')===0){
   var at=c.source_in||0;
   srcVid.addEventListener('loadedmetadata',function h(){
    srcVid.removeEventListener('loadedmetadata',h);
    try{srcVid.currentTime=at}catch(_){}})}}
 var nm=sourcePath();
 srcName.textContent=nm?('· '+nm.split(/[\\/]/).pop())
  :'· اختر كليبًا أو اكتب مسار ملف';
 srcName.title=nm||''}
function tick(){
 var now=Date.now(),dt=now-lastTick;lastTick=now;
 var stc=el('rzSrcTc'),ptc=el('rzProgTc');
 if(stc)stc.textContent=DualViewerLogic.fmtTc(
  srcVid.currentTime||0,fps());
 if(ptc)ptc.textContent=DualViewerLogic.fmtTc(
  vid.currentTime||0,fps());
 var sp=el('rzSrcPlay');
 if(sp)sp.textContent=srcVid.paused?'▶':'⏸';
 pPlay.textContent=vid.paused?'▶':'⏸';
 syncSource();
 var dur=waveDur||((typeof TL!=='undefined'&&TL)
  ?TL.duration:0)||vid.duration||0;
 var target=DualViewerLogic.stereoAt(
  peaks,vid.currentTime||0,dur,!vid.paused);
 lvl.l=DualViewerLogic.decay(lvl.l,target.l,dt);
 lvl.r=DualViewerLogic.decay(lvl.r,target.r,dt);
 peakHold.l=Math.max(lvl.l,
  DualViewerLogic.decay(peakHold.l,lvl.l,dt*0.35));
 peakHold.r=Math.max(lvl.r,
  DualViewerLogic.decay(peakHold.r,lvl.r,dt*0.35));
 [['L',lvl.l,peakHold.l],['R',lvl.r,peakHold.r]]
 .forEach(function(ch){
  var cover=el('rzMeter'+ch[0]+'Cover');
  var peak=el('rzMeter'+ch[0]+'Peak');
  var frac=DualViewerLogic.fracOfDb(
   DualViewerLogic.dbOf(ch[1]));
  if(cover)cover.style.height=((1-frac)*100)+'%';
  if(peak)peak.style.bottom=(DualViewerLogic.fracOfDb(
   DualViewerLogic.dbOf(ch[2]))*100)+'%'});
 var db=el('rzStereoDb');
 if(db){var m=Math.max(lvl.l,lvl.r);
  db.textContent=m>0.001
   ?DualViewerLogic.dbOf(m).toFixed(1)+' dB':'-inf dB'}}
setInterval(tick,100);
vid.addEventListener('timeupdate',tick);
vid.addEventListener('play',tick);
vid.addEventListener('pause',tick);
srcVid.addEventListener('play',tick);
srcVid.addEventListener('pause',tick);
/* أزرار Source/Program القائمة تبدّل تبويب الهاتف أيضًا */
var monSrc=el('rzMonSource'),monProg=el('rzMonProgram');
if(monSrc)monSrc.addEventListener('click',function(){
 setPhoneView('source');setActive(srcMon)});
if(monProg)monProg.addEventListener('click',function(){
 setPhoneView('program');setActive(progMon)});
/* تبديل الصفحة يعيد الافتراضي: Edit/Cut عارضان وغيرهما واحد */
if(window.MutationObserver){
 var obs=new MutationObserver(function(){applyMode()});
 obs.observe(document.body,{attributes:true,
  attributeFilter:['data-rz-layout-page']});
 document.querySelectorAll('.rzPage').forEach(function(s){
  obs.observe(s,{attributes:true,attributeFilter:['class']})})}
window.__rzDualViewerState=function(){
 return {mode:DualViewerLogic.modeFor(page(),forced),
  page:page(),phoneView:phoneView,
  sourceIn:srcIn,sourceOut:srcOut,
  level:{l:lvl.l,r:lvl.r}}};
applyMode();tick();
})();
