
/* __FUSION_NODE_INSPECTOR__ معاملات العقدة المحددة مركّبة على
   المعاينة بلا دهس تلوين/Curves/Qualifier/Edit Inspector */
(function(){
"use strict";
var FusionNodeLogic={
 TYPES:{
  Transform:{label:'Transform — تحويل',fields:{
   posX:[-50,50,0,'%','Position X'],
   posY:[-50,50,0,'%','Position Y'],
   scale:[10,300,100,'%','Scale'],
   rotation:[-180,180,0,'°','Rotation'],
   opacity:[0,100,100,'%','Opacity']}},
  Blur:{label:'Blur — تمويه',fields:{
   amount:[0,30,0,'px','Blur Amount'],
   mix:[0,100,100,'%','Mix']}},
  Glow:{label:'Glow — توهج',fields:{
   radius:[0,40,14,'px','Glow Radius'],
   strength:[0,100,55,'%','Strength'],
   hue:[0,359,45,'°','Hue']}},
  Color:{label:'Color — لون',fields:{
   brightness:[50,150,100,'%','Brightness'],
   contrast:[50,150,100,'%','Contrast'],
   saturation:[0,200,100,'%','Saturation'],
   hue:[-180,180,0,'°','Hue Rotate']}},
  Text:{label:'Text — عنوان',text:true,fields:{
   size:[14,96,42,'px','Size'],
   posY:[0,95,78,'%','Position Y'],
   opacity:[0,100,100,'%','Opacity'],
   glow:[0,30,10,'px','Glow'],
   hue:[0,359,45,'°','Hue']}},
  Background:{label:'Background — خلفية لونية',fields:{
   hue:[0,359,220,'°','Hue'],
   saturation:[0,100,45,'%','Saturation'],
   lightness:[0,100,14,'%','Lightness'],
   opacity:[0,100,55,'%','Opacity']}},
  Merge:{label:'Merge — دمج',fields:{
   opacity:[0,100,100,'%','Opacity']}},
  MediaIn:{label:'MediaIn — مصدر',fields:{}},
  MediaOut:{label:'MediaOut — مخرج',fields:{}}},
 r2:function(v){return Math.round(v*100)/100},
 r4:function(v){return Math.round(v*10000)/10000},
 typeOf:function(node){var L=FusionNodeLogic;
  if(!node)return 'Merge';
  if(node.type&&L.TYPES[node.type])return node.type;
  var base=String(node.id||'').replace(/\d+$/,'');
  return L.TYPES[base]?base:'Merge'},
 clampField:function(type,key,v){var L=FusionNodeLogic,
   t=L.TYPES[type],f=t&&t.fields[key];
  v=parseFloat(v);if(!f||!isFinite(v))return f?f[2]:0;
  return Math.round(Math.min(f[1],Math.max(f[0],v))*10)/10},
 defaults:function(type){var L=FusionNodeLogic,
   t=L.TYPES[type]||L.TYPES.Merge,o={enabled:true};
  Object.keys(t.fields).forEach(function(k){
   o[k]=t.fields[k][2]});
  if(t.text)o.text='عنوان القصة';
  return o},
 normalize:function(type,saved){var L=FusionNodeLogic,
   t=L.TYPES[type]||L.TYPES.Merge,s=saved||{},
   o=L.defaults(type);
  Object.keys(t.fields).forEach(function(k){
   if(s[k]!==undefined)o[k]=L.clampField(type,k,s[k])});
  o.enabled=s.enabled===undefined?true:!!s.enabled;
  if(t.text)o.text=typeof s.text==='string'&&s.text
   ?s.text.slice(0,120):o.text;
  return o},
 paramsOf:function(node,params){var L=FusionNodeLogic;
  return L.normalize(L.typeOf(node),
   (params||{})[node&&node.id])},
 /* ترتيب التنفيذ: تتبّع الأسلاك من MediaIn، ثم غير الموصول
    بترتيب القائمة؛ MediaIn/MediaOut لا معاملات لهما */
 orderOf:function(nodes,wires){var seen={},out=[],
   byId={};
  (nodes||[]).forEach(function(n){byId[n.id]=n});
  function visit(id){if(seen[id]||!byId[id])return;
   seen[id]=true;
   if(id!=='MediaIn'&&id!=='MediaOut')out.push(byId[id]);
   (wires||[]).forEach(function(w){
    if(w[0]===id)visit(w[1])})}
  visit('MediaIn');
  (nodes||[]).forEach(function(n){visit(n.id)});
  return out},
 hslHex:function(h,s,l){h=((h%360)+360)%360/360;
  s=Math.min(100,Math.max(0,s))/100;
  l=Math.min(100,Math.max(0,l))/100;
  var f=function(n){var k=(n+h*12)%12,
   a=s*Math.min(l,1-l);
   return Math.round(255*(l-a*Math.max(-1,
    Math.min(k-3,9-k,1))))};
  var hex=function(v){return ('0'+v.toString(16)).slice(-2)};
  return '#'+hex(f(0))+hex(f(8))+hex(f(4))},
 colorOf:function(ordered,params){var L=FusionNodeLogic,
   bri=1,con=1,sat=1,hue=0,any=false;
  ordered.forEach(function(n){
   if(L.typeOf(n)!=='Color')return;
   var p=L.paramsOf(n,params);if(!p.enabled)return;
   bri*=p.brightness/100;con*=p.contrast/100;
   sat*=p.saturation/100;hue+=p.hue;any=true});
  var slope=L.r4(bri*con),
   intercept=L.r4(bri*(1-con)/2);
  return {any:any,slope:slope,intercept:intercept,
   saturation:L.r4(sat),hue:L.r4(hue),
   neutral:!any||(slope===1&&intercept===0
    &&sat===1&&hue===0)}},
 segmentsOf:function(ordered,params){var L=FusionNodeLogic,
   segs=[],op=1;
  ordered.forEach(function(n){var type=L.typeOf(n),
    p=L.paramsOf(n,params);if(!p.enabled)return;
   if(type==='Blur'&&p.amount>0&&p.mix>0)
    segs.push('blur('+L.r2(p.amount*p.mix/100)+'px)');
   if(type==='Glow'&&p.radius>0&&p.strength>0){
    var a=Math.round(p.strength/100*255);
    segs.push('drop-shadow(0 0 '+p.radius+'px '
     +L.hslHex(p.hue,90,60)
     +('0'+a.toString(16)).slice(-2)+')')}
   if((type==='Transform'||type==='Merge')
    &&p.opacity<100)op*=p.opacity/100});
  if(!L.colorOf(ordered,params).neutral)
   segs.push('url(#rzFusionNodeFilter)');
  if(op<1)segs.push('opacity('+L.r4(op)+')');
  return segs},
 /* نزع قطع Fusion وحدها من فلتر المعاينة وإعادة إلحاقها فوق
    تلوين/Curves القائم فلا تُدهس أي طبقة */
 filterValue:function(base,segs){
  base=(base||'')
   .replace(/\s*blur\([^)]*\)/g,'')
   .replace(/\s*drop-shadow\([^)]*\)/g,'')
   .replace(/\s*url\(#rzFusionNodeFilter\)/g,'')
   .replace(/\s*opacity\([^)]*\)/g,'').trim();
  if(!segs||!segs.length)return base;
  return (base?base+' ':'')+segs.join(' ')},
 transformOf:function(ordered,params){var L=FusionNodeLogic,
   x=0,y=0,scale=1,rot=0,any=false;
  ordered.forEach(function(n){
   if(L.typeOf(n)!=='Transform')return;
   var p=L.paramsOf(n,params);if(!p.enabled)return;
   x+=p.posX;y+=p.posY;scale*=p.scale/100;
   rot+=p.rotation;any=true});
  if(!any)return {translate:'',scale:'',rotate:''};
  return {translate:(x||y)?L.r2(x)+'% '+L.r2(y)+'%':'',
   scale:scale!==1?String(L.r4(scale)):'',
   rotate:rot?L.r2(rot)+'deg':''}},
 overlayOf:function(ordered,params){var L=FusionNodeLogic,
   bgs=[],texts=[];
  ordered.forEach(function(n){var type=L.typeOf(n),
    p=L.paramsOf(n,params);if(!p.enabled)return;
   if(type==='Background'&&p.opacity>0)bgs.push({
    background:'hsl('+p.hue+','+p.saturation+'%,'
     +p.lightness+'%)',opacity:L.r4(p.opacity/100)});
   if(type==='Text'&&p.opacity>0&&p.text)texts.push({
    text:p.text,size:p.size,posY:p.posY,
    opacity:L.r4(p.opacity/100),
    color:'hsl('+p.hue+',85%,72%)',
    shadow:p.glow>0?'0 0 '+p.glow+'px hsl('+p.hue
     +',90%,55%)':'none'})});
  return {backgrounds:bgs,texts:texts}},
 summary:function(node,params){var L=FusionNodeLogic,
   type=L.typeOf(node),p=L.paramsOf(node,params),
   t=L.TYPES[type];
  var parts=Object.keys(t.fields).map(function(k){
   return t.fields[k][4]+' '+p[k]+t.fields[k][3]});
  return node.id+' · '+type+' '+(p.enabled?'ON':'BYPASS')
   +(parts.length?' · '+parts.join(' · '):' · بلا معاملات')
   +(t.text?' · «'+p.text+'»':'')},
 exportObj:function(graph,params){var L=FusionNodeLogic;
  return {kind:'storynox-fusion-nodes',version:1,
   previewOnly:true,
   note:'معاينة Program فقط — لا يغيّر التصدير تلقائيًا',
   order:L.orderOf(graph.nodes,graph.wires)
    .map(function(n){return n.id}),
   nodes:(graph.nodes||[]).map(function(n){
    var type=L.typeOf(n);
    return {id:n.id,type:type,x:n.x,y:n.y,
     params:L.paramsOf(n,params)}}),
   wires:graph.wires||[]}}};
window.__rzFusionNodeLogic=FusionNodeLogic;
var L=FusionNodeLogic,LS='storynox.fusionNodes.v1';
function el(id){return document.getElementById(id)}
var host=el('rzNodesSoon'),vid=el('vid'),wrap=el('previewWrap'),
 editor=window.__rzNodeEditor;
if(!host||!vid||!wrap||!editor)return;
var params={},saved=null;
try{saved=JSON.parse(localStorage.getItem(LS)||'null')}catch(_){}
if(saved&&saved.params)params=saved.params;
if(saved&&saved.graph&&Array.isArray(saved.graph.nodes)){
 var ids={};saved.graph.nodes.forEach(function(n){
  if(n&&n.id)ids[n.id]=true});
 if(ids.MediaIn&&ids.MediaOut)editor.setGraph(
  saved.graph.nodes.filter(function(n){return n&&n.id}),
  (saved.graph.wires||[]).filter(function(w){
   return w&&ids[w[0]]&&ids[w[1]]}),
  saved.graph.sel||null)}
/* فلتر SVG لعقد Color: hue ثم saturation ثم slope/intercept */
var svgHost=document.createElement('div');
svgHost.setAttribute('aria-hidden','true');
svgHost.style.cssText='position:absolute;width:0;height:0';
svgHost.innerHTML='<svg width="0" height="0"><defs>'
 +'<filter id="rzFusionNodeFilter" '
 +'color-interpolation-filters="sRGB">'
 +'<feColorMatrix id="rzFnHue" type="hueRotate" values="0"/>'
 +'<feColorMatrix id="rzFnSat" type="saturate" values="1"/>'
 +'<feComponentTransfer>'
 +['R','G','B'].map(function(ch){
   return '<feFunc'+ch+' id="rzFnFunc'+ch
    +'" type="linear" slope="1" intercept="0"/>'}).join('')
 +'</feComponentTransfer></filter></defs></svg>';
if(document.body)document.body.appendChild(svgHost);
/* طبقة Text/Background فوق إطار Program */
var fx=document.createElement('div');fx.id='rzFusionFx';
fx.setAttribute('aria-hidden','true');wrap.appendChild(fx);
var pro=document.createElement('div');
pro.id='rzFusionNodeInspector';
pro.innerHTML='<b>Inspector — معاملات العقدة المحددة</b>'
 +'<small>انقر عقدة في المخطط ثم عدّل معاملاتها بمنزلق وحقل '
 +'رقمي وتصفير لكل قيمة؛ Bypass يعطّل العقدة وحدها، وترتيب '
 +'التنفيذ يتبع الأسلاك من MediaIn.</small>'
 +'<div id="rzFnNode"></div><div id="rzFnRows"></div>'
 +'<div class="rzFnBar"><button type="button" '
 +'id="rzFnResetNode">تصفير العقدة</button>'
 +'<button type="button" id="rzFnExport">تصدير JSON كامل</button>'
 +'<button type="button" id="rzFnResetAll">تصفير كل العقد</button>'
 +'</div>'
 +'<textarea id="rzFnOut" readonly '
 +'aria-label="JSON المصدّر من عقد Fusion"></textarea>'
 +'<div id="rzFnStatus" aria-live="polite"></div>'
 +'<div id="rzFnNote">الحد المعلن: معاينة Program حية — '
 +'لا تغيّر التصدير تلقائيًا؛ بمفتاح opt-in أسفل اللوحة تدخل '
 +'العقد التصدير بتركيب المعاينة وتقريبات معلنة (Glow/ظل وحجم '
 +'النص، وخلفية المكشوف سوداء). Transform يركّب بخصائص CSS مستقلة '
 +'فوق تحويل Inspector في Edit فلا يدهسه، وBlur/Glow/'
 +'Color/Opacity قطع فلتر تُعاد إلحاقها فوق التلوين وCurves، '
 +'وطبقات Qualifier وPower Window تنسخ فلتر المعاينة فتشملها. '
 +'Background غسلة لون بمزج overlay فوق الإطار لا خلفية حقيقية خلف الفيديو'
 +'، وText عنوان فوق الإطار يُحرق بمفتاح opt-in.'
 +'</div>';
host.appendChild(pro);
function graph(){return editor.state()}
function selNode(){var g=graph();
 return g.nodes.find(function(n){return n.id===g.sel})||null}
function save(){var g=graph(),keep={};
 g.nodes.forEach(function(n){
  if(params[n.id])keep[n.id]=params[n.id]});
 params=keep;
 try{localStorage.setItem(LS,JSON.stringify({
  graph:{nodes:g.nodes,wires:g.wires,sel:g.sel},
  params:params}))}catch(_){}}
function apply(){var g=graph(),
 ordered=L.orderOf(g.nodes,g.wires);
 var col=L.colorOf(ordered,params);
 var hue=el('rzFnHue'),sat=el('rzFnSat');
 if(hue)hue.setAttribute('values',String(col.hue));
 if(sat)sat.setAttribute('values',String(col.saturation));
 ['R','G','B'].forEach(function(ch){
  var f=el('rzFnFunc'+ch);
  if(f){f.setAttribute('slope',String(col.slope));
   f.setAttribute('intercept',String(col.intercept))}});
 var vs=vid.style;
 vs.filter=L.filterValue(vs.filter||'',
  L.segmentsOf(ordered,params));
 var tr=L.transformOf(ordered,params);
 vs.translate=tr.translate;
 vs.scale=tr.scale;
 vs.rotate=tr.rotate;
 var ov=L.overlayOf(ordered,params);
 fx.innerHTML=ov.backgrounds.map(function(b){
   return '<div class="rzFnBg" style="background:'
    +b.background+';opacity:'+b.opacity+'"></div>'}).join('')
  +ov.texts.map(function(t,i){
   return '<div class="rzFnTxt" data-rz-fn-txt="'+i
    +'" style="top:'+t.posY+'%;font-size:'+t.size
    +'px;opacity:'+t.opacity+';color:'+t.color
    +';text-shadow:'+t.shadow+'"></div>'}).join('');
 ov.texts.forEach(function(t,i){
  var d=fx.querySelector
   ?fx.querySelector('[data-rz-fn-txt="'+i+'"]'):null;
  if(d)d.textContent=t.text});
 var n=selNode();
 el('rzFnStatus').textContent=n?L.summary(n,params)
  :'لا عقدة محددة — انقر عقدة في المخطط';
 return ov}
function commit(){save();apply()}
function renderInspector(){var n=selNode(),rows=el('rzFnRows');
 if(!n){el('rzFnNode').textContent='Node: —';
  rows.innerHTML='<small>اختر عقدة من المخطط أعلاه لعرض '
   +'معاملاتها هنا.</small>';apply();return}
 var type=L.typeOf(n),t=L.TYPES[type],
  p=L.paramsOf(n,params);params[n.id]=p;
 el('rzFnNode').textContent='Node: '+n.id+' · '+t.label;
 rows.innerHTML='<div class="rzFnBar"><label>'
  +'<input type="checkbox" id="rzFnEnabled"> '
  +'تفعيل العقدة (Bypass عند الإلغاء)</label></div>'
  +(t.text?'<input type="text" id="rzFnText" maxlength="120" '
    +'aria-label="نص العنوان" placeholder="نص العنوان">':'')
  +Object.keys(t.fields).map(function(k){
   var f=t.fields[k];
   return '<div class="rzFnRow"><label for="rzFn_'+k+'">'
    +f[4]+'</label><input type="range" id="rzFn_'+k
    +'" min="'+f[0]+'" max="'+f[1]+'" step="1">'
    +'<input type="number" id="rzFnNum_'+k+'" min="'+f[0]
    +'" max="'+f[1]+'" step="1" aria-label="'+f[4]
    +' قيمة رقمية"><span class="rzFnUnit">'+f[3]
    +'</span><button type="button" class="rzFnReset" '
    +'id="rzFnReset_'+k+'" title="تصفير '+f[4]
    +'" aria-label="تصفير '+f[4]+'">↺</button></div>'}).join('')
  +(Object.keys(t.fields).length?''
   :'<small>عقدة مصدر/مخرج بلا معاملات؛ اربط بينها عقد '
    +'Transform وBlur وGlow وColor وText وBackground.</small>');
 el('rzFnEnabled').checked=p.enabled;
 el('rzFnEnabled').addEventListener('change',function(){
  p.enabled=!!el('rzFnEnabled').checked;commit()});
 if(t.text){var ti=el('rzFnText');ti.value=p.text;
  ti.addEventListener('input',function(){
   p.text=ti.value.slice(0,120);commit()})}
 Object.keys(t.fields).forEach(function(k){
  var s=el('rzFn_'+k),num=el('rzFnNum_'+k);
  s.value=p[k];num.value=p[k];
  var set=function(v){p[k]=L.clampField(type,k,v);
   s.value=p[k];num.value=p[k];commit()};
  s.addEventListener('input',function(){set(s.value)});
  num.addEventListener('input',function(){set(num.value)});
  el('rzFnReset_'+k).addEventListener('click',function(){
   set(t.fields[k][2])})});
 apply()}
el('rzFnResetNode').addEventListener('click',function(){
 var n=selNode();if(!n)return;
 params[n.id]=L.defaults(L.typeOf(n));
 renderInspector();commit()});
el('rzFnResetAll').addEventListener('click',function(){
 params={};renderInspector();commit()});
el('rzFnExport').addEventListener('click',function(){
 var txt=JSON.stringify(L.exportObj(graph(),params),null,1);
 var out=el('rzFnOut');out.value=txt;
 out.style.display='block';
 try{if(typeof Blob!=='undefined'&&window.URL
   &&URL.createObjectURL){
  var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([txt],
   {type:'application/json'}));
  a.download='fusion-nodes.json';a.click()}}catch(_){ }
 el('rzFnStatus').textContent='JSON عقد Fusion كامل '
  +'بالمعاملات — معاينة فقط، لا يغيّر التصدير تلقائيًا';
 if(typeof show==='function')
  show('صُدّر JSON عقد Fusion بالمعاملات')});
