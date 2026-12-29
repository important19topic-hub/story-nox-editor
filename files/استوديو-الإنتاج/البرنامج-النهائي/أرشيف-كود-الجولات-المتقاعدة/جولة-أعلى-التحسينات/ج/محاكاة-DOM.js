#!/usr/bin/env node
/* محاكاة DOM أوسع لواجهة برنامج.py بلا متصفح المستخدم.
   الاستخدام: node محاكاة-DOM.js <script.js> <ids.json>
   يطبع JSON: نتائج سيناريوهات سحب/قص/split/undo/حذف/ترتيب/مشاريع
   وفحوص عيوب (Ctrl+Z في حقل، split خارجي، كابشن على فيديو، إضافة
   على مسار كابشن). fetch وهمي يسجل كل طلب /api/edit. */
'use strict';
const fs = require('fs');
const vm = require('vm');

const scriptSrc = fs.readFileSync(process.argv[2], 'utf8');
const ids = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

/* ---------------------------------------------------------- DOM وهمي */
class El {
  constructor(tag) {
    this.tagName = (tag || 'div').toUpperCase();
    this.children = []; this.parent = null;
    this.dataset = {}; this.style = {}; this._cls = new Set();
    this._listeners = {}; this._innerHTML = ''; this.textContent = '';
    this.value = ''; this.checked = false; this.disabled = false;
    this.title = ''; this.id = ''; this.currentTime = 0; this.src = '';
    this.width = 600; this.height = 56; this.isContentEditable = false;
    const self = this;
    this.classList = {
      add: c => self._cls.add(c),
      remove: c => self._cls.delete(c),
      contains: c => self._cls.has(c),
    };
  }
  get className() { return [...this._cls].join(' '); }
  set className(v) { this._cls = new Set(String(v).split(/\s+/).filter(Boolean)); }
  get innerHTML() { return this._innerHTML; }
  set innerHTML(v) { this._innerHTML = String(v); }
  append(...kids) { kids.forEach(k => this.appendChild(k)); }
  appendChild(k) { k.parent = this; this.children.push(k); return k; }
  remove() {
    if (this.parent) {
      this.parent.children = this.parent.children.filter(c => c !== this);
      this.parent = null;
    }
  }
  addEventListener(type, fn) { (this._listeners[type] ||= []).push(fn); }
  removeEventListener(type, fn) {
    this._listeners[type] = (this._listeners[type] || []).filter(f => f !== fn);
  }
  dispatch(type, ev) {
    ev = Object.assign({ target: this, preventDefault() {}, stopPropagation() {} }, ev || {});
    if (!ev.target) ev.target = this;
    [...(this._listeners[type] || [])].forEach(fn => fn(ev));
    return ev;
  }
  setPointerCapture() {}
  play() { return Promise.resolve(); }
  getContext() { return { clearRect() {}, fillRect() {}, fillStyle: '' }; }
  closest(sel) {
    let el = this;
    while (el) { if (matches(el, sel)) return el; el = el.parent; }
    return null;
  }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  querySelectorAll(sel) {
    const out = [];
    const walk = el => el.children.forEach(c => {
      if (matches(c, sel)) out.push(c);
      walk(c);
    });
    walk(this);
    return out;
  }
  getBoundingClientRect() {
    if (this._cls.has('lane')) {
      const lanes = document.querySelectorAll('.lane');
      const i = Math.max(0, lanes.indexOf(this));
      return { left: 100, right: 900, width: 800, top: i * 40, bottom: i * 40 + 34 };
    }
    return { left: 100, right: 900, width: 800, top: 0, bottom: 34 };
  }
}
function matches(el, sel) {
  return sel.split('.').filter(Boolean).every(c => el._cls.has(c));
}

