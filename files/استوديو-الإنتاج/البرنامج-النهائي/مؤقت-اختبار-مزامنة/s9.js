
/* __FIXED_TIMELINE_SUBMENUS__ تايملاين ثابت وكل زر يفتح أدواته */
(function(){
"use strict";
var main=document.getElementById('rzMain');
var menu=document.getElementById('rzMenuBar');
var top=document.getElementById('rzTop');
var off=document.getElementById('rzOffline');
var bar=document.getElementById('rzPageBar');
if(!main||!bar)return;
/* ترتيب الشاشة الواحدة: قوائم، عنوان، مساحة عمل، أدوات فرعية،
   تايملاين ثابت، صفحات سفلية — كلها داخل ارتفاع الشاشة. */
if(menu)document.body.insertBefore(menu,document.body.firstChild);
if(top&&menu)menu.after(top);
if(off&&top)top.after(off);
if(off)off.after(main);else if(top)top.after(main);
var workspace=document.createElement('div');workspace.id='rzWorkspace';
workspace.setAttribute('aria-label','مساحة العمل');
while(main.firstChild)workspace.appendChild(main.firstChild);
main.appendChild(workspace);
var submenu=document.createElement('section');submenu.id='rzSubmenu';
submenu.setAttribute('role','toolbar');
submenu.setAttribute('aria-label','أدوات الزر المحدد');
submenu.innerHTML='<div id="rzSubmenuHead">'+
 '<span id="rzSubmenuTitle">أدوات</span>'+
 '<button type="button" id="rzSubmenuClose" aria-label="إغلاق الأدوات">×</button></div>'+
 '<div id="rzSubmenuTools"></div>';
main.appendChild(submenu);
var dock=document.createElement('section');dock.id='rzTimelineDock';
dock.setAttribute('aria-label','التايملاين الثابت');
dock.innerHTML='<div id="rzTimelineDockHead"><span>Timeline</span>'+
 '<small>ثابت أسفل مساحة العمل — Overview + تفصيلي، صوت منفصل عن صورة</small>'+
 '<button type="button" id="rzTimelineSize">تكبير / تصغير</button></div>'+
 '<div id="rzTimelineDockBody"></div>';
main.appendChild(dock);
document.body.appendChild(bar);
function timelineCard(){
 var tl=document.getElementById('dualTl')||document.getElementById('tl');
 return tl?(tl.closest('.card')||tl):null}
function dockTimeline(){
 var card=timelineCard(),host=document.getElementById('rzTimelineDockBody');
 if(card&&host&&card.parentNode!==host)host.appendChild(card);
 if(window.syncPlayhead)syncPlayhead()}
dockTimeline();
if(window.MutationObserver){
 var moving=false;
 new MutationObserver(function(){
  if(moving)return;var card=timelineCard();
  var host=document.getElementById('rzTimelineDockBody');
  if(card&&host&&card.parentNode!==host){
   moving=true;host.appendChild(card);moving=false;
   if(window.syncPlayhead)syncPlayhead()}
 }).observe(main,{childList:true,subtree:true})}
var sizeBtn=document.getElementById('rzTimelineSize');
if(sizeBtn)sizeBtn.addEventListener('click',function(){
 if(dock.classList.contains('expanded')){
  dock.classList.remove('expanded');dock.classList.add('compact')}
 else if(dock.classList.contains('compact')){
  dock.classList.remove('compact')}
 else dock.classList.add('expanded');
 if(window.syncPlayhead)syncPlayhead()});
/* أفعال الأدوات: [الاسم, النوع, الصفحة, العنصر] — كلها وظائف قائمة */
function A(label,page,id){return [label,'click',page,id]}
function F(label,page,id){return [label,'focus',page,id]}
var TOOLS={
 media:[F('المشاريع','media','projSel'),A('مشروع جديد','media','bNewProj'),
  A('تحديث المصادر','media','bSrcRefresh'),A('إضافة مصدر','media','bSrcAdd'),
  F('بحث المكتبة','media','libsearch'),A('اقتراحات B-roll','media','bBroll')],
 photo:[A('التقاط غلاف PNG','photo','rzCapture'),
  F('نص الغلاف','photo','rzCoverText'),A('Scopes','photo','rzScopesBtn'),
  A('إعادة Transform/Crop','photo','rzTransformReset'),
  F('شريط الفيلم','photo','rzFilmStrip')],
 cut:[A('قص عند المؤشر','cut','rzSplit'),A('حذف المحدد','cut','rzDelete'),
  A('تراجع','cut','rzUndo'),A('إعادة','cut','rzRedo'),
  A('فصل/ربط الصوت','cut','bUnlink'),F('الكابشن','cut','caps')],
 edit:[A('قص عند المؤشر','edit','bSplit'),A('حذف المحدد','edit','bDelete'),
  A('إضافة كليب','edit','bAddClip'),A('فصل/ربط الصوت','edit','bUnlink'),
  A('تراجع','edit','bUndo'),A('إعادة','edit','bRedo'),
  A('ملاحظة','edit','bNote'),A('جودة Q1-Q7','edit','bQuality')],
 fusion:[F('الطبقات','fusion','rzGfxList'),F('بطاقات المشهد','fusion','cards'),
  A('B-roll مقترح','fusion','bBroll'),F('مكتبة الملحقات','fusion','libsearch'),
  A('Preset موشن عمودي','fusion','rzMotionStyleBtn'),
  F('Inspector الجرافيك','fusion','rzGfxInspector')],
 color:[A('Scopes من الفريم','color','rzScopesBtn'),
  A('إعادة ضبط التلوين','color','rzColorReset'),
  A('قياس Q1-Q7','color','bQuality'),A('شارات Q لكل كليب','color','bQBadges')],
 fairlight:[A('كتم / إلغاء كتم','fairlight','rzMute'),
  F('مستوى الصوت','fairlight','rzVolume'),F('موجة الصوت','fairlight','wave'),
  A('فحص العلو والجودة','fairlight','bQuality')],
 deliver:[A('تصدير','deliver','bExport'),A('مهمة التصدير','deliver','bExportJob'),
  A('Proof','deliver','bProof'),A('جودة Q1-Q7','deliver','bQuality'),
  A('حفظ المراجعة','deliver','bReviewSave'),
  A('لوحة Regression','deliver','bRegression')],
 timeline:[A('تشغيل / إيقاف','edit','rzPlay'),A('البداية','edit','rzStart'),
  A('رجوع 5 ثوانٍ','edit','rzBack'),A('تقديم 5 ثوانٍ','edit','rzFwd'),
  A('النهاية','edit','rzEnd'),A('قص عند المؤشر','edit','bSplit'),
  A('تراجع','edit','bUndo'),A('إعادة','edit','bRedo')],
 graphics:[F('الطبقات','fusion','rzGfxList'),
  F('خصائص العنصر','fusion','rzGfxInspector'),
  A('Preset موشن عمودي','fusion','rzMotionStyleBtn'),
  A('B-roll مقترح','fusion','bBroll'),F('المكتبة','fusion','libsearch')],
 effects:[A('عنوان وموشن','fusion','rzMotionStyleBtn'),
  A('B-roll ومكتبة','fusion','bBroll'),F('كابشن متحرك','cut','caps'),
  A('تلوين وScopes','color','rzScopesBtn'),A('صوت ومؤثرات','fairlight','rzMute'),
  A('غلاف وصورة','photo','rzCapture')]};
var openKey=null;
function closeSubmenu(){
 openKey=null;submenu.classList.remove('open');
 document.querySelectorAll('[data-rz-submenu-key]').forEach(function(b){
  b.setAttribute('aria-expanded','false')})}
function runTool(tool){
 var page=tool[2],id=tool[3];
 if(page&&window.rzSwitchPage)rzSwitchPage(page);
 dockTimeline();
 var el=id&&document.getElementById(id);
 if(!el)return;
 revealPanelFor(el);
 if(tool[1]==='click')el.click();
 else{el.scrollIntoView({block:'nearest'});
  if(el.focus)el.focus()}}
function openSubmenu(key,title,tools){
 if(openKey===key){closeSubmenu();return}
 openKey=key;
 document.getElementById('rzSubmenuTitle').textContent=title;
 var host=document.getElementById('rzSubmenuTools');host.innerHTML='';
 tools.forEach(function(tool){
  var b=document.createElement('button');b.type='button';
  b.textContent=tool[0];b.setAttribute('data-rz-subtool',tool[3]||tool[0]);
  b.addEventListener('click',function(){runTool(tool)});
  host.appendChild(b)});
 submenu.classList.add('open');
 document.querySelectorAll('[data-rz-submenu-key]').forEach(function(b){
  b.setAttribute('aria-expanded',
   b.getAttribute('data-rz-submenu-key')===key?'true':'false')});
 dockTimeline()}
window.rzOpenSubmenu=openSubmenu;window.rzCloseSubmenu=closeSubmenu;
document.getElementById('rzSubmenuClose')
 .addEventListener('click',closeSubmenu);
function bindMain(btn,key,title,tools){
 if(!btn||btn.dataset.rzSubmenuBound)return;
 btn.dataset.rzSubmenuBound='1';
 btn.setAttribute('data-rz-submenu-key',key);
 btn.setAttribute('aria-haspopup','toolbar');
 btn.setAttribute('aria-expanded','false');
 btn.addEventListener('click',function(){openSubmenu(key,title,tools)})}
document.querySelectorAll('.rzPageBtn[data-rz-target]').forEach(function(b){
 var p=b.getAttribute('data-rz-target');
 bindMain(b,'page:'+p,'أدوات '+b.textContent.trim(),TOOLS[p]||TOOLS.edit)});
var MENU_TOOLS={File:'media',Edit:'edit',Clip:'cut',Timeline:'timeline',
 Fusion:'fusion',Color:'color',Fairlight:'fairlight',Deliver:'deliver',
 Workspace:'media'};
document.querySelectorAll('#rzMenuBar [data-rz-menu]').forEach(function(b){
 var name=b.textContent.trim();
 bindMain(b,'menu:'+name,'قائمة '+name,TOOLS[MENU_TOOLS[name]||'edit'])});
document.querySelectorAll('[data-rz-fx]').forEach(function(b){
 var p=b.getAttribute('data-rz-fx');
 bindMain(b,'fx:'+p+':'+b.textContent.trim(),
  'Effects — '+b.textContent.trim(),TOOLS.effects)});
document.querySelectorAll('[data-rz-gfx]').forEach(function(b){
 var k=b.getAttribute('data-rz-gfx');
 bindMain(b,'gfx:'+k,'Graphics — '+b.textContent.trim(),TOOLS.graphics)});
document.addEventListener('click',function(e){
 if(!openKey)return;
 if(e.target.closest('#rzSubmenu')||
    e.target.closest('[data-rz-submenu-key]'))return;
 closeSubmenu()});
document.addEventListener('keydown',function(e){
 if(e.key==='Escape')closeSubmenu()});

/* __APP_LAYOUT__ أزرار طي/إظهار البانلات والمخرجات داخل الشاشة */
var panelBtns={};
function syncPanelBtns(){
 var narrow=window.matchMedia('(max-width:900px)').matches;
 var st={left:narrow?document.body.classList.contains('rz-show-left')
   :!document.body.classList.contains('rz-hide-left'),
  right:narrow?document.body.classList.contains('rz-show-right')
   :!document.body.classList.contains('rz-hide-right'),
  out:document.body.classList.contains('rz-show-out')};
 Object.keys(panelBtns).forEach(function(k){
  panelBtns[k].setAttribute('aria-pressed',st[k]?'true':'false')})}
function relayout(){syncPanelBtns();
 if(window.requestAnimationFrame)requestAnimationFrame(function(){
  dockTimeline();if(window.syncPlayhead)syncPlayhead()});
 else{dockTimeline();if(window.syncPlayhead)syncPlayhead()}}
function revealPanelFor(el){
 var slot=el&&el.closest?el.closest('.rzSlot'):null;
 if(!slot)return;
 var name=slot.getAttribute('data-slot');
 if(name==='pool'||name==='layers'){
  document.body.classList.add('rz-show-left');
  document.body.classList.remove('rz-hide-left')}
 else if(name==='effects'||name==='inspector'||name==='side'){
  document.body.classList.add('rz-show-right');
  document.body.classList.remove('rz-hide-right')}
 else if(name==='out')document.body.classList.add('rz-show-out');
 else return;
 relayout()}
window.rzRevealPanelFor=revealPanelFor;
(function(){
 var host=top||menu;if(!host)return;
 var group=document.createElement('span');group.className='rzPanelToggles';
 group.setAttribute('role','group');
 group.setAttribute('aria-label','إظهار وطي البانلات');
 [['left','يسار','إظهار/طي البانل الأيسر (Media Pool/الطبقات)'],
  ['right','يمين','إظهار/طي البانل الأيمن (Effects/Inspector)'],
  ['out','المخرجات','إظهار/إخفاء درج المخرجات']].forEach(function(d){
  var b=document.createElement('button');b.type='button';
  b.textContent=d[1];b.title=d[2];
  b.setAttribute('data-rz-panel-toggle',d[0]);
  b.setAttribute('aria-pressed','false');
  b.addEventListener('click',function(){
   if(d[0]==='left'){
    document.body.classList.toggle('rz-hide-left');
    document.body.classList.toggle('rz-show-left')}
   else if(d[0]==='right'){
    document.body.classList.toggle('rz-hide-right');
    document.body.classList.toggle('rz-show-right')}
   else document.body.classList.toggle('rz-show-out');
   relayout()});
  panelBtns[d[0]]=b;group.appendChild(b)});
 host.appendChild(group);syncPanelBtns()})();
document.addEventListener('click',function(e){
 if(!window.matchMedia('(max-width:900px)').matches)return;
 if(e.target.closest('.rzPanelToggles')||e.target.closest('#rzSubmenu')
  ||e.target.closest('#rzPageBar')||e.target.closest('#rzMenuBar')
  ||e.target.closest('.rzSlot[data-slot="pool"]')
  ||e.target.closest('.rzSlot[data-slot="layers"]')
  ||e.target.closest('.rzSlot[data-slot="effects"]')
  ||e.target.closest('.rzSlot[data-slot="inspector"]')
  ||e.target.closest('.rzSlot[data-slot="side"]')
  ||e.target.closest('.rzSlot[data-slot="out"]'))return;
 if(document.body.classList.contains('rz-show-left')
  ||document.body.classList.contains('rz-show-right')
  ||document.body.classList.contains('rz-show-out')){
  document.body.classList.remove('rz-show-left','rz-show-right',
   'rz-show-out');relayout()}});
document.addEventListener('keydown',function(e){
 if(e.key==='Escape'){
  document.body.classList.remove('rz-show-left','rz-show-right',
   'rz-show-out');relayout()}});
window.addEventListener('resize',relayout,{passive:true});
window.addEventListener('orientationchange',relayout);
/* أدوات Edit ظاهرة افتراضيًا كشريط أدوات الصفحة، والتايملاين تحتها */
openSubmenu('page:edit','أدوات Edit',TOOLS.edit);
dockTimeline();
})();
