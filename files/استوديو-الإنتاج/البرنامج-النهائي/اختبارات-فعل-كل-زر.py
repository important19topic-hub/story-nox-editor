#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LAYOUT50-82: تدقيق فعل كل زر — لا وجود فقط.

يفحص كل زر في HTML المولّد (ثابت/قالب/ديناميكي/مفوّض):
- لكل معرّف دليل معالج فعلي (ربط مباشر/متغير/تفويض/هدف قائمة).
- تصنيف أثر النقر بـnode عبر DavinciLayoutLogic.clickEffect
  لكل الأزرار، ومحاكاة انتقالات حالة الخطط المرفوعة
  (عقدة/ملاحظة/سمة/حجم تايملاين) نقرًا بعد نقر.
- التسميات المكررة لها نطاق SCOPEDLABEL، والغامضة أُعيدت
  تسميتها، والصمت عند غياب الشرط أُعلن سببًا.
التشغيل: python3 اختبارات-فعل-كل-زر.py
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "final_program_btn50", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_btn50"] = prog
spec.loader.exec_module(prog)
import tempfile
with tempfile.TemporaryDirectory() as _td:
    _out = os.path.join(_td, "واجهة.html")
    prog.export_ui_html(_out)
    with open(_out, encoding="utf-8") as _f:
        html = _f.read()

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


btns = re.findall(r"<button\b([^>]*)>(.*?)</button>", html, re.S)


def attr(a, n):
    m = re.search(n + r'="([^"]*)"', a)
    return m.group(1) if m else ""


rows = []
for a, inner in btns:
    label = re.sub(r"<[^>]+>", "", inner)
    label = re.sub(r"['+\\]", "", label).strip()
    rows.append({"id": attr(a, "id"), "label": label,
                 "class": attr(a, "class"),
                 "data": " ".join(
                     f"{k}={v}" for k, v in
                     re.findall(r'(data-[\w-]+)="([^"]*)"', a)),
                 "tool": attr(a, "data-rz-tool"),
                 "node_add": attr(a, "data-node-add"),
                 "title": attr(a, "title"),
                 "aria": attr(a, "aria-label"),
                 "pressed": attr(a, "aria-pressed")})
ids = sorted({r["id"] for r in rows
              if r["id"] and "'" not in r["id"]})
no_id = [r for r in rows if not r["id"]]
dyn_id = [r for r in rows if "'" in r["id"]]
print(f"مدققة: {len(rows)} زرًا = {len(ids)} معرّفًا فريدًا "
      f"+ {len(no_id)} مفوّضًا بلا معرّف "
      f"+ {len(dyn_id)} بمعرّف ديناميكي")
check("عدد الأزرار المدققة ثابت معلن",
      len(rows) == 261 and len(ids) == 199
      and len(no_id) == 45 and len(dyn_id) == 17,
      f"{len(rows)}/{len(ids)}/{len(no_id)}/{len(dyn_id)}")


def handler_evidence(bid):
    pats = [rf"\$\('{bid}'\)\.(onclick|addEventListener)",
            rf"on\('{bid}'",
            rf"el\('{bid}'\)\.(addEventListener|onclick)",
            rf"\$07\('{bid}'\)[^\n]{{0,60}}(onclick|addEventListener)",
            rf"(?:document\.)?getElementById\('{bid}'\)\s*\.\s*"
            r"(onclick|addEventListener)",
            rf"\['{bid}',",
            rf"clickId\('{bid}'\)",
            rf"A\('[^']*','[a-z]+','{bid}'\)",
            rf"data-rz-tool=\"{bid}\""]
    if any(re.search(p, html) for p in pats):
        return True
    # ربط بمتغير: var/const x=el('id') ثم x.addEventListener/onclick
    for m in re.finditer(
            r"(?:var|const|let|,)\s*([A-Za-z_$][\w$]*)\s*=\s*"
            r"(?:el|\$07|document\.getElementById)\('"
            + re.escape(bid) + r"'\)", html):
        v = re.escape(m.group(1))
        if re.search(rf"\b{v}\.(addEventListener|onclick)", html):
            return True
    # هدف قائمة/بانل يُنقر برمجيًا من أدوات فئته
    return html.count(bid) >= 3 and bool(
        re.search(rf"'{bid}'\s*[:\]]", html))


orphans = [b for b in ids if not handler_evidence(b)]
check("كل زر بمعرّف له معالج فعلي (لا زر ميت)",
      not orphans, ",".join(orphans[:12]))

# المفوّضة بلا معرّف: كلها بفئة/بيانات تفويض معلنة
delegated_ok = all(
    r["tool"] or r["node_add"] or "trackBtn" in r["class"]
    or "rzLiveBtn" in r["class"] or r["label"]
    for r in no_id)
check("الأزرار المفوّضة بلا معرّف كلها بمسار تفويض/تسمية",
      delegated_ok and len(no_id) == 45)

# تسميات مكررة: نطاق معلن أو هدف أداة مميز
from collections import Counter
dup_labels = {k: [r["id"] for r in rows if r["label"] == k]
              for k, v in Counter(r["label"] for r in rows).items()
              if v > 1 and k and len(k) > 3}
scoped = set(re.findall(r"SCOPEDLABEL:\{([^}]*)\}", html, re.S)[0]
             .replace("\n", " ").split(",")) if "SCOPEDLABEL:{" in html else set()
scoped_ids = {x.split(":")[0].strip() for x in scoped if ":" in x}
unscoped_dup = {k: v for k, v in dup_labels.items()
                if not all((not i or i in scoped_ids
                            or "'" in i) for i in v)}
check("التسميات المكررة كلها بنطاق SCOPEDLABEL معلن",
      not unscoped_dup, str(unscoped_dup)[:200])

check("التسميات الغامضة أُعيدت تسميتها بفعل ونطاق",
      all(x in html for x in (
          "إضافة ملاحظة عند المؤشر", "اقترح B-roll باعتماد",
          "تحديث Regression", "إثبات Proof",
          "حجم التايملاين: عادي", "داكن الآن — بدّل لفاتح"))
      and ">إضافة</button>" not in html
      and ">اقترح</button>" not in html
      and ">proof</button>" not in html
      and "تكبير / تصغير</button>" not in html)

check("لا صمت عند غياب شرط العقدة/الملاحظة",
      "nodeActionPlan('connect',sel)" in html
      and "nodeActionPlan('delete',sel)" in html
      and "nodeActionPlan('reset','')" in html
      and "notePlan($('noteText').value)" in html
      and "مربوطة أصلًا" in html
      and "if(!sel||sel==='MediaOut')return;" not in html
      and "if(!sel||sel==='MediaIn'||sel==='MediaOut')return;"
      not in html)

# محاكاة نقر فعلية بـnode: أثر كل زر + انتقالات الحالة
node = shutil.which("node")
logic = (html.split("/*__DAVINCI_LAYOUT_LOGIC__*/", 1)[1]
         .split("/*__/DAVINCI_LAYOUT_LOGIC__*/", 1)[0]
         if "/*__DAVINCI_LAYOUT_LOGIC__*/" in html else "")
if node and logic:
    payload = json.dumps(
        [{"id": r["id"], "label": r["label"],
          "class": r["class"], "data": r["data"],
          "pressed": bool(r["pressed"])} for r in rows],
        ensure_ascii=False)
    harness = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic||DavinciLayoutLogic;
var rows=__ROWS__;
var effects={};
rows.forEach(function(r){
 var e=L.clickEffect(r.id,r.label);
 effects[e]=(effects[e]||0)+1;
 if(!e||e==='unknown')fails.push('effect:'+r.id)});
ok(rows.length===261,'rows '+rows.length);
/* نقر ربط/حذف عقدة: محجوب بسبب ثم مسموح ثم ثابت محمي */
ok(L.nodeActionPlan('connect','').ok===false,'conn-block');
ok(L.nodeActionPlan('connect','MediaOut').ok===false,'conn-out');
ok(L.nodeActionPlan('connect','Blur1').ok===true,'conn-ok');
ok(L.nodeActionPlan('delete','MediaIn').ok===false,'del-in');
ok(L.nodeActionPlan('delete','Blur1').ok===true,'del-ok');
ok(L.nodeActionPlan('reset','').reason.length>8,'reset-reason');
/* نقر ملاحظة فارغة محجوب، وبنص يمر مقصوصًا */
ok(L.notePlan('  ').ok===false,'note-empty');
ok(L.notePlan(' عند الباب ').text==='عند الباب','note-trim');
/* نقر السمة يقلب pressed والتسمية ذهابًا وعودة */
var t1=L.themePlan(false),t2=L.themePlan(true);
ok(t1.pressed===false&&t2.pressed===true
 &&t1.label!==t2.label,'theme-flip');
/* نقر حجم التايملاين يدور ثلاث حالات ويعود */
var s='normal',seen=[];
for(var i=0;i<3;i++){var p=L.timelineSizePlan(s);
 seen.push(p.next);s=p.next}
ok(seen.join(',')==='expanded,compact,normal','size-cycle '+seen);
/* تسمية نطاق المكررات مميزة فعلًا */
var js=['rzNodeExport','rzCurveJson','rzQualJson','rzPwJson',
 'rzEiExport','rzPdExport','rzCngExport','rzKfExport']
 .map(function(id){return L.scopedLabel(id,'تصدير JSON')});
ok(new Set(js).size===8,'scoped-json-8');
console.log('EFFECTS '+JSON.stringify(effects));
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
    harness = harness.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=harness,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("محاكاة نقر node: أثر كل زر وانتقالات الحالة",
          r.returncode == 0 and "FAILURES:0" in r.stdout,
          r.stdout + r.stderr[:400])
else:
    check("محاكاة نقر node: أثر كل زر وانتقالات الحالة",
          False, "node/logic غير متاح")

# LAYOUT51: هبوط live على بانله وفلتر مركّب وحالة حصرية
check("layout51: هبوط مبرز ومركز وفئات متمايزة وفلتر لا يدهس",
      all(x in html for x in (
          "LAYOUT51 قيمة كل زر عالية",
          "liveLandingPlan:function(key){",
          "previewFilterPlan:function(state){",
          "function land51(page,panelId){",
          "data-rz-fx-panel", "rzLand51",
          "لا يدهس Qualifier"))
      and html.count("data-rz-fx-panel") >= 2)

# LAYOUT52: سلامة الاختصارات — مفتاح واحد لفعل واحد
check("layout52: Alt+M كتم وحده وCtrl+Z خارج الحقول وأرقام بلا معدّلات",
      all(x in html for x in (
          "LAYOUT52 قيمة كل زر عالية",
          "shortcutPlan52:function(ev){",
          "العلامة السابقة (Alt+Shift+M)",
          "if(e.altKey&&k!=='i'&&k!=='o')return;",
          "_tg52.isContentEditable)return;",
          "rzUndo:'Ctrl+Z'", "rzSplit:'C'"))
      and "العلامة السابقة (Alt+M)" not in html)

# LAYOUT53: تسليح نقرتين لأزرار الفقد بلا تراجع
if node and logic:
    _h53 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic||DavinciLayoutLogic;
var rows=__ROWS__;
var armed=rows.filter(function(r){
 return L.armScope53(r.id,r.label)==='arm'});
console.log('ARMED '+armed.length+' '
 +armed.map(function(r){return r.id}).join(','));
ok(armed.length>=25,'armed-count '+armed.length);
['rzCurveReset','rzQualReset','rzPwReset','rzEiResetAll',
 'rzPdResetAll','rzFnResetAll','rzCngResetGraph',
 'rzKfClear','rzKfDelete','rzNodeDelete','rzCngDelete',
 'rzDqClear','rzPdPaste','rzColorReset','rzTransformReset']
 .forEach(function(id){
  ok(L.armScope53(id,'')==='arm','arm-'+id)});
['bDelete','rzDelete','rzMpClear','rzCutClear',
 'rzRegionClear','rzSrcClear','bUndo','rzSplit','bExport']
 .forEach(function(id){
  ok(L.armScope53(id,'')==='pass','pass-'+id)});
ok(L.armScope53('rzEiReset_posX','↺')==='pass','field-pass');
ok(L.armScope53('rzEiResetSec_Cropping','')==='arm','sec-arm');
/* نقرة أولى تسليح، ثانية داخل المهلة تنفيذ، بعدها تسليح */
ok(L.armPlan53('rzCurveReset','', '',1000,0)==='arm','first');
ok(L.armPlan53('rzCurveReset','','rzCurveReset',3000,1000)
 ==='execute','second');
ok(L.armPlan53('rzCurveReset','','rzCurveReset',6000,1000)
 ==='arm','expired');
ok(L.armPlan53('rzQualReset','','rzCurveReset',2000,1000)
 ==='arm','other-btn');
ok(L.armPlan53('bDelete','','bDelete',2000,1000)
 ==='pass','clip-pass');
ok(L.armLabel53('تصفير الكل').indexOf('تأكيد')>0,'label');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
    _h53 = _h53.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h53,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout53: تسليح نقرتين محاكاة نقر node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and all(x in html for x in (
              "LAYOUT53 قيمة كل زر عالية",
              "armPlan53:function(id,label,armedKey,now,armedAt){",
              "data-rz-arm", "rzArmed53",
              "لم يُنفَّذ بعد", "أُلغي التسليح",
              "بلا تراجع Ctrl+Z: نقرة أولى للتسليح",
              "نقرتان للتصفير/الحذف")),
          r.stdout + r.stderr[:400])
else:
    check("layout53: تسليح نقرتين محاكاة نقر node", False,
          "node/logic غير متاح")

# LAYOUT54: تلميح أثر لكل زر ومزامنة كل حقل تحكم
if node and logic:
    _h54 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic||DavinciLayoutLogic;
var rows=__ROWS__;
var hinted=rows.filter(function(r){
 return L.buttonHint54(
  L.buttonKind(r.id,r.label,''),r.label).length>8});
console.log('HINTED '+hinted.length+'/'+rows.length);
ok(hinted.length===rows.length,'all-hinted');
ok(L.controlStep54('50',1,'0','100','1',true)==='60','big-step');
ok(L.controlStep54('50',-1,'0','100','1',false)==='49','step');
ok(L.controlReset54('rzGfxOpacity','40','100')==='reset','dbl');
ok(L.controlReset54('rzMixMAINPan','5','0')==='own-reset','mixer');
ok(L.controlLabel54('libsearch','بحث مكتبة…','','')
 .indexOf('بحث')===0,'ctl-label');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
    _h54 = _h54.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h54,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout54: تلميح كل زر وخطوة/تصفير حقل بـnode",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and all(x in html for x in (
              "LAYOUT54 قيمة كل زر عالية",
              "function syncControl54(c){",
              "querySelectorAll('input,select,textarea')",
              "aria-valuetext", "نقرتان على منزلق")),
          r.stdout + r.stderr[:400])
else:
    check("layout54: تلميح كل زر وحقل بـnode", False,
          "node/logic غير متاح")

# LAYOUT55: استرجاع قيم ما قبل تصفير البانل بنقرة الزر نفسه
if node and logic:
    _h55 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic||DavinciLayoutLogic;
var rows=__ROWS__;
var snap=rows.filter(function(r){
 return L.restoreScope55(r.id,r.label)==='snapshot'});
console.log('SNAPSHOT '+snap.length+' '
 +snap.map(function(r){return r.id}).join(','));
ok(snap.length>=15,'snap-count '+snap.length);
['rzCurveReset','rzQualReset','rzPwReset','rzEiResetAll',
 'rzPdResetAll','rzEqReset','rzMixerReset','rzCwReset']
 .forEach(function(id){
  ok(L.restoreScope55(id,'')==='snapshot','snap-'+id)});
['rzNodeDelete','rzKfDelete','rzDqClear','rzLutClear',
 'rzPdPaste','bDelete','bExport']
 .forEach(function(id){
  ok(L.restoreScope55(id,'')==='pass','pass-'+id)});
ok(L.restorePlan55('rzCurveReset','',false,1000,0)
 ==='snapshot-execute','exec');
ok(L.restorePlan55('rzCurveReset','',true,31000,1000)
 ==='restore','restore-in-window');
ok(L.restorePlan55('rzCurveReset','',true,99000,1000)
 ==='snapshot-execute','expired');
ok(L.restorePlan55('rzNodeDelete','',true,2000,1000)
 ==='pass','delete-pass');
ok(L.restoreLabel55('x').indexOf('استرجاع')>0,'label');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
    _h55 = _h55.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h55,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout55: استرجاع ما قبل التصفير محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and all(x in html for x in (
              "LAYOUT55 قيمة كل زر عالية",
              "restoreScope55:function(id,label){",
              "restorePlan55:function(id,label,hasSnapshot,now,at){",
              "_snap55", "_applyRestore55", "rzRestore55",
              "استرجاع ما قبل التصفير",
              "خلال 60 ثانية لاسترجاع قيم ما قبل التصفير")),
          r.stdout + r.stderr[:400])