const registry = {};
const document = {
  _listeners: {},
  body: new El('body'),
  getElementById(id) {
    if (!registry[id]) {
      const tag = (ids[id] || 'div');
      registry[id] = new El(tag);
      registry[id].id = id;
    }
    return registry[id];
  },
  createElement(tag) { return new El(tag); },
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; },
  querySelectorAll(sel) {
    const roots = [this.body, ...Object.values(registry)];
    const out = [];
    roots.forEach(r => { if (matches(r, sel)) out.push(r); out.push(...r.querySelectorAll(sel)); });
    return [...new Set(out)];
  },
  addEventListener(type, fn) { (this._listeners[type] ||= []).push(fn); },
  removeEventListener(type, fn) {
    this._listeners[type] = (this._listeners[type] || []).filter(f => f !== fn);
  },
  dispatch(type, ev) {
    ev = Object.assign({ target: this.body, preventDefault() {}, stopPropagation() {} }, ev || {});
    [...(this._listeners[type] || [])].forEach(fn => fn(ev));
  },
};
Object.keys(ids).forEach(id => document.getElementById(id));

/* ---------------------------------------------------------- fetch وهمي */
const TL = {
  name: 'مشروع-اختبار', width: 720, height: 1280, duration: 10,
  can_undo: true, can_redo: true, final_exists: false,
  projects: [{ path: '/tmp/p.json', name: 'p', file: 'p.json', active: true }],
  projects_dir: '/tmp',
  tracks: [
    { id: 'رئيسي', kind: 'video', clips: [
      { id: 'c1', kind: 'video', track_id: 'رئيسي', start: 0, end: 4, duration: 4, source_in: 0, label: 'c1', text: '' },
      { id: 'c1b', kind: 'video', track_id: 'رئيسي', start: 4, end: 6, duration: 2, source_in: 0, label: 'c1b', text: '' },
    ] },
    { id: 'كابشن', kind: 'caption', clips: [
      { id: 'c2', kind: 'text', track_id: 'كابشن', start: 0.5, end: 2, duration: 1.5, source_in: 0, label: 'نص', text: 'لا تفتح الباب' },
    ] },
  ],
  captions: [{ id: 'c2', start: 0.5, end: 2, text: 'لا تفتح الباب' }],
  cards: [],
};
const calls = [];
async function fakeFetch(path, opts) {
  const body = opts && opts.body ? JSON.parse(opts.body) : null;
  calls.push({ path, body });
  let data = {};
  if (path === '/api/timeline') data = JSON.parse(JSON.stringify(TL));
  else if (path === '/api/notes') data = [];
  else if (path === '/api/waveform') data = { peaks: [0.2, 0.8, 0.4] };
  else if (path === '/api/edit') data = { saved: '/tmp/p.json' };
  else if (path === '/api/projects/switch') data = { name: 'p' };
  else if (path === '/api/projects') data = { created: '/tmp/new.json' };
  return { ok: true, status: 200, json: async () => data };
}

const sandbox = {
  document, console, setTimeout, clearTimeout, Date, JSON, Math,
  fetch: fakeFetch,
  confirm: () => true,
  prompt: () => 'نص كابشن جديد',
};
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
vm.createContext(sandbox);

/* ---------------------------------------------------------- أدوات فحص */
const results = [];
function check(name, ok, detail) { results.push({ name, ok: !!ok, detail: detail || '' }); }
const flush = async () => { for (let i = 0; i < 6; i++) await new Promise(r => setImmediate(r)); };
const edits = () => calls.filter(c => c.path === '/api/edit').map(c => c.body);
const lastEdit = () => edits()[edits().length - 1];
const $ = id => document.getElementById(id);
const clips = () => document.querySelectorAll('.clip');
const clipEl = i => clips()[i];   // ترتيب الرسم: c1, c1b, c2

function drag(el, { dx = 0, dy = 0, y0 = 10, target = null, button = 0, cancel = null } = {}) {
  const t = target || el;
  el.dispatch('pointerdown', { target: t, clientX: 500, clientY: y0, pointerId: 1, button });
  el.dispatch('pointermove', { target: t, clientX: 500 + dx, clientY: y0 + dy, pointerId: 1 });
  if (cancel === 'escape') document.dispatch('keydown', { key: 'Escape', target: document.body });
  if (cancel === 'pointercancel') el.dispatch('pointercancel', { target: t, pointerId: 1 });
  el.dispatch('pointerup', { target: t, clientX: 500 + dx, clientY: y0 + dy, pointerId: 1 });
}
async function clickClip(i) { drag(clipEl(i), {}); await flush(); }

