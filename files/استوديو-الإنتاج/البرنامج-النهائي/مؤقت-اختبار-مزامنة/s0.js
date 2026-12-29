
const $=id=>document.getElementById(id);let TL=null,SEL=null;
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(path,body){const r=await fetch(path,body?{method:'POST',
 headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});
 const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.error||r.status);return d}
function show(o){$('out').textContent=typeof o==='string'?o:JSON.stringify(o,null,1)}
function seek(t){window.__playT=t;const v=$('vid');
 if(v.src){v.currentTime=t;v.play().catch(()=>{})}
 if(window.syncPlayhead)syncPlayhead()}
function buildOverview(dur,tc){
 const host=$('tlOverview');if(!host||!TL)return;host.innerHTML='';
 const disp=TL.display_tracks||[];
 const pick=slots=>disp.filter(t=>slots.includes(t.slot))
  .flatMap(t=>t.clips.map(c=>({...c,_slot:t.slot})));
 const ruler=document.createElement('div');ruler.className='ovRow ovRuler';
 ruler.innerHTML='<div class="ovHead"></div><div class="ovLane ovRulerLane">'
  +Array.from({length:11},(_,i)=>'<span class="ovTick" style="right:'
   +(i*10)+'%">'+tc(dur*i/10)+'</span>').join('')+'</div>';
 host.appendChild(ruler);
 for(const [slot,clips] of [['V3',pick(['V3'])],
     ['V2',pick(['V2','V4'])],['V1',pick(['V1'])]]){
  const row=document.createElement('div');row.className='ovRow';
  row.dataset.slot=slot;
  const head=document.createElement('div');head.className='ovHead';
  head.textContent=slot;row.appendChild(head);
  const lane=document.createElement('div');lane.className='ovLane';
  lane.dataset.slot=slot;
  for(const c of clips){const el=document.createElement('div');
   el.className='ovClip '+c.kind
    +((c.kind==='text'||c._slot==='V3')?' title':'')
    +(SEL&&SEL.id===c.id?' sel':'');
   el.dataset.clipId=c.id;
   el.style.right=(c.start/dur*100)+'%';
   el.style.width=Math.max(c.duration/dur*100,1)+'%';
   el.title=c.id+' '+tc(c.start)+' ← '+tc(c.end);
   el.onclick=e=>{e.stopPropagation();seek(c.start)};
   lane.appendChild(el)}
  lane.onclick=e=>{const r=lane.getBoundingClientRect();
   seek(dur*(1-(e.clientX-r.left)/r.width))};
  row.appendChild(lane);host.appendChild(row)}}
