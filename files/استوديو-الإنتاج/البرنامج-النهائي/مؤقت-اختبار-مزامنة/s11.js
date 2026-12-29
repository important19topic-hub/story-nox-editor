
/* __DUAL_MONITOR_WORKSPACE__ شاشتا مصدر/برنامج ومساحات عمل */
(function(){
"use strict";
function el(id){return document.getElementById(id)}
var vid=el('vid'),wrap=el('previewWrap');
if(!vid||!wrap||!wrap.parentNode)return;
var monitors=document.createElement('div');monitors.id='rzMonitors';
monitors.setAttribute('aria-label','شاشتا المصدر والبرنامج');
wrap.parentNode.insertBefore(monitors,wrap);
var src=document.createElement('section');src.className='rzMonitor';
src.id='rzSourceMonitor';src.setAttribute('aria-label','شاشة المصدر');
src.innerHTML='<div class="rzMonitorHead">Source — المصدر'
 +'<span class="rzMonTc" id="rzSrcTc">00:00:00:00</span></div>'
 +'<video id="rzSrcVid" controls playsinline preload="metadata"></video>'
 +'<div class="rzMonitorTools">'
 +'<button type="button" id="rzSrcIn" title="علامة بداية المصدر (I عند التركيز هنا)">[ بداية</button>'
 +'<button type="button" id="rzSrcOut" title="علامة نهاية المصدر">نهاية ]</button>'
 +'<button type="button" id="rzSrcInsert" '
 +'title="الذهاب لبداية المحدد وتشغيل إضافة كليب القائمة">⤓ إدراج عند المؤشر</button>'
 +'<span id="rzSrcRange" style="font-size:11px"></span></div>';
monitors.appendChild(src);
var prog=document.createElement('section');prog.className='rzMonitor';
prog.id='rzProgramMonitor';prog.setAttribute('aria-label','شاشة البرنامج');
prog.innerHTML='<div class="rzMonitorHead">Program — البرنامج'
 +'<span class="rzMonTc" id="rzProgTc">00:00:00:00</span></div>';
monitors.appendChild(prog);prog.appendChild(wrap);
var safe=document.createElement('div');safe.id='rzSafeMargins';
safe.title='حدود سلامة الإطار';wrap.appendChild(safe);
var srcVid=el('rzSrcVid'),inT=null,outT=null;
function fmt(t){t=Math.max(+t||0,0);var q=Math.floor(t);
 function p(n){return (n<10?'0':'')+n}
 return p(Math.floor(q/3600))+':'+p(Math.floor(q/60)%60)+':'
  +p(q%60)+':'+p(Math.floor((t-q)*24))}
function say(m){if(typeof show==='function')show(m)}
function syncSrc(){var s=vid.currentSrc||vid.src;
 if(s&&srcVid.getAttribute('src')!==s)srcVid.setAttribute('src',s)}
function rangeTxt(){el('rzSrcRange').textContent=
 (inT===null?'':('من '+fmt(inT)))
 +(outT===null?'':(' إلى '+fmt(outT)
  +(inT!==null?' ('+(outT-inT).toFixed(2)+'ث)':'')))}
el('rzSrcIn').addEventListener('click',function(){
 inT=srcVid.currentTime||0;
 if(outT!==null&&outT<inT)outT=null;rangeTxt();
 say('بداية المصدر: '+fmt(inT))});
el('rzSrcOut').addEventListener('click',function(){
 outT=srcVid.currentTime||0;
 if(inT!==null&&outT<inT){say('نهاية قبل البداية — رُفضت');outT=null}
 rangeTxt();if(outT!==null)say('نهاية المصدر: '+fmt(outT))});
el('rzSrcInsert').addEventListener('click',function(){
 var t=(inT===null?srcVid.currentTime||0:inT);
 if(typeof seek==='function')seek(t);
 var b=el('bAddClip');
 if(b&&!b.disabled){b.click();
  say('أُدرج عند مؤشر البرنامج من '+fmt(t)
   +(outT!==null?' حتى '+fmt(outT):''))}
 else say('انتقل البرنامج إلى '+fmt(t)
  +' — زر إضافة كليب غير متاح حاليًا')});
setInterval(function(){syncSrc();
 el('rzSrcTc').textContent=fmt(srcVid.currentTime||0);
 el('rzProgTc').textContent=fmt(vid.currentTime||0)},250);
/* أزرار في شريط الحالة: شاشتان + سلامة إطار */
var bar=el('rzStatusBar');
function barBtn(id,label,title,fn){if(!bar)return null;
 var b=document.createElement('button');b.type='button';b.id=id;
 b.textContent=label;b.title=title;b.setAttribute('aria-pressed','false');
 b.addEventListener('click',function(){fn(b)});
 var spacer=bar.querySelector('.rzSpacer');
 if(spacer)bar.insertBefore(b,spacer);else bar.appendChild(b);return b}
barBtn('rzDualBtn','⧉ Source/Program',
 'إظهار شاشة المصدر بجانب البرنامج',function(b){
  var on=monitors.classList.toggle('dual');
  b.setAttribute('aria-pressed',on?'true':'false');syncSrc();
  if(window.syncPlayhead)syncPlayhead()});
barBtn('rzSafeBtn','▦ سلامة الإطار',
 'حدود سلامة العنوان والحركة فوق Program',function(b){
  var on=safe.classList.toggle('on');
  b.setAttribute('aria-pressed',on?'true':'false')});
/* مساحات عمل جاهزة: صفحة + أعمدة + ارتفاع تايملاين، محفوظة */
var WS=[['editing','Editing','edit',270,300,0.34],
 ['color','Color','color',240,340,0.28],
 ['audio','Audio','fairlight',240,360,0.38],
 ['graphics','Graphics','fusion',255,320,0.30]];
var wsBar=document.createElement('span');wsBar.id='rzWorkspaceBar';
wsBar.setAttribute('aria-label','مساحات العمل');
WS.forEach(function(w){
 var b=document.createElement('button');b.type='button';
 b.className='rzWsBtn';b.id='rzWs-'+w[0];b.textContent=w[1];
 b.title='مساحة عمل '+w[1];
 b.addEventListener('click',function(){
  wsBar.querySelectorAll('.rzWsBtn').forEach(function(x){
   x.classList.remove('active')});b.classList.add('active');
  if(typeof rzSwitchPage==='function')rzSwitchPage(w[2]);
  document.body.style.setProperty('--rz-col-l',w[3]+'px');
  document.body.style.setProperty('--rz-col-r',w[4]+'px');
  document.body.style.setProperty('--rz-col-side',w[4]+'px');
  var dock=el('rzTimelineDock');
  if(dock)dock.style.height=Math.round(innerHeight*w[5])+'px';
  try{localStorage.setItem('storynox.workspace',w[0])}catch(_){}
  if(window.syncPlayhead)syncPlayhead();
  say('مساحة عمل '+w[1])});
 wsBar.appendChild(b)});
var menu=el('rzMenuBar');
if(menu)menu.appendChild(wsBar);
try{var savedWs=localStorage.getItem('storynox.workspace');
 if(savedWs){var sb=el('rzWs-'+savedWs);
  if(sb)sb.classList.add('active')}}catch(_){}
window.__rzDualMonitor={fmt:fmt,
 range:function(){return{in:inT,out:outT}},
 workspaces:WS.map(function(w){return w[0]})};
})();
