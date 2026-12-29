
/*__FINE_EDIT_KEYS__ اختصارات تحرير دقيق — تحرير-دقيق-وحفظ.py */
(function(){
 if(window.__fineEditKeys)return;window.__fineEditKeys=true;
 const KEYMAP=[{"action": "play_pause", "keys": ["Space", "KeyK"], "label": "مسافة / K", "desc": "تشغيل/إيقاف المعاينة"}, {"action": "shuttle_back", "keys": ["KeyJ"], "label": "J", "desc": "رجوع سريع (قفزة ‎-2ث؛ المتصفح لا يعكس التشغيل)"}, {"action": "shuttle_forward", "keys": ["KeyL"], "label": "L", "desc": "تشغيل سريع متدرج ×1/×2/×4"}, {"action": "frame_back", "keys": ["ArrowRight"], "label": "→", "desc": "فريم للخلف زمنيًا (يمين = أبكر في RTL)"}, {"action": "frame_forward", "keys": ["ArrowLeft"], "label": "←", "desc": "فريم للأمام زمنيًا (يسار = لاحق في RTL)"}, {"action": "second_back", "keys": ["Shift+ArrowRight"], "label": "Shift+→", "desc": "ثانية للخلف"}, {"action": "second_forward", "keys": ["Shift+ArrowLeft"], "label": "Shift+←", "desc": "ثانية للأمام"}, {"action": "goto_start", "keys": ["Home"], "label": "Home", "desc": "المؤشر لأول التايملاين"}, {"action": "goto_end", "keys": ["End"], "label": "End", "desc": "المؤشر لآخر التايملاين"}, {"action": "prev_clip", "keys": ["ArrowUp"], "label": "↑", "desc": "تحديد الكليب السابق على المسار"}, {"action": "next_clip", "keys": ["ArrowDown"], "label": "↓", "desc": "تحديد الكليب التالي على المسار"}, {"action": "mode_ripple", "keys": ["Digit1"], "label": "1", "desc": "وضع ripple (ثم ,/. للتطبيق بفريم)"}, {"action": "mode_roll", "keys": ["Digit2"], "label": "2", "desc": "وضع roll على حافة نهاية المحدد"}, {"action": "mode_slip", "keys": ["Digit3"], "label": "3", "desc": "وضع slip (نافذة المصدر)"}, {"action": "mode_slide", "keys": ["Digit4"], "label": "4", "desc": "وضع slide (الافتراضي)"}, {"action": "mode_apply_forward", "keys": ["Comma"], "label": ",", "desc": "تطبيق الوضع الحالي +فريم (يسار = لاحق)"}, {"action": "mode_apply_back", "keys": ["Period"], "label": ".", "desc": "تطبيق الوضع الحالي ‎-فريم"}, {"action": "mode_apply_forward_10", "keys": ["Shift+Comma"], "label": "Shift+,", "desc": "تطبيق الوضع الحالي +10 فريمات"}, {"action": "mode_apply_back_10", "keys": ["Shift+Period"], "label": "Shift+.", "desc": "تطبيق الوضع الحالي ‎-10 فريمات"}, {"action": "slip_forward", "keys": ["Alt+Comma"], "label": "Alt+,", "desc": "slip +فريم مباشرة بلا تغيير الوضع"}, {"action": "slip_back", "keys": ["Alt+Period"], "label": "Alt+.", "desc": "slip ‎-فريم مباشرة"}, {"action": "roll_forward", "keys": ["Ctrl+Comma"], "label": "Ctrl+,", "desc": "roll حافة النهاية +فريم مباشرة"}, {"action": "roll_back", "keys": ["Ctrl+Period"], "label": "Ctrl+.", "desc": "roll حافة النهاية ‎-فريم مباشرة"}, {"action": "ripple_head_to_playhead", "keys": ["KeyQ"], "label": "Q", "desc": "ripple رأس المحدد حتى المؤشر"}, {"action": "ripple_tail_to_playhead", "keys": ["KeyW"], "label": "W", "desc": "ripple ذيل المحدد حتى المؤشر"}, {"action": "split_at_playhead", "keys": ["KeyS"], "label": "S", "desc": "قصّ المحدد عند المؤشر (split القائم)"}, {"action": "caption_text", "keys": ["KeyT"], "label": "T", "desc": "تحرير نص كابشن المحدد (القائم)"}, {"action": "delete_selected", "keys": ["Delete", "Backspace"], "label": "Delete", "desc": "حذف المحدد (بتأكيد، كالزر القائم)"}, {"action": "undo", "keys": ["Ctrl+KeyZ"], "label": "Ctrl+Z", "desc": "تراجع (معالج قائمًا في الواجهة)", "existing": true}, {"action": "redo", "keys": ["Ctrl+Shift+KeyZ", "Ctrl+KeyY"], "label": "Ctrl+Shift+Z / Ctrl+Y", "desc": "إعادة (الأول قائم، الثاني تضيفه هذه الوحدة)"}, {"action": "save_now", "keys": ["Ctrl+KeyS"], "label": "Ctrl+S", "desc": "حفظ تلقائي فوري عبر POST /api/autosave (عند الدمج)"}, {"action": "clear_selection", "keys": ["Escape"], "label": "Esc", "desc": "إلغاء التحديد وإخفاء المساعدة"}, {"action": "help_toggle", "keys": ["Shift+Slash"], "label": "?", "desc": "إظهار/إخفاء قائمة الاختصارات"}];
 const byCombo={};KEYMAP.forEach(e=>e.keys.forEach(k=>byCombo[k]=e.action));
 let mode='slide',busy=false,pendingDelta=0,pendingBody=null,rateIdx=0;
 const el=id=>document.getElementById(id);
 const msg=m=>{if(typeof show==='function')show(m);else console.log(m)};
 const frame=()=>((typeof TL!=='undefined'&&TL&&TL.fps)?1/TL.fps:1/24);
 const sel=()=>((typeof SEL!=='undefined')?SEL:null);
 const vid=()=>el('vid');
 const bar=document.createElement('div');
 bar.id='fineModeBar';
 bar.style.cssText='position:fixed;bottom:10px;inset-inline-start:10px;'
  +'background:#211a13;color:#f2ead9;border:1px solid #3a2f22;'
  +'border-radius:9px;padding:6px 10px;font-size:12px;z-index:50';
 document.body.appendChild(bar);
 const help=document.createElement('div');
 help.id='fineHelp';help.style.cssText='position:fixed;inset:8% 12%;'
  +'background:#211a13;color:#f2ead9;border:1px solid #e86a10;'
  +'border-radius:14px;padding:16px;overflow:auto;z-index:60;'
  +'display:none;font-size:13px;line-height:1.9';
 help.innerHTML='<b>اختصارات التحرير الدقيق</b> '
  +'<small>(اليسار = لاحق زمنيًا — واجهة RTL، ? للإغلاق)</small><br>'
  +KEYMAP.map(e=>'<b>'+e.label+'</b> — '+e.desc).join('<br>');
 document.body.appendChild(help);
 function paintBar(){bar.textContent='وضع القص: '+mode
  +' · 1 ripple · 2 roll · 3 slip · 4 slide · ,/. فريم · ? مساعدة'}
 paintBar();
 function setMode(m){mode=m;paintBar();msg('وضع القص: '+m)}
 async function flush(body,label){
  busy=true;
  try{await editOp(body,label)}catch(e){msg('خطأ: '+e.message)}
  busy=false;
  if(pendingBody&&Math.abs(pendingDelta)>1e-9){
   const b=pendingBody;b.delta=Math.round(pendingDelta*1e6)/1e6;
   pendingBody=null;pendingDelta=0;flush(b,label)}}
 function sendFine(op,delta,extra){
  const s=sel();if(!s)return msg('اختر كليبًا أولًا');
  if(typeof editOp!=='function')return msg('editOp غير متاحة في الصفحة');
  const body=Object.assign({op:op,clip_id:s.id,
   delta:Math.round(delta*1e6)/1e6},extra||{});
  if(busy){ /* تراكم دفعات الفريم أثناء طلب جارٍ بدل إسقاطها */
   if(pendingBody&&pendingBody.op===op&&pendingBody.clip_id===s.id)
    pendingDelta+=delta;
   else{pendingBody=body;pendingDelta=delta}
   return}
  flush(body,op+' '+s.id+' '+(delta>=0?'+':'')+body.delta+'ث')}
 function applyMode(frames){
  const d=frames*frame();
  if(mode==='ripple')sendFine('ripple',d,{edge:'end'});
  else if(mode==='roll')sendFine('roll',d,{edge:'end'});
  else if(mode==='slip')sendFine('slip',d,{});
  else sendFine('slide',d,{})}
 function rippleToPlayhead(edge){
  const s=sel(),v=vid();if(!s||!v)return msg('اختر كليبًا أولًا');
  const t=v.currentTime||0;
  if(t<=s.start||t>=s.end)
   return msg('ضع المؤشر داخل المحدد ('+s.start+'–'+s.end+'ث) أولًا');
  sendFine('ripple',edge==='start'?t-s.start:t-s.end,{edge:edge})}
 function stepSelection(dir){
  const s=sel();
  if(!s||typeof TL==='undefined'||!TL)return msg('اختر كليبًا أولًا');
  const tr=TL.tracks.find(t=>t.id===s.track_id);if(!tr)return;
  const i=tr.clips.findIndex(c=>c.id===s.id),j=i+dir;
  if(j<0||j>=tr.clips.length)return msg('عند طرف المسار أصلًا');
  SEL=tr.clips[j];
  document.querySelectorAll('.clip.sel').forEach(x=>x.classList.remove('sel'));
  document.querySelectorAll('.clip').forEach(x=>{
   if((x.title||'').split(' ')[0]===SEL.id)x.classList.add('sel')});
  const info=el('selInfo');
  if(info)info.textContent='المحدد: '+SEL.id+' · '+SEL.start+'–'+SEL.end+'ث'}
 async function saveNow(){
  try{const r=(typeof api==='function')
    ?await api('/api/autosave',{reason:'shortcut'})
    :await (await fetch('/api/autosave',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({reason:'shortcut'})})).json();
   msg('حفظ تلقائي: '+JSON.stringify(r))}
  catch(e){msg('الحفظ التلقائي غير مدمج بعد في الخادم ('+e.message+')')}}
 const ACTIONS={
  play_pause:()=>{const v=vid();if(!v)return;
   v.paused?v.play().catch(()=>{}):v.pause()},
  shuttle_back:()=>{const v=vid();if(!v)return;v.pause();
   v.currentTime=Math.max(0,(v.currentTime||0)-2);rateIdx=0},
  shuttle_forward:()=>{const v=vid();if(!v)return;
   rateIdx=(rateIdx+1)%4;v.playbackRate=[1,1,2,4][rateIdx];
   v.play().catch(()=>{});msg('سرعة ×'+v.playbackRate)},
  frame_back:()=>{const v=vid();if(v){v.pause();
   v.currentTime=Math.max(0,(v.currentTime||0)-frame())}},
  frame_forward:()=>{const v=vid();if(v){v.pause();
   v.currentTime=(v.currentTime||0)+frame()}},
  second_back:()=>{const v=vid();if(v)
   v.currentTime=Math.max(0,(v.currentTime||0)-1)},
  second_forward:()=>{const v=vid();if(v)
   v.currentTime=(v.currentTime||0)+1},
  goto_start:()=>{const v=vid();if(v)v.currentTime=0},
  goto_end:()=>{const v=vid();if(v&&typeof TL!=='undefined'&&TL)
   v.currentTime=Math.max(0,TL.duration-frame())},
  prev_clip:()=>stepSelection(-1),
  next_clip:()=>stepSelection(1),
  mode_ripple:()=>setMode('ripple'),
  mode_roll:()=>setMode('roll'),
  mode_slip:()=>setMode('slip'),
  mode_slide:()=>setMode('slide'),
  mode_apply_forward:()=>applyMode(1),
  mode_apply_back:()=>applyMode(-1),
  mode_apply_forward_10:()=>applyMode(10),
  mode_apply_back_10:()=>applyMode(-10),
  slip_forward:()=>sendFine('slip',frame(),{}),
  slip_back:()=>sendFine('slip',-frame(),{}),
  roll_forward:()=>sendFine('roll',frame(),{edge:'end'}),
  roll_back:()=>sendFine('roll',-frame(),{edge:'end'}),
  ripple_head_to_playhead:()=>rippleToPlayhead('start'),
  ripple_tail_to_playhead:()=>rippleToPlayhead('end'),
  split_at_playhead:()=>{const b=el('bSplit');if(b)b.click()},
  caption_text:()=>{const b=el('bCapText');if(b)b.click()},
  delete_selected:()=>{const b=el('bDelete');if(b)b.click()},
  undo:()=>{}, /* Ctrl+Z معالج قائمًا — لا ازدواج */
  redo:combo=>{if(combo==='Ctrl+KeyY'&&typeof editOp==='function')
   editOp({op:'redo'},'إعادة')}, /* Ctrl+Shift+Z قائم */
  save_now:()=>saveNow(),
  clear_selection:()=>{help.style.display='none';
   if(typeof SEL!=='undefined')SEL=null;
   document.querySelectorAll('.clip.sel')
    .forEach(x=>x.classList.remove('sel'));
   const info=el('selInfo');
   if(info)info.textContent='اختر كليبًا (نقر) ثم اسحبه أو قصّ حافتيه'},
  help_toggle:()=>{help.style.display=
   help.style.display==='none'?'block':'none'}
 };
 document.addEventListener('keydown',e=>{
  const tg=e.target;
  if(tg&&(/INPUT|TEXTAREA|SELECT/.test(tg.tagName||'')
   ||tg.isContentEditable))return;
  let combo=((e.ctrlKey||e.metaKey)?'Ctrl+':'')
   +(e.altKey?'Alt+':'')+(e.shiftKey?'Shift+':'')+e.code;
  let action=byCombo[combo];
  if(!action&&e.shiftKey){ /* حرف كبير بلا تركيبة Shift خاصة */
   combo=combo.replace('Shift+','');action=byCombo[combo]}
  if(!action||!ACTIONS[action])return;
  if(action==='undo')return; /* المعالج القائم يتولاه */
  if(action==='redo'&&combo!=='Ctrl+KeyY')return;
  e.preventDefault();ACTIONS[action](combo)});
 window.__fineEdit={keymap:KEYMAP,getMode:()=>mode,setMode:setMode,
  sendFine:sendFine};
})();