async function load(){
 try{TL=await api('/api/timeline')}catch(e){
  if(window.__EMBEDDED_TIMELINE__)TL=window.__EMBEDDED_TIMELINE__;
  else throw e}
 $('pname').textContent='— '+TL.name+' ('+TL.width+'×'+TL.height+'، '+TL.duration+'ث)';
 $('projSel').innerHTML=(TL.projects||[]).map(p=>'<option value="'+esc(p.path)+'"'
  +(p.active?' selected':'')+'>'+esc(p.name)+' ('+esc(p.file)+')</option>').join('');
 $('projDir').textContent=TL.projects_dir||'';
 $('bUndo').disabled=!TL.can_undo;$('bRedo').disabled=!TL.can_redo;
 if(SEL){const f=TL.tracks.flatMap(t=>t.clips).find(c=>c.id===SEL.id);
  SEL=f||null}
 $('selInfo').textContent=SEL?('المحدد: '+SEL.id+' · '+SEL.start+'–'+SEL.end+'ث')
  :'اختر كليبًا (نقر) ثم اسحبه أو قصّ حافتيه';
 const dur=Math.max(TL.duration,0.1);
 /* مسطرة زمن بتايم كود HH:MM:SS:FF على fps المشروع، نقرها ينقل المؤشر */
 const _fps=TL.fps||24,_p2=n=>String(n).padStart(2,'0');
 const _tc=t=>{t=Math.max(0,t);const f=Math.floor((t%1)*_fps),q=Math.floor(t);
  return _p2(Math.floor(q/3600))+':'+_p2(Math.floor(q/60)%60)+':'+_p2(q%60)+':'+_p2(f)};
 window.__tlTc=_tc;
 $('ruler').innerHTML=Array.from({length:11},(_,i)=>{const t=dur*i/10;
  return '<span class="tick" style="right:'+(i*10)+'%">'+_tc(t)+'</span>'}).join('');
 $('ruler').onclick=e=>{const r=$('ruler').getBoundingClientRect();
  seek(dur*(1-(e.clientX-r.left)/r.width))};
 $('tlDetail').innerHTML='';
 /* مسارات العرض التفصيلية V4/V3/V2/A2/V1/A1 من الخادم
    (display_tracks): نفس عقدة التايملاين المزدوج تنتقل بين
    الصفحات الثمانية فتبقى البيانات والحالة والplayhead */
 for(const tr of (TL.display_tracks||TL.tracks)){
  const row=document.createElement('div');
  row.className='track role-'+(tr.role||tr.kind)
   +(tr.real?'':' '+(tr.derived?'derived-lane':'scaffold-lane'))
   +(tr.locked?' locked':'')+(tr.hidden?' hidden-track':'')
   +(tr.muted?' muted-track':'');
  row.dataset.slot=tr.slot||'';row.dataset.role=tr.role||tr.kind;
  const head=document.createElement('div');head.className='trackHead';
  const hb=document.createElement('b');
  hb.innerHTML='<span class="slotTag">'+esc(tr.slot||'')+'</span> '
   +esc(tr.name||tr.id)+' <small>'+esc(tr.kind)+'</small>';
  head.appendChild(hb);
  const btns=document.createElement('span');btns.className='trackBtns';
  for(const [field,icon,label] of [['locked','🔒','قفل المسار'],
      ['muted','🔇','كتم المسار'],['hidden','👁','إخفاء المسار']]){
   const b=document.createElement('button');b.type='button';
   b.className='trackBtn'+(tr[field]?' on':'');b.textContent=icon;
   b.dataset.trackState=field;b.setAttribute('aria-pressed',tr[field]?'true':'false');
   b.title=tr.real?(label+' — الحالة الحالية: '+(tr[field]?'مفعّل':'غير مفعّل'))
    :(tr.derived?'مسار صوت مشتق مرتبط بالفيديو — حالته من كليبه المرتبط'
                 :'مسار عرض فارغ — لا مسار مشروع بعد');
   b.disabled=!tr.real;
   if(tr.real)b.onclick=ev=>{ev.stopPropagation();
    editOp({op:'track_state',track_id:tr.track_id,[field]:!tr[field]},
     label+' '+tr.slot)};
   btns.appendChild(b)}
  head.appendChild(btns);row.appendChild(head);
  const lane=document.createElement('div');lane.className='lane';
  lane.dataset.trackId=tr.real?tr.track_id:tr.id;
  lane.dataset.slot=tr.slot||'';lane.dataset.realTrack=tr.real?'1':'0';
  lane.dataset.role=tr.role||tr.kind;
  for(const c of tr.clips){const el=document.createElement('div');
   el.className='clip '+(tr.kind==='caption'?'caption':c.kind);el.dataset.clipId=c.id;el.dataset.trackId=tr.id;
   if(c.derived)el.classList.add('derived');
   if(c.link_id){el.dataset.linkId=c.link_id;el.classList.add('linked')}
   el.style.right=(c.start/dur*100)+'%';el.style.width=Math.max(c.duration/dur*100,1.5)+'%';
   const det=c.details||{},badges=[];
   if(det.transition)badges.push('⇄ '+det.transition.name
    +(det.transition.duration_s?' '+det.transition.duration_s+'ث':''));
   if(det.keyframes)badges.push('◆ كي فريم ×'+det.keyframes);
   (det.effects||[]).forEach(fx=>badges.push('✦ '+fx));
   if(c.link_id)badges.push('🔗 '+(c.derived?'صوت مرتبط':'مرتبط'));
   if(c.unlinked)badges.push('🔓 صوت مفصول');
   el.title=c.id+' '+c.start+'–'+c.end+'ث · '+_tc(c.start)+' ← '+_tc(c.end)
    +(c.derived?' · صوت مضمّن مشتق من كليب الفيديو المرتبط (تحريره يحرّكه — زر فصل/ربط الصوت يفصله فعليًا)':'')
    +(c.unlinked?' · صوت مفصول فعليًا: تحريره مستقل عن الصورة':'')
    +(badges.length?' · '+badges.join(' · '):'')
    +' — اسحب للنقل، الحافتان للقص';
   if(SEL&&SEL.id===c.id)el.classList.add(c.derived?'linked-sel':'sel');
   else if(SEL&&c.link_id&&SEL.link_id===c.link_id)el.classList.add('linked-sel');
   const hs=document.createElement('span');hs.className='handle hstart';
   hs.title='قص بداية الكليب';const he=document.createElement('span');
   he.className='handle hend';he.title='قص نهاية الكليب';
   const tx=document.createElement('span');tx.className='clipLabel';
   tx.textContent=c.label;el.dataset.clipId=c.id;
   const film=document.createElement('span');film.className='filmstrip';
   const fx=document.createElement('span');fx.className='clipFx';
   fx.textContent='⌗';fx.title='مؤثرات / قص';
   if(tr.role==='caption'||c.kind==='text'){
    const tb=document.createElement('span');tb.className='titleBadge';
    tb.textContent='T';el.append(hs,tb,tx,fx)}
   else if(c.kind==='audio')el.append(hs,tx);
   else el.append(hs,film,tx,fx);
   if(c.kind==='audio'){const cv=document.createElement('canvas');
    cv.className='waveLane waveClip';cv.width=600;cv.height=34;
    cv.dataset.clipId=c.id;el.appendChild(cv)}
   if(badges.length){const bd=document.createElement('span');
    bd.className='clipBadges';bd.textContent=badges.join(' ');el.appendChild(bd)}
   el.appendChild(he);attachDragX(el,c,lane,dur);lane.appendChild(el)}
  lane.onclick=e=>{const r=lane.getBoundingClientRect();
   seek(dur*(1-(e.clientX-r.left)/r.width))};
  row.appendChild(lane);$('tlDetail').appendChild(row)}
 buildOverview(dur,_tc);
 syncPlayhead();
 $('caps').innerHTML=TL.captions.map(c=>'<div class="row" onclick="seek('+c.start+')">'
  +c.start+'–'+c.end+'ث · '+esc(c.text)+'</div>').join('')||'<small>لا كابشن</small>';
 $('cards').innerHTML=TL.cards.map(c=>'<div class="row" onclick="seek('+c.start+')">'
  +c.start+'ث · '+esc(c.kind)+' · '+esc(c.label)+'</div>').join('')||'<small>لا بطاقات</small>';
 const _pv=$('vid'),_pt=_pv.currentTime||0,_pp=_pv.paused;
 if(TL.final_exists){_pv.src='/media/final.mp4?t='+Date.now();
  if(_pt>0)_pv.addEventListener('loadedmetadata',function _h(){
   _pv.removeEventListener('loadedmetadata',_h);
   _pv.currentTime=_pt;if(!_pp)_pv.play().catch(()=>{})});
  $('vstate').textContent='المعاينة: آخر تصدير نهائي'}
 else if(window.__EMBEDDED_VIDEO__){if(!_pv.src)
   _pv.src=window.__EMBEDDED_VIDEO__;
  $('vstate').textContent='المعاينة: فيديو عيّنة مضمّن في الملف — يعمل بلا خادم'}
 else $('vstate').textContent='لا تصدير بعد — اضغط «تصدير»';
 loadNotes().catch(()=>{});loadWave();}