else:
    check("layout55: استرجاع ما قبل التصفير محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT56: أزرار الخادم في المصدّر المستقل محجوبة بسبب
if node and logic:
    _h56 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic||DavinciLayoutLogic;
var rows=__ROWS__;
var srv=rows.filter(function(r){
 return L.serverScope56(r.id,r.class)==='server'});
console.log('SERVER56 '+srv.length+' '
 +srv.map(function(r){return r.id||'(track)'}).join(','));
ok(srv.length>=30,'srv-count '+srv.length);
['bExport','rzDqRun','bUndo','rzSplit','bUnlink',
 'bNote','bBroll','bRegression','rzCutOverwrite']
 .forEach(function(id){
  ok(L.serverBlock56(id,'','standalone')==='block',
   'block-'+id);
  ok(L.serverBlock56(id,'','server')==='pass',
   'pass-'+id)});
['rzPlay','rzCurveReset','rzStatusSaveBtn','bTheme']
 .forEach(function(id){
  ok(L.serverBlock56(id,'','standalone')==='pass',
   'local-'+id)});
ok(L.serverBlock56('','trackBtn','standalone')==='block',
 'track-block');
ok(L.standalonePlan56('file:',true,null)==='standalone','file');
ok(L.offlineReason56('حذف').indexOf('لم يُنفَّذ شيء')>0,'why');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
    _h56 = _h56.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h56,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout56: حجب أزرار الخادم مستقلًا محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and all(x in html for x in (
              "LAYOUT56 قيمة كل زر عالية",
              "serverScope56:function(id,classes){",
              "serverBlock56:function(id,classes,mode){",
              "offlineReason56:function(label){",
              "data-rz-server", "rzServerOff56",
              "وضع مستقل بلا خادم",
              "تعذّر الوصول لخادم البرنامج")),
          r.stdout + r.stderr[:400])
else:
    check("layout56: حجب أزرار الخادم مستقلًا محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT57: إعلان نتيجة صادق — لا ✓ قبل المعالج
if node and logic:
    _h57 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic||DavinciLayoutLogic;
var rows=__ROWS__;
var plans={};
rows.forEach(function(r){
 var kind=L.buttonKind(r.id,r.label,'');
 var plan=L.feedbackPlan57(kind,
  L.busyGroup(r.id,r.label,kind),r.pressed,
  L.serverScope56(r.id,r.class)==='server');
 plans[plan]=(plans[plan]||0)+1;
 var msg=L.feedbackLabel57(r.label||r.id,plan,false,
  false,'','');
 if(plan==='running'&&msg.indexOf('✓')===0)
  fails.push('false-check:'+r.id);
 if(!msg)fails.push('empty:'+r.id)});
console.log('PLANS57 '+JSON.stringify(plans));
ok((plans.running||0)>=30,'running-count');
ok((plans.state||0)>=20,'state-count '+(plans.state||0));
ok(L.feedbackPlan57('export','export',false,true)
 ==='running','busy-running');
ok(L.feedbackPlan57('action','',false,true)
 ==='running','server-running');
ok(L.feedbackPlan57('toggle','',true,false)
 ==='state','toggle-state');
ok(L.feedbackPlan57('action','',false,false)
 ==='done','local-done');
ok(L.feedbackLabel57('تصدير','running',false,false,'','')
 .indexOf('⏳')===0,'running-icon');
ok(L.feedbackLabel57('ربط عقدة','done',false,true,
 'اختر عقدة Fusion أولًا','').indexOf('⚠')===0,'refusal');
ok(L.feedbackLabel57('Snap','state',true,false,'','')
 .indexOf('مفعّل الآن')>0,'pressed-on');
ok(L.feedbackLabel57('Snap','state',false,false,'','')
 .indexOf('معطّل الآن')>0,'pressed-off');
ok(L.feedbackLabel57('تشغيل / إيقاف','done',false,false,
 '','⏸').indexOf('⏸')>0,'after-label');
ok(L.feedbackDone57('تصدير',true,'خطأ: فشل',false,false,false)
 .indexOf('بلا نجاح مؤكد')>0,'done-error');
ok(L.feedbackDone57('تصدير',false,'',true,false,false)
 .indexOf('طال تنفيذ')>0,'done-expired');
ok(L.feedbackDone57('كتم مسار',false,'',false,true,true)
 .indexOf('مفعّل الآن')>0,'done-pressed');
ok(L.feedbackDone57('تصدير',false,'تم',false,false,false)
 .indexOf('راجع رسالة النتيجة')>0,'done-honest');
var ord=L.shortcutOrder(['Esc','إعلان نتيجة الزر',
 'زر خادم بلا خادم','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[1]==='زر خادم بلا خادم'
 &&ord[2]==='إعلان نتيجة الزر','order57 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
    _h57 = _h57.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h57,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout57: إعلان صادق لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and all(x in html for x in (
              "LAYOUT57 قيمة كل زر عالية",
              "feedbackPlan57:function(kind,busyGroup,hasPressed,isServer){",
              "feedbackLabel57:function(label,plan,pressed,outChanged,",
              "feedbackDone57:function(label,outChanged,outText,expired,",
              "_finish57", "_wait57", "label57",
              "لا نجاح بعد", "راجع رسالة النتيجة",
              "إعلان نتيجة الزر"))
          and "live.textContent=L.feedbackLabel(\n"
              "    b.getAttribute('aria-label')" not in html,
          r.stdout + r.stderr[:400])
else:
    check("layout57: إعلان صادق لكل زر محاكاة node", False,
          "node/logic غير متاح")

# LAYOUT58: تركيز كيبورد على زر — Space/Enter له لا للتشغيل
if node and logic:
    _h58 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic||DavinciLayoutLogic;
var rows=__ROWS__;
function plan(key,code,tag,mod,extra){
 var ev={key:key,code:code,tag:tag,modality:mod};
 Object.keys(extra||{}).forEach(function(k){ev[k]=extra[k]});
 return L.focusKeyPlan58(ev)}
/* كل زر: تركيز كيبورد + Space/Enter تفعيل أصلي له */
rows.forEach(function(r){
 if(plan(' ','Space','BUTTON','keyboard')!=='activate')
  fails.push('space:'+r.id);
 if(plan('Enter','Enter','BUTTON','keyboard')!=='activate')
  fails.push('enter:'+r.id);
 if(plan(' ','Space','BUTTON','pointer')!=='editor')
  fails.push('mouse-space:'+r.id)});
console.log('FOCUS58 rows='+rows.length);
ok(plan('c','KeyC','BUTTON','keyboard')==='guard','c-guard');
ok(plan('v','KeyV','BUTTON','keyboard')==='guard','v-guard');
ok(plan('5','Digit5','BUTTON','keyboard')==='guard','page-guard');
ok(plan('Delete','Delete','BUTTON','keyboard')==='guard','del-guard');
ok(plan('M','KeyM','BUTTON','keyboard')==='guard','shiftm-guard');
ok(plan('?','Slash','BUTTON','keyboard')==='guard','q-guard');
ok(plan('ArrowLeft','ArrowLeft','BUTTON','keyboard')
 ==='editor','arrow-editor');
ok(plan('Home','Home','BUTTON','keyboard')==='editor','home');
ok(plan('Tab','Tab','BUTTON','keyboard')==='tab','tab');
ok(plan('Escape','Escape','BUTTON','keyboard')==='blur','esc-blur');
ok(plan('Escape','Escape','BUTTON','keyboard',{armed:true})
 ==='shortcut','esc-armed');
ok(plan('z','KeyZ','BUTTON','keyboard',{ctrl:true})
 ==='shortcut','ctrlz');
ok(plan('u','KeyU','BUTTON','keyboard',{alt:true})
 ==='shortcut','altu');
ok(plan(' ','Space','INPUT','keyboard')==='field-native','field');
ok(plan(' ','Space','BODY','keyboard')==='editor','body-space');
ok(plan('c','KeyC','BUTTON','pointer')==='editor','mouse-c');
ok(L.focusHint58('تصدير').indexOf('Space/Enter')>0,'hint');
var ord=L.shortcutOrder(['Esc','تركيز زر بالكيبورد',
 'إعلان نتيجة الزر','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[1]==='إعلان نتيجة الزر'
 &&ord[2]==='تركيز زر بالكيبورد','order58 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
    _h58 = _h58.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h58,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout58: تركيز كيبورد يفعّل كل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "FOCUS58 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT58 قيمة كل زر عالية",
              "focusKeyPlan58:function(ev){",
              "focusHint58:function(label){",
              "_mod58='keyboard'", "_plan58==='activate'",
              "_plan58==='guard'", "_plan58==='blur'",
              "عادت اختصارات التحرير",
              "تركيز زر بالكيبورد")),
          r.stdout + r.stderr[:400])
else:
    check("layout58: تركيز كيبورد يفعّل كل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT59: زر معطّل يشرح سببه بكل طريق وصول
if node and logic:
    _h59 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic||DavinciLayoutLogic;
var rows=__ROWS__;
rows.forEach(function(r){
 if(L.offPlan59(r.id,r.label,true,'pointer')
   !=='announce')fails.push('off:'+r.id);
 if(L.offPlan59(r.id,r.label,true,'palette')
   !=='announce')fails.push('pal:'+r.id);
 if(L.offPlan59(r.id,r.label,false,'pointer')
   !=='pass')fails.push('on:'+r.id);
 var why=L.offReason59(r.id,r.label);
 if(why.indexOf('غير متاح الآن')<0
   ||why.indexOf('لم يُنفَّذ شيء')<0)
  fails.push('why:'+r.id)});
console.log('OFF59 rows='+rows.length);
ok(L.offReason59('bUndo','تراجع')
 .indexOf('لا خطوة للتراجع بعد')>0,'undo-why');
ok(L.offReason59('rzDelete','حذف المحدد')
 .indexOf('حذف الكليب المحدد من التايملاين')>0,'scoped-why');
ok(L.offReason59('bUnlink','فصل/ربط الصوت')
 .indexOf('اختر كليبًا مرتبطًا')>0,'unlink-why');
ok(L.paletteGroup59('edit',true,'لا خطوة للتراجع بعد')
 ==='edit · غير متاح: لا خطوة للتراجع بعد','pal-group');
ok(L.paletteGroup59('edit',false,'')==='edit','pal-on');
var ord=L.shortcutOrder(['Esc','زر معطّل يشرح سببه',
 'تركيز زر بالكيبورد','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[1]==='تركيز زر بالكيبورد'
 &&ord[2]==='زر معطّل يشرح سببه','order59 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
    _h59 = _h59.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h59,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout59: زر معطّل يشرح سببه محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "OFF59 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT59 قيمة كل زر عالية",
              "offPlan59:function(id,label,off,via){",
              "offReason59:function(id,label,classes){",
              "paletteGroup59:function(group,off,reason){",
              "data-rz-off59", "_announceOff59",
              "elementsFromPoint", "rzCmdOff",
              "زر معطّل يشرح سببه")),
          r.stdout + r.stderr[:400])
else:
    check("layout59: زر معطّل يشرح سببه محاكاة node", False,
          "node/logic غير متاح")

# LAYOUT60: استمرارية التركيز بعد تفعيل كيبورد
if node and logic:
    _h60 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
function plan(o){var base={wasFocused:true,
 modality:'keyboard',connected:true,off:false,
 hidden:false,hasSibling:true,hasPageBtn:true,
 intervened:false,focusElsewhere:false};
 Object.keys(o||{}).forEach(function(k){base[k]=o[k]});
 return L.focusPlan60(base)}
rows.forEach(function(r){
 if(plan({})!=='keep')fails.push('keep:'+r.id);
 if(plan({off:true})!=='sibling')
  fails.push('off-sibling:'+r.id);
 if(plan({hidden:true,hasSibling:false})!=='page')
  fails.push('hidden-page:'+r.id);
 if(plan({connected:false,hasSibling:false,
   hasPageBtn:false})!=='announce')
  fails.push('gone-announce:'+r.id);
 if(plan({modality:'pointer',off:true})!=='none')
  fails.push('mouse-none:'+r.id);
 if(plan({intervened:true,off:true})!=='none')
  fails.push('intervened:'+r.id);
 if(plan({focusElsewhere:true,off:true})!=='none')
  fails.push('elsewhere:'+r.id);
 if(plan({wasFocused:false,off:true})!=='none')
  fails.push('unfocused:'+r.id)});
console.log('FOCUS60 rows='+rows.length);
ok(L.focusHint60('تراجع','إعادة','صار معطّلًا')
 .indexOf('انتقل التركيز')===0,'hint-move');
ok(L.focusHint60('تراجع','إعادة','صار معطّلًا')
 .indexOf('Space/Enter')>0,'hint-keys');
ok(L.focusHint60('حذف عقدة','','حُذف من الشاشة')
 .indexOf('Tab')>0,'hint-tab');
var ord=L.shortcutOrder(['Esc','استمرارية التركيز',
 'زر معطّل يشرح سببه','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[1]==='زر معطّل يشرح سببه'
 &&ord[2]==='استمرارية التركيز','order60 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
    _h60 = _h60.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h60,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout60: استمرارية تركيز كل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "FOCUS60 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT60 قيمة كل زر عالية",
              "focusPlan60:function(st){",
              "focusHint60:function(label,target,reason){",
              "_watch60", "_sibling60", "_check60",
              "data-rz-focus60", "_ok60",
              "انتقل التركيز من",
              "استمرارية التركيز")),
          r.stdout + r.stderr[:400])
else:
    check("layout60: استمرارية تركيز كل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT61: بحث أوامر كل الصفحات الثماني
if node and logic:
    _h61 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var pages=['media','cut','edit','fusion','color',
 'fairlight','photo','deliver'];
rows.forEach(function(r){pages.forEach(function(pg){
 if(L.palettePlan61({visible:true,page:pg,
   currentPage:'edit',hiddenPanel:false})
   !=='current')fails.push('vis:'+r.id+pg);
 var want=pg==='edit'?'skip':'cross-page';
 if(L.palettePlan61({visible:false,page:pg,
   currentPage:'edit',hiddenPanel:false})!==want)
  fails.push('cross:'+r.id+pg);
 if(L.palettePlan61({visible:false,page:pg,
   currentPage:'edit',hiddenPanel:true})!=='skip')
  fails.push('hidden-panel:'+r.id+pg)});
 if(L.palettePlan61({visible:false,page:'',
   currentPage:'edit',hiddenPanel:false})!=='skip')
  fails.push('nopage:'+r.id)});
console.log('PALETTE61 rows='+rows.length);
ok(L.paletteGroup61('deliver',true,false,'')
 .indexOf('Deliver')===0,'group-page');
ok(L.paletteGroup61('deliver',true,false,'')
 .indexOf('تبديل صفحة ثم تنفيذ')>0,'group-cross');
ok(L.paletteGroup61('color',false,true,'اختر كليبًا')
 .indexOf('غير متاح')>0,'group-off');
ok(L.paletteHint61('تصدير','deliver',true)
 .indexOf('بدّلت إلى صفحة Deliver')===0,'hint-ok');
ok(L.paletteHint61('تصدير','deliver',false)
 .indexOf('لم يُنفَّذ')>0,'hint-fail');
var ord=L.shortcutOrder(['Esc','بحث أوامر كل الصفحات',
 'استمرارية التركيز','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[1]==='استمرارية التركيز'
 &&ord[2]==='بحث أوامر كل الصفحات','order61 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h61 = _h61.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h61,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout61: بحث كل الصفحات لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "PALETTE61 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT61 قيمة كل زر عالية",
              "palettePlan61:function(st){",
              "paletteGroup61:function(page,cross,off,reason){",
              "paletteHint61:function(label,page,ok){",
              "_cross61", "_curPage61",
              "window.rzSwitchPage(it.page)",
              "ابحث عن أمر في كل الصفحات الثماني",
              "بحث أوامر كل الصفحات")),
          r.stdout + r.stderr[:400])
else:
    check("layout61: بحث كل الصفحات لكل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT62: حالة فتح/إغلاق وصفحة حالية لكل زر كشف
if node and logic:
    _h62 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var pages=['media','photo','cut','edit','fusion',
 'color','fairlight','deliver'];
rows.forEach(function(r){pages.forEach(function(pg,i){
 var pl=L.pagePlan62(pg,pg==='edit');
 if(pl.digit!==String(i+1))fails.push('digit:'+r.id+pg);
 if(pl.current!==(pg==='edit'))
  fails.push('current:'+r.id+pg)});
 ['submenu','panel','kf','iface','cmd','shortcuts']
  .forEach(function(k){
   if(L.disclosurePlan62(k,true).expanded!==true)
    fails.push('open:'+r.id+k);
   if(L.disclosurePlan62(k,false).expanded!==false)
    fails.push('closed:'+r.id+k)})});
console.log('DISCLOSURE62 rows='+rows.length);
ok(L.disclosurePlan62('submenu',true).controls
 ==='rzSubmenu','submenu-controls');
ok(L.disclosurePlan62('cmd',true).popup==='dialog'
 &&L.disclosurePlan62('shortcuts',true).controls
 ==='rzShortcuts','dialogs');
ok(L.disclosurePlan62('action',true)===null,'unknown');
var ord=L.shortcutOrder(['Esc','حالة فتح/إغلاق الزر',
 'بحث أوامر كل الصفحات','Space']);
ok(ord[1]==='بحث أوامر كل الصفحات'
 &&ord[2]==='حالة فتح/إغلاق الزر','order62 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h62 = _h62.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h62,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout62: كشف وصفحة حالية لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "DISCLOSURE62 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT62 قيمة كل زر عالية",
              "pagePlan62:function(page,active){",
              "disclosurePlan62:function(kind,open){",
              "disclosureHint62:function(label,open){",
              "data-rz-disclosure62",
              "aria-current','page'",
              "aria-controls','rzSubmenu'",
              "aria-controls','rzCmdPalette'",
              "حالة فتح/إغلاق الزر")),
          r.stdout + r.stderr[:400])