/* إعادة إلحاق قطع الفلتر بعد handlers التلوين/Curves القائمة
   (مسجلة قبلنا فتعمل أولًا ثم نركّب فوقها بلا دهس) */
['input','click','pointerup','keyup'].forEach(function(type){
 document.addEventListener(type,function(){
  setTimeout(apply,0)})});
window.__rzFusionNodeState=function(){var g=graph();
 return {sel:g.sel,export:L.exportObj(g,params),
  order:L.orderOf(g.nodes,g.wires).map(function(n){
   return n.id}),
  params:JSON.parse(JSON.stringify(params)),
  filter:vid.style.filter||'',
  translate:vid.style.translate||'',
  scale:vid.style.scale||'',rotate:vid.style.rotate||'',
  overlayHtml:fx.innerHTML,
  status:el('rzFnStatus').textContent,
  nodeLabel:el('rzFnNode').textContent}};
renderInspector();commit();
var sig='';
function signature(){var g=graph();
 return g.sel+'|'+g.nodes.map(function(n){
  return n.id+'@'+Math.round(n.x)+','+Math.round(n.y)})
  .join('|')+'|'+g.wires.map(function(w){
   return w[0]+'>'+w[1]}).join('|')}
sig=signature();
setInterval(function(){var s=signature();
 if(s!==sig){sig=s;renderInspector();commit()}},400);
})();
