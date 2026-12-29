#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مزامنة التايملاين المزدوج <-> الفيديو (ثنائية الاتجاه).

يثبت: rAF يحرّك المؤشر الأحمر والتايم كود مع زمن الفيديو،
نقر/سحب scrubbing على المسطرة/المسارات/Overview ينقل الفيديو
مع seek مخفّف (سحب يستأنف الحالة السابقة ونقر صريح يشغّل)،
متابعة تمرير تلقائية، J/K/L shuttle، فريم/Shift-ثانية،
Home/End، حلقة I/O ومسحها، timecode وaudio meter من نفس الزمن،
لا انحراف بعد seek أثناء التشغيل، أزرار النقل والمسافة متزامنة،
النهاية تقف عند آخر التايملاين بلا قفز، الكليب الحالي
مميّز (.now)، والملف المصدّر يحمل فيديو عيّنة مضمّن data URI
يعمل بلا خادم مع بقاء Glass 3D والتايملاين المزدوج.
محاكاة DOM في node (لا متصفح/Playwright) + node --check لكل
سكربتات HTML. اللقط البصري الحي unverified.
التشغيل: python3 اختبارات-مزامنة-تايملاين.py"""
import base64
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "مؤقت-اختبار-مزامنة")
spec = importlib.util.spec_from_file_location(
    "final_program_sync", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_sync"] = prog
spec.loader.exec_module(prog)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


HARNESS = r"""
// ---- محاكاة DOM دنيا لتشغيل سكربت المزامنة الحقيقي في node ----
var assert=require('assert');
function el(id){return {id:id,style:{},textContent:'',dataset:{},
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(){},addEventListener:function(ev,fn){
  (this._h=this._h||{})[ev]=fn},
 getBoundingClientRect:function(){return this._rect
  ||{left:0,width:400,right:400}},
 querySelector:function(){return null},
 querySelectorAll:function(){return []}}}
var vid=el('vid');vid.src='data:video/mp4;base64,AAAA';
vid.currentTime=1;vid.duration=4;vid.paused=false;vid.ended=false;
vid.seeking=false;vid.playCalls=0;
vid.play=function(){vid.paused=false;vid.ended=false;
 vid.playCalls++;return Promise.resolve()};
vid.pause=function(){vid.paused=true};
var lane=el('lane');lane._rect={left:100,width:400,right:500};
var detailBox=el('tlDetail');detailBox._rect={left:0,width:400,right:400};
detailBox.scrollWidth=1200;detailBox.clientWidth=400;
detailBox.scrollLeft=0;
var dual=el('dualTl');dual._rect={left:0,width:600,right:600};
dual.querySelector=function(sel){
 if(sel==='#tlDetail')return detailBox;
 return sel.indexOf('tlDetail')>=0?lane:null};
var nowEls=[];
dual.querySelectorAll=function(sel){
 if(sel.indexOf('.now')>=0)return nowEls.filter(
  function(e){return e.classList.contains('now')});
 var m=sel.match(/data-clip-id="([^"]+)"/);
 if(m)return clipEls[m[1]]||[];
 return []};
function clipEl(id,kind){var e=el(id);e.classList.add(kind);
 e.dataset.clipId=id;return e}
var clipEls={'ك1':[clipEl('ك1','clip'),clipEl('ك1','ovClip')],
 'ك2':[clipEl('ك2','clip'),clipEl('ك2','ovClip')]};
nowEls=[].concat(clipEls['ك1'],clipEls['ك2']);
var ph=el('playhead'),tcEl=el('rzTimecode'),pb=el('rzPlay');
var meterFill=el('rzMeterFill'),meterDb=el('rzMeterDb');
var byId={vid:vid,dualTl:dual,playhead:ph,rzTimecode:tcEl,rzPlay:pb,
 rzMeterFill:meterFill,rzMeterDb:meterDb};
globalThis.__EMBEDDED_WAVE__={peaks:Array.from({length:40},
 function(_,i){return i===25?0.5:0.1})};
var docHandlers={},winHandlers={},rafCb=null;
globalThis.window=globalThis;
globalThis.document={getElementById:function(id){return byId[id]||null},
 addEventListener:function(ev,fn){docHandlers[ev]=fn}};