async function loadNotes(){const ns=await api('/api/notes');
 $('notes').innerHTML=ns.map(n=>'<div class="row" onclick="seek('+n.time+')">'
  +n.time+'ث · '+esc(n.text)+'</div>').join('')}
function drawWavePeaks(peaks){const cv=$('wave');if(!cv)return;
 const x=cv.getContext('2d');x.clearRect(0,0,cv.width,cv.height);
 x.fillStyle='#37d67a';const p=peaks||[],bw=cv.width/Math.max(p.length,1);
 p.forEach((v,i)=>{const h=Math.max(v*cv.height,1);
  x.fillRect(cv.width-(i+1)*bw,(cv.height-h)/2,Math.max(bw-1,1),h)})}
async function loadWave(){try{const w=await api('/api/waveform');
 const cv=$('wave'),x=cv.getContext('2d');x.clearRect(0,0,cv.width,cv.height);
 x.fillStyle='#e86a10';const p=w.peaks||[],bw=cv.width/Math.max(p.length,1);
 p.forEach((v,i)=>{const h=Math.max(v*cv.height,1);
  x.fillRect(cv.width-(i+1)*bw,(cv.height-h)/2,Math.max(bw-1,1),h)})}
 catch(e){if(window.__EMBEDDED_WAVE__)
  drawWavePeaks(window.__EMBEDDED_WAVE__.peaks)}}
