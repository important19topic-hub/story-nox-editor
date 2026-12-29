/* اختبار سحب DOM آلي بلا متصفح: DOM وهمي صغير + محاكاة أحداث مؤشر.
   الاستخدام: node اختبار-سحب-dom.js <ملف-وحدة-مميزات-تحرير.py>
   يستخرج DRAG_JS_FIXED من الوحدة وينفّذه على stub، ويحاكي:
   سحب عمودي صرف بين مسارات، سحب أفقي، قص بداية/نهاية، إلغاء
   pointercancel/Escape، إفلات بعيد، زر أيمن، نقرة بعد سحب.
   يطبع JSON بنتائج كل فحص ويخرج 1 عند أي فشل. */
const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
const m = src.match(/\/\*__DRAG_FIXED_START__\*\/([\s\S]*?)\/\*__DRAG_FIXED_END__\*\//);
if (!m) { console.log(JSON.stringify({ok:false,error:'snippet not found'})); process.exit(1); }

let ops = [], seeks = [], shows = [];
class El {
  constructor(cls, trackId, rect) {
    this.className = cls; this.dataset = trackId ? {trackId} : {};
    this.style = {}; this._rect = rect || {left:100,right:900,top:0,bottom:34,width:800,height:34};
    this._l = {}; this.textContent = '';
    const set = new Set(cls.split(' '));
    this.classList = {contains:c=>set.has(c), add:c=>set.add(c), remove:c=>set.delete(c)};
  }
  addEventListener(t,f){(this._l[t]=this._l[t]||[]).push(f)}
  removeEventListener(t,f){this._l[t]=(this._l[t]||[]).filter(x=>x!==f)}
  dispatch(t,e){(this._l[t]||[]).slice().forEach(f=>f(e))}
  getBoundingClientRect(){return this._rect}
  setPointerCapture(){}
}
const lanes = [
  new El('lane','رئيسي',{left:100,right:900,top:0,bottom:34,width:800,height:34}),
  new El('lane','تراكب',{left:100,right:900,top:41,bottom:75,width:800,height:34}),
  new El('lane','كابشن',{left:100,right:900,top:82,bottom:116,width:800,height:34}),
];
const selInfo = new El('');
const documentStub = new El('');
documentStub.querySelectorAll = q => q==='.lane' ? lanes : [];
global.window = global;
global.document = documentStub;
global.$ = id => selInfo;
global.SEL = null;
global.editOp = (body,label)=>ops.push(body);
global.seek = t=>seeks.push(t);
global.show = o=>shows.push(o);

eval(m[1]);   // يعرّف laneAtY + attachDragX + حارس النقرة

const checks = [];
const ok = (name, cond, extra) => checks.push({name, ok:!!cond, extra:extra||''});
function clipEl(){ const el=new El('clip video'); el.style.right='10%'; el.style.width='20%'; return el; }
function ev(x,y,extra){ return Object.assign({clientX:x,clientY:y,pointerId:1,button:0,
  target:{classList:{contains:()=>false}}, stopPropagation(){}, preventDefault(){}}, extra||{}); }
function handleEv(x,y,cls){ const e=ev(x,y);
  e.target={classList:{contains:c=>c===cls}}; return e; }
const C = {id:'خام-1',track_id:'رئيسي',start:1,end:5,duration:4,source_in:0.5};
const DUR = 10;   // عرض lane 800px => 80px لكل ثانية، RTL: يسار = لاحق

/* 1) سحب عمودي صرف (dx=0) من رئيسي إلى تراكب — كان يُتجاهل قبل الإصلاح */
ops=[]; let el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',ev(500,17));
el.dispatch('pointermove',ev(500,58));
ok('عمودي: outline على المسار الهدف أثناء السحب', lanes[1].style.outline.includes('dashed'), lanes[1].style.outline);
ok('عمودي: الكليب يتحرك بصريًا translateY', el.style.transform==='translateY(41px)', el.style.transform);
el.dispatch('pointerup',ev(500,58));
ok('عمودي صرف => move_track بنفس البداية',
   ops.length===1 && ops[0].op==='move_track' && ops[0].track_id==='تراكب' && ops[0].start===1,
   JSON.stringify(ops));
ok('بعد الإفلات يُعاد الشكل (transform/outline)',
   el.style.transform==='' && lanes[1].style.outline==='');

/* 2) سحب أفقي داخل المسار: 80px يسارًا = +1ث (RTL) */
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',ev(500,17));
el.dispatch('pointermove',ev(420,17));
el.dispatch('pointerup',ev(420,17));
ok('أفقي يسارًا => move start=2', ops.length===1&&ops[0].op==='move'&&ops[0].start===2, JSON.stringify(ops));

/* 3) سحب قطري: أفقي+عمودي => move_track ببداية جديدة */
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',ev(500,17));
el.dispatch('pointermove',ev(420,99));
el.dispatch('pointerup',ev(420,99));
ok('قطري => move_track كابشن start=2',
   ops.length===1&&ops[0].op==='move_track'&&ops[0].track_id==='كابشن'&&ops[0].start===2, JSON.stringify(ops));

/* 4) قص بداية: مقبض hstart، 40px يسارًا = delta +0.5 */
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',handleEv(820,17,'hstart'));
el.dispatch('pointermove',ev(780,17));
el.dispatch('pointerup',ev(780,17));
ok('قص بداية delta=0.5', ops.length===1&&ops[0].op==='trim'&&ops[0].edge==='start'&&ops[0].delta===0.5, JSON.stringify(ops));

/* 5) قص بداية مفرط يمينًا يُقيَّد بـsource_in (0.5) لا يتجاوزه */
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',handleEv(820,17,'hstart'));
el.dispatch('pointermove',ev(1020,17));   /* dx=+200 => dt=-2.5 قبل التقييد */
ok('قص بداية مفرط: العرض البصري مقيد', el.style.width==='45%', el.style.width);
el.dispatch('pointerup',ev(1020,17));
ok('قص بداية مفرط => delta=-0.5 (حد source_in)', ops.length===1&&ops[0].delta===-0.5, JSON.stringify(ops));

/* 6) قص نهاية: hend، 80px يسارًا = delta +1؛ ومفرط يُقيَّد بنهاية التايملاين */
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',handleEv(180,17,'hend'));
el.dispatch('pointermove',ev(100,17));
el.dispatch('pointerup',ev(100,17));
ok('قص نهاية delta=1', ops.length===1&&ops[0].edge==='end'&&ops[0].delta===1, JSON.stringify(ops));
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',handleEv(180,17,'hend'));
el.dispatch('pointermove',ev(-500,17));
el.dispatch('pointerup',ev(-500,17));
ok('قص نهاية مفرط => delta=5 (حتى dur=10)', ops.length===1&&ops[0].delta===5, JSON.stringify(ops));

/* 7) pointercancel يلغي بلا عملية ويعيد الشكل */
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',ev(500,17));
el.dispatch('pointermove',ev(420,58));
el.dispatch('pointercancel',ev(420,58));
el.dispatch('pointerup',ev(420,58));
ok('pointercancel: لا عملية + شكل معاد', ops.length===0&&el.style.transform===''&&el.style.right==='10%',
   JSON.stringify(ops)+' '+el.style.right);

/* 8) Escape يلغي */
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',ev(500,17));
el.dispatch('pointermove',ev(420,17));
documentStub.dispatch('keydown',{key:'Escape'});
el.dispatch('pointerup',ev(420,17));
ok('Escape: لا عملية', ops.length===0, JSON.stringify(ops));

/* 9) إفلات بعيد عن كل المسارات: لا move_track لاصق، يبقى move أفقي فقط */
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',ev(500,17));
el.dispatch('pointermove',ev(420,58));
el.dispatch('pointermove',ev(420,600));
el.dispatch('pointerup',ev(420,600));
ok('إفلات بعيد => move لا move_track', ops.length===1&&ops[0].op==='move'&&ops[0].start===2, JSON.stringify(ops));

/* 10) زر أيمن لا يبدأ سحبًا */
ops=[]; seeks=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',ev(500,17,{button:2}));
el.dispatch('pointermove',ev(420,58));
el.dispatch('pointerup',ev(420,58));
ok('زر أيمن: لا عملية ولا seek', ops.length===0&&seeks.length===0, JSON.stringify(ops));

/* 11) نقرة بلا حركة = seek لبداية الكليب، بلا عملية تحرير */
ops=[]; seeks=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',ev(500,17));
el.dispatch('pointerup',ev(501,18));
ok('نقرة: seek(1) بلا تحرير', ops.length===0&&seeks.length===1&&seeks[0]===1, JSON.stringify(seeks));

/* 12) نقرة ما بعد السحب تُكتم (حارس capture على document) */
let stopped=false;
documentStub.dispatch('click',{stopPropagation(){stopped=true},preventDefault(){}});
ok('نقرة بعد سحب أخير مكتمة', stopped===true);
global.__suppressClickUntil = 0; stopped=false;
documentStub.dispatch('click',{stopPropagation(){stopped=true},preventDefault(){}});
ok('نقرة عادية بعد انتهاء الكتم تمر', stopped===false);

/* 13) مؤشر ثانٍ أثناء السحب يُتجاهل */
ops=[]; el=clipEl(); attachDragX(el,C,lanes[0],DUR);
el.dispatch('pointerdown',ev(500,17));
el.dispatch('pointerdown',ev(300,99,{pointerId:2}));
el.dispatch('pointermove',ev(300,99,{pointerId:2}));
el.dispatch('pointerup',ev(300,99,{pointerId:2}));
el.dispatch('pointermove',ev(420,17));
el.dispatch('pointerup',ev(420,17));
ok('مؤشر ثانٍ متجاهل، الأول يكمل move start=2',
   ops.length===1&&ops[0].op==='move'&&ops[0].start===2, JSON.stringify(ops));

const failed = checks.filter(c=>!c.ok);
console.log(JSON.stringify({ok:failed.length===0,total:checks.length,
  passed:checks.length-failed.length,checks},null,1));
process.exit(failed.length?1:0);
