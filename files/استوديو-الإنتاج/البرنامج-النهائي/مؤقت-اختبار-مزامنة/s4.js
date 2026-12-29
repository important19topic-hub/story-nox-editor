
/*__PROMPT07__*/(function(){
 const $07=id=>document.getElementById(id);
 /* حارس إقلاع: في المتصفح كلها معرفة من الكتلة الرئيسية؛ الحارس
    يمنع موت الكتلة كاملة إن غاب اسم (صنف عيب R7) ولا يغيّر القائم */
 if(typeof TL==='undefined')globalThis.TL=null;
 if(typeof SEL==='undefined')globalThis.SEL=null;
 if(typeof $==='undefined')globalThis.$=id=>document.getElementById(id);
 if(typeof esc==='undefined')globalThis.esc=s=>String(s??'');
 if(typeof api==='undefined')globalThis.api=async()=>{
  throw new Error('api غير متاح')};
 if(typeof show==='undefined')globalThis.show=()=>{};
 if(typeof seek==='undefined')globalThis.seek=()=>{};
 if(typeof load==='undefined')globalThis.load=async()=>{};
 if(typeof editOp==='undefined')globalThis.editOp=async()=>{};
 async function apiRaw(path,body){const r=await fetch(path,{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify(body||{})});
  let d={};try{d=await r.json()}catch(e){}
  return{status:r.status,data:d}}
 function toast(msg){const t=$07('toast');if(!t)return;
  t.textContent=msg;t.style.display='block';
  clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',6000)}
 window.__p07toast=toast;
 /* 3) موجة داخل كل كليب صوت نفسه من قمم مصدره الفعلية
    (/api/waveform?clip_id=) مقصوصة على نافذة الكليب في مصدره؛
    الكليب المشتق يمرّر id كليب الفيديو فيُقرأ صوته المضمّن.
    بلا قمم (لا صوت/لا مصدر) تبقى اللوحة فارغة — لا موجة مدّعاة. */
 const _waveCache={};
 async function waveLanes(){
  const canvases=[...document.querySelectorAll('canvas.waveClip')];
  for(const cv of canvases){
   const id=cv.dataset.clipId;if(!id)continue;
   try{
    if(!_waveCache[id])_waveCache[id]=api(
     '/api/waveform?clip_id='+encodeURIComponent(id));
    const w=await _waveCache[id],peaks=w.peaks||[];
    const x=cv.getContext('2d');x.clearRect(0,0,cv.width,cv.height);
    if(!peaks.length)continue;
    const srcDur=w.duration||0,inS=w.source_in||0,
     clipDur=w.clip_duration||srcDur;
    const a=srcDur?Math.floor(inS/srcDur*peaks.length):0,
     b=srcDur?Math.max(a+1,Math.ceil((inS+clipDur)/srcDur*peaks.length))
             :peaks.length;
    const slice=peaks.slice(a,Math.min(b,peaks.length));
    if(!slice.length)continue;
    x.fillStyle='#b2f2bb';
    const bw=cv.width/slice.length;
    slice.forEach((v,i)=>{const h=Math.max(v*cv.height,1);
     x.fillRect(cv.width-(i+1)*bw,(cv.height-h)/2,Math.max(bw-1,1),h)});
   }catch(e){delete _waveCache[id]}}}
 /* 4) شريط مصغّرات + خلفية مصغّرة على الكليب المرئي */
 function thumbs(){const strip=$07('thumbStrip');if(!strip||!TL)return;
  const clips=TL.tracks.flatMap(t=>t.clips.map(c=>({...c,track_kind:t.kind})))
   .filter(c=>['video','broll','image','graphics'].includes(c.kind)
    ||['video','broll','graphics'].includes(c.track_kind));
  strip.innerHTML=clips.length?'':'<small>لا كليبات مرئية</small>';
  for(const c of clips){const fig=document.createElement('figure');
   const img=document.createElement('img');
   img.src='/api/thumbnail?clip_id='+encodeURIComponent(c.id);
   img.alt=c.id;img.title=c.id+' '+c.start+'ث';
   img.onclick=()=>seek(c.start);
   const cap=document.createElement('figcaption');
   cap.textContent=c.id+' · '+c.start+'ث';
   fig.append(img,cap);strip.appendChild(fig)}
  document.querySelectorAll('.clip').forEach(el=>{
   if(el.classList.contains('audio')||el.classList.contains('caption')
      ||el.classList.contains('text'))return;
   const id=el.dataset&&el.dataset.clipId;if(!id)return;
   const c=clips.find(k=>k.id===id);if(!c)return;
   el.style.backgroundImage='linear-gradient(rgba(0,0,0,0.45),rgba(0,0,0,0.45)),'
    +'url(/api/thumbnail?clip_id='+encodeURIComponent(id)+')';
   el.style.backgroundSize='cover';el.style.backgroundPosition='center'})}
 /* 06-01) إحداثي مكاني صالح فقط: رقمان منتهيان في [0,1] معًا؛
    ملاحظة بلا x/y (القائم) ليست مكانية ولا تُرسم على الصورة */
 function validXY(n){return !!n&&typeof n.x==='number'
  &&typeof n.y==='number'&&Number.isFinite(n.x)
  &&Number.isFinite(n.y)&&n.x>=0&&n.x<=1&&n.y>=0&&n.y<=1}
 /* 5) حذف ملاحظة + تراجع (الخادم يحتفظ بلقطات القائمة) */
 async function notesCtl(){try{const ns=await api('/api/notes');
  const box=$07('notePinsInfo');if(!box)return;
  box.innerHTML=ns.length?'':'<small>لا ملاحظات</small>';
  ns.forEach((n,i)=>{const row=document.createElement('div');
   row.className='row';
   const s=document.createElement('span');
   s.textContent=n.time+'ث · '+n.text
    +(validXY(n)?' · موضع ('+n.x+'، '+n.y+')':'');
   s.style.cursor='pointer';
   s.onclick=()=>seek(n.time);
   const b=document.createElement('button');b.className='alt';
   b.textContent='حذف';
   b.onclick=async()=>{try{await api('/api/notes/delete',{index:i});
    await load()}catch(e){toast('خطأ: '+e.message)}};
   row.append(s,b);box.appendChild(row)});
 }catch(e){toast('خطأ ملاحظات: '+e.message)}}
 const bu=$07('bNoteUndo');
 if(bu)bu.onclick=async()=>{try{await api('/api/notes/undo',{});
  await load()}catch(e){toast('خطأ: '+e.message)}};
 /* تزيين بعد كل load قائم دون تعديله */
 const _load=load;
 load=async function(){await _load();waveLanes();thumbs();notesCtl()};
 if(TL){waveLanes();thumbs();notesCtl()}
 /* 5) undo/redo إنشاء مشروع وتصدير (مكدس جلسة موحّد).
    الإنشاء حي كامل عبر /api/projects/switch القائم: التراجع يعيد
    تفعيل السابق والإعادة تفعّل المنشأ، وملف المنشأ لا يُحذف.
    التصدير: محرك اللقطات MutationHistory في هذه الوحدة؛ الاستعادة
    الفعلية للنهائي تحتاج ربط /api/mutations/undo|redo في برنامج.py،
    وغيابه يُعلن ولا يُمثَّل تراجع وهمي */
 const mutUndoStack=[],mutRedoStack=[];
 let serverMut=null;
 function mutState(){const u=$07('bMutUndo'),r=$07('bMutRedo'),
   st=$07('mutState');if(!u||!r||!st)return;
  const m=serverMut||(TL&&TL.mutations)||null;
  u.disabled=!(m?m.can_undo:mutUndoStack.length);
  r.disabled=!(m?m.can_redo:mutRedoStack.length);
  st.textContent=(m&&m.warning)?('تنبيه: '+m.warning)
   :(m&&m.undo_label)?('آخر قابل للتراجع: '+m.undo_label
     +(m.redo_label?' · قابل للإعادة: '+m.redo_label:'')
     +' · تاريخ '+(m.persistent?'دائم':'جلسة')+' ('
     +(m.undo_count+m.redo_count)+'/'+m.cap+')')
   :'لا إنشاء مشروع/تصدير قابل للتراجع بعد'}
 function syncMut(m){if(m)serverMut=m;mutState()}
 function pushMut(entry){mutUndoStack.push(entry);
  mutRedoStack.length=0;mutState()}
 async function mutStep(dir){
  try{const r=await apiRaw('/api/mutations/'+dir,{});
   if(r.status!==200){toast('خطأ تراجع/إعادة: '
     +((r.data&&r.data.error)||r.status));return}
   syncMut(r.data);SEL=null;
   show((dir==='undo'?'تُراجع عن: ':'أُعيد: ')
    +(r.data.undone||r.data.redone||'')
    +(r.data.action==='switch_project'
      ?' (ملف المنشأ باقٍ في القائمة، لا حذف)':''));
   await load()}
  catch(err){toast('خطأ تراجع/إعادة: '+err.message)}
  mutState()}
 const _loadMut=load;
 load=async function(){await _loadMut();
  syncMut(TL&&TL.mutations);loadTimelineIndex()};
 const bmu=$07('bMutUndo'),bmr=$07('bMutRedo');
 if(bmu)bmu.onclick=()=>mutStep('undo');
 if(bmr)bmr.onclick=()=>mutStep('redo');
 function exportOpts(){return{chunked:$('optChunked').checked,
  word_captions:$('optWordCap').checked,
  chunk_seconds:parseFloat($('optChunkSec').value)||6,
  layered_captions:$('optLayered').checked,
  align_script_path:$('optAlign').value.trim()||null,
  words_path:$('optWords').value.trim()||null}}
 const bnp=$('bNewProj');
 if(bnp)bnp.onclick=async()=>{
  const prev=TL?TL.project_path:null;
  try{const r=await api('/api/projects',
    {name:$('newProjName').value,
     template:$('newProjCopy').checked?'copy':'blank'});
   SEL=null;$('newProjName').value='';
   if(prev&&r.created)pushMut({type:'create_project',
    previous:prev,created:r.created,
    label:'إنشاء مشروع '+r.created});
   show('أُنشئ وفُتح: '+r.created
    +' — التراجع/الإعادة من بطاقة تقدم التصدير');
   await load()}catch(e){show('خطأ: '+e.message)}};
 const bexp=$('bExport');
 if(bexp)bexp.onclick=async()=>{bexp.disabled=true;
  show('جارٍ التصدير عبر الخط الموحّد…');
  try{const opts=exportOpts();
   const r=await api('/api/export',opts);
   pushMut({type:'export',label:'تصدير النهائي',options:opts});
   show(r);await load()}
  catch(e){show('خطأ: '+e.message)}
  bexp.disabled=false};
 mutState();
 /* فهرس التايملاين: بحث/تصفية خادمية، نقر ينقل المؤشر ويحدد */
 function movePlayhead(t){const lanes=$07('tl')
   &&$07('tl').querySelector('.lane');const ph=$07('playhead');
  if(!lanes||!ph||!TL)return;
  const r=lanes.getBoundingClientRect(),
   tr=$07('tl').getBoundingClientRect();
  const frac=Math.min(Math.max(t/Math.max(TL.duration,.1),0),1);
  ph.style.left=((r.left-tr.left)+r.width*(1-frac))+'px'}
 function fillFacet(sel,vals,allLabel,cur){
  sel.innerHTML='';const o=document.createElement('option');
  o.value='';o.textContent=allLabel;sel.appendChild(o);
  for(const v of vals){const op=document.createElement('option');
   op.value=v.value;op.textContent=v.label;sel.appendChild(op)}
  sel.value=vals.some(v=>v.value===cur)?cur:''}
 let tlIdxTimer=null;
 async function loadTimelineIndex(){
  const list=$07('tlIdxList');if(!list)return;
  const q=$07('tlIdxQ').value.trim(),kind=$07('tlIdxKind').value,
   track=$07('tlIdxTrack').value;
  try{const d=await api('/api/timeline-index?q='
    +encodeURIComponent(q)+'&kind='+encodeURIComponent(kind)
    +'&track='+encodeURIComponent(track)+'&limit=500');
   fillFacet($07('tlIdxKind'),
    d.facets.kinds.map(k=>({value:k.kind,
     label:k.kind+' ('+k.count+')'})),'كل الأنواع',kind);
   fillFacet($07('tlIdxTrack'),
    d.facets.tracks.map(t=>({value:t.id,
     label:t.id+' · '+t.kind+' ('+t.count+')'})),'كل المسارات',track);
   $07('tlIdxCount').textContent=d.returned+' من '+d.total+' عنصرًا'
    +(d.truncated?' (مقصوص عند '+d.limit+')':'');
   list.innerHTML=d.items.length?'':'<small>لا عناصر مطابقة</small>';
   for(const it of d.items){const row=document.createElement('button');
    row.type='button';row.className='row alt';
    row.dataset.clipId=it.id;row.dataset.start=it.start;
    row.textContent=it.start+'–'+it.end+'ث · '+it.kind
     +(it.track_id?' · '+it.track_id:'')+' · '
     +(it.text||it.label||it.id);
    row.title='انقل المؤشر إلى '+it.start+'ث';
    row.onclick=()=>{seek(it.start);movePlayhead(it.start);
     const c=clipById(it.id);if(c){SEL=c;
      document.querySelectorAll('.clip.sel')
       .forEach(x=>x.classList.remove('sel'));
      const el=document.querySelector(
       '.clip[data-clip-id="'+CSS.escape(it.id)+'"]');
      if(el)el.classList.add('sel');
      const si=$('selInfo');if(si)si.textContent='المحدد: '+c.id
       +' · '+c.start+'–'+c.end+'ث'}
     show('فهرس: '+it.id+' عند '+it.start+'ث')};
    list.appendChild(row)}}
  catch(e){$07('tlIdxCount').textContent='خطأ فهرس: '+e.message}}
 const tlQ=$07('tlIdxQ');
 if(tlQ)tlQ.oninput=()=>{clearTimeout(tlIdxTimer);
  tlIdxTimer=setTimeout(loadTimelineIndex,250)};
 for(const id of ['tlIdxKind','tlIdxTrack']){
  const el=$07(id);if(el)el.onchange=loadTimelineIndex}
 loadTimelineIndex();
 /* 11) دبابيس ملاحظات فوق التايملاين */
 async function notePins(){try{const ns=await api('/api/notes');
  const tl=$07('tl');if(!tl||!TL)return;
  tl.querySelectorAll('.notePin').forEach(e=>e.remove());
  const dur=Math.max(TL.duration,.1);
  for(const n of ns){const pin=document.createElement('span');
   pin.className='notePin';pin.title=n.time+'ث · '+n.text;
   pin.style.right='calc('+(Math.min(n.time/dur,1)*100)+'% + 94px)';
   pin.onclick=ev=>{ev.stopPropagation();seek(n.time);
    show('ملاحظة '+n.time+'ث: '+n.text)};
   tl.appendChild(pin)}}catch(e){}}
 /* 06-01) دبابيس مكانية فوق المعاينة نفسها (#previewWrap القائم):
    left=x% وtop=y% فيزيائيًا فلا ينعكس مع RTL، والملاحظة بلا
    إحداثي لا دبوس لها هنا (دبوسها الزمني فوق التايملاين كما كان) */
 let pendingXY=null,placingXY=false;
 function drawPendingPin(){const wrap=$07('previewWrap');if(!wrap)return;
  wrap.querySelectorAll('.spatialPin.pending')
   .forEach(e=>e.remove());
  if(!pendingXY)return;
  const pin=document.createElement('span');
  pin.className='spatialPin pending';
  pin.style.left=(pendingXY.x*100)+'%';
  pin.style.top=(pendingXY.y*100)+'%';
  pin.title='موضع الملاحظة التالية ('+pendingXY.x+'، '+pendingXY.y+')';
  wrap.appendChild(pin)}
 async function spatialPins(){try{const ns=await api('/api/notes');
  const wrap=$07('previewWrap');if(!wrap)return;
  wrap.querySelectorAll('.spatialPin:not(.pending)')
   .forEach(e=>e.remove());
  for(const n of ns){if(!validXY(n))continue;
   const pin=document.createElement('button');pin.type='button';
   pin.className='spatialPin';
   pin.style.left=(n.x*100)+'%';pin.style.top=(n.y*100)+'%';
   pin.title=n.time+'ث · '+n.text+' · موضع ('+n.x+'، '+n.y+')';
   pin.setAttribute('aria-label',pin.title);
   pin.onclick=ev=>{ev.stopPropagation();seek(n.time);
    show('ملاحظة '+n.time+'ث عند ('+n.x+'، '+n.y+'): '+n.text)};
   wrap.appendChild(pin)}
  drawPendingPin()}catch(e){}}
 /* تحديد الموضع بالنقر: زر يسلّح نقرة واحدة على المعاينة، ثم
    «إضافة» القائم يرسل x/y مع الوقت والنص ويتحقق من رد الخادم:
    إن لم يرجع الإحداثي محفوظًا يُعلن ذلك ولا يُمثَّل نجاح وهمي
    (حفظ الخادم يحتاج تمرير x/y في برنامج.py إلى make_note هنا) */
 const bPlace=$07('bNotePlace');
 if(bPlace)bPlace.onclick=()=>{placingXY=true;
  const info=$07('notePlaceInfo');
  if(info)info.textContent='انقر الآن على موضع الملاحظة في المعاينة…'};
 const pvWrap=$07('previewWrap');
 if(pvWrap)pvWrap.addEventListener('click',ev=>{
  if(!placingXY)return;
  ev.preventDefault();ev.stopPropagation();placingXY=false;
  const r=pvWrap.getBoundingClientRect();
  if(!r.width||!r.height)return toast('المعاينة بلا مقاس — تعذر التحديد');
  const x=Math.round((ev.clientX-r.left)/r.width*10000)/10000;
  const y=Math.round((ev.clientY-r.top)/r.height*10000)/10000;
  if(!validXY({x,y}))return toast('موضع خارج الصورة — لم يُحدد شيء');
  pendingXY={x,y};drawPendingPin();
  const info=$07('notePlaceInfo');
  if(info)info.textContent='الموضع المحدد ('+x+'، '+y
   +') — اكتب نص الملاحظة واضغط «إضافة» لحفظها عنده';
  const nt=$('noteText');if(nt)nt.focus()},true);
 const bNoteOrig=$('bNote');
 if(bNoteOrig){const origNote=bNoteOrig.onclick;
  bNoteOrig.onclick=async ev=>{
   if(!pendingXY)return origNote&&origNote(ev);
   try{const saved=await api('/api/notes',
     {time:Math.round(($('vid').currentTime||0)*100)/100,
      text:$('noteText').value,x:pendingXY.x,y:pendingXY.y});
    if(!validXY(saved)||saved.x!==pendingXY.x
       ||saved.y!==pendingXY.y){
     toast('حُفظت الملاحظة زمنيًا فقط: الخادم لم يحفظ الإحداثي '
      +'('+pendingXY.x+'، '+pendingXY.y+') بعد — يحتاج تمرير x/y '
      +'في برنامج.py؛ الموضع باقٍ محددًا ولم يُدَّعَ حفظه');
     await load();return}
    pendingXY=null;$('noteText').value='';
    const info=$07('notePlaceInfo');
    if(info)info.textContent='حُفظت الملاحظة عند موضعها على الصورة ✓';
    await load()}
   catch(e){show('خطأ: '+e.message)}}}
 /* 7) شارات Q1-Q7 لكل كليب منفردًا من نافذته في النهائي.
    المسار الخادمي /api/quality/clips يستدعي measure_clips_quality
    في هذه الوحدة؛ إن لم يُربط بعد في برنامج.py (404) يظهر بديل
    معلن: شارات النهائي كله + مجمّع نافذة روبريك لكل كليب في العنوان */
 const bq=$07('bQBadges');
 function clipById(id){if(!TL)return null;
  for(const t of TL.tracks)for(const c of t.clips)
   if(c.id===id)return{...c,track_kind:t.kind};
  return null}
 function badge(el,text,title){el.querySelectorAll('.qbadges')
   .forEach(e=>e.remove());
  const s=document.createElement('span');s.className='qbadges';
  s.textContent=text;s.title=title;el.appendChild(s)}
 if(bq)bq.onclick=async()=>{bq.disabled=true;
  try{const r=await apiRaw('/api/quality/clips',{});
   if(r.status===200&&r.data&&r.data.clips){
    const per=r.data.clips;
    $07('qSummary').textContent='Q لكل كليب منفردًا: قيس '
     +r.data.measured_count+' كليبًا من نافذته في النهائي'
     +' | Q1 من الأصل الفعلي (ffprobe/حزم النافذة) لا المقطع المستخرج';
    document.querySelectorAll('.clip').forEach(el=>{
     const id=el.dataset&&el.dataset.clipId;const c=per[id];
     if(!c)return badge(el,'Q؟','لا قياس لهذا الكليب');
     if(c.status!=='measured')
      return badge(el,'Q؟ '+(c.status==='insufficient_duration'
       ?'قصير':'تعذر'),c.note||c.error||c.status);
     badge(el,c.gates.map(g=>g.id+(g.pass?'✓':'✗')).join(' '),
      'نافذة '+c.window.start+'ث +'+c.window.duration+'ث'+String.fromCharCode(10)
      +((c.q1)?'Q1 مصدره الأصل الفعلي: بت ريت '+c.q1.bitrate_kbps
       +'kbps من حزم النافذة ('+c.q1.source+')'+String.fromCharCode(10):'')
      +c.gates.map(g=>g.id+' '+(g.name||'')+' '
       +(g.pass?'ناجح':'فاشل')+' '+(g.score??'')+'/10')
       .join(String.fromCharCode(10)))});
    show(r.data)}
   else{const q=await api('/api/quality',{});
    const gates=q.gates||[];
    let series=[];try{series=(await api('/api/rubric',{})).series||[]}
    catch(e){}
    $07('qSummary').textContent='بديل معلن (لا ربط خادمي '
     +'/api/quality/clips بعد، '+r.status+'): شارات النهائي كله '
     +'ناجح '+(q.passed||[]).join(',')
     +' | فاشل '+((q.failed||[]).join(',')||'لا شيء')
     +' + نافذة روبريك لكل كليب في عنوان شارته';
    document.querySelectorAll('.clip').forEach(el=>{
     const c=clipById(el.dataset&&el.dataset.clipId);
     let win='لا سلسلة روبريك';
     if(c&&series.length){const seg=series.filter(
       m=>m.t>=c.start&&m.t<=c.end);
      if(seg.length){const avg=k=>Math.round(1000*seg.reduce(
        (a,m)=>a+(m[k]||0),0)/seg.length)/1000;
       win='نافذة الكليب '+c.start+'–'+c.end+'ث: سواد '
        +avg('black_ratio')+' حركة '+avg('motion')
        +' إضاءة '+avg('mean_luma')+' ('+seg.length+' عينة)'}}
     badge(el,gates.map(g=>g.id+(g.pass?'✓':'✗')).join(' '),
      win+String.fromCharCode(10)+gates.map(g=>g.id+' '+g.name+' '
       +(g.pass?'ناجح':'فاشل')+' '+(g.score??'')+'/10')
       .join(String.fromCharCode(10)))});
    show(q)}}
  catch(e){toast('خطأ جودة: '+e.message);show('خطأ: '+e.message)}
  bq.disabled=false};
 /* 8) غراف روبريك hoverable */
 let rubricSeries=[];
 const br=$07('bRubric');
 if(br)br.onclick=async()=>{br.disabled=true;
  try{const r=await api('/api/rubric',{});
   rubricSeries=r.series||[];
   const dims=Object.entries(r.dimensions||{})
    .map(([k,v])=>k+' '+(v??'—')).join(' · ');
   $07('rubricTip').textContent='المجموع '+r.overall+'/10 '+r.verdict
    +' | '+dims;
   drawRubric(-1);show({overall:r.overall,verdict:r.verdict,
    dimensions:r.dimensions,measured:r.measured})}
  catch(e){toast('خطأ روبريك: '+e.message);show('خطأ: '+e.message)}
  br.disabled=false};
 function drawRubric(hoverI){const cv=$07('rubricGraph');if(!cv)return;
  const x=cv.getContext('2d');x.clearRect(0,0,cv.width,cv.height);
  const s=rubricSeries;if(!s.length)return;
  const line=(key,color,scale)=>{x.strokeStyle=color;x.beginPath();
   s.forEach((m,i)=>{const px=cv.width-(i/(s.length-1||1))*cv.width;
    const py=cv.height-Math.min((m[key]||0)*scale,1)*(cv.height-8)-4;
    i?x.lineTo(px,py):x.moveTo(px,py)});x.stroke()};
  line('black_ratio','#ff8787',1);line('motion','#8ce99a',8);
  line('mean_luma','#ffd43b',1/255);
  if(hoverI>=0&&s[hoverI]){const m=s[hoverI];
   $07('rubricTip').textContent=m.t+'ث · سواد '+m.black_ratio
    +' · حركة '+m.motion+' · إضاءة '+m.mean_luma
    +' · حدة '+m.sharpness_lap_var}}
 const rg=$07('rubricGraph');
 if(rg)rg.addEventListener('mousemove',ev=>{
  if(!rubricSeries.length)return;
  const r=rg.getBoundingClientRect();
  const frac=1-(ev.clientX-r.left)/r.width;
  drawRubric(Math.round(frac*(rubricSeries.length-1)))});
 /* 10) تصدير بخلفية + تقدم: فريمات مقاسة إن أرسلها الخادم
    (frames_done/total_frames من FrameProgress) وإلا تقدير مرحلي معلن */
 const be=$07('bExportJob');
 if(be)be.onclick=async()=>{be.disabled=true;
  const opts=exportOpts();
  try{await api('/api/export/start',opts);
   const poll=setInterval(async()=>{try{
    const p=await api('/api/export/progress');
    let pct=p.percent||0,label=p.stage+' · '+pct+'%';
    if(p.measured&&p.total_frames){
     pct=p.state==='done'?100:Math.min(99,Math.floor(
      100*(p.frames_done||0)/p.total_frames));
     label=p.stage+' · فريم '+(p.frames_done||0)+'/'
      +p.total_frames+' ('+pct+'% قياس فعلي)'
      +(p.fps?' · '+p.fps+' فريم/ث':'')
      +(p.eta_s!=null&&p.state==='running'
        ?' · متبقٍ ~'+p.eta_s+'ث':'')}
    else if(p.state==='running')label+=' (تقديري مرحلي)';
    $07('exportProg').value=pct;
    $07('exportStage').textContent=label
     +(p.elapsed_s!=null?' · '+p.elapsed_s+'ث':'');
    if(p.state==='done'||p.state==='error'){clearInterval(poll);
     be.disabled=false;
     if(p.state==='done'){pushMut({type:'export',
       label:'تصدير النهائي (مع تقدم)',options:opts});
      show(p.result||p);await load()}
     else{toast('خطأ تصدير: '+p.error);show('خطأ: '+p.error)}}}
   catch(e){clearInterval(poll);be.disabled=false;
    toast('خطأ تقدم: '+e.message)}},700)}
  catch(e){be.disabled=false;toast('خطأ تصدير: '+e.message)}};
 const _load2=load;
 load=async function(){await _load2();notePins();spatialPins()};
 if(TL){notePins();spatialPins()}
 /* 13) تنبيه خطأ مرئي + 14) مؤشر حفظ/غير محفوظ */
 const _show=show;
 show=function(o){_show(o);
  if(typeof o==='string'&&o.startsWith('خطأ'))toast(o)};
 window.addEventListener('error',e=>toast('خطأ واجهة: '+e.message));
 window.addEventListener('unhandledrejection',
  e=>toast('خطأ: '+((e.reason&&e.reason.message)||e.reason)));
 function setSaved(ok,label){const s=$07('saveState');if(!s)return;
  s.textContent=label;s.classList.toggle('dirty',!ok)}
 const _editOp=editOp;
 editOp=async function(body,label){setSaved(false,'جارٍ الحفظ…');
  await _editOp(body,label);
  const out=$('out').textContent||'';
  if(out.startsWith('خطأ'))setSaved(false,'غير محفوظ ✗ — '+label);
  else setSaved(true,'محفوظ ✓ '+new Date().toLocaleTimeString('ar-EG')
   +' — '+label)};
 /* 12) منتقي مصادر */
 async function loadSources(){try{const d=await api('/api/sources');
  const sel=$07('srcSel');if(!sel)return;
  sel.innerHTML=(d.sources||[]).map(s=>'<option value="'
   +esc(s.path)+'">'+esc(s.kind)+' · '+esc(s.name)+' ('
   +Math.round(s.size/1024)+'KB)</option>').join('');
  $07('srcInfo').textContent=(d.sources||[]).length
   +' مصدرًا محليًا متاحًا'}catch(e){toast('خطأ مصادر: '+e.message)}}
 const bs=$07('bSrcRefresh');if(bs)bs.onclick=loadSources;
 const ba=$07('bSrcAdd');
 if(ba)ba.onclick=()=>{const v=$07('srcSel').value;
  if(!v)return toast('اختر مصدرًا أولًا');
  $('addClipPath').value=v;
  editOp({op:'add_clip',source:v,
   track_id:SEL?SEL.track_id:null},'أُضيف مصدر '+v)};
 /* 16) رابط تنزيل يظهر عند وجود نهائي */
 async function dlState(){try{const tl=await api('/api/timeline');
  const a=$07('dlExport');if(!a)return;
  a.style.display=tl.final_exists?'':'none';
  $07('dlInfo').textContent=tl.final_exists
   ?('النهائي: '+(tl.final||'')):'لا تصدير نهائي بعد'}
  catch(e){}}
 /* 15) معاينة hover-scrub من النهائي (Range قائم خادميًا) */
 const tlEl=$07('tl'),hp=$07('hoverPrev');
 if(tlEl&&hp){tlEl.addEventListener('mousemove',ev=>{
   if(!TL||!TL.final_exists)return;
   const lane=tlEl.querySelector('.lane');if(!lane)return;
   const r=lane.getBoundingClientRect();
   const frac=Math.min(Math.max(1-(ev.clientX-r.left)/r.width,0),1);
   if(!hp.src)hp.src='/media/final.mp4';
   hp.currentTime=frac*Math.max(TL.duration,.1);
   hp.style.display='block';
   hp.style.left=Math.min(ev.clientX+14,innerWidth-140)+'px';
   hp.style.top=Math.max(ev.clientY-150,8)+'px'});
  tlEl.addEventListener('mouseleave',()=>hp.style.display='none')}
 const _load3=load;
 load=async function(){await _load3();dlState()};
 loadSources();dlState();
 /* 17) تدقيق RTL: مسارات/أرقام LTR معزولة، بقية اللوحات RTL */
 document.querySelectorAll('input[placeholder*="مسار"],#addClipPath,#optWords,#optAlign')
  .forEach(el=>{el.classList.add('ltr');el.setAttribute('dir','ltr')});
 document.querySelectorAll('.card,.track,#notes,#caps,#cards')
  .forEach(el=>el.setAttribute('dir','rtl'));
 /* 18) قائمة مراجعة بشرية */
 let reviewItems=[];
 async function loadReview(){try{const d=await api('/api/review-checklist');
  reviewItems=d.items||[];const saved=new Set(d.saved_checked||[]);
  const box=$07('reviewList');box.innerHTML='';
  let group='';
  for(const it of reviewItems){
   if(it.group!==group){group=it.group;
    const h=document.createElement('div');h.innerHTML='<b>'+esc(group)+'</b>';
    box.appendChild(h)}
   const row=document.createElement('label');row.className='row';
   const cb=document.createElement('input');cb.type='checkbox';
   cb.dataset.id=it.id;cb.checked=saved.has(it.id);
   const s=document.createElement('span');s.textContent=it.text;
   row.append(cb,s);box.appendChild(row)}
  reviewGate(d)}catch(e){toast('خطأ مراجعة: '+e.message)}}
 function reviewGate(d){const el=$07('reviewState');if(!el)return;
  el.textContent=d&&d.ready_to_publish
   ?'اكتملت المراجعة البشرية ✓ — النشر ما يزال بإذن صريح منفصل'
   :'«جاهز للنشر» مقفل: '+(d?d.checked_count:0)+'/'
    +(d?d.total:reviewItems.length)+' بندًا'}
 const brv=$07('bReviewSave');
 if(brv)brv.onclick=async()=>{try{
  const checked=[...document.querySelectorAll(
   '#reviewList input[type=checkbox]:checked')].map(c=>c.dataset.id);
  const d=await api('/api/review-checklist',
   {checked,reviewer:$07('reviewerName').value.trim()});
  reviewGate(d);show(d)}catch(e){toast('خطأ حفظ مراجعة: '+e.message)}};
 /* 19) لوحة regression قبل/بعد: قراءة حية عند الطلب (07-19) */
 async function loadRegression(){const box=$07('regressionDash');
  if(!box)return;
  try{const d=await api('/api/regression');
   const row=(a,b)=>'<div class="row"><span>'+esc(a)
    +'</span><b class="num">'+esc(b)+'</b></div>';
   let h='';
   if(!d.ok)h+=(d.errors||[]).map(e=>'<div class="row"><span>'
    +'⚠ مصدر مرفوض ('+esc(e.source)+')</span><b>'
    +esc(e.error)+'</b></div>').join('');
   h+=row('قُرئ حيًا عند الطلب (الرياض)',d.read_at||'غير معلن');
   const last=d.last_regression;
   if(last){h+=row('آخر regression #'+last.index,
     last.label||'بلا عنوان مسجل');
    h+=row('زمنه',last.at_recorded?last.at:'غير مسجل في قيده');
    if(last.before!=null)h+=row('قبل',last.before);
    if(last.after!=null)h+=row('بعد',last.after);
    if(last.result!=null)h+=row('النتيجة',last.result);
    if(last.targeted)h+=row('مستهدف',last.targeted)}
   else h+=row('آخر regression','غير متاح — انظر خطأ المصدر أعلاه');
   if(d.counts)h+=row('بنود STATE',
    'done '+d.counts.done+' · blocked '+d.counts.blocked
    +' · pending '+d.counts.pending+' / '+d.counts.total);
   (d.blocked_items||[]).forEach(i=>h+=row('blocked',
    i.id+(i.title?' — '+i.title:'')));
   (d.pending_items||[]).forEach(i=>h+=row('pending',
    i.id+(i.title?' — '+i.title:'')));
   if(d.verify)h+=row('برهان R2 verify',
    (d.verify.ok?'ناجح':'فاشل')+' '+d.verify.checks_passed+'/'
    +d.verify.checks_total+' — '+(d.verify.suites||''));
   if(d.test_results)h+=row('نتائج الاختبارات القائمة',
    d.test_results.suites_passed+'/'+d.test_results.suites_total
    +' مجموعة في '+d.test_results.total_seconds+'ث'
    +(d.test_results.failed.length?' · فاشل: '
      +d.test_results.failed.map(f=>f.suite).join('، '):''));
   if(d.changelog){h+=row('CHANGELOG',
     d.changelog.count+' قيدًا · آخره #'
     +(d.changelog.last.seq??'؟')+' '
     +(d.changelog.last.at||'بلا زمن'));
    h+='<small>'+esc(d.changelog.since_basis)
     +(d.changelog.since_last_regression!=null
       ?' = '+d.changelog.since_last_regression:'')+'</small>';
    h+=(d.changelog.recent||[]).map(r=>row(
     'تغيير #'+(r.seq??'؟')+' '+(r.at||''),
     (r.item?r.item+': ':'')+(r.what||''))).join('')}
   h+=row('STATE مولّد',d.state_generated_at||'غير متاح');
   Object.keys(d.sources||{}).forEach(k=>{const s=d.sources[k];
    h+=row('مصدر '+k,s.status==='ok'
     ?'آخر تعديل '+s.mtime+' (قبل '+s.age_seconds+'ث)'
     :'مرفوض: '+(s.error||s.status))});
   h+='<small>'+esc(d.note||'')+'</small>';
   box.innerHTML=h}
  catch(e){box.innerHTML='<div class="row"><span>⚠ تعذّرت قراءة '
   +'لوحة regression</span><b>'+esc(e.message)+'</b></div>';
   toast('خطأ regression: '+e.message)}}
 const brg=$07('bRegression');if(brg)brg.onclick=loadRegression;
 /* 20) B-roll بالترخيص + اعتماد صريح قبل أي إدراج */
 const bb=$07('bBroll');
 if(bb)bb.onclick=async()=>{const sentence=$07('brollSentence').value.trim()
   ||(SEL&&SEL.text)||'';
  if(!sentence)return toast('اكتب جملة أو اختر كليب كابشن');
  bb.disabled=true;
  try{const d=await api('/api/broll-suggest',{sentence});
   const box=$07('brollList');box.innerHTML=
    (d.proposals||[]).length?'':'<small>لا اقتراح موثق الترخيص لهذه الجملة</small>';
   for(const pr of d.proposals||[]){
    const row=document.createElement('div');row.className='row';
    const info=document.createElement('span');
    info.innerHTML='<b>'+esc(pr.asset_name)+'</b> · درجة '+pr.score
     +'<br><small>الترخيص: '+esc(pr.license_text||'غير موثق')
     +' · المصدر: '+esc(pr.source||'؟')+' · الحالة: '
     +esc(pr.status)+'</small>';
    const lab=document.createElement('label');
    const cb=document.createElement('input');cb.type='checkbox';
    lab.append(cb,document.createTextNode(' اعتماد صريح'));
    const btn=document.createElement('button');btn.className='alt';
    btn.textContent='إدراج';btn.disabled=true;
    cb.onchange=()=>btn.disabled=!cb.checked;
    btn.onclick=()=>{if(!cb.checked)return toast('لا إدراج بلا اعتماد صريح');
     if(!confirm('إدراج '+pr.asset_name+' بترخيص '
      +(pr.license_text||'؟')+'؟'))return;
     editOp({op:'add_clip',source:pr.asset_path,track_id:null},
      'أُدرج B-roll معتمد '+pr.asset_name)};
    row.append(info,lab,btn);box.appendChild(row)}}
  catch(e){toast('خطأ B-roll: '+e.message)}
  bb.disabled=false};
 /* F4: مكتبة/قوالب/بصري/تشخيص مصادر — منقولة من الخادمين المتقاعدين */
 async function loadLocalCaps(){
  try{const tp=await api('/api/templates');
   $07('templates').textContent=(tp||[]).join('، ')||'لا قوالب'}catch(e){}
  try{const v=await api('/api/visual');
   $07('visualState').textContent='كاشف الوجه: '+
    JSON.stringify(v.face_detector||v.error||v)}catch(e){}
  try{const d=await api('/api/sources');
   $07('diagSel').innerHTML=(d.diagnostic_sources||[]).map(
    x=>'<option value="'+esc(x.id)+'">'+esc(x.label)+'</option>').join('')}catch(e){}}
 const libIn=$07('libsearch');
 if(libIn)libIn.oninput=async e=>{try{
   const d=await api('/api/library?q='+encodeURIComponent(e.target.value));
   $07('libresults').innerHTML=(d||[]).slice(0,12).map(
    x=>'<div>'+esc(x.name)+' <small>'+esc(x.path)+'</small></div>').join('')
    ||'<small>لا نتائج</small>'}catch(err){toast('خطأ مكتبة: '+err.message)}};
 const bDiag=$07('bDiag');
 if(bDiag)bDiag.onclick=async()=>{try{
   const src=$07('diagSel').value;
   const d=await api('/api/timeline?source='+encodeURIComponent(src));
   $07('diagInfo').textContent=src+': '+d.schema+' • '+d.duration+
    'ث • مسارات '+(d.tracks||[]).length+' • تحقق '+
    (d.validation&&d.validation.ok?'سليم':'أخطاء')}catch(e){
   toast('خطأ تشخيص: '+e.message)}};
 const capIn=$07('capsearch');
 if(capIn)capIn.oninput=e=>{const q=e.target.value;
  document.querySelectorAll('#caps .row').forEach(r=>{
   r.style.display=r.textContent.includes(q)?'':'none'})};
 const bTheme=$07('bTheme');
 if(bTheme)bTheme.onclick=()=>document.body.classList.toggle('light');
 loadLocalCaps();
 loadReview();loadRegression();
 window.__p07={waveLanes,thumbs,notesCtl,notePins,spatialPins,
  validXY,drawRubric,
  loadSources,dlState,toast,pushMut,mutStep,mutState,syncMut,
  loadTimelineIndex,movePlayhead,clipById};
})();