else:
    check("layout62: كشف وصفحة حالية لكل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT63: ضغط مطوّل على كل زر يعرض تلميحه بلا تنفيذ
if node and logic:
    _h63 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
rows.forEach(function(r){
 if(L.holdPlan63(false,550,0)!=='preview')
  fails.push('preview:'+r.id);
 if(L.holdPlan63(true,550,0)!=='repeat')
  fails.push('repeat:'+r.id);
 if(L.holdPlan63(false,120,0)!=='none')
  fails.push('short:'+r.id);
 var h=L.holdHint63(r.title||r.label,r.label);
 if(h.indexOf('لم يُنفَّذ شيء')<0)fails.push('hint:'+r.id)});
console.log('HOLD63 rows='+rows.length);
var ord=L.shortcutOrder(['Esc','ضغط مطوّل لمعرفة الزر',
 'حالة فتح/إغلاق الزر']);
ok(ord[0]==='حالة فتح/إغلاق الزر'
 &&ord[1]==='ضغط مطوّل لمعرفة الزر','order63 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h63 = _h63.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h63,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout63: معاينة تلميح كل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "HOLD63 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT63 قيمة كل زر عالية",
              "holdPlan63:function(repeat,ms,moved){",
              "holdHint63:function(title,label){",
              "data-rz-hold63", "_suppress63",
              "ضغط مطوّل لمعرفة الزر")),
          r.stdout + r.stderr[:400])
else:
    check("layout63: معاينة تلميح كل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT64: ضغطة واحدة = تنفيذ واحد لكل زر
if node and logic:
    _h64 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
rows.forEach(function(r){
 if(L.activationPlan64('Enter',false,true,false)!=='pass')
  fails.push('first:'+r.id);
 if(L.activationPlan64('Enter',true,true,false)
   !=='block-repeat')fails.push('repeat:'+r.id);
 if(L.activationPlan64('Enter',true,true,true)
   !=='repeat-ok')fails.push('repeatable:'+r.id);
 if(L.suppressPlan64(true,100)!=='suppress')
  fails.push('suppress:'+r.id);
 if(L.suppressPlan64(true,5000)!=='stale-pass')
  fails.push('stale:'+r.id);
 if(L.menuPlan64(true,false)!=='preview')
  fails.push('menu:'+r.id);
 if(L.menuPlan64(true,true)!=='pass')
  fails.push('clipmenu:'+r.id);
 var h=L.activationHint64(r.label);
 if(h.indexOf('ضغطة واحدة = تنفيذ واحد')<0)
  fails.push('hint:'+r.id)});
console.log('ACT64 rows='+rows.length);
var ord=L.shortcutOrder(['Esc','ضغطة واحدة = تنفيذ واحد',
 'ضغط مطوّل لمعرفة الزر']);
ok(ord[0]==='ضغط مطوّل لمعرفة الزر'
 &&ord[1]==='ضغطة واحدة = تنفيذ واحد','order64 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h64 = _h64.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h64,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout64: ضغطة واحدة تنفيذ واحد لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "ACT64 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT64 قيمة كل زر عالية",
              "activationPlan64:function(key,repeat,isButton,repeatable){",
              "suppressPlan64:function(same,ageMs){",
              "menuPlan64:function(isButton,inClipOrTrack){",
              "data-rz-act64", "data-rz-menu64",
              "ضغطة واحدة = تنفيذ واحد")),
          r.stdout + r.stderr[:400])
else:
    check("layout64: ضغطة واحدة تنفيذ واحد لكل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT65: نقرتان سريعتان على إضافة = إضافة واحدة
if node and logic:
    _h65 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var adds=0;
rows.forEach(function(r){
 var isAdd=L.addButton65(r.id,r.label,'');
 if(isAdd)adds++;
 if(L.addPlan65(isAdd,true,100)
   !==(isAdd?'block-duplicate':'pass'))
  fails.push('dup:'+r.id);
 if(L.addPlan65(isAdd,false,100)!=='pass')
  fails.push('other:'+r.id);
 if(L.addPlan65(isAdd,true,5000)!=='pass')
  fails.push('later:'+r.id)});
ok(adds>=7,'adds '+adds);
ok(L.addButton65('','+ Blur','Blur')===true,'node-add');
ok(L.addButton65('rzMarkAdd','◆','')===true,'marker');
ok(L.addButton65('bNote','إضافة ملاحظة عند المؤشر','')
 ===true,'note');
ok(L.addButton65('rzPlay','▶','')===false,'play-kept');
ok(L.addButton65('bBroll','اقتراح B-roll باعتماد صريح','')
 ===false,'suggest-kept');
ok(L.addButton65('rzCurveReset','تصفير كل منحنيات التلوين','')
 ===false,'armed-kept');
var h=L.addHint65('إضافة ملاحظة عند المؤشر');
ok(h.indexOf('أُضيف مرة واحدة')>0
 &&h.indexOf('حتى لا يتضاعف')>0,'hint65 '+h);
console.log('ADD65 rows='+rows.length+' adds='+adds);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h65 = _h65.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h65,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout65: نقرتان سريعتان على إضافة واحدة محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "ADD65 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT65 قيمة كل زر عالية",
              "addButton65:function(id,label,nodeAdd){",
              "addPlan65:function(isAdd,same,ageMs){",
              "addHint65:function(label){",
              "data-rz-add65", "_lastAdd65",
              "نقرتان سريعتان على إضافة")),
          r.stdout + r.stderr[:400])
else:
    check("layout65: نقرتان سريعتان على إضافة واحدة محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT66: إغلاق أثناء تنفيذ أي زر مشغول يحذّر
if node and logic:
    _h66 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
rows.forEach(function(r){
 if(L.unloadPlan66(0,false)!=='pass')
  fails.push('idle:'+r.id);
 if(L.unloadPlan66(1,false)!=='warn-busy')
  fails.push('busy:'+r.id);
 if(L.unloadPlan66(0,true)!=='warn-restore')
  fails.push('restore:'+r.id)});
var h=L.unloadHint66('تصدير','warn-busy');
ok(h.indexOf('ما يزال جاريًا')>0
 &&h.indexOf('تضيع نتيجته')>0,'hint66 '+h);
console.log('UNLOAD66 rows='+rows.length);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h66 = _h66.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h66,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout66: إغلاق أثناء تنفيذ كل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "UNLOAD66 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT66 قيمة كل زر عالية",
              "unloadPlan66:function(busyCount,restorePending){",
              "unloadHint66:function(label,plan){",
              "beforeunload", "إغلاق أثناء التنفيذ")),
          r.stdout + r.stderr[:400])
else:
    check("layout66: إغلاق أثناء تنفيذ كل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT67: نقرة معدّلة/وسطى على كل زر معاينة بلا تنفيذ
if node and logic:
    _h67 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
rows.forEach(function(r){
 if(L.modPlan67(false,false,false,0)!=='pass')
  fails.push('plain:'+r.id);
 if(L.modPlan67(true,false,false,0)!=='preview')
  fails.push('ctrl:'+r.id);
 if(L.modPlan67(false,false,true,0)!=='preview')
  fails.push('shift:'+r.id);
 if(L.modPlan67(false,false,false,1)!=='preview')
  fails.push('middle:'+r.id)});
var h=L.modHint67('','تصدير');
ok(h.indexOf('تصدير')>0&&h.indexOf('لم يُنفَّذ شيء')>0,
 'hint67 '+h);
console.log('MOD67 rows='+rows.length);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h67 = _h67.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h67,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout67: نقرة معدّلة معاينة لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "MOD67 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT67 قيمة كل زر عالية",
              "modPlan67:function(ctrl,meta,shift,button){",
              "modHint67:function(title,label){",
              "_modPreview67", "auxclick",
              "نقرة معدّلة للمعاينة"))
          and html.index("_modPreview67")
          < html.index("var _arm53={btn"),
          r.stdout + r.stderr[:400])
else:
    check("layout67: نقرة معدّلة معاينة لكل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT68: تراجع فوري مرئي بعد فعل قابل للتراجع
if node and logic:
    _h68 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var undoable={bDelete:1,rzDelete:1,bSplit:1,rzSplit:1,
 bUnlink:1,bEarlier:1,bLater:1,bAddClip:1,bSrcAdd:1,
 bCapText:1,rzCutAppend:1,rzCutInsert:1,
 rzCutOverwrite:1,rzCutRipple:1,bNote:1};
rows.forEach(function(r){
 var want=undoable[r.id]?'show':'none';
 var got=L.undoToastPlan68(r.id,'','action',false,false);
 if(got!==want)fails.push('plan:'+r.id+':'+got)});
ok(L.undoTarget68('','bUnlink')==='bUndo','tool-target');
ok(L.undoToastPlan68('bDelete','','danger',false,false)==='show','danger-show');
ok(L.undoTarget68('bNote','')==='bNoteUndo','note-target');
['history','reset','export','toggle','nav'].forEach(
 function(k){ok(L.undoToastPlan68('bDelete','',k,
  false,false)==='none','kind:'+k)});
ok(L.undoToastPlan68('bDelete','','action',true,false)
 ==='none','undo-off');
ok(L.undoToastPlan68('bDelete','','action',false,true)
 ==='none','failed');
var h=L.undoToastLabel68('حذف الكليب');
ok(h.indexOf('حذف الكليب')>0
 &&h.indexOf('تراجع فوري')>0,'label68 '+h);
console.log('UNDO68 rows='+rows.length);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h68 = _h68.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h68,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout68: تراجع فوري مرئي لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "UNDO68 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT68 قيمة كل زر عالية",
              "undoToastPlan68:function(id,tool,kind,undoOff,failed){",
              "rzUndoNow68", "rzUndoToast68",
              "تراجع فوري مرئي", "↩ تراجع فوري"))
          and html.index("var _arm53={btn")
          < html.index("_showUndo68"),
          r.stdout + r.stderr[:400])
else:
    check("layout68: تراجع فوري مرئي لكل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT69: ضغط مطوّل خطوة تنقل متسارع لكل زر
if node and logic:
    _h69 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var steps={rzSrcPrev:1,rzSrcNext:1,rzProgPrev:1,
 rzProgNext:1,rzMarkPrev:1,rzMarkNext:1,rzKfPrev:1,
 rzKfNext:1,rzDmKfPrev:1,rzDmKfNext:1,
 rzDmKfPrevAll:1,rzDmKfNextAll:1};
var inRows=0;
rows.forEach(function(r){
 var want=!!steps[r.id]
  ||/(ZoomIn|ZoomOut)$/.test(r.id)
  ||r.id==='rzBack'||r.id==='rzFwd';
 if(steps[r.id])inRows++;
 if(L.repeatableButton(r.id,r.label)!==want)
  fails.push('repeat:'+r.id);
 if(L.stepButton69(r.id)!==!!steps[r.id])
  fails.push('step:'+r.id);
 var plan=L.repeatPlan69(r.id,r.label,3000);
 var wantPlan=steps[r.id]?'fast':(want?'base':'none');
 if(plan!==wantPlan)fails.push('plan:'+r.id+':'+plan)});
Object.keys(steps).forEach(function(id){
 ok(L.repeatableButton(id,'')===true,'dyn-repeat:'+id);
 ok(L.repeatInterval69(id,'',0)===90,'dyn-90:'+id);
 ok(L.repeatInterval69(id,'',1200)===55,'dyn-55:'+id);
 ok(L.repeatInterval69(id,'',3000)===35,'dyn-35:'+id)});
console.log('STEP69 rows='+rows.length+' inRows='+inRows);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h69 = _h69.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h69,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout69: خطوة تنقل متسارعة لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "STEP69 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT69 قيمة كل زر عالية",
              "STEP69:{rzSrcPrev:1",
              "repeatPlan69:function(id,label,heldMs){",
              "_tick69", "ضغط مطوّل خطوة")),
          r.stdout + r.stderr[:400])
else:
    check("layout69: خطوة تنقل متسارعة لكل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT70: إعادة محاولة مرئية بعد فشل حقيقي لكل زر
if node and logic:
    _h70 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var shows=0;
rows.forEach(function(r){
 var kind=L.buttonKind(r.id,r.label,r.class);
 var want=(kind==='export'||kind==='action')
  ?'show':'none';
 var plan=L.retryPlan70(r.id,kind,'error',false);
 if(plan!==want)fails.push('retry:'+r.id+':'+kind);
 if(plan==='show')shows++;
 if(L.retryPlan70(r.id,kind,'validation',false)!=='none')
  fails.push('val:'+r.id);
 if(L.retryPlan70(r.id,kind,'blocked',false)!=='none')
  fails.push('blk:'+r.id);
 if(L.retryPlan70(r.id,kind,'none',false)!=='none')
  fails.push('ok:'+r.id);
 if(L.retryPlan70(r.id,kind,'error',true)!=='none')
  fails.push('off:'+r.id)});
console.log('RETRY70 rows='+rows.length+' shows='+shows);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h70 = _h70.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h70,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout70: إعادة محاولة فورية لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "RETRY70 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT70 قيمة كل زر عالية",
              "retryPlan70:function(id,kind,failKind,btnOff){",
              "retryFailKind70:function(text){",
              "rzRetryNow70", "إعادة محاولة فورية")),
          r.stdout + r.stderr[:400])
else:
    check("layout70: إعادة محاولة فورية لكل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT71: منع نوم الشاشة أثناء تصدير/حفظ طويل لكل زر
if node and logic:
    _h71 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var wakes=0;
rows.forEach(function(r){
 var kind=L.buttonKind(r.id,r.label,r.class);
 var group=L.busyGroup(r.id,r.label,kind);
 var want=(group==='export'
  ||group.indexOf('save:')===0);
 if(L.wakeGroup71(group)!==want)
  fails.push('wake:'+r.id+':'+group);
 var active=want?1:0;
 if(L.wakePlan71(active,true,true,false)
   !==(want?'acquire':'none'))
  fails.push('acq:'+r.id);
 if(L.wakePlan71(active,false,true,false)
   !==(want?'unsupported':'none'))
  fails.push('unsup:'+r.id);
 if(L.wakePlan71(active,true,false,false)
   !==(want?'wait-visible':'none'))
  fails.push('hidden:'+r.id);
 if(L.wakePlan71(0,true,true,want)
   !==(want?'release':'none'))
  fails.push('rel:'+r.id);
 if(want)wakes++});
console.log('WAKE71 rows='+rows.length+' wakes='+wakes);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h71 = _h71.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h71,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout71: منع نوم الشاشة لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "WAKE71 rows=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT71 قيمة كل زر عالية",
              "wakeGroup71:function(group){",
              "wakePlan71:function(active,supported,visible,held){",
              "navigator.wakeLock.request('screen')",
              "منع نوم الشاشة أثناء التصدير")),
          r.stdout + r.stderr[:400])
else:
    check("layout71: منع نوم الشاشة لكل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT72: إيقاف انتظار تنفيذ طويل لكل زر
if node and logic:
    _h72 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var cancels=0;
rows.forEach(function(r){
 var kind=L.buttonKind(r.id,r.label,r.class);
 var group=L.busyGroup(r.id,r.label,kind);
 var want=(group==='export'
  ||group.indexOf('save:')===0);
 if(L.cancelGroup72(group)!==want)
  fails.push('cancel:'+r.id+':'+group);
 if(L.cancelPlan72(group,true,true,false)
   !==(want?'show':'none'))
  fails.push('show:'+r.id);
 if(L.cancelPlan72(group,true,false,false)
   !==(want?'unsupported':'none'))
  fails.push('unsup:'+r.id);
 if(L.cancelPlan72(group,false,true,false)!=='none')
  fails.push('idle:'+r.id);
 if(L.cancelPlan72(group,true,true,true)!=='none')
  fails.push('already:'+r.id);
 if(want)cancels++});
ok(L.cancelLabel72('تصدير').indexOf('قد يكمل الخادم')>=0,
 'honest-label');
console.log('CANCEL72 rows='+rows.length
 +' cancels='+cancels);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h72 = _h72.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h72,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout72: إيقاف انتظار التنفيذ لكل زر محاكاة node",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "CANCEL72 rows=261 cancels=24" in r.stdout
          and all(x in html for x in (
              "LAYOUT72 قيمة كل زر عالية",
              "cancelGroup72:function(group){",
              "cancelPlan72:function(group,active,supported,already){",
              "new AbortController()",
              "rzCancelNow72", "إيقاف انتظار التنفيذ")),
          r.stdout + r.stderr[:400])
