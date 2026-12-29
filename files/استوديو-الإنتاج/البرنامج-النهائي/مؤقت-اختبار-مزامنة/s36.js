
/* __DIRECT_MANIPULATION__ تحكم مباشر: سحب/مقاس/تدوير/قرص/كي فريم
   يحدّث حقول Edit Inspector ويستدعي آليتي زوم العارض والكي فريم */
(function(){
"use strict";
var DirectManipLogic={
 RANGES:{posX:[-100,100],posY:[-100,100],zoomX:[10,400],
  zoomY:[10,400],rotation:[-180,180],anchorX:[0,100],
  anchorY:[0,100],cropL:[0,45],cropR:[0,45],
  cropT:[0,45],cropB:[0,45]},
 KF_RANGES:{scale:[50,200],scaleX:[10,400],scaleY:[10,400],
  rotation:[-45,45],
  positionX:[-100,100],positionY:[-100,100]},
 HANDLES:{nw:[-1,-1],n:[0,-1],ne:[1,-1],e:[1,0],se:[1,1],
  s:[0,1],sw:[-1,1],w:[-1,0]},
 r1:function(v){return Math.round(v*10)/10},
 r3:function(v){return Math.round(v*1000)/1000},
 clamp:function(v,lo,hi,d){v=parseFloat(v);
  if(!isFinite(v))v=d;return Math.min(hi,Math.max(lo,v))},
 clampField:function(key,v){var r=DirectManipLogic.RANGES[key];
  return DirectManipLogic.r1(
   DirectManipLogic.clamp(v,r[0],r[1],key.indexOf('zoom')===0?100:0))},
 move:function(st,dx,dy,w,h){var L=DirectManipLogic;
  return {posX:L.clampField('posX',
    st.posX+(w>0?dx/w*100:0)),
   posY:L.clampField('posY',
    st.posY+(h>0?dy/h*100:0))}},
 resize:function(st,handle,dx,dy,w,h,link){var L=DirectManipLogic,
   d=L.HANDLES[handle]||[0,0],
   th=(st.rotation||0)*Math.PI/180,
   lx=dx*Math.cos(th)+dy*Math.sin(th),
   ly=-dx*Math.sin(th)+dy*Math.cos(th),
   zx=st.zoomX,zy=st.zoomY,
   /* TINY18: الحافة تتبع المؤشر لأي Anchor: مسافة الحافة عن
      Anchor كسرٌ من الإطار (مركزي=0.5 فيعيد *2 القديم حرفيًا) */
   ax=(st.anchorX===undefined?50:st.anchorX)/100,
   ay=(st.anchorY===undefined?50:st.anchorY)/100,
   fx=Math.max(.1,d[0]>0?1-ax:ax),
   fy=Math.max(.1,d[1]>0?1-ay:ay);
  if(d[0]&&w>0)zx=st.zoomX+d[0]*lx/(fx*w)*100;
  if(d[1]&&h>0)zy=st.zoomY+d[1]*ly/(fy*h)*100;
  if(link&&(d[0]||d[1])){
   var fs=[];
   if(d[0])fs.push(zx/st.zoomX);
   if(d[1])fs.push(zy/st.zoomY);
   var f=fs.reduce(function(a,b){return a+b},0)/fs.length;
   zx=st.zoomX*f;zy=st.zoomY*f}
  return {zoomX:L.clampField('zoomX',zx),
   zoomY:L.clampField('zoomY',zy)}},
 cropDrag:function(st,edge,dx,dy,w,h){var L=DirectManipLogic,
   d=L.HANDLES[edge]||[0,0],
   th=(st.rotation||0)*Math.PI/180,
   lx=dx*Math.cos(th)+dy*Math.sin(th),
   ly=-dx*Math.sin(th)+dy*Math.cos(th),
   out={cropL:st.cropL||0,cropR:st.cropR||0,
    cropT:st.cropT||0,cropB:st.cropB||0};
  if(d[0]<0&&w>0)out.cropL=out.cropL+lx/w*100;
  if(d[0]>0&&w>0)out.cropR=out.cropR-lx/w*100;
  if(d[1]<0&&h>0)out.cropT=out.cropT+ly/h*100;
  if(d[1]>0&&h>0)out.cropB=out.cropB-ly/h*100;
  ['cropL','cropR','cropT','cropB'].forEach(function(k){
   out[k]=L.clampField(k,out[k])});
  return out},
 cropRect:function(st){return {
  left:(st.cropL||0)+'%',right:(st.cropR||0)+'%',
  top:(st.cropT||0)+'%',bottom:(st.cropB||0)+'%'}},
 pictureRect:function(w,h,vw,vh){var L=DirectManipLogic;
  if(!(w>0&&h>0))return {x:0,y:0,width:0,height:0};
  if(!(vw>0&&vh>0))return {x:0,y:0,width:w,height:h};
  var sc=Math.min(w/vw,h/vh),pw=vw*sc,ph=vh*sc;
  return {x:L.r3((w-pw)/2),y:L.r3((h-ph)/2),
   width:L.r3(pw),height:L.r3(ph)}},
 cropLocal:function(st,w,h,base){var L=DirectManipLogic,
   b=base||{x:0,y:0,width:w,height:h};
  if(!(b.width>0&&b.height>0))return L.cropRect(st);
  function pc(v){return L.r3(v*100)+'%'}
  return {left:pc(((st.cropL||0)/100*w-b.x)/b.width),
   right:pc(1-((1-(st.cropR||0)/100)*w-b.x)/b.width),
   top:pc(((st.cropT||0)/100*h-b.y)/b.height),
   bottom:pc(1-((1-(st.cropB||0)/100)*h-b.y)/b.height)}},
 angleOf:function(cx,cy,x,y){
  return Math.atan2(y-cy,x-cx)*180/Math.PI},
 rotate:function(startRot,startAngle,curAngle,snap15){
  var L=DirectManipLogic,d=curAngle-startAngle;
  while(d>180)d-=360;while(d<-180)d+=360;
  var v=startRot+d;
  if(snap15)v=Math.round(v/15)*15;
  return L.clampField('rotation',v)},
 anchorPoint:function(st,w,h,viewer,base){var L=DirectManipLogic,
   ox=(st.anchorX===undefined?50:st.anchorX)/100*w
    +st.posX/100*w,
   oy=(st.anchorY===undefined?50:st.anchorY)/100*h
    +st.posY/100*h,
   vs=viewer&&viewer.scale>0?viewer.scale:1,
   tx=viewer?viewer.tx||0:0,ty=viewer?viewer.ty||0:0;
  return {x:L.r3(w/2+tx+vs*(ox-w/2)),
   y:L.r3(h/2+ty+vs*(oy-h/2))}},
 anchorDrag:function(st,dx,dy,w,h){var L=DirectManipLogic,
   /* TINY18: نقطة Anchor على الشاشة = anchor% من صندوق
      العنصر + Position، فتتبع المؤشر dx/w لا dx/(w*zoom)
      (كان يتخلف عند Zoom غير100)، وPosition يعوّض
      (RS-I)*dO فتبقى الصورة ثابتة أثناء سحب Anchor */
   ax0=st.anchorX===undefined?50:st.anchorX,
   ay0=st.anchorY===undefined?50:st.anchorY,
   ax=ax0+(w>0?dx/w*100:0),
   ay=ay0+(h>0?dy/h*100:0),
   snap1=function(v){var best=null;
    [33.3,50,66.7].forEach(function(t){
     if(Math.abs(v-t)<=1.5
      &&(best===null||Math.abs(v-t)<Math.abs(v-best)))best=t});
    return best},
   tx2=snap1(ax),ty2=snap1(ay),
   sx=tx2!==null,sy=ty2!==null,
   nax=L.clampField('anchorX',sx?tx2:ax),
   nay=L.clampField('anchorY',sy?ty2:ay),
   dox=(nax-ax0)/100*w,doy=(nay-ay0)/100*h,
   th=(st.rotation||0)*Math.PI/180,
   scx=(st.zoomX||100)/100,scy=(st.zoomY||100)/100,
   rsx=Math.cos(th)*scx*dox-Math.sin(th)*scy*doy,
   rsy=Math.sin(th)*scx*dox+Math.cos(th)*scy*doy;
  return {anchorX:nax,anchorY:nay,
   snappedX:sx,snappedY:sy,
   posX:L.clampField('posX',(st.posX||0)
    +(w>0?(rsx-dox)/w*100:0)),
   posY:L.clampField('posY',(st.posY||0)
    +(h>0?(rsy-doy)/h*100:0))}},
 clipAtPlayhead:function(sel,t){
  if(!sel||!isFinite(sel.start)||!isFinite(sel.end))return true;
  t=parseFloat(t);if(!isFinite(t))return true;
  return t>=sel.start-0.001&&t<=sel.end+0.001},
 aabb:function(st,w,h,viewer,base){var L=DirectManipLogic,
   r=L.frameRect(st,w,h,viewer,base),
   th=(st.rotation||0)*Math.PI/180,
   c=Math.abs(Math.cos(th)),sn=Math.abs(Math.sin(th)),
   aw=r.width*c+r.height*sn,ah=r.width*sn+r.height*c;
  return {left:L.r3(r.cx-aw/2),top:L.r3(r.cy-ah/2),
   right:L.r3(r.cx+aw/2),bottom:L.r3(r.cy+ah/2),
   cx:r.cx,cy:r.cy,width:L.r3(aw),height:L.r3(ah)}},
 snapMove:function(st,w,h,viewer,threshold,base){
  var L=DirectManipLogic,
   out={posX:st.posX,posY:st.posY,guideX:null,guideY:null};
  if(!w||!h)return out;
  var b=base||{x:0,y:0,width:w,height:h},
   r=L.aabb(st,w,h,viewer,b),
   vs=viewer&&viewer.scale>0?viewer.scale:1,
   tx=viewer?viewer.tx||0:0,ty=viewer?viewer.ty||0:0,
   thr=threshold===undefined?6:threshold,best=null,
   txs=[b.x,b.x+b.width/3,b.x+b.width/2,b.x+2*b.width/3,
    b.x+b.width].map(function(v){
    return w/2+tx+vs*(v-w/2)}),
   tys=[b.y,b.y+b.height/3,b.y+b.height/2,b.y+2*b.height/3,
    b.y+b.height].map(function(v){
    return h/2+ty+vs*(v-h/2)});
  [r.left,r.cx,r.right].forEach(function(f){
   txs.forEach(function(t){
    var d=t-f;
    if(Math.abs(d)<=thr&&(!best||Math.abs(d)<Math.abs(best.d)))
     best={d:d,t:t}})});
  if(best){out.posX=L.clampField('posX',
    st.posX+best.d/vs/w*100);out.guideX=best.t}
  best=null;
  [r.top,r.cy,r.bottom].forEach(function(f){
   tys.forEach(function(t){
    var d=t-f;
    if(Math.abs(d)<=thr&&(!best||Math.abs(d)<Math.abs(best.d)))
     best={d:d,t:t}})});
  if(best){out.posY=L.clampField('posY',
    st.posY+best.d/vs/h*100);out.guideY=best.t}
  return out},
 readout:function(st){var L=DirectManipLogic;
  return 'Pos '+L.r1(st.posX)+'/'+L.r1(st.posY)+'% Scale '
   +L.r1(st.effZoomX===undefined?st.zoomX:st.effZoomX)+'x'
   +L.r1(st.effZoomY===undefined?st.zoomY:st.effZoomY)
   +'% Rot '+L.r1(st.effRotation===undefined?st.rotation
    :st.effRotation)+'deg Anchor '
   +L.r1(st.anchorX===undefined?50:st.anchorX)+'/'
   +L.r1(st.anchorY===undefined?50:st.anchorY)+'%'},
 frameRect:function(st,w,h,viewer,base){var L=DirectManipLogic,
   b=base||{x:0,y:0,width:w,height:h},
   ax=(st.anchorX===undefined?50:st.anchorX)/100*w,
   ay=(st.anchorY===undefined?50:st.anchorY)/100*h,
   th=(st.rotation||0)*Math.PI/180,
   vx=st.zoomX/100*(b.x+b.width/2-ax),
   vy=st.zoomY/100*(b.y+b.height/2-ay),
   cx=ax+st.posX/100*w+vx*Math.cos(th)-vy*Math.sin(th),
   cy=ay+st.posY/100*h+vx*Math.sin(th)+vy*Math.cos(th),
   fw=b.width*st.zoomX/100,fh=b.height*st.zoomY/100,
   vs=viewer&&viewer.scale>0?viewer.scale:1,
   tx=viewer?viewer.tx||0:0,ty=viewer?viewer.ty||0:0,
   cvx=w/2+tx+vs*(cx-w/2),cvy=h/2+ty+vs*(cy-h/2);
  return {left:L.r3(cvx-fw*vs/2),top:L.r3(cvy-fh*vs/2),
   width:L.r3(fw*vs),height:L.r3(fh*vs),
   cx:L.r3(cvx),cy:L.r3(cvy),rotation:st.rotation||0}},
 pinchRatio:function(d0,d1){
  return d0>0&&d1>0?d1/d0:1},
 wheelDeltaYForRatio:function(ratio){
  ratio=parseFloat(ratio);
  if(!isFinite(ratio)||ratio<=0)return 0;
  return Math.round(-Math.log(ratio)/0.0015*1000)/1000},
 transferScale:function(zoomX,zoomY,gfxScale,link){
  var L=DirectManipLogic,g=L.clamp(gfxScale,50,200,100),
   effX=zoomX*g/100,effY=zoomY*g/100,
   ng=L.r3(L.clamp(effX,50,200,100));
  return {gfx:ng,
   zoomX:L.clampField('zoomX',effX*100/ng),
   zoomY:link?L.clampField('zoomX',effX*100/ng)
    :L.clampField('zoomY',effY*100/ng),
   effX:L.r3(effX),effY:L.r3(effY)}},
 transferRotation:function(eiRot,gfxRot){
  var L=DirectManipLogic,eff=eiRot+L.clamp(gfxRot,-45,45,0),
   ng=L.r3(L.clamp(eff,-45,45,0));
  return {gfx:ng,
   rotation:L.clampField('rotation',eff-ng),eff:L.r3(eff)}},
 cropPan:function(st,dx,dy){var L=DirectManipLogic,
   out={cropL:st.cropL||0,cropR:st.cropR||0,
    cropT:st.cropT||0,cropB:st.cropB||0};
  /* إزاحة نافذة القص بلا تغيير مقاسها: جهة تزيد ومقابلتها تنقص
     بنفس المقدار محصورًا بحدود الجهتين */
  var mx=Math.max(-out.cropL,Math.min(out.cropR,dx)),
   my=Math.max(-out.cropT,Math.min(out.cropB,dy));
  out.cropL=L.clampField('cropL',out.cropL+mx);
  out.cropR=L.clampField('cropR',out.cropR-mx);
  out.cropT=L.clampField('cropT',out.cropT+my);
  out.cropB=L.clampField('cropB',out.cropB-my);
  return out},
 anchorNudge:function(st,dx,dy){var L=DirectManipLogic;
  return {anchorX:L.clampField('anchorX',
    (st.anchorX===undefined?50:st.anchorX)+dx),
   anchorY:L.clampField('anchorY',
    (st.anchorY===undefined?50:st.anchorY)+dy)}},
 /* TINY21: نقطة المسار على الشاشة = نقطة Anchor نفسها عند
    Position الكي فريم (نفس anchorPoint/viewer فتتبع زوم
    العارض وبانه)، والقطعة خط مستقيم بين نقطتين متتاليتين
    (الاستيفاء الزمني ease/hold يبقى في المحرر، والخط وصل
    بصري بين النقاط لا منحنى زمني مدّعى) */
 motionScreen:function(pts,st,w,h,viewer,base){
  var L=DirectManipLogic;
  return (pts||[]).map(function(p){
   var a=L.anchorPoint({anchorX:st.anchorX,
    anchorY:st.anchorY,posX:p.posX,posY:p.posY},
    w,h,viewer,base);
   return {t:p.t,posX:p.posX,posY:p.posY,
    hasX:!!p.hasX,hasY:!!p.hasY,x:a.x,y:a.y}})},
 motionSegment:function(a,b){var L=DirectManipLogic;
  return {left:L.r3(a.x),top:L.r3(a.y),
   width:L.r3(Math.hypot(b.x-a.x,b.y-a.y)),
   angle:L.r3(Math.atan2(b.y-a.y,b.x-a.x)*180/Math.PI)}},
 motionDrag:function(start,dx,dy,w,h,snap){
  var L=DirectManipLogic,out=L.move(start,dx,dy,w,h);
  if(snap){if(Math.abs(out.posX)<=1.5)out.posX=0;
   if(Math.abs(out.posY)<=1.5)out.posY=0}
  return out},
 /* TINY22: Snap تحجيم لمقاس100% الفعّال بعتبة1.5% وتدوير
    للزوايا الأساسية 0/±90/180 بعتبة3° وCrop لصفر بعتبة0.8%
    (Alt أثناء السحب يتجاوزها)، وإرشادات تأطير محسوبة على
    الصورة الفعلية base ومحوّلة بزوم العارض وبانه مثل الإطار */
 snapZoom:function(v,thr){var t=thr===undefined?1.5:thr;
  return Math.abs(v-100)<=t?{v:100,snapped:true}
   :{v:DirectManipLogic.r1(v),snapped:false}},
 snapRotation:function(v,thr){var L=DirectManipLogic,
   t=thr===undefined?3:thr,best=null;
  [0,90,-90,180,-180].forEach(function(a){
   if(Math.abs(v-a)<=t
    &&(best===null||Math.abs(v-a)<Math.abs(v-best)))best=a});
  return best===null?{v:L.r1(v),snapped:false}
   :{v:best,snapped:true}},
 snapCrop:function(v,thr){var t=thr===undefined?0.8:thr;
  return Math.abs(v)<=t?{v:0,snapped:true}
   :{v:DirectManipLogic.r1(v),snapped:false}},
 guideRects:function(w,h,viewer,base){var L=DirectManipLogic,
   b=base||{x:0,y:0,width:w,height:h},
   vs=viewer&&viewer.scale>0?viewer.scale:1,
   tx=viewer?viewer.tx||0:0,ty=viewer?viewer.ty||0:0,
   X=function(x){return L.r3(w/2+tx+vs*(x-w/2))},
   Y=function(y){return L.r3(h/2+ty+vs*(y-h/2))},
   pic={left:X(b.x),top:Y(b.y),
    width:L.r3(b.width*vs),height:L.r3(b.height*vs)},
   safe=function(f){return {left:L.r3(pic.left+pic.width*f),
    top:L.r3(pic.top+pic.height*f),
    width:L.r3(pic.width*(1-2*f)),
    height:L.r3(pic.height*(1-2*f))}};
  return {pic:pic,
   thirdsX:[X(b.x+b.width/3),X(b.x+2*b.width/3)],
   thirdsY:[Y(b.y+b.height/3),Y(b.y+2*b.height/3)],
   centerX:X(b.x+b.width/2),centerY:Y(b.y+b.height/2),
   safe5:safe(0.05),safe10:safe(0.10)}},
 keyboard:function(st,key,shift,alt,link,opts){
  var L=DirectManipLogic,o=opts||{},
   horiz=key==='ArrowRight'?1:key==='ArrowLeft'?-1:0,
   vert=key==='ArrowDown'?1:key==='ArrowUp'?-1:0;
  if(!horiz&&!vert)return null;
  if(alt)return {rotation:L.clampField('rotation',
   st.rotation+(horiz||-vert)*(shift?15:1))};
  if(o.ctrl){var d=(horiz||-vert);
   if(link)return {zoomX:L.clampField('zoomX',st.zoomX+d),
    zoomY:L.clampField('zoomY',st.zoomY+d)};
   return horiz?{zoomX:L.clampField('zoomX',st.zoomX+d)}
    :{zoomY:L.clampField('zoomY',st.zoomY+d)}}
  var px=shift?10:1,
   sx=Math.max(.1,L.r1(px*100/(o.w>0?o.w:100))),
   sy=Math.max(.1,L.r1(px*100/(o.h>0?o.h:100)));
  return {posX:L.clampField('posX',st.posX+horiz*sx),
   posY:L.clampField('posY',st.posY+vert*sy)}}};
window.__rzDirectManipLogic=DirectManipLogic;
var L=DirectManipLogic;
function el(id){return document.getElementById(id)}
var wrap=el('previewWrap'),vid=el('vid');
if(!wrap||!vid)return;
function currentPage(){try{
  return document.body&&document.body.getAttribute
   ?document.body.getAttribute('data-rz-layout-page'):null}
 catch(_){return null}}
/* TINY17: مفعّل افتراضيًا في صفحات الصورة Edit/Photo/Fusion/
   Color (وغياب الصفحة = Edit الافتراضية) ومطفأ Media/Cut/
   Fairlight/Deliver؛ اختيار يدوي يُحترم داخل صفحته ويُعاد
   الافتراضي عند تبديلها لصفحة بلا اختيار يدوي */
function dmDefaultOn(pg){return pg===null||pg==='edit'
 ||pg==='photo'||pg==='fusion'||pg==='color'}
var dmPage=currentPage(),dmChoicePage=null,
 enabled=dmDefaultOn(dmPage),
 kfArmed=false,autoKey=false,panMode=false,
 cropMode=false,moreOn=false,noteOn=false,pathOn=true,
 guidesOn=false,snapNote='',
 pathSig='',pathSelT=null,dragMovedPath=false,
 statusTimer=null,
 spaceDown=false,
 drag=null,pinch=null,touches={},lastStatus='';
/* TINY19: حفظ محلي لتفضيلات الشريط فقط (Auto-Key/⋯)؛ التفعيل
   يبقى افتراضي الصفحة واختيارك اليدوي داخلها كما TINY17 */
function dmPrefsSave(){try{localStorage.setItem(
  'storynox.directManip.v1',JSON.stringify(
  {autoKey:autoKey,moreOn:moreOn,pathOn:pathOn,
  guidesOn:guidesOn}))}catch(_){}}
try{var _dmPrefs=JSON.parse(localStorage.getItem(
  'storynox.directManip.v1')||'null');
 if(_dmPrefs){autoKey=!!_dmPrefs.autoKey;
  moreOn=!!_dmPrefs.moreOn;
  if(_dmPrefs.pathOn!==undefined)pathOn=!!_dmPrefs.pathOn;
  guidesOn=!!_dmPrefs.guidesOn}}catch(_){}
var frame=document.createElement('div');
frame.id='rzDmFrame';frame.tabIndex=0;
frame.setAttribute('role','application');
frame.setAttribute('aria-label','إطار تحكم مباشر بالكليب: اسحب '
 +'للنقل مع Snap للمركز والحواف والثلث، المقابض للمقاس وShift أثناءها '
 +'لقفل النسبة، المقبض العلوي للتدوير وShift لقفزات 15 درجة، '
 +'نقطة Anchor للسحب، الأسهم لنقل 1px وShift+أسهم 10px '
 +'وCtrl+أسهم للمقاس وAlt+أسهم للتدوير، نقر مزدوج لتصفير '
 +'Position وZoom وRotation فقط');
frame.title='اسحب للنقل (Snap مركز/حواف/ثلث) · Shift+مقبض مقاس '
 +'= قفل نسبة · Shift+تدوير = 15° · نقر مزدوج = تصفير '
 +'Position/Zoom/Rotation فقط (لا Crop/Anchor/كي فريم)';
frame.innerHTML='<span class="rzDmStem"></span>'
 +Object.keys(L.HANDLES).map(function(h){
   return '<span class="rzDmHandle" data-rz-dm-handle="'+h
    +'" title="مقبض مقاس '+h+'"></span>'}).join('')
 +'<span class="rzDmHandle" data-rz-dm-handle="rotate" '
 +'title="مقبض تدوير الكليب"></span>';
wrap.appendChild(frame);
var cropFrame=document.createElement('div');
cropFrame.id='rzDmCropFrame';
cropFrame.setAttribute('aria-label','إطار Crop: اسحب الحواف أو '
 +'الزوايا لقص المعاينة وتحديث حقول Crop لحظيًا');
cropFrame.innerHTML=Object.keys(L.HANDLES).map(function(h){
  return '<span class="rzDmCropHandle" data-rz-dm-crop="'+h
   +'" title="مقبض Crop '+h+'"></span>'}).join('');
frame.appendChild(cropFrame);
var anchorEl=document.createElement('div');
anchorEl.id='rzDmAnchor';
anchorEl.title='نقطة Anchor: اسحبها على المعاينة لتغيير '
 +'Anchor X/Y في Inspector (تلتصق بالمركز 50/50 وأثلاث 33.3/66.7 '
 +'وPosition يعوّض فتبقى الصورة ثابتة) — نهاية السحب تكتب '
 +'مسارات Anchor وPosition عند ◆ المسلّح/Auto-Key';
anchorEl.setAttribute('aria-label',anchorEl.title);
wrap.appendChild(anchorEl);
var guideXEl=document.createElement('div');
guideXEl.id='rzDmGuideX';guideXEl.className='rzDmSnapGuide';
wrap.appendChild(guideXEl);
var guideYEl=document.createElement('div');
guideYEl.id='rzDmGuideY';guideYEl.className='rzDmSnapGuide';
wrap.appendChild(guideYEl);
var pathEl=document.createElement('div');pathEl.id='rzDmPath';
pathEl.setAttribute('aria-label','مسار حركة كي فريم Position: '
 +'اسحب أي نقطة ◆ لتحريك الكي فريم نفسه عند زمنه، نقر '
 +'مزدوج ينقل المؤشر الأحمر إليه، أسهم على النقطة المركزة '
 +'تزحزحها وDelete يحذف نقطتها X/Y معًا');
wrap.appendChild(pathEl);
var guidesEl=document.createElement('div');
guidesEl.id='rzDmGuides';
guidesEl.setAttribute('aria-label','إرشادات تأطير: أثلاث ومركز '
 +'وهوامش أمان 5% و10% فوق الصورة الفعلية');
[['rzDmSafe','data-rz-dm-safe','5','5%'],
 ['rzDmSafe','data-rz-dm-safe','10','10%'],
 ['rzDmGuideLine v','data-rz-dm-gl','tx0',''],
 ['rzDmGuideLine v','data-rz-dm-gl','tx1',''],
 ['rzDmGuideLine h','data-rz-dm-gl','ty0',''],
 ['rzDmGuideLine h','data-rz-dm-gl','ty1',''],
 ['rzDmGuideLine v ctr','data-rz-dm-gl','cx',''],
 ['rzDmGuideLine h ctr','data-rz-dm-gl','cy','']]
.forEach(function(pr){var e=document.createElement('div');
 e.className=pr[0];e.setAttribute(pr[1],pr[2]);
 if(pr[3]){var sm=document.createElement('small');
  sm.textContent=pr[3];e.appendChild(sm)}
 guidesEl.appendChild(e)});
wrap.appendChild(guidesEl);
function guideChild(attr,val){var cs=guidesEl.children||[];
 for(var i=0;i<cs.length;i++)
  if(cs[i].getAttribute
   &&cs[i].getAttribute(attr)===val)return cs[i];
 return null}
function renderGuides(w,h,v,base){
 guidesEl.classList.toggle('on',guidesOn);
 if(!guidesOn)return;
 var g=L.guideRects(w,h,v,base);guidesEl._g=g;
 [['5',g.safe5],['10',g.safe10]].forEach(function(pr){
  var e=guideChild('data-rz-dm-safe',pr[0]);if(!e)return;
  e.style.left=pr[1].left+'px';e.style.top=pr[1].top+'px';
  e.style.width=pr[1].width+'px';
  e.style.height=pr[1].height+'px'});
 [['tx0',g.thirdsX[0],'left'],['tx1',g.thirdsX[1],'left'],
  ['cx',g.centerX,'left'],['ty0',g.thirdsY[0],'top'],
  ['ty1',g.thirdsY[1],'top'],['cy',g.centerY,'top']]
 .forEach(function(pr){
  var e=guideChild('data-rz-dm-gl',pr[0]);if(!e)return;
  e.style[pr[2]]=pr[1]+'px';
  if(pr[2]==='left'){e.style.top=g.pic.top+'px';
   e.style.height=g.pic.height+'px'}
  else{e.style.left=g.pic.left+'px';
   e.style.width=g.pic.width+'px'}})}
var hudEl=document.createElement('div');hudEl.id='rzDmHud';
hudEl.setAttribute('aria-live','polite');
wrap.appendChild(hudEl);
/* دقة الحقول: خطوة 1% كانت تلغي كسور السحب والأسهم في
   المتصفح الحقيقي؛ 0.1% ≈ 1px على معاينة ~1000px */
['posX','posY','zoomX','zoomY','rotation','anchorX','anchorY',
 'cropL','cropR','cropT','cropB'].forEach(function(k){
 ['rzEi_','rzEiNum_'].forEach(function(p){
  var e=el(p+k);if(e)e.step='0.1'})});
var bar=document.createElement('div');bar.id='rzDmBar';
bar.innerHTML='<div class="rzDmRow">'
 +'<button type="button" id="rzDmToggle" aria-pressed="false" '
 +'title="Transform — تحكم مباشر: إطار حول الصورة فوق '
 +'المعاينة، سحب الجسم ينقل الكليب والمقابض تغيّر مقاسه '
 +'وتدويره في Edit Inspector (مفعّل افتراضيًا في '
 +'Edit/Photo/Fusion/Color ومطفأ Media/Cut/Fairlight/Deliver)">'
 +'تحكم</button>'
 +'<button type="button" id="rzDmKfAll" '
 +'title="◆ إضافة كي فريم الآن عند المؤشر الأحمر: Position '
 +'وscale وrotation وCrop وAnchor وOpacity معًا (13 خاصية) '
 +'عبر محرر الكي فريم">'
 +'◆</button>'
 +'<button type="button" id="rzDmCrop" class="rzDmWhenOn" aria-pressed="false" '
 +'title="وضع Crop مطفأ افتراضيًا: 8 مقابض حواف وزوايا داخل '
 +'الإطار تحدّث حقول Crop لحظيًا، ونهاية السحب تكتب مسارات '
 +'Crop عند ◆ المسلّح/Auto-Key">'
 +'Crop</button>'
 +'<button type="button" id="rzDmAutoKey" class="rzDmWhenOn" aria-pressed="false" '
 +'title="Auto-Key صريح: نهاية أي سحب نقل/مقاس/تدوير/Crop/'
 +'Anchor أو أسهم تكتب كي فريم عند المؤشر حتى بلا مسار موجود">'
 +'Auto-Key</button>'
 +'<label class="rzDmOp rzDmWhenOn" title="Opacity مباشر من المعاينة: '
 +'يحرّك منزلق Opacity القائم ويزامن الحقول، ونهاية التحريك '
 +'تكتب كي فريم Opacity عند ◆ المسلّح/Auto-Key/مسار مفعّل">'
 +'Op<input type="range" id="rzDmOpacity" min="0" max="100" '
 +'step="0.1" value="100" aria-label="Opacity مباشر من المعاينة">'
 +'</label>'
 +'<button type="button" id="rzDmMore" class="rzDmWhenOn" aria-pressed="false" '
 +'title="أدوات التحكم الإضافية: تسليح ◆ عند السحب وBypass '
 +'وربط المقاس وFlip H/V وBlend وتصفير وبان وزوم العارض">'
 +'⋯</button>'
 +'<button type="button" id="rzDmNoteBtn" aria-pressed="false" '
 +'title="الحدود المعلنة للتحكم المباشر">؟</button></div>'
 +'<div class="rzDmRow rzDmMore">'
 +'<button type="button" id="rzDmKf" aria-pressed="false" '
 +'title="عند تفعيله تكتب نهاية سحب النقل/المقاس/التدوير/'
 +'Crop/Anchor كي فريم عند المؤشر الأحمر عبر محرر الكي فريم '
 +'القائم">◆ سحب</button>'
 +'<button type="button" id="rzDmKfPrev" '
 +'title="الكي فريم السابق للخاصية الحالية في محرر الكي فريم '
 +'القائم (ينقل المؤشر الأحمر إليه)">⏮◆</button>'
 +'<button type="button" id="rzDmKfNext" '
 +'title="الكي فريم التالي للخاصية الحالية في محرر الكي فريم '
 +'القائم (ينقل المؤشر الأحمر إليه)">◆⏭</button>'
 +'<button type="button" id="rzDmKfDelete" '
 +'title="حذف الكي فريم المحدد في محرر الكي فريم القائم '
 +'للخاصية الحالية — اختره في الغراف/القائمة أولًا">🗑◆</button>'
 +'<button type="button" id="rzDmKfPrevAll" '
 +'title="الكي فريم السابق عبر كل مسارات الكليب المحدد '
 +'(13 خاصية): ينقل المؤشر الأحمر لأقرب زمن سابق">⏮◆كل</button>'
 +'<button type="button" id="rzDmKfNextAll" '
 +'title="الكي فريم التالي عبر كل مسارات الكليب المحدد '
 +'(13 خاصية): ينقل المؤشر الأحمر لأقرب زمن تالٍ">◆⏭كل</button>'
 +'<button type="button" id="rzDmKfDeleteAt" '
 +'title="حذف كل كي فريم عند المؤشر الأحمر الحالي ضمن '
 +'±0.021ث عبر كل المسارات (13 خاصية) — بنقرك الصريح فقط">'
 +'🗑◆@</button>'
 +'<button type="button" id="rzDmPathBtn" aria-pressed="true" '
 +'title="مسار حركة Position على المعاينة: نقاط ◆ كل كي '
 +'فريم موضع موصولة بخط، اسحب أي نقطة (حتى خارج المؤشر) '
 +'لتحريك الكي فريم نفسه عند زمنه، نقر مزدوج ينقل المؤشر '
 +'إليه، Shift أثناء السحب يلتصق بصفر المركز">مسار◆</button>'
 +'<button type="button" id="rzDmGuidesBtn" aria-pressed="false" '
 +'title="إرشادات تأطير فوق الصورة الفعلية: أثلاث ومركز '
 +'وهوامش أمان 5% و10% تتبع letterbox وزوم العارض، بلا '
 +'اعتراض نقر وتبقى ظاهرة في Deliver للتأطير قبل التصدير">'
 +'إرشادات</button>'
 +'<button type="button" id="rzDmBypass" aria-pressed="false" '
 +'title="Bypass: يبدّل تفعيل Edit Inspector نفسه فيتوقف '
 +'Transform/Crop عن المعاينة (وكي فريم scale/rotation يبقى) '
 +'بلا مساس بالقيم أو المسارات">Bypass</button>'
 +'<button type="button" id="rzDmLink" aria-pressed="false" '
 +'title="ربط Scale X/Y اختياري: يبدّل rzEiLinkZoom نفسه في '
 +'Inspector فتتحرك المقابض بنسبة واحدة">🔗 ربط</button>'
 +'<button type="button" id="rzDmFlipH" aria-pressed="false" '
 +'title="Flip Horizontal من المعاينة: يبدّل زر Flip نفسه في '
 +'Edit Inspector ويزامن aria-pressed ذهابًا وإيابًا">Flip H</button>'
 +'<button type="button" id="rzDmFlipV" aria-pressed="false" '
 +'title="Flip Vertical من المعاينة: يبدّل زر Flip نفسه في '
 +'Edit Inspector ويزامن aria-pressed ذهابًا وإيابًا">Flip V</button>'
 +'<select id="rzDmBlend" aria-label="Blend — Composite Mode" '
 +'title="Blend من المعاينة: يزامن منتقي Composite Mode نفسه '
 +'في Inspector بنفس خياراته، ويمزج ضد خلفية المعاينة"></select>'
 +'<button type="button" id="rzDmReset" '
 +'title="تصفير Inspector: Position 0 وZoom 100 وRotation 0 '
 +'وCrop 0 — لا يمس مسارات الكي فريم" '
 +'aria-label="تصفير Inspector">↺</button>'
 +'<button type="button" id="rzDmJson" '
 +'title="تصدير JSON للتحكم المباشر previewOnly: Position/'
 +'Scale/Rotation/Crop/Anchor/Opacity/Flip/Blend وزوم العارض، '
 +'بلا تطبيق تلقائي على التصدير">JSON</button>'
 +'<button type="button" id="rzDmPan" aria-pressed="false" '
 +'title="وضع بان زوم العارض البصري فقط: يعلّق إطار الكليب '
 +'فيسحب العارض المكبّر بآليته القائمة، ولا يغيّر مقاس الكليب">'
 +'✋ بان</button>'
 +'<button type="button" id="rzDmZoomOut" '
 +'title="تصغير زوم العارض البصري (لا يغيّر مقاس الكليب)">−</button>'
 +'<button type="button" id="rzDmZoomFit" '
 +'title="زوم عارض Fit بصري">Fit</button>'
 +'<button type="button" id="rzDmZoomIn" '
 +'title="تكبير زوم العارض البصري (Ctrl/Meta+عجلة أو قرص لمس '
 +'أيضًا؛ لا يغيّر مقاس الكليب)">+</button></div>'
 +'<div id="rzDmStatus" aria-live="polite"></div>'
 +'<div id="rzDmNote">الحد المعلن: معاينة حية — لا تدخل '
 +'التصدير تلقائيًا؛ تدخل فقط بمفتاح «تطبيق Transform/Crop/'
 +'كي فريم على التصدير» في Inspector (opt-in، هندسة الكليب '
 +'المحدد على البرنامج كاملًا). حدود clamp: Position ±100% '
 +'وZoom 10–400% وRotation ±180° وCrop 0–45% لكل جهة. '
 +'المقابض تغيّر مقاس الكليب، أما زوم العارض (Ctrl+عجلة أو قرص '
 +'لمس) فبصري فقط ولا يغيّر الكليب، وبانه بمسافة+سحب أو وضع '
 +'البان أو الزر الأوسط يعمل عند تكبير العارض فوق 100%. '
 +'مقابض المقاس تكتب scale وScale X/Y معًا عند تسليح ◆ أو '
 +'Auto-Key فلا يضيع تباين X/Y (الفعّال ScaleX×Scale/100)، '
 +'ومنزلق Op في الشريط يحرّك Opacity ويكتب كي فريمه عند '
 +'◆/Auto-Key/مسار مفعّل. Flip H/V وBlend في صف ⋯ يبدّلان '
 +'زرّي Flip ومنتقي Composite Mode نفسيهما في Inspector '
 +'ذهابًا وإيابًا وبنفس خياراته، وBlend يمزج ضد خلفية '
 +'المعاينة السوداء وMode غير normal يدخل التصدير عند '
 +'مفتاح التصدير opt-in بمزج ضد خلفية سوداء معلنة (بعض '
 +'أوضاعه geq بطيئة)، وFlip يدخل حالة Inspector التي '
 +'يقرأها المفتاح نفسه. '
 +'Position وCrop وAnchor تُكيَّف مسارات عند تسليح ◆ أو '
 +'Auto-Key (ويدخل التصدير بالمفتاح نفسه opt-in)، والإطار '
 +'تقريبي عند Anchor غير مركزي. كتابة ◆ تنقل المقاس/الدوران '
 +'الفعّال إلى مسار الكي فريم وتترك الباقي في Inspector حتى '
 +'لا يتضاعف. نقطة Anchor تُسحب فتتبع المؤشر وتلتصق بالمركز '
 +'والأثلاث وPosition يعوّض فتبقى الصورة ثابتة، ومقابض Crop '
 +'وAnchor تعكس الاستيفاء عند التشغيل/التنقل. سحب الجسم '
 +'يلتصق Snap بمركز المعاينة وحوافها '
 +'وأثلاثها بخطوط إرشاد بعتبة 6px، وعند دوران غير صفري '
 +'يُلتصق مركز/حواف صندوق AABB للإطار المدوّر، وShift أثناء '
 +'التحجيم يقفل النسبة وأثناء التدوير قفزات 15°. الأسهم تنقل '
 +'1px وShift+أسهم 10px بتقريب دقة الحقول 0.1%، وCtrl+أسهم '
 +'للمقاس وAlt+أسهم للتدوير. زر «◆» يكتب Position وscale '
 +'وrotation وCrop وAnchor وOpacity معًا (13 خاصية) عند '
 +'المؤشر، والنقر المزدوج '
 +'يصفّر Position/Zoom/Rotation فقط دون Crop أو Anchor أو '
 +'مسارات. الإطار حول الصورة الفعلية بلا أشرطة سوداء '
 +'(letterbox خارج الإطار)، وشريط تحكم الفيديو السفلي يبقى '
 +'قابلًا للنقر فلا يبدأ سحب نقل من أسفل 44px. مفعّل '
 +'افتراضيًا في Edit/Photo/Fusion/Color ومطفأ في '
 +'Media/Cut/Fairlight/Deliver، وتبديلك اليدوي داخل '
 +'الصفحة محترم. أزرار ⏮◆كل/◆⏭كل تنقّل عبر كل مسارات '
 +'الكليب (13 خاصية) و🗑◆@ يحذف ما عند المؤشر ضمن '
 +'±0.021s بنقرك الصريح فقط. Esc أو pointercancel أو قرص '
 +'لمس أثناء سحب يستعيد قيم البداية بلا كي فريم، وEsc على '
 +'منزلق Opacity يستعيد قيمته. في وضع Crop الأسهم تزحزح '
 +'نافذة القص وAlt+Shift+أسهم تحرّك Anchor. مسافة البان '
 +'تعمل فقط والإطار مركّز فلا تحجب التشغيل. زر JSON في ⋯ '
 +'يصدّر الحالة previewOnly وAuto-Key/⋯ محفوظان محليًا. '
 +'زر «مسار◆» في ⋯ يرسم نقاط كي فريم Position موصولة على '
 +'المعاينة: سحب أي نقطة يحرّك الكي فريم نفسه عند زمنه حتى '
 +'خارج المؤشر (المحور الناقص يُنشأ بقيمته المستوفاة، '
 +'والخط وصل بصري مستقيم لا منحنى ease زمني)، ونقرها '
 +'المزدوج ينقل المؤشر الأحمر لزمنها فيتزامن التايملاين، '
 +'وEsc/pointercancel أثناء سحبها يستعيد موضعها. '
 +'زر «إرشادات» في ⋯ يرسم أثلاثًا ومركزًا وهوامش أمان '
 +'5%/10% فوق الصورة الفعلية بلا اعتراض نقر. مقابض المقاس '
 +'تلتصق بمقاس 100% الفعّال بعتبة 1.5% والتدوير بالزوايا '
 +'0/±90/180 بعتبة 3° وCrop بصفر بعتبة 0.8%، وAlt أثناء '
 +'السحب يتجاوز الالتصاق. '
 +'Opacity من 0 إلى 100، وإطار '
 +'متقطع خافت يعني الكليب المحدد خارج المؤشر الأحمر.</div>';
wrap.appendChild(bar);
function num(id,d){var e=el(id),v=e?parseFloat(e.value):NaN;
 return isFinite(v)?v:d}
function state(){return {posX:num('rzEi_posX',0),
 posY:num('rzEi_posY',0),zoomX:num('rzEi_zoomX',100),
 zoomY:num('rzEi_zoomY',100),rotation:num('rzEi_rotation',0),
 anchorX:num('rzEi_anchorX',50),anchorY:num('rzEi_anchorY',50),
 cropL:num('rzEi_cropL',0),cropR:num('rzEi_cropR',0),
 cropT:num('rzEi_cropT',0),cropB:num('rzEi_cropB',0)}}
function linked(){var e=el('rzEiLinkZoom');
 return !!(e&&e.checked)}
function flipOn(id){var e=el(id);
 return !!(e&&e.getAttribute
  &&e.getAttribute('aria-pressed')==='true')}
function blendVal(){var e=el('rzEiMode');
 return e?e.value:'normal'}
function syncFlipBlend(){var fh=el('rzDmFlipH'),
  fv=el('rzDmFlipV'),bl=el('rzDmBlend');
 if(fh)fh.setAttribute('aria-pressed',
  flipOn('rzEiFlipH')?'true':'false');
 if(fv)fv.setAttribute('aria-pressed',
  flipOn('rzEiFlipV')?'true':'false');
 if(bl&&document.activeElement!==bl
  &&bl.value!==blendVal())bl.value=blendVal()}
function bypassed(){var e=el('rzEiEnabled');
 return !!(e&&!e.checked)}
function effState(){var st=state(),
 gs=L.clamp(num('rzGfxScale',100),50,200,100),
 gr=L.clamp(num('rzGfxRot',0),-45,45,0);
 st.gfxScale=gs;st.gfxRot=gr;
 st.effZoomX=L.r1(st.zoomX*gs/100);
 st.effZoomY=L.r1(st.zoomY*gs/100);
 st.effRotation=L.r1(st.rotation+gr);return st}
function frameState(){var st=effState();
 return {posX:st.posX,posY:st.posY,zoomX:st.effZoomX,
  zoomY:st.effZoomY,rotation:st.effRotation,
  anchorX:st.anchorX,anchorY:st.anchorY,
  cropL:st.cropL,cropR:st.cropR,cropT:st.cropT,
  cropB:st.cropB}}
function viewer(){try{
  var s=window.__rzViewerZoomState
   &&window.__rzViewerZoomState().program;
  if(s&&s.mode==='zoom')return {scale:s.scale,tx:s.tx,ty:s.ty,
   label:Math.round(s.scale*100)+'%'}
 }catch(_){}
 return {scale:1,tx:0,ty:0,label:'Fit'}}
function fireInput(e){try{
  e.dispatchEvent(new Event('input',{bubbles:true}))}
 catch(_){try{var ev=document.createEvent('Event');
   ev.initEvent('input',true,false);e.dispatchEvent(ev)}
  catch(__){}}}
function setField(key,val){val=L.clampField(key,val);
 var r=el('rzEi_'+key),n=el('rzEiNum_'+key);
 if(n)n.value=String(val);
 if(r){r.value=String(val);fireInput(r)}
 else if(n)fireInput(n);
 return val}
function setFields(obj){Object.keys(obj).forEach(function(k){
 setField(k,obj[k])});sync()}
function status(msg){lastStatus=msg||'';
 var e=el('rzDmStatus');if(e&&msg)e.textContent=msg;
 if(msg){bar.classList.toggle('showStatus',true);
  if(statusTimer&&typeof clearTimeout==='function')
   clearTimeout(statusTimer);
  if(typeof setTimeout==='function')
   statusTimer=setTimeout(function(){
    bar.classList.toggle('showStatus',!!drag)},2600)}}
function hideGuides(){
 guideXEl.classList.toggle('on',false);
 guideYEl.classList.toggle('on',false)}
function pictureBase(w,h){return L.pictureRect(w,h,
 vid.videoWidth||0,vid.videoHeight||0)}
function sync(){var pg=currentPage();
 if(pg!==dmPage){dmPage=pg;
  if(dmChoicePage!==pg){enabled=dmDefaultOn(pg);
   var tg=el('rzDmToggle');
   if(tg)tg.setAttribute('aria-pressed',
    enabled?'true':'false')}}
 var w=wrap.clientWidth||0,h=wrap.clientHeight||0,
  st=effState(),v=viewer(),base=pictureBase(w,h),
  r=L.frameRect(frameState(),w,h,v,base);
 frame.style.left=r.left+'px';frame.style.top=r.top+'px';
 frame.style.width=r.width+'px';frame.style.height=r.height+'px';
 frame.style.transform='rotate('+r.rotation+'deg)';
 var cr=L.cropLocal(st,w,h,base);
 cropFrame.style.left=cr.left;cropFrame.style.right=cr.right;
 cropFrame.style.top=cr.top;cropFrame.style.bottom=cr.bottom;
 cropFrame.classList.toggle('on',enabled&&cropMode
  &&!panMode&&!spaceDown);
 var ap=L.anchorPoint(frameState(),w,h,v,base);
 anchorEl.style.left=(ap.x-6)+'px';
 anchorEl.style.top=(ap.y-6)+'px';
 anchorEl.classList.toggle('on',enabled&&!panMode&&!spaceDown);
 var atPh=L.clipAtPlayhead(
  typeof SEL!=='undefined'?SEL:null,vid.currentTime||0);
 frame.classList.toggle('offplayhead',!atPh);
 hudEl.textContent=L.readout(st)
  +(snapNote?' · '+snapNote:'')
  +(atPh?'':' · الكليب خارج المؤشر الأحمر');
 var _op=el('rzDmOpacity');
 if(_op&&document.activeElement!==_op)
  _op.value=String(num('rzGfxOpacity',100));
 syncFlipBlend();
 hudEl.style.left=Math.max(0,r.left)+'px';
 hudEl.style.top=Math.max(0,r.top-22)+'px';
 hudEl.classList.toggle('on',!!drag);
 frame.classList.toggle('on',enabled);
 frame.classList.toggle('rotBelow',r.top<36);
 bar.classList.toggle('moreOn',moreOn);
 bar.classList.toggle('noteOn',noteOn);
 frame.classList.toggle('passthrough',
  panMode||spaceDown);
 frame.classList.toggle('bypassed',bypassed());
 renderPath(w,h,v,base);renderGuides(w,h,v,base);
 bar.classList.toggle('on',enabled||panMode);
 if(drag)status('Clip '+clipKey()+' X '+st.posX
  +'% Y '+st.posY
  +'% ZoomEff '+st.effZoomX+'x'+st.effZoomY
  +' RotEff '+st.effRotation
  +'deg Crop '+st.cropL+'/'+st.cropR+'/'+st.cropT+'/'+st.cropB
  +' | Viewer '+v.label+' (بصري فقط)')}
function refreshButtons(){
 el('rzDmToggle').setAttribute('aria-pressed',
  enabled?'true':'false');
 el('rzDmKf').setAttribute('aria-pressed',
  kfArmed?'true':'false');
 el('rzDmPan').setAttribute('aria-pressed',
  panMode?'true':'false');
 el('rzDmCrop').setAttribute('aria-pressed',
  cropMode?'true':'false');
 var lk=el('rzDmLink');
 if(lk)lk.setAttribute('aria-pressed',linked()?'true':'false');
 var ak=el('rzDmAutoKey');
 if(ak)ak.setAttribute('aria-pressed',autoKey?'true':'false');
 var bp=el('rzDmBypass');
 if(bp)bp.setAttribute('aria-pressed',bypassed()?'true':'false');
 var mr=el('rzDmMore');
 if(mr)mr.setAttribute('aria-pressed',moreOn?'true':'false');
 var pb=el('rzDmPathBtn');
 if(pb)pb.setAttribute('aria-pressed',pathOn?'true':'false');
 var gb=el('rzDmGuidesBtn');
 if(gb)gb.setAttribute('aria-pressed',
  guidesOn?'true':'false');
 var nb=el('rzDmNoteBtn');
 if(nb)nb.setAttribute('aria-pressed',noteOn?'true':'false');
 sync()}
(function(){var src=el('rzEiMode'),dst=el('rzDmBlend');
 if(!dst)return;var vals=[];
 if(src&&src.options&&src.options.length){
  for(var i=0;i<src.options.length;i++)
   vals.push(src.options[i].value)}
 else if(window.__rzEditInspectorLogic
  &&window.__rzEditInspectorLogic.MODES)
  vals=window.__rzEditInspectorLogic.MODES.slice();
 vals.forEach(function(m){
  var o=document.createElement('option');
  o.value=m;o.textContent=m;dst.appendChild(o)});
 dst.value=blendVal()})();
[['rzDmFlipH','rzEiFlipH','Flip H'],
 ['rzDmFlipV','rzEiFlipV','Flip V']].forEach(function(pair){
 var b=el(pair[0]);if(!b)return;
 b.addEventListener('click',function(){
  var t=el(pair[1]);
  if(!t||!t.click){status(pair[2]+': زر Flip في Inspector '
   +'غير موجود في هذه الصفحة — لم يتغير شيء');return}
  t.click();lastStatus='';refreshButtons();
  status(pair[2]+' '+(flipOn(pair[1])?'مفعّل':'مطفأ')
   +' — زامَن زر Inspector نفسه من المعاينة')})});
var blendSel=el('rzDmBlend');
if(blendSel)blendSel.addEventListener('change',function(){
 var src=el('rzEiMode');
 if(!src){status('Blend: منتقي Composite Mode في Inspector '
  +'غير موجود في هذه الصفحة — لم يتغير شيء');
  syncFlipBlend();return}
 src.value=blendSel.value;
 try{src.dispatchEvent(new Event('change',{bubbles:true}))}
 catch(_){fireInput(src)}
 lastStatus='';refreshButtons();
 status('Blend '+src.value+' — زامَن Composite Mode في '
  +'Inspector، ويمزج ضد خلفية المعاينة السوداء')});
/* تزامن عكسي فوري: Flip/Mode/تصفير Inspector ينعكس في الشريط
   (مستمعاتنا بعد مستمعات Inspector، والفاصل 200ms يلتقط تبديل
   الكليب أيضًا) */
['rzEiFlipH','rzEiFlipV','rzEiResetSec_Transform',
 'rzEiResetSec_Composite','rzEiResetAll','rzTransformReset'].forEach(function(id){
 var e=el(id);if(e)e.addEventListener('click',syncFlipBlend)});
var _eiMode=el('rzEiMode');
if(_eiMode)_eiMode.addEventListener('change',syncFlipBlend);
var opSlider=el('rzDmOpacity'),opStart=null,opCancelled=false;
if(opSlider){
 opSlider.addEventListener('focus',function(){
  opStart=opSlider.value;opCancelled=false});
 opSlider.addEventListener('pointerdown',function(){
  opStart=opSlider.value;opCancelled=false});
 opSlider.addEventListener('keydown',function(ev){
  if(ev.key!=='Escape'||opStart===null)return;
  ev.preventDefault();ev.stopPropagation();
  opCancelled=true;opSlider.value=opStart;
  var g0=el('rzGfxOpacity');
  if(g0){g0.value=opStart;fireInput(g0)}
  status('Esc: أُلغي تغيير Opacity واستُعيد '+opStart
   +'% — لا كي فريم كُتب')});
 opSlider.value=String(num('rzGfxOpacity',100));
 opSlider.addEventListener('input',function(){
  var g=el('rzGfxOpacity');
  if(g){g.value=opSlider.value;fireInput(g)}
  status('Opacity '+opSlider.value+'% — منزلق المعاينة '
   +'يزامن Opacity القائم')});
 opSlider.addEventListener('change',function(){
  if(opCancelled){opCancelled=false;opStart=null;return}
  opStart=null;
  if(kfArmed||autoKey||autoKeyActive('opacity'))
   writeKeyframe('opacity');
  else status('Opacity '+opSlider.value+'% في المعاينة — '
   +'فعّل ◆/Auto-Key لكتابة كي فريم Opacity')});
 /* لا يقاتل سحبًا/تشغيلًا/كابشن: داخل الشريط (inBar) وقيمته
    تعكس استيفاء كي فريم Opacity عند التشغيل/التنقل */
 ['rzGfxOpacity'].forEach(function(id){
  var e=el(id);if(e)e.addEventListener('input',function(){
   if(document.activeElement!==opSlider)
    opSlider.value=e.value})})}
el('rzDmToggle').addEventListener('click',function(){
 enabled=!enabled;dmChoicePage=currentPage();lastStatus='';
 if(enabled&&!el('rzEi_posX'))status('حقول Edit Inspector '
  +'غير موجودة في هذه الصفحة — الإطار بلا حقول يحدّثها');
 refreshButtons();
 if(enabled&&frame.focus)frame.focus()});
el('rzDmMore').addEventListener('click',function(){
 moreOn=!moreOn;dmPrefsSave();refreshButtons()});
el('rzDmNoteBtn').addEventListener('click',function(){
 noteOn=!noteOn;refreshButtons();
 if(noteOn)status('الحدود المعلنة ظاهرة أسفل أزرار التحكم')});
el('rzDmKf').addEventListener('click',function(){
 kfArmed=!kfArmed;lastStatus='';refreshButtons();
 status(kfArmed?'◆ مسلّح: نهاية سحب النقل/المقاس/التدوير/'
  +'Crop/Anchor تكتب كي فريم عند المؤشر الأحمر'
  :'◆ مطفأ: الكتابة فقط إن كان Auto-Key القائم فعّالًا '
  +'(مسار موجود ومفعّل)')});
el('rzDmKfAll').addEventListener('click',function(){
 if(!el('rzEi_posX')){status('◆ كتابة الكل: حقول Inspector '
  +'غير موجودة في هذه الصفحة — لم يُكتب شيء');return}
 var all=['positionX','positionY','scale','scaleX','scaleY',
  'rotation','cropL','cropR','cropT','cropB','anchorX',
  'anchorY','opacity'];
 var ok=writeBatch(all);
 if(kfGuardMsg){status(kfGuardMsg);return}
 status('◆ كتابة الكل @'+relTime()+'s: Position + scale '
  +'+ Scale X/Y + rotation + Crop + Anchor + Opacity — نجح '
  +ok+'/'+all.length
  +' عبر محرر الكي فريم القائم'
  +(ok<all.length
   ?' (الباقي تعذّر التحقق منه، لا ادعاء كتابة)':''))});
[['rzDmKfPrev','rzKfPrev','⏮◆ السابق'],
 ['rzDmKfNext','rzKfNext','◆⏭ التالي'],
 ['rzDmKfDelete','rzKfDelete','🗑◆ حذف المحدد']].forEach(
 function(pair){
 var b=el(pair[0]);if(!b)return;
 b.addEventListener('click',function(){
  var t=el(pair[1]);
  if(!t||!t.click){status(pair[2]+': محرر الكي فريم غير '
   +'موجود في هذه الصفحة — لم يتغير شيء');return}
  t.click();lastStatus='';sync();
  status(pair[2]+' عبر محرر الكي فريم القائم @'+relTime()+'s')})});
/* TINY17: تنقّل/حذف عبر كل المسارات بواجهة المحرر نفسه
   (__rzKeyframeAll) فتتزامن حالته الداخلية وlocalStorage؛
   الحذف بنقر صريح فقط ولا حذف آلي */
[['rzDmKfPrevAll',-1,'⏮◆كل'],['rzDmKfNextAll',1,'◆⏭كل']]
 .forEach(function(pair){
 var b=el(pair[0]);if(!b)return;
 b.addEventListener('click',function(){
  var api=window.__rzKeyframeAll;
  if(!api||!api.step){status(pair[2]+': محرر الكي فريم غير '
   +'موجود في هذه الصفحة — لم يتغير شيء');return}
  var r=api.step(pair[1]);lastStatus='';sync();
  status(r&&r.found?pair[2]+' @'+r.t+'s · '+r.count
    +' خاصية ('+r.props.join('/')+') عبر كل المسارات'
   :pair[2]+': لا كي فريم '+(pair[1]<0?'سابق':'تالٍ')
    +' عبر كل المسارات @'+relTime()+'s')})});
(function(){var b=el('rzDmKfDeleteAt');if(!b)return;
 b.addEventListener('click',function(){
  var api=window.__rzKeyframeAll;
  if(!api||!api.deleteAt){status('🗑◆@: محرر الكي فريم غير '
   +'موجود في هذه الصفحة — لم يُحذف شيء');return}
  var r=api.deleteAt();lastStatus='';sync();
  status(r&&r.removed?'🗑◆@ حُذف '+r.removed
    +' كي فريم @'+r.t+'s عبر '+r.props.length+' خاصية ('
    +r.props.join('/')+') — حُدّث الحفظ ومحرر الكي فريم'
   :'🗑◆@ لا كي فريم عند المؤشر @'+relTime()
    +'s ضمن ±0.021s عبر كل المسارات — لم يُحذف شيء')})})();
frame.addEventListener('dblclick',function(ev){
 if(!enabled||panMode||spaceDown)return;
 ev.preventDefault();ev.stopPropagation();
 setFields({posX:0,posY:0,zoomX:100,zoomY:100,rotation:0});
 status('نقر مزدوج: صُفّر Position/Zoom/Rotation فقط — '
  +'Crop وAnchor ومسارات الكي فريم لم تُمس')});
el('rzDmPathBtn').addEventListener('click',function(){
 pathOn=!pathOn;dmPrefsSave();lastStatus='';refreshButtons();
 status(pathOn?'مسار◆ ظاهر: اسحب أي نقطة Position لتحريك '
  +'الكي فريم نفسه عند زمنه'
  :'مسار◆ مخفي — نقاط الكي فريم لا تظهر على المعاينة')});
pathEl.addEventListener('dblclick',function(ev){
 var t=ev.target&&ev.target.getAttribute
  ?ev.target.getAttribute('data-rz-dm-path'):null;
 if(t===null||t===undefined)return;
 ev.preventDefault();ev.stopPropagation();
 var start=(typeof SEL!=='undefined'&&SEL
  &&isFinite(SEL.start))?SEL.start:0;
 vid.currentTime=start+parseFloat(t);
 pathSelT=parseFloat(t);pathSig='';
 status('◆ مسار @'+t+'s — نُقل المؤشر الأحمر إليه '
  +'فتزامن التايملاين والمعاينة');sync()});
pathEl.addEventListener('keydown',function(ev){
 var t=ev.target&&ev.target.getAttribute
  ?ev.target.getAttribute('data-rz-dm-path'):null;
 if(t===null||t===undefined)return;
 t=parseFloat(t);
 var pt=null;dmPathPoints().forEach(function(p){
  if(p.t===t)pt=p});
 if(!pt)return;
 if(ev.key==='Delete'||ev.key==='Backspace'){
  ev.preventDefault();ev.stopPropagation();
  dmPathWrite(t,0,0,true);pathSelT=null;pathSig='';
  status('حُذفت نقطة مسار Position @'+t+'s (X/Y معًا) '
   +'من المعاينة');sync();return}
 var arr={ArrowRight:[1,0],ArrowLeft:[-1,0],
  ArrowDown:[0,1],ArrowUp:[0,-1]}[ev.key];
 if(!arr)return;
 ev.preventDefault();ev.stopPropagation();
 var step=ev.shiftKey?10:1,
  np=L.motionDrag(pt,arr[0]*step,arr[1]*step,
   wrap.clientWidth||0,wrap.clientHeight||0,false);
 dmPathWrite(t,np.posX,np.posY,false);
 pathSelT=t;pathSig='';
 status('◆ مسار @'+t+'s = '+np.posX+'/'+np.posY
  +'% بالأسهم على النقطة');sync()});
el('rzDmGuidesBtn').addEventListener('click',function(){
 guidesOn=!guidesOn;dmPrefsSave();lastStatus='';
 refreshButtons();
 status(guidesOn?'إرشادات التأطير ظاهرة: أثلاث ومركز '
  +'وهوامش أمان 5%/10% فوق الصورة الفعلية'
  :'أُخفيت إرشادات التأطير')});
el('rzDmAutoKey').addEventListener('click',function(){
 autoKey=!autoKey;dmPrefsSave();lastStatus='';refreshButtons();
 status(autoKey?'Auto-Key مشغّل: نهاية سحب النقل/المقاس/'
  +'التدوير/Crop/Anchor والأسهم تكتب كي فريم عند المؤشر '
  +'الأحمر حتى بلا مسار موجود؛ Flip/Blend ثابتان لا يُكيَّفان '
  +'بـAuto-Key (بلا مسار كي فريم لهما بعد) — يبدّلان Inspector '
  +'فقط'
  :'Auto-Key مطفأ: الكتابة بـ◆ المسلّح أو مسار موجود مفعّل فقط')});
el('rzDmBypass').addEventListener('click',function(){
 var e=el('rzEiEnabled');
 if(!e){status('Bypass: حقول Inspector غير موجودة في هذه '
  +'الصفحة');return}
 e.checked=!e.checked;
 try{e.dispatchEvent(new Event('change',{bubbles:true}))}
 catch(_){fireInput(e)}
 lastStatus='';refreshButtons();
 status(bypassed()?'Bypass: Transform/Crop متوقفان عن المعاينة '
  +'— القيم والمسارات محفوظة، وكي فريم scale/rotation يبقى'
  :'Bypass مطفأ: Transform/Crop يحرّكان المعاينة من جديد')});
[['rzDmZoomOut','rzZoomProgramOut'],['rzDmZoomFit','rzZoomProgramFit'],
 ['rzDmZoomIn','rzZoomProgramIn']].forEach(function(pair){
 el(pair[0]).addEventListener('click',function(){
  var t=el(pair[1]);
  if(t&&t.click){t.click();lastStatus='';sync();
   status('زوم العارض '+viewer().label
    +' — بصري فقط، مقاس الكليب لم يتغير')}
  else status('زوم العارض: أزراره القائمة غير موجودة في هذه '
   +'الصفحة — جرّب Ctrl/Meta+عجلة أو قرص لمس')})});
el('rzDmPan').addEventListener('click',function(){
 panMode=!panMode;lastStatus='';refreshButtons();
 status(panMode?'وضع بان العارض: اسحب المعاينة المكبّرة '
  +'(زوم بصري، لا يغيّر مقاس الكليب)'
  :'وضع بان العارض مطفأ')});
el('rzDmLink').addEventListener('click',function(){
 var e=el('rzEiLinkZoom');
 if(!e){status('🔗 حقول Inspector غير موجودة في هذه الصفحة');
  return}
 e.checked=!e.checked;
 try{e.dispatchEvent(new Event('change',{bubbles:true}))}
 catch(_){fireInput(e)}
 lastStatus='';refreshButtons();
 status(linked()?'🔗 Scale X/Y مربوطان — المقابض بنسبة واحدة'
  :'🔗 Scale X/Y حران — كل محور وحده')});
el('rzDmReset').addEventListener('click',function(){
 setFields({posX:0,posY:0,zoomX:100,zoomY:100,rotation:0,
  cropL:0,cropR:0,cropT:0,cropB:0});
 status('↺ صُفّر Inspector (Position/Zoom/Rotation/Crop) — '
  +'مسارات الكي فريم لم تُمس، معاينة فقط')});
el('rzDmCrop').addEventListener('click',function(){
 cropMode=!cropMode;lastStatus='';
 if(cropMode){enabled=true;dmChoicePage=currentPage()}
 refreshButtons();
 if(cropMode&&!el('rzEi_cropL'))status('وضع Crop: حقول Crop '
  +'في Inspector غير موجودة في هذه الصفحة — المقابض بلا حقول');
 else status(cropMode?'وضع Crop: اسحب الحواف/الزوايا داخل الإطار '
  +'— حقول Crop تتحدث لحظيًا، ونهاية السحب تكتب مسارات Crop '
  +'عند ◆ المسلّح/Auto-Key'
  :'وضع Crop مطفأ — مقابضه مخفية ولا تعيق التشغيل أو الكابشن');
 if(cropMode&&frame.focus)frame.focus()});
function dmExportObj(){var st=state(),ef=effState();
 return {tool:'Story Nox Direct Manipulation',
  clip:clipKey(),previewOnly:true,
  note:'معاينة حية فقط — لا تدخل التصدير تلقائيًا؛ '
   +'التصدير opt-in بمفتاح Transform/Crop القائم',
  position:{x:st.posX,y:st.posY},
  scale:{x:st.zoomX,y:st.zoomY,effX:ef.effZoomX,
   effY:ef.effZoomY,linked:linked()},
  rotation:st.rotation,effRotation:ef.effRotation,
  crop:{l:st.cropL,r:st.cropR,t:st.cropT,b:st.cropB},
  anchor:{x:st.anchorX,y:st.anchorY},
  opacity:num('rzGfxOpacity',100),
  flipH:flipOn('rzEiFlipH'),flipV:flipOn('rzEiFlipV'),
  blend:blendVal(),viewerZoom:viewer().label,
  autoKey:autoKey,kfArmed:kfArmed}}
window.__rzDmExportObj=dmExportObj;
el('rzDmJson').addEventListener('click',function(){
 var obj=dmExportObj(),txt=JSON.stringify(obj,null,2);
 try{var blob=new Blob([txt],{type:'application/json'}),
  a=document.createElement('a');
  a.href=URL.createObjectURL(blob);
  a.download='direct-manipulation-'+obj.clip+'.json';
  document.body.appendChild(a);a.click();
  if(a.remove)a.remove();
  setTimeout(function(){URL.revokeObjectURL(a.href)},4000)}
 catch(_){}
 status('JSON previewOnly جاهز للكليب '+obj.clip
  +' — معاينة فقط، لا تطبيق تلقائي على التصدير')});
function clipKey(){return (typeof SEL!=='undefined'&&SEL&&SEL.id)
 ?String(SEL.id):'program'}
function relTime(){var start=(typeof SEL!=='undefined'&&SEL
  &&isFinite(SEL.start))?SEL.start:0;
 return L.r3(Math.max(0,(vid.currentTime||0)-start))}
function kfSaved(){try{
  return JSON.parse(localStorage.getItem(
   'storynox.keyframes.v1')||'null')}catch(_){return null}}
function autoKeyActive(prop){var s=kfSaved(),
  st=s&&s.states&&s.states[clipKey()];
 return !!(st&&st.enabled!==false&&st.tracks
  &&st.tracks[prop]&&st.tracks[prop].length)}
/* TINY20 حارس خارج المؤشر: كتابة ◆/Auto-Key كلها تمر هنا، فإن
   لم يكن الكليب المحدد عند المؤشر الأحمر لا كتابة إطلاقًا (لا
   زمن نسبي سالب/مقصوص لصفر ولا كي فريم خارج الكليب) مع حالة
   مسمّاة في الشريط؛ السحب/الأسهم يبقى يحرّر Inspector بلا كي
   فريم، والتنقل/الحذف عبر كل المسارات لا يمسّه الحارس. */
/* TINY21: طبقة بيانات المسار: واجهة محرر الكي فريم الداخلية
   أولًا (__rzKeyframePosition)، وإن غاب المحرر فحفظ محلي
   بنفس مخطط storynox.keyframes.v1 (لا حالة داخلية تدهسه) */
function dmPathPoints(){
 if(window.__rzKeyframePosition
  &&window.__rzKeyframePosition.points)
  try{return window.__rzKeyframePosition.points()}catch(_){}
 var sv=kfSaved(),cs=sv&&sv.states&&sv.states[clipKey()],
  tr=cs&&cs.tracks?cs.tracks:{},
  tx=tr.positionX||[],ty=tr.positionY||[],seen={},times=[],
  KL=window.__rzKeyframeLogic;
 tx.concat(ty).forEach(function(k){
  if(seen[k.t]===undefined){seen[k.t]=1;times.push(k.t)}});
 times.sort(function(a,b){return a-b});
 return times.map(function(t){return {t:t,
  posX:tx.length&&KL?KL.valueAt(tx,t):0,
  posY:ty.length&&KL?KL.valueAt(ty,t):0,
  hasX:tx.some(function(k){return k.t===t}),
  hasY:ty.some(function(k){return k.t===t})}})}
function dmPathWrite(t,x,y,remove){
 if(window.__rzKeyframePosition){
  return remove?window.__rzKeyframePosition.remove(t)
   :window.__rzKeyframePosition.move(t,x,y)}
 var sv=kfSaved()||{states:{}};sv.states=sv.states||{};
 var cs=sv.states[clipKey()]||{enabled:true,tracks:{}};
 cs.tracks=cs.tracks||{};
 ['positionX','positionY'].forEach(function(prop,i){
  var track=cs.tracks[prop]||[],found=false;
  if(remove){track=track.filter(function(k){
    return k.t!==t})}
  else{track.forEach(function(k){
    if(k.t===t){k.v=i?y:x;found=true}});
   if(!found)track.push({t:t,v:i?y:x,interp:'linear'});
   track.sort(function(a,b){return a.t-b.t})}
  cs.tracks[prop]=track});
 sv.states[clipKey()]=cs;
 try{localStorage.setItem('storynox.keyframes.v1',
  JSON.stringify(sv))}catch(_){}
 return remove?{t:t,removedX:true,removedY:true}
  :{t:t,posX:x,posY:y,full:false}}
function renderPath(w,h,v,base){
 var show=enabled&&pathOn&&!panMode&&!spaceDown;
 pathEl.classList.toggle('on',show);
 if(!show){if(pathSig){pathEl.innerHTML='';pathSig='';
   pathEl._pts=[]}return}
 var scr=L.motionScreen(dmPathPoints(),state(),w,h,v,base),
  rel=relTime(),
  sig=JSON.stringify([scr,Math.round(rel*20),pathSelT]);
 if(sig===pathSig)return;
 pathSig=sig;pathEl.innerHTML='';pathEl._pts=scr;
 for(var i=0;i+1<scr.length;i++){
  var sg=L.motionSegment(scr[i],scr[i+1]),
   seg=document.createElement('div');
  seg.className='rzDmPathSeg';
  seg.style.left=sg.left+'px';seg.style.top=sg.top+'px';
  seg.style.width=sg.width+'px';
  seg.style.transform='rotate('+sg.angle+'deg)';
  pathEl.appendChild(seg)}
 scr.forEach(function(pt){
  var d=document.createElement('div');
  d.className='rzDmPathDot'
   +(Math.abs(pt.t-rel)<=0.021?' cur':'')
   +(pathSelT===pt.t?' sel':'');
  d.tabIndex=0;
  d.setAttribute('role','button');
  d.setAttribute('data-rz-dm-path',String(pt.t));
  d.title='◆ Position @'+pt.t+'s = '+pt.posX+'/'+pt.posY
   +'% — اسحب لتحريك الكي فريم نفسه، نقر مزدوج للمؤشر، '
   +'Delete لحذف النقطة';
  d.setAttribute('aria-label',d.title);
  d.style.left=(pt.x-4.5)+'px';
  d.style.top=(pt.y-4.5)+'px';
  pathEl.appendChild(d)})}
var kfGuardMsg='';
function kfGuardStatus(){return '◆ محجوب — الكليب المحدد خارج '
 +'المؤشر الأحمر: لا كي فريم كُتب؛ حرّك المؤشر داخل الكليب '
 +'أولًا (تحرير Inspector يبقى بلا كي فريم)'}
function writeKeyframe(prop){
 if(!L.clipAtPlayhead(typeof SEL!=='undefined'?SEL:null,
   vid.currentTime||0)){
  kfGuardMsg=kfGuardStatus();status(kfGuardMsg);return false}
 var st=state(),t=relTime(),tr,gfxId;
 var fieldMap={positionX:'posX',positionY:'posY',cropL:'cropL',
  cropR:'cropR',cropT:'cropT',cropB:'cropB',
  anchorX:'anchorX',anchorY:'anchorY',
  scaleX:'zoomX',scaleY:'zoomY'};
 if(fieldMap[prop]){
  gfxId='rzEi_'+fieldMap[prop];
  if(!el(gfxId)){
   status('◆ تعذّر: حقل '+prop+' في Inspector غير موجود '
    +'في هذه الصفحة — لم تُكتب قيمة افتراضية');return false}
  tr={gfx:st[fieldMap[prop]]}}
 else if(prop==='opacity'){gfxId='rzGfxOpacity';
  if(!el(gfxId)){status('◆ تعذّر: منزلق Opacity غير موجود '
   +'في هذه الصفحة — لم تُكتب قيمة افتراضية');return false}
  tr={gfx:num('rzGfxOpacity',100)}}
 else if(prop==='scale'){tr=L.transferScale(st.zoomX,st.zoomY,
   num('rzGfxScale',100),linked());gfxId='rzGfxScale';
  setField('zoomX',tr.zoomX);
  if(!linked()||tr.zoomY!==tr.zoomX)setField('zoomY',tr.zoomY)}
 else{tr=L.transferRotation(st.rotation,num('rzGfxRot',0));
  gfxId='rzGfxRot';setField('rotation',tr.rotation)}
 var chip=document.querySelector
  ?document.querySelector('[data-rz-kf-prop="'+prop+'"]'):null;
 if(chip&&chip.click)chip.click();
 var slider=el(gfxId);
 if(slider){slider.value=String(tr.gfx);fireInput(slider)}
 var add=el('rzKfAdd'),via='rzKfAdd القائم';
 if(add&&add.click)add.click();
 else{via='localStorage بنفس مخطط الكي فريم (زر الإضافة غير '
   +'موجود، فلن يتحدث محرر الكي فريم حتى تبديل الكليب)';
  var s=kfSaved()||{states:{}};s.states=s.states||{};
  var cs=s.states[clipKey()]||{enabled:true,tracks:{
   scale:[],scaleX:[],scaleY:[],rotation:[],opacity:[],
   positionX:[],positionY:[],cropL:[],cropR:[],cropT:[],
   cropB:[],anchorX:[],anchorY:[]}};
  cs.tracks=cs.tracks||{scale:[],scaleX:[],scaleY:[],
   rotation:[],opacity:[],positionX:[],positionY:[],
   cropL:[],cropR:[],cropT:[],cropB:[],anchorX:[],anchorY:[]};
  var track=cs.tracks[prop]||[],found=false;
  track.forEach(function(k){if(k.t===t){k.v=tr.gfx;found=true}});
  if(!found)track.push({t:t,v:tr.gfx,interp:'linear'});
  track.sort(function(a,b){return a.t-b.t});
  cs.tracks[prop]=track;s.states[clipKey()]=cs;
  try{localStorage.setItem('storynox.keyframes.v1',
   JSON.stringify(s))}catch(_){}}
 var after=kfSaved(),ast=after&&after.states
  &&after.states[clipKey()],hit=null;
 if(ast&&ast.tracks&&ast.tracks[prop])
  ast.tracks[prop].forEach(function(k){
   if(Math.abs(k.t-t)<0.001)hit=k});
 sync();
 status(hit?'◆ '+prop+' @'+t+'s = '+hit.v+' عبر '+via
   +(fieldMap[prop]
    ?' — قيمة Inspector هي القيمة نفسها'
    :' — الباقي في Inspector حتى لا يتضاعف')
  :'◆ تعذّر التحقق من كتابة '+prop+' @'+t
   +'s في الحفظ المحلي — لا ادعاء كتابة');
 return !!hit}
function writeBatch(props){window.__rzDmKfBatch=true;
 kfGuardMsg='';
 var ok=0;try{props.forEach(function(p){
  if(writeKeyframe(p))ok++})}
 finally{window.__rzDmKfBatch=false}
 if(kfGuardMsg)status(kfGuardMsg);
 return ok}
function finishDrag(kind){
 hideGuides();
 if(kind==='path'){
  var pt2=null;dmPathPoints().forEach(function(p){
   if(p.t===pathSelT)pt2=p});
  if(dragMovedPath&&pt2)status('◆ مسار @'+pt2.t+'s = '
   +pt2.posX+'/'+pt2.posY+'% Position — حُرّك الكي فريم '
   +'نفسه على المعاينة وكُتب في محرر الكي فريم '
   +'(نقر مزدوج ينقل المؤشر إليه)');
  else if(pt2)status('◆ مسار @'+pt2.t+'s = '+pt2.posX+'/'
   +pt2.posY+'% محددة — اسحبها أو أسهم بعد تركيزها، '
   +'نقر مزدوج ينقل المؤشر إليها');
  dragMovedPath=false;sync();return}
 if(kind==='anchor'){
  if(kfArmed||autoKey||autoKeyActive('anchorX')
   ||autoKeyActive('anchorY')||autoKeyActive('positionX')
   ||autoKeyActive('positionY')){
   var okA=writeBatch(['anchorX','anchorY',
    'positionX','positionY']);
   if(okA===4)status('◆ Anchor X/Y @'+relTime()+'s = '
    +state().anchorX+'/'+state().anchorY
    +' + Position تعويضي '+state().posX+'/'+state().posY
    +' عبر rzKfAdd القائم — معاينة/تصدير opt-in')}
  else{var ast=state();
   status('Anchor '+ast.anchorX+'/'+ast.anchorY
    +'% في Inspector — فعّل ◆/Auto-Key لكتابة مساري Anchor');
   sync()}}
 else if(kind==='resize'){
  if(kfArmed||autoKey||autoKeyActive('scale')
   ||autoKeyActive('scaleX')||autoKeyActive('scaleY')){
   var okS=writeBatch(['scale','scaleX','scaleY']);
   var est=effState();
   if(kfGuardMsg)status(kfGuardMsg);
   else status('◆ Scale X/Y @'+relTime()+'s فعّال '
    +est.effZoomX+'x'+est.effZoomY+'% — نجح '+okS+'/3 '
    +'(scale + Scale X + Scale Y) عبر rzKfAdd القائم')}
  else{lastStatus='';sync()}}
 else if(kind==='rotate'){
  if(kfArmed||autoKey||autoKeyActive('rotation'))
   writeKeyframe('rotation');
  else{lastStatus='';sync()}}
 else if(kind==='move'&&(kfArmed||autoKey||autoKeyActive('positionX')
   ||autoKeyActive('positionY'))){
  var okP=writeBatch(['positionX','positionY']);
  if(okP===2)status('◆ Position X/Y @'+relTime()+'s = '
   +state().posX+'/'+state().posY
   +' عبر rzKfAdd القائم — معاينة فقط')}
 else if(kind==='crop'){
  if(kfArmed||autoKey||autoKeyActive('cropL')
   ||autoKeyActive('cropR')||autoKeyActive('cropT')
   ||autoKeyActive('cropB')){
   var okC=writeBatch(['cropL','cropR','cropT','cropB']);
   var cst2=state();
   if(kfGuardMsg)status(kfGuardMsg);
   else status('◆ Crop @'+relTime()+'s = '+cst2.cropL+'/'
    +cst2.cropR+'/'+cst2.cropT+'/'+cst2.cropB
    +' — نجح '+okC+'/4 عبر rzKfAdd القائم')}
  else{var cst=state();
   status('Crop '+cst.cropL+'/'+cst.cropR+'/'+cst.cropT+'/'
    +cst.cropB+' في Inspector — فعّل ◆/Auto-Key لكتابة '
    +'مسارات Crop')}}
 else{lastStatus='';sync()}}
function handleOf(ev){var t=ev.target;
 while(t&&t!==frame){
  if(t.getAttribute&&t.getAttribute('data-rz-dm-crop'))
   return 'crop:'+t.getAttribute('data-rz-dm-crop');
  if(t.getAttribute&&t.getAttribute('data-rz-dm-handle'))
   return t.getAttribute('data-rz-dm-handle');
  t=t.parentNode}
 return null}
function inBar(ev){var t=ev.target;
 while(t&&t!==wrap){if(t===bar)return true;t=t.parentNode}
 return false}
wrap.addEventListener('pointerdown',function(ev){
 if(ev.isTrusted===false)return;
 if(ev.pointerType==='touch'){
  touches[ev.pointerId]={x:ev.clientX,y:ev.clientY};
  if(Object.keys(touches).length===2){
   var pts=Object.keys(touches).map(function(k){
    return touches[k]});
   pinch={d:Math.hypot(pts[0].x-pts[1].x,pts[0].y-pts[1].y)};
   cancelDrag('قرص لمس: أُلغي السحب الجاري واستُعيدت '
    +'قيم البداية قبل زوم العارض — لا كي فريم كُتب');
   ev.preventDefault();ev.stopPropagation();return}}
 if(!enabled||inBar(ev))return;
 if(panMode||spaceDown||ev.button===1)return;
 if(ev.button!==0&&ev.pointerType!=='touch'
  &&ev.pointerType!=='pen')return;
 var hnd=handleOf(ev);
 if(hnd&&hnd.indexOf('crop:')===0&&!cropMode)return;
 var pathT=pathOn&&ev.target&&ev.target.getAttribute
  ?ev.target.getAttribute('data-rz-dm-path'):null;
 if(!hnd&&pathT===null&&ev.target!==frame
  &&ev.target!==anchorEl)return;
 var wr0=wrap.getBoundingClientRect
   ?wrap.getBoundingClientRect():{left:0,top:0,bottom:0};
 /* شريط تحكم الفيديو الأصلي أسفل المعاينة يبقى قابلًا للنقر:
    سحب الجسم لا يبدأ من أسفل44px (المقابض وAnchor تعمل) */
 if(!hnd&&ev.target===frame&&wr0.bottom
  &&ev.clientY>wr0.bottom-44)return;
 ev.preventDefault();ev.stopPropagation();
 var w=wrap.clientWidth||0,hh=wrap.clientHeight||0,
  base0=pictureBase(w,hh),
  r=L.frameRect(frameState(),w,hh,viewer(),base0),
  wr=wr0;
 var ap0=L.anchorPoint(frameState(),w,hh,viewer(),base0);
 var pathPt=null;
 if(pathT!==null){pathSelT=parseFloat(pathT);
  dmPathPoints().forEach(function(p){
   if(p.t===pathSelT)pathPt=p})}
 drag={startEff:effState(),kind:pathT!==null?'path'
   :ev.target===anchorEl
   ?'anchor':hnd==='rotate'?'rotate'
   :hnd&&hnd.indexOf('crop:')===0?'crop'
   :hnd?'resize':'move',
  pathT:pathT!==null?parseFloat(pathT):null,
  pathStart:pathPt?{posX:pathPt.posX,posY:pathPt.posY}:null,
  moved:false,
  handle:hnd&&hnd.indexOf('crop:')===0?hnd.slice(5):hnd,
  x:ev.clientX,y:ev.clientY,start:state(),base:base0,
  vs:viewer().scale||1,
  /* TINY18: التدوير حول نقطة Anchor نفسها لا مركز الإطار */
  cx:wr.left+ap0.x,cy:wr.top+ap0.y,
  a0:L.angleOf(wr.left+ap0.x,wr.top+ap0.y,
   ev.clientX,ev.clientY)};
 window.__rzDmDragging=true;
 try{wrap.setPointerCapture(ev.pointerId)}catch(_){}
 if(frame.focus)frame.focus()},{capture:true});
wrap.addEventListener('pointermove',function(ev){
 if(ev.isTrusted===false)return;
 if(ev.pointerType==='touch'&&touches[ev.pointerId]){
  touches[ev.pointerId]={x:ev.clientX,y:ev.clientY};
  if(pinch&&Object.keys(touches).length>=2){
   var pts=Object.keys(touches).map(function(k){
     return touches[k]}),
    d=Math.hypot(pts[0].x-pts[1].x,pts[0].y-pts[1].y),
    ratio=L.pinchRatio(pinch.d,d);
   pinch.d=d;
   ev.preventDefault();ev.stopPropagation();
   if(ratio!==1){var delta=L.wheelDeltaYForRatio(ratio),we;
    try{we=new WheelEvent('wheel',{deltaY:delta,ctrlKey:true,
      clientX:(pts[0].x+pts[1].x)/2,
      clientY:(pts[0].y+pts[1].y)/2,
      bubbles:true,cancelable:true})}
    catch(_){we=document.createEvent('Event');
     we.initEvent('wheel',true,true);we.deltaY=delta;
     we.ctrlKey=true;
     we.clientX=(pts[0].x+pts[1].x)/2;
     we.clientY=(pts[0].y+pts[1].y)/2}
    wrap.dispatchEvent(we);
    lastStatus='';sync()}
   return}}
 if(!drag)return;
 ev.preventDefault();ev.stopPropagation();
 var dx=(ev.clientX-drag.x)/drag.vs,
  dy=(ev.clientY-drag.y)/drag.vs,
  w=wrap.clientWidth||0,hh=wrap.clientHeight||0;
 if(drag.kind==='path'){
  if(!drag.moved&&Math.hypot(dx,dy)*drag.vs<3)return;
  drag.moved=true;
  var np2=L.motionDrag(drag.pathStart,dx,dy,w,hh,
    !!ev.shiftKey),
   wr2=dmPathWrite(drag.pathT,np2.posX,np2.posY,false);
  if(wr2&&wr2.full)status('◆ مسار ممتلئ عند @'+drag.pathT
   +'s — لم يُكتب محور دون الآخر');
  else status('◆ مسار @'+drag.pathT+'s = '+np2.posX+'/'
   +np2.posY+'% — الكي فريم نفسه يتحرك على المعاينة');
  sync()}
 else if(drag.kind==='crop'){
  var fw=w*drag.startEff.effZoomX/100,
   fh=hh*drag.startEff.effZoomY/100,
   co=L.cropDrag(drag.start,drag.handle,dx,dy,fw,fh),
   cd=L.HANDLES[drag.handle];
  snapNote='';
  if(!ev.altKey)['cropL','cropR','cropT','cropB']
   .forEach(function(k){var sc=L.snapCrop(co[k]);
    co[k]=sc.v;if(sc.snapped)snapNote='Crop Snap 0%'});
  if(cd[0]<0)setField('cropL',co.cropL);
  if(cd[0]>0)setField('cropR',co.cropR);
  if(cd[1]<0)setField('cropT',co.cropT);
  if(cd[1]>0)setField('cropB',co.cropB);
  sync()}
 else if(drag.kind==='anchor'){
  var ase=drag.startEff,
   ao=L.anchorDrag({anchorX:drag.start.anchorX,
    anchorY:drag.start.anchorY,posX:drag.start.posX,
    posY:drag.start.posY,zoomX:ase.effZoomX,
    zoomY:ase.effZoomY,rotation:ase.effRotation},
    dx,dy,w,hh);
  setFields({anchorX:ao.anchorX,anchorY:ao.anchorY,
   posX:ao.posX,posY:ao.posY})}
 else if(drag.kind==='move'){
  var mv=L.move(drag.start,dx,dy,w,hh),
   sn=L.snapMove({posX:mv.posX,posY:mv.posY,
    zoomX:drag.startEff.effZoomX,
    zoomY:drag.startEff.effZoomY,
    rotation:drag.startEff.effRotation,
    anchorX:drag.start.anchorX,anchorY:drag.start.anchorY},
    w,hh,viewer(),6,drag.base);
  setFields({posX:sn.posX,posY:sn.posY});
  guideXEl.style.left=(sn.guideX===null?0:sn.guideX)+'px';
  guideXEl.classList.toggle('on',sn.guideX!==null);
  guideYEl.style.top=(sn.guideY===null?0:sn.guideY)+'px';
  guideYEl.classList.toggle('on',sn.guideY!==null)}
 else if(drag.kind==='resize'){
  var se=drag.startEff,linkNow=linked()||!!ev.shiftKey,
   effStart={zoomX:se.effZoomX,zoomY:se.effZoomY,
    rotation:se.effRotation,
    anchorX:drag.start.anchorX,anchorY:drag.start.anchorY},
   out=L.resize(effStart,drag.handle,dx,dy,
    drag.base?drag.base.width:w,
    drag.base?drag.base.height:hh,linkNow),
   d=L.HANDLES[drag.handle],gs=se.gfxScale||100;
  snapNote='';
  if(!ev.altKey){var szx=L.snapZoom(out.zoomX),
    szy=L.snapZoom(out.zoomY);
   if((d[0]||linkNow)&&szx.snapped){
    out.zoomX=szx.v;snapNote='Scale Snap 100%'}
   if((d[1]||linkNow)&&szy.snapped){
    out.zoomY=szy.v;snapNote='Scale Snap 100%'}}
  if(d[0]||linkNow)setField('zoomX',out.zoomX*100/gs);
  if(d[1]||linkNow)setField('zoomY',out.zoomY*100/gs);
  sync()}
 else{var effRot=L.rotate(
   drag.startEff.effRotation,drag.a0,
   L.angleOf(drag.cx,drag.cy,ev.clientX,ev.clientY),
   !!ev.shiftKey);
  snapNote='';
  if(!ev.shiftKey&&!ev.altKey){
   var srot=L.snapRotation(effRot);
   if(srot.snapped){effRot=srot.v;
    snapNote='Rot Snap '+srot.v+'deg'}}
  setFields({rotation:effRot
   -(drag.startEff.gfxRot||0)})}},{capture:true});
function cancelDrag(msg){
 if(!drag)return false;
 var st0=drag.start;
 if(drag.kind==='path'&&drag.moved&&drag.pathStart){
  dmPathWrite(drag.pathT,drag.pathStart.posX,
   drag.pathStart.posY,false);pathSig=''}
 var wasPath=drag.kind==='path';
 drag=null;snapNote='';hideGuides();
 if(wasPath){window.__rzDmDragging=false;
  status('أُلغي سحب نقطة المسار واستُعيد موضع الكي فريم '
   +'الأصلي — لا تغيير باقٍ في المسار');sync();return true}
 setFields({posX:st0.posX,posY:st0.posY,zoomX:st0.zoomX,
  zoomY:st0.zoomY,rotation:st0.rotation,
  anchorX:st0.anchorX,anchorY:st0.anchorY,cropL:st0.cropL,
  cropR:st0.cropR,cropT:st0.cropT,cropB:st0.cropB});
 window.__rzDmDragging=false;
 status(msg||'أُلغي السحب واستُعيدت قيم البداية — '
  +'لا كي فريم كُتب');
 return true}
function endPointer(ev){
 if(ev.pointerType==='touch'){
  delete touches[ev.pointerId];
  if(Object.keys(touches).length<2)pinch=null}
 if(!drag)return;
 ev.preventDefault();ev.stopPropagation();
 var kind=drag.kind;dragMovedPath=!!drag.moved;drag=null;
 snapNote='';
 window.__rzDmDragging=false;finishDrag(kind)}
function cancelPointer(ev){
 if(ev.pointerType==='touch'){
  delete touches[ev.pointerId];
  if(Object.keys(touches).length<2)pinch=null}
 if(!drag)return;
 ev.preventDefault();ev.stopPropagation();
 cancelDrag('pointercancel: أُلغي السحب واستُعيدت قيم '
  +'البداية — لا كي فريم كُتب')}
wrap.addEventListener('pointerup',endPointer,{capture:true});
wrap.addEventListener('pointercancel',cancelPointer,
 {capture:true});
window.addEventListener('keydown',function(ev){
 var tg=ev.target||{};
 if(/INPUT|TEXTAREA|SELECT/.test(tg.tagName||'')
  ||tg.isContentEditable)return;
 if(ev.key==='Escape'&&(drag||enabled||panMode)){
  ev.preventDefault();ev.stopPropagation();
  if(drag){cancelDrag('Esc: أُلغي السحب واستُعيدت قيم '
    +'البداية — لا كي فريم كُتب')}
  else if(cropMode){cropMode=false;refreshButtons();
   status('Esc: خرج وضع Crop')}
  else if(panMode){panMode=false;refreshButtons();
   status('Esc: خرج وضع بان العارض')}
  else{enabled=false;dmChoicePage=currentPage();
   kfArmed=false;autoKey=false;refreshButtons();
   status('Esc: أُطفئ التحكم المباشر')}
  return}
 if(enabled&&document.activeElement===frame
  &&(ev.key===' '||ev.code==='Space')){
  if(!spaceDown){spaceDown=true;sync()}
  ev.preventDefault();ev.stopPropagation();return}
 if(!enabled||document.activeElement!==frame)return;
 var _arr={ArrowRight:[1,0],ArrowLeft:[-1,0],
  ArrowDown:[0,1],ArrowUp:[0,-1]}[ev.key];
 if(_arr&&ev.altKey&&ev.shiftKey){
  ev.preventDefault();ev.stopPropagation();
  setFields(L.anchorNudge(state(),_arr[0]*2,_arr[1]*2));
  if(kfArmed||autoKey||autoKeyActive('anchorX')
   ||autoKeyActive('anchorY'))
   writeBatch(['anchorX','anchorY']);
  else status('Anchor بالأسهم Alt+Shift: '
   +state().anchorX+'/'+state().anchorY+'%');
  return}
 if(_arr&&cropMode&&!ev.altKey&&!ev.ctrlKey&&!ev.metaKey){
  ev.preventDefault();ev.stopPropagation();
  var _step=ev.shiftKey?5:1;
  setFields(L.cropPan(state(),_arr[0]*_step,_arr[1]*_step));
  if(kfArmed||autoKey||autoKeyActive('cropL')
   ||autoKeyActive('cropR')||autoKeyActive('cropT')
   ||autoKeyActive('cropB'))
   writeBatch(['cropL','cropR','cropT','cropB']);
  else status('Crop بالأسهم: '+state().cropL+'/'
   +state().cropR+'/'+state().cropT+'/'+state().cropB);
  return}
 var out=L.keyboard(state(),ev.key,ev.shiftKey,ev.altKey,
  linked(),{w:wrap.clientWidth||0,h:wrap.clientHeight||0,
   ctrl:!!(ev.ctrlKey||ev.metaKey)});
 if(!out)return;
 ev.preventDefault();ev.stopPropagation();
 setFields(out);
 if(ev.altKey&&(kfArmed||autoKey||autoKeyActive('rotation')))
  writeKeyframe('rotation');
 else if((ev.ctrlKey||ev.metaKey)
   &&(kfArmed||autoKey||autoKeyActive('scale')
    ||autoKeyActive('scaleX')||autoKeyActive('scaleY')))
  writeBatch(['scale','scaleX','scaleY']);
 else if(!ev.altKey&&!ev.ctrlKey&&!ev.metaKey
   &&(kfArmed||autoKey
   ||autoKeyActive('positionX')||autoKeyActive('positionY'))){
  writeBatch(['positionX','positionY'])}},true);
window.addEventListener('keyup',function(ev){
 if(ev.key===' '||ev.code==='Space'){
  if(spaceDown){spaceDown=false;sync()}}},true);
['rzEi_posX','rzEi_posY','rzEi_zoomX','rzEi_zoomY',
 'rzEi_rotation','rzEi_anchorX','rzEi_anchorY','rzEiLinkZoom',
 'rzEi_cropL','rzEi_cropR','rzEi_cropT','rzEi_cropB',
 'rzGfxScale','rzGfxRot'].forEach(function(id){
 var e=el(id);if(e)e.addEventListener('input',function(){
  if(!drag){lastStatus='';sync()}})});
if(window.addEventListener)
 window.addEventListener('resize',sync);
window.__rzDirectManipState=function(){
 return {enabled:enabled,page:currentPage(),
  moreOn:moreOn,noteOn:noteOn,
  base:pictureBase(wrap.clientWidth||0,
   wrap.clientHeight||0),
  kfArmed:kfArmed,autoKey:autoKey,
  opacity:num('rzGfxOpacity',100),
  opacitySlider:el('rzDmOpacity')
   ?el('rzDmOpacity').value:null,
  bypassed:bypassed(),panMode:panMode,
  flipH:flipOn('rzEiFlipH'),flipV:flipOn('rzEiFlipV'),
  blend:blendVal(),
  blendOptions:el('rzDmBlend')
   ?el('rzDmBlend').children.length:0,
  cropMode:cropMode,exportObj:dmExportObj(),
  frameGuides:{on:guidesOn,rects:guidesEl._g||null,
   className:guidesEl.className},snapNote:snapNote,
  path:{on:pathOn,selT:pathSelT,points:dmPathPoints(),
   screen:pathEl._pts||[],
   className:pathEl.className,
   dots:pathEl.children?pathEl.children.filter(
    function(c){return c.getAttribute
     &&c.getAttribute('data-rz-dm-path')!==null
     &&c.getAttribute('data-rz-dm-path')!==undefined})
    .length:0},
  atPlayhead:L.clipAtPlayhead(
   typeof SEL!=='undefined'?SEL:null,vid.currentTime||0),
  spaceDown:spaceDown,state:state(),eff:effState(),linked:linked(),
  viewer:viewer(),status:el('rzDmStatus')
   ?el('rzDmStatus').textContent:'',
  cropFrame:{left:cropFrame.style.left,
   right:cropFrame.style.right,top:cropFrame.style.top,
   bottom:cropFrame.style.bottom,className:cropFrame.className},
  anchor:{left:anchorEl.style.left,top:anchorEl.style.top,
   className:anchorEl.className},
  hud:{text:hudEl.textContent,className:hudEl.className,
   left:hudEl.style.left,top:hudEl.style.top},
  guides:{x:{left:guideXEl.style.left,
    className:guideXEl.className},
   y:{top:guideYEl.style.top,className:guideYEl.className}},
  frame:{left:frame.style.left,top:frame.style.top,
   width:frame.style.width,height:frame.style.height,
   transform:frame.style.transform,
   className:frame.className}}};
refreshButtons();
setInterval(sync,200);
})();
