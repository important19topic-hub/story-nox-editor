
/* __CAPOVERLAY__ */
(function(){
var clampY=function(y){return Math.min(0.95,Math.max(0.05,y))};
var ratioFromDrag=function(startRatio,dyPx,heightPx){
 if(!heightPx||heightPx<=0)return clampY(startRatio);
 return clampY(startRatio+dyPx/heightPx)};
globalThis.CapOverlayLogic={clampY:clampY,ratioFromDrag:ratioFromDrag,
 Y_MIN:0.05,Y_MAX:0.95,Y_DEFAULT:0.82};
var el=document.getElementById('capoverlay');
var wrap=document.getElementById('previewWrap');
var vid=document.getElementById('vid');
if(!el||!wrap||!vid||typeof api!=='function')return;
var savedY=0.82,liveY=0.82,captions=[],dragging=false;
var startClientY=0,startRatio=0.82;
function render(y){liveY=clampY(y);el.style.top=(liveY*100)+'%';
 el.setAttribute('aria-valuenow',String(Math.round(liveY*100)))}
function capText(){var t=vid.currentTime||0;
 var c=captions.find(function(x){return t>=x.start&&t<x.end})||captions[0];
 var tx=c?String(c.text||'').replace(/\*\*/g,''):'لا كابشن في المشروع';
 document.getElementById('capoverlayText').textContent=tx}
function sync(tl){if(!tl)return;
 if(typeof tl.caption_y_ratio==='number')savedY=clampY(tl.caption_y_ratio);
 captions=tl.captions||[];if(!dragging)render(savedY);capText()}
function save(y){var target=Math.round(clampY(y)*1000)/1000;
 return api('/api/project/caption-pos',{y_ratio:target}).then(function(r){
  savedY=clampY(r.caption_y_ratio);render(savedY);
  if(r.timeline)sync(r.timeline);
  show('حُفظ موضع الكابشن عند '+Math.round(savedY*100)+'% من ارتفاع الإطار');
 }).catch(function(e){render(savedY);show('خطأ: '+e.message)})}
el.addEventListener('pointerdown',function(e){
 if(e.button!==undefined&&e.button!==0)return;
 dragging=true;startClientY=e.clientY;startRatio=liveY;
 el.classList.add('dragging');
 try{el.setPointerCapture(e.pointerId)}catch(_){}
 e.preventDefault()});
el.addEventListener('pointermove',function(e){
 if(!dragging)return;
 render(ratioFromDrag(startRatio,e.clientY-startClientY,
  wrap.getBoundingClientRect().height))});
el.addEventListener('pointerup',function(e){
 if(!dragging)return;dragging=false;el.classList.remove('dragging');
 if(Math.abs(liveY-savedY)<0.001){render(savedY);return}
 save(liveY)});
el.addEventListener('pointercancel',function(){
 dragging=false;el.classList.remove('dragging');render(savedY)});
el.addEventListener('keydown',function(e){
 if(e.key==='ArrowUp'){e.preventDefault();save(savedY-0.01)}
 else if(e.key==='ArrowDown'){e.preventDefault();save(savedY+0.01)}});
vid.addEventListener('timeupdate',capText);
if(typeof load==='function'){var _load0=load;
 load=async function(){var r=await _load0.apply(this,arguments);
  try{sync(TL)}catch(_){}return r}}
api('/api/timeline').then(sync).catch(function(){});
render(savedY);
})();
