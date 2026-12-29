
/* __COLOR_NODE_GRAPH__ Color Node Graph: Serial Nodes للمعاينة */
(function(){
"use strict";
var ColorNodeGraphLogic={
 MAX:12,
 r4:function(v){return Math.round(v*10000)/10000},
 clamp:function(v,lo,hi){v=parseFloat(v);
  if(!isFinite(v))return lo;
  return Math.min(hi,Math.max(lo,v))},
 defaultsGrade:function(){
  var w=function(){return {x:0,y:0,master:0}};
  var c=function(){return [[0,0],[1,1]]};
  return {bright:100,contrast:100,sat:100,hue:0,
   wheels:{lift:w(),gamma:w(),gain:w(),offset:w()},
   curves:{y:c(),r:c(),g:c(),b:c()}}},
 normalizeWheel:function(c){var L=ColorNodeGraphLogic;c=c||{};
  var x=L.clamp(c.x,-1,1),y=L.clamp(c.y,-1,1);
  var m=Math.sqrt(x*x+y*y);
  if(m>1){x/=m;y/=m}
  return {x:L.r4(x),y:L.r4(y),
   master:Math.round(L.clamp(c.master,-100,100))}},
 normalizeCurve:function(pts){var L=ColorNodeGraphLogic;
  var out=[];
  (Array.isArray(pts)?pts:[]).forEach(function(p){
   if(Array.isArray(p)&&p.length>=2)
    out.push([L.r4(L.clamp(p[0],0,1)),
     L.r4(L.clamp(p[1],0,1))])});
  out.sort(function(a,b){return a[0]-b[0]});
  if(out.length<2)return [[0,0],[1,1]];
  out[0][0]=0;out[out.length-1][0]=1;
  return out},
 normalizeGrade:function(g){var L=ColorNodeGraphLogic,
   d=L.defaultsGrade();g=g||{};
  var o={bright:Math.round(L.clamp(
     g.bright===undefined?100:g.bright,50,150)),
   contrast:Math.round(L.clamp(
     g.contrast===undefined?100:g.contrast,50,150)),
   sat:Math.round(L.clamp(
     g.sat===undefined?100:g.sat,0,200)),
   hue:Math.round(L.clamp(
     g.hue===undefined?0:g.hue,-60,60)),
   wheels:{},curves:{}};
  ['lift','gamma','gain','offset'].forEach(function(w){
   o.wheels[w]=L.normalizeWheel(
    (g.wheels||{})[w]||d.wheels[w])});
  ['y','r','g','b'].forEach(function(c){
   o.curves[c]=L.normalizeCurve(
    (g.curves||{})[c]||d.curves[c])});
  return o},
 wheelsNeutral:function(w){w=w||{};
  return ['lift','gamma','gain','offset'].every(function(k){
   var c=w[k]||{};return !c.x&&!c.y&&!c.master})},
 curvesNeutral:function(c){c=c||{};
  return ['y','r','g','b'].every(function(k){
   var p=c[k]||[];
   return p.length===2&&p[0][1]===0&&p[1][1]===1})},
 isNeutralGrade:function(g){var L=ColorNodeGraphLogic,
   s=L.normalizeGrade(g);
  return s.bright===100&&s.contrast===100&&s.sat===100
   &&s.hue===0&&L.wheelsNeutral(s.wheels)
   &&L.curvesNeutral(s.curves)},
 normalizeState:function(saved){var L=ColorNodeGraphLogic;
  saved=saved||{};
  var nodes=[],seen={};
  (Array.isArray(saved.nodes)?saved.nodes:[])
   .slice(0,L.MAX).forEach(function(n,i){
    n=n||{};
    var id=(typeof n.id==='string'&&n.id&&!seen[n.id])
     ?n.id:'n'+(i+1);
    seen[id]=true;
    nodes.push({id:id,enabled:n.enabled!==false,
     grade:L.normalizeGrade(n.grade)})});
  if(!nodes.length)nodes=[{id:'n1',enabled:true,
   grade:L.defaultsGrade()}];
  var active=nodes.some(function(n){
   return n.id===saved.activeId})
   ?saved.activeId:nodes[0].id;
  var seq=Math.max(nodes.length,
   Math.round(L.clamp(saved.seq,1,9999))||nodes.length);
  return {nodes:nodes,activeId:active,seq:seq}},
 nodeById:function(state,id){
  return state.nodes.find(function(n){
   return n.id===id})||null},
 activeNode:function(state){var L=ColorNodeGraphLogic;
  return L.nodeById(state,state.activeId)||state.nodes[0]},
 labelOf:function(state,id){var i=state.nodes.findIndex(
   function(n){return n.id===id});
  return ('0'+(i+1)).slice(-2)},
 addNode:function(state,grade){var L=ColorNodeGraphLogic;
  state=L.normalizeState(state);
  if(state.nodes.length>=L.MAX)return state;
  state.seq+=1;
  var node={id:'n'+state.seq,enabled:true,
   grade:L.normalizeGrade(grade)};
  var i=state.nodes.findIndex(function(n){
   return n.id===state.activeId});
  state.nodes.splice(i+1,0,node);
  state.activeId=node.id;
  return state},
 duplicateNode:function(state){var L=ColorNodeGraphLogic,
   a=L.activeNode(state);
  return L.addNode(state,
   JSON.parse(JSON.stringify(a.grade)))},
 removeNode:function(state,id){var L=ColorNodeGraphLogic;
  state=L.normalizeState(state);
  if(state.nodes.length<=1)return state;
  var i=state.nodes.findIndex(function(n){
   return n.id===id});
  if(i<0)return state;
  state.nodes.splice(i,1);
  if(state.activeId===id)
   state.activeId=state.nodes[
    Math.min(i,state.nodes.length-1)].id;
  return state},
 moveNode:function(state,id,dir){var L=ColorNodeGraphLogic;
  state=L.normalizeState(state);
  var i=state.nodes.findIndex(function(n){
   return n.id===id});
  var j=i+(dir<0?-1:1);
  if(i<0||j<0||j>=state.nodes.length)return state;
  var t=state.nodes[i];
  state.nodes[i]=state.nodes[j];state.nodes[j]=t;
  return state},
 toggleNode:function(state,id){var L=ColorNodeGraphLogic;
  state=L.normalizeState(state);
  var n=L.nodeById(state,id);
  if(n)n.enabled=!n.enabled;
  return state},
 setActive:function(state,id){var L=ColorNodeGraphLogic;
  state=L.normalizeState(state);
  if(L.nodeById(state,id))state.activeId=id;
  return state},
 resetNode:function(state,id){var L=ColorNodeGraphLogic;
  state=L.normalizeState(state);
  var n=L.nodeById(state,id);
  if(n)n.grade=L.defaultsGrade();
  return state},
 resetGraph:function(){var L=ColorNodeGraphLogic;
  return {nodes:[{id:'n1',enabled:true,
   grade:L.defaultsGrade()}],activeId:'n1',seq:1}},
 summaryGrade:function(g){var L=ColorNodeGraphLogic,
   s=L.normalizeGrade(g);
  return 'B'+s.bright+' C'+s.contrast+' S'+s.sat
   +' H'+(s.hue>0?'+':'')+s.hue
   +(L.wheelsNeutral(s.wheels)?'':' WHEELS')
   +(L.curvesNeutral(s.curves)?'':' CURVES')
   +(L.isNeutralGrade(s)?' NEUTRAL':'')},
 chainSummary:function(state){var L=ColorNodeGraphLogic;
  return state.nodes.map(function(n){
   return L.labelOf(state,n.id)
    +(n.enabled?' ON':' BYPASS')}).join(' > ')},
 /* نزع تطبيق المنزلقات/العجلات/المنحنيات المفرد وحده (نمط
    المنزلقات المئوي الحرفي وقطع url الخاصة بها وبنا) وإبقاء
    قطع Fusion وPhoto Develop وأي قطعة أخرى كما هي */
 stripBase:function(base){
  return (base||'')
   .replace(/brightness\([\d.]+%\)\s*contrast\([\d.]+%\)\s*saturate\([\d.]+%\)\s*hue-rotate\(-?[\d.]+deg\)/g,'')
   .replace(/\s*url\(#rzColorWheelsFilter\)/g,'')
   .replace(/\s*url\(#rzColorCurvesFilter\)/g,'')
   .replace(/\s*url\(#rzColorNodeGraphFilter\)/g,'')
   .replace(/\s+/g,' ').trim()},
 hasGrade:function(state){var L=ColorNodeGraphLogic;
  return state.nodes.some(function(n){
   return n.enabled&&!L.isNeutralGrade(n.grade)})},
 filterValue:function(base,state){var L=ColorNodeGraphLogic;
  base=L.stripBase(base);
  if(!L.hasGrade(state))return base;
  return 'url(#rzColorNodeGraphFilter)'
   +(base?' '+base:'')},
 /* مراحل SVG لكل عقدة مفعّلة بالترتيب: منزلقات (خطي/تشبع/
    صبغة بنفس رياضيات CSS) ثم عجلات ثم منحنيات، كما كان ترتيب
    الطبقات المفردة؛ helpers من منطق العجلات/المنحنيات القائم */
 svgInner:function(state,helpers){var L=ColorNodeGraphLogic;
  helpers=helpers||{};
  var funcs=function(type,attrs){
   return '<feComponentTransfer>'
    +['R','G','B'].map(function(ch){
     return '<feFunc'+ch+' type="'+type+'" '
      +attrs(ch.toLowerCase())+'/>'}).join('')
    +'</feComponentTransfer>'};
  var lin=function(per){return funcs('linear',
   function(k){return 'slope="'+L.r4(per[k].slope)
    +'" intercept="'+L.r4(per[k].intercept)+'"'})};
  var same=function(slope,intercept){
   var o={};['r','g','b'].forEach(function(k){
    o[k]={slope:slope,intercept:intercept}});return o};
  var out=[];
  state.nodes.forEach(function(n){
   if(!n.enabled)return;
   var g=L.normalizeGrade(n.grade);
   var b=g.bright/100,c=g.contrast/100;
   if(b!==1||c!==1)out.push(lin(same(b*c,(1-c)/2)));
   if(g.sat!==100)out.push('<feColorMatrix '
    +'type="saturate" values="'+L.r4(g.sat/100)+'"/>');
   if(g.hue!==0)out.push('<feColorMatrix '
    +'type="hueRotate" values="'+g.hue+'"/>');
   if(!L.wheelsNeutral(g.wheels)&&helpers.wheelsGrade){
    var gr=helpers.wheelsGrade(g.wheels),per={};
    ['r','g','b'].forEach(function(k){
     per[k]={slope:1-gr.lift[k],intercept:gr.lift[k]}});
    out.push(lin(per));
    out.push(funcs('gamma',function(k){
     return 'amplitude="1" exponent="'
      +L.r4(gr.gammaExp[k])+'" offset="0"'}));
    ['r','g','b'].forEach(function(k){
     per[k]={slope:gr.gain[k],intercept:gr.offset[k]}});
    out.push(lin(per))}
   if(!L.curvesNeutral(g.curves)&&helpers.curvesLuts){
    var luts=helpers.curvesLuts(g.curves);
    out.push(funcs('table',function(k){
     return 'tableValues="'+luts[k].join(' ')+'"'}))}});
  return out.join('')},
 exportObj:function(state){var L=ColorNodeGraphLogic;
  return {kind:'storynox-color-node-graph',version:1,
   previewOnly:true,activeId:state.activeId,
   activeLabel:L.labelOf(state,state.activeId),
   order:state.nodes.map(function(n){
    return L.labelOf(state,n.id)}),
   nodes:state.nodes.map(function(n){
    return {id:n.id,label:L.labelOf(state,n.id),
     type:'serial',enabled:n.enabled,
     grade:L.normalizeGrade(n.grade)}}),
   note:'عقد تلوين Serial للمعاينة محفوظة محليًا؛ '
    +'لا تغيّر التصدير تلقائيًا'}}};
window.__rzColorNodeGraphLogic=ColorNodeGraphLogic;
function el(id){return document.getElementById(id)}
var L=ColorNodeGraphLogic,LS='storynox.colorNodeGraph.v1';
var host=el('rzColorPanel'),vid=el('vid');
if(!host||!vid)return;
var helpers={
 wheelsGrade:(window.__rzColorWheels
  &&window.__rzColorWheels.grade)
  ?function(w){return window.__rzColorWheels.grade(w)}
  :null,
 curvesLuts:(window.__rzColorCurves
  &&window.__rzColorCurves.channelLuts)
  ?function(c){
    return window.__rzColorCurves.channelLuts(c,17)}
  :null};
function captureSliders(){var g=function(id,d){
  var e=el(id);return e&&e.value!==''?e.value:d};
 return {bright:g('rzBright',100),
  contrast:g('rzContrast',100),sat:g('rzSat',100),
  hue:g('rzHue',0)}}
function captureWheels(){
 if(window.__rzColorWheelsState){
  try{return window.__rzColorWheelsState().state}
  catch(_){}}
 return L.defaultsGrade().wheels}
function captureCurves(){
 if(window.__rzColorCurvesState){
  try{return window.__rzColorCurvesState().state}
  catch(_){}}
 return L.defaultsGrade().curves}
function captureAll(){var g=captureSliders();
 g.wheels=captureWheels();g.curves=captureCurves();
 return L.normalizeGrade(g)}
var saved=null;
try{saved=JSON.parse(localStorage.getItem(LS)||'null')}
catch(_){}
var state=saved?L.normalizeState(saved)
 :{nodes:[{id:'n1',enabled:true,grade:captureAll()}],
   activeId:'n1',seq:1};
var box=document.createElement('div');
box.id='rzColorNodeGraph';
box.innerHTML='<b>Color Node Graph — عقد Serial</b>'
 +'<small>سلسلة عقد بروح DaVinci: انقر عقدة لتحرير درجتها '
 +'بالمنزلقات والعجلات والمنحنيات القائمة، نقر مزدوج أو B '
 +'للتجاوز Bypass، Alt+الأسهم لإعادة الترتيب، Delete للحذف. '
 +'كل عقدة تحمل لقطتها المستقلة وتُركَّب بالترتيب.</small>'
 +'<div id="rzCngStage" role="group" '
 +'aria-label="سلسلة عقد التلوين Serial"></div>'
 +'<div class="rzCngBar">'
 +'<button type="button" id="rzCngAdd">+ Serial Node</button>'
 +'<button type="button" id="rzCngDup" class="alt">'
 +'نسخ العقدة</button>'
 +'<button type="button" id="rzCngBypass" class="alt" '
 +'aria-pressed="false">Bypass النشطة</button></div>'
 +'<div class="rzCngBar">'
 +'<button type="button" id="rzCngEarlier" class="alt">'
 +'تقديم في السلسلة</button>'
 +'<button type="button" id="rzCngLater" class="alt">'
 +'تأخير في السلسلة</button>'
 +'<button type="button" id="rzCngDelete" class="alt">'
 +'حذف العقدة</button></div>'
 +'<div class="rzCngBar">'
 +'<button type="button" id="rzCngResetNode" class="alt">'
 +'تصفير درجة العقدة</button>'
 +'<button type="button" id="rzCngExport">'
 +'تصدير JSON</button>'
 +'<button type="button" id="rzCngResetGraph" class="alt">'
 +'تصفير الغراف</button></div>'
 +'<div id="rzCngStatus" aria-live="polite"></div>'
 +'<div id="rzCngNote">الحد المعلن: عقد Serial لمعاينة Program حية، ولا تغيّر التصدير إلا بمفتاح '
 +'opt-in أسفل البطاقة (مطفأ افتراضيًا)، وJSON previewOnly '
 +'للمراجعة. التركيب يسبق '
 +'Fusion وPhoto Develop فلا يدهسهما، وQualifier وPower '
 +'Window ينسخان فلتر المعاينة فيشملان العقد. تبديل العقدة '
 +'يحمّل منزلقاتها في مواضعها، أما مواضع العجلات والمنحنيات '
 +'في محرراتها فلا تُحمَّل من العقدة (قيمها المحفوظة مطبقة '
 +'في التركيب وتظهر في ملخص العقدة وJSON) فتحريكها بعد '
 +'التبديل يبدأ من موضع المحرر الحالي ويحفظ في العقدة '
 +'النشطة.</div>'
 +'<textarea id="rzCngOut" readonly '
 +'aria-label="JSON المصدّر من عقد التلوين"></textarea>';
if(host.firstChild&&host.firstChild.nextSibling)
 host.insertBefore(box,host.firstChild.nextSibling);
else host.appendChild(box);
el('rzCngOut').style.display='none';
var svgHost=document.createElement('div');
svgHost.setAttribute('aria-hidden','true');
svgHost.style.cssText='position:absolute;width:0;height:0';
svgHost.innerHTML='<svg width="0" height="0"><defs>'
 +'<filter id="rzColorNodeGraphFilter" '
 +'color-interpolation-filters="sRGB"></filter>'
 +'</defs></svg>';
if(document.body)document.body.appendChild(svgHost);
function save(){try{localStorage.setItem(LS,
 JSON.stringify(state))}catch(_){}}
function loadSliders(grade){
 [['rzBright',grade.bright],['rzContrast',grade.contrast],
  ['rzSat',grade.sat],['rzHue',grade.hue]]
 .forEach(function(p){var e=el(p[0]);
  if(e)e.value=String(p[1])})}
function render(){var stage=el('rzCngStage');
 stage.innerHTML='';
 var cap=function(txt){var s=document.createElement('span');
  s.className='rzCngCap';s.textContent=txt;
  stage.appendChild(s)};
 var wire=function(){var s=document.createElement('span');
  s.className='rzCngWire';s.setAttribute('aria-hidden','true');
  stage.appendChild(s)};
 cap('IN');
 state.nodes.forEach(function(n){
  wire();
  var b=document.createElement('button');
  b.type='button';
  b.className='rzCngNode'
   +(n.id===state.activeId?' active':'')
   +(n.enabled?'':' bypass');
  b.setAttribute('data-rz-cng-node',n.id);
  b.setAttribute('aria-pressed',
   n.id===state.activeId?'true':'false');
  b.title='Node '+L.labelOf(state,n.id)+' Serial — '
   +(n.enabled?'ON':'BYPASS');
  b.innerHTML='<span class="rzCngNum">'
   +L.labelOf(state,n.id)+'</span>'
   +'<span class="rzCngKind">SERIAL</span>'
   +'<span class="rzCngSum">'
   +L.summaryGrade(n.grade)+'</span>'
   +'<span class="rzCngState">'
   +(n.enabled?'ON':'BYPASS')
   +(n.id===state.activeId?' · ACTIVE':'')+'</span>';
  b.addEventListener('click',function(){
   selectNode(n.id)});
  b.addEventListener('dblclick',function(){
   state=L.toggleNode(state,n.id);commit()});
  stage.appendChild(b)});
 wire();cap('OUT');
 var a=L.activeNode(state),bp=el('rzCngBypass');
 if(bp)bp.setAttribute('aria-pressed',
  a&&!a.enabled?'true':'false')}
function apply(msg){var f=el('rzColorNodeGraphFilter');
 if(f)f.innerHTML=L.svgInner(state,helpers);
 var vs=vid.style;
 vs.filter=L.filterValue(vs.filter||'',state);
 ['rzQualCanvas','rzPwCanvas'].forEach(function(id){
  var cv=el(id);if(cv)cv.style.filter=vs.filter});
 var a=L.activeNode(state);
 el('rzCngStatus').textContent=(msg?msg+' | ':'')
  +'chain: '+L.chainSummary(state)
  +' | active '+L.labelOf(state,a.id)+' '
  +L.summaryGrade(a.grade)}
function commit(msg){save();render();apply(msg)}
function selectNode(id){
 state=L.setActive(state,id);
 loadSliders(L.activeNode(state).grade);
 commit()}
function refuse(msg){render();apply(msg)}
el('rzCngAdd').addEventListener('click',function(){
 if(state.nodes.length>=L.MAX){
  refuse('max '+L.MAX+' serial nodes');return}
 state=L.addNode(state,L.defaultsGrade());
 loadSliders(L.activeNode(state).grade);commit()});
el('rzCngDup').addEventListener('click',function(){
 if(state.nodes.length>=L.MAX){
  refuse('max '+L.MAX+' serial nodes');return}
 state=L.duplicateNode(state);
 loadSliders(L.activeNode(state).grade);commit()});
el('rzCngBypass').addEventListener('click',function(){
 state=L.toggleNode(state,state.activeId);commit()});
el('rzCngEarlier').addEventListener('click',function(){
 var before=L.chainSummary(state);
 state=L.moveNode(state,state.activeId,-1);
 if(L.chainSummary(state)===before)
  refuse('active node is first in chain');
 else commit()});
el('rzCngLater').addEventListener('click',function(){
 var before=L.chainSummary(state);
 state=L.moveNode(state,state.activeId,1);
 if(L.chainSummary(state)===before)
  refuse('active node is last in chain');
 else commit()});
el('rzCngDelete').addEventListener('click',function(){
 if(state.nodes.length<=1){
  refuse('keep at least one serial node');return}
 state=L.removeNode(state,state.activeId);
 loadSliders(L.activeNode(state).grade);commit()});
el('rzCngResetNode').addEventListener('click',function(){
 state=L.resetNode(state,state.activeId);
 loadSliders(L.activeNode(state).grade);commit()});
el('rzCngResetGraph').addEventListener('click',function(){
 state=L.resetGraph();
 loadSliders(L.activeNode(state).grade);commit()});
el('rzCngExport').addEventListener('click',function(){
 var txt=JSON.stringify(L.exportObj(state),null,1);
 var out=el('rzCngOut');
 out.value=txt;out.style.display='block';
 try{if(typeof Blob!=='undefined'&&window.URL
   &&URL.createObjectURL){
  var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([txt],
   {type:'application/json'}));
  a.download='color-node-graph.json';a.click();
  if(URL.revokeObjectURL)URL.revokeObjectURL(a.href)}}catch(_){}
 apply('exported color-node-graph.json previewOnly');
 if(typeof show==='function')
  show('صُدّر JSON عقد التلوين Serial — معاينة فقط')});
el('rzCngStage').addEventListener('keydown',function(ev){
 var t=ev.target;
 var id=t&&t.getAttribute
  ?t.getAttribute('data-rz-cng-node'):null;
 if(!id)return;
 var used=true;
 if(ev.key==='Delete'||ev.key==='Backspace'){
  if(state.nodes.length<=1){
   refuse('keep at least one serial node');return}
  state=L.removeNode(state,id);
  loadSliders(L.activeNode(state).grade);commit()}
 else if(ev.key==='b'||ev.key==='B'){
  state=L.toggleNode(state,id);commit()}
 else if(ev.altKey&&ev.key==='ArrowLeft'){
  state=L.moveNode(state,id,-1);commit()}
 else if(ev.altKey&&ev.key==='ArrowRight'){
  state=L.moveNode(state,id,1);commit()}
 else used=false;
 if(used&&ev.preventDefault)ev.preventDefault()});
/* حفظ تحرير الدرجة القائم في العقدة النشطة بحسب عائلة التحكم
   وحدها، ثم إعادة التركيب بعد handlers الطبقات القائمة
   (مسجلة قبلنا فتعمل أولًا ثم نركّب فوقها بلا دهس) */
function familyOf(t){if(!t)return '';
 var id=t.id||'';
 if(['rzBright','rzContrast','rzSat','rzHue',
   'rzColorReset'].indexOf(id)>=0)return 'sliders';
 if(id.indexOf('rzCw')===0)return 'wheels';
 if(t.closest&&t.closest('#rzCurvesPro'))return 'curves';
 if(t.closest&&t.closest('.rzWheelPro'))return 'wheels';
 return ''}
function capture(fam){var a=L.activeNode(state);
 if(!a)return;
 if(fam==='sliders'){
  var s=captureSliders();
  a.grade.bright=s.bright;a.grade.contrast=s.contrast;
  a.grade.sat=s.sat;a.grade.hue=s.hue}
 else if(fam==='wheels')a.grade.wheels=captureWheels();
 else if(fam==='curves')a.grade.curves=captureCurves();
 else return;
 a.grade=L.normalizeGrade(a.grade)}
['input','click','pointerup','keyup'].forEach(function(type){
 document.addEventListener(type,function(ev){
  var fam=familyOf(ev&&ev.target);
  setTimeout(function(){
   if(fam){capture(fam);save();render()}
   apply()},0)})});
document.addEventListener('pointermove',function(ev){
 var fam=familyOf(ev&&ev.target);
 if(fam==='wheels'||fam==='curves'){
  capture(fam);save();render();apply()}});
window.__rzColorNodeGraphState=function(){
 return {state:JSON.parse(JSON.stringify(state)),
  chain:L.chainSummary(state),
  activeLabel:L.labelOf(state,state.activeId),
  filter:vid.style.filter||'',
  svg:el('rzColorNodeGraphFilter')
   ?el('rzColorNodeGraphFilter').innerHTML:'',
  status:el('rzCngStatus').textContent}};
if(saved)loadSliders(L.activeNode(state).grade);
commit();
})();
