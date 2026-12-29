
// ---- محاكاة DOM دنيا لتشغيل سكربت المزامنة الحقيقي في node ----
var assert=require('assert');
function el(id){return {id:id,style:{},textContent:'',dataset:{},
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(){},addEventListener:function(ev,fn){
  (this._h=this._h||{})[ev]=fn},
 getBoundingClientRect:function(){return this._rect
  ||{left:0,width:400,right:400}},
 querySelector:function(){return null},
 querySelectorAll:function(){return []}}}
var vid=el('vid');vid.src='data:video/mp4;base64,AAAA';
vid.currentTime=1;vid.duration=4;vid.paused=false;vid.ended=false;
vid.seeking=false;vid.playCalls=0;
vid.play=function(){vid.paused=false;vid.ended=false;
 vid.playCalls++;return Promise.resolve()};
vid.pause=function(){vid.paused=true};
var lane=el('lane');lane._rect={left:100,width:400,right:500};
var detailBox=el('tlDetail');detailBox._rect={left:0,width:400,right:400};
detailBox.scrollWidth=1200;detailBox.clientWidth=400;
detailBox.scrollLeft=0;
var dual=el('dualTl');dual._rect={left:0,width:600,right:600};
dual.querySelector=function(sel){
 if(sel==='#tlDetail')return detailBox;
 return sel.indexOf('tlDetail')>=0?lane:null};
var nowEls=[];
dual.querySelectorAll=function(sel){
 if(sel.indexOf('.now')>=0)return nowEls.filter(
  function(e){return e.classList.contains('now')});
 var m=sel.match(/data-clip-id="([^"]+)"/);
 if(m)return clipEls[m[1]]||[];
 return []};
function clipEl(id,kind){var e=el(id);e.classList.add(kind);
 e.dataset.clipId=id;return e}
var clipEls={'ك1':[clipEl('ك1','clip'),clipEl('ك1','ovClip')],
 'ك2':[clipEl('ك2','clip'),clipEl('ك2','ovClip')]};
nowEls=[].concat(clipEls['ك1'],clipEls['ك2']);
var ph=el('playhead'),tcEl=el('rzTimecode'),pb=el('rzPlay');
var meterFill=el('rzMeterFill'),meterDb=el('rzMeterDb');
var byId={vid:vid,dualTl:dual,playhead:ph,rzTimecode:tcEl,rzPlay:pb,
 rzMeterFill:meterFill,rzMeterDb:meterDb};
globalThis.__EMBEDDED_WAVE__={peaks:Array.from({length:40},
 function(_,i){return i===25?0.5:0.1})};
var docHandlers={},winHandlers={},rafCb=null;
globalThis.window=globalThis;
globalThis.document={getElementById:function(id){return byId[id]||null},
 addEventListener:function(ev,fn){docHandlers[ev]=fn}};
globalThis.addEventListener=function(ev,fn){winHandlers[ev]=fn};
globalThis.removeEventListener=function(ev){delete winHandlers[ev]};
globalThis.requestAnimationFrame=function(cb){rafCb=cb;return 1};
globalThis.TL={duration:4,fps:24,display_tracks:[
 {slot:'V3',clips:[{id:'ك1',start:0.2,end:1.9}]},
 {slot:'V1',clips:[{id:'ك2',start:2.1,end:3.8}]}]};