globalThis.addEventListener=function(ev,fn){winHandlers[ev]=fn};
globalThis.removeEventListener=function(ev){delete winHandlers[ev]};
globalThis.requestAnimationFrame=function(cb){rafCb=cb;return 1};
globalThis.TL={duration:4,fps:24,display_tracks:[
 {slot:'V3',clips:[{id:'ك1',start:0.2,end:1.9}]},
 {slot:'V1',clips:[{id:'ك2',start:2.1,end:3.8}]}]};
/* __SYNC_JS_HERE__ */
var L=globalThis.TimelineSyncLogic;
assert(L,'TimelineSyncLogic missing');
// تحويل زمن/موضع RTL: يمين المسار=0، يساره=المدة، والعكس تمامًا
assert.strictEqual(L.timeFromX(500,100,400,4),0);
assert.strictEqual(L.timeFromX(100,100,400,4),4);
assert.strictEqual(L.timeFromX(300,100,400,4),2);
assert.strictEqual(L.timeFromX(9999,100,400,4),0);   // إلجام
assert.strictEqual(L.timeFromX(-9999,100,400,4),4);  // إلجام
[0,0.5,1.234,2,3.999,4].forEach(function(t){
 var px=L.leftPxFromTime(t,4,100,400);
 assert(Math.abs(L.timeFromX(px,100,400,4)-t)<1e-9,
  'roundtrip '+t)});
assert.deepStrictEqual(L.clipsAt(
 [{id:'a',start:0,end:2},{id:'b',start:2,end:4}],2),['b']);
assert.strictEqual(L.tc(65.5,24),'00:01:05:12');
assert.strictEqual(L.shuttleNext(0,'l'),1);
assert.strictEqual(L.shuttleNext(1,'l'),2);
assert.strictEqual(L.shuttleNext(4,'l'),8);
assert.strictEqual(L.shuttleNext(8,'l'),8);
assert.strictEqual(L.shuttleNext(2,'j'),-1);
assert.strictEqual(L.shuttleNext(-1,'j'),-2);
assert.strictEqual(L.shuttleNext(-8,'l'),1);
assert.strictEqual(L.shuttleNext(4,'k'),0);
assert(Math.abs(L.frameStep(2,1,24,false)-(2+1/24))<1e-9);
assert.strictEqual(L.frameStep(2,-1,24,true),1);
assert.strictEqual(L.loopWrap(3,1,3),1);
assert.strictEqual(L.loopWrap(2.9,1,3),null);
assert.strictEqual(L.loopWrap(3,null,3),null);
assert.strictEqual(L.followDelta(490,0,400,24),114);
assert.strictEqual(L.followDelta(200,0,400,24),0);
assert.strictEqual(L.followDelta(10,0,400,24),-14);
assert.strictEqual(L.resumeAfterScrub(false,true),false);
assert.strictEqual(L.resumeAfterScrub(true,true),true);
assert.strictEqual(L.resumeAfterScrub(false,false),true);
var mm=L.meterAt([0,0.5],1.5,2,true);
assert.strictEqual(mm.v,0.5);assert.strictEqual(mm.db,'-6.0 dB');
assert.strictEqual(L.meterAt([0.5],0,2,false).v,0);
console.log('LOGIC_OK');
// اتجاه فيديو->تايملاين: rAF عند t=1 من 4 => ربع الطريق من اليمين
rafCb();
assert.strictEqual(ph.style.left,'400px',ph.style.left);
assert.strictEqual(tcEl.textContent,'00:00:01:00');
assert.strictEqual(pb.textContent,'⏸');
assert(clipEls['ك1'][0].classList.contains('now')
 &&clipEls['ك1'][1].classList.contains('now'),'ك1 now detail+overview');
assert(!clipEls['ك2'][0].classList.contains('now'));
vid.currentTime=2.5;rafCb();
assert.strictEqual(ph.style.left,'250px',ph.style.left);
assert(clipEls['ك2'][0].classList.contains('now')
 &&!clipEls['ك1'][0].classList.contains('now'),'now انتقل لك2');
assert.strictEqual(meterFill.style.height,'50%',
 'meter height '+meterFill.style.height);
assert.strictEqual(meterDb.textContent,'-6.0 dB',meterDb.textContent);
assert.strictEqual(tcEl.textContent,'00:00:02:12');
console.log('VIDEO_TO_TIMELINE_OK');
// اتجاه تايملاين->فيديو: scrub على Overview من t=3 إلى t=2 ثم إفلات=تشغيل
var ovLane=el('ov');ovLane._rect={left:100,width:400,right:500};
function scrubEvent(x){return {button:0,clientX:x,pointerId:1,
 preventDefault:function(){},
 target:{closest:function(sel){
   if(sel==='.handle')return null;
   if(sel==='.ovLane')return ovLane;
   return null}}}}
