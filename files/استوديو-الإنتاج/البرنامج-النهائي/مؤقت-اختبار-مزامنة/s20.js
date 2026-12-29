
/* __FAIRLIGHT_MIXER__ Mixer Fairlight: A1/A2/Main فعلي في المعاينة */
(function(){
"use strict";
var FairlightMixerLogic={
 CHANNELS:['A1','A2','MAIN'],MIN_DB:-60,MAX_DB:12,
 clampDb:function(v){v=parseFloat(v);if(!isFinite(v))return 0;
  return Math.min(12,Math.max(-60,Math.round(v*10)/10))},
 clampPan:function(v){v=parseFloat(v);if(!isFinite(v))return 0;
  return Math.min(100,Math.max(-100,Math.round(v)))},
 dbToGain:function(db){db=FairlightMixerLogic.clampDb(db);
  if(db<=-59.95)return 0;
  return Math.round(Math.pow(10,db/20)*10000)/10000},
 gainToDb:function(g){g=parseFloat(g);
  if(!isFinite(g)||g<=0.001)return -60;
  return FairlightMixerLogic.clampDb(20*Math.log10(g))},
 defaults:function(){return {
  A1:{db:0,pan:0,mute:false,solo:false},
  A2:{db:0,pan:0,mute:false,solo:false},
  MAIN:{db:0,pan:0,mute:false,solo:false}}},
 normalizeChannel:function(c){c=c||{};return {
  db:FairlightMixerLogic.clampDb(c.db),
  pan:FairlightMixerLogic.clampPan(c.pan),
  mute:!!c.mute,solo:!!c.solo}},
 normalize:function(saved){var d=FairlightMixerLogic.defaults(),
   out={},i,id;saved=saved||{};
  for(i=0;i<3;i++){id=FairlightMixerLogic.CHANNELS[i];
   out[id]=FairlightMixerLogic.normalizeChannel(
    saved[id]||d[id])}
  out.MAIN.solo=false;return out},
 anySolo:function(st){return !!(st&&(st.A1.solo||st.A2.solo))},
 isAudible:function(st,id){if(!st||!st[id])return false;
  if(id==='MAIN')return !st.MAIN.mute;
  if(st[id].mute)return false;
  return !FairlightMixerLogic.anySolo(st)||!!st[id].solo},
 /* مستوى المعاينة الكلي من مصدر مخلوط واحد: تقريب قدرة
    sqrt((gA1²+gA2²)/2) للقنوات المسموعة × كسب Main، وPan
    مرجّح بمربع الكسب + Pan الرئيسي، ملجومًا إلى [-1,1] */
 effective:function(st){st=FairlightMixerLogic.normalize(st);
  var ids=['A1','A2'].filter(function(id){
   return FairlightMixerLogic.isAudible(st,id)});
  if(st.MAIN.mute||!ids.length)
   return {gain:0,pan:0,audible:ids};
  var sumSq=0,panW=0;
  ids.forEach(function(id){
   var g=FairlightMixerLogic.dbToGain(st[id].db);
   sumSq+=g*g;panW+=(st[id].pan/100)*g*g});
  var gain=Math.sqrt(sumSq/2)
   *FairlightMixerLogic.dbToGain(st.MAIN.db);
  var pan=(sumSq>0?panW/sumSq:0)+st.MAIN.pan/100;
  return {gain:Math.round(gain*10000)/10000,
   pan:Math.round(Math.min(1,Math.max(-1,pan))*10000)/10000,
   audible:ids}},
 peakAt:function(peaks,t,dur){
  if(!peaks||!peaks.length||!dur||dur<=0)return 0;
  var i=Math.min(peaks.length-1,Math.max(0,
   Math.floor(Math.max(0,t||0)/dur*peaks.length)));
  var v=parseFloat(peaks[i]);if(!isFinite(v))return 0;
  return Math.min(1,Math.max(0,v))},
 channelLevel:function(st,id,peak){
  st=FairlightMixerLogic.normalize(st);
  if(id==='MAIN')
   return Math.round(peak
    *FairlightMixerLogic.effective(st).gain*10000)/10000;
  if(!FairlightMixerLogic.isAudible(st,id)||st.MAIN.mute)return 0;
  return Math.round(peak
   *FairlightMixerLogic.dbToGain(st[id].db)*10000)/10000},
 levelDb:function(level){level=parseFloat(level);
  if(!isFinite(level)||level<=0.001)return -60;
  return Math.round(20*Math.log10(level)*10)/10},
 meterFrac:function(level){
  var db=FairlightMixerLogic.levelDb(level);
  return Math.round(Math.min(1,Math.max(0,(db+60)/72))*10000)
   /10000},
 fmtDb:function(db){db=FairlightMixerLogic.clampDb(db);
  if(db<=-59.95)return '-∞ dB';
  return (db>0?'+':'')+db.toFixed(1)+' dB'},
 panLabel:function(pan){pan=FairlightMixerLogic.clampPan(pan);
  if(!pan)return 'C';
  return (pan<0?'L':'R')+Math.abs(pan)}
};
window.__rzFairlightMixer=FairlightMixerLogic;
function el(id){return document.getElementById(id)}
var L=FairlightMixerLogic,LS='storynox.fairlightMixer.v1';
var panel=el('rzMixerSoon'),vid=el('vid');
if(!panel||!vid)return;
var mixer=panel.querySelector('.rzMixer');
if(!mixer)return;
var saved=null;
try{saved=JSON.parse(localStorage.getItem(LS)||'null')}catch(_){}
var state=L.normalize(saved);
var DEFS=[['A1','A1','راوي'],['A2','A2','مؤثرات'],
 ['MAIN','Main','Bus رئيسي']];
mixer.className='rzMixer rzMixerPro';
mixer.setAttribute('role','group');
mixer.setAttribute('aria-label',
 'Mixer Fairlight: قناتا A1 وA2 وBus رئيسي');
mixer.innerHTML=DEFS.map(function(d){
 var id=d[0],main=id==='MAIN';
 return '<div class="rzStripPro'+(main?' main':'')
  +'" data-rz-mix-ch="'+id+'"><b>'+d[1]+'</b><small>'+d[2]
  +'</small>'
  +'<div class="rzPanRow"><span>L</span>'
  +'<input type="range" class="rzPanCtl" id="rzMix'+id+'Pan" '
  +'min="-100" max="100" step="1" value="0" '
  +'aria-label="Pan قناة '+d[1]+' (نقر مزدوج للمركز)">'
  +'<span>R</span></div>'
  +'<div class="rzPanVal" id="rzMix'+id+'PanVal">C</div>'
  +'<div class="rzMsRow">'
  +'<button type="button" class="rzMuteBtn" id="rzMix'+id
  +'Mute" aria-pressed="false" title="Mute قناة '+d[1]
  +' في المعاينة">M</button>'
  +(main?'':'<button type="button" class="rzSoloBtn" '
   +'id="rzMix'+id+'Solo" aria-pressed="false" '
   +'title="Solo قناة '+d[1]+': يكتم غيرها في المعاينة">S</button>')
  +'</div>'
  +'<div class="rzFaderRow">'
  +'<div class="rzScale" aria-hidden="true"><span>+12</span>'
  +'<span>0</span><span>-12</span><span>-24</span>'
  +'<span>-48</span><span>-∞</span></div>'
  +'<input type="range" class="rzFaderCtl" id="rzMix'+id
  +'Fader" min="-60" max="12" step="0.1" value="0" '
  +'aria-label="Fader قناة '+d[1]+' بالديسيبل '
  +'(نقر مزدوج للصفر)">'
  +'<div class="rzMeterPro" id="rzMix'+id+'Meter" '
  +'title="عداد مستوى '+d[1]
  +' من قمم الموجة عند المؤشر — نقر لتصفير القمة">'
  +'<div class="rzMeterFillPro" id="rzMix'+id+'Fill"></div></div>'
  +'</div>'
  +'<div class="rzDbRow"><input type="number" class="rzDbCtl" '
  +'id="rzMix'+id+'Db" min="-60" max="12" step="0.1" value="0" '
  +'aria-label="قيمة dB قناة '+d[1]+' قابلة للتحرير">'
  +'<span>dB</span></div>'
  +'<div class="rzPeakDb" id="rzMix'+id+'Peak">-∞ dB</div>'
  +'</div>'}).join('');
var note=document.createElement('div');
note.id='rzMixerNote';
note.textContent='حدّ المعاينة: الصوت مصدر واحد مخلوط، فلا عزل '
 +'stems فعليًا بين A1/A2؛ Fader وMute/Solo وPan تُطبَّق فعليًا '
 +'على مستوى معاينة Program الكلي فقط (Solo يكتم غيره حسابيًا '
 +'في المستوى والعداد) ولا تغيّر التصدير. العداد من قمم الموجة '
 +'المخلوطة عند المؤشر × كسب القناة.';
mixer.after(note);
var status=document.createElement('div');
status.id='rzMixerStatus';status.setAttribute('aria-live','polite');
note.after(status);
var resetBtn=document.createElement('button');
resetBtn.type='button';resetBtn.id='rzMixerReset';
resetBtn.className='alt';
resetBtn.textContent='إعادة ضبط الميكسر (0 dB / مركز / بلا كتم)';
status.after(resetBtn);
function save(){try{localStorage.setItem(LS,
 JSON.stringify(state))}catch(_){}}
/* WebAudio فعلي عند أول تفاعل: Gain + StereoPanner على Program */
var actx=null,gainNode=null,panNode=null,audioFailed=false;
function ensureAudio(){
 if(actx){if(actx.resume)actx.resume();return true}
 if(audioFailed)return false;
 try{
  var AC=window.AudioContext||window.webkitAudioContext;
  if(!AC)throw new Error('no-webaudio');
  actx=new AC();
  var src=actx.createMediaElementSource(vid);
  gainNode=actx.createGain();
  src.connect(gainNode);
  if(window.__rzFairlightInsertChain)
   try{window.__rzFairlightInsertChain(actx,src,gainNode)}
   catch(_){}
  if(actx.createStereoPanner){
   panNode=actx.createStereoPanner();
   gainNode.connect(panNode);panNode.connect(actx.destination)}
  else gainNode.connect(actx.destination);
  if(actx.resume)actx.resume();
  return true}catch(_){
  actx=null;gainNode=null;panNode=null;audioFailed=true;
  return false}}
window.__rzFairlightEnsureAudio=ensureAudio;
function applyAudio(){
 var eff=L.effective(state);
 if(actx&&gainNode){
  var t=actx.currentTime||0;
  if(gainNode.gain.setTargetAtTime)
   gainNode.gain.setTargetAtTime(eff.gain,t,0.02);
  else gainNode.gain.value=eff.gain;
  if(panNode){
   if(panNode.pan.setTargetAtTime)
    panNode.pan.setTargetAtTime(eff.pan,t,0.02);
   else panNode.pan.value=eff.pan}
  vid.muted=false;vid.volume=1;
  status.textContent='معاينة WebAudio فعلي: كسب '
   +L.fmtDb(L.gainToDb(eff.gain))+' • Pan '
   +L.panLabel(Math.round(eff.pan*100))
   +(panNode?'':' (بلا StereoPanner: Pan محفوظ بلا تطبيق)')
   +' • مسموع: '+(eff.audible.join('+')||'لا شيء');
 }else{
  vid.muted=eff.gain<=0.0001;
  vid.volume=Math.min(1,eff.gain);
  status.textContent=(audioFailed
   ?'WebAudio غير متاح هنا: كسب احتياطي عبر volume '
    +'(حتى 0 dB) وPan محفوظ بلا تطبيق'
   :'كسب معاينة عبر volume؛ أول تفاعل مع الميكسر يفعّل '
    +'WebAudio للكسب فوق 0 dB وPan الفعلي')
   +' • مسموع: '+(eff.audible.join('+')||'لا شيء');
 }
 var vol=el('rzVolume');
 if(vol)vol.value=String(Math.min(100,Math.round(
  100*L.dbToGain(state.MAIN.db))));
 return eff}
function syncUI(){
 DEFS.forEach(function(d){var id=d[0],c=state[id];
  el('rzMix'+id+'Fader').value=String(c.db);
  el('rzMix'+id+'Db').value=String(c.db);
  el('rzMix'+id+'Pan').value=String(c.pan);
  el('rzMix'+id+'PanVal').textContent=L.panLabel(c.pan);
  el('rzMix'+id+'Mute').setAttribute('aria-pressed',
   c.mute?'true':'false');
  var solo=el('rzMix'+id+'Solo');
  if(solo)solo.setAttribute('aria-pressed',
   c.solo?'true':'false');
  var strip=mixer.querySelector(
   '[data-rz-mix-ch="'+id+'"]');
  if(strip)strip.classList.toggle('silenced',
   id==='MAIN'?c.mute:!L.isAudible(state,id)||state.MAIN.mute);
 })}
function commit(){state=L.normalize(state);syncUI();save();
 applyAudio()}
DEFS.forEach(function(d){var id=d[0];
 var fader=el('rzMix'+id+'Fader'),dbIn=el('rzMix'+id+'Db'),
  pan=el('rzMix'+id+'Pan'),mute=el('rzMix'+id+'Mute'),
  solo=el('rzMix'+id+'Solo'),meter=el('rzMix'+id+'Meter');
 fader.addEventListener('input',function(){
  ensureAudio();state[id].db=L.clampDb(fader.value);commit()});
 fader.addEventListener('dblclick',function(){
  ensureAudio();state[id].db=0;commit()});
 dbIn.addEventListener('change',function(){
  ensureAudio();
  if(dbIn.value===''||!isFinite(parseFloat(dbIn.value))){
   dbIn.value=String(state[id].db);return}
  state[id].db=L.clampDb(dbIn.value);commit()});
 dbIn.addEventListener('keydown',function(e){
  if(e.key==='Enter')dbIn.blur()});
 pan.addEventListener('input',function(){
  ensureAudio();state[id].pan=L.clampPan(pan.value);commit()});
 pan.addEventListener('dblclick',function(){
  ensureAudio();state[id].pan=0;commit()});
 mute.addEventListener('click',function(){
  ensureAudio();state[id].mute=!state[id].mute;commit()});
 if(solo)solo.addEventListener('click',function(){
  ensureAudio();state[id].solo=!state[id].solo;commit()});
 meter.addEventListener('click',function(){
  shown[id]=0;peakHold[id]=0;drawMeters(true)});
});
resetBtn.addEventListener('click',function(){
 ensureAudio();state=L.defaults();commit()});
/* مزامنة أدوات Fairlight القائمة: منزلق المستوى = Main،
   وزر الكتم = Mute الرئيسي (handlers القائمة تعمل ثم نعيد التطبيق) */
var volEl=el('rzVolume');
if(volEl)volEl.addEventListener('input',function(){
 ensureAudio();
 state.MAIN.db=L.gainToDb((parseFloat(volEl.value)||0)/100);
 commit()});
var muteEl=el('rzMute');
if(muteEl)muteEl.addEventListener('click',function(){
 ensureAudio();state.MAIN.mute=!state.MAIN.mute;commit()});
/* عدادات حية: قمم الموجة القائمة عند موضع المؤشر الحالي */
var peaks=(window.__EMBEDDED_WAVE__||{}).peaks||[];
var waveDur=(window.__EMBEDDED_WAVE__||{}).duration||0;
if(!peaks.length&&typeof fetch==='function'
   &&window.location&&/^https?:$/.test(window.location.protocol))
 fetch('/api/waveform').then(function(r){return r.json()})
  .then(function(w){peaks=w.peaks||[];
   waveDur=w.duration||waveDur}).catch(function(){});
var shown={A1:0,A2:0,MAIN:0},peakHold={A1:0,A2:0,MAIN:0};
function drawMeters(force){
 var dur=(typeof TL!=='undefined'&&TL&&TL.duration)
  ||vid.duration||waveDur||0;
 var t=vid.src?(vid.currentTime||0)
  :(typeof window.__playT==='number'?window.__playT:0);
 var peak=L.peakAt(peaks,t,dur);
 DEFS.forEach(function(d){var id=d[0];
  var target=L.channelLevel(state,id,peak);
  shown[id]=force?target:(target>shown[id]?target
   :Math.max(target,shown[id]*0.88));
  if(shown[id]>peakHold[id])peakHold[id]=shown[id];
  var fill=el('rzMix'+id+'Fill');
  if(fill)fill.style.height=(L.meterFrac(shown[id])*100)+'%';
  var pk=el('rzMix'+id+'Peak');
  if(pk)pk.textContent=L.fmtDb(L.levelDb(peakHold[id]))})}
function meterLoop(){drawMeters(false);
 if(window.requestAnimationFrame)
  window.requestAnimationFrame(meterLoop)}
vid.addEventListener('timeupdate',function(){drawMeters(true)});
vid.addEventListener('seeked',function(){drawMeters(true)});
window.__rzFairlightMixerState=function(){
 return {state:JSON.parse(JSON.stringify(state)),
  effective:L.effective(state),webaudio:!!actx}};
commit();drawMeters(true);
if(window.requestAnimationFrame)
 window.requestAnimationFrame(meterLoop);
})();
