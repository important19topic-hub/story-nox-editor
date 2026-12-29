
/* __PHOTO_DEVELOP_PRO__ Photo Develop Pro للمعاينة */
(function(){
"use strict";
var PhotoDevelopLogic={
 FIELDS:{temperature:[-100,100,0],tint:[-100,100,0],
  exposure:[-100,100,0],contrast:[-100,100,0],
  highlights:[-100,100,0],shadows:[-100,100,0],
  whites:[-100,100,0],blacks:[-100,100,0],
  vibrance:[-100,100,0],saturation:[-100,100,0],
  clarity:[-100,100,0],sharpness:[-50,100,0]},
 SECTIONS:{wb:['temperature','tint'],
  tone:['exposure','contrast','highlights','shadows',
   'whites','blacks'],
  presence:['vibrance','saturation','clarity','sharpness']},
 PRESETS:{
  neutral:{},
  horror:{temperature:-18,tint:6,exposure:-22,contrast:34,
   highlights:-28,shadows:-34,whites:-12,blacks:-30,
   vibrance:-24,saturation:-18,clarity:26,sharpness:30},
  warm:{temperature:26,tint:4,exposure:6,contrast:12,
   highlights:-14,shadows:16,whites:8,blacks:-8,
   vibrance:18,saturation:6,clarity:8,sharpness:18},
  mono:{temperature:0,tint:0,exposure:2,contrast:28,
   highlights:-10,shadows:-12,whites:14,blacks:-22,
   vibrance:0,saturation:-100,clarity:20,sharpness:24},
  faded:{temperature:8,tint:-4,exposure:10,contrast:-26,
   highlights:-20,shadows:30,whites:-24,blacks:34,
   vibrance:-16,saturation:-22,clarity:-12,sharpness:6},
  vivid:{temperature:6,tint:0,exposure:8,contrast:18,
   highlights:-16,shadows:12,whites:10,blacks:-14,
   vibrance:42,saturation:24,clarity:16,sharpness:34}},
 r4:function(v){return Math.round(v*10000)/10000},
 clamp:function(v,lo,hi){v=parseFloat(v);
  if(!isFinite(v))return 0;
  return Math.min(hi,Math.max(lo,v))},
 clampField:function(key,v){var f=PhotoDevelopLogic.FIELDS[key];
  if(!f)return 0;
  return Math.round(PhotoDevelopLogic.clamp(v,f[0],f[1]))},
 defaults:function(){var o={enabled:true,preset:''};
  Object.keys(PhotoDevelopLogic.FIELDS).forEach(function(k){
   o[k]=PhotoDevelopLogic.FIELDS[k][2]});return o},
 normalize:function(saved){var L=PhotoDevelopLogic,
   o=L.defaults();saved=saved||{};
  Object.keys(L.FIELDS).forEach(function(k){
   if(saved[k]!==undefined)o[k]=L.clampField(k,saved[k])});
  o.enabled=saved.enabled!==false;
  o.preset=(typeof saved.preset==='string'
   &&L.PRESETS[saved.preset])?saved.preset:'';
  return o},
 isNeutral:function(st){var s=PhotoDevelopLogic.normalize(st);
  return Object.keys(PhotoDevelopLogic.FIELDS).every(
   function(k){return s[k]===PhotoDevelopLogic.FIELDS[k][2]})},
 preset:function(name){var L=PhotoDevelopLogic,
   base=L.defaults();
  if(!L.PRESETS[name])return base;
  Object.keys(L.PRESETS[name]).forEach(function(k){
   base[k]=L.clampField(k,L.PRESETS[name][k])});
  base.preset=name;return base},
 /* منحنى Tone واحد: تعريض EV ثم تباين ثم أوزان إضاءات/ظلال
    وبياض/سواد ووضوح وسطي — كلها ملجومة 0..1 */
 toneValue:function(x,st){var L=PhotoDevelopLogic,
   s=L.normalize(st);
  x=L.clamp(x,0,1);
  x=x*Math.pow(2,s.exposure/50);
  x=(x-0.5)*(1+s.contrast/100)+0.5;
  var hw=Math.pow(Math.max(0,(x-0.5)*2),2);
  var sw=Math.pow(Math.max(0,(0.5-x)*2),2);
  x+=s.highlights/100*0.25*hw;
  x+=s.shadows/100*0.25*sw;
  x+=s.whites/100*0.15*Math.pow(L.clamp(x,0,1),3);
  x+=s.blacks/100*0.15*Math.pow(1-L.clamp(x,0,1),3);
  x+=s.clarity/100*0.35*(L.clamp(x,0,1)-0.5)
   *Math.sin(Math.PI*L.clamp(x,0,1));
  return L.r4(L.clamp(x,0,1))},
 toneLut:function(st,size){size=size||17;var out=[],i;
  for(i=0;i<size;i++)
   out.push(PhotoDevelopLogic.toneValue(i/(size-1),st));
  return out},
 /* مصفوفة White Balance: حرارة ترفع R وتخفض B، وصبغة ترفع
    الماجنتا (R/B) مقابل الأخضر */
 wbMatrix:function(st){var L=PhotoDevelopLogic,
   s=L.normalize(st),t=s.temperature,n=s.tint;
  var r=L.r4(1+t*0.002+n*0.00075),
   g=L.r4(1+t*0.0005-n*0.0015),
   b=L.r4(1-t*0.002+n*0.00075);
  return [r,0,0,0,0,0,g,0,0,0,0,0,b,0,0,0,0,0,1,0]},
 /* Vibrance تقريب معلن: نصف وزن التشبع العام */
 satValue:function(st){var L=PhotoDevelopLogic,
   s=L.normalize(st);
  return L.r4(L.clamp(1+s.saturation/100+s.vibrance/200,0,3))},
 kernel:function(st){var L=PhotoDevelopLogic,
   s=L.normalize(st),k=L.r4(s.sharpness/100*0.8);
  return [0,-k,0,-k,L.r4(1+4*k),-k,0,-k,0]},
 stripOwn:function(base){
  return (base||'').replace(
   /\s*url\(#rzPhotoDevelopFilter\)/g,'').trim()},
 filterValue:function(base,st,active){var L=PhotoDevelopLogic,
   s=L.normalize(st);base=L.stripOwn(base);
  if(active===false||!s.enabled||L.isNeutral(s))return base;
  return (base?base+' ':'')+'url(#rzPhotoDevelopFilter)'},
 summary:function(st){var L=PhotoDevelopLogic,
   s=L.normalize(st);
  if(!s.enabled)return 'develop BYPASS';
  if(L.isNeutral(s))return 'develop neutral';
  return 'develop'+(s.preset?' '+s.preset:'')
   +' EV '+(s.exposure>0?'+':'')+s.exposure
   +' Con '+(s.contrast>0?'+':'')+s.contrast
   +' Temp '+(s.temperature>0?'+':'')+s.temperature
   +' Sat '+(s.saturation>0?'+':'')+s.saturation
   +' Sharp '+s.sharpness},
 exportObj:function(st,clipId){var L=PhotoDevelopLogic,
   s=L.normalize(st),fields={};
  Object.keys(L.FIELDS).forEach(function(k){fields[k]=s[k]});
  return {tool:'Story Nox Photo Develop',version:1,
   clip:clipId||'program',previewOnly:true,
   enabled:s.enabled,preset:s.preset,fields:fields,
   toneLut:L.toneLut(s,17),wbMatrix:L.wbMatrix(s),
   saturation:L.satValue(s),kernel:L.kernel(s),
   note:'تطوير معاينة محفوظ محليًا؛ لا يغيّر التصدير تلقائيًا'}}};
window.__rzPhotoDevelopLogic=PhotoDevelopLogic;
function el(id){return document.getElementById(id)}
var L=PhotoDevelopLogic,LS='storynox.photoDevelop.v1',
 CLIP='storynox.photoDevelop.clipboard.v1';
var host=el('rzPhotoPanel'),vid=el('vid');
if(!host||!vid)return;
var ROWS=[['White Balance','wb',[['temperature','Temperature'],
   ['tint','Tint']]],
 ['Tone','tone',[['exposure','Exposure'],
   ['contrast','Contrast'],['highlights','Highlights'],
   ['shadows','Shadows'],['whites','Whites'],
   ['blacks','Blacks']]],
 ['Presence','presence',[['vibrance','Vibrance'],
   ['saturation','Saturation'],['clarity','Clarity'],
   ['sharpness','Sharpness']]]];
function rowHtml(r){var f=L.FIELDS[r[0]];
 return '<div class="rzPdRow"><label for="rzPd_'+r[0]+'">'+r[1]
  +'</label><input type="range" id="rzPd_'+r[0]+'" min="'+f[0]
  +'" max="'+f[1]+'" step="1"><input type="number" id="rzPdNum_'
  +r[0]+'" min="'+f[0]+'" max="'+f[1]+'" step="1" '
  +'aria-label="'+r[1]+' قيمة رقمية"><button type="button" '
  +'class="rzPdReset" id="rzPdReset_'+r[0]+'" title="تصفير '
  +r[1]+'" aria-label="تصفير '+r[1]+'">↺</button></div>'}
var pro=document.createElement('div');pro.id='rzPhotoDevelopPro';
pro.innerHTML='<b>Photo Develop — تطوير الصورة والغلاف</b>'
 +'<small>تطوير بروح Lightroom/DaVinci للكليب المحدد: منزلق '
 +'وحقل رقمي وتصفير لكل قيمة، وPresets، ومقارنة Before/After، '
 +'وحالة مستقلة لكل كليب محفوظة محليًا.</small>'
 +'<div id="rzPdClip"></div>'
 +'<div class="rzPdBar"><label><input type="checkbox" '
 +'id="rzPdEnabled"> تفعيل التطوير (Bypass عند الإلغاء)</label></div>'
 +'<div class="rzPdBar" role="group" aria-label="Presets التطوير">'
 +[['neutral','محايد'],['horror','رعب Story Nox'],
   ['warm','سينمائي دافئ'],['mono','أبيض وأسود'],
   ['faded','باهت'],['vivid','حيوي']].map(function(p){
   return '<button type="button" class="alt" '
    +'data-rz-pd-preset="'+p[0]+'" aria-pressed="false">'
    +p[1]+'</button>'}).join('')+'</div>'
 +ROWS.map(function(sec){
   return '<div class="rzPdHead"><b>'+sec[0]+'</b>'
    +'<button type="button" id="rzPdResetSec_'+sec[1]+'">'
    +'تصفير القسم</button></div>'
    +sec[2].map(rowHtml).join('')}).join('')
 +'<div class="rzPdHead"><b>Before / After</b></div>'
 +'<div class="rzPdBar"><button type="button" id="rzPdHold">'
 +'اضغط مطولًا: Before</button>'
 +'<button type="button" id="rzPdBefore" aria-pressed="false">'
 +'Before ثابت</button>'
 +'<button type="button" id="rzPdSplitBtn" aria-pressed="false">'
 +'Split مقارنة</button></div>'
 +'<div class="rzPdRow"><label for="rzPdSplit">Split %</label>'
 +'<input type="range" id="rzPdSplit" min="5" max="95" step="1" '
 +'value="50" aria-label="موضع خط المقارنة المنقسمة"></div>'
 +'<div class="rzPdBar"><button type="button" id="rzPdCopy">'
 +'نسخ الإعدادات</button>'
 +'<button type="button" id="rzPdPaste">لصق على هذا الكليب</button>'
 +'<button type="button" id="rzPdExport">تصدير JSON</button>'
 +'<button type="button" id="rzPdResetAll">تصفير الكل</button></div>'
 +'<textarea id="rzPdOut" readonly '
 +'aria-label="JSON المصدّر من Photo Develop"></textarea>'
 +'<div id="rzPdStatus" aria-live="polite"></div>'
 +'<div id="rzPdNote">الحد المعلن: معاينة Program حية فقط — '
 +'لا تغيّر التصدير تلقائيًا، وJSON للمراجعة والتطبيق اليدوي. '
 +'التقاط PNG القائم أعلى هذا البانل يرسم الفريم الخام فلا '
 +'يشمل التطوير. Vibrance تقريب تشبع أخف عام لا انتقائي. '
 +'Split يرسم الفريم الحالي بفلتر ما قبل التطوير (يسار الخط '
 +'Before ويمينه After) ولا يتبع Transform/Crop.</div>';
host.appendChild(pro);
/* فلتر SVG فعلي: WB ثم تشبع ثم Tone LUT ثم حدة */
var svgHost=document.createElement('div');
svgHost.setAttribute('aria-hidden','true');
svgHost.style.cssText='position:absolute;width:0;height:0';
svgHost.innerHTML='<svg width="0" height="0"><defs>'
 +'<filter id="rzPhotoDevelopFilter" '
 +'color-interpolation-filters="sRGB">'
 +'<feColorMatrix id="rzPdWb" type="matrix"/>'
 +'<feColorMatrix id="rzPdSat" type="saturate"/>'
 +'<feComponentTransfer>'
 +['R','G','B'].map(function(ch){
   return '<feFunc'+ch+' id="rzPdFunc'+ch+'" type="table"/>'
  }).join('')
 +'</feComponentTransfer>'
 +'<feConvolveMatrix id="rzPdSharp" order="3" '
 +'preserveAlpha="true" edgeMode="duplicate"/>'
 +'</filter></defs></svg>';
if(document.body)document.body.appendChild(svgHost);
/* كانفس Before لSplit فوق المعاينة بلا حجب التحكم */
var wrap=el('previewWrap');
var beforeCanvas=document.createElement('canvas');
beforeCanvas.id='rzPdBeforeCanvas';
beforeCanvas.setAttribute('aria-hidden','true');
var splitLine=document.createElement('div');
splitLine.id='rzPdSplitLine';
splitLine.setAttribute('aria-hidden','true');
var splitTag=document.createElement('div');
splitTag.id='rzPdSplitTag';splitTag.textContent='BEFORE';
if(wrap){wrap.appendChild(beforeCanvas);
 wrap.appendChild(splitLine);wrap.appendChild(splitTag)}
var states={};
try{var saved=JSON.parse(localStorage.getItem(LS)||'null');
 if(saved&&saved.states)states=saved.states}catch(_){}
function clipKey(){return (typeof SEL!=='undefined'&&SEL&&SEL.id)
 ?String(SEL.id):'program'}
var curKey=clipKey();
var state=L.normalize(states[curKey]);
var compare={mode:'after',split:50,hold:false};
var clipboard=null;
try{clipboard=JSON.parse(localStorage.getItem(CLIP)||'null')}
catch(_){}
function save(){states[curKey]=state;
 try{localStorage.setItem(LS,JSON.stringify({states:states}))}
 catch(_){}}
function drawBefore(){
 if(!beforeCanvas.getContext||!vid.videoWidth)return;
 var w=640,h=Math.max(2,Math.round(
  640*vid.videoHeight/vid.videoWidth));
 if(beforeCanvas.width!==w)beforeCanvas.width=w;
 if(beforeCanvas.height!==h)beforeCanvas.height=h;
 try{var x=beforeCanvas.getContext('2d');
  x.filter=L.stripOwn(vid.style.filter||'')||'none';
  x.drawImage(vid,0,0,w,h)}catch(_){}}
function apply(){
 var wb=el('rzPdWb'),sat=el('rzPdSat'),sharp=el('rzPdSharp');
 if(wb)wb.setAttribute('values',L.wbMatrix(state).join(' '));
 if(sat)sat.setAttribute('values',String(L.satValue(state)));
 var lut=L.toneLut(state,17).join(' ');
 ['R','G','B'].forEach(function(ch){
  var f=el('rzPdFunc'+ch);
  if(f)f.setAttribute('tableValues',lut)});
 if(sharp)sharp.setAttribute('kernelMatrix',
  L.kernel(state).join(' '));
 /* لا نلمس transform/opacity/clipPath: Edit Inspector وCrop
    وPower Window تبقى كما هي، وقطعتنا تُعاد فوق الباقي */
 var active=compare.mode!=='before'&&!compare.hold;
 var vs=vid.style;
 vs.filter=L.filterValue(vs.filter||'',state,active);
 var splitOn=compare.mode==='split';
 beforeCanvas.style.display=splitOn?'block':'none';
 splitLine.style.display=splitOn?'block':'none';
 splitTag.style.display=splitOn?'block':'none';
 if(splitOn){
  beforeCanvas.style.clipPath='inset(0 '
   +(100-compare.split)+'% 0 0)';
  splitLine.style.left=compare.split+'%';
  drawBefore()}
 el('rzPdStatus').textContent=L.summary(state)
  +(compare.hold?' | BEFORE (hold)'
   :compare.mode==='before'?' | BEFORE'
   :splitOn?' | SPLIT '+compare.split+'%':' | AFTER')}
function renderRow(key){var s=el('rzPd_'+key),n=el('rzPdNum_'+key);
 if(s)s.value=state[key];if(n)n.value=state[key]}
function renderAll(){Object.keys(L.FIELDS).forEach(renderRow);
 el('rzPdEnabled').checked=state.enabled;
 el('rzPdClip').textContent='Clip: '+curKey;
 el('rzPdBefore').setAttribute('aria-pressed',
  compare.mode==='before'?'true':'false');
 el('rzPdSplitBtn').setAttribute('aria-pressed',
  compare.mode==='split'?'true':'false');
 var sp=el('rzPdSplit');if(sp)sp.value=compare.split;
 if(pro.querySelectorAll)
  pro.querySelectorAll('[data-rz-pd-preset]').forEach(
   function(b){b.setAttribute('aria-pressed',
    b.getAttribute('data-rz-pd-preset')===state.preset
     ?'true':'false')})}
function commit(){renderAll();apply();save()}
function setField(key,val){state[key]=L.clampField(key,val);
 state.preset='';commit()}
Object.keys(L.FIELDS).forEach(function(key){
 ['rzPd_'+key,'rzPdNum_'+key].forEach(function(id){
  var e=el(id);if(e)e.addEventListener('input',function(){
   setField(key,e.value)})});
 var r=el('rzPdReset_'+key);
 if(r)r.addEventListener('click',function(){
  setField(key,L.FIELDS[key][2])})});
ROWS.forEach(function(sec){
 var b=el('rzPdResetSec_'+sec[1]);
 if(b)b.addEventListener('click',function(){
  sec[2].forEach(function(r){
   state[r[0]]=L.FIELDS[r[0]][2]});
  state.preset='';commit()})});
if(pro.querySelectorAll)
 pro.querySelectorAll('[data-rz-pd-preset]').forEach(
  function(b){b.addEventListener('click',function(){
   var keep=state.enabled;
   state=L.preset(b.getAttribute('data-rz-pd-preset'));
   state.enabled=keep;commit()})});
el('rzPdEnabled').addEventListener('change',function(){
 state.enabled=!!el('rzPdEnabled').checked;commit()});
var holdBtn=el('rzPdHold');
function holdOn(ev){compare.hold=true;apply();
 if(ev&&ev.preventDefault)ev.preventDefault()}
function holdOff(){if(compare.hold){compare.hold=false;apply()}}
holdBtn.addEventListener('pointerdown',holdOn);
holdBtn.addEventListener('pointerup',holdOff);
holdBtn.addEventListener('pointerleave',holdOff);
holdBtn.addEventListener('pointercancel',holdOff);
holdBtn.addEventListener('keydown',function(ev){
 if(ev.key===' '||ev.key==='Enter')holdOn(ev)});
holdBtn.addEventListener('keyup',holdOff);
holdBtn.addEventListener('blur',holdOff);
el('rzPdBefore').addEventListener('click',function(){
 compare.mode=compare.mode==='before'?'after':'before';
 renderAll();apply()});
el('rzPdSplitBtn').addEventListener('click',function(){
 compare.mode=compare.mode==='split'?'after':'split';
 renderAll();apply()});
el('rzPdSplit').addEventListener('input',function(){
 compare.split=Math.round(L.clamp(el('rzPdSplit').value,5,95));
 if(compare.mode!=='split')compare.mode='split';
 renderAll();apply()});
el('rzPdCopy').addEventListener('click',function(){
 clipboard=L.normalize(state);
 try{localStorage.setItem(CLIP,JSON.stringify(clipboard))}
 catch(_){}
 el('rzPdStatus').textContent='copied develop settings from '
  +curKey+' — الصقها على كليب آخر';
 if(typeof show==='function')
  show('نُسخت إعدادات التطوير من '+curKey)});
el('rzPdPaste').addEventListener('click',function(){
 if(!clipboard){
  el('rzPdStatus').textContent='no copied develop settings yet';
  return}
 state=L.normalize(clipboard);commit();
 el('rzPdStatus').textContent='pasted develop settings on '
  +curKey+' | '+L.summary(state)});
el('rzPdResetAll').addEventListener('click',function(){
 state=L.defaults();commit()});
el('rzPdExport').addEventListener('click',function(){
 var txt=JSON.stringify(L.exportObj(state,curKey),null,1);
 var out=el('rzPdOut');out.value=txt;
 out.style.display='block';
 try{if(typeof Blob!=='undefined'&&window.URL
   &&URL.createObjectURL){
  var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([txt],
   {type:'application/json'}));
  a.download='photo-develop-'+curKey+'.json';a.click()}}catch(_){}
 el('rzPdStatus').textContent='JSON Photo Develop للكليب '
  +curKey+' — معاينة فقط، لا يغيّر التصدير تلقائيًا';
 if(typeof show==='function')
  show('صُدّر JSON Photo Develop للكليب '+curKey)});
/* إعادة إلحاق قطعتنا بعد handlers التلوين/Curves/Fusion القائمة
   (مسجلة قبلنا فتعمل أولًا ثم نركّب فوقها بلا دهس) */
['input','click','pointerup','keyup'].forEach(function(type){
 document.addEventListener(type,function(){
  setTimeout(apply,0)})});
window.__rzPhotoDevelopState=function(){
 return {clip:curKey,state:JSON.parse(JSON.stringify(state)),
  compare:{mode:compare.mode,split:compare.split,
   hold:compare.hold},
  filter:vid.style.filter||'',
  splitDisplay:beforeCanvas.style.display||'',
  splitClip:beforeCanvas.style.clipPath||'',
  status:el('rzPdStatus').textContent,
  clipLabel:el('rzPdClip').textContent}};
commit();
setInterval(function(){
 var k=clipKey();
 if(k!==curKey){states[curKey]=state;curKey=k;
  state=L.normalize(states[curKey]);commit();return}
 if(compare.mode==='split')drawBefore()},500);
})();
