
/* __RESOLVE_UI__ صفحات Media..Deliver تنقل البطاقات القائمة نفسها */
(function(){
var PAGES=[
 ['media','Media','#e08a4c','M4 7h16M4 7v13h16V7M4 7l2-3h12l2 3M9 20v-6l6 3-6 3z'],
 ['photo','Photo','#c46ac4','M4 8h3l2-3h6l2 3h3v11H4zM12 16a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z'],
 ['cut','Cut','#5b8fc4','M6 4v16M6 12h13M13 5l6 14M5 8l4 4-4 4'],
 ['edit','Edit','#4fae62','M3 8h18M3 16h18M12 4v16M7 8v8M17 8v8'],
 ['fusion','Fusion','#f0d94c','M5 19L15 9l4 4L9 23zM17 4l.7 1.8L19.5 6.5l-1.8.7L17 9l-.7-1.8L14.5 6.5l1.8-.7z'],
 ['color','Color','#e35b7a','M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 12h.01M7 9h.01M17 9h.01M8 16h.01M16 16h.01'],
 ['fairlight','Fairlight','#4fd6a5','M9 18V6l10-2v11M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM19 15a3 3 0 1 1-6 0 3 3 0 0 1 6 0z'],
 ['deliver','Deliver','#e35b5b','M12 15c5-2 7-7 7-11-4 0-9 2-11 7l-3 1 4 4 1-3c.6.7 1.3 1.4 2 2zM9 15c-2 1-3 4-3 6 2 0 5-1 6-3']];
var cardOf=function(id){var e=document.getElementById(id);
 return e?(e.closest('.card')||e):null};
var N={projects:cardOf('projSel'),preview:cardOf('vid'),wave:cardOf('wave'),
 notes:cardOf('noteText'),timeline:cardOf('tl'),caps:cardOf('caps'),
 cards:cardOf('cards'),out:cardOf('out'),thumb:cardOf('thumbStrip'),
 notesTl:cardOf('bNoteUndo'),q:cardOf('bQBadges'),
 exportProg:cardOf('bExportJob'),sources:cardOf('srcSel'),
 save:cardOf('saveState'),review:cardOf('reviewList'),
 regression:cardOf('regressionDash'),broll:cardOf('bBroll'),
 library:cardOf('libsearch')};
function panel(id,title,html){var d=document.createElement('div');
 d.className='card';d.id=id;d.setAttribute('dir','rtl');
 d.innerHTML='<b>'+title+'</b>'+html;return d}
N.photoPanel=panel('rzPhotoPanel','صورة / غلاف من المعاينة',
 '<div class="rzSliderRow"><label>نص الغلاف</label>'+
 '<input id="rzCoverText" placeholder="كلمتان للغلاف" style="flex:1"></div>'+
 '<button id="rzCapture">التقاط فريم وتنزيل PNG</button>'+
 '<div><small>يلتقط الفريم الحالي من المعاينة مع النص، بلا رفع لأي مكان.</small></div>');
N.cutPanel=panel('rzCutPanel','قص سريع',
 '<div class="bar"><button id="rzSplit">قصّ عند المؤشر</button>'+
 '<button id="rzDelete" class="alt">حذف المحدد</button>'+
 '<button id="rzUndo" class="alt">تراجع</button>'+
 '<button id="rzRedo" class="alt">إعادة</button></div>'+
 '<small>نفس عمليات التايملاين القائمة: اسحب الكليب وحافتيه للقص الدقيق.</small>');
N.colorPanel=panel('rzColorPanel','تلوين — معاينة حية',
 ['السطوع|rzBright|50|150|100','التباين|rzContrast|50|150|100',
  'التشبع|rzSat|0|200|100','الصبغة|rzHue|-60|60|0'].map(function(s){
  var p=s.split('|');return '<div class="rzSliderRow"><label>'+p[0]+
  '</label><input type="range" id="'+p[1]+'" min="'+p[2]+'" max="'+p[3]+
  '" value="'+p[4]+'"></div>'}).join('')+
 '<div class="bar"><button id="rzColorReset" class="alt">إعادة ضبط</button>'+
 '<button id="rzColorQ">قياس جودة Q1-Q7</button></div>'+
 '<small>المنزلقات معاينة فورية على الشاشة؛ تلوين التصدير يمر بخط Q القائم.</small>');
N.fairPanel=panel('rzFairPanel','صوت — Fairlight',
 '<div class="rzSliderRow"><label>مستوى الصوت</label>'+
 '<input type="range" id="rzVolume" min="0" max="100" value="100"></div>'+
 '<div class="bar"><button id="rzMute" class="alt">كتم / إلغاء كتم</button>'+
 '<button id="rzLoudQ">فحص العلو والجودة Q</button></div>'+
 '<small>العداد يمينًا من قمم موجة الصوت المقاسة فعليًا عند وقت التشغيل.</small>');
N.fusionPanel=panel('rzFusionPanel','موشن / جرافيك (بلا ثري دي)',
 '<small>بطاقات المشهد واقتراحات B-roll بالترخيص والمكتبة المحلية؛ '+
 'كل إدراج بانتظار اعتماد صريح، لا تطبيق آلي.</small>');
/* منطقة الجرافيك: شريط أدوات + طبقات + Inspector خصائص (Fusion) */
N.gfxTools=panel('rzGfxToolsCard','',
 '<div id="rzGfxToolbar"><b>Graphics</b>'+
 '<button data-rz-gfx="title">عنوان / نص</button>'+
 '<button data-rz-gfx="caption">كابشن متحرك</button>'+
 '<button data-rz-gfx="cards">بطاقات مشهد</button>'+
 '<button data-rz-gfx="broll">B-roll مقترح</button>'+
 '<button data-rz-gfx="library">مكتبة ملحقات</button>'+
 '<button data-rz-gfx="keyframe">كي فريم / غراف</button>'+
 '<button data-rz-gfx="cover">غلاف Photo</button>'+
 '<button data-rz-gfx="motionstyle" id="rzMotionStyleBtn">'+
 'Preset موشن عمودي</button></div>'+
 '<small id="rzMotionStyleNote">ستايل عمودي: بطاقة متحدث وعناوين '+
 'كلمة كلمة وشرائح وكاراوكي وانتقالات ويب/زوم — يبنى من التفريغ '+
 'باعتماد صريح، بلا موسيقى مفروضة وبلا تطبيق آلي. التنفيذ: '+
 'برنامج.py ستايل-موشن render</small>');
N.gfxLayers=panel('rzGfxLayers','الطبقات والعناصر — Layers',
 '<div id="rzGfxList"><small>تُحمَّل طبقات المشروع…</small></div>'+
 '<small>نقر الطبقة ينتقل لوقتها ويحددها؛ العناصر البصرية والكابشن '+
 'وB-roll ملوّنة كما في التايملاين.</small>');
N.gfxInspector=panel('rzGfxInspector','Inspector — خصائص العنصر',
 '<div id="rzGfxSel"><small>اختر طبقة من القائمة أو كليبًا من التايملاين.</small></div>'+
 '<div class="rzSliderRow"><label>الشفافية %</label>'+
 '<input type="range" id="rzGfxOpacity" min="0" max="100" value="100"></div>'+
 '<div class="rzSliderRow"><label>الحجم %</label>'+
 '<input type="range" id="rzGfxScale" min="50" max="200" value="100"></div>'+
 '<div class="rzSliderRow"><label>الدوران°</label>'+
 '<input type="range" id="rzGfxRot" min="-45" max="45" value="0"></div>'+
 '<div class="bar"><button id="rzGfxReset" class="alt">إعادة ضبط الخصائص</button></div>'+
 '<small>معاينة حية على الشاشة؛ الحفظ والتصدير يمران بخط المشروع القائم '+
 'وكل إدراج باعتماد صريح.</small>');
/* لوحة Effects ظاهرة داخل Edit كما في برامج المونتاج */
N.effectsPanel=panel('rzEffectsPanel','Effects — جرافيك ومؤثرات',
 [['fusion','عنوان وموشن جرافيك','طبقات وكي فريم وبطاقات مشهد'],
  ['fusion','B-roll ومكتبة ملحقات','اقتراحات بالترخيص باعتماد صريح'],
  ['cut','كابشن متحرك','كلمة بكلمة وطبقي وقص سريع'],
  ['color','تلوين وScopes','معاينة حية وبوابات Q'],
  ['fairlight','صوت ومؤثرات','مستوى وعداد وموجة'],
  ['photo','غلاف وصورة','التقاط فريم وTransform/Crop']]
 .map(function(c){return '<button class="rzFxCat" data-rz-fx="'+c[0]+'">'+
  c[1]+'<small>'+c[2]+'</small></button>'}).join(''));
var sliderRow=function(label,id,min,max,val){
 return '<div class="rzSliderRow"><label>'+label+'</label>'+
 '<input type="range" id="'+id+'" min="'+min+'" max="'+max+'" value="'+val+'"></div>'};
N.inspector=panel('rzInspector','Inspector',
 '<div dir="ltr" style="text-align:left"><b>Scopes — Histogram</b></div>'+
 '<canvas id="rzScopes" width="280" height="110"></canvas>'+
 '<div class="bar"><button id="rzScopesBtn" class="alt">تحديث Scopes من الفريم الحالي</button></div>'+
 '<div dir="ltr" style="text-align:left;margin-top:8px"><b>Transform</b></div>'+
 sliderRow('Zoom','rzZoom',50,250,100)+
 sliderRow('Position X','rzPosX',-40,40,0)+
 sliderRow('Position Y','rzPosY',-40,40,0)+
 sliderRow('Rotation','rzRot',-45,45,0)+
 '<div dir="ltr" style="text-align:left;margin-top:8px"><b>Cropping</b></div>'+
 '<div class="rzSliderRow"><label>Ratio</label><select id="rzCropRatio" style="flex:1">'+
 '<option value="">حر (As Shot)</option><option value="9:16">9:16 عمودي</option>'+
 '<option value="16:9">16:9</option><option value="1:1">1:1</option>'+
 '<option value="4:5">4:5</option></select></div>'+
 sliderRow('Crop Left %','rzCropL',0,45,0)+
 sliderRow('Crop Right %','rzCropR',0,45,0)+
 sliderRow('Crop Top %','rzCropT',0,45,0)+
 sliderRow('Crop Bottom %','rzCropB',0,45,0)+
 '<div class="bar"><button id="rzTransformReset" class="alt">إعادة ضبط Transform/Crop</button></div>'+
 '<small>معاينة حية؛ الالتقاط في Photo يحترم Crop، وTransform للمعاينة فقط.</small>');
N.filmstrip=panel('rzFilmCard','شريط الفيلم — كليبات التايملاين',
 '<div id="rzFilmStrip"><small>تُحمَّل المصغرات من المشروع…</small></div>');
var meter=document.createElement('div');meter.id='rzMeterWrap';
meter.innerHTML='<div id="rzMeter"><div id="rzMeterFill"></div></div>'+
 '<div id="rzMeterDb">-inf dB</div>';N.meter=meter;

/* __DAVINCI_SOON__ + __LIVE_FEATURES__ بانلات DaVinci: المنفذ فعليًا
   من قدرات قائمة زر حي بـhandler (data-live) ينادي endpoint/وظيفة
   قائمة ويعرض نتيجة في .rzLiveOut؛ صفر عناصر مؤجلة. */
function live(key,label,desc){
 return '<button type="button" class="rzLiveBtn" data-live="'+key+'">'+
  label+(desc?'<small>'+desc+'</small>':'')+'</button>'}
var liveOut='<div class="rzLiveOut" aria-live="polite"></div>';
N.mediaPool=panel('rzMediaPool','Media Pool — مكتبة الوسائط',
 '<ul class="rzBinTree"><li><b>Master</b><ul>'+
 '<li>'+live('smartbins','Smart Bins','تصفية كليبات المشروع بالنوع')+'</li>'+
 '<li>'+live('keywords','Keywords / كلمات مفتاحية','بحث فهرس التايملاين')+'</li>'+
 '<li>'+live('powerbins','Power Bins','مكتبة ملحقات بترخيصها')+'</li></ul></li></ul>'+
 '<div class="rzSoonTabs">'+live('grid','أيقونات')+live('list','قائمة')+
 live('advsearch','بحث متقدم')+'</div>'+liveOut);
N.mediaSoon=panel('rzMediaSoon','Metadata — بيانات وصفية',
 live('metadata','Metadata Editor','بيانات الكليب المحدد من المشروع')+
 live('clonetool','Clone Tool','نسخ احتياطي متحقق ببصمة SHA-256')+
 live('proxy','Proxy Media','حالة البروكسي والكاش بلا حذف')+
 liveOut);
N.effectsSoon=panel('rzEffectsSoon','Effects Library — مكتبة المؤثرات',
 live('openfx','Open FX','جرافيك ومؤثرات Fusion القائمة')+
 live('titles','Titles','عنوان وموشن preset عمودي')+
 live('generators','Generators','أنماط موشن مولّدة من preset')+
 live('transitions','Transitions','قرارات قطع Q5 من المشروع')+
 live('audiofx','Audio FX','صوت Fairlight والميكسر')+liveOut);
N.inspectorSoon=panel('rzInspectorSoon','Inspector — المزيد',
 '<div class="rzSoonTabs">'+live('insp-video','Video')+
 live('insp-audio','Audio')+live('insp-effects','Effects')+
 live('insp-image','Image')+'</div>'+
 live('speed','Speed Change','سرعة معاينة فورية 0.5–2×')+
 live('stabilization','Stabilization','تثبيت vidstab/deshake بقياس قبل/بعد')+
 live('lens','Lens Correction','تصحيح lenscorrection بمعاملات معلنة')+
 live('noise','Noise Reduction','تنظيف صوت clean-audio القائم')+
 live('voice','Voice Isolation','تصنيف stems حوار/سرير')+
 liveOut);
N.scopesSoon=panel('rzScopesSoon','Scopes — أنواع القياس',
 '<div class="rzScopeBtns">'+live('scope-waveform','Waveform')+
 live('scope-vectorscope','Vectorscope')+live('scope-parade','Parade')+
 live('scope-cie','CIE Chromaticity')+'</div>'+
 '<canvas id="rzScopeCanvas" width="280" height="120"></canvas>'+
 '<small>كل الأنواع تُرسم من بكسلات الفريم الحالي في المعاينة؛ '+
 'الـHistogram القائم أعلى هذا البانل يعمل أيضًا.</small>'+liveOut);
N.colorWheelsSoon=panel('rzColorWheelsSoon','Color Wheels — عجلات التلوين',
 '<div class="rzWheels">'+
 ['Lift','Gamma','Gain','Offset'].map(function(w){
  return '<div><div class="rzWheel" aria-hidden="true"></div>'+
   '<small>'+w+'</small></div>'}).join('')+'</div>'+
 live('curves','Curves','منحنى S من تلوين-وميكس + معاينة')+
 live('qualifier','Qualifier','HSL حر بنطاق hue ناعم')+
 live('powerwindow','Power Window','قناع ellipse من وحدة القناع')+
 live('colornodes','Nodes — عقد تلوين','غراف منحنيات المشروع')+
 liveOut);
N.mixerSoon=panel('rzMixerSoon','Mixer — خلاط الصوت',
 '<div class="rzMixer">'+
 [['A1','راوي'],['A2','مؤثرات'],['Bus 1','مجموعة'],['Main','الرئيسي']]
 .map(function(ch){
  return '<div class="rzStrip"><b>'+ch[0]+'</b><small>'+ch[1]+
   '</small><div class="rzPan" aria-hidden="true"></div>'+
   '<div class="rzFader" aria-hidden="true"></div>'+
   '<small>0 dB</small></div>'}).join('')+'</div>'+
 live('eq','EQ لكل قناة','سلسلة EQ من الميكسر القائم')+
 live('dynamics','Dynamics','بوابة+ضاغط+limiter من الميكسر')+
 live('audioplugins','Audio Plugins','إضافات محلية EQ/ضاغط/بوابة/صدى')+
 live('automation','Automation','كي فريم غراف المشروع')+
 liveOut);
N.nodesSoon=panel('rzNodesSoon','Nodes — محرر عقد Fusion تفاعلي',
 '<div id="rzNodeStage" class="rzNodeStage" aria-label="محرر عقد Fusion"></div>'+
 '<div class="rzSoonTabs">'+
 '<button type="button" class="rzLiveBtn" data-node-add="Transform">+ Transform</button>'+
 '<button type="button" class="rzLiveBtn" data-node-add="Blur">+ Blur</button>'+
 '<button type="button" class="rzLiveBtn" data-node-add="Color">+ Color</button>'+
 '<button type="button" class="rzLiveBtn" data-node-add="Merge">+ Merge</button>'+
 '<button type="button" class="rzLiveBtn" data-node-add="Glow">+ Glow</button>'+
 '<button type="button" class="rzLiveBtn" data-node-add="Text">+ Text</button>'+
 '<button type="button" class="rzLiveBtn" data-node-add="Background">+ Background</button>'+
 '<button type="button" class="rzLiveBtn" id="rzNodeConnect">ربط بالمحدد</button>'+
 '<button type="button" class="rzLiveBtn" id="rzNodeDelete">حذف المحدد</button>'+
 '<button type="button" class="rzLiveBtn" id="rzNodeExport">تصدير JSON</button></div>'+
 '<small>اسحب العقد، انقر لتحديدها، اربطها واحذفها وصدّر المخطط — بلا ثري دي، والحفظ في المشروع باعتمادك.</small>'+liveOut);
N.cutSoon=panel('rzCutSoon','Cut — أدوات قادمة',
 live('sourcetape','Source Tape','مصادر المشروع وشريط الفيلم')+
 live('syncbin','Sync Bin','مزامنة كاميرات 05 بالصوت')+
 live('multicam','Multicam','مزامنة بالصوت واقتراح قطع باعتماد')+
 live('smartinsert','Smart Insert','قص ripple من التحرير الدقيق')+
 liveOut);
N.deliverSoon=panel('rzDeliverSoon','Render — إعدادات وقائمة',
 live('presets','Render Presets','منصات يوتيوب/شورتس/تيك-توك')+
 live('renderqueue','Render Queue','قائمة مهام تصدير دائمة متتابعة')+
 live('subtitle','Subtitle Burn-in','حرق كابشن التصدير القائم')+
 live('stems','Audio Stems Export','stems حوار/سرير من المشروع')+
 liveOut);
var MAP={
 media:{main:['mediaPool','preview','projects','sources','thumb','library','mediaSoon'],timeline:['timeline'],out:['out']},
 photo:{pool:['mediaPool','thumb','sources'],preview:['preview'],
        inspector:['inspector','inspectorSoon','scopesSoon','photoPanel'],film:['filmstrip'],
        timeline:['timeline'],out:['out']},
 cut:{preview:['preview'],side:['cutPanel','cutSoon','caps'],
      timeline:['timeline'],out:['out']},
 edit:{pool:['mediaPool','thumb','sources','caps','notes','notesTl'],
       preview:['preview'],effects:['effectsPanel','effectsSoon','inspectorSoon','cards','broll'],
       meter:['meter'],timeline:['timeline'],out:['out']},
 fusion:{gfxtools:['gfxTools'],
         layers:['gfxLayers','nodesSoon','cards','broll','library'],
         preview:['preview'],
         inspector:['gfxInspector','inspectorSoon','fusionPanel','inspector'],
         timeline:['timeline'],out:['out']},
 color:{preview:['preview'],side:['colorPanel','colorWheelsSoon','inspector','scopesSoon','q'],timeline:['timeline'],out:['out']},
 fairlight:{preview:['preview'],side:['fairPanel','mixerSoon','wave'],meter:['meter'],
            timeline:['timeline'],out:['out']},
 deliver:{preview:['preview'],
          side:['deliverSoon','exportProg','save','review','q','regression'],
          timeline:['timeline'],out:['out']}};
var SLOTS={media:['main','timeline','out'],
 photo:['pool','preview','inspector','film','timeline','out'],
 cut:['preview','side','timeline','out'],
 edit:['pool','preview','effects','meter','timeline','out'],
 fusion:['gfxtools','layers','preview','inspector','timeline','out'],
 color:['preview','side','timeline','out'],
 fairlight:['preview','side','meter','timeline','out'],
 deliver:['preview','side','timeline','out']};
document.body.classList.add('resolve');
var top=document.createElement('header');top.id='rzTop';
var h1=document.querySelector('h1');
top.innerHTML='<span id="rzPageTitle">Edit</span>'+
 '<span class="rzBadge">مسودة مراجعة — لا نشر</span>';
document.body.insertBefore(top,document.body.firstChild);
if(h1)top.insertBefore(h1,top.firstChild);
var menu=document.createElement('nav');menu.id='rzMenuBar';
menu.setAttribute('aria-label','قوائم البرنامج');
[['File','media'],['Edit','edit'],['Clip','cut'],['Timeline','edit'],
 ['Fusion','fusion'],['Color','color'],['Fairlight','fairlight'],
 ['Deliver','deliver'],['Workspace','media']].forEach(function(m){
 var b=document.createElement('button');b.textContent=m[0];
 b.setAttribute('data-rz-menu',m[1]);
 b.addEventListener('click',function(){rzSwitchPage(m[1])});
 menu.appendChild(b)});
var projTag=document.createElement('span');projTag.className='rzProj';
projTag.textContent='Story Nox Editor — مسودة مراجعة، لا نشر';
menu.appendChild(projTag);
top.after(menu);
var off=document.createElement('div');off.id='rzOffline';
off.textContent='نسخة مضمّنة ببيانات مشروع العيّنة — التايملاين المزدوج ظاهر كاملًا هنا؛ التحرير الحي يحتاج تشغيل البرنامج محليًا.';
top.after(off);
if(location.protocol==='file:')off.style.display='block';
var main=document.createElement('main');main.id='rzMain';main.setAttribute('dir','ltr');
top.after(main);off.after(main);
var stash=document.createElement('div');stash.id='rzStash';
document.body.appendChild(stash);
var sections={};
PAGES.forEach(function(p){
 var s=document.createElement('section');s.className='rzPage';
 s.setAttribute('data-rz-page',p[0]);
 SLOTS[p[0]].forEach(function(slot){
  var d=document.createElement('div');d.className='rzSlot';
  d.setAttribute('data-slot',slot);d.setAttribute('dir','rtl');s.appendChild(d)});
 main.appendChild(s);sections[p[0]]=s});
Object.keys(N).forEach(function(k){if(N[k])stash.appendChild(N[k])});
/* أدوات تشغيل + تايم كود داخل بطاقة المعاينة نفسها */
var vid=document.getElementById('vid');
var transport=document.createElement('div');transport.id='rzTransport';
transport.innerHTML='<button id="rzStart" title="البداية">⏮</button>'+
 '<button id="rzBack" title="رجوع 5 ثوانٍ">⏪</button>'+
 '<button id="rzPlay" title="تشغيل / إيقاف">▶</button>'+
 '<button id="rzFwd" title="تقديم 5 ثوانٍ">⏩</button>'+
 '<button id="rzEnd" title="النهاية">⏭</button>'+
 '<span id="rzTimecode">00:00:00:00</span>';
if(N.preview)N.preview.appendChild(transport);
/* __LIVE_FEATURES__ Source/Program monitor + شريط أدوات Edit علوي
   بروح Premiere/DaVinci: Source يعرض الكليب المحدد ومصدره وينتقل
   لبدايته، Program يعرض زمن التايملاين؛ الأدوات تنادي أزرار
   التحرير القائمة نفسها (قص/حذف/ترتيب/فصل صوت/تراجع). */
var monitors=document.createElement('div');monitors.id='rzMonitors';
monitors.innerHTML='<button type="button" id="rzMonSource" '+
 'aria-pressed="false">Source</button>'+
 '<button type="button" id="rzMonProgram" aria-pressed="true">Program</button>'+
 '<span id="rzMonitorInfo">Program — التايملاين</span>';
var editTools=document.createElement('div');editTools.id='rzEditTools';
editTools.setAttribute('role','toolbar');
editTools.setAttribute('aria-label','أدوات Edit');
editTools.innerHTML=
 '<button type="button" data-rz-tool="bSplit">✂ Blade / قص</button>'+
 '<button type="button" data-rz-tool="bDelete">حذف</button>'+
 '<span class="rzToolSep"></span>'+
 '<button type="button" data-rz-tool="bEarlier">تقديم</button>'+
 '<button type="button" data-rz-tool="bLater">تأخير</button>'+
 '<span class="rzToolSep"></span>'+
 '<button type="button" data-rz-tool="bUnlink">فصل/ربط الصوت</button>'+
 '<button type="button" data-rz-tool="bCapText">نص الكابشن</button>'+
 '<span class="rzToolSep"></span>'+
 '<button type="button" data-rz-tool="bUndo">تراجع</button>'+
 '<button type="button" data-rz-tool="bRedo">إعادة</button>';
if(N.preview){N.preview.insertBefore(monitors,N.preview.firstChild);
 N.preview.appendChild(editTools)}
function fps(){return (typeof TL!=='undefined'&&TL&&TL.fps)||24}
function tc(t){t=Math.max(0,t||0);var f=Math.floor((t%1)*fps());
 var s=Math.floor(t);var p=function(n){return String(n).padStart(2,'0')};
 return p(Math.floor(s/3600))+':'+p(Math.floor(s/60)%60)+':'+p(s%60)+':'+p(f)}
var peaks=[];
if(location.protocol!=='file:')
 fetch('/api/waveform').then(function(r){return r.json()})
  .then(function(w){peaks=w.peaks||[]}).catch(function(){});
function tick(){var t=vid?vid.currentTime||0:0;
 var el=document.getElementById('rzTimecode');if(el)el.textContent=tc(t);
 var pb=document.getElementById('rzPlay');
 if(pb)pb.textContent=(vid&&!vid.paused)?'⏸':'▶';
 var fill=document.getElementById('rzMeterFill');
 var db=document.getElementById('rzMeterDb');
 if(fill&&peaks.length){var dur=(vid&&vid.duration)||
   (typeof TL!=='undefined'&&TL&&TL.duration)||1;
  var i=Math.min(peaks.length-1,Math.floor(t/dur*peaks.length));
  var v=(vid&&!vid.paused)?Math.min(1,peaks[i]||0):0;
  if(window.innerWidth<=900)fill.style.width=(v*100)+'%';
  else fill.style.height=(v*100)+'%';
  if(db)db.textContent=v>0.001?(20*Math.log10(v)).toFixed(1)+' dB':'-inf dB'}}
if(vid){vid.addEventListener('timeupdate',tick);
 vid.addEventListener('play',tick);vid.addEventListener('pause',tick);
 setInterval(tick,250)}
var on=function(id,fn){var e=document.getElementById(id);
 if(e)e.addEventListener('click',fn)};
var clickId=function(id){var e=document.getElementById(id);if(e)e.click()};
on('rzPlay',function(){if(!vid)return;
 if(vid.paused)vid.play().catch(function(){});else vid.pause();tick()});
on('rzStart',function(){if(vid)vid.currentTime=0});
on('rzEnd',function(){if(vid&&vid.duration)vid.currentTime=vid.duration-0.05});
on('rzBack',function(){if(vid)vid.currentTime=Math.max(0,vid.currentTime-5)});
on('rzFwd',function(){if(vid)vid.currentTime=vid.currentTime+5});
on('rzSplit',function(){clickId('bSplit')});
on('rzDelete',function(){clickId('bDelete')});
on('rzUndo',function(){clickId('bUndo')});
on('rzRedo',function(){clickId('bRedo')});
on('rzColorQ',function(){clickId('bQuality')});
on('rzLoudQ',function(){clickId('bQuality')});
on('rzMute',function(){if(vid)vid.muted=!vid.muted});
var vol=document.getElementById('rzVolume');
if(vol)vol.addEventListener('input',function(){
 if(vid)vid.volume=vol.value/100});
function applyColor(){if(!vid)return;
 var g=function(id){var e=document.getElementById(id);return e?e.value:100};
 vid.style.filter='brightness('+g('rzBright')+'%) contrast('+
  g('rzContrast')+'%) saturate('+g('rzSat')+'%) hue-rotate('+
  (document.getElementById('rzHue')||{}).value+'deg)'}
['rzBright','rzContrast','rzSat','rzHue'].forEach(function(id){
 var e=document.getElementById(id);
 if(e)e.addEventListener('input',applyColor)});
on('rzColorReset',function(){
 [['rzBright',100],['rzContrast',100],['rzSat',100],['rzHue',0]]
 .forEach(function(p){var e=document.getElementById(p[0]);
  if(e)e.value=p[1]});applyColor()});
on('rzCapture',function(){
 if(!vid||vid.readyState<2||!vid.videoWidth){
  if(typeof show==='function')show('لا فريم جاهز في المعاينة بعد — صدّر أو شغّل أولًا');
  return}
 var gv=function(id){var e=document.getElementById(id);
  return e?parseFloat(e.value)/100:0};
 var sx=vid.videoWidth*gv('rzCropL'),sy=vid.videoHeight*gv('rzCropT');
 var sw=Math.max(2,vid.videoWidth*(1-gv('rzCropL')-gv('rzCropR')));
 var sh=Math.max(2,vid.videoHeight*(1-gv('rzCropT')-gv('rzCropB')));
 var c=document.createElement('canvas');
 c.width=Math.round(sw);c.height=Math.round(sh);
 var x=c.getContext('2d');x.drawImage(vid,sx,sy,sw,sh,0,0,c.width,c.height);
 var txt=(document.getElementById('rzCoverText')||{}).value||'';
 if(txt.trim()){var gr=x.createLinearGradient(0,c.height*0.62,0,c.height);
  gr.addColorStop(0,'rgba(0,0,0,0)');gr.addColorStop(1,'rgba(0,0,0,.85)');
  x.fillStyle=gr;x.fillRect(0,c.height*0.62,c.width,c.height*0.38);
  x.fillStyle='#fff';x.textAlign='center';
  x.font='bold '+Math.round(c.width*0.09)+'px sans-serif';
  x.fillText(txt.trim(),c.width/2,c.height*0.9)}
 var a=document.createElement('a');a.download='غلاف-من-المعاينة.png';
 a.href=c.toDataURL('image/png');a.click()});
/* شارات V/A على المسارات بعد كل إعادة رسم للتايملاين */
var tl=document.getElementById('tl');
function labelTracks(){/* رؤوس المسارات T/V/A تُرسم في load() من
 display_tracks الخادمي؛ لا إعادة تسمية هنا حتى لا تُمسح الأزرار */}
/* ربط V↔A وقفل المسار فوق السحب الحي القائم: تحديد كليب يبرز
   المرتبط به (نفس link_id)، والسحب إلى مسار عرض فارغ/مشتق يبقى
   نقلًا داخل مساره، وتحرير كليب مسار مقفل يُمنع قبل الخادم
   (والخادم يرفضه أيضًا). editOp يُلفّ مرة واحدة بشفافية. */
function markLinked(el){document.querySelectorAll('.clip.linked-sel')
  .forEach(function(x){x.classList.remove('linked-sel')});
 var link=el&&el.dataset?el.dataset.linkId:null;if(!link)return;
 document.querySelectorAll('.clip').forEach(function(x){
  if(x!==el&&x.dataset.linkId===link)x.classList.add('linked-sel')})}
if(tl)tl.addEventListener('pointerdown',function(e){
 var el=e.target&&e.target.closest?e.target.closest('.clip'):null;
 if(el)markLinked(el)},true);
if(typeof editOp==='function'&&!window.__tlEditGuard){
 window.__tlEditGuard=1;var _editOp0=editOp;
 editOp=function(body,label){
  var disp=(typeof TL!=='undefined'&&TL&&TL.display_tracks)||[];
  var realIds=disp.filter(function(t){return t.real})
   .map(function(t){return t.track_id});
  if(body&&body.op==='move_track'&&realIds.length
     &&realIds.indexOf(body.track_id)<0)
   body={op:'move',clip_id:body.clip_id,start:body.start};
  if(body&&body.op!=='track_state'&&body.op!=='undo'&&body.op!=='redo'
     &&body.clip_id){
   var locked=disp.some(function(t){return t.locked&&t.clips.some(
    function(c){return c.id===body.clip_id})});
   if(locked){if(typeof show==='function')
     show('المسار مقفل — فكّ القفل من رأس المسار أولًا');
    if(typeof load==='function')load();return Promise.resolve()}}
  return _editOp0(body,label)}}
if(tl&&window.MutationObserver)
 new MutationObserver(labelTracks).observe(tl,{childList:true});
labelTracks();
/* Inspector: Histogram من الفريم الحالي + Transform/Cropping حية */
function drawScopes(){var cv=document.getElementById('rzScopes');
 if(!cv)return;var x=cv.getContext('2d');
 x.fillStyle='#0d0d0d';x.fillRect(0,0,cv.width,cv.height);
 x.strokeStyle='#333';for(var g=1;g<4;g++){x.beginPath();
  x.moveTo(cv.width*g/4,0);x.lineTo(cv.width*g/4,cv.height);x.stroke()}
 if(!vid||vid.readyState<2||!vid.videoWidth){
  x.fillStyle='#888';x.font='12px sans-serif';x.textAlign='center';
  x.fillText('لا فريم جاهز بعد',cv.width/2,cv.height/2);return}
 var t=document.createElement('canvas');t.width=160;t.height=160;
 var tx=t.getContext('2d');tx.drawImage(vid,0,0,160,160);
 var data;try{data=tx.getImageData(0,0,160,160).data}catch(_){return}
 var hist=[new Array(64).fill(0),new Array(64).fill(0),new Array(64).fill(0)];
 for(var i=0;i<data.length;i+=4)for(var ch=0;ch<3;ch++)
  hist[ch][Math.min(63,data[i+ch]>>2)]++;
 var peak=Math.max.apply(null,hist.flatMap(function(h){return h}))||1;
 ['rgba(230,60,60,.85)','rgba(60,220,90,.8)','rgba(70,110,240,.85)']
 .forEach(function(col,ch){x.strokeStyle=col;x.beginPath();
  hist[ch].forEach(function(v,b){var px=b/63*cv.width;
   var py=cv.height-4-(v/peak)*(cv.height-12);
   if(b===0)x.moveTo(px,py);else x.lineTo(px,py)});x.stroke()})}
on('rzScopesBtn',drawScopes);
/* __LIVE_FEATURES__ handlers الأزرار المنفذة من قدرات قائمة */
function liveSay(btn,txt){var card=btn&&btn.closest?btn.closest('.card'):null;
 var out=card?card.querySelector('.rzLiveOut'):null;
 if(out)out.textContent=txt;
 if(typeof show==='function')show(txt)}
function liveFetch(btn,path,label){
 if(location.protocol==='file:'){
  liveSay(btn,label+': النسخة المضمّنة بلا خادم — شغّل البرنامج '+
   'محليًا (أمر واجهة) لتنفيذها على المشروع الحي.');return}
 liveSay(btn,label+'…');
 fetch(path).then(function(r){return r.json()}).then(function(d){
  liveSay(btn,(d.summary||label)+(d.command?'\nالتنفيذ الكامل: '+
   d.command:'')+(d.detail?'\n'+JSON.stringify(d.detail,null,1):''))
 }).catch(function(e){liveSay(btn,label+' — تعذر: '+e.message)})}
function drawScopeKind(kind,btn){
 var cv=document.getElementById('rzScopeCanvas');if(!cv)return;
 var x=cv.getContext('2d');x.fillStyle='#0d0d0d';
 x.fillRect(0,0,cv.width,cv.height);
 if(!vid||vid.readyState<2||!vid.videoWidth){
  x.fillStyle='#888';x.font='12px sans-serif';x.textAlign='center';
  x.fillText('لا فريم جاهز بعد — شغّل المعاينة',cv.width/2,cv.height/2);
  liveSay(btn,kind+': لا فريم جاهز بعد في المعاينة');return}
 var t=document.createElement('canvas');t.width=160;t.height=90;
 var tx=t.getContext('2d');tx.drawImage(vid,0,0,160,90);
 var data;try{data=tx.getImageData(0,0,160,90).data}catch(_){return}
 var W=cv.width,H=cv.height;
 if(kind==='waveform'||kind==='parade'){
  for(var px=0;px<160;px++)for(var py=0;py<90;py+=2){
   var i=(py*160+px)*4;
   if(kind==='waveform'){var l=(data[i]+data[i+1]+data[i+2])/765;
    x.fillStyle='rgba(90,220,120,.55)';
    x.fillRect(px/160*W,H-2-l*(H-6),2,2)}
   else for(var ch=0;ch<3;ch++){
    x.fillStyle=['rgba(230,60,60,.5)','rgba(60,220,90,.5)',
     'rgba(70,110,240,.5)'][ch];
    x.fillRect((ch*53+px/3)/160*W,H-2-(data[i+ch]/255)*(H-6),2,2)}}}
 else if(kind==='vectorscope'){
  x.strokeStyle='#333';x.beginPath();
  x.arc(W/2,H/2,H/2-4,0,7);x.stroke();
  for(var j=0;j<data.length;j+=16){
   var r=data[j]/255,g=data[j+1]/255,b=data[j+2]/255;
   var u=(b-(r+g+b)/3),v=(r-(r+g+b)/3);
   x.fillStyle='rgba(240,200,80,.6)';
   x.fillRect(W/2+u*H,H/2-v*H,2,2)}}
 else{ /* CIE: x= R/(R+G+B), y= G/(R+G+B) من البكسلات نفسها */
  x.strokeStyle='#333';x.strokeRect(20,6,W-40,H-12);
  for(var k=0;k<data.length;k+=16){
   var sum=data[k]+data[k+1]+data[k+2];if(!sum)continue;
   x.fillStyle='rgba(140,180,255,.55)';
   x.fillRect(20+(data[k]/sum)*(W-40),H-6-(data[k+1]/sum)*(H-12),2,2)}}
 liveSay(btn,kind+' — رُسم من فريم المعاينة عند '+tc(vid.currentTime))}
var speedSteps=[0.5,1,1.5,2],speedIdx=1;
var curveOn=false,qualOn=false,winOn=false;
document.querySelectorAll('[data-live]').forEach(function(btn){
 btn.addEventListener('click',function(){
  var k=btn.getAttribute('data-live');
  if(k==='grid'||k==='list'){
   document.body.classList.toggle('rz-list-view',k==='list');
   liveSay(btn,k==='list'?'عرض قائمة للمصغرات':'عرض أيقونات للمصغرات');
   return}
  if(k==='advsearch'||k==='keywords'){
   rzSwitchPage('media');
   var q=document.getElementById('libsearch')||
    document.getElementById('tlIdxQ');
   if(q){q.scrollIntoView({block:'center'});q.focus()}
   liveFetch(btn,'/api/timeline-index?limit=5','فهرس التايملاين');
   return}
  if(k==='smartbins'){liveFetch(btn,
   '/api/timeline-index?kind=video&limit=20','Smart Bins — كليبات فيديو');
   return}
  if(k==='powerbins'){liveFetch(btn,'/api/library?q=',
   'Power Bins — مكتبة الملحقات');return}
  if(k==='sourcetape'){rzSwitchPage('photo');
   liveFetch(btn,'/api/sources','Source Tape — مصادر المشروع');return}
  if(k==='openfx'){rzSwitchPage('fusion');
   liveSay(btn,'Open FX: منطقة الجرافيك والموشن القائمة في Fusion');
   return}
  if(k==='audiofx'){rzSwitchPage('fairlight');
   liveSay(btn,'Audio FX: مستوى وكتم وعداد وموجة في Fairlight');
   return}
  if(k.indexOf('insp-')===0){
   rzSwitchPage({video:'photo',audio:'fairlight',
    effects:'edit',image:'photo'}[k.slice(5)]||'edit');
   liveSay(btn,'Inspector '+k.slice(5)+' — البانل القائم مفتوح');
   return}
  if(k==='speed'){speedIdx=(speedIdx+1)%speedSteps.length;
   var rate=speedSteps[speedIdx];
   if(vid){try{vid.playbackRate=rate}catch(_){}}
   liveSay(btn,'Speed Change: سرعة المعاينة '+rate+'× '+
    '(رامب التصدير عبر غراف السرعة القائم)');return}
  if(k.indexOf('scope-')===0){drawScopeKind(k.slice(6),btn);return}
  if(k==='titles'){rzSwitchPage('fusion');
   liveFetch(btn,'/api/live-feature?name=titles','Titles');return}
  if(k==='subtitle'){var oc=document.getElementById('optWordCap');
   if(oc)oc.checked=true;
   liveFetch(btn,'/api/live-feature?name=subtitle',
    'Subtitle Burn-in — فُعّل خيار كابشن كلمة للتصدير');return}
  if(k==='curves'){curveOn=!curveOn;
   if(vid)vid.style.filter=curveOn?
    'contrast(1.18) brightness(1.04) saturate(1.08)':'';
   liveFetch(btn,'/api/live-feature?name=curves',
    'Curves '+(curveOn?'مفعّل معاينة':'مطفأ'));return}
  if(k==='qualifier'){qualOn=!qualOn;
   if(vid)vid.style.filter=qualOn?'hue-rotate(-18deg) saturate(1.25)':'';
   liveFetch(btn,'/api/live-feature?name=qualifier',
    'Qualifier '+(qualOn?'معاينة HSL':'مطفأ'));return}
  if(k==='powerwindow'){winOn=!winOn;
   if(vid)vid.style.clipPath=winOn?
    'ellipse(42% 42% at 50% 50%)':'';
   liveFetch(btn,'/api/live-feature?name=powerwindow',
    'Power Window '+(winOn?'قناع ellipse معاينة':'مطفأ'));return}
  liveFetch(btn,'/api/live-feature?name='+encodeURIComponent(k),
   btn.textContent.trim().split('\n')[0])})});

/* __NODE_EDITOR__ محرر عقد Fusion تفاعلي: سحب/إضافة/ربط/حذف/تصدير */
(function(){var stage=document.getElementById('rzNodeStage');if(!stage)return;
var nodes=[{id:'MediaIn',type:'MediaIn',x:8,y:55},
 {id:'Transform',type:'Transform',x:110,y:55},
 {id:'Merge',type:'Merge',x:212,y:55},
 {id:'MediaOut',type:'MediaOut',x:314,y:55}];
var wires=[['MediaIn','Transform'],['Transform','Merge'],['Merge','MediaOut']];
var sel=null,seq=0;
function draw(){stage.innerHTML='<svg>'+wires.map(function(w){
 var a=nodes.find(function(n){return n.id===w[0]}),
     b=nodes.find(function(n){return n.id===w[1]});
 if(!a||!b)return '';
 return '<line x1="'+(a.x+72)+'" y1="'+(a.y+18)+'" x2="'+b.x+
  '" y2="'+(b.y+18)+'" stroke="#8ab" stroke-width="2"/>'}).join('')+'</svg>'+
 nodes.map(function(n){return '<div class="rzNode'+(sel===n.id?' sel':'')+
  '" data-node="'+n.id+'" style="left:'+n.x+'px;top:'+n.y+'px">'+n.id+
  '</div>'}).join('');
 stage.querySelectorAll('[data-node]').forEach(function(el){
  el.addEventListener('pointerdown',function(ev){
   var n=nodes.find(function(x){return x.id===el.dataset.node});
   sel=n.id;var dx=ev.clientX-n.x,dy=ev.clientY-n.y;
   function mv(e){n.x=Math.max(0,e.clientX-dx);
    n.y=Math.max(0,Math.min(110,e.clientY-dy));draw()}
   function up(){removeEventListener('pointermove',mv);
    removeEventListener('pointerup',up)}
   addEventListener('pointermove',mv);addEventListener('pointerup',up);
   draw()})})}
document.querySelectorAll('[data-node-add]').forEach(function(b){
 b.addEventListener('click',function(){seq++;
  var id=b.dataset.nodeAdd+seq;
  nodes.push({id:id,type:b.dataset.nodeAdd,x:30+seq*24,
   y:12+(seq%3)*42});sel=id;draw()})});
var cBtn=document.getElementById('rzNodeConnect');
if(cBtn)cBtn.addEventListener('click',function(){
 if(!sel||sel==='MediaOut')return;
 var prev=wires.filter(function(w){return w[1]===sel});
 var from=prev.length?prev[0][0]:'MediaIn';
 if(from!==sel&&!wires.some(function(w){return w[0]===from&&w[1]===sel}))
  wires.push([from,sel]);draw()});
var dBtn=document.getElementById('rzNodeDelete');
if(dBtn)dBtn.addEventListener('click',function(){
 if(!sel||sel==='MediaIn'||sel==='MediaOut')return;
 nodes=nodes.filter(function(n){return n.id!==sel});
 wires=wires.filter(function(w){return w[0]!==sel&&w[1]!==sel});
 sel=null;draw()});
var eBtn=document.getElementById('rzNodeExport');
if(eBtn)eBtn.addEventListener('click',function(){
 var out=stage.closest('.card').querySelector('.rzLiveOut');
 var txt=JSON.stringify({nodes:nodes,wires:wires},null,1);
 if(out)out.textContent='مخطط العقد:\n'+txt;
 if(typeof show==='function')show('صُدّر مخطط عقد Fusion JSON')});
/* كشف حالة المحرر لطبقة Inspector العقد (Fusion) دون تغيير سلوكه */
window.__rzNodeEditor={
 state:function(){return {nodes:nodes,wires:wires,sel:sel}},
 setGraph:function(ns,ws,selId){
  if(Array.isArray(ns)&&ns.length)nodes=ns;
  if(Array.isArray(ws))wires=ws;
  sel=selId||null;draw()},
 select:function(id){sel=id;draw()}};
draw()})();
/* Source/Program + أدوات Edit */
function setMonitor(src){
 var a=document.getElementById('rzMonSource'),
     b=document.getElementById('rzMonProgram'),
     info=document.getElementById('rzMonitorInfo');
 if(a)a.setAttribute('aria-pressed',src?'true':'false');
 if(b)b.setAttribute('aria-pressed',src?'false':'true');
 if(!info)return;
 if(src){var c=(typeof SEL!=='undefined')?SEL:null;
  if(c){info.textContent='Source — '+c.id+' · '+(c.kind||'')+
    ' · '+tc(c.start)+' ← '+tc(c.end);
   if(typeof seek==='function')seek(c.start)}
  else info.textContent='Source — اختر كليبًا من التايملاين أولًا'}
 else info.textContent='Program — التايملاين · '+
  tc(vid?vid.currentTime:0)}
on('rzMonSource',function(){setMonitor(true)});
on('rzMonProgram',function(){setMonitor(false)});
document.querySelectorAll('[data-rz-tool]').forEach(function(b){
 b.addEventListener('click',function(){
  clickId(b.getAttribute('data-rz-tool'))})});
function applyTransform(){if(!vid)return;
 var g=function(id,d){var e=document.getElementById(id);
  return e?parseFloat(e.value):d};
 vid.style.transform='translate('+g('rzPosX',0)+'%,'+g('rzPosY',0)+
  '%) scale('+(g('rzZoom',100)/100)+') rotate('+g('rzRot',0)+'deg)';
 vid.style.clipPath='inset('+g('rzCropT',0)+'% '+g('rzCropR',0)+'% '+
  g('rzCropB',0)+'% '+g('rzCropL',0)+'%)'}
['rzZoom','rzPosX','rzPosY','rzRot','rzCropL','rzCropR','rzCropT','rzCropB']
.forEach(function(id){var e=document.getElementById(id);
 if(e)e.addEventListener('input',applyTransform)});
var ratioSel=document.getElementById('rzCropRatio');
if(ratioSel)ratioSel.addEventListener('change',function(){
 var wrap=document.getElementById('previewWrap');if(!wrap)return;
 wrap.style.aspectRatio=ratioSel.value?ratioSel.value.replace(':','/'):'';
 wrap.style.overflow=ratioSel.value?'hidden':''});
on('rzTransformReset',function(){
 [['rzZoom',100],['rzPosX',0],['rzPosY',0],['rzRot',0],['rzCropL',0],
  ['rzCropR',0],['rzCropT',0],['rzCropB',0]].forEach(function(p){
  var e=document.getElementById(p[0]);if(e)e.value=p[1]});
 if(ratioSel){ratioSel.value='';ratioSel.dispatchEvent(new Event('change'))}
 applyTransform()});
/* شريط الفيلم: مصغرات كليبات المشروع، نقر = انتقال لوقت الكليب */
var filmSig='';
function buildFilmstrip(){var host=document.getElementById('rzFilmStrip');
 if(!host||typeof TL==='undefined'||!TL||!TL.tracks)return;
 var clips=TL.tracks.flatMap(function(tr){return tr.clips});
 var sig=clips.map(function(c){return c.id+'@'+c.start}).join('|');
 if(sig===filmSig)return;filmSig=sig;
 host.innerHTML=clips.length?'':'<small>لا كليبات في المشروع</small>';
 clips.forEach(function(c){var f=document.createElement('figure');
  var img=document.createElement('img');img.alt=c.id;img.loading='lazy';
  img.src='/api/thumbnail?clip_id='+encodeURIComponent(c.id);
  img.onerror=function(){img.style.visibility='hidden'};
  var cap=document.createElement('figcaption');
  cap.textContent=c.id+' · '+tc(c.start);
  f.append(img,cap);f.title='انتقال إلى '+c.id;
  f.addEventListener('click',function(){if(typeof seek==='function')seek(c.start)});
  host.appendChild(f)})}
setInterval(buildFilmstrip,1500);buildFilmstrip();
/* منطقة الجرافيك: طبقات المشروع الحقيقية وخصائص العنصر المحدد */
var GFX_COLORS={video:'#5b8fc4',caption:'#d8cdb4',text:'#d8cdb4',
 audio:'#4fae62',sfx:'#c4a35b',image:'#9a7fc4',graphics:'#9a7fc4',
 broll:'#9a7fc4',cut:'#c45b5b'};
var gfxSig='';
function buildGfxLayers(){var host=document.getElementById('rzGfxList');
 if(!host||typeof TL==='undefined'||!TL||!TL.tracks)return;
 var rows=[];TL.tracks.forEach(function(tr){(tr.clips||[]).forEach(
  function(c){rows.push({track:tr.name||tr.id||'',clip:c})})});
 rows.sort(function(a,b){return b.clip.start-a.clip.start});
 var sig=rows.map(function(r){return r.clip.id+'@'+r.clip.start}).join('|')+
  '|'+((typeof SEL!=='undefined'&&SEL)?SEL.id:'');
 if(sig===gfxSig)return;gfxSig=sig;
 host.innerHTML=rows.length?'':'<small>لا طبقات في المشروع بعد</small>';
 rows.forEach(function(r){var c=r.clip;
  var b=document.createElement('button');b.className='rzGfxItem'+
   (((typeof SEL!=='undefined'&&SEL&&SEL.id===c.id))?' sel':'');
  b.setAttribute('data-rz-layer',c.id);
  b.innerHTML='<span class="rzSw" style="background:'+
   (GFX_COLORS[c.kind]||'#888')+'"></span><span>'+c.id+
   ' <small>'+(c.kind||'')+' · '+tc(c.start)+'</small></span>';
  b.addEventListener('click',function(){
   if(typeof seek==='function')seek(c.start);
   var el=null;document.querySelectorAll('.clip').forEach(function(x){
    if(!el&&x.title.indexOf(c.id+' ')===0)el=x});
   if(el)el.click();gfxSig='';buildGfxLayers();showGfxSel(c)});
  host.appendChild(b)});
 if(typeof SEL!=='undefined'&&SEL)showGfxSel(SEL)}
function showGfxSel(c){var host=document.getElementById('rzGfxSel');
 if(!host||!c)return;
 host.innerHTML='<b dir="ltr">'+c.id+'</b> <small>'+(c.kind||'')+' · '+
  tc(c.start)+' ← '+tc(c.end)+'</small>'}
function applyGfxProps(){if(!vid)return;
 var g=function(id,d){var e=document.getElementById(id);
  return e?parseFloat(e.value):d};
 vid.style.opacity=g('rzGfxOpacity',100)/100;
 vid.style.transform='scale('+(g('rzGfxScale',100)/100)+
  ') rotate('+g('rzGfxRot',0)+'deg)'}
['rzGfxOpacity','rzGfxScale','rzGfxRot'].forEach(function(id){
 var e=document.getElementById(id);
 if(e)e.addEventListener('input',applyGfxProps)});
on('rzGfxReset',function(){
 [['rzGfxOpacity',100],['rzGfxScale',100],['rzGfxRot',0]].forEach(
  function(p){var e=document.getElementById(p[0]);if(e)e.value=p[1]});
 if(vid){vid.style.opacity='';vid.style.transform=''}});
document.querySelectorAll('[data-rz-gfx]').forEach(function(b){
 b.addEventListener('click',function(){
  var k=b.getAttribute('data-rz-gfx');
  if(k==='cover'){rzSwitchPage('photo');return}
  if(k==='caption'){rzSwitchPage('cut');return}
  var target={title:'rzGfxLayers',cards:'cards',broll:'bBroll',
   library:'libsearch',keyframe:'rzGfxInspector',
   motionstyle:'rzMotionStyleNote'}[k];
  var el=target&&document.getElementById(target);
  if(el){el.scrollIntoView({behavior:'smooth',block:'center'});
   if(el.focus)el.focus()}})});
document.querySelectorAll('[data-rz-fx]').forEach(function(b){
 b.addEventListener('click',function(){
  rzSwitchPage(b.getAttribute('data-rz-fx'))})});
setInterval(buildGfxLayers,1500);
/* شريط الصفحات السفلي */
var bar=document.createElement('nav');bar.id='rzPageBar';
bar.setAttribute('aria-label','صفحات البرنامج');
PAGES.forEach(function(p){
 var b=document.createElement('button');b.className='rzPageBtn';
 b.setAttribute('data-rz-target',p[0]);b.setAttribute('aria-selected','false');
 b.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="'+p[2]+
  '" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'+
  '<path d="'+p[3]+'"/></svg><span>'+p[1]+'</span>';
 b.addEventListener('click',function(){rzSwitchPage(p[0])});
 bar.appendChild(b)});
document.body.appendChild(bar);
function rzSwitchPage(name){
 if(!MAP[name])name='edit';
 Object.keys(N).forEach(function(k){if(N[k])stash.appendChild(N[k])});
 Object.keys(MAP[name]).forEach(function(slot){
  var host=sections[name].querySelector('[data-slot="'+slot+'"]');
  MAP[name][slot].forEach(function(k){if(N[k]&&host)host.appendChild(N[k])})});
 PAGES.forEach(function(p){
  sections[p[0]].classList.toggle('active',p[0]===name);
  var btn=bar.querySelector('[data-rz-target="'+p[0]+'"]');
  if(btn){btn.classList.toggle('active',p[0]===name);
   btn.setAttribute('aria-selected',p[0]===name?'true':'false')}});
 var title=document.getElementById('rzPageTitle');
 if(title)title.textContent=(PAGES.find(function(p){return p[0]===name})||[])[1]||name;
 try{history.replaceState(null,'','#/'+name)}catch(_){}
 tick();labelTracks();buildFilmstrip();gfxSig='';buildGfxLayers();
 if(window.syncPlayhead)syncPlayhead();
 if(name==='photo'||name==='color')drawScopes()}
window.rzSwitchPage=rzSwitchPage;
document.addEventListener('keydown',function(e){
 if(/INPUT|TEXTAREA|SELECT/.test((e.target||{}).tagName||''))return;
 var i=parseInt(e.key,10);
 if(i>=1&&i<=8)rzSwitchPage(PAGES[i-1][0])});
var start=(location.hash||'').replace('#/','');
rzSwitchPage(MAP[start]?start:'edit');
})();