function syncPlayhead(){if(!TL)return;
 const lanes=$('tlDetail').querySelector('.lane');if(!lanes)return;
 const r=lanes.getBoundingClientRect(),
       tr=($('playhead').offsetParent||$('dualTl'))
        .getBoundingClientRect();
 const cur=$('vid').src?($('vid').currentTime||0):(window.__playT||0);
 const frac=Math.min(Math.max(cur/Math.max(TL.duration,.1),0),1);
 $('playhead').style.left=((r.left-tr.left)+r.width*(1-frac))+'px'}
window.syncPlayhead=syncPlayhead;
$('vid').addEventListener('timeupdate',syncPlayhead);
async function act(id,path,label,body){const b=$(id);b.disabled=true;show(label+'…');
 try{show(await api(path,body||{}));await load()}catch(e){show('خطأ: '+e.message)}
 b.disabled=false}
$('bExport').onclick=()=>act('bExport','/api/export','جارٍ التصدير عبر الخط الموحّد',
 {chunked:$('optChunked').checked,word_captions:$('optWordCap').checked,
  chunk_seconds:parseFloat($('optChunkSec').value)||6,
  layered_captions:$('optLayered').checked,
  align_script_path:$('optAlign').value.trim()||null,
  words_path:$('optWords').value.trim()||null,
  render_job_spec:window.__rzPendingJobSpec||null,
  color_curves:(window.__rzRefreshCurvesExport
   ?window.__rzRefreshCurvesExport():null),
  color_wheels:(window.__rzRefreshWheelsExport
   ?window.__rzRefreshWheelsExport():null),
  power_window:(window.__rzRefreshPowerWindowExport
   ?window.__rzRefreshPowerWindowExport():null),
  qualifier:(window.__rzRefreshQualifierExport
   ?window.__rzRefreshQualifierExport():null),
  fairlight:(window.__rzRefreshFairlightExport
   ?window.__rzRefreshFairlightExport():null),
  color_node_graph:(window.__rzRefreshColorNodeGraphExport
   ?window.__rzRefreshColorNodeGraphExport():null),
  transform:(window.__rzRefreshTransformExport
   ?window.__rzRefreshTransformExport():null),
  photo_develop:(window.__rzRefreshPhotoDevelopExport
   ?window.__rzRefreshPhotoDevelopExport():null),
  fusion:(window.__rzRefreshFusionExport
   ?window.__rzRefreshFusionExport():null)});
  window.__rzPendingJobSpec=null;
$('bProof').onclick=()=>act('bProof','/api/proof','جارٍ proof');
$('bQuality').onclick=()=>act('bQuality','/api/quality','جارٍ قياس Q1-Q7');
$('bNote').onclick=async()=>{try{await api('/api/notes',
 {time:Math.round(($('vid').currentTime||0)*100)/100,text:$('noteText').value});
 $('noteText').value='';loadNotes()}catch(e){show('خطأ: '+e.message)}};
async function editOp(body,label){try{const r=await api('/api/edit',body);
 show(label+' — حُفظ في '+r.saved);await load()}catch(e){show('خطأ: '+e.message);await load()}}