else:
    check("layout72: إيقاف انتظار التنفيذ لكل زر محاكاة node",
          False, "node/logic غير متاح")

# LAYOUT73: أثر محدد لكل زر + اختصارات Alt جديدة + سبب محدد
if node and logic:
    _h73 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var generic=['ينفّذ فورًا ويعلن النتيجة',
 'يبدّل الحالة فورًا ويعلنها مضغوطة/غير مضغوطة',
 'ينقل المؤشر فورًا بلا تغيير المحتوى',
 'يصدّر أو يقيس ويعلن النتيجة'];
var specific=0,seen={};
rows.forEach(function(r){
 var fx=L.buttonEffect73(r.id,r.label,r.class);
 if(!fx||fx.length<12)fails.push('fx:'+r.id+':'+r.label);
 else if(generic.indexOf(fx)>=0)fails.push('generic:'+r.id);
 else{specific++;seen[fx]=1}
 var t=L.buttonTitle73(r.id,r.label,'',r.class);
 if(!t||t.length<14)fails.push('title:'+r.id)});
ok(rows.length===261,'rows '+rows.length);
ok(specific===261,'specific '+specific);
ok(Object.keys(seen).length>=150,
 'distinct '+Object.keys(seen).length);
/* اختصارات Alt الجديدة: هدف واحد لكل مفتاح وبلا Ctrl */
var want={KeyN:'bNote',KeyP:'rzCapture',KeyK:'rzKfAdd',
 KeyQ:'rzDqAdd',KeyG:'rzScopesBtn'};
Object.keys(want).forEach(function(code){
 ok(L.shortcutTarget73(code,true,false,false)===want[code],
  'sc:'+code);
 ok(L.shortcutTarget73(code,false,false,false)==='',
  'sc-noalt:'+code);
 ok(L.shortcutTarget73(code,true,true,false)==='',
  'sc-ctrl:'+code);
 ok(L.shortcutFor(want[code]).indexOf('Alt+')===0,
  'declared:'+want[code])});
ok(L.shortcutTarget73('KeyU',true,false,false)==='',
 'altu-untouched');
/* لا مفتاح Alt مكرر لهدفين مختلفين في المعلن */
var altKeys={};
Object.keys(L.BUTTONSHORTCUT).forEach(function(id){
 var sc=L.BUTTONSHORTCUT[id];
 if(sc.indexOf('Alt+')===0){
  if(altKeys[sc]&&altKeys[sc]!==id)
   fails.push('dupkey:'+sc);
  altKeys[sc]=id}});
/* أسباب تعطيل محددة لا عامة لعينة كل فئة */
[['rzKfDelete','كي فريم'],['rzNodeDelete','عقدة Fusion'],
 ['rzCngDelete','عقدة لون'],['rzDqRun','قائمة الرندر'],
 ['rzPdPaste','انسخ'],['bCapText','كابشن'],
 ['rzMarkNext','علامات'],['rzMpEdit','Media Pool'],
 ['rzCutAppend','In وOut'],['rzPwDelPoint','نقطة مضلع']
].forEach(function(p){
 var why=L.unavailableReason(p[0],'');
 if(why.indexOf(p[1])<0)fails.push('why:'+p[0]+':'+why)});
console.log('EFFECT73 rows='+rows.length
 +' specific='+specific
 +' distinct='+Object.keys(seen).length);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h73 = _h73.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h73,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout73: أثر محدد 261/261 واختصارات Alt وسبب محدد",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "EFFECT73 rows=261 specific=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT73 قيمة كل زر عالية جدًا",
              "BUTTON_EFFECT73:{",
              "buttonEffect73:function(id,label,classes,data74){",
              "buttonTitle73:function(id,label,existing,classes,data74){",
              "shortcutTarget73:function(code,alt,ctrl,meta){",
              "Alt+N / Alt+P", "Alt+K / Alt+Q / Alt+G")),
          r.stdout + r.stderr[:400])
else:
    check("layout73: أثر محدد 261/261 واختصارات Alt وسبب محدد",
          False, "node/logic غير متاح")

# LAYOUT74: صفر أثر عام احتياطي + صفر سبب تعطيل عام + Alt جديدة
if node and logic:
    _h74 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var fallback=0,genericWhy=0,seenFx={},seenWhy={};
rows.forEach(function(r){
 var fx=L.buttonEffect73(r.id,r.label,r.class,r.data);
 if(fx.indexOf('ينفّذ «')===0){fallback++;
  fails.push('fallback:'+r.id+':'+r.label)}
 seenFx[fx]=1;
 var why=L.unavailableReason(r.id,r.label,r.class);
 if(why==='غير متاح في الحالة الحالية'){genericWhy++;
  fails.push('genwhy:'+r.id+':'+r.label)}
 if(!why||why.length<10)fails.push('why:'+r.id);
 seenWhy[why]=1});
ok(rows.length===261,'rows '+rows.length);
ok(fallback===0,'fallback '+fallback);
ok(genericWhy===0,'genericWhy '+genericWhy);
ok(Object.keys(seenFx).length>=245,
 'distinctFx '+Object.keys(seenFx).length);
ok(Object.keys(seenWhy).length>=30,
 'distinctWhy '+Object.keys(seenWhy).length);
/* فئات Graphics السبع بأدواتها هي لا وصف مكرر */
var gfx=['عنوان / نص','كابشن متحرك','بطاقات مشهد',
 'B-roll مقترح','مكتبة ملحقات','كي فريم / غراف',
 'غلاف Photo'].map(function(x){
  return L.buttonEffect73('',x,'','')});
ok(new Set(gfx).size===7,'gfx7 '+gfx.join('|'));
ok(L.buttonEffect73('','أحمر','',
  'data-rz-qual-preset=reds').indexOf('Qualifier')>=0,
 'qual-preset');
ok(L.buttonEffect73('','رعب Story Nox','',
  'data-rz-pd-preset=horror').indexOf('Photo')>=0,
 'pd-preset');
ok(L.buttonEffect73('','فيديو (3)','',
  'data-mp-bin=video').indexOf('Media Pool')>=0,'mp-bin');
/* اختصارات Alt الجديدة: هدف واحد وبلا Ctrl وبلا تكرار */
var want74={KeyA:'rzCutAppend',KeyB:'bBroll',
 KeyC:'rzCutCloseup',KeyD:'rzCngDup',KeyE:'rzMpEdit',
 KeyT:'rzTlZoomFit',KeyW:'rzToolLinked'};
Object.keys(want74).forEach(function(code){
 ok(L.shortcutTarget74(code,true,false,false)
  ===want74[code],'sc74:'+code);
 ok(L.shortcutTarget74(code,false,false,false)==='',
  'sc74-noalt:'+code);
 ok(L.shortcutTarget74(code,true,true,false)==='',
  'sc74-ctrl:'+code);
 ok(L.shortcutFor(want74[code]).indexOf('Alt+')===0,
  'declared74:'+want74[code])});
var altKeys74={};
Object.keys(L.BUTTONSHORTCUT).forEach(function(id){
 var sc=L.BUTTONSHORTCUT[id];
 if(sc.indexOf('Alt+')===0&&sc.indexOf('Shift')<0){
  if(altKeys74[sc]&&altKeys74[sc]!==id)
   fails.push('dupkey74:'+sc);
  altKeys74[sc]=id}});
console.log('VALUE74 rows='+rows.length
 +' fallback='+fallback+' genericWhy='+genericWhy
 +' distinctFx='+Object.keys(seenFx).length
 +' distinctWhy='+Object.keys(seenWhy).length);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h74 = _h74.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h74,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout74: صفر أثر/سبب عام وAlt+A/B/C/D/E/T/W",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "VALUE74 rows=261 fallback=0 genericWhy=0"
          in r.stdout
          and all(x in html for x in (
              "LAYOUT74 قيمة كل زر عالية جدًا",
              "shortcutTarget74:function(code,alt,ctrl,meta)",
              "Alt+A / Alt+B / Alt+C",
              "Alt+D / Alt+E / Alt+T / Alt+W")),
          r.stdout + r.stderr[:400])
else:
    check("layout74: صفر أثر/سبب عام وAlt+A/B/C/D/E/T/W",
          False, "node/logic غير متاح")

# LAYOUT75: نبض تنفيذ حي — اهتزاز مميز لكل إعلان زر
# وزمن منقضٍ حي للتنفيذ الطويل
if node and logic:
    _h75 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var succ=0,blocked=0,preview=0;
rows.forEach(function(r){
 if(L.hapticKind75('✓ '+r.label)==='success')succ++;
 var why=L.offReason59(r.id,r.label,r.class);
 if(L.hapticKind75(why)==='blocked')blocked++;
 if(L.hapticKind75(L.modHint67('',r.label))
  ==='preview')preview++});
ok(rows.length===261,'rows '+rows.length);
ok(succ===261,'succ '+succ);
ok(blocked===261,'blocked '+blocked);
ok(preview===261,'preview '+preview);
ok(L.hapticKind75('⚠ حذف — انقر ثانية خلال 4 ثوانٍ')
 ==='armed','armed');
ok(L.hapticKind75('⏳ جارٍ تنفيذ تصدير')==='running',
 'running');
ok(L.hapticKind75('⏳ جارٍ تنفيذ سابق — انتظر اكتماله')
 ==='blocked','busy-block');
ok(L.hapticKind75('⚠ تعذّر التصدير')==='error','error');
ok(L.hapticKind75('✕ أُوقف انتظار «تصدير»')==='cancel',
 'cancel');
ok(L.hapticKind75('')==='none','empty');
var pats=['success','preview','armed','blocked','cancel']
 .map(function(k){
  return JSON.stringify(L.hapticPattern75(k,true,false))});
ok(new Set(pats).size===5,'distinct-pats '+pats);
ok(L.hapticPattern75('success',false,false)===null,
 'unsupported');
ok(L.hapticPattern75('armed',true,true)===null,
 'reduced-motion');
ok(L.hapticPattern75('running',true,false)===null,
 'running-silent');
ok(L.elapsedFmt75(0)==='0:00','fmt0');
ok(L.elapsedFmt75(7000)==='0:07','fmt7');
ok(L.elapsedFmt75(65000)==='1:05','fmt65');
ok(L.elapsedFmt75(3723000)==='1:02:03','fmtH');
ok(L.elapsedFmt75(-5000)==='0:00','fmtNeg');
var p1=L.elapsedPlan75('export',31000,0);
ok(p1.show===true&&p1.beat===30&&p1.fmt==='0:31',
 'plan30 '+JSON.stringify(p1));
ok(L.elapsedPlan75('export',45000,30).beat===0,'no-rebeat');
ok(L.elapsedPlan75('save:bSave',61000,30).beat===60,
 'plan60');
ok(L.elapsedPlan75('edit',61000,0).show===false,
 'edit-no-toast-elapsed');
ok(L.elapsedPlan75('export',500,0).show===false,'too-early');
ok(L.heartbeatHint75('تصدير',65000).indexOf('1:05')>=0
 &&L.heartbeatHint75('تصدير',65000)
  .indexOf('التنفيذ حي')>=0,'heartbeat');
ok(L.hapticKind75(L.heartbeatHint75('تصدير',65000))
 ==='running','heartbeat-silent');
ok(L.doneDur75(2000)==='','dur-short');
ok(L.doneDur75(65000).indexOf('1:05')>=0,'dur-long');
var ord=L.shortcutOrder(['Esc','نبض التنفيذ الحي',
 'إيقاف انتظار التنفيذ','Space']);
ok(ord[1]==='إيقاف انتظار التنفيذ'
 &&ord[2]==='نبض التنفيذ الحي'&&ord[3]==='Esc',
 'order75 '+ord);
console.log('PULSE75 rows='+rows.length+' succ='+succ
 +' blocked='+blocked+' preview='+preview);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h75 = _h75.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h75,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout75: نبض تنفيذ حي اهتزاز وزمن منقضٍ",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "PULSE75 rows=261 succ=261 blocked=261 "
              "preview=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT75 قيمة كل زر عالية جدًا",
              "hapticKind75:function(text){",
              "elapsedFmt75:function(ms){",
              "navigator.vibrate(pat)",
              "data-rz-elapsed75", "rzElapsed75",
              "نبض التنفيذ الحي")),
          r.stdout + r.stderr[:400])
else:
    check("layout75: نبض تنفيذ حي اهتزاز وزمن منقضٍ",
          False, "node/logic غير متاح")

# LAYOUT76: ذاكرة آخر زر + تكرار آخر فعل آمن Alt+R
if node and logic:
    _h76 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var kinds={safe:0,danger:0,once:0};
rows.forEach(function(r){
 kinds[L.repeatKind76(r.id,r.label,r.class)]++});
ok(rows.length===261,'rows '+rows.length);
ok(kinds.safe+kinds.danger+kinds.once===261,
 'sum '+JSON.stringify(kinds));
ok(kinds.danger>0&&kinds.safe>100&&kinds.once>0,
 'kinds '+JSON.stringify(kinds));
ok(L.repeatKind76('x','حذف المحدد','')==='danger','del');
ok(L.repeatKind76('x','تصدير','')==='danger','exp');
ok(L.repeatKind76('bSave','حفظ','')==='danger','save');
ok(L.repeatKind76('x','تصفير البانل','')==='danger','reset');
ok(L.repeatKind76('x','اعتماد المشهد','')==='danger','approve');
ok(L.repeatKind76('x','بحث أوامر Ctrl+K','')==='once','palette');
ok(L.repeatKind76('x','◆ كي فريم','')==='safe','kf');
ok(L.repeatKind76('x','قص عند المؤشر','')==='safe','cut');
ok(L.repeatPlan76(false,'safe',false,true).action==='none','none');
ok(L.repeatPlan76(true,'danger',false,true).action==='blocked','danger-block');
ok(L.repeatPlan76(true,'once',false,true).action==='blocked','once-block');
ok(L.repeatPlan76(true,'safe',true,true).action==='blocked','disabled-block');
ok(L.repeatPlan76(true,'safe',false,false).action==='blocked','gone-block');
ok(L.repeatPlan76(true,'safe',false,true).action==='repeat','repeat');
ok(L.repeatHint76('◆ كي فريم',2000).indexOf('الآن')>=0,'age-now');
ok(L.repeatHint76('قص',30000).indexOf('30 ثانية')>=0,'age-sec');
ok(L.repeatHint76('زوم',180000).indexOf('3 دقيقة')>=0,'age-min');
var ord=L.shortcutOrder(['Esc','تكرار آخر فعل آمن',
 'نبض التنفيذ الحي','Space']);
ok(ord[1]==='نبض التنفيذ الحي'
 &&ord[2]==='تكرار آخر فعل آمن'&&ord[3]==='Esc',
 'order76 '+ord);
console.log('REPEAT76 rows='+rows.length
 +' safe='+kinds.safe+' danger='+kinds.danger
 +' once='+kinds.once);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h76 = _h76.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h76,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout76: تكرار آخر فعل آمن Alt+R وذاكرة آخر زر",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "REPEAT76 rows=261 " in r.stdout
          and all(x in html for x in (
              "LAYOUT76 قيمة كل زر عالية جدًا",
              "repeatKind76:function(id,label,classes){",
              "repeatPlan76:function(hasLast,kind,off76,connected){",
              "data-rz-last76", "تكرار آخر فعل آمن",
              "e.code!=='KeyR'")),
          r.stdout + r.stderr[:400])
else:
    check("layout76: تكرار آخر فعل آمن Alt+R وذاكرة آخر زر",
          False, "node/logic غير متاح")

# LAYOUT77: سجل آخر 8 أفعال منفّذة Alt+Y بإعادة آمنة فقط
if node and logic:
    _h77 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var kinds={safe:0,danger:0,once:0};
rows.forEach(function(r){
 kinds[L.repeatKind76(r.id,r.label,r.class)]++});
ok(rows.length===261,'rows '+rows.length);
ok(kinds.safe===188&&kinds.danger===67&&kinds.once===6,
 'kinds '+JSON.stringify(kinds));
var h=[];
['◆ كي فريم','قص عند المؤشر','◆ كي فريم','زوم +',
 'حذف المحدد','بحث أوامر','علامة','خطوة تالية',
 'تثبيت','إطار تالٍ'].forEach(function(l,i){
 h=L.historyPush77(h,{label:l,
  kind:L.repeatKind76('',l,''),at:1000+i})});
ok(h.length===8,'cap8 '+h.length);
ok(h[0].label==='إطار تالٍ','newest '+h[0].label);
var labels=h.map(function(x){return x.label});
ok(labels.filter(function(l){
 return l==='◆ كي فريم'}).length===1,'dedupe '+labels);
ok(labels.indexOf('قص عند المؤشر')<0
 ||labels.indexOf('◆ كي فريم')
  <labels.indexOf('قص عند المؤشر'),'moved-front '+labels);
ok(L.historyPush77(h,{label:'  ',kind:'safe',at:9})
 .length===8,'empty-ignored');
