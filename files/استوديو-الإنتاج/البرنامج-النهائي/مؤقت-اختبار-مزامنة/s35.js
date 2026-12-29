
/* __DAVINCI_VISUAL_FIX__ دمج الصف العلوي وأدوات التايملاين وفريم العارض */
(function(){
"use strict";
var VisualFixLogic={
 LABELS:{rzToolSelect:'↖ Selection',rzToolBlade:'✂ Blade',
  rzToolTrim:'↔ Trim',rzToolSnap:'⌁ Snap',rzToolLinked:'🔗 Linked',
  rzMarkAdd:'◆',rzRegionIn:'[ In',rzRegionOut:'Out ]',
  rzRegionClear:'Clear',rzLaneFit:'Fit',rzTlZoomFit:'⤢ Fit',
  rzTlZoomSel:'⌖ Sel',rzTimelineSize:'⤢',rzTabSource:'Source',
  rzTabProgram:'Program',rzSrcGoIn:'⏪ In',
  rzSrcOverwrite:'⧉ Overwrite',rzSrcClear:'Clear In/Out',
  rzSrcInsert:'⤓ Insert',rzDualBtn:'⧉ Source/Program'},
 EDIT_TOOLS:{bSplit:'✂ Blade',bDelete:'Delete',bEarlier:'◀ Move',
  bLater:'Move ▶',bUnlink:'🔗 Audio',bCapText:'Caption',
  bUndo:'↩ Undo',bRedo:'↪ Redo'},
 HEADINGS:{'Media Pool':'Media Pool','Metadata':'Metadata',
  'Effects Library':'Effects','Inspector — المزيد':'Inspector',
  'Scopes':'Scopes','Color Wheels':'Color Wheels','Mixer':'Mixer',
  'Nodes':'Nodes','Render':'Render','Effects':'Effects',
  'شريط الفيلم':'Filmstrip','صورة / غلاف':'Photo','قص سريع':'Cut',
  'تلوين':'Color','صوت':'Fairlight','موشن':'Fusion',
  'الطبقات':'Layers','Inspector — خصائص':'Inspector',
  'Cut — أدوات':'Cut Tools'},
 SIZES:{buttonPx:22,iconPx:13,pageIconPx:15,fontPx:10.5,menuPx:24,
  pageBarPx:32,timelineDvh:36,statusPx:18,rangePx:16,thumbPx:11},
 /* نسب كل صفحة: أعمدة جانبية صغيرة وعارض مهيمن وتايملاين ظاهر.
    تخطيط الصفحات القائم يفرض inline حتى 420/440 ويصغّر العارض
    84-92% ويهبط بالتايملاين إلى 22%، فتُحصر هنا عند التبديل. */
 PAGE_CAPS:{media:{l:248,r:220,side:248,dock:.27},
  photo:{l:210,r:248,side:248,dock:.27},
  cut:{l:220,r:240,side:248,dock:.36},
  edit:{l:230,r:230,side:248,dock:.32},
  fusion:{l:220,r:248,side:248,dock:.25},
  color:{l:220,r:260,side:268,dock:.27},
  fairlight:{l:220,r:268,side:276,dock:.30},
  deliver:{l:220,r:260,side:300,dock:.32}},
 capsFor:function(page){
  return VisualFixLogic.PAGE_CAPS[page]
   ||VisualFixLogic.PAGE_CAPS.edit},
 clampCols:function(page,l,r,side,innerW){
  var c=VisualFixLogic.capsFor(page),w=+innerW||0;
  /* شاشة ضيقة: البانل لا يتجاوز 19% من العرض فيبقى العارض مهيمنًا */
  var vw=(w>0&&w<1100)?Math.max(118,Math.round(w*0.19)):0;
  function cap(v,max){v=parseFloat(v);
   if(!isFinite(v)||v<=0)return 0;
   return Math.min(Math.round(v),vw?Math.min(max,vw):max)}
  return {l:cap(l,c.l),r:cap(r,c.r),side:cap(side,c.side)}},
 /* هندسة TINY4 مطابقة CSS: محتوى التايملاين الفعلي (رأس+
    Overview+علامات+مسطرة+6 مسارات+هوامش) لا نسبة عمياء */
 timelineContentPx:function(innerH){
  var h=+innerH||0;
  if(h<=560)return 144;
  if(h<=820)return 178;
  return 234},
 chromePx:function(innerW,innerH){
  var w=+innerW||0,h=+innerH||0;
  if(h<=560)return 72;
  if(w<=900)return 100;
  return 96},
 viewerStackPx:function(innerW,innerH){
  var w=+innerW||0,h=+innerH||0;
  if(h<=560)return 76;
  if(w<=900)return 110;
  return 98},
 stagePx:function(name,innerW,innerH){
  var w=+innerW||0,h=+innerH||0,short=h<=560,phone=w<=900;
  var t={curve:[112,96,72],eq:[100,92,56],fader:[104,92,52],
   node:[132,88,64],kf:[72,72,52],cut:[48,44,36],
   film:[60,56,36],scope:[112,112,64]};
  var v=t[name]||t.curve;
  return short?v[2]:(phone?v[1]:v[0])},
 dockPx:function(page,innerH){
  var h=+innerH||0,c=VisualFixLogic.capsFor(page);
  if(h<=0)return 0;
  if(h<560)return Math.round(Math.min(
   Math.max(c.dock*h,150),h*0.46));
  var base=Math.max(185,Math.min(c.dock*h,390,h*0.42));
  var cap=VisualFixLogic.timelineContentPx(h)
   +(page==='cut'?56:28);
  return Math.round(Math.min(base,Math.max(cap,185)))},
 dockPxMode:function(page,innerH,mode){
  var h=+innerH||0;
  if(h<=0)return 0;
  if(mode==='compact')return Math.round(Math.max(
   VisualFixLogic.timelineContentPx(h),Math.min(
   VisualFixLogic.timelineContentPx(h)+8,
   VisualFixLogic.dockPx(page,h))));
  if(mode==='expanded')return Math.round(Math.min(
   h*0.44,VisualFixLogic.timelineContentPx(h)+120));
  return VisualFixLogic.dockPx(page,h)},
 fitsDock:function(page,innerH,mode){
  return VisualFixLogic.dockPxMode(page,innerH,mode)
   >=VisualFixLogic.timelineContentPx(innerH)},
 workspacePx:function(page,innerW,innerH){
  return Math.max(0,(+innerH||0)
   -VisualFixLogic.chromePx(innerW,innerH)
   -VisualFixLogic.dockPx(page,innerH))},
 frameTime:function(duration){var d=+duration||0;
  return d>0.6?Math.min(0.5,d/2):0},
 headingFor:function(text){var t=String(text||'').trim();
  for(var k in VisualFixLogic.HEADINGS)
   if(t.indexOf(k)===0)return VisualFixLogic.HEADINGS[k];
  return null},
 isMixed:function(text){var t=String(text||'');
  return /[\u0600-\u06FF]/.test(t)&&/[A-Za-z]{3,}/.test(t)}};
window.__rzVisualFixLogic=VisualFixLogic;
if(typeof document==='undefined')return;
var L=VisualFixLogic;
function el(id){return document.getElementById(id)}
var state={topMerged:false,offlineChip:false,submenuClosed:false,
 relabeled:0,headings:0,liveTitles:0,dockRow:false,
 timecodeMoved:false,viewerFrame:false,controlsRemoved:false,
 singleViewer:false,capsApplied:0,lastPage:null};
window.__rzVisualFixState=function(){return state};
/* 1) صف علوي واحد: نقل عقد rzTop إلى شريط القوائم (handlers محفوظة) */
var menu=el('rzMenuBar'),top=el('rzTop'),off=el('rzOffline');
if(menu&&top){
 var h1=top.querySelector('h1');
 if(h1)menu.insertBefore(h1,menu.firstChild);
 ['rzPageTitle'].forEach(function(id){var n=el(id);
  if(n)menu.appendChild(n)});
 var badge=top.querySelector('.rzBadge');
 if(badge)menu.appendChild(badge);
 if(off&&(off.style.display==='block'
    ||(typeof location!=='undefined'
       &&location.protocol==='file:'))){
  var chip=document.createElement('span');chip.id='rzOfflineChip';
  chip.textContent='نسخة مضمّنة — بلا خادم';
  chip.title=off.textContent.trim();menu.appendChild(chip);
  state.offlineChip=true}
 var toggles=top.querySelector('.rzPanelToggles');
 if(toggles)menu.appendChild(toggles);
 state.topMerged=true}
document.body.classList.add('rz-visual-fix');
/* 2) أدوات فرعية مغلقة افتراضيًا: المساحة للعارض والمسارات */
if(typeof window.rzCloseSubmenu==='function'){
 window.rzCloseSubmenu();state.submenuClosed=true}
/* 3) تسمية واحدة لكل زر، والثانية في title */
Object.keys(L.LABELS).forEach(function(id){var b=el(id);if(!b)return;
 var old=b.textContent.trim();
 if(old&&old!==L.LABELS[id]&&!b.title)b.title=old;
 b.textContent=L.LABELS[id];state.relabeled++});
document.querySelectorAll('#rzEditTools [data-rz-tool]')
 .forEach(function(b){
  var label=L.EDIT_TOOLS[b.getAttribute('data-rz-tool')];
  if(!label)return;var old=b.textContent.trim();
  if(old&&old!==label)b.title=old;
  b.textContent=label;state.relabeled++});
document.querySelectorAll('.rzLiveBtn,.rzFxCat').forEach(function(b){
 var small=b.querySelector('small');if(!small)return;
 if(!b.title)b.title=small.textContent.trim();
 state.liveTitles++});
document.querySelectorAll('.card>b').forEach(function(h){
 var next=L.headingFor(h.textContent);if(!next)return;
 if(h.textContent.trim()!==next)h.title=h.textContent.trim();
 h.textContent=next;state.headings++});
/* 4) رأس التايملاين صف واحد: أدوات + زوم + حجم في نفس الصف */
var head=el('rzTimeline'+'DockHead'),toolbar=el('rzTlToolbar'),
 zoom=el('rzTlZoomBar'),sizeBtn=el('rzTimelineSize');
if(head&&toolbar&&zoom){
 head.appendChild(toolbar);head.appendChild(zoom);
 if(sizeBtn)head.appendChild(sizeBtn);
 state.dockRow=true}
/* 5) تايم كود داخل صف تشغيل Program، وصف النقل المكرر مخفي بالCSS */
var tc=el('rzTimecode'),progTools=el('rzProgTools');
if(tc&&progTools){progTools.appendChild(tc);state.timecodeMoved=true}
/* 6) عارض مهيمن بفريم ظاهر: مصدر مضمّن، بلا أدوات متصفح،
   وقفزة لفريم غير صفري عند الجاهزية حتى لا يبقى صندوقًا أسود */
function armViewer(v){
 if(!v)return;
 v.removeAttribute('controls');state.controlsRemoved=true;
 v.setAttribute('playsinline','');v.preload='auto';
 function showFrame(){
  var t=L.frameTime(v.duration);
  if(t>0&&v.paused&&(v.currentTime||0)<0.05){
   try{v.currentTime=t;state.viewerFrame=true}catch(_){}}}
 if(v.readyState>=1)showFrame();
 v.addEventListener('loadedmetadata',showFrame)}
var vid=el('vid'),srcVid=el('rzSrcVid');
if(vid&&window.__EMBEDDED_VIDEO__&&!vid.src&&!vid.currentSrc)
 vid.src=window.__EMBEDDED_VIDEO__;
armViewer(vid);armViewer(srcVid);
/* 6ب) موضع التصدير بجانب المعاينة في Deliver لا تحتها في كل
   الصفحات: صف التصدير وخياراته ينتقلان لأعلى خانة Deliver
   الجانبية (handlers بالمعرفات محفوظة)، فتتحرر المعاينة في
   الصفحات الثماني ويبقى التايملاين أسفلها متزامنًا. */
var expBtn=el('bExport'),optChunk=el('optChunked');
var deliverSide=document.querySelector
 ?document.querySelector(
  '.rzPage[data-rz-page="deliver"] .rzSlot[data-slot="side"]')
 :null;
if(expBtn&&optChunk&&deliverSide){
 var expRow=expBtn.parentElement,optBox=optChunk.closest('div');
 [optBox,expRow].forEach(function(n){
  if(n){n.classList.add('rzExportHome');
   deliverSide.insertBefore(n,deliverSide.firstChild)}});
 state.exportBesidePreview=true}
if(vid)vid.addEventListener('click',function(e){
 if(e.target!==vid)return;
 var play=el('rzProgPlay');if(play)play.click();
 else if(vid.paused)vid.play().catch(function(){});
 else vid.pause()});
/* 7) Program وحده افتراضيًا؛ زر Source/Program القائم يعيد العارضين */
var dualBtn=el('rzDualBtn'),userDual=false,suppress=false;
function viewerMode(){
 return (typeof window.__rzDualViewerState==='function')
  ?window.__rzDualViewerState().mode:null}
function ensureSingle(){
 if(dualBtn&&viewerMode()==='dual'&&!userDual){
  suppress=true;dualBtn.click();suppress=false;
  state.singleViewer=viewerMode()==='single'}}
if(dualBtn)dualBtn.addEventListener('click',function(){
 if(suppress)return;
 setTimeout(function(){userDual=viewerMode()==='dual';
  state.singleViewer=!userDual},0)});
ensureSingle();
/* 7ب) مفتاح صريح: منحنيات Color تدخل التصدير (افتراضيًا مطفأ).
   يقرأ حالة المنحنيات المحفوظة ويحوّل y/r/g/b لقنوات المحرك؛
   إطفاؤه يمسح العقد فلا يتغير أي تصدير. */
var curvesBox=el('rzCurvesPro');
if(curvesBox&&!el('rzCurveExportToggle')){
 var lab=document.createElement('label');
 lab.style.cssText='display:flex;gap:4px;align-items:center;'
  +'font-size:10.5px;margin-top:3px';
 lab.innerHTML='<input type="checkbox" id="rzCurveExportToggle">'
  +' تطبيق المنحنيات على التصدير (opt-in)';
 curvesBox.appendChild(lab);
 window.__rzRefreshCurvesExport=function(){
  var t=el('rzCurveExportToggle');
  if(!t||!t.checked)return null;
  var st=null;
  try{st=JSON.parse(localStorage.getItem(
   'storynox.colorCurves.v1')||'null')}catch(_){}
  return st?{y:st.y,r:st.r,g:st.g,b:st.b}:null}}
/* 7ج) مفتاح صريح: عجلات Color تدخل التصدير (افتراضيًا مطفأ).
   يقرأ حالة العجلات الحية؛ المحايد/المطفأ = null فلا يتغير تصدير. */
var wheelsBox=el('rzColorWheelsSoon')||el('rzCurvesPro');
if(wheelsBox&&!el('rzWheelsExportToggle')){
 var wlab=document.createElement('label');
 wlab.style.cssText='display:flex;gap:4px;align-items:center;'
  +'font-size:10.5px;margin-top:3px';
 wlab.innerHTML='<input type="checkbox" id="rzWheelsExportToggle">'
  +' تطبيق العجلات على التصدير (opt-in)';
 wheelsBox.appendChild(wlab);
 window.__rzRefreshWheelsExport=function(){
  var t=el('rzWheelsExportToggle');
  if(!t||!t.checked||!window.__rzColorWheelsState)return null;
  var w=window.__rzColorWheelsState();
  return w.neutral?null:w.state}}
/* 7د) مفتاح صريح: Qualifier HSL يدخل التصدير (افتراضيًا مطفأ).
   يقرأ الحالة المحفوظة؛ المطفأ/المحايد = null. Hald سريع متحقق، وgeq احتياطي للحالات الحادة. */
var qualBox=el('rzQualifierPro')||el('rzCurvesPro');
if(qualBox&&!el('rzQualifierExportToggle')){
 var qlab=document.createElement('label');
 qlab.style.cssText='display:flex;gap:4px;align-items:center;'
  +'font-size:10.5px;margin-top:3px';
 qlab.innerHTML='<input type="checkbox" id="rzQualifierExportToggle">'
  +' تطبيق Qualifier على التصدير (opt-in، Hald سريع)';
 qualBox.appendChild(qlab);
 window.__rzRefreshQualifierExport=function(){
  var t=el('rzQualifierExportToggle');
  if(!t||!t.checked)return null;
  var st=null;
  try{st=JSON.parse(localStorage.getItem(
   'storynox.qualifier.v1')||'null')}catch(_){}
  return (st&&st.enabled)?st:null}}
/* 7هـ) مفتاح صريح: Power Window تدخل التصدير (مطفأ افتراضيًا).
   يقرأ الحالة المحفوظة؛ المطفأ/المحايد = null. geq بطيء جدًا. */
var pwBox=el('rzPowerWindowPro');
if(pwBox&&!el('rzPowerWindowExportToggle')){
 var pwlab=document.createElement('label');
 pwlab.style.cssText='display:flex;gap:4px;align-items:center;'
  +'font-size:10.5px;margin-top:3px';
 pwlab.innerHTML='<input type="checkbox" '
  +'id="rzPowerWindowExportToggle">'
  +' تطبيق Power Window على التصدير (opt-in، بطيء جدًا)';
 pwBox.appendChild(pwlab);
 window.__rzRefreshPowerWindowExport=function(){
  var t=el('rzPowerWindowExportToggle');
  if(!t||!t.checked)return null;
  var st=null;
  try{st=JSON.parse(localStorage.getItem(
   'storynox.powerwindow.v1')||'null')}catch(_){}
  return (st&&st.enabled)?st:null}}
/* 7و) مفتاح صريح: Fairlight EQ/Dynamics/Mixer تدخل التصدير
   (مطفأ افتراضيًا؛ يشمل Limiter المشغّل افتراضيًا بسقف -1dB). */
var flBox=el('rzEqDyn')||el('rzMixerSoon');
if(flBox&&!el('rzFairlightExportToggle')){
 var fllab=document.createElement('label');
 fllab.style.cssText='display:flex;gap:4px;align-items:center;'
  +'font-size:10.5px;margin-top:3px';
 fllab.innerHTML='<input type="checkbox" '
  +'id="rzFairlightExportToggle">'
  +' تطبيق Fairlight على التصدير (opt-in، يشمل Limiter)';
 flBox.appendChild(fllab);
 window.__rzRefreshFairlightExport=function(){
  var t=el('rzFairlightExportToggle');
  if(!t||!t.checked)return null;
  var eq=null,mx=null;
  try{eq=JSON.parse(localStorage.getItem(
   'storynox.fairlightEqDyn.v1')||'null')}catch(_){}
  try{mx=JSON.parse(localStorage.getItem(
   'storynox.fairlightMixer.v1')||'null')}catch(_){}
  if(window.__rzFairlightEqDynState)
   eq=window.__rzFairlightEqDynState().state;
  if(window.__rzFairlightMixerState)
   mx=window.__rzFairlightMixerState().state;
  if(!eq&&!mx)return null;
  return {eq:eq?{on:eq.eqOn,bands:eq.bands}:null,
   dynamics:eq?{on:eq.dynOn,comp:eq.comp,gate:eq.gate,
    limiter:eq.limiter}:null,mixer:mx}}}
/* 7ز) مفتاح صريح: Color Node Graph تدخل التصدير (مطفأ افتراضيًا).
   يقرأ حالة العقد الحية؛ المطفأ/الكل Bypass/المحايد = null فلا
   يتغير أي تصدير. تعارضها مع مفتاحي العجلات/المنحنيات المفردين
   يرفضه الخادم مسمّى قبل الرندر (الدرجة نفسها مرتين). */
var cngBox=el('rzColorNodeGraph');
if(cngBox&&!el('rzColorNodeGraphExportToggle')){
 var cnglab=document.createElement('label');
 cnglab.style.cssText='display:flex;gap:4px;align-items:center;'
  +'font-size:10.5px;margin-top:3px';
 cnglab.innerHTML='<input type="checkbox" '
  +'id="rzColorNodeGraphExportToggle">'
  +' تطبيق عقد التلوين على التصدير (opt-in)';
 cngBox.appendChild(cnglab);
 window.__rzRefreshColorNodeGraphExport=function(){
  var t=el('rzColorNodeGraphExportToggle');
  if(!t||!t.checked||!window.__rzColorNodeGraphState)return null;
  var st=window.__rzColorNodeGraphState().state;
  if(window.__rzColorNodeGraphLogic
   &&!window.__rzColorNodeGraphLogic.hasGrade(st))return null;
  return st}}
/* 7ح) مفتاح صريح: Transform/Crop/كي فريم كل كليب في نافذته
   تدخل التصدير (مطفأ افتراضيًا = null فلا يتغير أي تصدير).
   يبني clips[] من TL.tracks الحقيقية وحالات localStorage لكل
   كليب مع تجاوز الحالة الحية للمحدد، ويُدرج ذوي الحالة فقط
   (Inspector غير محايد أو مسارات كي فريم)، وgfx عالمي كما
   المعاينة. Composite Mode غير normal يُطبَّق عند المفتاح
   نفسه opt-in بمزج ضد خلفية سوداء معلنة داخل نافذة كليبه
   فقط (بعض أوضاعه geq بطيئة). */
var trBox=el('rzEditInspectorPro');
if(trBox&&!el('rzTransformExportToggle')){
 var trlab=document.createElement('label');
 trlab.style.cssText='display:flex;gap:4px;align-items:center'
  +'font-size:10.5px;margin-top:3px';
 trlab.innerHTML='<input type="checkbox" '
  +'id="rzTransformExportToggle">'
  +' تطبيق Transform/Crop/كي فريم على التصدير (opt-in)';
 trBox.appendChild(trlab);
 window.__rzRefreshTransformExport=function(){
  var t=el('rzTransformExportToggle');
  if(!t||!t.checked)return null;
  var insStates={},kfStates={};
  try{var a=JSON.parse(localStorage.getItem(
   'storynox.editInspector.v1')||'null');
   insStates=a&&a.states?a.states:{}}catch(_){}
  try{var b=JSON.parse(localStorage.getItem(
   'storynox.keyframes.v1')||'null');
   kfStates=b&&b.states?b.states:{}}catch(_){}
  var selKey=(typeof SEL!=='undefined'&&SEL&&SEL.id)
   ?String(SEL.id):null,liveIns=null,liveKf=null;
  if(selKey&&window.__rzEditInspectorState){
   var li=window.__rzEditInspectorState();
   if(li&&String(li.clip)===selKey)liveIns=li.state}
  if(selKey&&window.__rzKeyframeState){
   var lk=window.__rzKeyframeState();
   if(lk&&String(lk.clip)===selKey)liveKf=lk.state}
  var DEF={posX:0,posY:0,zoomX:100,zoomY:100,rotation:0,
   anchorX:50,anchorY:50,cropL:0,cropR:0,cropT:0,cropB:0,
   opacity:100};
  var hasState=function(ins,kf){
   if(kf&&kf.enabled!==false&&kf.tracks
    &&Object.keys(kf.tracks).some(function(k){
     return kf.tracks[k]&&kf.tracks[k].length}))return true;
   if(!ins||ins.enabled===false)return false;
   if(ins.flipH||ins.flipV
    ||(ins.mode&&ins.mode!=='normal'))return true;
   return Object.keys(DEF).some(function(k){
    return ins[k]!=null&&Number(ins[k])!==DEF[k]})};
  var seen={},clips=[];
  var addClip=function(id,start,end){
   if(id==null||seen[id]||!isFinite(start)||!isFinite(end)
    ||!(end>start))return;
   seen[id]=1;
   var ins=insStates[id]||null,kf=kfStates[id]||null;
   if(id===selKey){if(liveIns)ins=liveIns;if(liveKf)kf=liveKf}
   if(hasState(ins,kf))clips.push({clip:String(id),
    start:start,end:end,inspector:ins,keyframes:kf})};
  var tracks=(typeof TL!=='undefined'&&TL&&TL.tracks)
   ?TL.tracks:[];
  tracks.forEach(function(tr){(tr.clips||[]).forEach(
   function(c){if(c)addClip(c.id,c.start,c.end)})});
  if(selKey&&!seen[selKey]&&SEL)
   addClip(selKey,SEL.start,SEL.end);
  clips.sort(function(x,y){return x.start-y.start});
  var num=function(id,d){var e=el(id),v=e?parseFloat(e.value):NaN;
   return isFinite(v)?v:d};
  return {clips:clips,
   gfx:{scale:num('rzGfxScale',100),rot:num('rzGfxRot',0),
    opacity:num('rzGfxOpacity',100)}}}}
/* 7ط) مفتاح صريح: Photo Develop كل كليب في نافذته تدخل
   التصدير (مطفأ افتراضيًا = null فلا يتغير أي تصدير). يبني
   clips[] من TL.tracks الحقيقية وحالات localStorage لكل كليب
   مع تجاوز الحالة الحية للمحدد، ويُدرج ذوي الحالة المفعّلة
   غير المحايدة فقط؛ لا حالة مفعّلة = null. النوافذ المتداخلة
   يرفضها الخادم مسمّاة قبل الرندر (التجاور مسموح). */
var pdBox=el('rzPhotoDevelopPro');
if(pdBox&&!el('rzPhotoDevelopExportToggle')){
 var pdlab=document.createElement('label');
 pdlab.style.cssText='display:flex;gap:4px;align-items:center'
  +'font-size:10.5px;margin-top:3px';
 pdlab.innerHTML='<input type="checkbox" '
  +'id="rzPhotoDevelopExportToggle">'
  +' تطبيق Photo Develop على التصدير (opt-in، كل كليب في نافذته فقط)';
 pdBox.appendChild(pdlab);
 window.__rzRefreshPhotoDevelopExport=function(){
  var t=el('rzPhotoDevelopExportToggle');
  if(!t||!t.checked)return null;
  var pdStates={};
  try{var a=JSON.parse(localStorage.getItem(
   'storynox.photoDevelop.v1')||'null');
   pdStates=a&&a.states?a.states:{}}catch(_){}
  var selKey=(typeof SEL!=='undefined'&&SEL&&SEL.id)
   ?String(SEL.id):null,livePd=null;
  if(selKey&&window.__rzPhotoDevelopState){
   var li=window.__rzPhotoDevelopState();
   if(li&&String(li.clip)===selKey)livePd=li.state}
  var seen={},clips=[];
  var addClip=function(id,start,end){
   if(id==null||seen[id]||!isFinite(start)||!isFinite(end)
    ||!(end>start))return;
   seen[id]=1;
   var st=pdStates[id]||null;
   if(id===selKey&&livePd)st=livePd;
   if(!st)return;
   var norm=window.__rzPhotoDevelopLogic
    ?window.__rzPhotoDevelopLogic.normalize(st):st;
   if(norm.enabled===false)return;
   if(window.__rzPhotoDevelopLogic
    &&window.__rzPhotoDevelopLogic.isNeutral(norm))return;
   clips.push({clip:String(id),start:start,end:end,
    state:norm})};
  var tracks=(typeof TL!=='undefined'&&TL&&TL.tracks)
   ?TL.tracks:[];
  tracks.forEach(function(tr){(tr.clips||[]).forEach(
   function(c){if(c)addClip(c.id,c.start,c.end)})});
  if(selKey&&!seen[selKey]&&SEL)
   addClip(selKey,SEL.start,SEL.end);
  clips.sort(function(x,y){return x.start-y.start});
  return clips.length?{clips:clips}:null}}
/* 7ي) مفتاح صريح: عقد Fusion تدخل التصدير (مطفأ افتراضيًا).
   يقرأ exportObj الحي؛ الكل Bypass/محايد يرفضه الخادم كهوية
   بلا ملفات، وهنا نرسل null إن لا عقدة مفعّلة أصلًا. */
var fzBox=el('rzFusionNodeInspector');
if(fzBox&&!el('rzFusionExportToggle')){
 var fzlab=document.createElement('label');
 fzlab.style.cssText='display:flex;gap:4px;align-items:center;'
  +'font-size:10.5px;margin-top:3px';
 fzlab.innerHTML='<input type="checkbox" '
  +'id="rzFusionExportToggle">'
  +' تطبيق عقد Fusion على التصدير (opt-in)';
 fzBox.appendChild(fzlab);
 window.__rzRefreshFusionExport=function(){
  var t=el('rzFusionExportToggle');
  if(!t||!t.checked||!window.__rzFusionNodeState)return null;
  var ex=window.__rzFusionNodeState().export;
  var any=(ex.nodes||[]).some(function(n){
   return n.params&&n.params.enabled
    &&n.type!=='MediaIn'&&n.type!=='MediaOut'});
  if(!any)return null;
  return Object.assign({enabled:true},ex)}}
/* 8) نسب الصفحات الثماني: السقوف سقف لا فرض (TINY20): عند
   التبديل/تغيير الحجم تُستعاد أعمدة/دوك/مقاس معاينة التخطيط
   المحفوظ من __rzPageLayoutState محصورة بالسقوف، فالضيق يصغّر
   والواسع يعيد بدل التصغير الأحادي وفرض 100%. بلا تخطيط محفوظ
   يبقى السلوك القائم حرفيًا (حصر فقط + عارض100% + دوك النسبة).
   اختيار المستخدم المطوي (left/right=false) يبقى صفرًا، ولا
   يُدهس أي handler، والسحب الحي (reset=false) لا يُقاتَل. */
var capping=false;
function savedLayout(){
 try{var s=window.__rzPageLayoutState
   &&window.__rzPageLayoutState();
  return s&&s.layout?s.layout:null}catch(_){return null}}
function applyCaps(reset){
 var st=document.body.style;
 if(!st||typeof st.getPropertyValue!=='function'
   ||typeof st.setProperty!=='function')return;
 var page=document.body.getAttribute
  ?document.body.getAttribute('data-rz-layout-page'):null;
 var iw=typeof innerWidth!=='undefined'?innerWidth:0,
  ih=typeof innerHeight!=='undefined'?innerHeight:0,
  saved=reset?savedLayout():null;
 var cols=saved?L.clampCols(page,
   saved.left===false?0:saved.colL,
   saved.right===false?0:saved.colR,
   saved.right===false?0:saved.colSide,iw)
  :L.clampCols(page,st.getPropertyValue('--rz-col-l'),
   st.getPropertyValue('--rz-col-r'),
   st.getPropertyValue('--rz-col-side'),iw);
 capping=true;
 [['--rz-col-l',cols.l,saved&&saved.left===false],
  ['--rz-col-r',cols.r,saved&&saved.right===false],
  ['--rz-col-side',cols.side,saved&&saved.right===false]]
 .forEach(function(pair){
  var cur=parseFloat(st.getPropertyValue(pair[0]));
  if(saved){
   if(pair[1]>0)st.setProperty(pair[0],pair[1]+'px');
   else if(pair[2])st.setProperty(pair[0],'0px')}
  else if(pair[1]>0&&isFinite(cur)&&cur>pair[1])
   st.setProperty(pair[0],pair[1]+'px')});
 if(reset){
  var ps=saved?parseFloat(saved.previewScale):NaN,
   pscale=(isFinite(ps)&&ps>0)
    ?Math.round(Math.min(100,Math.max(50,ps))):100;
  var wrap=el('previewWrap');
  if(wrap&&wrap.style)wrap.style.width=pscale+'%';
  var sel=el('rzPreviewScale');
  if(sel)sel.value=String(pscale);
  var dock=el('rzTimeline'+'Dock');
  var mode=(dock&&dock.classList
   &&dock.classList.contains('compact'))?'compact'
   :((dock&&dock.classList
   &&dock.classList.contains('expanded'))?'expanded':'normal');
  var px=L.dockPxMode(page,ih,mode),
   ratio=saved?parseFloat(saved.dockRatio):NaN;
  if(dock&&dock.style&&px>0)
   dock.style.height=((isFinite(ratio)&&ratio>0&&ih>0)
    ?Math.min(px,Math.max(120,Math.round(ratio*ih))):px)+'px';
  state.lastPage=page||'edit'}
 capping=false;state.capsApplied++}
window.__rzVisualFixApplyCaps=applyCaps;
applyCaps(true);
var rzCapsResizeT=null;
if(window.addEventListener)window.addEventListener('resize',
 function(){clearTimeout(rzCapsResizeT);
  rzCapsResizeT=setTimeout(function(){applyCaps(true)},120)});
if(window.MutationObserver){
 new MutationObserver(function(records){
  var pageChanged=(records||[]).some(function(r){
   return r.attributeName==='data-rz-layout-page'});
  setTimeout(function(){ensureSingle();
   if(!capping)applyCaps(pageChanged)},60)}).observe(document.body,
  {attributes:true,
   attributeFilter:['data-rz-layout-page','style']})}
})();