function attachDrag(el,c,lane,dur){el.addEventListener('pointerdown',e=>{
 SEL=c;document.querySelectorAll('.clip.sel').forEach(x=>x.classList.remove('sel'));
 el.classList.add('sel');
 $('selInfo').textContent='المحدد: '+c.id+' · '+c.start+'–'+c.end+'ث';
 const mode=e.target.classList.contains('hstart')?'trim-start'
  :e.target.classList.contains('hend')?'trim-end':'move';
 const x0=e.clientX,w=lane.getBoundingClientRect().width;let moved=false,dt=0;
 try{el.setPointerCapture(e.pointerId)}catch(_){}
 const mv=ev=>{const dx=ev.clientX-x0;if(Math.abs(dx)>3)moved=true;
  dt=Math.round((-dx/w*dur)*20)/20;   // RTL: اليسار لاحقًا زمنيًا، لقط 0.05ث
  if(mode==='move')el.style.right=Math.max(0,(c.start+dt)/dur*100)+'%';
  else if(mode==='trim-start'){const ns=Math.max(0,c.start+dt);
   el.style.right=(ns/dur*100)+'%';
   el.style.width=(Math.max(.1,c.duration-(ns-c.start))/dur*100)+'%'}
  else el.style.width=(Math.max(.1,c.duration+dt)/dur*100)+'%'};
 const up=()=>{el.removeEventListener('pointermove',mv);
  el.removeEventListener('pointerup',up);
  if(!moved){seek(typeof window.__playT==='number'?window.__playT:c.start);show(c);return}
  if(mode==='move')editOp({op:'move',clip_id:c.id,
   start:Math.max(0,Math.round((c.start+dt)*1000)/1000)},'نُقل '+c.id);
  else editOp({op:'trim',clip_id:c.id,
   edge:mode==='trim-start'?'start':'end',delta:dt},'قُصّ '+c.id)};
 el.addEventListener('pointermove',mv);el.addEventListener('pointerup',up);
 e.stopPropagation()})}
function reorderSel(dir){if(!SEL)return show('اختر كليبًا أولًا');
 const tr=TL.tracks.find(t=>t.id===SEL.track_id);if(!tr)return;
 const ids=tr.clips.map(c=>c.id),i=ids.indexOf(SEL.id),j=i+dir;
 if(j<0||j>=ids.length)return show('الكليب عند طرف الترتيب أصلًا');
 editOp({op:'reorder',clip_id:SEL.id,to_index:j},'أُعيد ترتيب '+SEL.id)}
$('bEarlier').onclick=()=>reorderSel(-1);
$('bLater').onclick=()=>reorderSel(1);
$('bDelete').onclick=()=>{if(!SEL)return show('اختر كليبًا أولًا');
 if(confirm('حذف الكليب '+SEL.id+'؟ (يمكن التراجع)'))
  editOp({op:'delete',clip_id:SEL.id},'حُذف '+SEL.id)};
$('bUndo').onclick=()=>editOp({op:'undo'},'تراجع');
$('bRedo').onclick=()=>editOp({op:'redo'},'إعادة');
document.addEventListener('keydown',e=>{
 const __tg=e.target;if(__tg&&(/INPUT|TEXTAREA|SELECT/.test(__tg.tagName||'')||__tg.isContentEditable))return;
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z')
  editOp({op:e.shiftKey?'redo':'undo'},e.shiftKey?'إعادة':'تراجع')});
$('projSel').onchange=async()=>{try{const r=await api('/api/projects/switch',
 {path:$('projSel').value});SEL=null;show('المشروع النشط: '+r.name);
 await load()}catch(e){show('خطأ: '+e.message);await load()}};
$('bNewProj').onclick=async()=>{try{const r=await api('/api/projects',
 {name:$('newProjName').value,
  template:$('newProjCopy').checked?'copy':'blank'});
 SEL=null;$('newProjName').value='';show('أُنشئ وفُتح: '+r.created);
 await load()}catch(e){show('خطأ: '+e.message)}};