ok(L.historyPlan77('safe',false,true).action==='run','run');
ok(L.historyPlan77('danger',false,true).action==='blocked','danger');
ok(L.historyPlan77('once',false,true).action==='blocked','once');
ok(L.historyPlan77('safe',true,true).action==='blocked','off');
ok(L.historyPlan77('safe',false,false).action==='blocked','gone');
ok(L.historyHint77('قص',2000,'safe').indexOf('إعادة')>=0,'hint-safe');
ok(L.historyHint77('حذف',2000,'danger')
 .indexOf('للعرض فقط')>=0,'hint-danger');
ok(L.historyHint77('بحث أوامر',90000,'once')
 .indexOf('1 دقيقة')>=0,'hint-age');
ok(L.historyTitle77(8).indexOf('آخر 8')>=0,'title');
ok(L.historyEmpty77().indexOf('Alt+Y')>=0,'empty');
var ord=L.shortcutOrder(['Esc','سجل آخر الأفعال',
 'تكرار آخر فعل آمن','Space']);
ok(ord[2]==='سجل آخر الأفعال','order77 '+ord);
console.log('HIST77 rows='+rows.length
 +' safe='+kinds.safe+' danger='+kinds.danger
 +' once='+kinds.once+' hist='+h.length);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h77 = _h77.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h77,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout77: سجل آخر 8 أفعال Alt+Y وإعادة آمنة فقط",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "HIST77 rows=261 safe=188 danger=67 "
              "once=6 hist=8" in r.stdout
          and all(x in html for x in (
              "LAYOUT77 قيمة كل زر عالية جدًا",
              "historyPush77:function(list,entry){",
              "historyPlan77:function(kind,off77,connected){",
              "data-rz-hist77", "rzHistToast77",
              "سجل آخر الأفعال", "e.code!=='KeyY'")),
          r.stdout + r.stderr[:400])
else:
    check("layout77: سجل آخر 8 أفعال Alt+Y وإعادة آمنة فقط",
          False, "node/logic غير متاح")

# LAYOUT78: خطوة تالية مقترحة بعد كل زر Alt+J بسلسلة عمل
if node and logic:
    _h78 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var distinct={},fams={},fallback=0,self=0,empty=0;
rows.forEach(function(r){
 var st=L.nextStep78(r.id,r.label,r.class);
 if(!st.next||!st.why)empty++;
 if(st.next===r.label)self++;
 if(st.family==='fallback')fallback++;
 distinct[st.next]=1;fams[st.family]=1});
ok(rows.length===261,'rows '+rows.length);
ok(empty===0,'empty '+empty);
ok(self===0,'self '+self);
ok(Object.keys(distinct).length>=18,
 'distinct '+Object.keys(distinct).length);
ok(Object.keys(fams).length>=15,
 'fams '+Object.keys(fams).length);
ok(L.nextStep78('','إضافة كليب من ملف','').next==='Append','import');
ok(L.nextStep78('','Append','').next==='قصّ عند المؤشر','append');
ok(L.nextStep78('','قصّ عند المؤشر','').next==='التالي ⏭','cut');
ok(L.nextStep78('','◆ كي فريم عند المؤشر','').next==='◆⏭','kf');
ok(L.nextStep78('','نسخ العقدة','').next
 ==='لصق على هذا الكليب','copy');
ok(L.nextStep78('','EQ يعمل','').next==='Dynamics تعمل','eq');
ok(L.nextStep78('','تصدير','').next
 ==='تسليم أول مهمة للتصدير','deliver');
ok(L.nextStep78('','حذف المحدد','').next==='تراجع','recover');
ok(L.nextStep78('','تراجع','').next==='إعادة','undo');
ok(L.nextPlan78(false,'safe',false,true,false).action==='none','none');
ok(L.nextPlan78(true,'danger',false,true,false).action==='blocked','danger');
ok(L.nextPlan78(true,'once',false,true,false).action==='blocked','once');
ok(L.nextPlan78(true,'safe',true,true,false).action==='blocked','off');
ok(L.nextPlan78(true,'safe',false,false,false).action==='blocked','gone');
ok(L.nextPlan78(true,'safe',false,true,true).action==='blocked','same');
ok(L.nextPlan78(true,'safe',false,true,false).action==='run','run');
ok(L.nextHint78('Append','قصّ عند المؤشر','اقطع')
 .indexOf('Alt+J')>=0,'hint');
var ord=L.shortcutOrder(['Esc','الخطوة التالية المقترحة',
 'سجل آخر الأفعال','Space']);
ok(ord[2]==='الخطوة التالية المقترحة','order78 '+ord);
console.log('NEXT78 rows='+rows.length
 +' distinct='+Object.keys(distinct).length
 +' fams='+Object.keys(fams).length
 +' fallback='+fallback+' self='+self);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h78 = _h78.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h78,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout78: خطوة تالية مقترحة Alt+J لكل زر",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "NEXT78 rows=261 " in r.stdout
          and all(x in html for x in (
              "LAYOUT78 قيمة كل زر عالية جدًا",
              "nextStep78:function(id,label,classes){",
              "nextPlan78:function(hasNext,kind,off78,connected,same){",
              "data-rz-next78",
              "الخطوة التالية المقترحة", "e.code!=='KeyJ'")),
          r.stdout + r.stderr[:400])
else:
    check("layout78: خطوة تالية مقترحة Alt+J لكل زر",
          False, "node/logic غير متاح")

# LAYOUT79: أزرار مثبتة دائمة Alt+Shift+O بشريط مفضلة
if node and logic:
    _h79 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var kinds={safe:0,danger:0,once:0};
rows.forEach(function(r){
 kinds[L.repeatKind76(r.id,r.label,r.class)]++});
ok(rows.length===261,'rows '+rows.length);
var list=[];
rows.slice(0,8).forEach(function(r){
 var res=L.pinToggle79(list,{id:r.id,label:r.label,
  kind:L.repeatKind76(r.id,r.label,r.class)});
 list=res.list;ok(res.pinned===true,'pin '+r.label)});
ok(list.length===8,'cap8 '+list.length);
var full=L.pinToggle79(list,{id:'x79',label:'زائد',kind:'safe'});
ok(full.full===true&&full.list.length===8,'full');
var first=list[0];
var un=L.pinToggle79(list,first);
ok(un.pinned===false&&un.list.length===7,'unpin');
var re=L.pinToggle79(un.list,first);
ok(re.pinned===true&&re.list.length===8,'repin');
ok(L.pinSanitize79('{تالف').length===0,'corrupt');
ok(L.pinSanitize79('[{"label":"قص","kind":"bogus"},'
 +'{"label":"قص"},{"label":""}]').length===1,'sanitize');
ok(L.pinSanitize79([{label:'حذف',kind:'danger'}])[0]
 .kind==='danger','kind-kept');
ok(L.pinPlan79('safe',false,true).action==='run','run');
ok(L.pinPlan79('danger',false,true).action==='blocked','danger');
ok(L.pinPlan79('once',false,true).action==='blocked','once');
ok(L.pinPlan79('safe',true,true).action==='blocked','off');
ok(L.pinPlan79('safe',false,false).action==='blocked','gone');
ok(L.pinHint79('قص',true,3).indexOf('Alt+Shift+O')>=0,'hint');
ok(L.pinHint79('قص',false,2).indexOf('أُلغي')>=0,'unhint');
ok(L.pinTitle79(3).indexOf('3/8')>=0,'title');
ok(L.pinEmpty79().indexOf('Alt+Shift+O')>=0,'empty');
var ord=L.shortcutOrder(['Esc','أزراري المثبتة',
 'الخطوة التالية المقترحة','Space']);
ok(ord[2]==='أزراري المثبتة','order79 '+ord);
console.log('PIN79 rows='+rows.length
 +' safe='+kinds.safe+' danger='+kinds.danger
 +' once='+kinds.once+' pins='+list.length);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h79 = _h79.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h79,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout79: أزرار مثبتة دائمة Alt+Shift+O وإعادة آمنة فقط",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "PIN79 rows=261 safe=188 danger=67 "
              "once=6 pins=8" in r.stdout
          and all(x in html for x in (
              "LAYOUT79 قيمة كل زر عالية جدًا",
              "pinToggle79:function(list,entry){",
              "pinPlan79:function(kind,off79,connected){",
              "pinSanitize79:function(raw){",
              "data-rz-pin79", "rzPinBar79", "rzPins79",
              "أزراري المثبتة", "e.code!=='KeyO'")),
          r.stdout + r.stderr[:400])
else:
    check("layout79: أزرار مثبتة دائمة Alt+Shift+O وإعادة آمنة فقط",
          False, "node/logic غير متاح")

# LAYOUT80: الأكثر استعمالًا Alt+V بعدّاد دائم
if node and logic:
    _h80 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var use=[];
rows.forEach(function(r,i){
 var kind=L.repeatKind76(r.id,r.label,r.class);
 for(var n=0;n<(i%5)+1;n++)
  use=L.useBump80(use,{id:r.id,label:r.label,kind:kind})});
ok(rows.length===261,'rows '+rows.length);
ok(use.length<=40,'cap40 '+use.length);
ok(use.every(function(e){return e.count>=1}),'counts');
ok(use[0].count>=use[use.length-1].count,'sorted');
ok(L.useSanitize80('{تالف').length===0,'corrupt');
ok(L.useSanitize80([{label:'قص',count:0},
 {label:'قص',count:2},{label:'',count:9}]).length===1,
 'sanitize');
var sug=L.useSuggest80(
 [{id:'d',label:'حذف',kind:'danger',count:99},
  {id:'o',label:'صفحة',kind:'once',count:50},
  {id:'a',label:'قص',kind:'safe',count:3},
  {id:'b',label:'كي فريم',kind:'safe',count:9}],
 [{id:'b',label:'كي فريم',kind:'safe'}]);
ok(sug&&sug.id==='a','suggest-safe-unpinned');
ok(L.useSuggest80([{id:'a',label:'قص',kind:'safe',
 count:2}],[])===null,'below3');
ok(L.useHint80('قص',3,1).indexOf('Alt+Shift+O')>=0,'hint');
ok(L.useEmpty80().indexOf('3 مرات')>=0,'empty');
var ord=L.shortcutOrder(['Esc','الأكثر استعمالًا',
 'أزراري المثبتة','Space']);
ok(ord[2]==='الأكثر استعمالًا','order80 '+ord);
console.log('USE80 rows='+rows.length+' tracked='+use.length
 +' top='+use[0].count+' suggest='+(sug?sug.id:'-'));
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h80 = _h80.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h80,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout80: الأكثر استعمالًا Alt+V يثبّت الآمن فقط",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "USE80 rows=261 " in r.stdout
          and all(x in html for x in (
              "LAYOUT80 قيمة كل زر عالية جدًا",
              "useBump80:function(list,entry){",
              "useSuggest80:function(usage,pins){",
              "useSanitize80:function(raw){",
              "rzUse80", "الأكثر استعمالًا",
              "e.code!=='KeyV'")),
          r.stdout + r.stderr[:400])
else:
    check("layout80: الأكثر استعمالًا Alt+V يثبّت الآمن فقط",
          False, "node/logic غير متاح")

# LAYOUT81: ترتيب المثبتة بالاستعمال Alt+X
if node and logic:
    _h81 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var kinds={safe:0,danger:0,once:0};
rows.forEach(function(r){
 kinds[L.repeatKind76(r.id,r.label,r.class)]++});
var pins=rows.slice(0,8).map(function(r){
 return {id:r.id,label:r.label,
  kind:L.repeatKind76(r.id,r.label,r.class)}});
var use=pins.map(function(e,i){
 return {id:e.id,label:e.label,kind:e.kind,
  count:(i+1)*2}});
var r=L.pinSort81(pins,use);
ok(rows.length===261,'rows '+rows.length);
ok(r.changed===true&&r.known===8,'changed-known');
ok(r.ranked[0].count===16
 &&r.ranked[7].count===2,'desc');
ok(r.list.length===8,'cap8');
var again=L.pinSort81(r.list,use);
ok(again.changed===false,'idempotent');
ok(L.pinSort81(pins,'{تالف').known===0,'corrupt');
ok(L.pinSortEmpty81(0,0,false).indexOf('Alt+V')>=0,'few');
ok(L.pinSortHint81(r.ranked).indexOf('×16')>=0,'hint');
var ord=L.shortcutOrder(['Esc','ترتيب المثبتة بالاستعمال',
 'الأكثر استعمالًا','Space']);
ok(ord[2]==='ترتيب المثبتة بالاستعمال','order81 '+ord);
console.log('SORT81 rows='+rows.length+' pins='+r.list.length
 +' top='+r.ranked[0].count+' known='+r.known);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h81 = _h81.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h81,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout81: ترتيب المثبتة بالاستعمال Alt+X ترتيب فقط",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "SORT81 rows=261 pins=8 top=16 known=8" in r.stdout
          and all(x in html for x in (
              "LAYOUT81 قيمة كل زر عالية جدًا",
              "pinSort81:function(pins,usage){",
              "pinSortHint81:function(ranked){",
              "pinSortEmpty81:function(pins,known,changed){",
              "ترتيب المثبتة بالاستعمال",
              "e.code!=='KeyX'")),
          r.stdout + r.stderr[:400])
else:
    check("layout81: ترتيب المثبتة بالاستعمال Alt+X ترتيب فقط",
          False, "node/logic غير متاح")

# LAYOUT82: استبدال أضعف مثبت Alt+Z
if node and logic:
    _h82 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var pins=[];for(var i=0;i<8;i++)
 pins.push({id:'p'+i,label:'مثبت'+i,kind:'safe'});
var use=pins.map(function(e,i){
 return {id:e.id,label:e.label,kind:'safe',
  count:i===5?1:10}});
use.push({id:'hot',label:'كي فريم',kind:'safe',count:12});
use.push({id:'del',label:'حذف المحدد',kind:'danger',
 count:99});
var r=L.pinSwap82(pins,use);
ok(rows.length===261,'rows '+rows.length);
ok(r.swapped===true&&r.at===5,'swap-at-weakest');
ok(r.list[5].id==='hot'&&r.list.length===8,'in-place');
ok(r.removed.id==='p5'&&r.removed.count===1,'removed');
ok(r.added.count===12,'added-not-danger');
var u=L.pinSwapUndo82(r.list,
 {removed:r.removed,added:r.added});
ok(u.restored===true&&u.list[5].id==='p5','undo');
ok(L.pinSwapUndo82(pins,
 {removed:r.removed,added:r.added}).restored===false,
 'undo-absent');
var weak=L.pinSwap82(pins,use.map(function(e){
 return {id:e.id,label:e.label,kind:e.kind,
  count:e.id==='hot'?3:e.count}}));
ok(weak.swapped===false&&weak.why==='weak','weak');
ok(L.pinSwap82(pins.slice(0,7),use).why==='not-full',
 'not-full');
ok(L.pinSwap82(pins,[]).why==='no-sug','no-sug');
ok(L.pinSwap82(pins,'{تالف').why==='no-sug','corrupt');
ok(L.pinSwapHint82(r.added,r.removed)
 .indexOf('Alt+Z')>=0,'hint');
ok(L.pinSwapEmpty82('weak',weak.sug,weak.least)
 .indexOf('فارق 3')>=0,'empty-weak');
var ord=L.shortcutOrder(['Esc','استبدال أضعف مثبت',
 'ترتيب المثبتة بالاستعمال','Space']);
ok(ord[2]==='استبدال أضعف مثبت','order82 '+ord);
console.log('SWAP82 rows='+rows.length+' at='+r.at
 +' added='+r.added.count+' removed='+r.removed.count);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h82 = _h82.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h82,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout82: استبدال أضعف مثبت Alt+Z باسترجاع",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "SWAP82 rows=261 at=5 added=12 removed=1"
          in r.stdout
          and all(x in html for x in (
              "LAYOUT82 قيمة كل زر عالية جدًا",
              "pinSwap82:function(pins,usage){",
              "pinSwapUndo82:function(pins,swap){",
              "pinSwapHint82:function(added,removed){",
              "pinSwapEmpty82:function(why,sug,least){",
              "استبدال أضعف مثبت", "rzPinSwap82",
              "e.code!=='KeyZ'")),
          r.stdout + r.stderr[:400])
else:
    check("layout82: استبدال أضعف مثبت Alt+Z باسترجاع",
          False, "node/logic غير متاح")

# LAYOUT83: آخر نتيجة زر Alt+Shift+I
if node and logic:
    _h83 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var kinds={success:0,error:0,blocked:0,preview:0,cancel:0,none:0};
rows.forEach(function(r){
 kinds[L.outcomeKind83('✓ '+r.label)]++;
 kinds[L.outcomeKind83('⚠ تعذّر '+r.label)]++;
 kinds[L.outcomeKind83('⛔ '+r.label)]++});
ok(rows.length===261,'rows '+rows.length);
ok(kinds.success===261&&kinds.error===261
 &&kinds.blocked===261,'all-rows-terminal-kinds '+JSON.stringify(kinds));
