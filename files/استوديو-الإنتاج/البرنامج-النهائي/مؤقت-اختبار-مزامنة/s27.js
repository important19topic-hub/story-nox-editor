
/* __MEDIA_POOL_PRO__ Media Pool: Bins/Smart Bins/بحث/فرز/Inspector
   من كليبات المشروع القائمة نفسها؛ غياب بيان المصدر = غير متاح */
(function(){
"use strict";
var MediaPoolLogic={
 KIND_LABEL:{video:'فيديو',audio:'صوت',image:'صورة',text:'نص/كابشن',
  graphics:'جرافيك',broll:'B-roll',caption:'كابشن'},
 num:function(v){v=parseFloat(v);return isFinite(v)?v:0},
 fmtDur:function(s){s=MediaPoolLogic.num(s);
  return (Math.round(s*100)/100)+'ث'},
 collect:function(tl){
  var tracks=(tl&&(tl.display_tracks||tl.tracks))||[],items=[];
  tracks.forEach(function(tr){
   (tr.clips||[]).forEach(function(c){
    var start=MediaPoolLogic.num(c.start),
     end=(c.end===undefined||c.end===null)
      ?start+MediaPoolLogic.num(c.duration)
      :MediaPoolLogic.num(c.end);
    items.push({key:(tr.slot||tr.id||tr.name||'')+'|'+c.id+'|'+start,
     id:String(c.id||''),kind:String(c.kind||''),
     label:String(c.label||c.id||''),
     source:String(c.source||''),text:String(c.text||''),
     track:String(tr.slot||tr.id||tr.name||''),
     trackName:String(tr.name||tr.id||''),
     start:start,end:end,
     duration:(c.duration===undefined||c.duration===null)
      ?Math.max(0,end-start):MediaPoolLogic.num(c.duration),
     sourceIn:(c.source_in===undefined?null:c.source_in),
     sourceOut:(c.source_out===undefined?null:c.source_out),
     linked:!!(c.link_id||c.linked_id||c.derived),
     derived:!!c.derived,
     fps:(c.fps===undefined?null:c.fps),
     width:(c.width===undefined?null:c.width),
     height:(c.height===undefined?null:c.height),
     effects:((c.details&&c.details.effects)||[]).slice()})})});
  return items},
 bins:function(items,tl){
  var L=MediaPoolLogic,defs=[
   ['master','Master — الكل','bins',function(){return true}],
   ['kind:video','فيديو','bins',function(i){return i.kind==='video'}],
   ['kind:audio','صوت','bins',function(i){return i.kind==='audio'}],
   ['kind:image','صور','bins',function(i){return i.kind==='image'}],
   ['kind:text','نصوص/كابشن','bins',function(i){
     return i.kind==='text'||i.kind==='caption'}],
   ['kind:graphics','جرافيك/B-roll','bins',function(i){
     return i.kind==='graphics'||i.kind==='broll'}],
   ['smart:source','Smart: لها مصدر ملف','smart',function(i){
     return !!i.source}],
   ['smart:nosource','Smart: بلا مصدر ملف','smart',function(i){
     return !i.source}],
   ['smart:linked','Smart: صوت مرتبط','smart',function(i){
     return i.linked}],
   ['smart:long','Smart: طويلة ≥ نصف المشروع','smart',function(i){
     var d=L.num(tl&&tl.duration);
     return d>0&&i.duration>=d/2}],
   ['smart:short','Smart: قصيرة < 2ث','smart',function(i){
     return i.duration<2}]];
  return defs.map(function(d){
   return {id:d[0],label:d[1],group:d[2],
    count:items.filter(d[3]).length,_fn:d[3]}})
   .filter(function(b){return b.id==='master'||b.count>0})},
 inBin:function(item,binId,tl){
  var found=MediaPoolLogic.bins([item],tl)
   .filter(function(b){return b.id===binId});
  if(found.length)return found[0].count>0;
  /* bin فارغ حاليًا (لا عناصر): لا عنصر ينتمي إليه */
  return binId==='master'},
 matches:function(item,query){
  var q=String(query||'').trim().toLowerCase();
  if(!q)return true;
  return [item.id,item.label,item.source,item.kind,item.track,
   item.trackName,item.text].join(' ').toLowerCase()
   .indexOf(q)>=0},
 filterSort:function(items,opts,tl){
  opts=opts||{};var L=MediaPoolLogic;
  var bin=L.bins(items,tl).filter(function(b){
   return b.id===(opts.bin||'master')})[0];
  var out=items.filter(function(i){
   return (!bin||bin._fn(i))&&L.matches(i,opts.query)});
  var key=['name','duration','kind','start'].indexOf(opts.sort)>=0
   ?opts.sort:'start';
  var dir=opts.dir===-1?-1:1;
  out.sort(function(a,b){
   var r=0;
   if(key==='name')r=a.label.localeCompare(b.label);
   else if(key==='duration')r=a.duration-b.duration;
   else if(key==='kind')r=a.kind.localeCompare(b.kind)
    ||a.start-b.start;
   else r=a.start-b.start;
   return (r||a.key.localeCompare(b.key))*dir});
  return out},
 metadata:function(item,tl){
  var L=MediaPoolLogic,NA='غير متاح';
  if(!item)return [];
  var audio=item.kind==='audio'?'كليب صوت'
   :(item.linked?'صوت مرتبط بالكليب':NA);
  return [
   ['الاسم',item.label||NA],
   ['المعرّف',item.id||NA],
   ['النوع',(L.KIND_LABEL[item.kind]||item.kind||NA)],
   ['المسار',(item.track||NA)
     +(item.trackName&&item.trackName!==item.track
       ?' — '+item.trackName:'')],
   ['البداية / النهاية',L.fmtDur(item.start)+' ← '
     +L.fmtDur(item.end)],
   ['المدة',L.fmtDur(item.duration)],
   ['ملف المصدر',item.source||NA],
   ['دخول/خروج المصدر',
     (item.sourceIn===null||item.sourceIn===undefined?NA
       :L.fmtDur(item.sourceIn))+' ← '
     +(item.sourceOut===null||item.sourceOut===undefined?NA
       :L.fmtDur(item.sourceOut))],
   ['الصوت',audio],
   ['fps المصدر',item.fps?String(item.fps):NA],
   ['fps المشروع',(tl&&tl.fps)?String(tl.fps):NA],
   ['أبعاد المصدر',(item.width&&item.height)
     ?item.width+'×'+item.height:NA],
   ['أبعاد المشروع',(tl&&tl.width&&tl.height)
     ?tl.width+'×'+tl.height:NA],
   ['النص',item.text||NA],
   ['تأثيرات مسجلة',item.effects.length
     ?item.effects.join('، '):'لا تأثيرات مسجلة']]}};
window.__rzMediaPoolLogic=MediaPoolLogic;
var host=document.getElementById('rzMediaPool');
if(!host)return;
var LS='storynox.mediapool.v1';
var state={bin:'master',query:'',sort:'start',dir:1,
 view:'grid',selKey:''};
try{var saved=JSON.parse(localStorage.getItem(LS)||'null');
 if(saved)Object.keys(state).forEach(function(k){
  if(saved[k]!==undefined)state[k]=saved[k]})}catch(_){}
if(['grid','list'].indexOf(state.view)<0)state.view='grid';
if(state.dir!==-1)state.dir=1;
var pro=document.createElement('div');pro.id='rzMediaPro';
pro.innerHTML='<b>Media Pool — كليبات المشروع</b>'+
 '<small>الحد المعلن: يعرض كليبات المشروع/العينة القائمة فقط؛ '+
 'بيانات المصدر (fps/أبعاد/ملف) تظهر فقط إن وجدت في بيانات '+
 'المشروع، وغيابها «غير متاح» بلا اختراع. في المصدّر المضّمن: '+
 'بيانات عيّنة داخل الملف.</small>'+
 '<div class="rzMpBar">'+
 '<input type="search" id="rzMpSearch" placeholder="بحث بالاسم/النوع/المصدر" aria-label="بحث Media Pool">'+
 '<select id="rzMpSort" aria-label="فرز Media Pool">'+
 '<option value="start">الفرز: البداية</option>'+
 '<option value="name">الفرز: الاسم</option>'+
 '<option value="duration">الفرز: المدة</option>'+
 '<option value="kind">الفرز: النوع</option></select>'+
 '<button type="button" id="rzMpDir">تصاعدي ↑</button>'+
 '<button type="button" id="rzMpGrid">Grid</button>'+
 '<button type="button" id="rzMpList">List</button>'+
 '<button type="button" id="rzMpClear">مسح البحث</button></div>'+
 '<div class="rzMpHead">Bins / Smart Bins</div>'+
 '<div id="rzMpBins"></div>'+
 '<div class="rzMpHead">Clips</div>'+
 '<div id="rzMpClips"></div>'+
 '<div class="rzMpHead">Metadata Inspector</div>'+
 '<div id="rzMpInspector"></div>'+
 '<div class="rzMpBar">'+
 '<button type="button" id="rzMpSource">معاينة في Source</button>'+
 '<button type="button" id="rzMpEdit">فتح في Edit</button></div>'+
 '<div id="rzMpStatus" aria-live="polite"></div>';
host.appendChild(pro);
function el(id){return document.getElementById(id)}
function esc(s){return String(s===undefined||s===null?'':s)
 .replace(/&/g,'&amp;').replace(/</g,'&lt;')
 .replace(/>/g,'&gt;').replace(/"/g,'&quot;')}
function timeline(){
 if(typeof TL!=='undefined'&&TL)return TL;
 return window.__EMBEDDED_TIMELINE__||null}
function save(){try{localStorage.setItem(LS,
 JSON.stringify(state))}catch(_){}}
var sig='',lastItems=[],lastFiltered=[];
function selected(){
 return lastItems.filter(function(i){
  return i.key===state.selKey})[0]||null}
function render(){
 var tl=timeline(),items=MediaPoolLogic.collect(tl);
 lastItems=items;
 var bins=MediaPoolLogic.bins(items,tl);
 if(!bins.some(function(b){return b.id===state.bin}))
  state.bin='master';
 var filtered=MediaPoolLogic.filterSort(items,state,tl);
 lastFiltered=filtered;
 el('rzMpBins').innerHTML=bins.map(function(b){
  return '<button type="button" data-mp-bin="'+esc(b.id)+
   '" aria-pressed="'+(state.bin===b.id)+'">'+esc(b.label)+
   ' <span class="rzMpCount">('+b.count+')</span></button>'})
  .join('');
 var thumbs=window.__EMBEDDED_THUMBS__||{};
 var clipsEl=el('rzMpClips');
 clipsEl.className=state.view==='list'?'rzMpList':'';
 clipsEl.innerHTML=filtered.length?filtered.map(function(i){
  var th=thumbs[i.id];
  return '<button type="button" class="rzMpClip" data-mp-clip="'+
   esc(i.key)+'" aria-pressed="'+(state.selKey===i.key)+'">'+
   '<span class="rzMpThumb"'+(th
     ?' style="background-image:url('+th+')"':'')+'>'+
   (th?'':esc((MediaPoolLogic.KIND_LABEL[i.kind]||i.kind||'?')
     .slice(0,1)))+'</span>'+
   '<b>'+esc(i.label)+'</b><small>'+
   esc(MediaPoolLogic.KIND_LABEL[i.kind]||i.kind)+' · '+
   esc(i.track)+' · '+MediaPoolLogic.fmtDur(i.duration)+
   ' · '+MediaPoolLogic.fmtDur(i.start)+'</small></button>'})
  .join(''):'<small>لا كليبات مطابقة للبحث/الـBin الحالي.</small>';
 var sel=selected();
 el('rzMpInspector').innerHTML=sel
  ?'<table>'+MediaPoolLogic.metadata(sel,tl).map(function(r){
     return '<tr><td>'+esc(r[0])+'</td><td>'+esc(r[1])+
      '</td></tr>'}).join('')+'</table>'
  :'<small>اختر كليبًا من الأعلى لعرض بياناته الوصفية.</small>';
 el('rzMpSearch').value=state.query;
 el('rzMpSort').value=state.sort;
 el('rzMpDir').textContent=state.dir===1?'تصاعدي ↑':'تنازلي ↓';
 el('rzMpGrid').setAttribute('aria-pressed',
  state.view==='grid'?'true':'false');
 el('rzMpList').setAttribute('aria-pressed',
  state.view==='list'?'true':'false');
 el('rzMpStatus').textContent='Media Pool: '+filtered.length+
  ' من '+items.length+' كليبًا · Bin: '+state.bin+
  (sel?' · المحدد: '+sel.id:'');
 if(document.body&&document.body.classList)
  document.body.classList.toggle('rz-list-view',
   state.view==='list');
 save()}
function refresh(force){
 var tl=timeline();
 var s=JSON.stringify([tl&&tl.name,tl&&tl.duration,
  MediaPoolLogic.collect(tl).map(function(i){
   return i.key+i.duration})]);
 if(force||s!==sig){sig=s;render()}}
function select(key,seekIt){
 state.selKey=key;render();
 var sel=selected();if(!sel)return;
 if(seekIt&&typeof seek==='function')seek(sel.start);
 /* ربط بالتايملاين القائم: نقر الكليب نفسه يحدده (SEL) */
 if(document.querySelectorAll){
  var found=null;
  document.querySelectorAll('.clip').forEach(function(x){
   if(!found&&x.title&&x.title.indexOf(sel.id+' ')===0)found=x});
  if(found&&found.click)found.click()}
 var info=el('rzMonitorInfo'),a=el('rzMonSource'),
  b=el('rzMonProgram');
 if(info)info.textContent='Source — '+sel.id+' · '+sel.kind+
  ' · '+MediaPoolLogic.fmtDur(sel.start)+' ← '+
  MediaPoolLogic.fmtDur(sel.end);
 if(a)a.setAttribute('aria-pressed','true');
 if(b)b.setAttribute('aria-pressed','false')}
el('rzMpBins').addEventListener('click',function(ev){
 var t=ev.target&&ev.target.closest
  ?ev.target.closest('[data-mp-bin]'):ev.target;
 var bin=t&&t.getAttribute?t.getAttribute('data-mp-bin'):null;
 if(!bin)return;state.bin=bin;render()});
el('rzMpClips').addEventListener('click',function(ev){
 var t=ev.target&&ev.target.closest
  ?ev.target.closest('[data-mp-clip]'):ev.target;
 var key=t&&t.getAttribute?t.getAttribute('data-mp-clip'):null;
 if(key)select(key,true)});
el('rzMpSearch').addEventListener('input',function(ev){
 state.query=ev.target.value;render();
 var q=el('rzMpSearch');if(q&&q.focus)q.focus()});
el('rzMpSort').addEventListener('change',function(ev){
 state.sort=ev.target.value;render()});
el('rzMpDir').addEventListener('click',function(){
 state.dir=state.dir===1?-1:1;render()});
el('rzMpGrid').addEventListener('click',function(){
 state.view='grid';render()});
el('rzMpList').addEventListener('click',function(){
 state.view='list';render()});
el('rzMpClear').addEventListener('click',function(){
 state.query='';state.bin='master';render()});
el('rzMpSource').addEventListener('click',function(){
 var sel=selected();
 if(!sel){el('rzMpStatus').textContent=
   'اختر كليبًا أولًا للمعاينة في Source';return}
 select(sel.key,true)});
el('rzMpEdit').addEventListener('click',function(){
 if(typeof rzSwitchPage==='function')rzSwitchPage('edit')});
window.__rzMediaPoolState=function(){
 return {state:JSON.parse(JSON.stringify(state)),
  total:lastItems.length,shown:lastFiltered.length,
  shownIds:lastFiltered.map(function(i){return i.id}),
  status:el('rzMpStatus').textContent,
  inspector:el('rzMpInspector').innerHTML}};
window.__rzMediaPoolRefresh=function(){refresh(true)};
refresh(true);
setInterval(function(){refresh(false)},1500);
})();