(async () => {
  vm.runInContext(scriptSrc, sandbox, { filename: 'ui-script.js' });
  await flush();

  check('load_renders_lanes_clips',
    document.querySelectorAll('.lane').length === 2 && clips().length === 3,
    `lanes=${document.querySelectorAll('.lane').length} clips=${clips().length}`);
  check('undo_redo_enabled', !$('bUndo').disabled && !$('bRedo').disabled);

  /* سحب نقل أفقي: dx=-40 على عرض 800 ومدة 10 => dt=+0.5 (RTL) */
  let n = edits().length;
  drag(clipEl(0), { dx: -40 }); await flush();
  check('drag_move', edits().length === n + 1 && lastEdit().op === 'move'
    && lastEdit().clip_id === 'c1' && lastEdit().start === 0.5,
    JSON.stringify(lastEdit()));

  /* قص نهاية */
  n = edits().length;
  const hend = clipEl(0).children.find(c => c._cls.has('hend'));
  drag(clipEl(0), { dx: -40, target: hend }); await flush();
  check('trim_end', edits().length === n + 1 && lastEdit().op === 'trim'
    && lastEdit().edge === 'end' && lastEdit().delta === 0.5,
    JSON.stringify(lastEdit()));

  /* قص بداية مقيد بـsource_in=0: dt سالب => لا عملية */
  n = edits().length;
  const hstart = clipEl(0).children.find(c => c._cls.has('hstart'));
  drag(clipEl(0), { dx: 40, target: hstart }); await flush();
  check('trim_start_clamped_source_in', edits().length === n,
    `edits=${edits().length - n}`);
  drag(clipEl(0), { dx: -40, target: clipEl(0).children.find(c => c._cls.has('hstart')) });
  await flush();
  check('trim_start', lastEdit().op === 'trim' && lastEdit().edge === 'start'
    && lastEdit().delta === 0.5, JSON.stringify(lastEdit()));

  /* سحب عمودي بين المسارات */
  drag(clipEl(0), { dx: 0, dy: 45, y0: 10 }); await flush();
  check('drag_move_track', lastEdit().op === 'move_track'
    && lastEdit().track_id === 'كابشن', JSON.stringify(lastEdit()));

  /* إفلات بعيد عن كل المسارات: لا نقل مسار */
  drag(clipEl(0), { dx: -40, dy: 400, y0: 10 }); await flush();
  check('drag_far_no_track_change', lastEdit().op === 'move',
    JSON.stringify(lastEdit()));

  /* Escape وpointercancel يلغيان */
  n = edits().length;
  drag(clipEl(0), { dx: -80, cancel: 'escape' }); await flush();
  check('escape_cancels_drag', edits().length === n);
  drag(clipEl(0), { dx: -80, cancel: 'pointercancel' }); await flush();
  check('pointercancel_cancels_drag', edits().length === n);

  /* زر أيمن لا يبدأ سحبًا */
  drag(clipEl(0), { dx: -80, button: 2 }); await flush();
  check('right_click_ignored', edits().length === n);

  /* نقرة بلا حركة: تحديد + عرض، بلا تحرير */
  await clickClip(0);
  check('click_selects_no_edit', edits().length === n
    && $('selInfo').textContent.includes('c1'), $('selInfo').textContent);

  /* split داخل الكليب */
  $('vid').currentTime = 2;
  $('bSplit').onclick(); await flush();
  check('split_inside', lastEdit().op === 'split' && lastEdit().at === 2,
    JSON.stringify(lastEdit()));

  /* عيب محتمل: split خارج الكليب المحدد */
  n = edits().length;
  $('vid').currentTime = 9;
  $('bSplit').onclick(); await flush();
  check('split_outside_blocked', edits().length === n,
    edits().length > n ? 'أُرسل split خارجي: ' + JSON.stringify(lastEdit()) : 'محجوب');

  /* undo/redo أزرار ولوحة مفاتيح */
  $('bUndo').onclick(); await flush();
  check('undo_button', lastEdit().op === 'undo');
  $('bRedo').onclick(); await flush();
  check('redo_button', lastEdit().op === 'redo');
  document.dispatch('keydown', { key: 'z', ctrlKey: true, target: document.body });
  await flush();
  check('ctrl_z_undo', lastEdit().op === 'undo');
  document.dispatch('keydown', { key: 'Z', ctrlKey: true, shiftKey: true, target: document.body });
  await flush();
  check('ctrl_shift_z_redo', lastEdit().op === 'redo');

  /* عيب محتمل: Ctrl+Z أثناء الكتابة في حقل ملاحظة */
  n = edits().length;
  document.dispatch('keydown', { key: 'z', ctrlKey: true, target: $('noteText') });
  await flush();
  check('ctrl_z_in_input_ignored', edits().length === n,
    edits().length > n ? 'أطلق undo مشروع أثناء كتابة نص' : 'محجوب');

  /* ترتيب */
  await clickClip(0);
  $('bLater').onclick(); await flush();
  check('reorder_later', lastEdit().op === 'reorder' && lastEdit().to_index === 1,
    JSON.stringify(lastEdit()));
  n = edits().length;
  await clickClip(0);
  $('bEarlier').onclick(); await flush();
  check('reorder_at_edge_noop', edits().length === n);

  /* حذف مع تأكيد */
  await clickClip(1);
  $('bDelete').onclick(); await flush();
  check('delete_clip', lastEdit().op === 'delete' && lastEdit().clip_id === 'c1b',
    JSON.stringify(lastEdit()));

  /* نص كابشن على كليب نصي */
  await clickClip(2);
  $('bCapText').onclick(); await flush();
  check('caption_text_ok', lastEdit().op === 'caption_text'
    && lastEdit().clip_id === 'c2', JSON.stringify(lastEdit()));

  /* عيب محتمل: نص كابشن على كليب فيديو */
  await clickClip(0);
  n = edits().length;
  $('bCapText').onclick(); await flush();
  check('caption_text_on_video_blocked', edits().length === n,
    edits().length > n ? 'أُرسل caption_text لكليب فيديو' : 'محجوب');

  /* إضافة كليب: محدد كابشن ثم محدد فيديو */
  await clickClip(2);
  $('addClipPath').value = '/tmp/x.mp4';
  $('bAddClip').onclick(); await flush();
  check('add_clip_not_on_caption_track',
    lastEdit().op === 'add_clip' && lastEdit().track_id !== 'كابشن',
    JSON.stringify(lastEdit()));
  await clickClip(0);
  $('bAddClip').onclick(); await flush();
  check('add_clip_on_video_track', lastEdit().op === 'add_clip'
    && lastEdit().track_id === 'رئيسي', JSON.stringify(lastEdit()));

  /* مشاريع: تبديل وإنشاء */
  $('projSel').value = '/tmp/p.json';
  await $('projSel').onchange(); await flush();
  check('project_switch', calls.some(c => c.path === '/api/projects/switch'));
  $('newProjName').value = 'جديد';
  await $('bNewProj').onclick(); await flush();
  check('project_create', calls.some(c => c.path === '/api/projects'));

  /* تصدير وملاحظة */
  $('bExport').onclick(); await flush();
  const exp = calls.find(c => c.path === '/api/export');
  check('export_call', !!exp && exp.body.chunked === false
    && exp.body.word_captions === false, JSON.stringify(exp && exp.body));
  $('vid').currentTime = 1.25;
  $('noteText').value = 'ملاحظة اختبار';
  await $('bNote').onclick(); await flush();
  check('note_add', calls.some(c => c.path === '/api/notes' && c.body
    && c.body.text === 'ملاحظة اختبار'));

  /* نقر مسار للتنقل الزمني (RTL: يمين=بداية) */
  $('vid').src = '/media/final.mp4';
  const lane = document.querySelectorAll('.lane')[0];
  lane.onclick({ clientX: 100 });   // أقصى اليسار => نهاية المدة
  check('lane_click_seek_rtl', Math.abs($('vid').currentTime - 10) < 0.01,
    'currentTime=' + $('vid').currentTime);

  const failed = results.filter(r => !r.ok);
  console.log(JSON.stringify({
    total: results.length, passed: results.length - failed.length,
    failed: failed.map(f => f.name), results,
    edit_ops: edits().map(e => e.op),
  }, null, 1));
})().catch(e => {
  console.log(JSON.stringify({ error: String(e && e.stack || e), results }, null, 1));
  process.exitCode = 1;
});