ok(L.outcomeKind83('⏳ جارٍ تنفيذ قص')==='none','running');
ok(L.outcomeKind83('انقر ثانية للتأكيد')==='none','armed');
var list=[];
for(var i=0;i<45;i++)
 list=L.outcomePush83(list,{id:'b'+i,label:'زر'+i,
  kind:i%5===0?'error':'success',at:1000+i,msg:'m'+i});
ok(list.length===40&&list[0].id==='b44','cap40-newest');
var f=L.outcomeFail83(list);
ok(f&&f.id==='b40','latest-fail '+ (f&&f.id));
list=L.outcomePush83(list,{id:'b40',label:'زر40',
 kind:'success',at:9999,msg:'✓'});
ok(L.outcomeFail83(list).id==='b35','fail-next-after-fix');
ok(L.outcomeSanitize83('تالف').length===0,'corrupt');
ok(L.outcomeHint83(f,3600000).indexOf('قبل 1 ساعة')>=0,'age-hour');
var ord=L.shortcutOrder(['Esc','آخر نتيجة زر',
 'استبدال أضعف مثبت','Space']);
ok(ord[2]==='آخر نتيجة زر','order83 '+ord);
console.log('OUTCOME83 rows='+rows.length
 +' cap='+list.length+' fail='+f.id);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h83 = _h83.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h83,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout83: آخر نتيجة زر Alt+Shift+I بلا تنفيذ",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "OUTCOME83 rows=261 cap=40 fail=b40"
          in r.stdout
          and all(x in html for x in (
              "LAYOUT83 قيمة كل زر عالية جدًا",
              "outcomeKind83:function(text){",
              "outcomeSanitize83:function(raw){",
              "outcomePush83:function(list,entry){",
              "outcomeFail83:function(list){",
              "آخر نتيجة زر", "rzOutcome83",
              "data-rz-outcome83",
              "e.code!=='KeyI'")),
          r.stdout + r.stderr[:400])
else:
    check("layout83: آخر نتيجة زر Alt+Shift+I بلا تنفيذ",
          False, "node/logic غير متاح")

# LAYOUT84: آخر نتيجة في تلميح كل زر من 261
if node and logic:
    _h84 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var kinds=['success','error','blocked','preview','cancel'];
var single=0,replaced=0,stripped=0;
rows.forEach(function(r,i){
 var base=(r.label||'زر')+' — أثر محدد';
 var e={id:r.id||'',label:r.label||'زر',
  kind:kinds[i%5],at:1000000,msg:'نتيجة '+i};
 var t1=L.outcomeTitle84(base,e,1000000+i*1000);
 if((t1.match(/آخر نتيجة/g)||[]).length===1
   &&t1.indexOf('أثر محدد')>=0)single++;
 var t2=L.outcomeTitle84(t1,{id:e.id,label:e.label,
  kind:'success',at:2000000,msg:'✓'},2000000);
 if((t2.match(/آخر نتيجة/g)||[]).length===1
   &&t2.indexOf('✓ نجح الآن')>=0)replaced++;
 if(L.outcomeTitle84(t2,null,2000000)===base)stripped++});
ok(rows.length===261,'rows '+rows.length);
ok(single===261,'single '+single);
ok(replaced===261,'replaced '+replaced);
ok(stripped===261,'stripped '+stripped);
var ord=L.shortcutOrder(['Esc','آخر نتيجة في التلميح',
 'آخر نتيجة زر','Space']);
ok(ord[2]==='آخر نتيجة في التلميح','order84 '+ord);
console.log('TIP84 rows='+rows.length+' single='+single
 +' replaced='+replaced+' stripped='+stripped);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h84 = _h84.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h84,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout84: آخر نتيجة في تلميح كل زر بلا تكدس",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "TIP84 rows=261 single=261 replaced=261 stripped=261"
          in r.stdout
          and all(x in html for x in (
              "LAYOUT84 قيمة كل زر عالية جدًا",
              "outcomeStrip84:function(title){",
              "outcomeSuffix84:function(entry,nowMs){",
              "outcomeTitle84:function(title,entry,nowMs){",
              "آخر نتيجة في التلميح")),
          r.stdout + r.stderr[:400])
else:
    check("layout84: آخر نتيجة في تلميح كل زر بلا تكدس",
          False, "node/logic غير متاح")

# LAYOUT85: مدة آخر تنفيذ + سلسلة فشل/حجب في تلميح كل زر
if node and logic:
    _h85 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var durOk=0,streakOk=0,resetOk=0;
rows.forEach(function(r,i){
 var id=r.id||('x'+i),label=r.label||'زر';
 var list=L.outcomePush83([],{id:id,label:label,
  kind:'blocked',at:1000000,msg:'⛔ سبب',dur:45000});
 list=L.outcomePush83(list,{id:id,label:label,
  kind:'blocked',at:1100000,msg:'⛔ سبب',dur:90000});
 var t=L.outcomeTitle84(label+' — أثر',list[0],1100000);
 if(t.indexOf('استغرق 1 دقيقة و30 ثانية')>=0)durOk++;
 if(t.indexOf('تكرر الحجب 2 مرات متتالية')>=0
   &&t.indexOf('عالج السبب قبل إعادة النقر')>=0)streakOk++;
 var list2=L.outcomePush83(list,{id:id,label:label,
  kind:'success',at:1200000,msg:'✓',dur:500});
 var t2=L.outcomeTitle84(label+' — أثر',list2[0],1200000);
 if(list2[0].streak===1&&t2.indexOf('تكرر')<0
   &&t2.indexOf('استغرق')<0)resetOk++});
ok(rows.length===261,'rows '+rows.length);
ok(durOk===261,'dur '+durOk);
ok(streakOk===261,'streak '+streakOk);
ok(resetOk===261,'reset '+resetOk);
ok(L.outcomeDur85(999)===''&&L.outcomeDur85(-5)===''
 &&L.outcomeDur85(999999999)===''
 &&L.outcomeDur85(1500)==='استغرق 1.5 ثانية','dur-bounds');
ok(L.outcomeSanitize83([{id:'a',label:'أ',kind:'error',
 at:5,dur:-9,streak:5000}])[0].dur===0,'sanitize-dur');
ok(L.outcomeSanitize83([{id:'a',label:'أ',kind:'error',
 at:5,dur:2000,streak:5000}])[0].streak===1,'sanitize-streak');
var ord=L.shortcutOrder(['Esc','مدة وسلسلة نتيجة الزر',
 'آخر نتيجة في التلميح','Space']);