/* ===== تحرير متقدم (وحدة أ) — يُلصق قبل load().catch الأخيرة =====
   1) في load() القائمة: lane.dataset.trackId=tr.id عند إنشاء lane.
   2) استبدل attachDrag(el,c,lane,dur) بـattachDragX(el,c,lane,dur). */
/*__DRAG_FIXED_START__*/
/* سحب مصلح (وحدة ج): بين المسارات + قص حواف — يستبدل attachDragX القائمة.
   يعتمد فقط على globals الواجهة: $, SEL, editOp, seek, show. */
window.__suppressClickUntil=window.__suppressClickUntil||0;
if(!window.__dragClickGuard){window.__dragClickGuard=1;
 document.addEventListener('click',e=>{
  if(Date.now()<window.__suppressClickUntil){
   e.stopPropagation();e.preventDefault()}},true)}
function laneAtY(y){let best=null,bestD=1e9;
 document.querySelectorAll('.lane').forEach(l=>{
  const r=l.getBoundingClientRect();
  if(y>=r.top-6&&y<=r.bottom+6){best=l.dataset.trackId;bestD=0}
  else{const d=Math.abs(y-(r.top+r.bottom)/2);
   if(d<bestD){bestD=d;best=l.dataset.trackId}}});
 return bestD<=28?best:null}   /* بعيد عن كل المسارات: لا مسار هدف */
function attachDragX(el,c,lane,dur){el.addEventListener('pointerdown',e=>{
 if(e.button!==undefined&&e.button!==0)return;      /* زر أيمن/أوسط */
 if(el.__dragging)return;                            /* مؤشر ثانٍ */
 SEL=c;document.querySelectorAll('.clip.sel').forEach(x=>x.classList.remove('sel'));
 el.classList.add('sel');
 $('selInfo').textContent='المحدد: '+c.id+' · '+c.start+'–'+c.end+'ث';
 const t=e.target,cls=(t&&t.classList)?t.classList:null;
 const mode=cls&&cls.contains('hstart')?'trim-start'
  :cls&&cls.contains('hend')?'trim-end':'move';
 const x0=e.clientX,y0=e.clientY,pid=e.pointerId;
 const w=Math.max(lane.getBoundingClientRect().width,1);
 const orig={right:el.style.right,width:el.style.width,
             transform:el.style.transform||'',zIndex:el.style.zIndex||''};
 let moved=false,dt=0,hoverTrack=c.track_id,done=false;
 el.__dragging=pid;el.style.zIndex=9;
 try{el.setPointerCapture(pid)}catch(_){}
 const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
 const restore=()=>{el.style.right=orig.right;el.style.width=orig.width;
  el.style.transform=orig.transform;el.style.zIndex=orig.zIndex;
  document.querySelectorAll('.lane').forEach(l=>l.style.outline='')};
 const cleanup=()=>{el.removeEventListener('pointermove',mv);
  el.removeEventListener('pointerup',up);
  el.removeEventListener('pointercancel',cancel);
  document.removeEventListener('keydown',esc,true);
  el.__dragging=null};
 const mv=ev=>{if(ev.pointerId!==pid)return;
  const dx=ev.clientX-x0,dy=ev.clientY-y0;
  if(mode==='move'){if(Math.hypot(dx,dy)>4)moved=true}
  else if(Math.abs(dx)>3)moved=true;
  dt=Math.round((-dx/w*dur)*20)/20;        /* RTL ولقط 0.05ث كما القائم */
  if(mode==='move'){
   const start=clamp(c.start+dt,0,Math.max(0,dur-c.duration));
   dt=Math.round((start-c.start)*1000)/1000;
   el.style.right=(start/dur*100)+'%';
   el.style.transform='translateY('+dy+'px)';
   hoverTrack=laneAtY(ev.clientY);
   document.querySelectorAll('.lane').forEach(l=>
    l.style.outline=(l.dataset.trackId===hoverTrack
     &&hoverTrack!==c.track_id)?'2px dashed #ffd43b':'')}
  else if(mode==='trim-start'){
   dt=clamp(dt,Math.max(-c.start,-(c.source_in||0)),c.duration-MIN_CLIP_JS);
   const ns=c.start+dt;
   el.style.right=(ns/dur*100)+'%';
   el.style.width=((c.duration-dt)/dur*100)+'%'}
  else{dt=clamp(dt,MIN_CLIP_JS-c.duration,Math.max(0,dur-c.end));
   el.style.width=((c.duration+dt)/dur*100)+'%'}};
 const cancel=ev=>{if(ev&&ev.pointerId!==undefined&&ev.pointerId!==pid)return;
  if(done)return;done=true;cleanup();restore()};
 const esc=ev=>{if(ev.key==='Escape')cancel()};
 const up=ev=>{if(ev.pointerId!==pid||done)return;done=true;cleanup();
  const dy=ev.clientY-y0;
  if(mode==='move')hoverTrack=laneAtY(ev.clientY);
  restore();
  if(!moved){seek(c.start);show(c);return}
  window.__suppressClickUntil=Date.now()+350;  /* اكتم نقرة lane.onclick */
  const start=Math.max(0,Math.round((c.start+dt)*1000)/1000);
  if(mode==='move'&&hoverTrack&&hoverTrack!==c.track_id)
   editOp({op:'move_track',clip_id:c.id,track_id:hoverTrack,start:start},
    'نُقل '+c.id+' إلى مسار '+hoverTrack);
  else if(mode==='move'){if(dt===0)return;
   editOp({op:'move',clip_id:c.id,start:start},'نُقل '+c.id)}
  else{if(dt===0)return;
   editOp({op:'trim',clip_id:c.id,
    edge:mode==='trim-start'?'start':'end',delta:dt},'قُصّ '+c.id)}};
 el.addEventListener('pointermove',mv);
 el.addEventListener('pointerup',up);
 el.addEventListener('pointercancel',cancel);
 document.addEventListener('keydown',esc,true);
 e.stopPropagation()})}