/* __TIMELINE_SYNC__ مزامنة التايملاين المزدوج <-> الفيديو */
(function(){
"use strict";
var Logic={
 clampTime:function(t,dur){t=+t||0;dur=Math.max(+dur||0,0);
  return Math.min(Math.max(t,0),dur)},
 /* RTL: بداية الزمن عند الحافة اليمنى للمسار ونهايته عند اليسرى */
 timeFromX:function(x,left,width,dur){
  if(!width||width<=0)return 0;
  return Logic.clampTime((1-(x-left)/width)*dur,dur)},
 fracFromTime:function(t,dur){
  if(!dur||dur<=0)return 0;
  return Math.min(Math.max(t/dur,0),1)},
 leftPxFromTime:function(t,dur,laneLeftRel,laneWidth){
  return laneLeftRel+laneWidth*(1-Logic.fracFromTime(t,dur))},
 clipsAt:function(clips,t){
  return (clips||[]).filter(function(c){
   return t>=c.start&&t<c.end}).map(function(c){return c.id})},
 tc:function(t,fps){t=Math.max(0,t||0);fps=fps||24;
  var f=Math.floor((t%1)*fps),s=Math.floor(t);
  var p=function(n){return String(n).padStart(2,'0')};
  return p(Math.floor(s/3600))+':'+p(Math.floor(s/60)%60)+':'
   +p(s%60)+':'+p(f)},
 /* J/K/L: تكرار L/J يضاعف حتى 8×، والاتجاه المعاكس يبدأ من 1× */
 shuttleNext:function(rate,key){
  if(key==='k')return 0;
  if(key==='l')return rate<=0?1:Math.min(rate*2,8);
  if(key==='j')return rate>=0?-1:Math.max(rate*2,-8);
  return rate},
 frameStep:function(t,dir,fps,shift){
  return t+dir*(shift?1:1/(fps||24))},
 loopWrap:function(t,inn,out){
  return (inn!==null&&inn!==undefined&&out!==null
   &&out!==undefined&&out>inn&&t>=out)?inn:null},
 /* دلتا تمرير لازمة لإرجاع المؤشر داخل العرض بهامش، 0 إن كان داخلًا */
 followDelta:function(phX,boxLeft,boxRight,margin){
  margin=margin||24;
  if(phX<boxLeft+margin)return phX-(boxLeft+margin);
  if(phX>boxRight-margin)return phX-(boxRight-margin);
  return 0},
 meterAt:function(peaks,t,dur,active){
  if(!active||!peaks||!peaks.length||!dur)
   return {v:0,db:'-inf dB'};
  var i=Math.min(peaks.length-1,
   Math.max(0,Math.floor(t/dur*peaks.length)));
  var v=Math.min(1,peaks[i]||0);
  return {v:v,db:v>0.001?(20*Math.log10(v)).toFixed(1)+' dB'
   :'-inf dB'}},
 /* سحب حقيقي يستأنف الحالة السابقة؛ نقر صريح بلا حركة يشغّل */
 resumeAfterScrub:function(wasPlaying,moved){
  return moved?!!wasPlaying:true}
};
globalThis.TimelineSyncLogic=Logic;
if(typeof document==='undefined')return;
var vid=document.getElementById('vid');
var dual=document.getElementById('dualTl');
if(!vid||!dual)return;
vid.preload='auto';vid.setAttribute('playsinline','');
function dur(){var d=(typeof TL!=='undefined'&&TL&&TL.duration)
  ||vid.duration||0;return Math.max(d,0.1)}
function fps(){return (typeof TL!=='undefined'&&TL&&TL.fps)||24}
function cur(){return vid.src?(vid.currentTime||0)
  :(window.__playT||0)}
var scrubbing=false,pending=null,lastSeekT=-9,lastSeekMs=0;
var suppressClickUntil=0,nowKey=null,lastRenderT=-9;
var loopIn=null,loopOut=null,shuttleRate=0,lastLoopMs=0;
var followOn=true;
var meterPeaks=(window.__EMBEDDED_WAVE__||{}).peaks||[];
if(!meterPeaks.length&&typeof fetch==='function'
   &&window.location&&/^https?:$/.test(window.location.protocol))
 fetch('/api/waveform').then(function(r){return r.json()})
  .then(function(w){meterPeaks=w.peaks||[]}).catch(function(){});
window.__syncState=function(){return {loopIn:loopIn,loopOut:loopOut,
 shuttleRate:shuttleRate,followOn:followOn,scrubbing:scrubbing}};
var loopEl=null;
if(typeof document.createElement==='function'&&dual.appendChild){
 loopEl=document.createElement('div');
 loopEl.className='syncLoopRegion';dual.appendChild(loopEl)}
var rateEl=null,followBtn=null;
(function(){var tc=document.getElementById('rzTimecode');
 if(!tc||!tc.parentNode||typeof document.createElement!=='function')
  return;
 rateEl=document.createElement('span');rateEl.id='rzRate';
 tc.parentNode.appendChild(rateEl);
 followBtn=document.createElement('button');followBtn.id='rzFollow';
 followBtn.type='button';followBtn.textContent='متابعة';
 followBtn.title='متابعة المؤشر بالتمرير التلقائي (F)';
 followBtn.setAttribute('aria-pressed','true');
 tc.parentNode.appendChild(followBtn)})();
function setFollow(on){followOn=!!on;
 if(followBtn)followBtn.setAttribute('aria-pressed',
  followOn?'true':'false')}
if(dual.addEventListener)
 dual.addEventListener('wheel',function(){
  if(followOn)setFollow(false)},{passive:true});
function highlight(t){
 var clips=[];
 if(typeof TL!=='undefined'&&TL&&TL.display_tracks)
  TL.display_tracks.forEach(function(tr){
   (tr.clips||[]).forEach(function(c){clips.push(c)})});
 var ids=Logic.clipsAt(clips,t),key=ids.join('|');
 if(key===nowKey)return;nowKey=key;
 dual.querySelectorAll('.clip.now,.ovClip.now').forEach(
  function(el){el.classList.remove('now')});
 ids.forEach(function(id){
  var sel='[data-clip-id="'+String(id).replace(/["\\]/g,'\\$&')+'"]';
  dual.querySelectorAll(sel).forEach(function(el){
   if(el.classList.contains('clip')
      ||el.classList.contains('ovClip'))el.classList.add('now')})})}
function render(t){
 if(typeof t!=='number'||isNaN(t))t=cur();
 lastRenderT=t;
 var lane=dual.querySelector('#tlDetail .lane')
  ||dual.querySelector('.ovLane');
 var ph=document.getElementById('playhead');
 if(lane&&ph){var r=lane.getBoundingClientRect();
  var tr=(ph.offsetParent||dual).getBoundingClientRect();
  ph.style.left=Logic.leftPxFromTime(t,dur(),
   r.left-tr.left,r.width)+'px'}
 var el=document.getElementById('rzTimecode');
 if(el)el.textContent=Logic.tc(t,fps());
 var pb=document.getElementById('rzPlay');
 if(pb)pb.textContent=((!vid.paused||shuttleRate!==0)
  &&!vid.ended)?'⏸':'▶';
 var re=rateEl||document.getElementById('rzRate');
 if(re)re.textContent=shuttleRate?(shuttleRate+'×'):'';
 /* audio meter من نفس t: يتحرك مع التشغيل والscrub والshuttle */
 var fill=document.getElementById('rzMeterFill');
 var db=document.getElementById('rzMeterDb');
 if(fill||db){var m=Logic.meterAt(meterPeaks,t,dur(),
   scrubbing||shuttleRate!==0||!vid.paused);
  if(fill){if(window.innerWidth&&window.innerWidth<=900)
     fill.style.width=(m.v*100)+'%';
    else fill.style.height=(m.v*100)+'%'}
  if(db)db.textContent=m.db}
 if(loopEl&&lane){var lr=lane.getBoundingClientRect();
  var dr=(loopEl.offsetParent||dual).getBoundingClientRect();
  if(loopIn!==null&&loopOut!==null&&loopOut>loopIn){
   loopEl.style.display='block';
   loopEl.style.left=Logic.leftPxFromTime(loopOut,dur(),
    lr.left-dr.left,lr.width)+'px';
   loopEl.style.width=((loopOut-loopIn)/dur()*lr.width)+'px'}
  else loopEl.style.display='none'}
 /* متابعة التمرير: أي حاوية Overview/تفصيلي/dual قابلة للتمرير
    أفقيًا والمؤشر خارج عرضها تُمرَّر حتى يعود بهامش؛ وإن لم توجد
    حاوية تمرير وخرج المؤشر عن عرض النافذة أفقيًا تُمرَّر النافذة */
 if(followOn&&!scrubbing&&lane&&ph){
  var _lr=lane.getBoundingClientRect();
  var phX=_lr.left+_lr.width
   *(1-Logic.fracFromTime(t,dur()));
  var scrolled=false;
  ['#tlOverview','#tlDetail'].forEach(function(sel){
   var box=dual.querySelector(sel);
   if(box&&box!==lane&&box.scrollWidth>box.clientWidth+1){
    var br=box.getBoundingClientRect();
    var d=Logic.followDelta(phX,br.left,br.right,24);
    if(d){box.scrollLeft+=d;scrolled=true}}});
  if(!scrolled&&dual.scrollWidth>dual.clientWidth+1){
   var dbr=dual.getBoundingClientRect();
   var dd=Logic.followDelta(phX,dbr.left,dbr.right,24);
   if(dd){dual.scrollLeft+=dd;scrolled=true}}
  if(!scrolled&&window.innerWidth
     &&typeof window.scrollBy==='function'
     &&(!vid.paused||shuttleRate!==0)){
   var wd=Logic.followDelta(phX,0,window.innerWidth,24);
   if(wd)window.scrollBy(wd,0)}}
 highlight(t)}
function applySeek(t,fast){
 t=Logic.clampTime(t,Math.max(dur()-0.001,0));
 window.__playT=t;
 if(!vid.src){render(t);return}
 var now=performance.now();
 /* تخفيف ذكي: لا نكدّس seeks فوق seek جارٍ؛ نحتفظ بأحدث موضع
    فقط ونطبّقه عند seeked، مع مهرب زمني إن علق seeked */
 if((vid.seeking&&now-lastSeekMs<250)
    ||(fast&&now-lastSeekMs<40&&Math.abs(t-lastSeekT)<0.05)){
  pending=t;render(t);return}
 lastSeekT=t;lastSeekMs=now;pending=null;
 try{if(fast&&vid.fastSeek)vid.fastSeek(t);
  else vid.currentTime=t}
 catch(_){try{vid.currentTime=t}catch(__){}}
 render(t)}
function play(){if(!vid.src)return;
 var p=vid.play();if(p&&p.catch)p.catch(function(){})}
function seekAndPlay(t){applySeek(t,false);play()}
function setShuttle(rate){
 shuttleRate=rate;
 if(!vid.src){render(cur());return}
 if(rate===0){vid.pause();try{vid.playbackRate=1}catch(_){}}
 else if(rate>0){try{vid.playbackRate=rate}catch(_){}play()}
 else{vid.pause();try{vid.playbackRate=1}catch(_){}
  lastLoopMs=performance.now()}
 render(cur())}
function cancelShuttle(){if(shuttleRate!==0){shuttleRate=0;
 try{vid.playbackRate=1}catch(_){}}}
window.seek=function(t){seekAndPlay(t)};
window.syncPlayhead=function(){nowKey=null;render(cur())};
vid.addEventListener('seeked',function(){
 if(pending!==null){var p=pending;pending=null;
  applySeek(p,scrubbing)}
 else{/* لا انحراف: المؤشر والتايم كود والميتر تُعاد من موضع
   الهبوط الفعلي لا من الهدف المطلوب */
  lastSeekT=vid.currentTime||0;render(cur())}});
['play','pause','loadedmetadata','durationchange'].forEach(
 function(ev){vid.addEventListener(ev,function(){render(cur())})});
vid.addEventListener('ended',function(){
 if(loopIn!==null&&loopOut!==null&&loopOut>loopIn){
  applySeek(loopIn,false);play();return}
 shuttleRate=0;try{vid.playbackRate=1}catch(_){}
 /* النهاية: المؤشر يقف عند آخر التايملاين بلا قفز للبداية */
 window.__playT=dur();render(dur())});
/* حلقة rAF: حركة سلسة كل فريم أثناء التشغيل/السحب،
   وخاملة عند الإيقاف بلا تغيّر حتى لا تستهلك بلا داعٍ */
function loop(now){
 if(typeof now!=='number')now=performance.now();
 if(shuttleRate<0&&!scrubbing&&vid.src){
  /* عكسي بخطوات seek من الزمن الفعلي كل فريم (لا تراكم تقديري
     ينحرف)؛ السلاسة رهن فك ترميز المتصفح */
  var dt=Math.min(Math.max((now-lastLoopMs)/1000,0),0.1);
  lastLoopMs=now;
  var rt=cur()+shuttleRate*dt;
  if(loopIn!==null&&loopOut!==null&&loopOut>loopIn
     &&rt<=loopIn)rt=loopOut;
  else if(rt<=0){rt=0;shuttleRate=0}
  applySeek(rt,true)}
 else if(!scrubbing&&!vid.paused&&vid.src){
  var wrap=Logic.loopWrap(cur(),loopIn,loopOut);
  if(wrap!==null)applySeek(wrap,false)}
 var t=(scrubbing&&pending!==null)?pending:cur();
 if(scrubbing||shuttleRate!==0||!vid.paused
    ||Math.abs(t-lastRenderT)>0.0005)
  render(t);
 requestAnimationFrame(loop)}
requestAnimationFrame(loop);
if(window.MutationObserver)
 new MutationObserver(function(){nowKey=null;render(cur())})
  .observe(dual,{childList:true,subtree:true});
window.addEventListener('resize',function(){render(cur())});
/* ---- scrubbing: نقر/سحب على مسطرة أو مسار أو كليب Overview ---- */
function laneOf(e){var t=e.target;
 if(!t||!t.closest)return null;
 if(t.closest('.handle'))return null; /* مقابض القص للتحرير */
 return t.closest('.ovLane')||t.closest('#ruler')
  ||t.closest('.lane')}
dual.addEventListener('pointerdown',function(e){
 if(e.button!==undefined&&e.button!==0)return;
 var lane=laneOf(e);if(!lane)return;
 var r=lane.getBoundingClientRect();
 var t=Logic.timeFromX(e.clientX,r.left,r.width,dur());
 var detailClip=e.target.closest
  ?e.target.closest('#tlDetail .clip'):null;
 if(detailClip){
  /* كليب تفصيلي: انتقال فوري لموضع النقر بالضبط، وسحب
     التحرير القائم يكمل كما هو (نقر بلا حركة يشغّل من هنا
     عبر seek(__playT) في attachDragX) */
  applySeek(t,false);return}
 e.preventDefault();
 scrubbing=true;dual.classList.add('scrubbing');
 try{dual.setPointerCapture(e.pointerId)}catch(_){}
 var wasPlaying=!!(vid.src&&((!vid.paused&&!vid.ended)
  ||shuttleRate>0));
 var downX=e.clientX;
 cancelShuttle();
 if(vid.src&&!vid.paused)vid.pause(); /* فريمات دقيقة أثناء السحب */
 applySeek(t,true);
 var move=function(ev){if(!scrubbing)return;
  var rr=lane.getBoundingClientRect();
  applySeek(Logic.timeFromX(ev.clientX,rr.left,rr.width,dur()),true)};
 var up=function(ev){
  scrubbing=false;dual.classList.remove('scrubbing');
  window.removeEventListener('pointermove',move);
  window.removeEventListener('pointerup',up);
  window.removeEventListener('pointercancel',up);
  suppressClickUntil=Date.now()+350;
  var rr=lane.getBoundingClientRect();
  var tt=Logic.timeFromX(ev.clientX,rr.left,rr.width,dur());
  var moved=Math.abs(ev.clientX-downX)>3
   ||ev.type==='pointercancel';
  /* سحب: استئناف الحالة السابقة فقط؛ نقر صريح: تشغيل من الموضع */
  if(Logic.resumeAfterScrub(wasPlaying,moved))seekAndPlay(tt);
  else{applySeek(tt,false);if(vid.src)vid.pause();render(tt)}};
 window.addEventListener('pointermove',move);
 window.addEventListener('pointerup',up);
 window.addEventListener('pointercancel',up);
},true);
dual.addEventListener('click',function(e){
 if(Date.now()<suppressClickUntil){
  e.stopPropagation();e.preventDefault()}},true);
/* ---- أزرار النقل: متزامنة ومُلجمة داخل مدة التايملاين ---- */
function togglePlay(){
 if(!vid.src)return;
 if(shuttleRate!==0)setShuttle(0);
 else if(vid.ended){applySeek(0,false);play()}
 else if(vid.paused){try{vid.playbackRate=1}catch(_){}play()}
 else vid.pause();
 render(cur())}
function step(dt){var wasPlaying=vid.src
  &&((!vid.paused&&!vid.ended)||shuttleRate>0);
 cancelShuttle();
 applySeek(cur()+dt,false);if(wasPlaying)play();render(cur())}
function frameStep(dir,shift){
 /* خطوة فريم (Shift=ثانية) توقف التشغيل كالمحررات الاحترافية */
 cancelShuttle();if(vid.src)vid.pause();
 applySeek(Logic.frameStep(cur(),dir,fps(),shift),false);
 render(cur())}
document.addEventListener('click',function(e){
 var b=e.target&&e.target.closest?e.target.closest('button'):null;
 if(!b)return;
 var id=b.id;
 if(['rzPlay','rzStart','rzBack','rzFwd','rzEnd','rzFollow']
    .indexOf(id)<0)
  return;
 e.stopPropagation();e.preventDefault();
 if(id==='rzFollow'){setFollow(!followOn);render(cur())}
 else if(id==='rzPlay')togglePlay();
 else if(id==='rzStart')step(-cur());
 else if(id==='rzEnd')step(dur()-0.05-cur());
 else if(id==='rzBack')step(-5);
 else if(id==='rzFwd')step(5);
},true);
/* ---- مفاتيح: مسافة تشغيل/إيقاف، الأسهم باتجاه التايملاين RTL
   (يسار = لاحقًا زمنيًا، يمين = سابقًا) خطوة فريم وShift=ثانية،
   Home/End، J/K/L shuttle، I/O حلقة وAlt+I/O مسحها، F متابعة ---- */
document.addEventListener('keydown',function(e){
 var tg=e.target||{};
 if(/INPUT|TEXTAREA|SELECT/.test(tg.tagName||'')
    ||tg.isContentEditable||tg.id==='capoverlay')return;
 if(e.ctrlKey||e.metaKey)return;
 /* e.code أولًا حتى تعمل J/K/L/I/O/F على لوحة مفاتيح عربية */
 var k=({KeyJ:'j',KeyK:'k',KeyL:'l',KeyI:'i',KeyO:'o',
  KeyF:'f'})[e.code]||(e.key||'').toLowerCase();
 if(e.key===' '||e.code==='Space'){
  e.preventDefault();togglePlay()}
 else if(e.key==='ArrowLeft'){
  e.preventDefault();frameStep(1,e.shiftKey)}
 else if(e.key==='ArrowRight'){
  e.preventDefault();frameStep(-1,e.shiftKey)}
 else if(e.key==='Home'){e.preventDefault();step(-cur())}
 else if(e.key==='End'){
  e.preventDefault();step(dur()-0.05-cur())}
 else if(k==='j'||k==='k'||k==='l'){
  e.preventDefault();
  if(!e.repeat)setShuttle(Logic.shuttleNext(shuttleRate,k))}
 else if(k==='i'||k==='o'){
  e.preventDefault();if(e.repeat)return;
  if(e.altKey){if(k==='i')loopIn=null;else loopOut=null}
  else if(k==='i'){loopIn=cur();
   if(loopOut!==null&&loopOut<=loopIn)loopOut=null}
  else{loopOut=cur();
   if(loopIn!==null&&loopIn>=loopOut)loopIn=null}
  render(cur())}
 else if(k==='f'&&!e.altKey){
  e.preventDefault();if(!e.repeat){setFollow(!followOn);
   render(cur())}}
},true);
render(cur());
})();

var L=globalThis.TimelineSyncLogic;
assert(L,'TimelineSyncLogic missing');
// تحويل زمن/موضع RTL: يمين المسار=0، يساره=المدة، والعكس تمامًا
assert.strictEqual(L.timeFromX(500,100,400,4),0);
assert.strictEqual(L.timeFromX(100,100,400,4),4);
assert.strictEqual(L.timeFromX(300,100,400,4),2);
assert.strictEqual(L.timeFromX(9999,100,400,4),0);   // إلجام
assert.strictEqual(L.timeFromX(-9999,100,400,4),4);  // إلجام
[0,0.5,1.234,2,3.999,4].forEach(function(t){
 var px=L.leftPxFromTime(t,4,100,400);
 assert(Math.abs(L.timeFromX(px,100,400,4)-t)<1e-9,
  'roundtrip '+t)});
assert.deepStrictEqual(L.clipsAt(
 [{id:'a',start:0,end:2},{id:'b',start:2,end:4}],2),['b']);
assert.strictEqual(L.tc(65.5,24),'00:01:05:12');
assert.strictEqual(L.shuttleNext(0,'l'),1);
assert.strictEqual(L.shuttleNext(1,'l'),2);
assert.strictEqual(L.shuttleNext(4,'l'),8);
assert.strictEqual(L.shuttleNext(8,'l'),8);
assert.strictEqual(L.shuttleNext(2,'j'),-1);
assert.strictEqual(L.shuttleNext(-1,'j'),-2);
assert.strictEqual(L.shuttleNext(-8,'l'),1);
assert.strictEqual(L.shuttleNext(4,'k'),0);
assert(Math.abs(L.frameStep(2,1,24,false)-(2+1/24))<1e-9);
assert.strictEqual(L.frameStep(2,-1,24,true),1);
assert.strictEqual(L.loopWrap(3,1,3),1);
assert.strictEqual(L.loopWrap(2.9,1,3),null);
assert.strictEqual(L.loopWrap(3,null,3),null);
assert.strictEqual(L.followDelta(490,0,400,24),114);
assert.strictEqual(L.followDelta(200,0,400,24),0);
assert.strictEqual(L.followDelta(10,0,400,24),-14);
assert.strictEqual(L.resumeAfterScrub(false,true),false);
assert.strictEqual(L.resumeAfterScrub(true,true),true);
assert.strictEqual(L.resumeAfterScrub(false,false),true);
var mm=L.meterAt([0,0.5],1.5,2,true);
assert.strictEqual(mm.v,0.5);assert.strictEqual(mm.db,'-6.0 dB');
assert.strictEqual(L.meterAt([0.5],0,2,false).v,0);
console.log('LOGIC_OK');
// اتجاه فيديو->تايملاين: rAF عند t=1 من 4 => ربع الطريق من اليمين
rafCb();
assert.strictEqual(ph.style.left,'400px',ph.style.left);
assert.strictEqual(tcEl.textContent,'00:00:01:00');
assert.strictEqual(pb.textContent,'⏸');
assert(clipEls['ك1'][0].classList.contains('now')
 &&clipEls['ك1'][1].classList.contains('now'),'ك1 now detail+overview');
assert(!clipEls['ك2'][0].classList.contains('now'));
vid.currentTime=2.5;rafCb();
assert.strictEqual(ph.style.left,'250px',ph.style.left);
assert(clipEls['ك2'][0].classList.contains('now')
 &&!clipEls['ك1'][0].classList.contains('now'),'now انتقل لك2');
assert.strictEqual(meterFill.style.height,'50%',
 'meter height '+meterFill.style.height);
assert.strictEqual(meterDb.textContent,'-6.0 dB',meterDb.textContent);
assert.strictEqual(tcEl.textContent,'00:00:02:12');
console.log('VIDEO_TO_TIMELINE_OK');
// اتجاه تايملاين->فيديو: scrub على Overview من t=3 إلى t=2 ثم إفلات=تشغيل
var ovLane=el('ov');ovLane._rect={left:100,width:400,right:500};
function scrubEvent(x){return {button:0,clientX:x,pointerId:1,
 preventDefault:function(){},
 target:{closest:function(sel){
   if(sel==='.handle')return null;
   if(sel==='.ovLane')return ovLane;
   return null}}}}
dual._h.pointerdown(scrubEvent(200));       // x=200 => t=3
assert(Math.abs(vid.currentTime-3)<0.01,'down seek '+vid.currentTime);
assert(vid.paused,'إيقاف مؤقت أثناء السحب لفريمات دقيقة');
winHandlers.pointermove({clientX:300});     // t=2 أثناء السحب
assert(Math.abs(vid.currentTime-2)<0.01,'move seek '+vid.currentTime);
var playsBefore=vid.playCalls;
winHandlers.pointerup({clientX:300});
assert(Math.abs(vid.currentTime-2)<0.01);
assert(!vid.paused&&vid.playCalls>playsBefore,'تشغيل بعد الإفلات');
console.log('SCRUB_TO_VIDEO_OK');
// سحب أثناء الإيقاف لا يشغّل قسرًا؛ نقر صريح بلا حركة يشغّل
vid.pause();vid.currentTime=2;
dual._h.pointerdown(scrubEvent(300));
winHandlers.pointermove({clientX:200});
winHandlers.pointerup({clientX:200});
assert(Math.abs(vid.currentTime-3)<0.01);
assert(vid.paused,'سحب من إيقاف يبقى متوقفًا');
dual._h.pointerdown(scrubEvent(300));
winHandlers.pointerup({clientX:300});
assert(Math.abs(vid.currentTime-2)<0.01);
assert(!vid.paused,'نقر صريح يشغّل من الموضع');
console.log('SCRUB_RESUME_OK');
// مفاتيح: مسافة، أسهم فريم (RTL يسار=لاحقًا) وShift=ثانية، Home/End
function key(k,shift,alt,code){docHandlers.keydown({key:k,
 code:code||k,shiftKey:!!shift,altKey:!!alt,
 target:{tagName:'BODY'},preventDefault:function(){}})}
key(' ');assert(vid.paused,'space pause');
key(' ');assert(!vid.paused,'space play');
key('ArrowLeft');
assert(Math.abs(vid.currentTime-(2+1/24))<0.001,
 'ArrowLeft فريم => '+vid.currentTime);
assert(vid.paused,'خطوة فريم توقف التشغيل');
key('ArrowRight');assert(Math.abs(vid.currentTime-2)<0.001);
key('ArrowLeft',true);
assert(Math.abs(vid.currentTime-3)<0.001,'Shift+يسار=ثانية');
key('ArrowRight',true);assert(Math.abs(vid.currentTime-2)<0.001);
key('Home');assert(Math.abs(vid.currentTime-0)<0.001,'Home');
key('End');assert(Math.abs(vid.currentTime-3.95)<0.001,'End');
vid.currentTime=2;
console.log('KEYS_OK');
// J/K/L shuttle (بـe.code كلوحة عربية): سرعات واتجاه عكسي وK إيقاف
key('ل',false,false,'KeyL');
assert.strictEqual(window.__syncState().shuttleRate,1);
assert(!vid.paused&&vid.playbackRate===1,'L تشغيل 1x');
key('ل',false,false,'KeyL');
assert.strictEqual(vid.playbackRate,2,'L ثانية 2x');
key('ل',false,false,'KeyL');assert.strictEqual(vid.playbackRate,4);
key('ن',false,false,'KeyK');
assert(vid.paused&&vid.playbackRate===1
 &&window.__syncState().shuttleRate===0,'K إيقاف وإعادة سرعة');
key('ت',false,false,'KeyJ');
assert.strictEqual(window.__syncState().shuttleRate,-1);
assert(vid.paused,'J عكسي بلا تشغيل أمامي');
var beforeRev=vid.currentTime;rafCb(100000);
assert(vid.currentTime<beforeRev
 &&vid.currentTime>=beforeRev-0.11,
 'J يرجع بالزمن '+beforeRev+'->'+vid.currentTime);
key('ت',false,false,'KeyJ');
assert.strictEqual(window.__syncState().shuttleRate,-2);
key('ل',false,false,'KeyL');
assert.strictEqual(window.__syncState().shuttleRate,1);
assert(!vid.paused,'L من عكسي يبدأ أمامي 1x');
key('ن',false,false,'KeyK');
console.log('SHUTTLE_OK');
// حلقة I/O: التفاف عند out ومسح Alt+O يوقفه
vid.currentTime=1;key('ه',false,false,'KeyI');
vid.currentTime=3;key('خ',false,false,'KeyO');
assert.strictEqual(window.__syncState().loopIn,1);
assert.strictEqual(window.__syncState().loopOut,3);
vid.currentTime=3.05;vid.paused=false;rafCb();
assert(Math.abs(vid.currentTime-1)<0.01,
 'loop wrap => '+vid.currentTime);
assert(!vid.paused,'الحلقة تكمل تشغيلًا');
key('خ',false,true,'KeyO');
assert.strictEqual(window.__syncState().loopOut,null,'Alt+O مسح');
vid.currentTime=3.5;rafCb();
assert(Math.abs(vid.currentTime-3.5)<0.01,'بلا حلقة لا التفاف');
key('ه',false,true,'KeyI');
assert.strictEqual(window.__syncState().loopIn,null,'Alt+I مسح');
console.log('LOOP_OK');
// متابعة تمرير: مؤشر خارج عرض التفصيلي يمرّره، F توقفها
detailBox.scrollLeft=0;vid.currentTime=0.1;vid.paused=false;rafCb();
assert(detailBox.scrollLeft>0,'follow scroll '+detailBox.scrollLeft);
var sl=detailBox.scrollLeft;
key('ب',false,false,'KeyF');
assert.strictEqual(window.__syncState().followOn,false);
detailBox.scrollLeft=0;rafCb();
assert.strictEqual(detailBox.scrollLeft,0,'F أوقفت المتابعة');
key('ب',false,false,'KeyF');
assert.strictEqual(window.__syncState().followOn,true);
console.log('FOLLOW_OK');
// لا انحراف: seek أثناء التشغيل يهبط بعيدًا عن الهدف فالمؤشر
// والتايم كود يتبعان موضع الهبوط الفعلي عند seeked
window.seek(2);assert(!vid.paused);
vid.currentTime=2.2;vid._h.seeked();
assert.strictEqual(ph.style.left,'280px',ph.style.left);
assert.strictEqual(tcEl.textContent,'00:00:02:04',tcEl.textContent);
console.log('NO_DRIFT_OK');
// أزرار النقل عبر تفويض النقر
function clickBtn(id){docHandlers.click({
 target:{closest:function(){return {id:id}}},
 stopPropagation:function(){},preventDefault:function(){}})}
clickBtn('rzStart');assert(Math.abs(vid.currentTime-0)<0.01);
clickBtn('rzFwd');assert(Math.abs(vid.currentTime-4)<0.01
 ||vid.currentTime>3.9,'fwd clamp');
clickBtn('rzBack');assert(vid.currentTime<0.01,'back clamp 0');
clickBtn('rzPlay');assert(vid.paused,'rzPlay pause');
clickBtn('rzFollow');
assert.strictEqual(window.__syncState().followOn,false,'زر متابعة');
clickBtn('rzFollow');
assert.strictEqual(window.__syncState().followOn,true);
console.log('TRANSPORT_OK');
// النهاية: ended يقف عند آخر التايملاين بلا قفز للبداية
vid.currentTime=4;vid.paused=true;vid.ended=true;
vid._h.ended();
assert.strictEqual(ph.style.left,'100px',ph.style.left);
assert.strictEqual(tcEl.textContent,'00:00:04:00');
assert.strictEqual(pb.textContent,'▶');
console.log('ENDED_OK');
