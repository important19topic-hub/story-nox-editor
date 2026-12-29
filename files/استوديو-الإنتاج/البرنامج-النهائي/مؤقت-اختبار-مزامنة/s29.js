
/* __EDIT_INSPECTOR_PRO__ Inspector Edit: Transform/Crop/Composite
   مركّبًا فوق المعاينة بلا لمس فلتر التلوين/Qualifier */
(function(){
"use strict";
var EditInspectorLogic={
 FIELDS:{posX:[-100,100,0],posY:[-100,100,0],
  zoomX:[10,400,100],zoomY:[10,400,100],rotation:[-180,180,0],
  anchorX:[0,100,50],anchorY:[0,100,50],
  cropL:[0,45,0],cropR:[0,45,0],cropT:[0,45,0],cropB:[0,45,0],
  opacity:[0,100,100]},
 MODES:['normal','screen','multiply','overlay','soft-light',
  'hard-light','lighten','darken','difference','exclusion',
  'color-dodge','color-burn','hue','saturation','color',
  'luminosity'],
 ELLIPSE:'ellipse(42% 42% at 50% 50%)',
 r4:function(v){return Math.round(v*10000)/10000},
 clampField:function(key,v){var f=EditInspectorLogic.FIELDS[key];
  v=parseFloat(v);if(!f||!isFinite(v))return f?f[2]:0;
  return Math.round(Math.min(f[1],Math.max(f[0],v))*10)/10},
 defaults:function(){var o={enabled:true,flipH:false,flipV:false,
   linkZoom:true,mode:'normal'};
  Object.keys(EditInspectorLogic.FIELDS).forEach(function(k){
   o[k]=EditInspectorLogic.FIELDS[k][2]});return o},
 normalize:function(saved){var L=EditInspectorLogic,s=saved||{},
  o=L.defaults();
  Object.keys(L.FIELDS).forEach(function(k){
   if(s[k]!==undefined)o[k]=L.clampField(k,s[k])});
  o.enabled=s.enabled===undefined?true:!!s.enabled;
  o.flipH=!!s.flipH;o.flipV=!!s.flipV;
  o.linkZoom=s.linkZoom===undefined?true:!!s.linkZoom;
  o.mode=L.MODES.indexOf(s.mode)>=0?s.mode:'normal';return o},
 _gfx:function(gfx){gfx=gfx||{};
  var n=function(v,d){v=parseFloat(v);return isFinite(v)?v:d};
  return {scale:n(gfx.scale,100),rot:n(gfx.rot,0),
   opacity:n(gfx.opacity,100)}},
 transformOf:function(st,gfx){var L=EditInspectorLogic,
  g=L._gfx(gfx);
  if(!st.enabled){
   if(g.scale===100&&g.rot===0)return '';
   return 'scale('+L.r4(g.scale/100)+') rotate('+g.rot+'deg)'}
  return 'translate('+st.posX+'%,'+st.posY+'%) rotate('
   +L.r4(st.rotation+g.rot)+'deg) scale('
   +L.r4(st.zoomX/100*(g.scale/100)*(st.flipH?-1:1))+','
   +L.r4(st.zoomY/100*(g.scale/100)*(st.flipV?-1:1))+')'},
 originOf:function(st){return st.enabled
  ?st.anchorX+'% '+st.anchorY+'%':''},
 clipOf:function(st,ellipseOn){var L=EditInspectorLogic;
  if(st.enabled&&(st.cropL>0||st.cropR>0||st.cropT>0
   ||st.cropB>0))
   return 'inset('+st.cropT+'% '+st.cropR+'% '+st.cropB+'% '
    +st.cropL+'%)';
  return ellipseOn?L.ELLIPSE:''},
 opacityOf:function(st,gfx){var L=EditInspectorLogic,
  g=L._gfx(gfx),v=(st.enabled?st.opacity/100:1)*(g.opacity/100);
  return v>=1?'':String(L.r4(v))},
 blendOf:function(st){return st.enabled&&st.mode!=='normal'
  ?st.mode:''},
 mirrorOf:function(st){return {rzPosX:st.posX,rzPosY:st.posY,
  rzZoom:st.zoomX,rzRot:st.rotation,rzCropL:st.cropL,
  rzCropR:st.cropR,rzCropT:st.cropT,rzCropB:st.cropB}},
 summary:function(st){return (st.enabled?'ON ':'BYPASS ')
  +'X '+st.posX+'% Y '+st.posY+'% Zoom '+st.zoomX+'x'+st.zoomY
  +' Rot '+st.rotation+'deg Anchor '+st.anchorX+','+st.anchorY
  +' Crop '+st.cropL+'/'+st.cropR+'/'+st.cropT+'/'+st.cropB
  +' Opacity '+st.opacity+'% Mode '+st.mode
  +(st.flipH?' FlipH':'')+(st.flipV?' FlipV':'')},
 exportObj:function(st,clipId){var L=EditInspectorLogic;
  return {kind:'storynox-edit-inspector',version:1,
   clip:clipId||'program',previewOnly:true,
   note:'معاينة Program فقط — لا يغيّر التصدير تلقائيًا',
   enabled:st.enabled,
   transform:{positionX:st.posX,positionY:st.posY,
    zoomX:st.zoomX,zoomY:st.zoomY,rotation:st.rotation,
    anchorX:st.anchorX,anchorY:st.anchorY,
    flipH:st.flipH,flipV:st.flipV},
   cropping:{left:st.cropL,right:st.cropR,top:st.cropT,
    bottom:st.cropB},
   composite:{mode:st.mode,opacity:st.opacity},
   css:{transform:L.transformOf(st),transformOrigin:L.originOf(st),
    clipPath:L.clipOf(st,false),mixBlendMode:L.blendOf(st),
    opacity:L.opacityOf(st)}}}};
window.__rzEditInspectorLogic=EditInspectorLogic;
var L=EditInspectorLogic,LS='storynox.editInspector.v1';
function el(id){return document.getElementById(id)}
var host=el('rzEffectsPanel');if(!host)return;
var ROWS=[['Transform',[['posX','Position X','%'],
   ['posY','Position Y','%'],['zoomX','Zoom X','%'],
   ['zoomY','Zoom Y','%'],['rotation','Rotation','°'],
   ['anchorX','Anchor X','%'],['anchorY','Anchor Y','%']]],
 ['Cropping',[['cropL','Crop Left','%'],['cropR','Crop Right','%'],
   ['cropT','Crop Top','%'],['cropB','Crop Bottom','%']]],
 ['Composite',[['opacity','Opacity','%']]]];
function rowHtml(r){var f=L.FIELDS[r[0]];
 return '<div class="rzEiRow"><label for="rzEi_'+r[0]+'">'+r[1]
  +'</label><input type="range" id="rzEi_'+r[0]+'" min="'+f[0]
  +'" max="'+f[1]+'" step="1"><input type="number" id="rzEiNum_'
  +r[0]+'" min="'+f[0]+'" max="'+f[1]+'" step="1" '
  +'aria-label="'+r[1]+' قيمة رقمية"><span class="rzEiUnit">'
  +r[2]+'</span><button type="button" class="rzEiReset" '
  +'id="rzEiReset_'+r[0]+'" title="تصفير '+r[1]+'" '
  +'aria-label="تصفير '+r[1]+'">↺</button></div>'}
var pro=document.createElement('div');pro.id='rzEditInspectorPro';
pro.innerHTML='<b>Inspector — Transform / Crop / Composite</b>'
 +'<small>خصائص الكليب المحدد بروح DaVinci داخل Edit: منزلق وحقل '
 +'رقمي وتصفير لكل قيمة، وحالة مستقلة لكل كليب محفوظة محليًا.</small>'
 +'<div id="rzEiClip"></div>'
 +'<div class="rzEiBar"><label><input type="checkbox" '
 +'id="rzEiEnabled"> تفعيل Inspector</label>'
 +'<label><input type="checkbox" id="rzEiLinkZoom"> '
 +'ربط Zoom X/Y</label></div>'
 +ROWS.map(function(sec){
   return '<div class="rzEiHead"><b>'+sec[0]+'</b>'
    +'<button type="button" id="rzEiResetSec_'+sec[0]+'">'
    +'تصفير القسم</button></div>'
    +(sec[0]==='Composite'
      ?'<div class="rzEiRow"><label for="rzEiMode">Mode</label>'
       +'<select id="rzEiMode" style="flex:1 1 auto;min-width:0;'
       +'min-height:30px;direction:ltr;font-weight:800">'
       +L.MODES.map(function(m){return '<option value="'+m+'">'
         +m+'</option>'}).join('')+'</select></div>':'')
    +sec[1].map(rowHtml).join('')
    +(sec[0]==='Transform'
      ?'<div class="rzEiBar"><button type="button" id="rzEiFlipH" '
       +'aria-pressed="false">Flip Horizontal</button>'
       +'<button type="button" id="rzEiFlipV" '
       +'aria-pressed="false">Flip Vertical</button></div>':'')
  }).join('')
 +'<div class="rzEiBar"><button type="button" id="rzEiExport">'
 +'تصدير JSON</button><button type="button" id="rzEiResetAll">'
 +'تصفير الكل</button></div>'
 +'<textarea id="rzEiOut" readonly '
 +'aria-label="JSON المصدّر من Inspector"></textarea>'
 +'<div id="rzEiStatus" aria-live="polite"></div>'
 +'<div id="rzEiNote">الحد المعلن: معاينة Program حية فقط — '
 +'لا تغيّر التصدير تلقائيًا، وJSON للمراجعة والتطبيق اليدوي. '
 +'Composite Mode يمزج ضد خلفية المعاينة السوداء، وطبقات '
 +'Qualifier/Power Window المرسومة Canvas تبقى بإحداثيات الإطار '
 +'الأصلي ولا تتبع Transform، وعند Crop غير صفري يتقدّم قص '
 +'Inspector على ellipse المعاينة ويعود عند تصفيره. Crop يزامن '
 +'منزلقات Inspector القائمة فيحترمه التقاط Photo.</div>';
host.appendChild(pro);
var states={};
try{var saved=JSON.parse(localStorage.getItem(LS)||'null');
 if(saved&&saved.states)states=saved.states}catch(_){}
function clipKey(){return (typeof SEL!=='undefined'&&SEL&&SEL.id)
 ?String(SEL.id):'program'}
var curKey=clipKey();
var state=L.normalize(states[curKey]);
function save(){states[curKey]=state;
 try{localStorage.setItem(LS,JSON.stringify({states:states}))}
 catch(_){}}
function gfxVals(){var g=function(id,d){var e=el(id);
  return e?parseFloat(e.value):d};
 return {scale:g('rzGfxScale',100),rot:g('rzGfxRot',0),
  opacity:g('rzGfxOpacity',100)}}
function ellipseOn(){return typeof winOn!=='undefined'&&!!winOn}
function apply(){var vid=el('vid');if(!vid)return;
 var gfx=gfxVals();
 /* لا نلمس vid.style.filter: تلوين/Curves/Qualifier تبقى مركّبة */
 vid.style.transform=L.transformOf(state,gfx);
 vid.style.transformOrigin=L.originOf(state);
 vid.style.clipPath=L.clipOf(state,ellipseOn());
 vid.style.opacity=L.opacityOf(state,gfx);
 vid.style.mixBlendMode=L.blendOf(state);
 el('rzEiStatus').textContent=L.summary(state)}
function mirror(){var m=L.mirrorOf(state);
 Object.keys(m).forEach(function(id){var e=el(id);
  if(e)e.value=m[id]})}
function renderRow(key){var s=el('rzEi_'+key),n=el('rzEiNum_'+key);
 if(s)s.value=state[key];if(n)n.value=state[key]}
function renderAll(){Object.keys(L.FIELDS).forEach(renderRow);
 el('rzEiEnabled').checked=state.enabled;
 el('rzEiLinkZoom').checked=state.linkZoom;
 el('rzEiMode').value=state.mode;
 el('rzEiFlipH').setAttribute('aria-pressed',
  state.flipH?'true':'false');
 el('rzEiFlipV').setAttribute('aria-pressed',
  state.flipV?'true':'false');
 el('rzEiClip').textContent='Clip: '+curKey}
function commit(){renderAll();mirror();apply();save()}
function setField(key,val){state[key]=L.clampField(key,val);
 if(state.linkZoom&&!window.__rzKfUnlink
  &&(key==='zoomX'||key==='zoomY')){
  var other=key==='zoomX'?'zoomY':'zoomX';
  state[other]=state[key]}
 commit()}
Object.keys(L.FIELDS).forEach(function(key){
 ['rzEi_'+key,'rzEiNum_'+key].forEach(function(id){
  var e=el(id);if(e)e.addEventListener('input',function(){
   setField(key,e.value)})});
 var r=el('rzEiReset_'+key);
 if(r)r.addEventListener('click',function(){
  setField(key,L.FIELDS[key][2])})});
ROWS.forEach(function(sec){
 var b=el('rzEiResetSec_'+sec[0]);
 if(b)b.addEventListener('click',function(){
  sec[1].forEach(function(r){state[r[0]]=L.FIELDS[r[0]][2]});
  if(sec[0]==='Transform'){state.flipH=false;state.flipV=false}
  if(sec[0]==='Composite')state.mode='normal';
  commit()})});
el('rzEiEnabled').addEventListener('change',function(){
 state.enabled=!!el('rzEiEnabled').checked;commit()});
el('rzEiLinkZoom').addEventListener('change',function(){
 state.linkZoom=!!el('rzEiLinkZoom').checked;
 if(state.linkZoom)state.zoomY=state.zoomX;commit()});
el('rzEiFlipH').addEventListener('click',function(){
 state.flipH=!state.flipH;commit()});
el('rzEiFlipV').addEventListener('click',function(){
 state.flipV=!state.flipV;commit()});
el('rzEiMode').addEventListener('change',function(){
 var m=el('rzEiMode').value;
 state.mode=L.MODES.indexOf(m)>=0?m:'normal';commit()});
el('rzEiResetAll').addEventListener('click',function(){
 var keep=state.linkZoom;state=L.defaults();state.linkZoom=keep;
 commit()});
el('rzEiExport').addEventListener('click',function(){
 var txt=JSON.stringify(L.exportObj(state,curKey),null,1);
 var out=el('rzEiOut');out.value=txt;out.style.display='block';
 try{if(typeof Blob!=='undefined'&&window.URL
   &&URL.createObjectURL){
  var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([txt],
   {type:'application/json'}));
  a.download='inspector-'+curKey+'.json';a.click()}}catch(_){}
 el('rzEiStatus').textContent='JSON Inspector للكليب '+curKey
  +' — معاينة فقط، لا يغيّر التصدير تلقائيًا';
 if(typeof show==='function')show('صُدّر JSON Inspector للكليب '
  +curKey)});
/* مزامنة عكسية: منزلقات Inspector القائمة (Photo/Color/Fusion)
   تحدّث هذه الحالة، وhandler القائم يبقى ثم يركّب هذا فوقه */
[['rzPosX','posX'],['rzPosY','posY'],['rzZoom','zoomX'],
 ['rzRot','rotation'],['rzCropL','cropL'],['rzCropR','cropR'],
 ['rzCropT','cropT'],['rzCropB','cropB']].forEach(function(p){
 var e=el(p[0]);if(e)e.addEventListener('input',function(){
  setField(p[1],e.value)})});
var oldReset=el('rzTransformReset');
if(oldReset)oldReset.addEventListener('click',function(){
 ['posX','posY','zoomX','zoomY','rotation','anchorX','anchorY',
  'cropL','cropR','cropT','cropB'].forEach(function(k){
  state[k]=L.FIELDS[k][2]});
 state.flipH=false;state.flipV=false;commit()});
/* خصائص الجرافيك القائمة تُركّب ضربًا/جمعًا لا تُدهس */
['rzGfxOpacity','rzGfxScale','rzGfxRot'].forEach(function(id){
 var e=el(id);if(e)e.addEventListener('input',apply)});
var gfxReset=el('rzGfxReset');
if(gfxReset)gfxReset.addEventListener('click',apply);
window.__rzEditInspectorState=function(){
 return {clip:curKey,state:JSON.parse(JSON.stringify(state)),
  status:el('rzEiStatus').textContent,
  clipLabel:el('rzEiClip').textContent}};
commit();
setInterval(function(){
 var k=clipKey();
 if(k!==curKey){states[curKey]=state;curKey=k;
  state=L.normalize(states[curKey]);commit();return}
 var vid=el('vid');if(!vid)return;
 if(vid.style.transform!==L.transformOf(state,gfxVals())
  ||vid.style.clipPath!==L.clipOf(state,ellipseOn()))apply()},500);
})();