dual._h.pointerdown(scrubEvent(200));       // x=200 => t=3
assert(Math.abs(vid.currentTime-3)<0.01,'down seek '+vid.currentTime);
assert(vid.paused,'إيقاف مؤقت أثناء السحب لفريمات دقيقة');
winHandlers.pointermove({clientX:300});     // t=2 أثناء السحب
assert(Math.abs(vid.currentTime-2)<0.01,'move seek '+vid.currentTime);
var playsBefore=vid.playCalls;
winHandlers.pointerup({clientX:300});
assert(Math.abs(vid.currentTime-2)<0.01);
assert(!vid.paused&&vid.playCalls>playsBefore,'تشغيل بعد الإفلات');
console.log('SCRUB_TO_VIDEO_OK');
// سحب أثناء الإيقاف لا يشغّل قسرًا؛ نقر صريح بلا حركة يشغّل
vid.pause();vid.currentTime=2;
dual._h.pointerdown(scrubEvent(300));
winHandlers.pointermove({clientX:200});
winHandlers.pointerup({clientX:200});
assert(Math.abs(vid.currentTime-3)<0.01);
assert(vid.paused,'سحب من إيقاف يبقى متوقفًا');
dual._h.pointerdown(scrubEvent(300));
winHandlers.pointerup({clientX:300});
assert(Math.abs(vid.currentTime-2)<0.01);
assert(!vid.paused,'نقر صريح يشغّل من الموضع');
console.log('SCRUB_RESUME_OK');
// مفاتيح: مسافة، أسهم فريم (RTL يسار=لاحقًا) وShift=ثانية، Home/End
function key(k,shift,alt,code){docHandlers.keydown({key:k,
 code:code||k,shiftKey:!!shift,altKey:!!alt,
 target:{tagName:'BODY'},preventDefault:function(){}})}
key(' ');assert(vid.paused,'space pause');
key(' ');assert(!vid.paused,'space play');
key('ArrowLeft');
assert(Math.abs(vid.currentTime-(2+1/24))<0.001,
 'ArrowLeft فريم => '+vid.currentTime);
assert(vid.paused,'خطوة فريم توقف التشغيل');
key('ArrowRight');assert(Math.abs(vid.currentTime-2)<0.001);
key('ArrowLeft',true);
assert(Math.abs(vid.currentTime-3)<0.001,'Shift+يسار=ثانية');
key('ArrowRight',true);assert(Math.abs(vid.currentTime-2)<0.001);
key('Home');assert(Math.abs(vid.currentTime-0)<0.001,'Home');
key('End');assert(Math.abs(vid.currentTime-3.95)<0.001,'End');
vid.currentTime=2;
console.log('KEYS_OK');
// J/K/L shuttle (بـe.code كلوحة عربية): سرعات واتجاه عكسي وK إيقاف
key('ل',false,false,'KeyL');
assert.strictEqual(window.__syncState().shuttleRate,1);
assert(!vid.paused&&vid.playbackRate===1,'L تشغيل 1x');
key('ل',false,false,'KeyL');
assert.strictEqual(vid.playbackRate,2,'L ثانية 2x');
key('ل',false,false,'KeyL');assert.strictEqual(vid.playbackRate,4);
key('ن',false,false,'KeyK');
assert(vid.paused&&vid.playbackRate===1
 &&window.__syncState().shuttleRate===0,'K إيقاف وإعادة سرعة');
key('ت',false,false,'KeyJ');
assert.strictEqual(window.__syncState().shuttleRate,-1);
assert(vid.paused,'J عكسي بلا تشغيل أمامي');
var beforeRev=vid.currentTime;rafCb(100000);
assert(vid.currentTime<beforeRev
 &&vid.currentTime>=beforeRev-0.11,
 'J يرجع بالزمن '+beforeRev+'->'+vid.currentTime);
key('ت',false,false,'KeyJ');
assert.strictEqual(window.__syncState().shuttleRate,-2);
key('ل',false,false,'KeyL');
assert.strictEqual(window.__syncState().shuttleRate,1);
assert(!vid.paused,'L من عكسي يبدأ أمامي 1x');
key('ن',false,false,'KeyK');
console.log('SHUTTLE_OK');
// حلقة I/O: التفاف عند out ومسح Alt+O يوقفه
vid.currentTime=1;key('ه',false,false,'KeyI');
vid.currentTime=3;key('خ',false,false,'KeyO');
assert.strictEqual(window.__syncState().loopIn,1);
assert.strictEqual(window.__syncState().loopOut,3);
vid.currentTime=3.05;vid.paused=false;rafCb();
assert(Math.abs(vid.currentTime-1)<0.01,
 'loop wrap => '+vid.currentTime);