const MIN_CLIP_JS=0.1;
/*__DRAG_FIXED_END__*/
$('bSplit').onclick=()=>{if(!SEL)return show('اختر كليبًا أولًا');
 const at=Math.round(($('vid').currentTime||0)*1000)/1000;
 /*__UI_GUARD_SPLIT__*/if(at<=SEL.start||at>=SEL.end)return show('ضع المؤشر داخل الكليب المحدد ('+SEL.start+'–'+SEL.end+'ث) ثم قصّ');
 editOp({op:'split',clip_id:SEL.id,at:at},
  'قُصّ '+SEL.id+' عند '+at+'ث')};
$('bUnlink').onclick=()=>{if(!SEL)return show('اختر كليب فيديو أولًا');
 /* كليب صوت محدد = إعادة ربط مفصول؛ فيديو/مشتق (معرّفه معرّف
    الفيديو) = فصل فعلي. الخادم يرفض صراحة غير الصالح منهما. */
 const relink=SEL.kind==='audio'&&!SEL.derived;
 editOp({op:relink?'relink_audio':'unlink_audio',clip_id:SEL.id},
  (relink?'أُعيد ربط صوت ':'فُصل صوت ')+SEL.id)};
$('bCapText').onclick=()=>{if(!SEL)return show('اختر كليب كابشن أولًا');
 /*__UI_GUARD_CAPTION__*/if(SEL.kind!=='text')return show('المحدد ليس كليب كابشن نصيًا ('+SEL.kind+')');
 const t=prompt('نص الكابشن (**كلمة** للإبراز):',SEL.text||'');
 if(t===null)return;
 editOp({op:'caption_text',clip_id:SEL.id,text:t},
  'حُرّر نص '+SEL.id)};
$('bAddClip').onclick=()=>{const p=$('addClipPath').value.trim();
 if(!p)return show('اكتب مسار ملف الكليب أولًا');
 /*__UI_GUARD_ADDCLIP__*/const __tr=SEL?TL.tracks.find(t=>t.id===SEL.track_id):null;
 editOp({op:'add_clip',source:p,
  track_id:(__tr&&['video','broll','graphics'].includes(__tr.kind))?SEL.track_id:null},'أُضيف كليب من '+p)};

load().catch(e=>show('خطأ: '+e.message));
