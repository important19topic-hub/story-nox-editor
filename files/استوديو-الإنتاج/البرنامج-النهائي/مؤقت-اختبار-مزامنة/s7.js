
/* __DUAL_TIMELINE__ تطبيق المصغرات/الموجة المضمّنة بعد كل load */
(function(){
function applyEmbedded(){
 var thumbs=window.__EMBEDDED_THUMBS__||{};
 document.querySelectorAll('.clip').forEach(function(el){
  var id=el.dataset?el.dataset.clipId:null;
  if(id&&thumbs[id]){var f=el.querySelector('.filmstrip');
   if(f)f.style.backgroundImage='url('+thumbs[id]+')';
   el.style.backgroundImage='none'}});
 var peaks=(window.__EMBEDDED_WAVE__||{}).peaks||[];
 if(peaks.length)document.querySelectorAll('canvas.waveClip')
  .forEach(function(cv){
   var x=cv.getContext('2d');x.clearRect(0,0,cv.width,cv.height);
   x.fillStyle='#37d67a';
   var bw=cv.width/Math.max(peaks.length,1);
   peaks.forEach(function(v,i){var h=Math.max(v*cv.height,1);
    x.fillRect(cv.width-(i+1)*bw,(cv.height-h)/2,
     Math.max(bw-1,1),h)})});
 if(window.syncPlayhead)syncPlayhead()}
window.__applyEmbeddedTimeline=applyEmbedded;
if(typeof load==='function'){var _dualLoad=load;
 load=async function(){var r=await _dualLoad.apply(this,arguments);
  applyEmbedded();return r}}
applyEmbedded();
})();