assert(!vid.paused,'الحلقة تكمل تشغيلًا');
key('خ',false,true,'KeyO');
assert.strictEqual(window.__syncState().loopOut,null,'Alt+O مسح');
vid.currentTime=3.5;rafCb();
assert(Math.abs(vid.currentTime-3.5)<0.01,'بلا حلقة لا التفاف');
key('ه',false,true,'KeyI');
assert.strictEqual(window.__syncState().loopIn,null,'Alt+I مسح');
console.log('LOOP_OK');
// متابعة تمرير: مؤشر خارج عرض التفصيلي يمرّره، F توقفها
detailBox.scrollLeft=0;vid.currentTime=0.1;vid.paused=false;rafCb();
assert(detailBox.scrollLeft>0,'follow scroll '+detailBox.scrollLeft);
var sl=detailBox.scrollLeft;
key('ب',false,false,'KeyF');
assert.strictEqual(window.__syncState().followOn,false);
detailBox.scrollLeft=0;rafCb();
assert.strictEqual(detailBox.scrollLeft,0,'F أوقفت المتابعة');
key('ب',false,false,'KeyF');
assert.strictEqual(window.__syncState().followOn,true);
console.log('FOLLOW_OK');
// لا انحراف: seek أثناء التشغيل يهبط بعيدًا عن الهدف فالمؤشر
// والتايم كود يتبعان موضع الهبوط الفعلي عند seeked
window.seek(2);assert(!vid.paused);
vid.currentTime=2.2;vid._h.seeked();
assert.strictEqual(ph.style.left,'280px',ph.style.left);
assert.strictEqual(tcEl.textContent,'00:00:02:04',tcEl.textContent);
console.log('NO_DRIFT_OK');
// أزرار النقل عبر تفويض النقر
function clickBtn(id){docHandlers.click({
 target:{closest:function(){return {id:id}}},
 stopPropagation:function(){},preventDefault:function(){}})}
clickBtn('rzStart');assert(Math.abs(vid.currentTime-0)<0.01);
clickBtn('rzFwd');assert(Math.abs(vid.currentTime-4)<0.01
 ||vid.currentTime>3.9,'fwd clamp');