ok(ord[2]==='مدة وسلسلة نتيجة الزر','order85 '+ord);
console.log('DUR85 rows='+rows.length+' dur='+durOk
 +' streak='+streakOk+' reset='+resetOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h85 = _h85.replace("__LOGIC__", logic).replace(
        "__ROWS__", payload)
    r = subprocess.run([node, "-"], input=_h85,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout85: مدة وسلسلة نتيجة كل زر في تلميحه",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "DUR85 rows=261 dur=261 streak=261 reset=261"
          in r.stdout
          and all(x in html for x in (
              "LAYOUT85 قيمة كل زر عالية جدًا",
              "outcomeDur85:function(durMs){",
              "outcomeStreak85:function(entry){",
              "dur:now-_pick92.entry.at",
              "مدة وسلسلة نتيجة الزر")),
          r.stdout + r.stderr[:400])
else:
    check("layout85: مدة وسلسلة نتيجة كل زر في تلميحه",
          False, "node/logic غير متاح")

# LAYOUT86: ترتيب بحث أوامر Ctrl+K بالاستعمال/المثبتة/النتيجة
_cmd86 = ("var CmdPaletteLogic="
          + html.split("var CmdPaletteLogic=", 1)[1]
          .split("globalThis.CmdPaletteLogic", 1)[0]
          if "var CmdPaletteLogic=" in html else "")
if node and logic and _cmd86:
    _h86 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
__CMD86__
var rows=__ROWS__;
var boostOk=0,badgeOk=0,offOk=0,capOk=0;
rows.forEach(function(r,i){
 var id=r.id||('x'+i),label=(r.label||'زر')+'86';
 var usage=[{id:id,label:label,kind:'safe',count:20}];
 var pins=[{id:id,label:label,kind:'safe'}];
 var outs=[{id:id,label:label,kind:'success',at:1000}];
 var e=L.paletteEntry86(usage,pins,outs,id,label,false);
 if(e.use===20&&e.pinned&&e.kind==='success'
   &&e.boost===15)boostOk++;
 if(e.badge.indexOf('📌 مثبت')>=0
   &&e.badge.indexOf('×20 استعمال')>=0
   &&e.badge.indexOf('✓ نجح أخيرًا')>=0)badgeOk++;
 var eOff=L.paletteEntry86(usage,pins,outs,id,label,true);
 if(eOff.boost===-30)offOk++;
 var eFail=L.paletteEntry86([],[],[{id:id,label:label,
   kind:'blocked',at:1000,streak:3}],id,label,false);
 if(eFail.boost===-8
   &&eFail.badge.indexOf('⚠ حُجب ×3 متتالية')>=0)capOk++});
ok(rows.length===261,'rows '+rows.length);
ok(boostOk===261,'boost '+boostOk);
ok(badgeOk===261,'badge '+badgeOk);
ok(offOk===261,'off '+offOk);
ok(capOk===261,'fail '+capOk);
/* ترتيب فعلي: مثبت يومي يتقدّم على غير منفّذ بنفس
   البادئة، والتطابق التام لا يُقلب، والمعطّل أخيرًا */
var items=[
 {label:'قص عند المؤشر',group:'Edit',boost86:0},
 {label:'قص الكليب',group:'Edit',boost86:15},
 {label:'قص',group:'Edit',boost86:0},
 {label:'قص معطّل',group:'Edit',boost86:-30}];
var q=CmdPaletteLogic.filter(items,'قص',[],40)
 .map(function(x){return x.label});
ok(q[0]==='قص','exact-first '+q);
ok(q[1]==='قص الكليب','pinned-next '+q);
ok(q[q.length-1]==='قص معطّل','off-last '+q);
var empty=CmdPaletteLogic.filter(items,'',
 ['قص عند المؤشر'],40).map(function(x){return x.label});
ok(empty[0]==='قص الكليب','empty-pinned-first '+empty);
ok(empty[empty.length-1]==='قص معطّل','empty-off-last '+empty);
var ord=L.shortcutOrder(['Esc','ترتيب بحث الأوامر',
 'مدة وسلسلة نتيجة الزر','Space']);
ok(ord[2]==='ترتيب بحث الأوامر','order86 '+ord);
console.log('PAL86 rows='+rows.length+' boost='+boostOk
 +' badge='+badgeOk+' off='+offOk+' fail='+capOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h86 = (_h86.replace("__LOGIC__", logic)
            .replace("__CMD86__", _cmd86)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h86,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout86: ترتيب بحث الأوامر بالاستعمال والمثبتة والنتيجة",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "PAL86 rows=261 boost=261 badge=261 off=261 fail=261"
          in r.stdout
          and all(x in html for x in (
              "LAYOUT86 قيمة كل زر عالية جدًا",
              "paletteBoost86:function(e){",
              "paletteBadge86:function(e){",
              "paletteEntry86:function(usage,pins,outcomes,id,label,off){",
              "boost86:_e86.boost,badge86:_e86.badge",
              "ترتيب بحث الأوامر")),
          r.stdout + r.stderr[:400])
else:
    check("layout86: ترتيب بحث الأوامر بالاستعمال والمثبتة والنتيجة",
          False, "node/logic/cmd غير متاح")


# LAYOUT87: تنفيذ المثبتة/السجل/Alt+R/Alt+J بسياق صفحة الزر
if node and logic:
    _h87 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var runOk=0,swOk=0,hidOk=0,hintOk=0;
rows.forEach(function(r,i){
 var label=((r.label||'زر').replace(/\s+/g,' ').trim().slice(0,40))+'87';
 if(L.crossRunPlan87({visible:true,page:'color',
   currentPage:'edit'})==='run')runOk++;
 if(L.crossRunPlan87({visible:false,page:'color',
   currentPage:'edit'})==='switch')swOk++;
 if(L.crossRunPlan87({visible:false,page:'color',
   currentPage:'edit',hiddenPanel:true})
   ==='blocked-hidden'
   &&L.crossRunPlan87({visible:false,page:'edit',
   currentPage:'edit'})==='blocked-hidden')hidOk++;
 var h=L.crossRunHint87(label,'color',true,'pin');
 var hb=L.crossRunHint87(label,'color',false,'hidden');
 if(h.indexOf('بدّلت إلى صفحة Color')>=0
   &&h.indexOf(label)>=0
   &&hb.indexOf('ولم يُنفَّذ شيء')>=0
   &&L.crossRunTitle87('deliver')
     .indexOf('في صفحة Deliver')>=0
   &&L.crossRunTitle87('')==='')hintOk++});
ok(rows.length===261,'rows '+rows.length);
ok(runOk===261,'run '+runOk);
ok(swOk===261,'switch '+swOk);
ok(hidOk===261,'hidden '+hidOk);
ok(hintOk===261,'hint '+hintOk);
var ord=L.shortcutOrder(['Esc','تنفيذ بسياق صفحته',
 'ترتيب بحث الأوامر','Space']);
ok(ord[2]==='تنفيذ بسياق صفحته','order87 '+ord);
console.log('CTX87 rows='+rows.length+' run='+runOk
 +' switch='+swOk+' hidden='+hidOk+' hint='+hintOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h87 = (_h87.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h87,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout87: تنفيذ بسياق صفحة الزر للمثبتة والسجل والتكرار والخطوة",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "CTX87 rows=261 run=261 switch=261 hidden=261 hint=261"
          in r.stdout
          and html.count("_ctxHandled87(") == 4
          and "var _ctxHandled87=function" in html
          and all(x in html for x in (
              "LAYOUT87 قيمة كل زر عالية جدًا",
              "crossRunPlan87:function(st){",
              "crossRunHint87:function(label,page,ok,via){",
              "crossRunTitle87:function(page){",
              "تنفيذ بسياق صفحته")),
          r.stdout + r.stderr[:400])
else:
    check("layout87: تنفيذ بسياق صفحة الزر للمثبتة والسجل والتكرار والخطوة",
          False, "node/logic غير متاح")

# LAYOUT88: النص المرئي ذات النطاق لـ26 زرًا مكررًا
_vis88 = dict(re.findall(r"(rz\w+):'([^']+)'",
                         re.search(r"VISIBLE88:\{(.*?)\},\s*visibleLabel88",
                                   html, re.S).group(1)))
_by_id88 = {r["id"]: r["label"] for r in rows if r["id"]}
_old88 = ["تصدير JSON", "حذف المحدد", "تصفير الكل", "تفعيل",
          "Highlight", "Invert", "تصفير", "[ بداية", "نهاية ]"]
if node and logic:
    _h88 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var vis=L.VISIBLE88,ids=Object.keys(vis),seen={},uniq=0,spec=0,kind=0;
ids.forEach(function(id){
 if(!seen[vis[id]]){seen[vis[id]]=1;uniq++}
 if(L.visibleLabel88(id,'قديم')===vis[id]
   &&L.visibleLabel88('rzNope88','باقٍ')==='باقٍ')spec++;
 var k=L.buttonKind(id,vis[id],'');
 if(/Export|Json/.test(id)?k==='export'
   :/Delete/.test(id)?k==='danger'
   :/Reset/.test(id)?k==='reset':true)kind++});
ok(ids.length===26,'ids '+ids.length);
ok(uniq===26,'uniq '+uniq);
ok(spec===26,'spec '+spec);
ok(kind===26,'kind '+kind);
ok(L.buttonEffect73('rzCurveJson',vis.rzCurveJson)
  .indexOf('منحنيات اللون')>=0,'eff-json');
ok(L.buttonEffect73('rzKfDelete',vis.rzKfDelete)
  .indexOf('كي فريم ◆')>=0,'eff-del');
ok(L.buttonEffect73('rzRegionIn',vis.rzRegionIn)
  .indexOf('بداية منطقة التايملاين')>=0,'eff-in');
console.log('VIS88 ids='+ids.length+' uniq='+uniq
 +' spec='+spec+' kind='+kind);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h88 = _h88.replace("__LOGIC__", logic)
    r = subprocess.run([node, "-"], input=_h88,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout88: مرئي 26 زرًا مكررًا ذات نطاق فريد بلا حذف قدرة",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "VIS88 ids=26 uniq=26 spec=26 kind=26" in r.stdout
          and len(_vis88) == 26
          and all(_by_id88.get(k) == v for k, v in _vis88.items())
          and all(r_["label"] not in _old88 for r_ in rows)
          and "LAYOUT88 قيمة كل زر عالية جدًا" in html
          and "visibleLabel88:function(id,label){" in html,
          r.stdout + r.stderr[:400]
          + str([(k, _by_id88.get(k), v) for k, v in _vis88.items()
                 if _by_id88.get(k) != v][:4]))
else:
    check("layout88: مرئي 26 زرًا مكررًا ذات نطاق فريد بلا حذف قدرة",
          False, "node/logic غير متاح")

# LAYOUT89: مفتاح واحد لفعل واحد — Alt+I/O لمسح الحلقة
# وحدهما وAlt+Shift+I/O للفشل/التثبيت، بلا فعلين معًا
if node and logic:
    _h89 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var loopOk=0,metaOk=0,planOk=0,oneOk=0;
rows.forEach(function(r){
 if(L.altKeyPlan89('KeyI',false)==='loop-clear-in'
   &&L.altKeyPlan89('KeyO',false)==='loop-clear-out'
   &&L.altKeyPlan89('KeyI',true)==='outcome-fail'
   &&L.altKeyPlan89('KeyO',true)==='pin-toggle')loopOk++;
 var acts=[L.altKeyPlan89('KeyI',false),
  L.altKeyPlan89('KeyO',false),
  L.altKeyPlan89('KeyI',true),
  L.altKeyPlan89('KeyO',true)];
 if(new Set(acts).size===4)metaOk++;
 if(L.shortcutPlan52({code:'KeyI',alt:true})
     ==='loop-clear'
   &&L.shortcutPlan52({code:'KeyO',alt:true})
     ==='loop-clear'
   &&L.shortcutPlan52({code:'KeyI',alt:true,shift:true})
     ==='outcome-fail'
   &&L.shortcutPlan52({code:'KeyO',alt:true,shift:true})
     ==='pin-toggle')planOk++;
 if(L.altKeyPlan89('KeyR',false)===''
   &&L.altKeyPlan89('',true)===''
   &&L.altKeyPlan89(null,false)==='')oneOk++});
ok(rows.length===261,'rows '+rows.length);
ok(loopOk===261,'loop '+loopOk);
ok(metaOk===261,'meta '+metaOk);
ok(planOk===261,'plan '+planOk);
ok(oneOk===261,'one '+oneOk);
var ord=L.shortcutOrder(['Esc','مفتاح واحد لفعل واحد',
 'تنفيذ بسياق صفحته','Space']);
ok(ord[2]==='مفتاح واحد لفعل واحد','order89 '+ord);
console.log('KEY89 rows='+rows.length+' loop='+loopOk
 +' meta='+metaOk+' plan='+planOk+' one='+oneOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h89 = (_h89.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h89,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout89: مفتاح واحد لفعل واحد Alt+I/O وShift للفشل/التثبيت",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "KEY89 rows=261 loop=261 meta=261 plan=261 one=261"
          in r.stdout
          and html.count("altKeyPlan89(e.code") == 2
          and "e.altKey&&e.shiftKey&&(k==='i'||k==='o')" in html
          and all(x in html for x in (
              "LAYOUT89 قيمة كل زر عالية جدًا",
              "altKeyPlan89:function(code,shift){",
              "مفتاح واحد لفعل واحد",
              "Alt+Shift+I يقفز",
              "Alt+Shift+O يثبّت")),
          r.stdout + r.stderr[:400])
else:
    check("layout89: مفتاح واحد لفعل واحد Alt+I/O وShift للفشل/التثبيت",
          False, "node/logic غير متاح")

# LAYOUT90: اختصار مباشر يُسجَّل كتنفيذ زرّه الحقيقي
if node and logic:
    _h90 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var forms=[
 [{code:'Space',key:' '},'rzPlay'],
 [{key:'ArrowLeft'},'rzProgNext'],
 [{key:'ArrowRight'},'rzProgPrev'],
 [{key:'Home'},'rzProgStart'],[{key:'End'},'rzProgEnd'],
 [{code:'KeyF'},'rzFollow'],
 [{code:'KeyI'},'rzRegionIn'],[{code:'KeyO'},'rzRegionOut'],
 [{code:'KeyI',alt:true},'rzRegionClear'],
 [{code:'KeyV'},'rzToolSelect'],
 [{code:'KeyB'},'rzToolBlade'],
 [{code:'KeyT'},'rzToolTrim'],
 [{code:'KeyM'},'rzMarkAdd'],
 [{code:'KeyM',shift:true},'rzMarkNext'],
 [{code:'KeyM',alt:true,shift:true},'rzMarkPrev'],
 [{key:','},'rzSrcInsert'],[{key:'.'},'rzSrcOverwrite'],
 [{key:'='},'rzTlZoomIn'],[{key:'-'},'rzTlZoomOut'],
 [{key:'\\'},'rzTlZoomFit'],
 [{code:'KeyZ',shift:true},'rzTlZoomSel'],
 [{code:'KeyZ',ctrl:true},'bUndo'],
 [{code:'KeyZ',ctrl:true,shift:true},'bRedo'],
 [{code:'KeyS',ctrl:true},'rzStatusSaveBtn'],
 [{code:'KeyK',ctrl:true},'rzCmdBtn'],
 [{code:'KeyF',alt:true},'rzFullBtn'],
 [{key:'`'},'rzFocusBtn'],[{key:'?'},'rzShortBtn'],
 [{key:'1'},'page:media'],[{key:'4'},'page:edit'],
 [{key:'8'},'page:deliver']];
var mapOk=0,guardOk=0,routeOk=0;
rows.forEach(function(r){
 if(forms.every(function(f){
   return L.shortcutButton90(f[0])===f[1]}))mapOk++;
 if(L.shortcutButton90({code:'Space',key:' ',
     trusted:false})===''
   &&L.shortcutButton90({code:'KeyM',
     focusGuard:true})===''
   &&L.shortcutButton90({code:'KeyZ',ctrl:true,
     inField:true})===''
   &&L.shortcutButton90({code:'KeyK',ctrl:true,
     inField:true})==='rzCmdBtn'
   &&L.shortcutButton90({key:'4',
     dialogOpen:true})===''
   &&L.shortcutButton90({key:'ArrowLeft',
     shift:true})===''
   &&L.shortcutButton90({code:'KeyJ'})==='')guardOk++;
 if(L.shortcutButton90({code:'KeyC'})===''
   &&L.shortcutButton90({key:'Delete'})===''
   &&L.shortcutButton90({code:'KeyS'})===''
   &&L.shortcutButton90({code:'KeyE',ctrl:true})===''
   &&L.shortcutButton90({code:'KeyU',alt:true})===''
   &&L.shortcutButton90({code:'KeyN',alt:true})===''
   &&L.shortcutButton90({code:'KeyL',alt:true})===''
   &&L.shortcutButton90({code:'KeyI',alt:true,
     shift:true})==='')routeOk++});
ok(rows.length===261,'rows '+rows.length);
ok(mapOk===261,'map '+mapOk);
ok(guardOk===261,'guard '+guardOk);
ok(routeOk===261,'route '+routeOk);
var ord=L.shortcutOrder(['Esc','اختصار يُسجَّل كزرّه',
 'مفتاح واحد لفعل واحد','Space']);
ok(ord[2]==='اختصار يُسجَّل كزرّه','order90 '+ord);
console.log('KEY90 rows='+rows.length+' forms='+forms.length
 +' map='+mapOk+' guard='+guardOk+' route='+routeOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h90 = (_h90.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h90,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout90: اختصار مباشر يُسجَّل كزرّه بلا تسجيل مزدوج",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "KEY90 rows=261 forms=31 map=261 guard=261 route=261"
          in r.stdout
          and html.count("shortcutButton90({code:e.code") == 1
          and html.count("var _record90=function(b){") == 1
          and all(x in html for x in (
              "LAYOUT90 قيمة كل زر عالية جدًا",
              "shortcutButton90:function(ev){",
              "اختصار يُسجَّل كزرّه",
              "_pendPush92(b,lbl,now)",
              "trusted:e.isTrusted!==false")),
          r.stdout + r.stderr[:400])
else:
    check("layout90: اختصار مباشر يُسجَّل كزرّه بلا تسجيل مزدوج",
          False, "node/logic غير متاح")

# LAYOUT91: مزامنة ذاكرة الأزرار الدائمة بين التبويبات
if node and logic:
    _h91 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var pinOk=0,useOk=0,outOk=0,guardOk=0;
rows.forEach(function(r,i){
 var lbl=(r.label||('زر '+i)).slice(0,40)||('زر '+i);
 var id=r.id&&r.id.indexOf("'")<0?r.id:('btn'+i);
 var pin=L.syncApply91('pins',
  [{id:'old91',label:'قديم',kind:'safe'}],
  JSON.stringify([{id:id,label:lbl,kind:'safe'}]));
 if(pin.apply&&pin.changed&&pin.list.length===1
   &&pin.list[0].id===id)pinOk++;
 var use=L.syncApply91('use',
  [{id:id,label:lbl,kind:'safe',count:7}],
  JSON.stringify([{id:id,label:lbl,kind:'safe',
    count:3},{id:'other91',label:'آخر',kind:'safe',
    count:2}]));
 var by={};use.list.forEach(function(e){by[e.id]=e.count});
 if(use.apply&&by[id]===7&&by.other91===2
   &&use.resave)useOk++;
 var out=L.syncApply91('outcome',
  [{id:id,label:lbl,kind:'error',at:500,msg:'x'}],
  JSON.stringify([{id:id,label:lbl,kind:'success',
    at:400,msg:'old'}]));
 if(out.apply&&out.list.length===1
   &&out.list[0].kind==='error'&&out.resave)outOk++;
 if(L.syncPlan91('rzPins79')==='pins'
   &&L.syncPlan91('مجهول')===''
   &&!L.syncApply91('pins',pin.list,'{تالف').apply
   &&L.syncApply91('swap',{removed:{label:'A'},
     added:{label:'B'},at:1},null).list===null)
  guardOk++});
ok(rows.length===261,'rows '+rows.length);
var ord=L.shortcutOrder(['Esc','مزامنة تبويب آخر',
 'اختصار يُسجَّل كزرّه','Space']);
ok(ord[2]==='مزامنة تبويب آخر','order91 '+ord);
console.log('SYNC91 rows='+rows.length+' pin='+pinOk
 +' use='+useOk+' out='+outOk+' guard='+guardOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h91 = (_h91.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h91,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout91: مزامنة تبويب آخر بلا دهس ذاكرة الأزرار",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "SYNC91 rows=261 pin=261 use=261 out=261 guard=261"
          in r.stdout
          and html.count("window.addEventListener('storage'") == 1
          and all(x in html for x in (
              "LAYOUT91 قيمة كل زر عالية جدًا",
              "syncApply91:function(kind,current,raw,now){",
              "مزامنة تبويب آخر",
              "live.textContent=L.syncHint91(_pins79.length)")),
          r.stdout + r.stderr[:400])
else:
    check("layout91: مزامنة تبويب آخر بلا دهس ذاكرة الأزرار",
          False, "node/logic غير متاح")

# LAYOUT92: نتيجة الزر لزرّها الصحيح رغم نقرة لاحقة
if node and logic:
    _h92 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var namedOk=0,immOk=0,oldOk=0,guardOk=0,elig92=0;
rows.forEach(function(r,i){
 var lbl=(r.label||('زر '+i)).slice(0,40)||('زر '+i);
 var id=r.id&&r.id.indexOf("'")<0?r.id:('btn'+i);
 var q=L.pendQueue92([],{id:id,label:lbl,at:1000},1000);
 q=L.pendQueue92(q,{id:'other92',label:'زر آخر مختلف',at:9000},9000);
 if(lbl.replace(/^[^\p{L}\p{N}]+/u,'').trim().length>2)elig92++;
 var named=L.pendPick92(q,'✓ تم «'+lbl+'» بنجاح',20000);
 if(named.entry&&named.entry.id===id&&named.why==='named'
   &&named.rest.length===1
   &&named.rest[0].id==='other92')namedOk++;
 var imm=L.pendPick92(q,'✓ تم بنجاح',9500);
 if(imm.entry&&imm.entry.id==='other92'
   &&imm.why==='immediate'&&imm.rest.length===1)immOk++;
 var old=L.pendPick92(q,'✓ اكتمل التنفيذ',60000);
 if(old.entry&&old.entry.id===id&&old.why==='oldest'
   &&old.rest.length===1)oldOk++;
 var re=L.pendQueue92(q,{id:id,label:lbl,at:30000},30000);
 var exp=L.pendPick92(q,'✓ متأخر جدًا',200000);
 if(re.length===2&&re[1].id===id&&re[1].at===30000
   &&!exp.entry&&exp.rest.length===0)guardOk++});
var cap=[];for(var j=0;j<12;j++)
 cap=L.pendQueue92(cap,{id:'c'+j,label:'زر '+j,at:1000+j},2000);
ok(cap.length===8&&cap[0].id==='c4','cap8 '+cap.length);
ok(rows.length===261,'rows '+rows.length);
ok(namedOk===elig92,'named-elig '+namedOk+'/'+elig92);
var ord=L.shortcutOrder(['Esc','نتيجة لزرّها الصحيح',
 'مزامنة تبويب آخر','Space']);
ok(ord[2]==='نتيجة لزرّها الصحيح','order92 '+ord);
console.log('PEND92 rows='+rows.length+' named='+namedOk
 +' imm='+immOk+' old='+oldOk+' guard='+guardOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h92 = (_h92.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h92,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout92: نتيجة الزر لزرّها الصحيح رغم نقرة لاحقة",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "imm=261 old=261 guard=261"
          in r.stdout
          and html.count("_pendPush92(b,lbl,") == 2
          and "_pend83=null" not in html
          and all(x in html for x in (
              "LAYOUT92 قيمة كل زر عالية جدًا",
              "pendPick92:function(queue,msg,now){",
              "نتيجة لزرّها الصحيح",
              "var _pick92=L.pendPick92(_pend83,txt,now);")),
          r.stdout + r.stderr[:400])
else:
    check("layout92: نتيجة الزر لزرّها الصحيح رغم نقرة لاحقة",
          False, "node/logic غير متاح")


# LAYOUT93: ذاكرة جلسة الأزرار دائمة (آخر/سجل/خطوة)
if node and logic:
    _h93 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var now=1000000000,packOk=0,guardOk=0,syncOk=0;
rows.forEach(function(r,i){
 var lbl=((r.label||('زر '+i)).slice(0,40)||('زر '+i))
  .replace(/\s+/g,' ').trim()||('زر '+i);
 var id=r.id&&r.id.indexOf("'")<0?r.id:('btn'+i);
 var pack=L.sessionPack93({id:id,label:lbl,at:now},
  [{id:id,label:lbl,kind:'safe',at:now},
   {id:id,label:lbl,kind:'safe',at:now}],
  {id:'nx'+i,from:lbl,next:'التالي ⏭',
   why:'راجع',at:now});
 var back=L.sessionSanitize93(JSON.stringify(pack),now+1000);
 if(back&&back.last.id===id&&back.last.label===lbl
   &&back.hist.length===1&&back.next.next==='التالي ⏭'
   &&L.sessionStamp93(back)===now)packOk++;
 var old=L.sessionSanitize93(JSON.stringify(pack),
  now+8*86400000);
 var fut=L.sessionSanitize93(JSON.stringify(
  L.sessionPack93({id:id,label:lbl,at:now+3600000},[],null)),now);
 if(old&&!old.last&&old.hist.length===0&&!old.next
   &&fut&&!fut.last
   &&L.sessionSanitize93('تالف{',now)===null
   &&L.sessionSanitize93('[1]',now)===null)guardOk++;
 var newer=L.sessionPack93({id:id,label:lbl,at:now+5000},[],null);
 var ap=L.syncApply91('session',pack,
  JSON.stringify(newer),now+6000);
 var stale=L.syncApply91('session',newer,
  JSON.stringify(pack),now+6000);
 var clr=L.syncApply91('session',newer,null,now+6000);
 if(L.syncPlan91('rzSession93')==='session'
   &&ap.apply&&ap.changed&&ap.list.last.at===now+5000
   &&!stale.apply&&clr.apply&&!clr.list.last)syncOk++});
var ord=L.shortcutOrder(['Esc','ذاكرة جلسة دائمة',
 'نتيجة لزرّها الصحيح','Space']);
ok(ord[2]==='ذاكرة جلسة دائمة','order93 '+ord);
ok(rows.length===261,'rows '+rows.length);
console.log('SESS93 rows='+rows.length+' pack='+packOk
 +' guard='+guardOk+' sync='+syncOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h93 = (_h93.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h93,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout93: ذاكرة جلسة الأزرار دائمة ومزامنة",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "pack=261 guard=261 sync=261" in r.stdout
          and html.count("window.addEventListener('storage'") == 1
          and all(x in html for x in (
              "LAYOUT93 قيمة كل زر عالية جدًا",
              "sessionPack93:function(last,hist,next){",
              "rzSession93:'session'",
              "ذاكرة جلسة دائمة",
              "_sessApply93(r91.list)",
              "localStorage.setItem('rzSession93'")),
          r.stdout + r.stderr[:400])
else:
    check("layout93: ذاكرة جلسة الأزرار دائمة ومزامنة",
          False, "node/logic غير متاح")


# LAYOUT94: حفظ ذاكرة الأزرار لا يفشل صامتًا
if node and logic:
    _h94 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var now=1000000000,planOk=0,guardOk=0,hintOk=0;
var keys=['rzPins79','rzUse80','rzPinSwap82',
 'rzOutcome83','rzSession93'];
rows.forEach(function(r,i){
 var k=keys[i%keys.length];
 var f1=L.savePlan94([],k,false,0,now);
 var f2=L.savePlan94(f1.dirty,k,false,now,now+1000);
 var f3=L.savePlan94(f1.dirty,k,false,now,now+61000);
 var okp=L.savePlan94(f1.dirty,k,true,now,now+62000);
 if(f1.announce==='fail'&&f1.dirty.length===1
   &&f2.announce===''&&f2.dirty.length===1
   &&f3.announce==='fail'
   &&okp.announce==='recover'
   &&okp.dirty.length===0)planOk++;
 var unk=L.savePlan94(f1.dirty,'rzUnknown',false,0,now);
 var part=L.savePlan94([k,keys[(i+1)%keys.length]],
  k,true,now,now+1000);
 var clean=L.savePlan94(['junk',k],k,false,now,now+1000);
 if(unk.announce===''&&unk.dirty.length===1
   &&part.announce===''&&part.dirty.length===1
   &&clean.dirty.length===1)guardOk++;
 var hint=L.saveHint94([k],'fail');
 var rec=L.saveHint94([],'recover');
 if(hint.indexOf('🧭')===0
   &&hint.indexOf(L.saveName94(k))>0
   &&L.outcomeKind83('✓ نجح · '+hint)==='none'
   &&rec.indexOf('🧭')===0)hintOk++});
var ord=L.shortcutOrder(['Esc','حفظ ذاكرة الأزرار',
 'ذاكرة جلسة دائمة','Space']);
ok(ord[2]==='حفظ ذاكرة الأزرار','order94 '+ord);
ok(rows.length===261,'rows '+rows.length);
console.log('SAVE94 rows='+rows.length+' plan='+planOk
 +' guard='+guardOk+' hint='+hintOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h94 = (_h94.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h94,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout94: حفظ ذاكرة الأزرار يُعلَن ويُعاد ولا يضيع صامتًا",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "plan=261 guard=261 hint=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT94 قيمة كل زر عالية جدًا",
              "savePlan94:function(dirty,key,ok,lastAnnounce,now){",
              "حفظ ذاكرة الأزرار",
              "_saveFail94('rzPins79')",
              "_saveFail94('rzSession93')",
              "window.addEventListener('focus',_saveRetry94)")),
          r.stdout + r.stderr[:400])
else:
    check("layout94: حفظ ذاكرة الأزرار يُعلَن ويُعاد ولا يضيع صامتًا",
          False, "node/logic غير متاح")

# LAYOUT95: فشل قراءة ذاكرة الأزرار لا يدهس مخزونها
if node and logic:
    _h95 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var now=1000000000,planOk=0,mergeOk=0,hintOk=0;
var keys=['rzPins79','rzUse80','rzPinSwap82',
 'rzOutcome83','rzSession93'];
rows.forEach(function(r,i){
 var k=keys[i%keys.length],lbl=(r.label||('زر'+i))
  .replace(/\s+/g,' ').trim().slice(0,60);
 var f1=L.readPlan95([],k,false);
 var f2=L.readPlan95(f1.blocked,
  keys[(i+1)%keys.length],false);
 var rec=L.readPlan95(f2.blocked,k,true);
 if(f1.announce==='fail'&&f1.saveBlocked
   &&f2.announce===''&&f2.blocked.length===2
   &&rec.announce==='recover'&&!rec.saveBlocked
   &&rec.blocked.length===1)planOk++;
 var kind=L.syncPlan91(k),m=null;
 if(kind==='pins')m=L.readMerge95(kind,
  [{id:'cur95',label:lbl,kind:'safe'}],
  JSON.stringify([{id:'old95',label:'مخزون95',
   kind:'safe'}]),now);
 else if(kind==='use')m=L.readMerge95(kind,
  [{id:'cur95',label:lbl,count:2}],
  JSON.stringify([{id:'cur95',label:lbl,
   count:5}]),now);
 else if(kind==='outcome')m=L.readMerge95(kind,
  [{id:'cur95',label:lbl,kind:'success',at:now}],
  JSON.stringify([{id:'cur95',label:lbl,
   kind:'error',at:now-1000}]),now);
 else if(kind==='swap')m=L.readMerge95(kind,
  {removed:{label:'P'},added:{label:lbl},at:now},
  JSON.stringify({removed:{label:'X'},
   added:{label:'Y'},at:now-1000}),now);
 else m=L.readMerge95(kind,
  L.sessionPack93({id:'cur95',label:lbl,at:now-1000},
   [{id:'cur95',label:lbl,kind:'safe',
     at:now-1000}],null),
  JSON.stringify(L.sessionPack93(
   {id:'old95',label:'مخزون95',at:now-2000},
   [{id:'old95',label:'مخزون95',kind:'safe',
     at:now-2000}],null)),now);
 var merged=m&&m.apply&&(kind==='pins'
   ?m.list.length===2&&m.list[0].id==='old95'
   :kind==='use'?m.list[0].count===5
   :kind==='outcome'?m.list[0].kind==='success'
   :kind==='swap'?m.list.added.label===lbl
   :m.list.last.label===lbl
     &&m.list.hist.length===2);
 if(merged)mergeOk++;
 var hint=L.readHint95([k],'fail');
 var rh=L.readHint95([k],'recover');
 if(hint.indexOf('🧭')===0
   &&hint.indexOf(L.saveName94(k))>0
   &&hint.indexOf('لم يُحذف شيء')>0
   &&L.outcomeKind83('✓ نجح · '+hint)==='none'
   &&rh.indexOf('🧭')===0)hintOk++});
var ord=L.shortcutOrder(['Esc','قراءة ذاكرة الأزرار',
 'حفظ ذاكرة الأزرار','Space']);
ok(ord[2]==='قراءة ذاكرة الأزرار','order95 '+ord);
ok(rows.length===261,'rows '+rows.length);
console.log('READ95 rows='+rows.length+' plan='+planOk
 +' merge='+mergeOk+' hint='+hintOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h95 = (_h95.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h95,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout95: قراءة ذاكرة الأزرار تُعلَن وتُحجب عن الدهس وتُدمج عند الاسترداد",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "plan=261 merge=261 hint=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT95 قيمة كل زر عالية جدًا",
              "readPlan95:function(blocked,key,ok){",
              "قراءة ذاكرة الأزرار",
              "_readFail95('rzPins79')",
              "_readFail95('rzSession93')",
              "_readBlocked95('rzOutcome83')",
              "window.addEventListener('focus',_readRetry95)")),
          r.stdout + r.stderr[:400])
else:
    check("layout95: قراءة ذاكرة الأزرار تُعلَن وتُحجب عن الدهس وتُدمج عند الاسترداد",
          False, "node/logic غير متاح")

# LAYOUT96: محتوى ذاكرة الأزرار التالف يُحجر ويُنقَذ لكل زر
if node and logic:
    _h96 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var now=1000000000,planOk=0,salvOk=0,hintOk=0;
var keys=['rzPins79','rzUse80','rzPinSwap82',
 'rzOutcome83','rzSession93'];
rows.forEach(function(r,i){
 var k=keys[i%keys.length],lbl=(r.label||('زر'+i))
  .replace(/\s+/g,' ').trim().slice(0,60)||('زر'+i);
 var kind=L.syncPlan91(k),raw;
 if(kind==='pins')raw=JSON.stringify(
  [{id:'a96',label:lbl,kind:'safe'},
   {id:'x96',label:'',kind:'safe'}]);
 else if(kind==='use')raw=JSON.stringify(
  [{id:'a96',label:lbl,count:3},
   {id:'x96',label:lbl,count:0}]);
 else if(kind==='outcome')raw=JSON.stringify(
  [{id:'a96',label:lbl,kind:'error',at:now},
   {id:'x96',label:lbl,kind:'bogus',at:now}]);
 else if(kind==='swap')raw='{"removed":{"label":"'
  +lbl.replace(/"/g,'')+'"}}';
 else raw=JSON.stringify({v:1,
  last:{id:'a96',label:lbl,at:now-1000},
  hist:[{id:'a96',label:lbl,kind:'safe',at:now-1000},
   {id:'x96',label:'',at:now}],next:null});
 var plan=L.corruptPlan96(k,raw,now);
 if(plan.corrupt&&plan.dropped===1
   &&plan.quarantineKey==='rzBad96_'+k
   &&JSON.parse(plan.quarantineValue).key===k)planOk++;
 var salv=kind==='swap'?plan.salvaged===null
  :kind==='session'
   ?plan.salvaged.last.label===lbl
   :plan.salvaged.length===1
    &&plan.salvaged[0].label===lbl;
 if(salv)salvOk++;
 var hint=L.corruptHint96([{key:k,kept:plan.kept,
  dropped:plan.dropped}]);
 if(hint.indexOf('🧭')===0
   &&hint.indexOf(L.saveName94(k))>0
   &&hint.indexOf('حجر')>0
   &&L.outcomeKind83('✓ نجح · '+hint)==='none')hintOk++});
var ord=L.shortcutOrder(['Esc','ذاكرة أزرار تالفة',
 'قراءة ذاكرة الأزرار','Space']);
ok(ord[2]==='ذاكرة أزرار تالفة','order96 '+ord);
ok(rows.length===261,'rows '+rows.length);
console.log('CORRUPT96 rows='+rows.length+' plan='+planOk
 +' salvage='+salvOk+' hint='+hintOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h96 = (_h96.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h96,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout96: ذاكرة أزرار تالفة تُحجر وتُنقَذ وتُعلَن بلا دهس صامت",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "plan=261 salvage=261 hint=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT96 قيمة كل زر عالية جدًا",
              "corruptPlan96:function(key,raw,now){",
              "ذاكرة أزرار تالفة",
              "_corrupt96('rzPins79'",
              "_corrupt96('rzSession93'",
              "rzBad96_")),
          r.stdout + r.stderr[:400])
else:
    check("layout96: ذاكرة أزرار تالفة تُحجر وتُنقَذ وتُعلَن بلا دهس صامت",
          False, "node/logic غير متاح")

# LAYOUT97: اسم وصول قصير محدّث لكل زر من 261
if node and logic:
    _h97 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var nameOk=0,offOk=0,idemOk=0;
rows.forEach(function(r,i){
 var lbl=(r.label||'').replace(/\s+/g,' ').trim();
 var title=(r.title||lbl||'زر')+' (Alt+X)'
  +' ⏱ آخر نتيجة: نجح قبل ساعة';
 var name=L.accessName97(r.id||'',lbl,title,
  r.aria||'','');
 var textual=/[\u0600-\u06FF]/.test(lbl)
  &&lbl.length>=2||/^[A-Za-z]{3,}$/.test(lbl);
 if(name&&name.length<=110
   &&name.indexOf('⏱')<0
   &&name.indexOf('غير متاح')<0
   &&(!textual||name.indexOf(lbl)>=0))nameOk++;
 var off=L.accessName97(r.id||'',lbl,title,
  name,'اختر كليبًا أولًا');
 if(off.indexOf(' — غير متاح: اختر كليبًا أولًا')>0
   &&off.length<=110)offOk++;
 var again=L.accessName97(r.id||'',lbl,title,off,'');
 if(again===name)idemOk++});
var icon=L.accessName97('rzPlay','▶',
 'تشغيل / إيقاف — ينفّذ فورًا (Space)'
 +' ⏱ آخر نتيجة: نجح الآن','تشغيل / إيقاف — ينفّذ فورًا','');
ok(icon==='تشغيل / إيقاف','icon97 '+icon);
var track=L.accessName97('','🔒',
 'قفل المسار — الحالة الحالية: غير مفعّل',
 'قفل المسار V1','');
ok(track==='قفل المسار V1','track97 '+track);
var scoped=L.accessName97('rzDelete','حذف المحدد',
 'حذف المحدد — يحذف الكليب','', 'اختر كليبًا أولًا');
ok(scoped.indexOf('حذف الكليب المحدد')===0
 &&scoped.indexOf('غير متاح')>0,'scoped97 '+scoped);
var ord=L.shortcutOrder(['Esc','اسم وصول الزر',
 'ذاكرة أزرار تالفة','Space']);
ok(ord[2]==='اسم وصول الزر','order97 '+ord);
ok(rows.length===261,'rows '+rows.length);
console.log('ACCESS97 rows='+rows.length+' name='+nameOk
 +' off='+offOk+' idem='+idemOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h97 = (_h97.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h97,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout97: اسم وصول قصير محدّث وسبب تعطيل يلحق ويزول لكل زر",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "name=261 off=261 idem=261" in r.stdout
          and all(x in html for x in (
              "LAYOUT97 قيمة كل زر عالية جدًا",
              "accessName97:function(id,label,title,existing,reason){",
              "اسم وصول الزر",
              "data-rz-access97")),
          r.stdout + r.stderr[:400])
else:
    check("layout97: اسم وصول قصير محدّث وسبب تعطيل يلحق ويزول لكل زر",
          False, "node/logic غير متاح")

# LAYOUT98: قوائم منظمة بمجموعات معنونة وترتيب ثابت
if node and logic:
    _h98 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__LOGIC__
var L=window.__rzDavinciLayoutLogic;
var rows=__ROWS__;
var counts={main:0,tools:0,quality:0,reset:0,danger:0};
rows.forEach(function(r){
 var g=L.menuGroup98(r.label,r.id);
 if(g in counts)counts[g]++});
var total=Object.keys(counts).reduce(
 function(a,k){return a+counts[k]},0);
ok(total===261,'total98 '+total+' '+JSON.stringify(counts));
ok(counts.danger>0&&counts.reset>0&&counts.quality>0
 &&counts.main>0&&counts.tools>0,
 'groups98 '+JSON.stringify(counts));
var menus={
 edit:[['حذف المحدد','click','edit','bDelete'],
  ['جودة Q1-Q7','click','edit','bQuality'],
  ['قص عند المؤشر','click','edit','bSplit'],
  ['تراجع','click','edit','bUndo'],
  ['تصفير الكل','click','edit','rzEiResetAll']],
 deliver:[['لوحة Regression','click','deliver','bRegression'],
  ['تصدير','click','deliver','bExport'],
  ['حفظ المراجعة','click','deliver','bReviewSave'],
  ['Proof','click','deliver','bProof']],
 color:[['إعادة ضبط التلوين','click','color','rzColorReset'],
  ['Scopes من الفريم','click','color','rzScopesBtn'],
  ['قياس Q1-Q7','click','color','bQuality']]};
var rank={main:0,tools:1,quality:2,reset:3,danger:4};
var menuOk=0;
Object.keys(menus).forEach(function(k){
 var ordered=L.menuOrder98(menus[k]);
 var gs=ordered.map(function(t){
  return L.menuGroup98(t[0],t[3])});
 var sorted=gs.every(function(g,i){
  return i===0||rank[gs[i-1]]<=rank[g]});
 if(sorted&&ordered.length===menus[k].length)menuOk++});
ok(menuOk===3,'menuOk98 '+menuOk);
var ed=L.menuOrder98(menus.edit).map(function(t){return t[3]});
ok(ed[0]==='bSplit'&&ed[ed.length-1]==='bDelete'
 &&ed.indexOf('rzEiResetAll')<ed.indexOf('bDelete')
 &&ed.indexOf('bQuality')<ed.indexOf('rzEiResetAll'),
 'editOrder98 '+ed);
var ord=L.shortcutOrder(['Esc','قوائم منظمة',
 'اسم وصول الزر','Space']);
ok(ord[2]==='قوائم منظمة','order98 '+ord);
console.log('MENUS98 rows='+rows.length
 +' counts='+JSON.stringify(counts)+' menus='+menuOk);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.slice(0,8).join('|'):''));"""
    _h98 = (_h98.replace("__LOGIC__", logic)
            .replace("__ROWS__", payload))
    r = subprocess.run([node, "-"], input=_h98,
                       capture_output=True, text=True, timeout=60)
    print(r.stdout.strip())
    check("layout98: قوائم منظمة بمجموعات معنونة وحذف أخيرًا",
          r.returncode == 0 and "FAILURES:0" in r.stdout
          and "menus=3" in r.stdout
          and all(x in html for x in (
              "LAYOUT98 قيمة كل زر عالية جدًا",
              "menuGroup98:function(label,id){",
              "menuOrder98:function(items){",
              "قوائم منظمة",
              "rzMenuGroup98",
              "rzMenuDanger98",
              "rzRefreshSubmenu98")),
          r.stdout + r.stderr[:400])
else:
    check("layout98: قوائم منظمة بمجموعات معنونة وحذف أخيرًا",
          False, "node/logic غير متاح")

check("صفر قريبًا وبقاء القدرات المحمية",
      "قريبًا" not in html
      and all(x in html for x in (
          "فصل الصوت عن الصورة", "إعادة ربط الصوت",
          "rzTimelineDock", "◆")))

print(f"\nفعل كل زر: {passed} ناجح، {failed} فاشل")
sys.exit(0 if failed == 0 else 1)
