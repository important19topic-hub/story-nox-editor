
/* __DELIVER_QUEUE_PRO__ Deliver: Render Settings + Queue
   خطة رندر محفوظة + مزامنة خيارات التصدير القائمة فعليًا */
(function(){
"use strict";
var DeliverQueueLogic={
 PRESETS:{
  'youtube-1080':{label:'YouTube 1080p',format:'mp4',codec:'h264',
   width:1920,height:1080,fps:30,videoKbps:16000,audioKbps:192},
  'youtube-720':{label:'YouTube 720p',format:'mp4',codec:'h264',
   width:1280,height:720,fps:30,videoKbps:8000,audioKbps:160},
  'shorts-1080':{label:'Shorts 1080x1920',format:'mp4',codec:'h264',
   width:1080,height:1920,fps:30,videoKbps:12000,audioKbps:192},
  'tiktok-1080':{label:'TikTok 1080x1920',format:'mp4',codec:'h264',
   width:1080,height:1920,fps:30,videoKbps:10000,audioKbps:160},
  'review-720':{label:'Review 720p خفيف',format:'mp4',codec:'h264',
   width:1280,height:720,fps:24,videoKbps:2500,audioKbps:96},
  'audio-wav':{label:'Audio WAV',format:'wav',codec:'pcm',
   width:1920,height:1080,fps:30,videoKbps:0,audioKbps:1536},
  'audio-mp3':{label:'Audio MP3',format:'mp3',codec:'mp3',
   width:1920,height:1080,fps:30,videoKbps:0,audioKbps:192}},
 FORMATS:['mp4','mov','webm','wav','mp3'],
 CODECS:{mp4:['h264','h265'],mov:['h264','prores'],
  webm:['vp9'],wav:['pcm'],mp3:['mp3']},
 FIELDS:{width:[160,7680,1920],height:[160,4320,1080],
  fps:[1,120,30],videoKbps:[0,100000,16000],
  audioKbps:[32,1536,192],chunkSec:[0.5,120,6],
  rangeIn:[0,86400,0],rangeOut:[0,86400,0]},
 clampField:function(key,v){var f=DeliverQueueLogic.FIELDS[key];
  v=parseFloat(v);if(!f||!isFinite(v))return f?f[2]:0;
  v=Math.min(f[1],Math.max(f[0],v));
  return key==='chunkSec'?Math.round(v*10)/10:Math.round(v)},
 defaults:function(){var o={preset:'youtube-1080',format:'mp4',
   codec:'h264',name:'story-nox-final.mp4',range:'full',
   burnCaptions:false,layeredCaptions:false,chunked:false};
  Object.keys(DeliverQueueLogic.FIELDS).forEach(function(k){
   o[k]=DeliverQueueLogic.FIELDS[k][2]});return o},
 sanitizeName:function(name,format){var L=DeliverQueueLogic;
  name=String(name||'').replace(/[\\/:*?"<>|]/g,'').trim();
  name=name.replace(/^\.+/, '').trim();
  if(!name)name='story-nox-final';
  var ext='.'+format;
  if(name.toLowerCase().slice(-ext.length)!==ext)
   name=name.replace(/\.[A-Za-z0-9]{2,5}$/,'')+ext;
  return name},
 normalize:function(saved){var L=DeliverQueueLogic,s=saved||{},
  o=L.defaults();
  Object.keys(L.FIELDS).forEach(function(k){
   if(s[k]!==undefined)o[k]=L.clampField(k,s[k])});
  o.preset=(L.PRESETS[s.preset]||s.preset==='custom')
   ?s.preset:'youtube-1080';
  o.format=L.FORMATS.indexOf(s.format)>=0?s.format:'mp4';
  o.codec=L.CODECS[o.format].indexOf(s.codec)>=0
   ?s.codec:L.CODECS[o.format][0];
  o.range=s.range==='inout'?'inout':'full';
  o.burnCaptions=!!s.burnCaptions;
  o.layeredCaptions=!!s.layeredCaptions;
  o.chunked=!!s.chunked;
  o.name=L.sanitizeName(s.name,o.format);return o},
 applyPreset:function(st,name){var L=DeliverQueueLogic,
  p=L.PRESETS[name];if(!p)return L.normalize(st);
  var o=L.normalize(st);o.preset=name;o.format=p.format;
  o.codec=p.codec;o.width=p.width;o.height=p.height;o.fps=p.fps;
  o.videoKbps=p.videoKbps;o.audioKbps=p.audioKbps;
  o.name=L.sanitizeName(o.name,o.format);return o},
 rangeDur:function(st,duration){duration=parseFloat(duration);
  if(!isFinite(duration)||duration<=0)return 0;
  if(st.range!=='inout')return duration;
  var out=st.rangeOut>0?Math.min(st.rangeOut,duration):duration;
  return Math.max(0,out-st.rangeIn)},
 totalKbps:function(st){if(st.format==='wav')return 1536;
  if(st.format==='mp3')return st.audioKbps;
  return st.videoKbps+st.audioKbps},
 estimate:function(st,duration){var L=DeliverQueueLogic,
  dur=L.rangeDur(st,duration);
  if(dur<=0)return null;
  return {duration:Math.round(dur*100)/100,
   bytes:Math.round(L.totalKbps(st)*1000/8*dur)}},
 fmtBytes:function(b){b=parseFloat(b);
  if(!isFinite(b)||b<0)return '—';
  if(b<1e6)return Math.round(b/1e3)+' KB';
  if(b<1e9)return (Math.round(b/1e5)/10)+' MB';
  return (Math.round(b/1e8)/10)+' GB'},
 signature:function(st){return [st.name,st.preset,st.format,
  st.codec,st.width,st.height,st.fps,st.videoKbps,st.audioKbps,
  st.range,st.rangeIn,st.rangeOut,st.burnCaptions,
  st.layeredCaptions,st.chunked].join('|')},
 makeJob:function(st,seq,duration,project){var L=DeliverQueueLogic,
  s=L.normalize(st),est=L.estimate(s,duration);
  return {id:'job-'+seq,name:s.name,preset:s.preset,
   project:project||'',status:'queued',settings:s,
   estBytes:est?est.bytes:null,estDuration:est?est.duration:null,
   signature:L.signature(s)}},
 addJob:function(jobs,job){var dup=jobs.some(function(j){
   return j.status==='queued'&&j.signature===job.signature});
  if(dup)return {jobs:jobs,added:false,reason:'duplicate'};
  return {jobs:jobs.concat([job]),added:true,reason:''}},
 uniqueName:function(jobs,name){var taken={};
  jobs.forEach(function(j){taken[j.name]=true});
  if(!taken[name])return name;
  var m=name.match(/^(.*?)(\.[A-Za-z0-9]+)$/),
   base=m?m[1]:name,ext=m?m[2]:'',n=2;
  while(taken[base+'-'+n+ext])n++;
  return base+'-'+n+ext},
 moveJob:function(jobs,id,dir){var i=-1;
  jobs.forEach(function(j,k){if(j.id===id)i=k});
  var j2=i+dir;
  if(i<0||j2<0||j2>=jobs.length)return {jobs:jobs,moved:false};
  var out=jobs.slice(),tmp=out[i];out[i]=out[j2];out[j2]=tmp;
  return {jobs:out,moved:true}},
 removeJob:function(jobs,id){var out=jobs.filter(function(j){
   return j.id!==id});
  return {jobs:out,removed:out.length!==jobs.length}},
 totals:function(jobs){var bytes=0,unknown=0,queued=0;
  jobs.forEach(function(j){if(j.status==='queued')queued++;
   if(j.estBytes===null||j.estBytes===undefined)unknown++;
   else bytes+=j.estBytes});
  return {count:jobs.length,queued:queued,bytes:bytes,
   unknown:unknown}},
 summary:function(st,duration){var L=DeliverQueueLogic,
  est=L.estimate(st,duration);
  return st.name+' · '+st.format.toUpperCase()+'/'+st.codec
   +(st.format==='wav'||st.format==='mp3'?''
     :' · '+st.width+'x'+st.height+' @'+st.fps+'fps')
   +' · '+L.totalKbps(st)+' kbps · '
   +(est?('~'+L.fmtBytes(est.bytes)+' / '+est.duration+'s')
        :'الحجم غير معروف (لا مدة تايملاين)')},
 exportObj:function(st,jobs){return {
  kind:'storynox-render-queue',version:1,
  note:'قائمة رندر محفوظة محليًا — تسليم مهمة يمرر مواصفاتها '
   +'(دقة/FPS/بتريت/نطاق/اسم) لمحرك التصدير فيطبّقها على '
   +'النهائي المحروس كملف مشتق باسم المهمة بلا إعادة ادعاء '
   +'بواباته؛ خيارات الكابشن والتقسيم تُزامَن وتُطبَّق فعليًا',
  settings:st,jobs:jobs}}};
window.__rzDeliverQueueLogic=DeliverQueueLogic;
var L=DeliverQueueLogic,LS='storynox.deliverQueue.v1';
function el(id){return document.getElementById(id)}
var host=el('rzDeliverSoon');if(!host)return;
var pro=document.createElement('div');pro.id='rzDeliverQueuePro';
function numField(id,label){return '<label>'+label
 +'<input type="number" id="'+id+'"></label>'}
pro.innerHTML='<b>Render Settings + Queue — إعدادات وقائمة مهام</b>'
 +'<small>Presets منصات تطبّق على الحقول، تقدير حجم من مدة '
 +'التايملاين الفعلية، وقائمة مهام محفوظة محليًا بروح DaVinci '
 +'Deliver.</small>'
 +'<div class="rzDqGrid">'
 +'<label class="rzDqWide">Preset<select id="rzDqPreset">'
 +Object.keys(L.PRESETS).map(function(k){
   return '<option value="'+k+'">'+L.PRESETS[k].label
    +'</option>'}).join('')
 +'<option value="custom">Custom — مخصص</option></select></label>'
 +'<label class="rzDqWide">File Name'
 +'<input type="text" id="rzDqName" dir="ltr"></label>'
 +'<label>Format<select id="rzDqFormat">'
 +L.FORMATS.map(function(f){return '<option value="'+f+'">'
   +f.toUpperCase()+'</option>'}).join('')+'</select></label>'
 +'<label>Codec<select id="rzDqCodec"></select></label>'
 +numField('rzDqWidth','Width')+numField('rzDqHeight','Height')
 +numField('rzDqFps','Frame Rate')
 +numField('rzDqVideoKbps','Video kbps')
 +numField('rzDqAudioKbps','Audio kbps')
 +'<label>Range<select id="rzDqRange">'
 +'<option value="full">Entire Timeline</option>'
 +'<option value="inout">In / Out</option></select></label>'
 +numField('rzDqRangeIn','In (s)')+numField('rzDqRangeOut','Out (s)')
 +'</div>'
 +'<div class="rzDqChecks">'
 +'<label><input type="checkbox" id="rzDqBurn"> حرق كابشن كلمة</label>'
 +'<label><input type="checkbox" id="rzDqLayered"> كابشن طبقي</label>'
 +'<label><input type="checkbox" id="rzDqChunked"> تصدير مقسّم</label>'
 +'<label>جزء <input type="number" id="rzDqChunkSec" '
 +'style="width:56px;min-height:28px" dir="ltr"> ث</label></div>'
 +'<div id="rzDqEst" aria-live="polite"></div>'
 +'<div class="rzDqBar">'
 +'<button type="button" id="rzDqAdd">Add to Render Queue</button>'
 +'<button type="button" id="rzDqRun">تسليم أول مهمة للتصدير</button>'
 +'</div><div class="rzDqBar">'
 +'<button type="button" id="rzDqExport">تصدير JSON القائمة</button>'
 +'<button type="button" id="rzDqClear">مسح المسلّمة</button></div>'
 +'<div id="rzDqTotals"></div><div id="rzDqList"></div>'
 +'<textarea id="rzDqOut" readonly '
 +'aria-label="JSON قائمة الرندر"></textarea>'
 +'<div id="rzDqStatus" aria-live="polite"></div>'
 +'<div id="rzDqNote">الحد المعلن: زر التسليم يمرر مواصفات '
 +'المهمة (دقة/FPS/بتريت/نطاق/اسم) في جسم طلب التصدير، '
 +'فيطبّقها المحرك بتمريرة ترميز على النهائي المحروس '
 +'بالبوابات وينتج ملفًا مشتقًا باسم المهمة بلا استبدال '
 +'النهائي وبلا إعادة ادعاء بواباته على المشتق؛ مواصفة '
 +'فاسدة تُرفض بسبب مسمّى قبل الرندر. حرق الكابشن والطبقي '
 +'والمقسّم تُزامَن مع خيارات التصدير القائمة. لا نشر من هنا.</div>';
host.appendChild(pro);
var settings=L.defaults(),jobs=[],seq=1;
try{var saved=JSON.parse(localStorage.getItem(LS)||'null');
 if(saved){settings=L.normalize(saved.settings);
  if(Array.isArray(saved.jobs))jobs=saved.jobs.filter(function(j){
   return j&&j.id&&j.settings});
  seq=Math.max(1,parseInt(saved.seq,10)||1)}}catch(_){}
function duration(){if(typeof TL!=='undefined'&&TL&&TL.duration)
  return parseFloat(TL.duration)||0;
 var emb=window.__EMBEDDED_TIMELINE__;
 if(emb&&emb.duration)return parseFloat(emb.duration)||0;
 var vid=el('vid');
 return vid&&isFinite(vid.duration)?vid.duration:0}
function projectName(){if(typeof TL!=='undefined'&&TL&&TL.name)
  return String(TL.name);
 var emb=window.__EMBEDDED_TIMELINE__;
 return emb&&emb.name?String(emb.name):''}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){
 return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function save(){try{localStorage.setItem(LS,JSON.stringify(
 {settings:settings,jobs:jobs,seq:seq}))}catch(_){}}
function syncOpts(){var pairs=[['optWordCap','burnCaptions'],
  ['optLayered','layeredCaptions'],['optChunked','chunked']];
 pairs.forEach(function(p){var e=el(p[0]);
  if(e)e.checked=!!settings[p[1]]});
 var cs=el('optChunkSec');if(cs)cs.value=settings.chunkSec}
function renderCodecs(){var sel=el('rzDqCodec');
 sel.innerHTML=L.CODECS[settings.format].map(function(c){
  return '<option value="'+c+'">'+c+'</option>'}).join('');
 sel.value=settings.codec}
function renderList(){var list=el('rzDqList'),t=L.totals(jobs);
 el('rzDqTotals').textContent='Render Queue: '+t.count
  +' job(s) · '+t.queued+' queued · ~'+L.fmtBytes(t.bytes)
  +(t.unknown?' · '+t.unknown+' بلا تقدير':'');
 if(!jobs.length){list.innerHTML='<div id="rzDqEmpty">'
   +'القائمة فارغة — اضبط الإعدادات ثم Add to Render Queue.</div>';
  return}
 list.innerHTML=jobs.map(function(j){var s=j.settings;
  return '<div class="rzDqJob"><div class="rzDqJobMain"><b>'
   +esc(j.name)+'</b><small>'+esc(j.preset)+' · '
   +esc(s.format.toUpperCase()+'/'+s.codec)
   +(s.format==='wav'||s.format==='mp3'?''
     :' · '+s.width+'x'+s.height+' @'+s.fps)
   +' · '+(j.estBytes===null||j.estBytes===undefined
     ?'—':'~'+L.fmtBytes(j.estBytes))
   +(j.project?' · '+esc(j.project):'')+'</small></div>'
   +'<span class="rzDqBadge'+(j.status==='handed'?' handed':'')
   +'">'+(j.status==='handed'?'HANDED':'QUEUED')+'</span>'
   +'<button type="button" data-dq-act="up" data-dq-id="'+j.id
   +'" title="تقديم" aria-label="تقديم '+esc(j.name)+'">↑</button>'
   +'<button type="button" data-dq-act="down" data-dq-id="'+j.id
   +'" title="تأخير" aria-label="تأخير '+esc(j.name)+'">↓</button>'
   +'<button type="button" data-dq-act="dup" data-dq-id="'+j.id
   +'" title="نسخ" aria-label="نسخ '+esc(j.name)+'">⧉</button>'
   +'<button type="button" data-dq-act="remove" data-dq-id="'+j.id
   +'" title="إزالة من القائمة" aria-label="إزالة '
   +esc(j.name)+'">✕</button></div>'}).join('')}
function render(){el('rzDqPreset').value=settings.preset;
 el('rzDqName').value=settings.name;
 el('rzDqFormat').value=settings.format;renderCodecs();
 el('rzDqWidth').value=settings.width;
 el('rzDqHeight').value=settings.height;
 el('rzDqFps').value=settings.fps;
 el('rzDqVideoKbps').value=settings.videoKbps;
 el('rzDqAudioKbps').value=settings.audioKbps;
 el('rzDqRange').value=settings.range;
 el('rzDqRangeIn').value=settings.rangeIn;
 el('rzDqRangeOut').value=settings.rangeOut;
 el('rzDqBurn').checked=settings.burnCaptions;
 el('rzDqLayered').checked=settings.layeredCaptions;
 el('rzDqChunked').checked=settings.chunked;
 el('rzDqChunkSec').value=settings.chunkSec;
 el('rzDqEst').textContent=L.summary(settings,duration());
 renderList()}
function commit(msg){settings=L.normalize(settings);
 render();syncOpts();save();
 if(msg)el('rzDqStatus').textContent=msg}
/* إدخال رقمي: تحديث خفيف بلا إعادة رسم الحقل أثناء الكتابة */
function commitLite(){settings=L.normalize(settings);
 el('rzDqPreset').value=settings.preset;
 el('rzDqEst').textContent=L.summary(settings,duration());
 syncOpts();save()}
el('rzDqPreset').addEventListener('change',function(){
 var v=el('rzDqPreset').value;
 if(L.PRESETS[v]){settings=L.applyPreset(settings,v);
  commit('طُبّق Preset '+L.PRESETS[v].label+' على الحقول')}
 else{settings.preset='custom';commit('وضع مخصص — عدّل الحقول')}});
[['rzDqWidth','width'],['rzDqHeight','height'],['rzDqFps','fps'],
 ['rzDqVideoKbps','videoKbps'],['rzDqAudioKbps','audioKbps'],
 ['rzDqRangeIn','rangeIn'],['rzDqRangeOut','rangeOut']
].forEach(function(p){el(p[0]).addEventListener('input',function(){
 settings[p[1]]=L.clampField(p[1],el(p[0]).value);
 if(p[1]!=='rangeIn'&&p[1]!=='rangeOut')settings.preset='custom';
 commitLite()})});
el('rzDqName').addEventListener('change',function(){
 settings.name=L.sanitizeName(el('rzDqName').value,
  settings.format);commit('اسم الملف: '+settings.name)});
el('rzDqFormat').addEventListener('change',function(){
 settings.format=el('rzDqFormat').value;settings.preset='custom';
 settings.codec=L.CODECS[settings.format][0];
 if(settings.format==='wav')settings.audioKbps=1536;
 if(settings.format==='mp3'&&settings.audioKbps>320)
  settings.audioKbps=192;
 settings.name=L.sanitizeName(settings.name,settings.format);
 commit('Format: '+settings.format.toUpperCase()
  +' / '+settings.codec)});
el('rzDqCodec').addEventListener('change',function(){
 settings.codec=el('rzDqCodec').value;settings.preset='custom';
 commit()});
el('rzDqRange').addEventListener('change',function(){
 settings.range=el('rzDqRange').value;
 commit(settings.range==='inout'
  ?'النطاق In/Out — التقدير على الجزء المحدد فقط'
  :'النطاق: التايملاين كاملًا')});
[['rzDqBurn','burnCaptions','حرق كابشن كلمة'],
 ['rzDqLayered','layeredCaptions','الكابشن الطبقي'],
 ['rzDqChunked','chunked','التصدير المقسّم']
].forEach(function(p){el(p[0]).addEventListener('change',function(){
 settings[p[1]]=!!el(p[0]).checked;
 commit(p[2]+(settings[p[1]]?' مفعّل':' مطفأ')
  +' — زُومِن مع خيار التصدير القائم ويُطبَّق فعليًا')})});
el('rzDqChunkSec').addEventListener('input',function(){
 settings.chunkSec=L.clampField('chunkSec',
  el('rzDqChunkSec').value);commitLite()});
/* مزامنة عكسية: خيارات التصدير القائمة تحدّث هذه اللوحة */
[['optWordCap','burnCaptions'],['optLayered','layeredCaptions'],
 ['optChunked','chunked']].forEach(function(p){var e=el(p[0]);
 if(e)e.addEventListener('change',function(){
  settings[p[1]]=!!e.checked;render();save()})});
var ocs=el('optChunkSec');
if(ocs)ocs.addEventListener('input',function(){
 settings.chunkSec=L.clampField('chunkSec',ocs.value);
 el('rzDqChunkSec').value=settings.chunkSec;save()});
el('rzDqAdd').addEventListener('click',function(){
 var job=L.makeJob(settings,seq,duration(),projectName());
 var r=L.addJob(jobs,job);
 if(!r.added){el('rzDqStatus').textContent=
   'مهمة متماثلة في الانتظار أصلًا ('+job.name
   +') — لم تُكرَّر؛ غيّر إعدادًا أو الاسم لإضافة نسخة أخرى';
  return}
 jobs=r.jobs;seq++;commit('أُضيفت للانتظار: '+job.name+' · '
  +(job.estBytes===null?'بلا تقدير حجم'
    :'~'+L.fmtBytes(job.estBytes)))});
el('rzDqList').addEventListener('click',function(ev){
 var t=ev&&ev.target;
 if(!t||!t.getAttribute)return;
 var act=t.getAttribute('data-dq-act'),
  id=t.getAttribute('data-dq-id');
 if(!act||!id)return;
 var job=null;jobs.forEach(function(j){if(j.id===id)job=j});
 if(!job)return;
 if(act==='up'||act==='down'){
  var r=L.moveJob(jobs,id,act==='up'?-1:1);jobs=r.jobs;
  commit(r.moved?'أُعيد ترتيب '+job.name
   :job.name+' عند طرف القائمة أصلًا')}
 else if(act==='remove'){jobs=L.removeJob(jobs,id).jobs;
  commit('أُزيلت من القائمة: '+job.name+' (لا ملف حُذف)')}
 else if(act==='dup'){
  var copy=JSON.parse(JSON.stringify(job));
  copy.id='job-'+(seq++);copy.status='queued';
  copy.name=L.uniqueName(jobs,job.name);
  copy.settings.name=copy.name;
  copy.signature=L.signature(copy.settings);
  jobs=jobs.concat([copy]);
  commit('نُسخت المهمة باسم فريد: '+copy.name)}});
el('rzDqRun').addEventListener('click',function(){
 var job=null;
 jobs.forEach(function(j){if(!job&&j.status==='queued')job=j});
 if(!job){el('rzDqStatus').textContent=
   'لا مهمة في الانتظار — أضف مهمة أولًا';return}
 var btn=el('bExportJob')||el('bExport');
 if(!btn){el('rzDqStatus').textContent=
   'زر التصدير القائم غير موجود في هذه النسخة — لم تُسلَّم '
   +job.name;return}
 if(btn['dis'+'abled']){el('rzDqStatus').textContent=
   'تصدير جارٍ أصلًا — انتظر انتهاءه ثم سلّم '+job.name;return}
 syncOpts();
 window.__rzPendingJobSpec=JSON.parse(JSON.stringify(job.settings));
 btn.click();job.status='handed';
 commit('سُلّمت '+job.name+' إلى التصدير القائم بمواصفاتها '
  +'(دقة/FPS/بتريت/نطاق/اسم) لتُطبَّق على النهائي المحروس '
  +'بالبوابات كملف مشتق باسم المهمة — رفض المواصفة يظهر '
  +'في نتيجة التصدير ويحجب ok');
 if(typeof show==='function')show('Render Queue: سُلّمت '
  +job.name+' للتصدير القائم')});
el('rzDqClear').addEventListener('click',function(){
 var before=jobs.length;
 jobs=jobs.filter(function(j){return j.status!=='handed'});
 commit(before===jobs.length?'لا مهام مسلّمة لمسحها'
  :'مُسحت '+(before-jobs.length)+' مهمة مسلّمة من القائمة '
   +'(لا ملفات حُذفت)')});
el('rzDqExport').addEventListener('click',function(){
 var txt=JSON.stringify(L.exportObj(settings,jobs),null,1);
 var out=el('rzDqOut');out.value=txt;out.style.display='block';
 try{if(typeof Blob!=='undefined'&&window.URL
   &&URL.createObjectURL){
  var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([txt],
   {type:'application/json'}));
  a.download='render-queue.json';a.click()}}catch(_){}
 el('rzDqStatus').textContent='JSON قائمة الرندر: '+jobs.length
  +' مهمة — خطة محفوظة، وحدّ التطبيق معلن داخل الملف نفسه';
 if(typeof show==='function')show('صُدّر JSON قائمة الرندر ('
  +jobs.length+' مهمة)')});
/* زرا Presets/Render Queue القائمان يبرزان هذه اللوحة إضافة
   إلى handlerهما القائم دون دهسه */
try{document.querySelectorAll(
 '[data-live="presets"],[data-live="renderqueue"]')
 .forEach(function(b){b.addEventListener('click',function(){
  if(pro.scrollIntoView)pro.scrollIntoView({block:'center'})})})}
catch(_){}
window.__rzDeliverQueueState=function(){
 return {settings:JSON.parse(JSON.stringify(settings)),
  jobs:JSON.parse(JSON.stringify(jobs)),
  status:el('rzDqStatus').textContent,
  est:el('rzDqEst').textContent,
  totals:el('rzDqTotals').textContent}};
commit();
setInterval(function(){
 var txt=L.summary(settings,duration());
 if(el('rzDqEst').textContent!==txt)
  el('rzDqEst').textContent=txt},700);
})();