clickBtn('rzBack');assert(vid.currentTime<0.01,'back clamp 0');
clickBtn('rzPlay');assert(vid.paused,'rzPlay pause');
clickBtn('rzFollow');
assert.strictEqual(window.__syncState().followOn,false,'زر متابعة');
clickBtn('rzFollow');
assert.strictEqual(window.__syncState().followOn,true);
console.log('TRANSPORT_OK');
// النهاية: ended يقف عند آخر التايملاين بلا قفز للبداية
vid.currentTime=4;vid.paused=true;vid.ended=true;
vid._h.ended();
assert.strictEqual(ph.style.left,'100px',ph.style.left);
assert.strictEqual(tcEl.textContent,'00:00:04:00');
assert.strictEqual(pb.textContent,'▶');
console.log('ENDED_OK');
"""


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    html = prog.HTML

    # --- بنية المزامنة في HTML الخادم
    check("وحدة __TIMELINE_SYNC__ + منطق نقي قبل DOM",
          "__TIMELINE_SYNC__" in html
          and "TimelineSyncLogic" in html
          and "timeFromX" in html and "leftPxFromTime" in html)
    check("rAF loop + seek مخفّف (seeking/pending/fastSeek)",
          "requestAnimationFrame(loop)" in html
          and "vid.seeking" in html and "pending" in html
          and "fastSeek" in html)
    check("scrubbing pointerdown/move/up على dualTl + كتم click بعده",
          "scrubbing" in html and "pointermove" in html
          and "suppressClickUntil" in html
          and "setPointerCapture" in html)
    check("تمييز الكليب الحالي .now في التفصيلي وOverview",
          ".clip.now" in html and ".ovClip.now" in html
          and "clipsAt" in html)
    check("مسافة/أسهم فريم/Home/End + أزرار نقل مُلجمة",
          "ArrowLeft" in html and "frameStep" in html
          and "togglePlay" in html and "rzStart" in html)
    check("J/K/L shuttle + حلقة I/O + متابعة تمرير + meter مزامن",
          "shuttleNext" in html and "loopWrap" in html
          and "followDelta" in html and "meterAt" in html
          and "syncLoopRegion" in html and "rzFollow" in html
          and "resumeAfterScrub" in html and "KeyL" in html)
    check("ended يقف عند النهاية + نقر كليب لموضع النقر",
          "addEventListener('ended'" in html
          and "window.__playT:c.start" in html)
    check("Glass 3D + تايملاين مزدوج باقيان",
          "__GLASS_3D_MOTION__" in html
          and 'id="tlOverview"' in html and 'id="tlDetail"' in html
          and html.count('id="playhead"') == 1)

    # --- node --check لكل سكربتات HTML
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    bad = []
    for i, js in enumerate(scripts):
        p = os.path.join(TMP, f"s{i}.js")
        open(p, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", p],
                           capture_output=True, text=True)
        if r.returncode != 0:
            bad.append((i, r.stderr[:200]))
    check(f"node --check لكل السكربتات ({len(scripts)})",
          not bad, str(bad))

    # --- محاكاة DOM: تشغيل سكربت المزامنة الحقيقي
    m = re.search(r"<script>\n/\* __TIMELINE_SYNC__.*?</script>",
                  html, re.S)
    check("استخراج سكربت المزامنة للمحاكاة", bool(m))
    if m:
        sync_js = m.group(0)[len("<script>"):-len("</script>")]
        harness = HARNESS.replace("/* __SYNC_JS_HERE__ */", sync_js)
        p = os.path.join(TMP, "harness.js")
        open(p, "w", encoding="utf-8").write(harness)
        r = subprocess.run(["node", p], capture_output=True, text=True)
        print(r.stdout.strip())
        if r.returncode != 0:
            print(r.stderr[-1500:])
        for tag in ("LOGIC_OK", "VIDEO_TO_TIMELINE_OK",
                    "SCRUB_TO_VIDEO_OK", "SCRUB_RESUME_OK", "KEYS_OK",
                    "SHUTTLE_OK", "LOOP_OK", "FOLLOW_OK",
                    "NO_DRIFT_OK", "TRANSPORT_OK", "ENDED_OK"):
            check(f"محاكاة node: {tag}", tag in r.stdout)

    # --- الملف المصدّر نفسه: فيديو مضمّن + مزامنة بلا خادم
    out = os.path.join(TMP, "واجهة.html")
    r = prog.export_ui_html(out)
    print("export:", json.dumps(r, ensure_ascii=False))
    exp = open(out, encoding="utf-8").read()
    check("المصدّر: تقرير فيديو مضمّن",
          r.get("video", {}).get("embedded") is True
          and r["video"]["bytes"] > 10000, str(r.get("video")))
    mv = re.search(r"window\.__EMBEDDED_VIDEO__="
                   r"\"data:video/mp4;base64,([A-Za-z0-9+/=]+)\"", exp)
    check("المصدّر: data URI فيديو داخل الملف", bool(mv))
    if mv:
        raw = base64.b64decode(mv.group(1))
        check("المصدّر: بايتات MP4 حقيقية (ftyp)",
              b"ftyp" in raw[:16] and len(raw) > 10000,
              f"len={len(raw)} head={raw[:16]!r}")
        vp = os.path.join(TMP, "embedded.mp4")
        open(vp, "wb").write(raw)
        pr = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration", "-of", "csv=p=0", vp],
            capture_output=True, text=True)
        dur = float(pr.stdout.strip() or 0)
        check("المصدّر: مدة الفيديو المضمّن ≈ مدة التايملاين (4ث)",
              3.5 < dur < 4.5, f"dur={dur}")
    check("المصدّر: منطق المزامنة + تحميل الفيديو المضمّن بلا خادم",
          "__TIMELINE_SYNC__" in exp
          and "__EMBEDDED_VIDEO__" in exp
          and "_pv.src=window.__EMBEDDED_VIDEO__" in exp
          and "shuttleNext" in exp and "followDelta" in exp
          and "__EMBEDDED_WAVE__" in exp)
    check("المصدّر: Glass 3D + مزدوج ممتلئ باقيان",
          "__GLASS_3D_MOTION__" in exp
          and exp.count("data-static-overview-clip") >= 3
          and exp.count("data-static-detail-clip") >= 5)

    print(f"\nالنتيجة: {passed} ناجح / {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
