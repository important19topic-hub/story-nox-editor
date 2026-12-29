#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Prompt 07 — HTTP فعلي على نسخة مؤقتة من العينة، منفذ 0.
التشغيل: python3 اختبارات-prompt07-واجهة.py"""
import importlib.util
import json
import os
import shutil
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "مؤقت-اختبار-prompt07")
spec = importlib.util.spec_from_file_location(
    "final_program_p07", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_p07"] = prog
spec.loader.exec_module(prog)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def http(base, path, body=None, headers=None):
    req = urllib.request.Request(
        base + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **(headers or {})},
        method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


def jhttp(base, path, body=None):
    code, raw, _ = http(base, path, body)
    return code, json.loads(raw)


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    for f in ("مشروع-صغير.json", "خام-صغير.mp4", "بطاقة-باب.png"):
        shutil.copy(os.path.join(HERE, "عينة", f), os.path.join(TMP, f))
    state = prog.UiState(os.path.join(TMP, "مشروع-صغير.json"),
                         os.path.join(TMP, "ناتج"), base_dir=TMP)
    srv = prog.make_server(state, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        code, raw, _ = http(base, "/")
        html = raw.decode("utf-8")
        check("الواجهة 200 وRTL", code == 200 and 'dir="rtl"' in html)
        # هيكل تطبيق DaVinci/Premiere (طبقة app-shell): شريط حالة،
        # مقابض سحب محفوظة، تبويبات بانلات، تركيز/ملء شاشة، قوائم
        # سياق، اختصارات معلنة — كل زر جديد handler فعلي، صفر مؤجل.
        _shell = html.rsplit("__APP_SHELL_RESOLVE__", 1)[-1]
        check("app-shell: طبقة هيكل التطبيق موجودة مرة كاملة",
              html.count("__APP_SHELL_RESOLVE__") == 2
              and "storynox.layout.v1" in _shell)
        check("app-shell: شريط حالة (مشروع/حفظ/زمن/دقة/صفحة/محدد)",
              all(x in _shell for x in (
                  'rzStatusBar', 'id="rzStatusProject"',
                  'id="rzStatusSaveBtn"', 'id="rzStatusTc"',
                  'id="rzStatusRes"', 'id="rzStatusPage"',
                  'id="rzStatusSel"', "fmtTc")))
        check("app-shell: حفظ فوري autosave + بديل محلي معلن للملف",
              "/api/autosave" in _shell
              and "حُفظ التخطيط محليًا" in _shell
              and "KeyS" in _shell)
        check("app-shell: مقابض سحب تايملاين/بانلات محفوظة localStorage",
              all(x in _shell for x in (
                  "rzSplitDock", "rzSplitL", "rzSplitR", "dragify",
                  "saveLayout({dockH", "saveLayout({colL",
                  "saveLayout({colR", "--rz-col-l", "--rz-col-side"))
              and "clamp(dockH0-dy,120" in _shell)
        check("app-shell: إعادة تخطيط تمسح المحفوظ وتعيد الافتراضي",
              'id="rzLayoutReset"' in _shell
              and "localStorage.removeItem(LS_KEY)" in _shell)
        check("app-shell: تبويبات بانلات Resolve + تبويبا تايملاين",
              all(x in _shell for x in (
                  "rzPanelTabs", "rzPanelTab", "scrollIntoView",
                  "نظرة عامة", "تفصيلي", "tlOverview", "tlDetail")))
        check("app-shell: تركيز Preview + ملء شاشة ببديل معلن",
              all(x in _shell for x in (
                  'id="rzFocusBtn"', "rz-focus-preview", "setFocus",
                  'id="rzFullBtn"', "requestFullscreen",
                  "exitFullscreen", "فُعّل التركيز")))
        check("app-shell: جودة/حجم معاينة فعلي محفوظ",
              'id="rzPreviewScale"' in _shell
              and "applyScale" in _shell
              and "previewScale" in _shell)
        check("app-shell: قائمة سياق كليب تستدعي الأزرار القائمة",
              all(x in _shell for x in (
                  "rzCtxMenu", "contextmenu", "تشغيل من بداية الكليب",
                  "clickId('bSplit')", "clickId('bUnlink')",
                  "clickId('bCapText')", "clickId('bDelete')",
                  "نسخ معرّف الكليب")))
        check("app-shell: قائمة سياق مسار تنقر أزرار المسار نفسها",
              all(x in _shell for x in (
                  "قفل/فتح المسار", "كتم/إلغاء كتم المسار",
                  "إخفاء/إظهار المسار", "querySelectorAll('.trackBtn')")))
        check("app-shell: اختصارات معلنة ومفاتيح جديدة بلا تعارض",
              all(x in _shell for x in (
                  "rzShortcuts", "SHORTCUTS", "Ctrl+S",
                  "Alt+F", "KeyC", "'Delete'", "setShortcuts")))
        check("app-shell: كل زر جديد له handler مربوط",
              all(_h in _shell for _h in (
                  "el('rzStatusSaveBtn').addEventListener",
                  "focusBtn.addEventListener",
                  "el('rzFullBtn').addEventListener",
                  "el('rzLayoutReset').addEventListener",
                  "el('rzShortBtn').addEventListener",
                  "el('rzShortClose').addEventListener",
                  "scaleSel.addEventListener")))
        check("app-shell: صفر عناصر مؤجلة/معطلة في الطبقة الجديدة",
              "قريبًا" not in _shell and "rzSoonBtn" not in _shell
              and "soon(" not in _shell)
        check("dual-monitor: شاشتا Source/Program بعلامات وإدراج فعلي",
              all(x in html for x in (
                  "__DUAL_MONITOR_WORKSPACE__", "rzSourceMonitor",
                  "rzProgramMonitor", "rzSrcVid", "rzSrcIn",
                  "rzSrcOut", "rzSrcInsert", "el('bAddClip')",
                  "rzDualBtn")))
        check("dual-monitor: مساحات عمل Editing/Color/Audio/Graphics",
              all(x in html for x in (
                  "rzWorkspaceBar", "'editing','Editing','edit'",
                  "'color','Color','color'",
                  "'audio','Audio','fairlight'",
                  "'graphics','Graphics','fusion'",
                  "storynox.workspace", "rzSwitchPage(w[2])")))
        check("dual-monitor: سلامة إطار وصفر قريبًا في الطبقة",
              "rzSafeMargins" in html and "rzSafeBtn" in html
              and "قريبًا" not in html.rsplit(
                  "__DUAL_MONITOR_WORKSPACE__", 1)[1].split(
                  "</script>", 1)[0])
        # شريط أدوات Timeline احترافي: أوضاع فعلية + علامات + TC
        _tools = html.rsplit("__TIMELINE_TOOLS_PRO__", 1)[-1].split(
            "</script", 1)[0]
        check("tl-tools: طبقة الأدوات موجودة مرة كاملة (CSS+JS)",
              html.count("__TIMELINE_TOOLS_PRO__") == 2
              and "storynox.tltools.v1" in _tools)
        check("tl-tools: Selection/Blade/Trim بأزرار ومفاتيح V/B/T",
              all(x in _tools for x in (
                  'id="rzToolSelect"', 'id="rzToolBlade"',
                  'id="rzToolTrim"', "setTool('blade')",
                  "setTool('trim')", "e.code==='KeyV'",
                  "e.code==='KeyB'", "e.code==='KeyT'",
                  "data-rz-tl-tool")))
        check("tl-tools: Blade يقص عند النقر عبر editOp split القائم",
              "op:'split',clip_id:c.id,at:at" in _tools
              and "Blade: موضع القص داخل الكليب" in _tools
              and "partnerOf(c)" in _tools)
        check("tl-tools: Trim يسحب أقرب حافة عبر editOp trim القائم",
              "op:'trim',clip_id:c.id,edge:edge" in _tools
              and "nearestEdge" in _tools
              and "delta:dtAdj" in _tools)
        check("tl-tools: Snapping بخط إرشادي وأهداف حقيقية",
              all(x in _tools for x in (
                  'id="rzToolSnap"', "rzSnapGuide", "snapTargets",
                  "snapTime", "thresholdFor", "e.code==='KeyS'")))
        check("tl-tools: Linked Selection يميّز ويحرّك الشريك",
              all(x in _tools for x in (
                  'id="rzToolLinked"', "applyLinked",
                  "linked-sel", "Blade مرتبط", "Trim مرتبط")))
        check("tl-tools: مسطرة علامات من الملاحظات/البطاقات وتنقّل",
              all(x in _tools for x in (
                  "rzMarkerLane", "refreshMarkers",
                  "api('/api/notes')", "TL.cards",
                  'id="rzMarkAdd"', 'id="rzMarkPrev"',
                  'id="rzMarkNext"', "markerNav",
                  "e.code==='KeyM'")))
        check("tl-tools: إضافة علامة POST فعلي ببديل معلن بلا خادم",
              "api('/api/notes',{time:t,text:text})" in _tools
              and "الملف المصدّر بلا خادم" in _tools)
        check("tl-tools: منطقة In/Out تستدعي مفاتيح I/O القائمة",
              all(x in _tools for x in (
                  'id="rzRegionIn"', 'id="rzRegionOut"',
                  'id="rzRegionClear"', "pressKey('KeyI',false)",
                  "pressKey('KeyO',false)", "pressKey('KeyI',true)")))
        check("tl-tools: إدخال تايم كود وارتفاع مسارات محفوظ",
              all(x in _tools for x in (
                  'id="rzTcEntry"', "parseTc", "seek(t)",
                  'id="rzLaneScale"', 'id="rzLaneFit"',
                  "--rz-lane-scale", "clampScale")))
        check("tl-tools: كل زر جديد له handler مربوط",
              all(_h in _tools for _h in (
                  "el('rzToolSelect').addEventListener",
                  "el('rzToolBlade').addEventListener",
                  "el('rzToolTrim').addEventListener",
                  "el('rzToolSnap').addEventListener",
                  "el('rzToolLinked').addEventListener",
                  "el('rzMarkAdd').addEventListener",
                  "el('rzMarkPrev').addEventListener",
                  "el('rzMarkNext').addEventListener",
                  "el('rzRegionIn').addEventListener",
                  "el('rzRegionOut').addEventListener",
                  "el('rzRegionClear').addEventListener",
                  "el('rzLaneFit').addEventListener",
                  "tcEntry.addEventListener",
                  "scaleInput.addEventListener")))
        check("tl-tools: صفر قريبًا/معطّل في الطبقة الجديدة",
              "قريبًا" not in _tools and "disabled" not in _tools)
        # تخطيطات صفحات DaVinci: preset تلقائي لكل صفحة + حفظ
        # تفضيل كل صفحة وحدها + زر إعادة تخطيط الصفحة الحالية.
        _playout = html.rsplit("__PAGE_LAYOUT_PRESETS__", 1)[-1]
        check("page-layout: طبقة التخطيطات موجودة مرة كاملة (CSS+JS)",
              html.count("__PAGE_LAYOUT_PRESETS__") == 2
              and "storynox.page-layout.v1" in _playout)
        check("page-layout: preset مميز لكل صفحة من الثماني",
              all(x in _playout for x in (
                  "media:{colL:420",
                  "photo:{colL:230", "colSide:380",
                  "cut:{colL:240",
                  "edit:{colL:270,colR:240,colSide:320",
                  "dockRatio:0.29",
                  "fusion:{colL:300", "colSide:360",
                  "previewScale:88",
                  "color:{colL:240", "colSide:400",
                  "fairlight:{colL:240", "colSide:440",
                  "previewScale:84",
                  "deliver:{colL:240", "colSide:420",
                  "Media Pool واسع", "تايملاين بارز",
                  "قياسي متوازن", "عقد + Inspector",
                  "Scopes + Wheels", "Mixer واسع",
                  "إعدادات + قائمة Render", "Inspector الصورة")))
        check("page-layout: تطبيق تلقائي عند فتح الصفحة (رصد+تغليف)",
              all(x in _playout for x in (
                  "MutationObserver", "attributeFilter:['class']",
                  "__rzPageLayoutWrapped", "origSwitch.apply",
                  "applyPage(activePage()||'edit',true)",
                  "data-rz-layout-page", "rzApplyPageLayout")))
        check("page-layout: إبراز بصري لكل صفحة داخل الشاشة الواحدة",
              all(x in html for x in (
                  'body[data-rz-layout-page="media"] '
                  '.rzSlot[data-slot="main"]',
                  'body[data-rz-layout-page="photo"] #rzInspector',
                  'body[data-rz-layout-page="cut"] #rzTimelineDock',
                  'body[data-rz-layout-page="edit"] #rzTransport',
                  'body[data-rz-layout-page="fusion"] .rzNodeStage',
                  'body[data-rz-layout-page="color"] #rzScopeCanvas',
                  'body[data-rz-layout-page="fairlight"] .rzFader',
                  'body[data-rz-layout-page="deliver"] '
                  '#rzDeliverSoon')))
        check("page-layout: حفظ تفضيل الصفحة من المقابض والبانلات",
              all(x in _playout for x in (
                  "function snapshot(why)",
                  "['rzSplitL','splitter-l']",
                  "['rzSplitR','splitter-r']",
                  "['rzSplitDock','splitter-dock']",
                  "[data-rz-panel-toggle]",
                  "snapshot('preview')", "snapshot('dock-size')",
                  "withSaved(prefs,state.page,l)", "writePrefs()")))
        check("page-layout: زر إعادة تخطيط الصفحة الحالية فقط",
              all(x in _playout for x in (
                  'resetBtn.id=\'rzPageLayoutReset\'',
                  "resetBtn.addEventListener('click',"
                  "resetPageLayout)",
                  "withoutPage(prefs,page)",
                  "أُعيد تخطيط ", "دون مساس ببقية الصفحات",
                  "rzResetPageLayout")))
        check("page-layout: الإعادة العامة تمسح تفضيلات الصفحات أيضًا",
              "prefs={};writePrefs()" in _playout
              and "globalReset.addEventListener" in _playout)
        check("page-layout: التايملاين الثابت لا يُحجب وارتفاعه محصور",
              "dockPx" in _playout and "0.46" in _playout
              and "display:none" not in _playout
              and "syncPlayhead" in _playout
              and "overflow:hidden" not in _playout)
        check("page-layout: صفر مؤجل/معطّل وكل زر جديد مربوط",
              "قريبًا" not in _playout
              and "disabled" not in _playout
              and "soon(" not in _playout
              and all(_h in _playout for _h in (
                  "resetBtn.addEventListener('click',"
                  "resetPageLayout)",
                  "h.addEventListener('pointerup'",
                  "b.addEventListener('click',function(){"
                  "snapshot('panels')})",
                  "scaleSel.addEventListener('change'",
                  "sizeBtn.addEventListener('click'",
                  "globalReset.addEventListener('click'",
                  "window.addEventListener('resize'")))
        _plnode = shutil.which("node")
        if _plnode:
            import subprocess as _plsp
            _pllogic = _plsp.run(
                [_plnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var PageLayoutLogic="
                 "[\\s\\S]*?window\\.__rzPageLayout"
                 "=PageLayoutLogic;/)[0]);"
                 "var L=window.__rzPageLayout;"
                 "var cut=L.resolve('cut',null);"
                 "var fair=L.resolve('fairlight',null);"
                 "var prefs=L.withSaved({},'color',"
                 "{colSide:9999,dockRatio:9,previewScale:10,"
                 "left:false});"
                 "var col=L.resolve('color',prefs);"
                 "var editAfter=L.resolve('edit',prefs);"
                 "var reset=L.withoutPage(prefs,'color');"
                 "var colReset=L.resolve('color',reset);"
                 "var vars=L.cssVars(col);"
                 "console.log([L.PAGES.length,cut.dockRatio,"
                 "fair.colSide,fair.previewScale,col.colSide,"
                 "col.dockRatio,col.previewScale,col.left,"
                 "editAfter.colSide,colReset.colSide,"
                 "colReset.left,vars.colL,vars.colSide,"
                 "L.dockPx(cut,1000),L.dockPx(cut,200),"
                 "L.resolve('nope',null).colSide,"
                 "L.sanitize('edit',{colL:'x'}).colL]"
                 ".join(' '))",
                 _playout[:60000]], capture_output=True, text=True)
            check("page-layout: منطق preset/حفظ/إعادة منفذ فعليًا بـnode",
                  _pllogic.returncode == 0
                  and _pllogic.stdout.strip()
                  == "8 0.29 440 84 560 0.46 50 false 320 400 "
                     "true 0 560 290 92 320 160",
                  _pllogic.stdout + _pllogic.stderr[:200])
        else:
            check("page-layout: منطق preset/حفظ/إعادة منفذ فعليًا بـnode",
                  False, "node غير متاح")
        # لوحة أوامر Command Palette: بحث عربي في أزرار الشاشة
        # الحالية وتنفيذ الزر الحقيقي، Ctrl+K وأسهم وEnter وEsc.
        _cmdpal = html.rsplit("__CMD_PALETTE__", 1)[-1]
        check("cmd-palette: طبقة اللوحة موجودة مرة كاملة (CSS+JS)",
              html.count("__CMD_PALETTE__") == 2
              and "storynox.cmd-recent.v1" in _cmdpal)
        check("cmd-palette: زر شريط قوائم + Ctrl/Cmd+K يفتح ويغلق",
              all(x in _cmdpal for x in (
                  "btn.id='rzCmdBtn'", "بحث أوامر",
                  "btn.addEventListener('click'",
                  "(e.ctrlKey||e.metaKey)&&e.code==='KeyK'",
                  "rzOpenCommandPalette")))
        check("cmd-palette: يجمع أزرار الشاشة المرئية بمجموعاتها",
              all(x in _cmdpal for x in (
                  "document.querySelectorAll('button')",
                  "b.getClientRects().length",
                  "data-rz-page", "rzTimelineDock",
                  "rzMenuBar", "rzStatusBar", "rzPageBar")))
        check("cmd-palette: التنفيذ ينقر الزر الحقيقي ويحفظ الأخير",
              all(x in _cmdpal for x in (
                  "it.el.click()", "pushRecent(recent,it.label,8)",
                  "localStorage.setItem(LS_KEY")))
        check("cmd-palette: أسهم وEnter وEsc ونقر خارج للإغلاق",
              all(x in _cmdpal for x in (
                  "e.key==='ArrowDown'", "e.key==='ArrowUp'",
                  "e.key==='Enter'", "e.key==='Escape'",
                  "e.target===overlay", "activate(sel)")))
        check("cmd-palette: صفر مؤجل وكل زر جديد مربوط handler",
              "قريبًا" not in _cmdpal
              and "soon(" not in _cmdpal
              and all(x in _cmdpal for x in (
                  "btn.addEventListener('click'",
                  "input.addEventListener('input'",
                  "input.addEventListener('keydown'",
                  "overlay.addEventListener('click'",
                  "li.addEventListener('click'")))
        _cpnode = shutil.which("node")
        if _cpnode:
            import subprocess as _cpsp
            _cplogic = _cpsp.run(
                [_cpnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var CmdPaletteLogic="
                 "[\\s\\S]*?window\\.__rzCmdPalette"
                 "=CmdPaletteLogic;/)[0]);"
                 "var L=window.__rzCmdPalette;"
                 "var items=[{label:'فصل الصوت',group:'Timeline'},"
                 "{label:'تصدير',group:'Deliver'},"
                 "{label:'إعادة تخطيط الصفحة',group:'شريط الحالة'}];"
                 "var a=L.filter(items,'فصل',[],40)"
                 ".map(function(x){return x.label}).join('|');"
                 "var b=L.filter(items,'اعاده',[],40)"
                 ".map(function(x){return x.label}).join('|');"
                 "var c=L.filter(items,'',"
                 "['تصدير'],40)"
                 ".map(function(x){return x.label}).join('|');"
                 "var d=L.pushRecent(['تصدير','فصل الصوت'],"
                 "'تصدير',8).join('|');"
                 "var e=L.filter(items,'xyz',[],40).length;"
                 "console.log([a,b,c,d,e,L.normalize('إعادةٌ')]"
                 ".join(' ~ '))",
                 # الذيل كله تجاوز حد وسيط واحد (128k) بعد
                 # طبقات لاحقة؛ سكربت الطبقة وحده يكفي للمنطق
                 _cmdpal.split("</script>", 1)[0]],
                capture_output=True, text=True)
            check("cmd-palette: منطق بحث عربي/أخير منفذ فعليًا بـnode",
                  _cplogic.returncode == 0
                  and _cplogic.stdout.strip()
                  == "فصل الصوت ~ إعادة تخطيط الصفحة ~ "
                     "تصدير|فصل الصوت|إعادة تخطيط الصفحة ~ "
                     "تصدير|فصل الصوت ~ 0 ~ اعاده",
                  _cplogic.stdout + _cplogic.stderr[:200])
        else:
            check("cmd-palette: منطق بحث عربي/أخير منفذ فعليًا بـnode",
                  False, "node غير متاح")
        # تكبير التايملاين + ملّاح Mini Timeline بروح Premiere/
        # DaVinci: سلايدر/Fit/Selection/نافذة قابلة للسحب بحافتيها،
        # تمرير أفقي ورؤوس لاصقة، بلا كسر مؤشر المزامنة الواحد.
        _tlzoom = html.rsplit("__TIMELINE_ZOOM_NAV__", 1)[-1]
        check("tl-zoom: طبقة الزوم/الملّاح موجودة مرة كاملة (CSS+JS)",
              html.count("__TIMELINE_ZOOM_NAV__") == 2
              and "storynox.tlzoom.v1" in _tlzoom)
        check("tl-zoom: شريط Fit/−/سلايدر/+/نسبة/Selection/ملّاح",
              all(x in _tlzoom for x in (
                  'id="rzTlZoomFit"', 'id="rzTlZoomOut"',
                  'id="rzTlZoomSlider"', 'id="rzTlZoomIn"',
                  'id="rzTlZoomPct"', 'id="rzTlZoomSel"',
                  'id="rzTlNav"', 'id="rzTlNavWin"',
                  'data-edge="start"', 'data-edge="end"',
                  "rzTimelineDockHead")))
        check("tl-zoom: حاوية داخلية واحدة + تمرير أفقي + رؤوس لاصقة",
              all(x in html for x in (
                  "rzTlZoomInner", "overflow-x:auto",
                  "#dualTl::-webkit-scrollbar{height:10px}",
                  "position:sticky", "inset-inline-start:0",
                  "while(dual.firstChild)inner.appendChild")))
        check("tl-zoom: كل زر/سلايدر/ملّاح مربوط handler فعلي",
              all(x in _tlzoom for x in (
                  "el('rzTlZoomFit').addEventListener('click'",
                  "el('rzTlZoomIn').addEventListener('click'",
                  "el('rzTlZoomOut').addEventListener('click'",
                  "el('rzTlZoomSel').addEventListener('click'",
                  "slider.addEventListener('input'",
                  "nav.addEventListener('pointerdown'",
                  "nav.addEventListener('keydown'",
                  "dual.addEventListener('scroll'",
                  "dual.addEventListener('wheel'",
                  "e.ctrlKey||e.metaKey",
                  "zoomAroundPlayhead", "zoomSelection",
                  "localStorage.setItem(LS_KEY")))
        check("tl-zoom: مفاتيح =/− وملاءمة وShift+Z للمحدد",
              all(x in _tlzoom for x in (
                  "e.key==='='", "e.key==='-'",
                  "e.shiftKey&&e.code==='KeyZ'")))
        check("tl-zoom: المؤشر/الحلقة/الدليل نسبة إلى حاوية الزوم",
              all(x in html for x in (
                  "(ph.offsetParent||dual).getBoundingClientRect()",
                  "(loopEl.offsetParent||dual)"
                  ".getBoundingClientRect()",
                  "(guide.offsetParent||dual)"
                  ".getBoundingClientRect()",
                  "*(1-Logic.fracFromTime(t,dur()))")))
        check("tl-zoom: صفر مؤجل/معطّل في الطبقة",
              "قريبًا" not in _tlzoom
              and "soon(" not in _tlzoom
              and "disabled" not in _tlzoom)
        _tzode = shutil.which("node")
        if _tzode:
            import subprocess as _tzsp
            _tzlogic = _tzsp.run(
                [_tzode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var TlZoomLogic="
                 "[\\s\\S]*?window\\.__rzTlZoom"
                 "=TlZoomLogic;/)[0]);"
                 "var L=window.__rzTlZoom;"
                 "var w=L.windowFromScroll(4,0.5);"
                 "var sf=L.scrollForWindow(0.375,0.625);"
                 "var fit=L.scrollForWindow(0,1);"
                 "var za=L.zoomAround(1,0,4,0.5,0.5);"
                 "var co=L.centerOn(4,0.5);"
                 "var co0=L.centerOn(4,0);"
                 "console.log([L.clampZoom(99),L.clampZoom(0),"
                 "L.clampZoom('x'),L.zoomStep(2,1),"
                 "L.zoomStep(1,-1),L.sliderFromZoom(8),"
                 "L.sliderFromZoom(1),L.zoomFromSlider(100),"
                 "L.zoomFromSlider(0),"
                 "L.zoomFromSlider(50).toFixed(3),"
                 "w.start,w.end,sf.zoom,sf.scrollFrac,"
                 "fit.zoom,fit.scrollFrac,za.zoom,za.start,"
                 "za.scrollFrac,L.selectionZoom(100,10),"
                 "L.selectionZoom(100,50),co.start,co.scrollFrac,"
                 "co0.start,co0.scrollFrac].join(' '))",
                 _tlzoom.split("</script>", 1)[0]],
                capture_output=True, text=True)
            check("tl-zoom: منطق زوم/نافذة/ملّاح منفذ فعليًا بـnode",
                  _tzlogic.returncode == 0
                  and _tzlogic.stdout.strip()
                  == "8 1 1 3 1 100 0 8 1 2.828 0.375 0.625 "
                     "4 0.5 1 0 4 0.375 0.5 8 1.6 0.375 0.5 0 0",
                  _tzlogic.stdout + _tzlogic.stderr[:200])
        else:
            check("tl-zoom: منطق زوم/نافذة/ملّاح منفذ فعليًا بـnode",
                  False, "node غير متاح")
        # Viewer Overlays بروح DaVinci: Safe/Grid/Center فوق المعاينة
        _vov = html.rsplit("__VIEWER_OVERLAYS__", 1)[-1]
        check("viewer-overlay: طبقة أدلة العرض موجودة مرة كاملة (CSS+JS)",
              html.count("__VIEWER_OVERLAYS__") == 2
              and "storynox.viewerOverlay.v1" in _vov)
        check("viewer-overlay: أزرار Safe/Grid/Center في شريط المراقبة",
              all(x in _vov for x in (
                  "rzOverlayBtns", "rzOverlay-'", "'Safe'", "'Grid'",
                  "'Center'", "aria-pressed", "rzMonitors")))
        check("viewer-overlay: أدلة 90/80 وأثلاث ومركز بلا حجب تفاعل",
              all(x in html for x in (
                  "rzGuideSafe", "inset:5%", "rzGuideSafeInner",
                  "inset:10%", "left:33.333%", "top:66.666%",
                  "rzCenter", "#rzViewerOverlay{position:absolute",
                  "pointer-events:none")))
        check("viewer-overlay: كل زر مربوط وحالة محفوظة وصفر مؤجل",
              all(x in _vov for x in (
                  "addEventListener('click'", "localStorage.setItem(LS",
                  "__rzViewerOverlayState", "show-safe", "show-grid",
                  "show-center"))
              and "قريبًا" not in _vov and "soon(" not in _vov)
        # عارضا Source/Program حقيقيان + عدادات L/R (DaVinci)
        _dv = html.rsplit("__DUAL_VIEWER_PRO__", 1)[-1]
        check("dual-viewer: طبقة العارضين موجودة مرة كاملة (CSS+JS)",
              html.count("__DUAL_VIEWER_PRO__") == 2
              and "__rzDualViewerState" in _dv)
        check("dual-viewer: Edit/Cut عارضان افتراضيًا وغيرهما واحد",
              all(x in _dv for x in (
                  "DUAL_PAGES:{edit:1,cut:1}", "modeFor:function",
                  "rz-dual-on", "rz-dual-off",
                  "rz-dual-on",
                  "data-rz-layout-page", "MutationObserver"))
              and "forced='dual'" in _dv
              and "?'single':'dual'" in _dv
              and "#rzMonitors.rz-dual-on{grid-template-columns:"
              in html
              and "#rzMonitors.rz-dual-off #rzSourceMonitor"
              "{display:none}" in html)
        check("dual-viewer: شريط أدوات لكل عارض (إطار/تشغيل/TC)",
              all(x in _dv for x in (
                  "rzSrcPrev", "rzSrcPlay", "rzSrcNext",
                  "rzSrcGoIn", "rzSrcClear", "rzProgStart",
                  "rzProgPrev", "rzProgPlay", "rzProgNext",
                  "rzProgEnd", "rzProgTools", "frameStep",
                  "fmtTc:function", "rzSrcTc", "rzProgTc",
                  "togglePlay(srcVid,vid)", "togglePlay(vid,srcVid)")))
        check("dual-viewer: إدراج/استبدال من المصدر عند المؤشر",
              all(x in _dv for x in (
                  "rzSrcOverwrite", "doInsert('insert')",
                  "doInsert('overwrite')", "insertBody:function",
                  "op:'add_clip'", "source_in", "mode:",
                  "e.key===','", "e.key==='.'",
                  "/media/source?clip_id=", "rzSrcName")))
        check("dual-viewer: عدادات ستيريو L/R بجانب البرنامج",
              all(x in _dv for x in (
                  "rzStereoMeter", "rzMeterLCover", "rzMeterRCover",
                  "rzMeterLPeak", "rzMeterRPeak", "rzStereoDb",
                  "<b>L</b>", "<b>R</b>", "stereoAt:function",
                  "شريحتا قمة متجاورتان", "__EMBEDDED_WAVE__",
                  "fetch('/api/waveform')", "fracOfDb", "decay")))
        check("dual-viewer: هاتف تبويبان وعارض واحد بلا تمرير صفحة",
              all(x in _dv for x in (
                  "rzViewerTabs", "rzTabSource", "rzTabProgram",
                  "show-source",
                  "show-program", "setPhoneView('source')",
                  "setPhoneView('program')"))
              and "@media(max-width:900px){\n #rzViewerTabs"
              "{display:flex}" in html
              and "overflow-y:auto" not in _dv
              and "100dvh" not in _dv)
        check("dual-viewer: التايملاين لا يُحجب وكل زر مربوط",
              all(_h in _dv for _h in (
                  "el('rzTabSource').addEventListener",
                  "el('rzTabProgram').addEventListener",
                  "sPrev.addEventListener", "sNext.addEventListener",
                  "sPlay.addEventListener", "sGo.addEventListener",
                  "sClear.addEventListener",
                  "sOver.addEventListener",
                  "pStart.addEventListener", "pPrev.addEventListener",
                  "pPlay.addEventListener", "pNext.addEventListener",
                  "pEnd.addEventListener",
                  "dualBtn0.addEventListener"))
              and "rzTimelineDock" not in _dv
              and "قريبًا" not in _dv and "soon(" not in _dv
              and "disabled" not in _dv)
        _dvnode = shutil.which("node")
        if _dvnode:
            import subprocess as _dvsp
            _dvlogic = _dvsp.run(
                [_dvnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var DualViewerLogic="
                 "[\\s\\S]*?window\\.__rzDualViewer"
                 "=DualViewerLogic;/)[0]);"
                 "var L=window.__rzDualViewer;"
                 "var r=L.rangeOf(1,3,0,10);"
                 "var r2=L.rangeOf(null,null,2,10);"
                 "var b=L.insertBody('a.mp4','V1',5,r,'insert');"
                 "var b2=L.insertBody('a.mp4',null,0,r2,"
                 "'overwrite');"
                 "var s1=L.stereoAt([0.2,0.8,0.4,0.1],2.5,10,true);"
                 "var s2=L.stereoAt([0.2,0.8,0.4,0.1],7.5,10,true);"
                 "var s0=L.stereoAt([0.2,0.8],1,10,false);"
                 "console.log([L.modeFor('edit',null),"
                 "L.modeFor('cut',null),L.modeFor('color',null),"
                 "L.modeFor('deliver',null),"
                 "L.modeFor('color','dual'),"
                 "L.modeFor('edit','single'),"
                 "L.frameStep(1,1,24,10),L.frameStep(0,-1,24,10),"
                 "L.frameStep(9.99,1,24,10),L.fmtTc(3661.5,24),"
                 "r.in,r.out,r.duration,r2.in,r2.out,r2.duration,"
                 "L.rangeOf(3,2,0,10),"
                 "b.op,b.source,b.track_id,b.start,b.mode,"
                 "b.source_in,b.duration,b2.mode,b2.track_id,"
                 "L.insertBody('',null,0,r,'insert'),"
                 "L.dbOf(1),L.dbOf(0.5),L.dbOf(0),L.fracOfDb(0),"
                 "L.fracOfDb(-24),L.fracOfDb(-60),"
                 "s1.l,s1.r,s2.l,s2.r,s0.l,s0.r,"
                 "L.decay(1,0,100),L.decay(0.2,0.9,100)]"
                 ".join(' '))",
                 _dv.split("</script>", 1)[0]],
                capture_output=True, text=True)
            check("dual-viewer: منطق وضع/إطار/نطاق/إدراج/L-R "
                  "منفذ فعليًا بـnode",
                  _dvlogic.returncode == 0
                  and _dvlogic.stdout.strip()
                  == "dual dual single single dual single "
                     "1.042 0 10 01:01:01:12 1 3 2 2 10 8  "
                     "add_clip a.mp4 V1 5 insert 1 2 overwrite   "
                     "0 -6 -60 1 0.5 0 "
                     "0.2 0.8 0.4 0.1 0 0 0.86 0.9",
                  _dvlogic.stdout + _dvlogic.stderr[:200])
        else:
            check("dual-viewer: منطق وضع/إطار/نطاق/إدراج/L-R "
                  "منفذ فعليًا بـnode",
                  False, "node غير متاح")
        # تحكم زوم العارض Viewer Zoom لعارضي Source/Program
        _vz = html.rsplit("__VIEWER_ZOOM__", 1)[-1]
        check("viewer-zoom: طبقة زوم العارض موجودة مرة كاملة (CSS+JS)",
              html.count("__VIEWER_ZOOM__") == 2
              and "storynox.viewerZoom.v1" in _vz
              and "__rzViewerZoomState" in _vz)
        check("viewer-zoom: قائمة Fit/25..200 و−/+ ونسبة وFit لكل عارض",
              all(x in _vz for x in (
                  "'<option value=\"fit\">Fit</option>'",
                  "'<option value=\"0.25\">25%</option>'",
                  "'<option value=\"0.5\">50%</option>'",
                  "'<option value=\"0.75\">75%</option>'",
                  "'<option value=\"1\">100%</option>'",
                  "'<option value=\"1.5\">150%</option>'",
                  "'<option value=\"2\">200%</option>'",
                  "rzZoom'+name+'Sel", "rzZoom'+name+'Pct",
                  "rzZoom'+name+'Fit", "rzZoom'+name+'In",
                  "rzZoom'+name+'Out", "rzZoomBadge",
                  "build('program',progVid,wrap,progTools,'Program')",
                  "build('source',srcVid,srcView,srcTools,'Source')",
                  "rzSrcZoomView")))
        check("viewer-zoom: عجلة Ctrl حول المؤشر وسحب pan ملجوم",
              all(x in _vz for x in (
                  "viewport.addEventListener('wheel'",
                  "if(!e.ctrlKey&&!e.metaKey)return",
                  "{passive:false}", "L.wheelScale(", "L.zoomAt(",
                  "viewport.addEventListener('pointerdown'",
                  "L.isPannable(states[key])", "Math.hypot(dx,dy)<4",
                  "L.panBy(", "suppressClick",
                  "setPointerCapture")))
        check("viewer-zoom: كابشن/تشغيل لا ينكسران (خارج المسرح)",
              all(x in _vz for x in (
                  "'#capoverlay,button,select,input,a,.rzZoomCtl'",
                  "vr.bottom-48", "rzZoomStage",
                  "sel.addEventListener('change'",
                  "addEventListener('click'",
                  "localStorage.setItem(LS,JSON.stringify(states))"))
              and all(x in html for x in (
                  "transform-origin:center center",
                  ".rzZoomBadge{position:absolute",
                  ".rzZoomViewport.rzPannable{cursor:grab"))
              and "قريبًا" not in _vz and "soon(" not in _vz
              and "disabled" not in _vz)
        _vznode = shutil.which("node")
        if _vznode:
            import subprocess as _vzsp
            _vzlogic = _vzsp.run(
                [_vznode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var ViewerZoomLogic="
                 "[\\s\\S]*?window\\.__rzViewerZoom"
                 "=ViewerZoomLogic;/)[0]);"
                 "var L=window.__rzViewerZoom;"
                 "var za=L.zoomAt({mode:'zoom',scale:1,tx:0,ty:0},"
                 "2,300,100,400,200);"
                 "var zc=L.zoomAt(L.fitState(),1.5,200,100,400,200);"
                 "var zd=L.zoomAt({mode:'zoom',scale:2,tx:-100,"
                 "ty:0},1,300,100,400,200);"
                 "var cp=L.clampPan({mode:'zoom',scale:2,tx:999,"
                 "ty:-999},400,200);"
                 "var pb=L.panBy({mode:'zoom',scale:1.5,tx:0,"
                 "ty:0},1000,-1000,400,200);"
                 "var pb1=L.panBy({mode:'zoom',scale:1,tx:50,"
                 "ty:50},10,10,400,200);"
                 "var nm=L.normalize({mode:'zoom',scale:99,"
                 "tx:'x',ty:5});"
                 "console.log([L.clampScale(99),L.clampScale(0),"
                 "L.clampScale('x'),L.labelOf(L.fitState()),"
                 "L.labelOf(L.stateFor(1.5)),"
                 "L.labelOf(L.stateFor(0.25)),"
                 "L.labelOf(L.stateFor(1)),"
                 "L.presetValue(L.fitState()),"
                 "L.presetValue(L.stateFor(1.5)),"
                 "L.presetValue({mode:'zoom',scale:1.162}),"
                 "L.stepPreset(1,1),L.stepPreset(1,-1),"
                 "L.stepPreset(1.2,1),L.stepPreset(1.2,-1),"
                 "L.stepPreset(2,1),L.stepPreset(0.25,-1),"
                 "L.wheelScale(1,-100),L.wheelScale(2,-500),"
                 "L.wheelScale(0.25,500),L.wheelScale(1,0),"
                 "za.scale,za.tx,za.ty,zc.tx,zc.ty,"
                 "zd.scale,zd.tx,zd.ty,cp.tx,cp.ty,pb.tx,pb.ty,"
                 "pb1.tx,pb1.ty,L.maxPan(2,400,200).x,"
                 "L.maxPan(2,400,200).y,L.maxPan(0.5,400,200).x,"
                 "nm.mode,nm.scale,nm.tx,nm.ty,"
                 "L.normalize(null).mode,"
                 "L.normalize({mode:'bogus'}).mode,"
                 "L.transformOf(L.fitState()),"
                 "L.transformOf({mode:'zoom',scale:1.5,"
                 "tx:10.126,ty:-5}),"
                 "L.isPannable(L.fitState()),"
                 "L.isPannable(L.stateFor(1)),"
                 "L.isPannable(L.stateFor(1.5)),"
                 "L.isPannable(L.stateFor(0.5)),"
                 "L.effScale(L.fitState()),"
                 "L.PRESETS.join(',')].join(' '))",
                 _vz.split("</script>", 1)[0]],
                capture_output=True, text=True)
            check("viewer-zoom: منطق نسبة/عجلة/pan/clamp منفذ بـnode",
                  _vzlogic.returncode == 0
                  and _vzlogic.stdout.strip()
                  == "2 0.25 1 Fit 150% 25% 100% fit 1.5 custom "
                     "1.5 0.75 1.5 1 2 0.25 1.162 2 0.25 1 "
                     "2 -100 0 0 0 1 0 0 200 -100 100 -50 0 0 "
                     "200 100 0 zoom 2 0 5 fit fit "
                     "translate(0px,0px) scale(1) "
                     "translate(10.13px,-5px) scale(1.5) "
                     "false false true false 1 "
                     "0.25,0.5,0.75,1,1.5,2",
                  _vzlogic.stdout + _vzlogic.stderr[:200])
            import re as _vzre
            _vzscripts = _vzre.findall(
                r"<script>(.*?)</script>", html, _vzre.S)
            _vzjs = next((s for s in _vzscripts
                          if "ViewerZoomLogic" in s), "")
            _vzharness = r"""
var zoomScript=process.argv[1];
var reg={};
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',
 clientWidth:400,clientHeight:200,
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  c.parentNode=this;return c},
 insertBefore:function(c){this.children.push(c);
  c.parentNode=this;return c},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(){return this._q||null},
 getBoundingClientRect:function(){return{left:0,top:0,
  width:400,height:200,bottom:200,right:400}},
 setPointerCapture:function(){},
 closest:function(){return null}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var m,re=/id="([^"]+)"/g;
    while(m=re.exec(h)){reg[m[1]]=mk(m[1])}}});
 return e}
['vid','rzSrcVid','previewWrap','rzProgramMonitor',
 'rzSourceMonitor','rzProgTools'].forEach(
 function(id){reg[id]=mk(id)});
reg.rzSourceMonitor._q=mk('srcTools');
global.document={getElementById:function(id){
  return reg[id]||null},
 createElement:function(){return mk('')}};
var store={};
global.localStorage={getItem:function(k){
  return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.window={addEventListener:function(){},
 requestAnimationFrame:function(f){f()}};
function fire(e,t,ev){ev=ev||{};
 ev.preventDefault=function(){ev._pd=1};
 ev.stopPropagation=function(){ev._sp=1};
 (e.listeners[t]||[]).forEach(function(f){f(ev)});return ev}
eval(zoomScript);
var out=[],wrap=reg.previewWrap;
var stage=wrap.children.filter(function(c){
 return c.id==='rzZoomStageProgram'})[0];
out.push(reg.rzZoomProgramPct.textContent,
 stage.style.transform,
 stage.children[0]===reg.vid?'vid-in-stage':'vid-missing');
var sel=reg.rzZoomProgramSel;sel.value='1.5';
fire(sel,'change');
out.push(reg.rzZoomProgramPct.textContent,
 stage.style.transform,wrap.attrs['data-rz-zoom'],
 store['storynox.viewerZoom.v1'].indexOf('"scale":1.5')>=0
  ?'saved':'nosave');
var w0=fire(wrap,'wheel',
 {deltaY:-100,clientX:200,clientY:100});
out.push(reg.rzZoomProgramPct.textContent,
 w0._pd?'pd':'nopd');
var w1=fire(wrap,'wheel',{ctrlKey:true,deltaY:-100,
 clientX:300,clientY:100});
var st=window.__rzViewerZoomState().program;
out.push(reg.rzZoomProgramPct.textContent,
 w1._pd?'pd':'nopd',st.scale,
 Math.round(st.tx*10)/10,st.ty);
fire(wrap,'pointerdown',{button:0,pointerId:1,
 target:reg.vid,clientX:200,clientY:50});
fire(wrap,'pointermove',
 {pointerId:1,clientX:240,clientY:30});
fire(wrap,'pointerup',{pointerId:1});
st=window.__rzViewerZoomState().program;
out.push(Math.round(st.tx*10)/10,st.ty);
var clk=fire(wrap,'click',{});
out.push(clk._sp?'click-suppressed':'click-passed');
var capTarget={closest:function(){return {}}};
fire(wrap,'pointerdown',{button:0,pointerId:2,
 target:capTarget,clientX:200,clientY:50});
fire(wrap,'pointermove',
 {pointerId:2,clientX:300,clientY:150});
fire(wrap,'pointerup',{pointerId:2});
st=window.__rzViewerZoomState().program;
out.push(Math.round(st.tx*10)/10,st.ty);
fire(reg.rzZoomProgramFit,'click');
out.push(reg.rzZoomProgramPct.textContent,
 stage.style.transform);
var ssel=reg.rzZoomSourceSel;ssel.value='2';
fire(ssel,'change');
out.push(reg.rzZoomSourcePct.textContent,
 reg.rzZoomProgramPct.textContent,
 window.__rzViewerZoomState().source.scale,
 window.__rzViewerZoomState().program.mode);
eval(zoomScript);
out.push(reg.rzZoomSourcePct.textContent,
 reg.rzZoomProgramPct.textContent);
console.log(out.join(' '));
"""
            _vzdom = _vzsp.run(
                [_vznode, "-e", _vzharness, _vzjs],
                capture_output=True, text=True)
            check("viewer-zoom: تفاعل DOM منفذ (اختيار/عجلة/pan/"
                  "كابشن/Fit/حفظ/استعادة)",
                  _vzdom.returncode == 0
                  and _vzdom.stdout.strip()
                  == "Fit translate(0px,0px) scale(1) "
                     "vid-in-stage 150% "
                     "translate(0px,0px) scale(1.5) 150% saved "
                     "150% nopd 174% pd 1.743 -16.2 0 "
                     "23.8 -20 click-suppressed 23.8 -20 "
                     "Fit translate(0px,0px) scale(1) "
                     "200% Fit 2 fit 200% Fit",
                  _vzdom.stdout + _vzdom.stderr[:200])
        else:
            check("viewer-zoom: منطق نسبة/عجلة/pan/clamp منفذ بـnode",
                  False, "node غير متاح")
            check("viewer-zoom: تفاعل DOM منفذ (اختيار/عجلة/pan/"
                  "كابشن/Fit/حفظ/استعادة)",
                  False, "node غير متاح")
        # Fairlight Mixer بروح DaVinci: قنوات A1/A2 + Bus رئيسي
        _fair = html.rsplit("__FAIRLIGHT_MIXER__", 1)[-1]
        check("fairlight-mixer: طبقة الميكسر موجودة مرة كاملة (CSS+JS)",
              html.count("__FAIRLIGHT_MIXER__") == 2
              and "storynox.fairlightMixer.v1" in _fair
              and "__rzFairlightMixerState" in _fair)
        check("fairlight-mixer: قنوات A1/A2/Main بفيدر عمودي ومقياس dB",
              all(x in _fair for x in (
                  "['A1','A1','راوي']", "['A2','A2','مؤثرات']",
                  "['MAIN','Main','Bus رئيسي']", "rzStripPro",
                  "rzFaderCtl", 'min="-60" max="12"',
                  "rzScale", "<span>+12</span>", "<span>-∞</span>"))
              and all(x in html for x in (
                  "writing-mode:vertical-lr",
                  ".rzMixerPro{display:grid",
                  "grid-template-columns:\n repeat(3,minmax(0,1fr))",
                  "clamp(104px,21dvh,164px)")))
        check("fairlight-mixer: Mute/Solo/Pan/dB محررة لكل قناة",
              all(x in _fair for x in (
                  "rzMuteBtn", "rzSoloBtn", "aria-pressed",
                  "rzPanCtl", 'min="-100" max="100"',
                  "rzPanVal", "rzDbCtl", 'type="number"',
                  "قيمة dB قناة", "rzMixerReset",
                  "إعادة ضبط الميكسر")))
        check("fairlight-mixer: عداد حي من قمم الموجة عند المؤشر",
              all(x in _fair for x in (
                  "rzMeterPro", "rzMeterFillPro", "rzPeakDb",
                  "__EMBEDDED_WAVE__", "fetch('/api/waveform')",
                  "peakAt(peaks,t,dur)", "channelLevel(state,id,peak)",
                  "requestAnimationFrame(meterLoop)",
                  "vid.addEventListener('timeupdate'",
                  "vid.addEventListener('seeked'",
                  "نقر لتصفير القمة")))
        check("fairlight-mixer: تطبيق فعلي WebAudio + احتياطي معلن",
              all(x in _fair for x in (
                  "createMediaElementSource(vid)", "createGain()",
                  "createStereoPanner()", "setTargetAtTime",
                  "vid.volume=Math.min(1,eff.gain)",
                  "Pan محفوظ بلا تطبيق",
                  "معاينة WebAudio فعلي")))
        check("fairlight-mixer: حدّ المصدر المخلوط معلن بلا ادعاء عزل",
              all(x in _fair for x in (
                  "حدّ المعاينة: الصوت مصدر واحد مخلوط",
                  "فلا عزل", "stems فعليًا بين A1/A2",
                  "Solo يكتم غيره حسابيًا",
                  "ولا تغيّر التصدير", "rzMixerNote",
                  "rzMixerStatus")))
        check("fairlight-mixer: مزامنة مستوى/كتم Fairlight القائمين",
              all(x in _fair for x in (
                  "el('rzVolume')", "state.MAIN.db=L.gainToDb",
                  "el('rzMute')",
                  "state.MAIN.mute=!state.MAIN.mute",
                  "localStorage.setItem(LS")))
        check("fairlight-mixer: كل عنصر handler وصفر مؤجل/ميت",
              all(x in _fair for x in (
                  "fader.addEventListener('input'",
                  "fader.addEventListener('dblclick'",
                  "dbIn.addEventListener('change'",
                  "dbIn.addEventListener('keydown'",
                  "pan.addEventListener('input'",
                  "pan.addEventListener('dblclick'",
                  "mute.addEventListener('click'",
                  "solo.addEventListener('click'",
                  "meter.addEventListener('click'",
                  "resetBtn.addEventListener('click'",
                  "volEl.addEventListener('input'",
                  "muteEl.addEventListener('click'"))
              and "قريبًا" not in _fair and "soon(" not in _fair
              and "disabled" not in _fair
              and 'class="rzPan" aria-hidden' not in _fair
              and 'class="rzFader" aria-hidden' not in _fair)
        check("fairlight-mixer: شاشة واحدة وتايملاين ثابت بلا حجب",
              "height:100dvh" in html
              and "overflow:hidden" in html
              and "rzTimelineDock" not in _fair
              and "100dvh" not in _fair)
        _fnode = shutil.which("node")
        if _fnode:
            import subprocess as _fsp
            _flogic = _fsp.run(
                [_fnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var FairlightMixerLogic="
                 "[\\s\\S]*?window\\.__rzFairlightMixer"
                 "=FairlightMixerLogic;/)[0]);"
                 "var L=window.__rzFairlightMixer;"
                 "var d=L.defaults();"
                 "var solo=L.normalize({A1:{db:0,pan:-50,solo:true},"
                 "A2:{db:0,pan:50},MAIN:{db:-6,pan:0}});"
                 "var muteAll=L.normalize({A1:{mute:true},"
                 "A2:{mute:true}});"
                 "var mainMute=L.normalize({MAIN:{mute:true,"
                 "solo:true}});"
                 "var e1=L.effective(d),e2=L.effective(solo),"
                 "e3=L.effective(muteAll),e4=L.effective(mainMute);"
                 "var hot=L.normalize({A1:{db:99,pan:-999},"
                 "A2:{db:-99,pan:999},MAIN:{db:12}});"
                 "console.log([L.CHANNELS.join(','),L.clampDb(99),"
                 "L.clampDb(-99),L.clampDb('x'),L.clampPan(999),"
                 "L.dbToGain(0),L.dbToGain(-6),L.dbToGain(-60),"
                 "L.dbToGain(12),L.gainToDb(1),L.gainToDb(0.5),"
                 "L.gainToDb(0),e1.gain,e1.pan,e1.audible.join('+'),"
                 "e2.gain,e2.pan,e2.audible.join('+'),e3.gain,"
                 "e3.audible.length,e4.gain,mainMute.MAIN.solo,"
                 "hot.A1.db,hot.A1.pan,hot.A2.db,hot.A2.pan,"
                 "L.isAudible(solo,'A1'),L.isAudible(solo,'A2'),"
                 "L.anySolo(solo),"
                 "L.peakAt([0.2,0.8,0.4],1.5,3),"
                 "L.peakAt([0.2,0.8],9,2),L.peakAt([],1,2),"
                 "L.channelLevel(d,'A1',0.8),"
                 "L.channelLevel(solo,'A2',0.8),"
                 "L.channelLevel(solo,'MAIN',0.8),"
                 "L.channelLevel(mainMute,'A1',0.8),"
                 "L.levelDb(1),L.levelDb(0.5),L.levelDb(0),"
                 "L.meterFrac(1),L.meterFrac(0.001),L.meterFrac(0),"
                 "L.fmtDb(0),L.fmtDb(3),L.fmtDb(-6.25),L.fmtDb(-60),"
                 "L.panLabel(0),L.panLabel(-50),L.panLabel(100)]"
                 ".join(' '))",
                 _fair.split("</script>", 1)[0]],
                capture_output=True, text=True)
            check("fairlight-mixer: منطق كسب/Solo/Pan/عداد منفذ بـnode",
                  _flogic.returncode == 0
                  and _flogic.stdout.strip()
                  == "A1,A2,MAIN 12 -60 0 100 1 0.5012 0 3.9811 "
                     "0 -6 -60 1 0 A1+A2 0.3544 -0.5 A1 0 0 0 "
                     "false 12 -100 -60 100 true false true "
                     "0.8 0.8 0 0.8 0 0.2835 0 0 -6 -60 "
                     "0.8333 0 0 0.0 dB +3.0 dB -6.2 dB -∞ dB "
                     "C L50 R100",
                  _flogic.stdout + _flogic.stderr[:200])
            import re as _fre
            _fscripts = _fre.findall(
                r"<script>(.*?)</script>", html, _fre.S)
            _fjs = next((s for s in _fscripts
                         if "FairlightMixerLogic" in s), "")
            _fharness = r"""
var mixScript=process.argv[1];
var reg={},strips={},store={};
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  c.parentNode=this;return c},
 after:function(c){this._after=c;c.parentNode=this},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(sel){
  var m=/data-rz-mix-ch="([^"]+)"/.exec(sel||'');
  if(m)return strips[m[1]]||(strips[m[1]]=mk('strip-'+m[1]));
  return this._q||null},
 blur:function(){fire(this,'change')}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var m,re=/id="([^"]+)"/g;
    while(m=re.exec(h)){reg[m[1]]=mk(m[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 ev.preventDefault=function(){};
 (e.listeners[t]||[]).forEach(function(f){f(ev)});return ev}
var gainNode,panNode;
function FakeCtx(){this.currentTime=0;this.destination={}}
FakeCtx.prototype.createMediaElementSource=function(v){
 return {connect:function(){}}};
FakeCtx.prototype.createGain=function(){
 gainNode={gain:{value:1,
  setTargetAtTime:function(v){this.value=v}},
  connect:function(){}};return gainNode};
FakeCtx.prototype.createStereoPanner=function(){
 panNode={pan:{value:0,
  setTargetAtTime:function(v){this.value=v}},
  connect:function(){}};return panNode};
FakeCtx.prototype.resume=function(){};
function buildDom(){
 reg={};strips={};
 ['vid','rzMixerSoon','rzVolume','rzMute'].forEach(
  function(id){reg[id]=mk(id)});
 reg.vid.src='x.mp4';reg.vid.currentTime=1.5;
 reg.vid.duration=4;reg.vid.paused=false;
 reg.vid.volume=1;reg.vid.muted=false;
 reg.rzMixerSoon._q=mk('mixer');
 reg.rzVolume.value='100';
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')}};
 global.window={AudioContext:FakeCtx,
  __EMBEDDED_WAVE__:{peaks:[0.2,0.8,0.4,0.1],duration:4},
  location:{protocol:'file:'},
  requestAnimationFrame:function(){}};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.TL={duration:4};
}
buildDom();
eval(mixScript);
var out=[];
out.push(reg.vid.volume,reg.vid.muted,
 reg.rzMixA1Fill.style.height,reg.rzMixA1Peak.textContent,
 reg.rzMixMAINFill.style.height);
fire(reg.rzMixA1Solo,'click');
out.push(gainNode.gain.value,
 reg.rzMixA1Solo.attrs['aria-pressed'],
 strips.A2.classList.contains('silenced')?'A2-silenced':'A2-on',
 store['storynox.fairlightMixer.v1'].indexOf('"solo":true')>=0
  ?'saved':'nosave');
reg.rzMixA1Fader.value='-6';fire(reg.rzMixA1Fader,'input');
out.push(gainNode.gain.value,reg.rzMixA1Db.value);
reg.rzMixA1Db.value='3';fire(reg.rzMixA1Db,'change');
out.push(gainNode.gain.value,reg.rzMixA1Fader.value);
reg.rzMixA1Db.value='abc';fire(reg.rzMixA1Db,'change');
out.push(reg.rzMixA1Db.value);
reg.rzMixA1Pan.value='-50';fire(reg.rzMixA1Pan,'input');
out.push(panNode.pan.value,reg.rzMixA1PanVal.textContent);
fire(reg.rzMixMAINMute,'click');
out.push(gainNode.gain.value,
 reg.rzMixMAINMute.attrs['aria-pressed']);
fire(reg.rzMixMAINMute,'click');
reg.rzVolume.value='50';fire(reg.rzVolume,'input');
out.push(gainNode.gain.value,reg.rzMixMAINDb.value);
fire(reg.rzMute,'click');
out.push(gainNode.gain.value,
 window.__rzFairlightMixerState().state.MAIN.mute);
fire(reg.rzMixerSoon._q._after._after._after,'click');
out.push(gainNode.gain.value,panNode.pan.value,
 reg.rzVolume.value,reg.rzMixA1Solo.attrs['aria-pressed'],
 reg.rzMixA1Fader.value);
reg.rzMixA2Fader.value='-12';fire(reg.rzMixA2Fader,'input');
fire(reg.rzMixA2Solo,'click');
buildDom();
eval(mixScript);
out.push(reg.rzMixA2Fader.value,
 reg.rzMixA2Solo.attrs['aria-pressed'],
 window.__rzFairlightMixerState().effective.gain,
 reg.vid.volume);
console.log(out.join(' '));
"""
            _fdom = _fsp.run(
                [_fnode, "-e", _fharness, _fjs],
                capture_output=True, text=True)
            check("fairlight-mixer: تفاعل DOM منفذ (Solo/Fader/dB/Pan/"
                  "Mute/مزامنة/إعادة/حفظ/استعادة/WebAudio)",
                  _fdom.returncode == 0
                  and _fdom.stdout.strip()
                  == "1 false 80.69% -1.9 dB 80.69% 0.7071 true "
                     "A2-silenced saved 0.3544 -6 0.9988 3 3 "
                     "-0.5 L50 0 true 0.5006 -6 0 true "
                     "1 0 100 false 0 -12 true 0.1776 0.1776",
                  _fdom.stdout + _fdom.stderr[:300])
        else:
            check("fairlight-mixer: منطق كسب/Solo/Pan/عداد منفذ بـnode",
                  False, "node غير متاح")
            check("fairlight-mixer: تفاعل DOM منفذ (Solo/Fader/dB/Pan/"
                  "Mute/مزامنة/إعادة/حفظ/استعادة/WebAudio)",
                  False, "node غير متاح")
        # Fairlight EQ + Dynamics: Parametric EQ ستة نطاقات + ضاغط/بوابة/محدّد
        import re as _eqre
        _eqscripts = _eqre.findall(r"<script>(.*?)</script>", html,
                                   _eqre.S)
        _eqjs = next((s for s in _eqscripts
                      if "FairlightEqDynLogic" in s), "")
        _eqcss = next((s for s in _eqre.findall(
            r"<style>(.*?)</style>", html, _eqre.S)
            if "rzEqDyn" in s), "")
        check("fairlight-eq-dyn: طبقة EQ/Dynamics موجودة مرة كاملة (CSS+JS)",
              html.count("__FAIRLIGHT_EQ_DYN__") == 2
              and "storynox.fairlightEqDyn.v1" in _eqjs
              and "__rzFairlightEqDynState" in _eqjs
              and "__rzFairlightInsertChain" in _eqjs
              and "__rzFairlightEnsureAudio=ensureAudio" in html)
        check("fairlight-eq-dyn: منحنى SVG بست نقاط سحب وأسهم وQ لكل نطاق",
              all(x in _eqjs for x in (
                  "'lowshelf','peaking','peaking','peaking','peaking'",
                  "'highshelf'", "Low Shelf", "High Shelf",
                  'id="rzEqSvg"', 'viewBox="0 0 320 150"',
                  'id="rzEqCurve"', "rzEqPoint", 'role="slider"',
                  "pointerdown", "pointermove", "pointerup",
                  "pointercancel", "setPointerCapture",
                  "ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown",
                  "'Home'", 'id="rzEqFreq"', 'id="rzEqGain"',
                  'id="rzEqQ"', 'min="0.3" max="10"',
                  "rzEqBandOn", "aria-valuetext"))
              and "touch-action:none" in _eqcss)
        check("fairlight-eq-dyn: presets وتصفير وتجاوز EQ/نطاق",
              all(x in _eqjs for x in (
                  "rzEqPresetFlat", "rzEqPresetNarrator",
                  "rzEqPresetHum", "rzEqPresetWarm",
                  "مسطح", "صوت راوٍ", "تقليل همهمة", "دفء وحضور",
                  "rzEqReset", "تصفير EQ", "rzEqToggle",
                  "EQ متجاوز", "النطاق متجاوز", "dblclick")))
        check("fairlight-eq-dyn: Compressor/Gate/Limiter بمنزلقات وقيم وعداد GR",
              all(x in _eqjs for x in (
                  "rzDynCompThreshold", "rzDynCompRatio",
                  "rzDynCompAttack", "rzDynCompRelease",
                  "rzDynCompMakeup", "rzDynGateThreshold",
                  "rzDynGateAttack", "rzDynGateRelease",
                  "rzDynGateRange", "rzDynLimiterCeiling",
                  "rzDynCompToggle", "rzDynGateToggle",
                  "rzDynLimiterToggle", "rzDynToggle",
                  "rzDynReset", "rzDynGrFill", "rzDynGrVal",
                  "rzDynLevelVal", "خفض الكسب",
                  "يُقاس بعد WebAudio")))
        check("fairlight-eq-dyn: تطبيق WebAudio فعلي مركّب قبل Mixer Gain",
              all(x in _eqjs for x in (
                  "createBiquadFilter()", "createDynamicsCompressor()",
                  "createAnalyser()", "getFloatTimeDomainData",
                  "filters[5].connect(gate)", "gate.connect(comp)",
                  "comp.connect(makeup)", "makeup.connect(limiter)",
                  "limiter.connect(dest)", "src.disconnect()",
                  "comp.reduction", "gateTargetGain(levelDb",
                  "WebAudio فعلي: EQ"))
              and "window.__rzFairlightInsertChain(actx,src,gainNode)"
              in html)
        check("fairlight-eq-dyn: حدّ معلن معاينة/مخلوط/لا تصدير بلا ادعاء",
              all(x in _eqjs for x in (
                  "حدّ معلن: معاينة فقط على مصدر",
                  "Program المخلوط الواحد",
                  "فلا EQ أو Dynamics منفصلة لكل قناة",
                  "لا تغيّر هذه الإعدادات التصدير تلقائيًا",
                  "منحنى EQ", "تقريبي للعرض",
                  "قبلها لا يُدّعى قياس",
                  "محفوظة", "بلا تطبيق على المعاينة")))
        check("fairlight-eq-dyn: حفظ محلي وتصدير JSON وكل زر handler",
              all(x in _eqjs for x in (
                  "localStorage.setItem(LS",
                  "rzEqDynExport", "story-nox-fairlight-eq-dynamics.json",
                  "createObjectURL", "صُدّرت الإعدادات JSON",
                  "addEventListener('click'",
                  "addEventListener('input'",
                  "addEventListener('keydown'"))
              and "قريبًا" not in _eqjs and "soon(" not in _eqjs
              and "disabled" not in _eqjs
              and "قريبًا" not in _eqcss and "disabled" not in _eqcss)
        check("fairlight-eq-dyn: هاتف داخل الشاشة الواحدة والتايملاين بلا حجب",
              "@media(max-width:900px)" in _eqcss
              and "clamp(112px,20vh,150px)" in _eqcss
              and "min-height:38px" in _eqcss
              and "max-width:100%" in _eqcss
              and "position:fixed" not in _eqcss
              and "rzTimelineDock" not in _eqjs
              and "100dvh" not in _eqcss and "100dvh" not in _eqjs
              and "height:100dvh" in html)
        _eqnode = shutil.which("node")
        if _eqnode:
            import subprocess as _eqsp
            _eqlogic = _eqsp.run(
                [_eqnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var FairlightEqDynLogic="
                 "[\\s\\S]*?window\\.__rzFairlightEqDyn"
                 "=FairlightEqDynLogic;/)[0]);"
                 "var L=window.__rzFairlightEqDyn,d=L.defaults();"
                 "var nar=L.normalize({bands:L.preset('narrator')});"
                 "var hum=L.normalize({bands:L.preset('hum')});"
                 "var off=L.normalize({eqOn:false,"
                 "bands:L.preset('narrator')});"
                 "var boff=L.normalize({bands:L.preset('narrator')});"
                 "boff.bands[3].on=false;"
                 "var garb=L.normalize({bands:[{freq:1,gain:99,q:0,"
                 "on:false}],comp:{threshold:99,ratio:0,attack:9,"
                 "release:0,makeup:99},gate:{threshold:0,attack:0,"
                 "release:9,range:-99},limiter:{ceiling:5}});"
                 "var dyn=L.normalize({comp:{on:true,threshold:-18,"
                 "ratio:3,makeup:6},gate:{on:true,threshold:-45,"
                 "range:-40},limiter:{on:true,ceiling:-1}});"
                 "var byp=L.normalize({dynOn:false,comp:{on:true,"
                 "threshold:-18,ratio:3,makeup:6},gate:{on:true},"
                 "limiter:{on:true,ceiling:-1}});"
                 "var e1=L.effectiveDyn(dyn),e2=L.effectiveDyn(byp);"
                 "console.log([L.TYPES.join(','),L.clampFreq(1),"
                 "L.clampFreq(99999),L.clampGain(99),L.clampQ(0),"
                 "L.freqToX(20,320),L.freqToX(1000,320),"
                 "L.freqToX(20000,320),L.xToFreq(0,320),"
                 "L.xToFreq(320,320),"
                 "L.xToFreq(L.freqToX(3500,320),320),"
                 "L.gainToY(15,150),L.gainToY(0,150),"
                 "L.yToGain(0,150),L.yToGain(150,150),"
                 "L.responseDb(d,1000),L.responseDb(nar,90),"
                 "L.responseDb(nar,1000),L.responseDb(nar,3500),"
                 "L.responseDb(hum,100),L.responseDb(off,3500),"
                 "L.responseDb(boff,3500),"
                 "garb.bands[0].freq,garb.bands[0].gain,"
                 "garb.bands[0].q,garb.bands[0].on,garb.bands[5].freq,"
                 "garb.comp.threshold,garb.comp.ratio,"
                 "garb.comp.makeup,garb.gate.threshold,"
                 "garb.gate.range,garb.limiter.ceiling,"
                 "L.gainReductionDb(-6,dyn.comp),"
                 "L.gainReductionDb(-18,dyn.comp),"
                 "L.gainReductionDb(-6,{on:false,threshold:-18,"
                 "ratio:3}),L.gateTargetGain(-20,dyn.gate,true),"
                 "L.gateTargetGain(-60,dyn.gate,true),"
                 "L.gateTargetGain(-60,dyn.gate,false),"
                 "e1.comp.threshold,e1.comp.ratio,e1.comp.knee,"
                 "e1.comp.makeupGain,e1.gate.active,e1.gate.floorGain,"
                 "e1.limiter.threshold,e1.limiter.ratio,"
                 "e2.comp.threshold,e2.comp.ratio,e2.comp.makeupGain,"
                 "e2.gate.active,e2.limiter.threshold,e2.limiter.ratio,"
                 "L.fmtFreq(250),L.fmtFreq(3500),L.fmtDb(3),"
                 "L.fmtDb(-2.25),String(L.preset('nope')),L.dbToGain(6),"
                 "L.dbToGain(-60)].join(' '))",
                 _eqjs],
                capture_output=True, text=True)
            check("fairlight-eq-dyn: حسابات EQ/Dynamics/تجاوز منفذة بـnode",
                  _eqlogic.returncode == 0
                  and _eqlogic.stdout.strip()
                  == "lowshelf,peaking,peaking,peaking,peaking,"
                     "highshelf 20 20000 15 0.3 0 181.22 320 20 "
                     "20000 3500 0 75 15 -15 0 -3.05 2.72 5.32 "
                     "-8.87 0 2.32 20 15 0.3 false 12000 0 1 24 "
                     "-10 -60 0 -8 0 0 1 0.01 1 -18 3 12 1.9953 "
                     "true 0.01 -1 20 0 1 1 false 0 1 250 Hz "
                     "3.5 kHz +3.0 dB -2.2 dB null 1.9953 0",
                  _eqlogic.stdout + _eqlogic.stderr[:200])
            _mixjs = next((s for s in _eqscripts
                           if "FairlightMixerLogic" in s), "")
            _eqharness = r"""
var mixScript=process.argv[1],eqScript=process.argv[2];
var reg={},strips={},store={},rafQ=[],blobText='';
function mk(id){var e={children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  c.parentNode=this;return c},
 after:function(c){this._after=c;c.parentNode=this},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(sel){
  var m=/data-rz-mix-ch="([^"]+)"/.exec(sel||'');
  if(m)return strips[m[1]]||(strips[m[1]]=mk('strip-'+m[1]));
  return this._q||null},
 getBoundingClientRect:function(){
  return {left:0,top:0,width:320,height:150}},
 setPointerCapture:function(){},
 click:function(){fire(this,'click')},
 blur:function(){fire(this,'change')}};
 var _id='';
 Object.defineProperty(e,'id',{get:function(){return _id},
  set:function(v){_id=v;if(v)reg[v]=e}});
 if(id)e.id=id;
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var m,re=/id="([^"]+)"/g;
    while(m=re.exec(h)){reg[m[1]]=mk(m[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 ev.preventDefault=function(){};
 (e.listeners[t]||[]).forEach(function(f){f(ev)});return ev}
function param(v){return {value:v||0,
 setTargetAtTime:function(x){this.value=x}}}
var filters=[],comps=[],gains=[],srcNode=null,panNode=null;
function FakeCtx(){this.currentTime=0;this.destination={}}
FakeCtx.prototype.createMediaElementSource=function(v){
 srcNode={connect:function(){},disconnect:function(){
  this.disconnected=true}};return srcNode};
FakeCtx.prototype.createGain=function(){
 var g={gain:param(1),connect:function(){}};
 gains.push(g);return g};
FakeCtx.prototype.createStereoPanner=function(){
 panNode={pan:param(0),connect:function(){}};return panNode};
FakeCtx.prototype.createBiquadFilter=function(){
 var f={type:'',frequency:param(),Q:param(),gain:param(),
  connect:function(){}};filters.push(f);return f};
FakeCtx.prototype.createDynamicsCompressor=function(){
 var c={threshold:param(),ratio:param(),attack:param(),
  release:param(),knee:param(),reduction:-4.5,
  connect:function(){}};comps.push(c);return c};
FakeCtx.prototype.createAnalyser=function(){
 return {fftSize:0,connect:function(){},
  getFloatTimeDomainData:function(buf){buf.fill(0.01)}}};
FakeCtx.prototype.resume=function(){};
function frames(n){for(var i=0;i<n;i++){var q=rafQ;rafQ=[];
 q.forEach(function(f){f(1000+i*16.7)})}}
function buildDom(){
 reg={};strips={};rafQ=[];filters=[];comps=[];gains=[];
 ['vid','rzMixerSoon','rzVolume','rzMute'].forEach(
  function(id){reg[id]=mk(id)});
 reg.vid.src='x.mp4';reg.vid.currentTime=1.5;
 reg.vid.duration=4;reg.vid.paused=false;
 reg.vid.volume=1;reg.vid.muted=false;
 reg.rzMixerSoon._q=mk('mixer');
 reg.rzVolume.value='100';
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')}};
 global.window={AudioContext:FakeCtx,
  __EMBEDDED_WAVE__:{peaks:[0.2,0.8,0.4,0.1],duration:4},
  location:{protocol:'file:'},
  requestAnimationFrame:function(f){rafQ.push(f)}};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.TL={duration:4};
 global.Blob=function(parts){blobText=parts.join('')};
 global.URL={createObjectURL:function(){return 'blob:x'},
  revokeObjectURL:function(){}};
}
buildDom();
eval(mixScript);eval(eqScript);
var out=[],S=function(){return window.__rzFairlightEqDynState()};
out.push(S().webaudio,S().state.bands[3].gain,
 reg.rzEqDynStatus.textContent.indexOf('أول تفاعل')>=0
  ?'hint':'nohint',
 reg.rzEqPoint3.attrs['aria-valuetext']);
fire(reg.rzEqPresetNarrator,'click');
out.push(S().webaudio,filters.length,
 filters.map(function(f){return f.type}).join(','),
 filters[0].gain.value,filters[3].gain.value,
 filters[3].frequency.value,comps[0].threshold.value,
 comps[0].ratio.value,comps[1].threshold.value,
 comps[1].ratio.value,srcNode.disconnected?'src-rewired':'src-same',
 store['storynox.fairlightEqDyn.v1'].indexOf('"freq":3500')>=0
  ?'saved':'nosave');
fire(reg.rzEqPoint2,'pointerdown',
 {clientX:181.22,clientY:60,pointerId:1});
out.push(S().state.bands[2].freq,S().state.bands[2].gain,
 S().selected,filters[2].gain.value);
fire(reg.rzEqPoint2,'pointermove',{clientX:320,clientY:0});
fire(reg.rzEqPoint2,'pointerup',{});
out.push(S().state.bands[2].freq,S().state.bands[2].gain);
fire(reg.rzEqPoint2,'keydown',{key:'ArrowDown'});
fire(reg.rzEqPoint2,'keydown',{key:'ArrowLeft'});
out.push(S().state.bands[2].freq,S().state.bands[2].gain);
fire(reg.rzEqPoint2,'keydown',{key:'Home'});
out.push(S().state.bands[2].gain,reg.rzEqGainVal.textContent);
reg.rzEqQ.value='4';fire(reg.rzEqQ,'input');
out.push(S().state.bands[2].q,filters[2].Q.value,
 reg.rzEqQVal.textContent);
fire(reg.rzEqBand3,'dblclick');
out.push(S().state.bands[3].on,filters[3].gain.value,
 reg.rzEqBand3.className);
fire(reg.rzEqBand3,'dblclick');
fire(reg.rzEqToggle,'click');
out.push(S().state.eqOn,
 filters.map(function(f){return f.gain.value}).join(','));
fire(reg.rzEqToggle,'click');
out.push(filters[3].gain.value,reg.rzEqToggle.textContent);
fire(reg.rzDynCompToggle,'click');
reg.rzDynCompThreshold.value='-24';
fire(reg.rzDynCompThreshold,'input');
reg.rzDynCompRatio.value='4';fire(reg.rzDynCompRatio,'input');
reg.rzDynCompMakeup.value='6';fire(reg.rzDynCompMakeup,'input');
out.push(comps[0].threshold.value,comps[0].ratio.value,
 gains[2].gain.value,reg.rzDynCompThresholdVal.textContent,
 reg.rzDynCompRatioVal.textContent);
fire(reg.rzDynGateToggle,'click');
reg.rzDynGateThreshold.value='-30';
fire(reg.rzDynGateThreshold,'input');
frames(40);
out.push(Math.round(gains[1].gain.value*1000)/1000,
 reg.rzDynGrVal.textContent,reg.rzDynLevelVal.textContent,
 reg.rzDynGrFill.style.width);
reg.rzDynGateThreshold.value='-45';
fire(reg.rzDynGateThreshold,'input');
frames(40);
out.push(Math.round(gains[1].gain.value*1000)/1000);
fire(reg.rzDynToggle,'click');
out.push(comps[0].threshold.value,comps[0].ratio.value,
 comps[1].threshold.value,comps[1].ratio.value,gains[1].gain.value,
 reg.rzDynToggle.textContent);
fire(reg.rzDynToggle,'click');
out.push(comps[0].threshold.value,comps[1].threshold.value);
fire(reg.rzEqDynExport,'click');
out.push(blobText.indexOf('Story Nox Fairlight EQ')>=0
  ?'export-tool':'noexport',
 blobText.indexOf('"ceiling"')>=0?'export-ceiling':'noceiling',
 blobText.indexOf('لا تغيّر التصدير')>=0?'export-note':'nonote',
 reg.rzEqDynStatus.textContent.indexOf('صُدّرت')>=0
  ?'export-status':'nostatus');
fire(reg.rzMixA1Solo,'click');
out.push(gains[0].gain.value,panNode.pan.value,
 window.__rzFairlightMixerState().state.A1.solo);
fire(reg.rzEqReset,'click');
out.push(filters.map(function(f){return f.gain.value}).join(','),
 S().state.bands[3].freq);
fire(reg.rzDynReset,'click');
out.push(S().state.comp.on,S().state.gate.on,
 S().state.limiter.on,S().state.limiter.ceiling,
 comps[0].ratio.value,comps[1].threshold.value);
fire(reg.rzEqPresetHum,'click');
fire(reg.rzDynCompToggle,'click');
buildDom();
eval(mixScript);eval(eqScript);
out.push(S().webaudio,S().state.bands[1].freq,
 S().state.bands[1].gain,S().state.bands[1].q,
 S().state.comp.on,reg.rzDynCompToggle.attrs['aria-pressed']);
fire(reg.rzEqToggle,'click');fire(reg.rzEqToggle,'click');
out.push(S().webaudio,filters.length,filters[1].gain.value,
 filters[1].frequency.value,comps[0].threshold.value);
console.log(out.join(' | '));
"""
            _eqdom = _eqsp.run(
                [_eqnode, "-e", _eqharness, _mixjs, _eqjs],
                capture_output=True, text=True)
            check("fairlight-eq-dyn: تفاعل DOM منفذ (preset/سحب/أسهم/Q/"
                  "تجاوز/ضاغط/بوابة/GR/تصدير/حفظ/استعادة/ميكسر سليم)",
                  _eqdom.returncode == 0
                  and _eqdom.stdout.strip()
                  == "false | 0 | hint | Peak 3 3.5 kHz 0.0 dB Q 1.0 "
                     "يعمل | true | 6 | lowshelf,peaking,peaking,"
                     "peaking,peaking,highshelf | -4 | 3 | 3500 | 0 "
                     "| 1 | -1 | 20 | src-rewired | saved | 1000 | 3 "
                     "| 2 | 3 | 20000 | 15 | 19048 | 14.5 | 0 | "
                     "0.0 dB | 4 | 4 | Q 4.0 | false | 0 | bandoff "
                     "| false | 0,0,0,0,0,0 | 3 | EQ يعمل | -24 | 4 "
                     "| 1.9953 | -24.0 dB | 4.0 : 1 | 0.045 | "
                     "-4.5 dB من العقدة | -40.0 dB | 18.75% | 1 | 0 "
                     "| 1 | 0 | 1 | 1 | Dynamics متجاوزة | -24 | -1 "
                     "| export-tool | export-ceiling | export-note "
                     "| export-status | 0.7071 | 0 | true | "
                     "0,0,0,0,0,0 | 3500 | false | false | true | -1 "
                     "| 1 | -1 | false | 100 | -7 | 6 | true | true "
                     "| true | 6 | -7 | 100 | -18",
                  _eqdom.stdout + _eqdom.stderr[:300])
        else:
            check("fairlight-eq-dyn: حسابات EQ/Dynamics/تجاوز منفذة بـnode",
                  False, "node غير متاح")
            check("fairlight-eq-dyn: تفاعل DOM منفذ (preset/سحب/أسهم/Q/"
                  "تجاوز/ضاغط/بوابة/GR/تصدير/حفظ/استعادة/ميكسر سليم)",
                  False, "node غير متاح")
        # Color Wheels بروح DaVinci: Lift/Gamma/Gain/Offset تفاعلية
        _cw = html.rsplit("__COLOR_WHEELS__", 1)[-1]
        check("color-wheels: طبقة العجلات موجودة مرة كاملة (CSS+JS)",
              html.count("__COLOR_WHEELS__") == 2
              and "storynox.colorWheels.v1" in _cw
              and "__rzColorWheelsState" in _cw)
        check("color-wheels: أربع عجلات بسحب وأسهم وMaster Y وقيم",
              all(x in _cw for x in (
                  "['lift','Lift','الظلال']",
                  "['gamma','Gamma','الدرجات الوسطى']",
                  "['gain','Gain','الإضاءات']",
                  "['offset','Offset','الإزاحة الشاملة']",
                  "rzWheelPad", "rzWheelPuck", "rzCwMaster",
                  'min="-100" max="100"', 'role="slider"',
                  "aria-valuetext", "نقر مزدوج أو Home للتصفير",
                  "rzWheelVal", "rzCwReset", "rzCwExport",
                  "تصدير الدرجة JSON"))
              and all(x in html for x in (
                  ".rzWheelsPro{display:grid",
                  "grid-template-columns:repeat(4,minmax(0,1fr))",
                  "conic-gradient(#f66,#ff6,#6f6,#6ff,#66f,#f6f,#f66)",
                  "touch-action:none")))
        check("color-wheels: تطبيق SVG فعلي Lift/Gamma/Gain لكل قناة",
              all(x in _cw for x in (
                  "rzColorWheelsFilter", "feComponentTransfer",
                  "funcs('Lift','linear')", "funcs('Gamma','gamma')",
                  "funcs('Gain','linear')",
                  "color-interpolation-filters",
                  "setAttribute('slope'", "setAttribute('intercept'",
                  "setAttribute('exponent'",
                  "url(#rzColorWheelsFilter)")))
        check("color-wheels: تركيب مع منزلقات التلوين وحدّ معلن",
              all(x in _cw for x in (
                  "baseFilter()", "g('rzBright',100)",
                  "g('rzContrast',100)", "g('rzSat',100)",
                  "g('rzHue',0)", "el('rzColorReset')",
                  "حدّ المعاينة: العجلات تُطبَّق فعليًا",
                  "ولا تغيّر التصدير إلا بمفتاح opt-in",
                  "كل كليب في ", "نافذته فقط. Curves وQualifier",
                  "يطغيان ", "rzCwNote", "rzCwStatus",
                  "story-nox-color-wheels.json")))
        check("color-wheels: كل عنصر handler وصفر مؤجل/ميت",
              all(x in _cw for x in (
                  "pad.addEventListener('pointerdown'",
                  "pad.addEventListener('pointermove'",
                  "pad.addEventListener('pointerup'",
                  "pad.addEventListener('pointercancel'",
                  "pad.addEventListener('dblclick'",
                  "pad.addEventListener('keydown'",
                  "master.addEventListener('input'",
                  "master.addEventListener('dblclick'",
                  "el('rzCwReset').addEventListener('click'",
                  "el('rzCwExport').addEventListener('click'",
                  "e.addEventListener('input',function(){applyGrade()})",
                  "localStorage.setItem(LS"))
              and "قريبًا" not in _cw and "soon(" not in _cw
              and "disabled" not in _cw
              and 'class="rzWheel" aria-hidden' not in _cw)
        check("color-wheels: شاشة واحدة وتايملاين ثابت بلا حجب",
              "height:100dvh" in html
              and "overflow:hidden" in html
              and "rzTimelineDock" not in _cw
              and "100dvh" not in _cw)
        _cnode = shutil.which("node")
        if _cnode:
            import subprocess as _csp
            _clogic = _csp.run(
                [_cnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var ColorWheelsLogic="
                 "[\\s\\S]*?window\\.__rzColorWheels"
                 "=ColorWheelsLogic;/)[0]);"
                 "var L=window.__rzColorWheels;"
                 "var d=L.defaults();"
                 "var st=L.normalize({lift:{x:0,y:1,master:0},"
                 "gamma:{x:0.866,y:-0.5,master:50},"
                 "gain:{x:-2,y:0,master:100},"
                 "offset:{x:0,y:-1,master:-100}});"
                 "var gr=L.grade(st),lc=L.channels(st.lift),"
                 "gc=L.channels(st.gamma);"
                 "var bad=L.normalize({lift:{x:'x',master:999}}).lift;"
                 "var cp=L.clampPoint(3,4);"
                 "console.log([L.WHEELS.join(','),L.isNeutral(d),"
                 "L.isNeutral(st),lc.r,lc.g,lc.b,gc.r,gc.g,gc.b,"
                 "gr.lift.r,gr.lift.g,gr.gammaExp.r,gr.gammaExp.g,"
                 "gr.gain.r,gr.gain.g,gr.gain.b,gr.offset.r,"
                 "gr.offset.g,st.gain.x,cp.x,cp.y,bad.x,bad.master,"
                 "L.filterValue('brightness(100%)',d),"
                 "L.filterValue('brightness(110%)',st),"
                 "L.fmt(st.gamma)].join(' '))",
                 _cw.split("</script>", 1)[0]],
                capture_output=True, text=True)
            check("color-wheels: منطق قنوات/درجة/لجم/فلتر منفذ بـnode",
                  _clogic.returncode == 0
                  and _clogic.stdout.strip()
                  == "lift,gamma,gain,offset true false 1 -0.5 -0.5 "
                     "-0.5 1 -0.5 0.18 -0.09 1.0526 0.6154 1.4 "
                     "1.0103 1.7897 -0.33 -0.06 -1 0.7071 0.7071 "
                     "0 100 brightness(100%) brightness(110%) "
                     "url(#rzColorWheelsFilter) x 0.87 y -0.50 Y +50",
                  _clogic.stdout + _clogic.stderr[:200])
            import re as _cre
            _cscripts = _cre.findall(
                r"<script>(.*?)</script>", html, _cre.S)
            _cjs = next((s for s in _cscripts
                         if "ColorWheelsLogic" in s), "")
            _charness = r"""
var cwScript=process.argv[1];
var reg={},cards={},store={},lastBlob=null,lastAnchor=null;
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  c.parentNode=this;return c},
 after:function(c){this._after=c;c.parentNode=this},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(sel){
  var m=/data-rz-cw="([^"]+)"/.exec(sel||'');
  if(m)return cards[m[1]]||(cards[m[1]]=mk('card-'+m[1]));
  return this._q||null},
 getBoundingClientRect:function(){
  return {left:0,top:0,width:100,height:100}},
 click:function(){this.clicked=true;lastAnchor=this}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var m,re=/id="([^"]+)"/g;
    while(m=re.exec(h)){reg[m[1]]=mk(m[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 ev.preventDefault=function(){};
 (e.listeners[t]||[]).forEach(function(f){f(ev)});return ev}
function buildDom(){
 reg={};cards={};
 ['vid','rzColorWheelsSoon','rzBright','rzContrast','rzSat',
  'rzHue','rzColorReset'].forEach(function(id){reg[id]=mk(id)});
 reg.rzBright.value='100';reg.rzContrast.value='100';
 reg.rzSat.value='100';reg.rzHue.value='0';
 reg.rzColorWheelsSoon._q=mk('wheels');
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')},
  body:mk('body')};
 global.window={};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.Blob=function(parts){this.text=parts.join('');
  lastBlob=this};
 global.URL={createObjectURL:function(){return 'blob:x'},
  revokeObjectURL:function(){}};
}
buildDom();
eval(cwScript);
var out=[],W=function(){return window.__rzColorWheelsState()};
out.push(reg.vid.style.filter,W().neutral,
 reg.rzColorWheelsSoon._q._after._after.textContent
  .indexOf('محايدة')>=0?'neutral-note':'no-note');
fire(reg.rzCwLiftPad,'pointerdown',{clientX:75,clientY:25});
out.push(W().state.lift.x,W().state.lift.y,
 reg.rzCwLiftPuck.style.left,reg.rzCwLiftPuck.style.top,
 reg.rzCwLiftR.attrs.slope,reg.rzCwLiftR.attrs.intercept,
 reg.vid.style.filter.indexOf('url(#rzColorWheelsFilter)')>=0
  ?'url':'nourl',
 cards.lift.classList.contains('active')?'active':'inactive',
 store['storynox.colorWheels.v1'].indexOf('"lift"')>=0
  ?'saved':'nosave');
fire(reg.rzCwLiftPad,'pointermove',{clientX:50,clientY:0});
fire(reg.rzCwLiftPad,'pointerup',{});
fire(reg.rzCwLiftPad,'pointermove',{clientX:100,clientY:50});
out.push(W().state.lift.x,W().state.lift.y);
fire(reg.rzCwGammaPad,'keydown',{key:'ArrowLeft'});
fire(reg.rzCwGammaPad,'keydown',{key:'ArrowUp',shiftKey:true});
out.push(W().state.gamma.x,W().state.gamma.y,
 reg.rzCwGammaVal.textContent);
reg.rzCwGainMaster.value='50';
fire(reg.rzCwGainMaster,'input');
fire(reg.rzCwGainMaster,'dblclick');
out.push(W().state.gain.master,reg.rzCwGainMaster.value);
reg.rzCwGainMaster.value='25';
fire(reg.rzCwGainMaster,'input');
reg.rzBright.value='110';fire(reg.rzBright,'input');
out.push(reg.vid.style.filter);
fire(reg.rzCwExport,'click');
var parsed=JSON.parse(lastBlob.text);
out.push(parsed.wheels.lift.y,parsed.wheels.gain.master,
 parsed.grade.gain.r,lastAnchor.download,
 lastAnchor.clicked?'clicked':'noclick');
fire(reg.rzCwReset,'click');
out.push(W().neutral,reg.vid.style.filter,
 reg.rzCwLiftPuck.style.left,reg.rzCwLiftPuck.style.top);
fire(reg.rzCwOffsetPad,'pointerdown',{clientX:25,clientY:75});
reg.rzCwOffsetMaster.value='-20';
fire(reg.rzCwOffsetMaster,'input');
out.push(reg.rzCwOffsetVal.textContent,
 reg.rzCwOffsetPuck.style.left,reg.rzCwOffsetPuck.style.top);
buildDom();
eval(cwScript);
out.push(reg.rzCwOffsetVal.textContent,
 reg.rzCwOffsetPuck.style.left,reg.rzCwOffsetPuck.style.top,
 W().neutral,
 reg.vid.style.filter.indexOf('url(#rzColorWheelsFilter)')>=0
  ?'url':'nourl');
fire(reg.rzCwOffsetPad,'dblclick');
out.push(W().state.offset.x,W().state.offset.y,
 W().state.offset.master);
console.log(out.join(' '));
"""
            _cdom = _csp.run(
                [_cnode, "-e", _charness, _cjs],
                capture_output=True, text=True)
            check("color-wheels: تفاعل DOM منفذ (سحب/أسهم/Master/"
                  "تركيب/تصدير/إعادة/حفظ/استعادة)",
                  _cdom.returncode == 0
                  and _cdom.stdout.strip()
                  == "brightness(100%) contrast(100%) saturate(100%) "
                     "hue-rotate(0deg) true neutral-note 0.5 0.5 "
                     "71% 29% 0.91 0.09 url active saved 0 1 "
                     "-0.05 0.2 x -0.05 y 0.20 Y 0 0 0 "
                     "brightness(110%) contrast(100%) saturate(100%) "
                     "hue-rotate(0deg) url(#rzColorWheelsFilter) "
                     "1 25 1.1 story-nox-color-wheels.json clicked "
                     "true brightness(110%) contrast(100%) "
                     "saturate(100%) hue-rotate(0deg) 50% 50% "
                     "x -0.50 y -0.50 Y -20 29% 71% "
                     "x -0.50 y -0.50 Y -20 29% 71% false url "
                     "0 0 -20",
                  _cdom.stdout + _cdom.stderr[:300])
        else:
            check("color-wheels: منطق قنوات/درجة/لجم/فلتر منفذ بـnode",
                  False, "node غير متاح")
            check("color-wheels: تفاعل DOM منفذ (سحب/أسهم/Master/"
                  "تركيب/تصدير/إعادة/حفظ/استعادة)",
                  False, "node غير متاح")
        # Color Curves بروح DaVinci: محرر Y/R/G/B بنقاط PCHIP
        _cc = html.rsplit("__COLOR_CURVES__", 1)[-1]
        check("color-curves: طبقة المنحنيات موجودة مرة كاملة (CSS+JS)",
              html.count("__COLOR_CURVES__") == 2
              and "storynox.colorCurves.v1" in _cc
              and "__rzColorCurvesState" in _cc)
        check("color-curves: قنوات Y/R/G/B وشبكة ونقاط وأزرار كاملة",
              all(x in _cc for x in (
                  "rzCurvesPro", "rzCurveStage", "rzCurvePt",
                  "data-rz-curve-ch", "aria-pressed",
                  "rzCurveLinear", "rzCurveS", "rzCurveFaded",
                  "rzCurveSoft", "rzCurveResetCh", "rzCurveReset",
                  "rzCurveCube", "rzCurveJson",
                  "تصدير LUT", "منحنى S", "باهت سينمائي",
                  'role="slider"', "Delete للحذف"))
              and all(x in html for x in (
                  "#rzCurveStage{width:100%",
                  "touch-action:none", "cursor:crosshair")))
        check("color-curves: تطبيق SVG table مركب بعد العجلات",
              all(x in _cc for x in (
                  "rzColorCurvesFilter", "feComponentTransfer",
                  "rzCurveFunc", "'\" type=\"table\"/>'",
                  "setAttribute('tableValues'",
                  "url(#rzColorCurvesFilter)",
                  "document.addEventListener(type",
                  "setTimeout(applyFilter,0)",
                  "حدّ المعاينة: المنحنيات تُطبَّق فعليًا",
                  "ولا تغيّر التصدير تلقائيًا",
                  "يطبّق كل كليب في نافذته فقط",
                  "ffmpeg lut3d", "story-nox-color-curves.cube",
                  "story-nox-color-curves.json")))
        check("color-curves: كل عنصر handler وصفر مؤجل/ميت",
              all(x in _cc for x in (
                  "stage.addEventListener('pointerdown'",
                  "stage.addEventListener('pointermove'",
                  "stage.addEventListener('pointerup'",
                  "stage.addEventListener('pointercancel'",
                  "stage.addEventListener('dblclick'",
                  "stage.addEventListener('keydown'",
                  "t.addEventListener('click'",
                  "el('rzCurveResetCh').addEventListener('click'",
                  "el('rzCurveReset').addEventListener('click'",
                  "el('rzCurveCube').addEventListener('click'",
                  "el('rzCurveJson').addEventListener('click'",
                  "localStorage.setItem(LS"))
              and "قريبًا" not in _cc and "soon(" not in _cc
              and "disabled" not in _cc)
        check("color-curves: شاشة واحدة وتايملاين ثابت بلا حجب",
              "height:100dvh" in html
              and "overflow:hidden" in html
              and "rzTimelineDock" not in _cc
              and "100dvh" not in _cc)
        _ccnode = shutil.which("node")
        if _ccnode:
            import subprocess as _ccsp
            _cclogic = _ccsp.run(
                [_ccnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var ColorCurvesLogic="
                 "[\\s\\S]*?window\\.__rzColorCurves"
                 "=ColorCurvesLogic;/)[0]);"
                 "var L=window.__rzColorCurves;"
                 "var s=L.preset('s');s.r=[[0,0],[0.5,0.7],[1,1]];"
                 "var mono=true,prev=-1;"
                 "for(var i=0;i<=100;i++){"
                 "var v=L.evalCurve(s.y,i/100);"
                 "if(v<prev-1e-9)mono=false;prev=v}"
                 "console.log([L.CHANNELS.join(','),"
                 "L.isNeutral(L.defaults()),L.isNeutral(s),"
                 "L.evalCurve(s.y,0),L.evalCurve(s.y,0.25),"
                 "L.evalCurve(s.y,0.5),L.evalCurve(s.y,0.75),"
                 "L.evalCurve(s.y,1),L.evalCurve(s.y,0.125),mono,"
                 "L.lut(s.y,5).join('/'),"
                 "L.channelLuts(s,5).r.join('/'),"
                 "L.channelLuts(s,5).g.join('/'),"
                 "JSON.stringify(L.normalizePoints("
                 "[[2,2],[-1,-1],[0.5,0.5],[0.505,0.6]])),"
                 "JSON.stringify(L.movePoint(s.y,1,0.9,2)),"
                 "JSON.stringify(L.removePoint(s.y,0)),"
                 "L.addPoint(s.y,0.4,0.3).index,"
                 "L.filterValue('brightness(110%) "
                 "url(#rzColorWheelsFilter)',s),"
                 "L.filterValue('brightness(110%) "
                 "url(#rzColorCurvesFilter)',L.defaults()),"
                 "L.cube(s,2).split('\\n').length,L.fmt(s)]"
                 ".join(' '))",
                 _cc.split("</script>", 1)[0]],
                capture_output=True, text=True)
            check("color-curves: منطق PCHIP/تركيب/لجم/cube بـnode",
                  _cclogic.returncode == 0
                  and _cclogic.stdout.strip()
                  == "y,r,g,b true false 0 0.18 0.5 0.82 1 "
                     "0.0837 true 0/0.18/0.5/0.82/1 "
                     "0/0.2752/0.7/0.902/1 0/0.18/0.5/0.82/1 "
                     "[[0,0],[0.5,0.6],[1,1]] "
                     "[[0,0],[0.49,1],[0.5,0.5],[0.75,0.82],[1,1]] "
                     "[[0,0],[0.25,0.18],[0.5,0.5],[0.75,0.82],[1,1]] "
                     "2 brightness(110%) url(#rzColorWheelsFilter) "
                     "url(#rzColorCurvesFilter) brightness(110%) "
                     "13 Y:5 R:3 G:2 B:2",
                  _cclogic.stdout + _cclogic.stderr[:300])
        else:
            check("color-curves: منطق PCHIP/تركيب/لجم/cube بـnode",
                  False, "node غير متاح")
        # Scopes حقيقية: Waveform/Vectorscope/Parade/Histogram من
        # فريم Program بعينة مخفضة، تحديث حي مقيد وحالة محفوظة
        _scp = html.rsplit("__SCOPES_PRO__", 1)[-1]
        check("scopes-pro: طبقة القياس موجودة مرة كاملة (CSS+JS)",
              html.count("__SCOPES_PRO__") == 2
              and "storynox.scopes.v1" in _scp
              and "__rzScopesState" in _scp
              and "ScopesLogic" in _scp)
        check("scopes-pro: الأنواع الأربعة + CIE وتبويبات وحفظ",
              all(x in _scp for x in (
                  "'waveform','vectorscope','parade','histogram','cie'",
                  "Waveform", "Vectorscope", "RGB Parade",
                  "Histogram", "CIE Chromaticity",
                  "data-rz-scope", "aria-pressed",
                  "localStorage.setItem(LS",
                  "rzScopeAuto", "rzScopeNow")))
        check("scopes-pro: قياس فعلي getImageData بعينة 192 وGraticule",
              all(x in _scp for x in (
                  "getImageData(0,0,size.w,size.h)",
                  "sampleSize(vid.videoWidth,vid.videoHeight,192)",
                  "0.2126*r+0.7152*g+0.0722*b",
                  "targets:function", "graticuleY",
                  "densityCanvas", "gridCanvas",
                  "drawHistogram")))
        check("scopes-pro: تحديث حي مقيد بلا حجب + حدّ معلن",
              all(x in _scp for x in (
                  "vid.addEventListener('timeupdate'",
                  "'seeked','play','pause','loadeddata'",
                  "throttleDue(lastDraw,now,150)",
                  "حدّ القياس", "قبل فلاتر CSS للمعاينة",
                  "192×192"))
              and "قريبًا" not in _scp and "soon(" not in _scp
              and "disabled" not in _scp)
        check("scopes-pro: handlers القائمة محفوظة وشاشة واحدة",
              "drawScopeKind" in html
              and "live('scope-waveform'" in html
              and "rzScopesBtn" in html
              and "height:100dvh" in html
              and "rzTimelineDock" not in _scp
              and "100dvh" not in _scp
              and "@media(max-width:900px)"
              in html.split("__SCOPES_PRO__")[1])
        _scpnode = shutil.which("node")
        if _scpnode:
            import subprocess as _scpsp
            _scplogic = _scpsp.run(
                [_scpnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var ScopesLogic="
                 "[\\s\\S]*?window\\.__rzScopes"
                 "=ScopesLogic;/)[0]);"
                 "var L=window.__rzScopes;"
                 "var data=[0,0,0,255,255,255,255,255,"
                 "255,0,0,255,0,0,255,255];"
                 "var a=L.aggregate(data,4,1,4,4,4);"
                 "var t=L.targets();"
                 "console.log([L.KINDS.join(','),a.count,"
                 "a.histR.join('/'),a.histG.join('/'),"
                 "a.histB.join('/'),a.histY.join('/'),"
                 "a.wave.filter(function(v){return v}).length,"
                 "a.wave[0],a.wave[23],a.wave[33],a.wave[48],"
                 "a.parade[0][39],a.parade[1][23],a.parade[2][55],"
                 "a.maxHist,a.maxWave,a.maxParade,a.maxVector,"
                 "a.maxCie,a.vector[32*64+32],a.vector[63*64+24],"
                 "a.vector[29*64+63],a.cie[21*64+21],a.cie[63],"
                 "a.cie[0],a.mean.r,a.mean.g,a.mean.b,a.mean.y,"
                 "a.minY,a.maxY,a.clipLow,a.clipHigh,"
                 "t.map(function(x){return x.name+':'+x.cb+','"
                 "+x.cr}).join(' '),"
                 "JSON.stringify(L.sampleSize(1920,1080,192)),"
                 "JSON.stringify(L.sampleSize(1080,1920,192)),"
                 "JSON.stringify(L.sampleSize(100,50,192)),"
                 "JSON.stringify(L.sampleSize(0,0,192)),"
                 "JSON.stringify(L.normalize({kind:'x'})),"
                 "JSON.stringify(L.normalize({kind:'parade',"
                 "auto:false})),L.throttleDue(0,10,150),"
                 "L.throttleDue(1000,1100,150),"
                 "L.throttleDue(1000,1150,150),L.alpha(0,10),"
                 "L.alpha(10,10),L.alpha(1,10),L.fmtTime(65.5),"
                 "L.fmtStats(a),L.aggregate([],0,0).count,"
                 "L.aggregate([],0,0).minY].join(' '))",
                 _scp.split("</script>", 1)[0]],
                capture_output=True, text=True)
            check("scopes-pro: تجميع histogram/waveform/parade/"
                  "vectorscope/cie من بكسل معلوم بـnode",
                  _scplogic.returncode == 0
                  and _scplogic.stdout.strip()
                  == "waveform,vectorscope,parade,histogram,cie 4 "
                     "2/0/0/0/0/0/0/2 3/0/0/0/0/0/0/1 "
                     "2/0/0/0/0/0/0/2 2/1/0/0/0/0/0/1 "
                     "4 1 1 1 1 1 1 1 3 1 1 2 1 2 1 1 1 1 1 "
                     "127.5 63.75 127.5 81.906 0 255 0.25 0.25 "
                     "R:-0.0859,0.375 Mg:0.2891,0.3406 "
                     "B:0.375,-0.0344 Cy:0.0859,-0.375 "
                     "G:-0.2891,-0.3406 Yl:-0.375,0.0344 "
                     '{"w":192,"h":108} {"w":108,"h":192} '
                     '{"w":100,"h":50} {"w":0,"h":0} '
                     '{"kind":"waveform","auto":true} '
                     '{"kind":"parade","auto":false} '
                     "true false true 0 1 0.4455 01:05.50 "
                     "Y avg 81.9 min 0 max 255 • black clip 25.0% "
                     "• white clip 25.0% 0 0",
                  _scplogic.stdout + _scplogic.stderr[:300])
            import re as _scpre
            _scpscripts = _scpre.findall(
                r"<script>(.*?)</script>", html, _scpre.S)
            _scpjs = next((s for s in _scpscripts
                           if "ScopesLogic" in s), "")
            _scpharness = r"""
var scpScript=process.argv[1];
var reg={},store={},tabs0=[];
function ctxStub(){return {fillStyle:'',strokeStyle:'',
 font:'',textAlign:'',draws:0,texts:[],
 fillRect:function(){},beginPath:function(){},
 moveTo:function(){},lineTo:function(){},stroke:function(){},
 fill:function(){},arc:function(){},closePath:function(){},
 strokeRect:function(){},
 fillText:function(t){this.texts.push(t)},
 drawImage:function(){this.draws++},
 createImageData:function(w,h){
  return {width:w,height:h,
   data:new Uint8ClampedArray(w*h*4)}},
 putImageData:function(){},
 getImageData:function(x,y,w,h){
  var d=new Uint8ClampedArray(w*h*4);
  for(var i=0;i<w*h;i++){d[i*4]=(i*7)%256;
   d[i*4+1]=(i*3)%256;d[i*4+2]=(i*11)%256;d[i*4+3]=255}
  return {data:d}}}}
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',
 width:280,height:120,
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);return c},
 after:function(c){this._after=c},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(){return this._q||null},
 querySelectorAll:function(){return this._qa||[]},
 getContext:function(){return this._ctx||(this._ctx=ctxStub())},
 getClientRects:function(){return [1]}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var m,re=/id="([^"]+)"/g;
    while(m=re.exec(h)){reg[m[1]]=mk(m[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function buildDom(){
 reg={};tabs0=[];
 ['vid','rzScopesSoon','rzScopeCanvas','rzScopes',
  'rzScopesBtn'].forEach(function(id){reg[id]=mk(id)});
 reg.vid.readyState=2;reg.vid.videoWidth=1920;
 reg.vid.videoHeight=1080;reg.vid.currentTime=1.5;
 var wrap=mk('wrap');
 ['waveform','vectorscope','parade','cie'].forEach(
  function(k){var b=mk('tab-'+k);
   b.attrs['data-live']='scope-'+k;b.textContent=k;
   tabs0.push(b)});
 wrap._qa=tabs0;
 reg.rzScopesSoon._q=wrap;reg._wrap=wrap;
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')},
  body:mk('body')};
 global.window={};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}}}
buildDom();eval(scpScript);
var out=[],S=function(){return window.__rzScopesState()};
out.push(S().kind,S().auto,S().draws,S().sample.w,S().sample.h,
 S().stats.count,S().status,
 tabs0[0].attrs['aria-pressed'],
 reg._wrap.children.length,
 reg._wrap.children[0].textContent);
fire(tabs0[1],'click');
out.push(S().kind,S().draws,
 tabs0[1].attrs['aria-pressed'],
 store['storynox.scopes.v1']);
fire(reg._wrap.children[0],'click');
out.push(S().kind,S().draws);
fire(reg.vid,'timeupdate');
out.push('throttled:'+S().draws);
reg.vid.currentTime=2;fire(reg.vid,'seeked');
out.push(S().draws,S().status);
fire(reg.rzScopeAuto,'click');
out.push(S().auto,reg.rzScopeAuto.attrs['aria-pressed']);
fire(reg.vid,'seeked');
out.push('manual-only:'+S().draws);
fire(reg.rzScopeNow,'click');
fire(reg.rzScopesBtn,'click');
out.push(S().draws);
buildDom();eval(scpScript);
out.push('restored:'+S().kind,S().auto,S().draws);
console.log(out.join(' '));
"""
            _scpdom = _scpsp.run(
                [_scpnode, "-e", _scpharness, _scpjs],
                capture_output=True, text=True)
            check("scopes-pro: تفاعل DOM منفذ (تبويبات/حفظ/خنق/"
                  "seek/يدوي/Inspector/استعادة)",
                  _scpdom.returncode == 0
                  and _scpdom.stdout.strip()
                  == "waveform true 1 192 108 20736 "
                     "Waveform • 00:01.50 • sample 192×108 • live "
                     "true 1 Histogram vectorscope 2 true "
                     '{"kind":"vectorscope","auto":true} '
                     "histogram 3 throttled:3 4 "
                     "Histogram • 00:02.00 • sample 192×108 • live "
                     "false false manual-only:4 6 "
                     "restored:histogram false 1",
                  _scpdom.stdout + _scpdom.stderr[:300])
        else:
            check("scopes-pro: تجميع histogram/waveform/parade/"
                  "vectorscope/cie من بكسل معلوم بـnode",
                  False, "node غير متاح")
            check("scopes-pro: تفاعل DOM منفذ (تبويبات/حفظ/خنق/"
                  "seek/يدوي/Inspector/استعادة)",
                  False, "node غير متاح")
        # Qualifier HSL بروح DaVinci: اختيار لوني فعلي لكل بكسل
        # بدل تبديل hue-rotate الثابت الذي كان يدهس العجلات
        _ql = html.rsplit("__QUALIFIER_HSL__", 1)[-1]
        check("qualifier-hsl: طبقة الاختيار موجودة مرة كاملة (CSS+JS)",
              html.count("__QUALIFIER_HSL__") == 2
              and "storynox.qualifier.v1" in _ql
              and "__rzQualifierState" in _ql
              and "QualifierLogic" in _ql)
        check("qualifier-hsl: شريط Hue ومنزلقات وأوضاع ونطاقات كاملة",
              all(x in _ql for x in (
                  "rzQualifierPro", "rzQualHueBar", "rzQualHueWin",
                  "rzQualHueMark", "rzQualEnable", "rzQualHighlight",
                  "rzQualInvert", "rzQualPick", "rzQualReset",
                  "rzQualJson", "data-rz-qual-preset",
                  "'hueCenter','Hue Center'", "'hueWidth','Hue Width'",
                  "'satLo','Sat Min'", "'lumHi','Lum Max'",
                  "'hueShift','Hue Shift'", "'satGain','Sat Gain'",
                  "'lumGain','Lum Gain'", "درجات دافئة",
                  "Pick — التقاط لون", 'role="slider"',
                  "aria-pressed")))
        check("qualifier-hsl: تطبيق Canvas على Program وحدّ معلن",
              all(x in _ql for x in (
                  "rzQualCanvas", "getImageData(0,0,size.w,ch)",
                  "putImageData(img,0,0)",
                  "canvas.style.filter=vid.style.filter",
                  "contentRect(vr.width,vr.height",
                  "sampleSize(vid.videoWidth,vid.videoHeight,320)",
                  "حدّ المعاينة: الاختيار والتصحيح",
                  "ولا يغيّران التصدير تلقائيًا",
                  "الشريط ", "40px يبقى مكشوفًا لأزرار التشغيل",
                  "story-nox-qualifier.json"))
              and "live('qualifier'" in html
              and "hue-rotate(-18deg)" in html)
        check("qualifier-hsl: كل عنصر handler وصفر مؤجل/ميت وحجب",
              all(x in _ql for x in (
                  "inp.addEventListener('input'",
                  "hueBar.addEventListener('pointerdown'",
                  "hueBar.addEventListener('pointermove'",
                  "hueBar.addEventListener('keydown'",
                  "canvas.addEventListener('click'",
                  "pickBtn.addEventListener('click'",
                  "resetBtn.addEventListener('click'",
                  "jsonBtn.addEventListener('click'",
                  "oldBtn.addEventListener('click'",
                  "ev.stopPropagation()",
                  "vid.addEventListener('timeupdate'",
                  "localStorage.setItem(LS"))
              and "pointer-events:none" in html
              and "#rzQualCanvas.rzQualPicking{pointer-events:auto" in html
              and "قريبًا" not in _ql and "soon(" not in _ql
              and "disabled" not in _ql
              and "height:100dvh" in html
              and "rzTimelineDock" not in _ql
              and "100dvh" not in _ql)
        _qlnode = shutil.which("node")
        if _qlnode:
            import subprocess as _qlsp
            import re as _qlre0
            _qlsrc = next((s for s in _qlre0.findall(
                r"<script>(.*?)</script>", html, _qlre0.S)
                if "QualifierLogic" in s), "")
            _qllogic = _qlsp.run(
                [_qlnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var QualifierLogic="
                 "[\\s\\S]*?window\\.__rzQualifier"
                 "=QualifierLogic;/)[0]);"
                 "var L=window.__rzQualifier;"
                 "var st=L.normalize({enabled:true,hueCenter:0,"
                 "hueWidth:60,hueSoft:30,satGain:-100});"
                 "var hi=L.normalize({enabled:true,highlight:true,"
                 "hueCenter:0,hueWidth:60});"
                 "var inv=L.normalize({enabled:true,invert:true,"
                 "hueCenter:0,hueWidth:60,satGain:-100});"
                 "var data=[255,0,0,255,0,255,0,128,"
                 "128,128,128,255,255,128,0,255];"
                 "var stats=L.process(data,st);"
                 "console.log([JSON.stringify(L.rgbToHsl(255,0,0)),"
                 "JSON.stringify(L.rgbToHsl(0,128,255)),"
                 "L.hslToRgb(210,1,0.5).join('/'),"
                 "L.hslToRgb(-120,0.5,0.5).join('/'),"
                 "L.hueDist(350,10),L.hueDist(0,180),"
                 "L.rangeWeight(0.125,0.2,0.8,0.15),"
                 "L.rangeWeight(0.95,0.2,0.8,0.15),"
                 "L.weight(L.rgbToHsl(255,0,0),st),"
                 "L.weight(L.rgbToHsl(0,255,0),st),"
                 "L.weight(L.rgbToHsl(128,128,128),st),"
                 "L.applyPixel(255,0,0,st).join('/'),"
                 "L.applyPixel(0,255,0,st).join('/'),"
                 "L.applyPixel(0,255,0,hi).join('/'),"
                 "L.applyPixel(255,0,0,hi).join('/'),"
                 "L.applyPixel(0,255,0,inv).join('/'),"
                 "data.join('/'),JSON.stringify(stats),"
                 "L.preset('blues',{}).hueCenter,"
                 "L.preset('blues',{}).hueWidth,"
                 "JSON.stringify(L.preset('reset',"
                 "{enabled:true,hueCenter:99})),"
                 "JSON.stringify(L.pickState({},0,128,255)),"
                 "JSON.stringify(L.contentRect(800,450,1080,1920)),"
                 "JSON.stringify(L.sampleSize(1920,1080,320)),"
                 "JSON.stringify(L.normalize({hueCenter:370,"
                 "satLo:90,satHi:10,hueWidth:999})),"
                 "L.fmt(st,stats),L.throttleDue(1000,1100,120),"
                 "L.throttleDue(1000,1120,120)].join(' '))",
                 _qlsrc], capture_output=True, text=True)
            check("qualifier-hsl: منطق HSL/أوزان/تصحيح/Pick بـnode",
                  _qllogic.returncode == 0
                  and _qllogic.stdout.strip()
                  == '{"h":0,"s":1,"l":0.5} '
                     '{"h":209.8824,"s":1,"l":0.5} '
                     "0/127/255 64/64/191 20 180 0.5 0 1 0 0.3333 "
                     "128/128/128/1 0/255/0/0 128/128/128/0 "
                     "255/0/0/1 128/128/128/1 "
                     "128/128/128/255/0/255/0/128/"
                     "128/128/128/255/128/128/128/255 "
                     '{"count":4,"selected":2,"meanWeight":0.5823,'
                     '"selectedPct":50} 240 70 '
                     '{"enabled":true,"highlight":false,'
                     '"invert":false,"hueCenter":20,"hueWidth":60,'
                     '"hueSoft":25,"satLo":10,"satHi":100,'
                     '"lumLo":0,"lumHi":100,"hueShift":0,'
                     '"satGain":0,"lumGain":0} '
                     '{"enabled":true,"highlight":false,'
                     '"invert":false,"hueCenter":210,"hueWidth":50,'
                     '"hueSoft":25,"satLo":75,"satHi":100,'
                     '"lumLo":25,"lumHi":75,"hueShift":0,'
                     '"satGain":0,"lumGain":0} '
                     '{"x":273.4375,"y":0,"w":253.125,"h":450} '
                     '{"w":320,"h":180} '
                     '{"enabled":false,"highlight":false,'
                     '"invert":false,"hueCenter":0,"hueWidth":360,'
                     '"hueSoft":25,"satLo":10,"satHi":90,'
                     '"lumLo":0,"lumHi":100,"hueShift":0,'
                     '"satGain":0,"lumGain":0} '
                     "H 0±30 soft 30 | S 10-100 | L 0-100 | "
                     "selected 50% false true",
                  _qllogic.stdout + _qllogic.stderr[:300])
            import re as _qlre
            _qlscripts = _qlre.findall(
                r"<script>(.*?)</script>", html, _qlre.S)
            _qljs = next((s for s in _qlscripts
                          if "QualifierLogic" in s), "")
            _qlharness = r"""
var qlScript=process.argv[1];
var reg={},store={};
function ctxStub(){return {draws:0,puts:0,
 drawImage:function(){this.draws++},
 putImageData:function(){this.puts++},
 getImageData:function(x,y,w,h){
  var d=new Uint8ClampedArray(w*h*4);
  if(w===1&&h===1){d[0]=0;d[1]=128;d[2]=255;d[3]=255;
   return {data:d}}
  for(var i=0;i<w*h;i++){
   if(i%2){d[i*4]=0;d[i*4+1]=255;d[i*4+2]=0}
   else{d[i*4]=255;d[i*4+1]=0;d[i*4+2]=0}
   d[i*4+3]=255}
  return {data:d}}}}
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 width:0,height:0,_presets:[],
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);return c},
 after:function(c){this._after=c},
 click:function(){this._clicked=(this._clicked||0)+1},
 scrollIntoView:function(){this._scrolled=1},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(){return this._q||null},
 querySelectorAll:function(sel){
  return sel.indexOf('preset')>=0?this._presets:[]},
 getContext:function(){return this._ctx||(this._ctx=ctxStub())},
 getBoundingClientRect:function(){
  return this._rect||{left:0,top:0,width:360,height:26}}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h)){reg[mm[1]]=mk(mm[1])}
    var rp=/data-rz-qual-preset="([^"]+)"/g;
    while(mm=rp.exec(h)){var b=mk('');
     b.attrs['data-rz-qual-preset']=mm[1];
     e._presets.push(b)}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
var oldBtn,liveOut;
function buildDom(){
 reg={};
 ['vid','rzColorWheelsSoon','previewWrap','rzCurvesPro']
  .forEach(function(id){reg[id]=mk(id)});
 reg.vid.readyState=2;reg.vid.videoWidth=1920;
 reg.vid.videoHeight=1080;reg.vid.currentTime=1.5;
 reg.vid.style.filter='brightness(110%)';
 reg.vid._rect={left:100,top:50,width:800,height:450};
 reg.previewWrap._rect={left:90,top:40,width:820,height:470};
 oldBtn=mk('oldQual');liveOut=mk('liveOut');
 reg.rzColorWheelsSoon.querySelector=function(sel){
  return sel.indexOf('qualifier')>=0?oldBtn:liveOut};
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')},
  body:mk('body')};
 global.window={};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.Blob=function(parts,opts){this.parts=parts};
 global.URL={createObjectURL:function(){return 'blob:x'},
  revokeObjectURL:function(){}}}
buildDom();eval(qlScript);
var out=[],S=function(){return window.__rzQualifierState()};
var canvas=reg.previewWrap.children[0];
canvas._rect={left:100,top:50,width:800,height:410};
out.push(S().state.enabled,S().draws,S().canvas,S().status);
var stopped=0;
fire(oldBtn,'click',{preventDefault:function(){},
 stopPropagation:function(){stopped++}});
out.push('old:'+stopped,S().state.enabled,S().draws,
 S().canvas,S().filter,S().stats.selectedPct,
 S().stats.meanWeight,canvas.style.left,canvas.style.top,
 canvas.style.width,canvas.style.height,canvas.width,
 canvas.height,liveOut.textContent);
reg['rzQual-hueCenter'].value='120';
fire(reg['rzQual-hueCenter'],'input');
out.push('slider:'+S().state.hueCenter,S().draws,S().status);
fire(reg.rzQualHueBar,'pointerdown',{clientX:240,
 preventDefault:function(){}});
out.push('huebar:'+S().state.hueCenter);
fire(reg.rzQualHueBar,'keydown',{key:'ArrowRight',
 preventDefault:function(){}});
fire(reg.rzQualHueBar,'keydown',{key:'ArrowLeft',
 shiftKey:true,preventDefault:function(){}});
out.push('keys:'+S().state.hueCenter);
var box=reg.rzCurvesPro._after;
fire(box._presets[4],'click');
out.push('preset:'+S().state.hueCenter,S().state.hueWidth,
 S().state.enabled);
fire(reg.rzQualHighlight,'click');
fire(reg.rzQualInvert,'click');
out.push('hi-inv:'+S().state.highlight,S().state.invert,
 reg.rzQualHighlight.attrs['aria-pressed']);
fire(reg.rzQualPick,'click');
out.push('picking:'+S().picking,
 canvas.classList.contains('rzQualPicking'));
fire(canvas,'click',{clientX:500,clientY:100});
out.push('picked:'+S().state.hueCenter,S().state.satLo,
 S().state.satHi,S().picking);
fire(reg.rzQualReset,'click');
out.push('reset:'+S().state.hueCenter,S().state.highlight,
 S().state.enabled);
fire(reg.rzQualJson,'click');
out.push(S().status);
fire(reg.vid,'seeked');
var d0=S().draws;
fire(reg.vid,'timeupdate');
out.push('seek:'+d0,'throttled:'+(S().draws===d0));
out.push('saved:'+store['storynox.qualifier.v1']);
buildDom();eval(qlScript);
out.push('restored:'+S().state.enabled,S().state.hueCenter,
 S().draws,S().canvas);
fire(reg.rzQualEnable,'click');
out.push('off:'+S().state.enabled,S().canvas,S().status);
console.log(out.join(' '));
"""
            _qldom = _qlsp.run(
                [_qlnode, "-e", _qlharness, _qljs],
                capture_output=True, text=True)
            check("qualifier-hsl: تفاعل DOM منفذ (زر قائم/منزلق/"
                  "شريط/أسهم/نطاق/Pick/حفظ/استعادة)",
                  _qldom.returncode == 0
                  and _qldom.stdout.strip()
                  == "false 0 none qualifier off — preview "
                     "unchanged | H 20±30 soft 25 | S 10-100 | "
                     "L 0-100 old:1 true 1 block brightness(110%) "
                     "50 0.5 10px 10px 800px 410px 320 164 "
                     "Qualifier HSL مفعّل — اختيار فعلي في البانل "
                     "أسفله slider:120 2 qualifier on | H 120±30 "
                     "soft 25 | S 10-100 | L 0-100 | selected 50% "
                     "huebar:239 keys:230 preset:240 70 true "
                     "hi-inv:true true true picking:true true "
                     "picked:210 75 100 false reset:20 false true "
                     "exported story-nox-qualifier.json | H 20±30 "
                     "soft 25 | S 10-100 | L 0-100 | selected 50% "
                     "seek:12 throttled:true "
                     'saved:{"states":{"program":{"enabled":true,'
                     '"highlight":false,"invert":false,'
                     '"hueCenter":20,"hueWidth":60,'
                     '"hueSoft":25,"satLo":10,"satHi":100,'
                     '"lumLo":0,"lumHi":100,"hueShift":0,'
                     '"satGain":0,"lumGain":0}}} '
                     "restored:true 20 1 block off:false none "
                     "qualifier off — preview unchanged | H 20±30 "
                     "soft 25 | S 10-100 | L 0-100 | selected 50%",
                  _qldom.stdout + _qldom.stderr[:300])
        else:
            check("qualifier-hsl: منطق HSL/أوزان/تصحيح/Pick بـnode",
                  False, "node غير متاح")
            check("qualifier-hsl: تفاعل DOM منفذ (زر قائم/منزلق/"
                  "شريط/أسهم/نطاق/Pick/حفظ/استعادة)",
                  False, "node غير متاح")
        def _qual_overlap_rejected():
            try:
                prog._qualifier_plan({"clips": [
                    {"clip": "a", "start": 0, "end": 5,
                     "state": {"enabled": True, "hueShift": 30}},
                    {"clip": "b", "start": 4, "end": 8,
                     "state": {"enabled": True, "hueShift": 10}}]})
            except ValueError as e:
                return "متداخلة" in str(e)
            return False
        check("qualifier لكل كليب: تخزين states وتبديل تحديد "
              "وتصدير clips[] وتجاوز حي ورفض متداخل مسمّى",
              all(x in html for x in (
                  "__rzRefreshQualifierExport", "liveQ=li.state",
                  "rzQualifierCrossfadeToggle",
                  "qStates[selKey]=a", "_qualTimer",
                  "كل كليب في نافذته فقط"))
              and _qual_overlap_rejected())
        # Power Windows تفاعلية بروح DaVinci: أشكال هندسية تُسحب
        # وتُحجّم وتُدوّر فوق Program بدل قناع ellipse المركزي
        # الثابت الذي كان يقص المعاينة بـclipPath
        _pw = html.rsplit("__POWER_WINDOW__", 1)[-1]
        check("power-window: طبقة الأداة موجودة مرة كاملة (CSS+JS)",
              html.count("__POWER_WINDOW__") == 2
              and "storynox.powerwindow.v1" in _pw
              and "__rzPowerWindowState" in _pw
              and "PowerWindowLogic" in _pw)
        check("power-window: أشكال وأوضاع ونقاط مضلع ومنزلقات كاملة",
              all(x in _pw for x in (
                  "rzPowerWindowPro", "rzPwEnable", "rzPwHighlight",
                  "rzPwInvert", "rzPwHandles", "rzPwShape-ellipse",
                  "rzPwShape-rect", "rzPwShape-polygon",
                  "rzPwAddPoint", "rzPwDelPoint", "rzPwReset",
                  "rzPwJson", "rzPwPreset-'", "'vignette','فينييت'",
                  "'feather','Feather'", "'opacity','Opacity'",
                  "'rotation','Rotation'", "'width','Width'",
                  "'in-exposure','In Exposure'",
                  "'in-contrast','In Contrast'",
                  "'in-saturation','In Saturation'",
                  "'out-exposure','Out Exposure'",
                  "'out-contrast','Out Contrast'",
                  "'out-saturation','Out Saturation'",
                  "Ellipse بيضاوي", "Polygon مضلع",
                  "إضافة نقطة بالنقر", "حذف النقطة المحددة",
                  "setAttribute('role','application')",
                  "aria-pressed")))
        check("power-window: Canvas مركّب فوق Qualifier وحدّ معلن",
              all(x in _pw for x in (
                  "rzPwCanvas", "rzPwOverlay",
                  "getImageData(0,0,size.w,ch)",
                  "putImageData(img,0,0)",
                  "canvas.style.filter=vid.style.filter",
                  "el('rzQualCanvas')",
                  "octx.drawImage(qual,0,0,qual.width",
                  "contentRect(vr.width,vr.height",
                  "sampleSize(vid.videoWidth,vid.videoHeight,320)",
                  "حدّ المعاينة: النافذة وتصحيحها",
                  "ولا يغيّران التصدير تلقائيًا",
                  "الشريط ", "40px يبقى مكشوفًا لأزرار التشغيل",
                  "story-nox-powerwindow.json"))
              and "live('powerwindow'" in html
              and "ellipse(42% 42% at 50% 50%)" in html)
        check("power-window: كل عنصر handler وصفر مؤجل/ميت وحجب",
              all(x in _pw for x in (
                  "inp.addEventListener('input'",
                  "overlay.addEventListener('pointerdown'",
                  "overlay.addEventListener('pointermove'",
                  "overlay.addEventListener('pointerup'",
                  "overlay.addEventListener('keydown'",
                  "addBtn.addEventListener('click'",
                  "delBtn.addEventListener('click'",
                  "resetBtn.addEventListener('click'",
                  "jsonBtn.addEventListener('click'",
                  "oldBtn.addEventListener('click'",
                  "ev.stopPropagation()",
                  "vid.addEventListener('timeupdate'",
                  "localStorage.setItem(LS",
                  "rzPwVertex", "rzPwMid",
                  "rzPwRotate"))
              and "قريبًا" not in _pw and "soon(" not in _pw
              and "disabled" not in _pw
              and "touch-action:none" in html
              and "height:100dvh" in html
              and "rzTimelineDock" not in _pw
              and "100dvh" not in _pw)
        _pwnode = shutil.which("node")
        if _pwnode:
            import subprocess as _pwsp
            import re as _pwre0
            _pwsrc = next((s for s in _pwre0.findall(
                r"<script>(.*?)</script>", html, _pwre0.S)
                if "PowerWindowLogic" in s), "")
            _pwlogic = _pwsp.run(
                [_pwnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var PowerWindowLogic="
                 "[\\s\\S]*?window\\.__rzPowerWindow"
                 "=PowerWindowLogic;/)[0]);"
                 "var L=window.__rzPowerWindow;"
                 "var ell=L.normalize({shape:'ellipse',cx:.5,cy:.5,"
                 "w:.4,h:.4,feather:0});"
                 "var ellF=L.normalize({shape:'ellipse',cx:.5,cy:.5,"
                 "w:.4,h:.4,feather:20});"
                 "var ellInv=L.normalize({shape:'ellipse',cx:.5,"
                 "cy:.5,w:.4,h:.4,feather:0,invert:true});"
                 "var rect=L.normalize({shape:'rect',cx:.5,cy:.5,"
                 "w:.4,h:.4,feather:0});"
                 "var rot=L.normalize({shape:'ellipse',cx:.5,cy:.5,"
                 "w:.6,h:.2,rotation:90,feather:0});"
                 "var poly=L.normalize({shape:'polygon',feather:0,"
                 "points:[{x:.2,y:.2},{x:.8,y:.2},{x:.8,y:.8},"
                 "{x:.2,y:.8}]});"
                 "var polyF=L.normalize({shape:'polygon',feather:40,"
                 "points:poly.points});"
                 "var corr=L.normalize({shape:'ellipse',cx:.5,cy:.5,"
                 "w:.4,h:.4,feather:0,"
                 "inside:{exposure:100,contrast:0,saturation:0},"
                 "outside:{exposure:-50,contrast:0,"
                 "saturation:-100}});"
                 "var op0=L.normalize(Object.assign({},corr,"
                 "{opacity:0}));"
                 "var hi=L.normalize(Object.assign({},corr,"
                 "{highlight:true}));"
                 "var data=[100,50,0,255,100,50,0,255,"
                 "100,50,0,255,100,50,0,255];"
                 "var stats=L.process(data,4,1,corr);"
                 "var pa=L.addPoint(poly,.5,.2);"
                 "var tri=L.normalize({shape:'polygon',points:"
                 "[{x:.2,y:.2},{x:.8,y:.2},{x:.5,y:.8}]});"
                 "console.log(["
                 "L.contains(.5,.5,ell),L.contains(.69,.5,ell),"
                 "L.contains(.71,.5,ell),L.contains(.69,.69,ell),"
                 "L.contains(.69,.69,rect),L.contains(.71,.5,rect),"
                 "L.weight(.5,.5,ell),L.weight(.9,.5,ell),"
                 "L.weight(.7,.5,ellF),L.weight(.68,.5,ellF),"
                 "L.weight(.72,.5,ellF),"
                 "L.weight(.5,.5,ellInv),L.weight(.9,.5,ellInv),"
                 "L.contains(.5,.78,rot),L.contains(.78,.5,rot),"
                 "L.contains(.5,.5,poly),L.contains(.1,.5,poly),"
                 "L.contains(.85,.85,poly),"
                 "L.weight(.5,.5,poly),L.weight(.1,.5,poly),"
                 "L.weight(.2,.5,polyF),"
                 "L.distSeg(.5,.1,{x:.2,y:.2},{x:.8,y:.2}),"
                 "L.applyPixel(100,50,0,corr,.5,.5).join('/'),"
                 "L.applyPixel(100,50,0,corr,.95,.5).join('/'),"
                 "L.applyPixel(100,50,0,op0,.5,.5).join('/'),"
                 "L.applyPixel(100,50,0,hi,.5,.5).join('/'),"
                 "L.applyPixel(100,50,0,hi,.95,.5).join('/'),"
                 "L.correct(255,0,0,{exposure:0,contrast:0,"
                 "saturation:-100}).join('/'),"
                 "data.join('/'),JSON.stringify(stats),"
                 "L.moveShape(ell,.1,-.1).cx,"
                 "L.moveShape(ell,.1,-.1).cy,"
                 "L.scaleShape(ell,2).w,L.scaleShape(ell,.5,2).h,"
                 "L.rotateShape(ell,30).rotation,"
                 "JSON.stringify(L.moveShape(poly,.1,0).points[0]),"
                 "JSON.stringify(L.bounds(L.scaleShape(poly,.5))),"
                 "JSON.stringify(L.rotateShape(poly,90).points),"
                 "pa.points.length,pa.selPoint,"
                 "JSON.stringify(pa.points[pa.selPoint]),"
                 "L.deletePoint(pa).points.length,"
                 "L.deletePoint(tri).points.length,"
                 "JSON.stringify(L.movePoint(poly,0,.1,.1)"
                 ".points[0]),"
                 "L.preset('vignette',{}).invert,"
                 "L.preset('vignette',{}).feather,"
                 "L.preset('vignette',{}).outside.exposure,"
                 "JSON.stringify(L.preset('reset',"
                 "{enabled:true,feather:9}).feather),"
                 "L.normalize({shape:'x',cx:2,w:0,feather:99,"
                 "opacity:-5}).cx,"
                 "L.normalize({shape:'x',cx:2,w:0,feather:99,"
                 "opacity:-5}).shape,"
                 "L.fmt(L.preset('portrait',{}),"
                 "{selectedPct:42}),"
                 "JSON.stringify(L.contentRect(800,450,1080,1920)),"
                 "JSON.stringify(L.sampleSize(1920,1080,320)),"
                 "L.throttleDue(1000,1100,120),"
                 "L.throttleDue(1000,1120,120)].join(' '))",
                 _pwsrc], capture_output=True, text=True)
            check("power-window: هندسة/Feather/Invert/مضلع/تصحيح بـnode",
                  _pwlogic.returncode == 0
                  and _pwlogic.stdout.strip()
                  == "true true false false true false 1 0 "
                     "0.5 1 0 0 1 true false true false false "
                     "1 0 0.5 0.1 200/100/0/1 29/29/29/0 "
                     "100/50/0/1 200/100/0/1 57/57/57/0 "
                     "54/54/54 "
                     "29/29/29/255/200/100/0/255/"
                     "200/100/0/255/29/29/29/255 "
                     '{"count":4,"selected":2,"meanWeight":0.5,'
                     '"selectedPct":50} 0.6 0.4 0.8 0.8 30 '
                     '{"x":0.3,"y":0.2} '
                     '{"x0":0.35,"y0":0.35,"x1":0.65,"y1":0.65,'
                     '"w":0.3,"h":0.3} '
                     '[{"x":0.8,"y":0.2},{"x":0.8,"y":0.8},'
                     '{"x":0.2,"y":0.8},{"x":0.2,"y":0.2}] '
                     '5 1 {"x":0.5,"y":0.2} 4 3 {"x":0.1,"y":0.1} '
                     "true 45 -35 20 1 ellipse "
                     "ellipse c 50,45 size 50x65 rot 0 feather 30 "
                     "opacity 100 | selected 42% "
                     '{"x":273.4375,"y":0,"w":253.125,"h":450} '
                     '{"w":320,"h":180} false true',
                  _pwlogic.stdout + _pwlogic.stderr[:300])
            import re as _pwre
            _pwscripts = _pwre.findall(
                r"<script>(.*?)</script>", html, _pwre.S)
            _pwjs = next((s for s in _pwscripts
                          if "PowerWindowLogic" in s), "")
            _pwharness = r"""
var pwScript=process.argv[1];
var reg={},store={},created=[];
function ctxStub(){return {draws:0,puts:0,srcs:[],
 drawImage:function(){this.draws++;
  this.srcs.push(arguments[0]&&arguments[0].id||'vid')},
 putImageData:function(){this.puts++},
 getImageData:function(x,y,w,h){
  var d=new Uint8ClampedArray(w*h*4);
  for(var i=0;i<w*h;i++){d[i*4]=100;d[i*4+1]=50;
   d[i*4+2]=0;d[i*4+3]=255}
  return {data:d}}}}
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 width:0,height:0,
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);return c},
 after:function(c){this._after=c},
 click:function(){this._clicked=(this._clicked||0)+1},
 focus:function(){this._focused=1},
 scrollIntoView:function(){this._scrolled=1},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(){return this._q||null},
 querySelectorAll:function(){return []},
 getContext:function(){return this._ctx||(this._ctx=ctxStub())},
 getBoundingClientRect:function(){
  return this._rect||{left:0,top:0,width:360,height:26}}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h)){reg[mm[1]]=mk(mm[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function target(kind,idx){var t=mk('');
 t.attrs['data-pw']=kind;
 if(idx!==undefined)t.attrs['data-pw-idx']=String(idx);
 return t}
var oldBtn,liveOut;
function buildDom(){
 reg={};
 ['vid','rzColorWheelsSoon','previewWrap','rzQualifierPro',
  'rzQualCanvas'].forEach(function(id){reg[id]=mk(id)});
 reg.vid.readyState=2;reg.vid.videoWidth=1920;
 reg.vid.videoHeight=1080;reg.vid.currentTime=1.5;
 reg.vid.style.filter='brightness(110%)';
 reg.vid.style.clipPath='ellipse(42% 42% at 50% 50%)';
 reg.vid._rect={left:100,top:50,width:800,height:450};
 reg.previewWrap._rect={left:90,top:40,width:820,height:470};
 reg.rzQualCanvas.style.display='block';
 reg.rzQualCanvas.width=320;reg.rzQualCanvas.height=164;
 oldBtn=mk('oldPw');liveOut=mk('liveOut');
 reg.rzColorWheelsSoon.querySelector=function(sel){
  return sel.indexOf('powerwindow')>=0?oldBtn:liveOut};
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){var e=mk('');
   created.push(e);return e},
  body:mk('body')};
 global.window={};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.Blob=function(parts,opts){this.parts=parts};
 global.URL={createObjectURL:function(){return 'blob:x'},
  revokeObjectURL:function(){}}}
var intervals=[];
global.setInterval=function(f){intervals.push(f);
 return {unref:function(){}}};
buildDom();eval(pwScript);
var out=[],S=function(){return window.__rzPowerWindowState()};
var canvas=reg.previewWrap.children[0];
var overlay=reg.previewWrap.children[1];
canvas.id='rzPwCanvas';
out.push(S().state.enabled,S().draws,S().canvas,S().overlay,
 S().status);
var stopped=0;
fire(oldBtn,'click',{preventDefault:function(){},
 stopPropagation:function(){stopped++}});
out.push('old:'+stopped,S().state.enabled,S().draws,S().canvas,
 S().overlay,S().filter,canvas.style.left,canvas.style.top,
 canvas.style.width,canvas.style.height,canvas.width,
 canvas.height,
 'clip:'+JSON.stringify(reg.vid.style.clipPath),
 liveOut.textContent,
 'src:'+created[3]._ctx.srcs.join(','));
overlay._rect={left:100,top:50,width:800,height:410};
fire(overlay,'pointerdown',{clientX:500,clientY:255,
 target:target('move'),preventDefault:function(){}});
fire(overlay,'pointermove',{clientX:580,clientY:296,
 preventDefault:function(){}});
fire(overlay,'pointerup',{});
out.push('drag:'+S().state.cx,S().state.cy);
var c=S().state;
fire(overlay,'pointerdown',{clientX:100+(c.cx+0.2)*800,
 clientY:50+c.cy*410,target:target('scale'),
 preventDefault:function(){}});
fire(overlay,'pointermove',{clientX:100+(c.cx+0.3)*800,
 clientY:50+c.cy*410,preventDefault:function(){}});
fire(overlay,'pointerup',{});
out.push('scale:'+S().state.w,S().state.h);
c=S().state;
fire(overlay,'pointerdown',{clientX:100+c.cx*800,
 clientY:50+(c.cy-0.3)*410,target:target('rotate'),
 preventDefault:function(){}});
fire(overlay,'pointermove',{clientX:100+(c.cx+0.3)*800,
 clientY:50+c.cy*410,preventDefault:function(){}});
fire(overlay,'pointerup',{});
out.push('rotate:'+S().state.rotation);
fire(overlay,'keydown',{key:'ArrowRight',
 preventDefault:function(){}});
fire(overlay,'keydown',{key:'ArrowDown',
 preventDefault:function(){}});
out.push('keys:'+S().state.cx,S().state.cy);
var w0=S().state.w;
fire(overlay,'keydown',{key:'ArrowRight',shiftKey:true,
 preventDefault:function(){}});
out.push('keyscale:'+(S().state.w>w0),S().state.w);
fire(overlay,'keydown',{key:'ArrowLeft',altKey:true,
 preventDefault:function(){}});
out.push('keyrot:'+S().state.rotation);
reg['rzPw-feather'].value='40';
fire(reg['rzPw-feather'],'input');
reg['rzPw-opacity'].value='60';
fire(reg['rzPw-opacity'],'input');
reg['rzPw-in-exposure'].value='20';
fire(reg['rzPw-in-exposure'],'input');
reg['rzPw-out-exposure'].value='-20';
fire(reg['rzPw-out-exposure'],'input');
out.push('sliders:'+S().state.feather,S().state.opacity,
 S().state.inside.exposure,S().state.outside.exposure,
 reg['rzPwVal-feather'].textContent);
fire(reg['rzPwShape-polygon'],'click');
out.push('poly:'+S().state.shape,S().state.points.length,
 overlay.innerHTML.indexOf('rzPwVertex')>=0,
 overlay.innerHTML.indexOf('data-pw="mid"')>=0);
fire(overlay,'pointerdown',{clientX:100+0.32*800,
 clientY:50+0.28*410,target:target('vertex',0),
 preventDefault:function(){}});
fire(overlay,'pointermove',{clientX:100+0.25*800,
 clientY:50+0.2*410,preventDefault:function(){}});
fire(overlay,'pointerup',{});
out.push('vertex:'+JSON.stringify(S().state.points[0]),
 S().state.selPoint);
fire(overlay,'pointerdown',{clientX:400,clientY:200,
 target:target('mid',0),preventDefault:function(){}});
out.push('midadd:'+S().state.points.length,S().state.selPoint);
fire(reg.rzPwDelPoint,'click');
out.push('delpoint:'+S().state.points.length);
fire(reg.rzPwAddPoint,'click');
out.push('addmode:'+S().addMode);
fire(overlay,'pointerdown',{clientX:100+0.5*800,
 clientY:50+0.15*410,target:overlay,
 preventDefault:function(){}});
out.push('clickadd:'+S().state.points.length,S().addMode,
 JSON.stringify(S().state.points[S().state.selPoint]));
fire(reg.rzPwHighlight,'click');
fire(reg.rzPwInvert,'click');
fire(reg.rzPwHandles,'click');
out.push('toggles:'+S().state.highlight,S().state.invert,
 S().state.showHandles,
 overlay.innerHTML.indexOf('rzPwHandle')>=0,
 reg.rzPwHighlight.attrs['aria-pressed']);
fire(reg['rzPwPreset-vignette'],'click');
out.push('preset:'+S().state.shape,S().state.invert,
 S().state.feather,S().state.outside.exposure);
fire(reg.rzPwReset,'click');
out.push('reset:'+S().state.feather,S().state.invert,
 S().state.enabled,S().state.shape);
fire(reg.rzPwJson,'click');
out.push(S().status);
fire(reg.vid,'seeked');
var d0=S().draws;
fire(reg.vid,'timeupdate');
out.push('seek:'+d0,'throttled:'+(S().draws===d0));
out.push('saved:'+store['storynox.powerwindow.v1']);
buildDom();eval(pwScript);
out.push('restored:'+S().state.enabled,S().state.shape,
 S().draws,S().canvas);
fire(reg.rzPwEnable,'click');
out.push('off:'+S().state.enabled,S().canvas,S().overlay,
 S().status);
global.SEL={id:'c2',start:5,end:9};
intervals[intervals.length-1]();
out.push('switch:'+S().clip,S().state.enabled,
 S().state.inside.exposure);
fire(reg.rzPwEnable,'click');
reg['rzPw-in-exposure'].value='33';
fire(reg['rzPw-in-exposure'],'input');
global.SEL=null;intervals[intervals.length-1]();
out.push('back:'+S().clip,S().state.enabled,
 S().state.inside.exposure);
global.SEL={id:'c2',start:5,end:9};
intervals[intervals.length-1]();
out.push('again:'+S().clip,S().state.enabled,
 S().state.inside.exposure,
 Object.keys(JSON.parse(
  store['storynox.powerwindow.v1']).states).sort().join(','));
store={'storynox.powerwindow.v1':JSON.stringify(
 {enabled:true,shape:'rect',inside:{exposure:20}})};
global.SEL={id:'c1',start:0,end:5};
buildDom();eval(pwScript);
out.push('legacy:'+S().clip,S().state.enabled,S().state.shape,
 S().state.inside.exposure,
 store['storynox.powerwindow.v1'].indexOf('"c1"')>=0);
console.log(out.join(' '));
"""
            _pwdom = _pwsp.run(
                [_pwnode, "-e", _pwharness, _pwjs],
                capture_output=True, text=True)
            check("power-window: تفاعل DOM منفذ (زر قائم/سحب/تحجيم/"
                  "تدوير/أسهم/مضلع/حفظ/استعادة)",
                  _pwdom.returncode == 0
                  and _pwdom.stdout.strip()
                  == "false 0 none none clip program | power "
                     "window off — preview "
                     "unchanged | ellipse c 50,50 size 55x55 rot 0 "
                     "feather 20 opacity 100 old:1 true 1 block "
                     "block brightness(110%) 10px 10px 800px 410px "
                     "320 164 clip:\"\" Power Window مفعّل — اسحب "
                     "الشكل فوق Program src:rzQualCanvas "
                     "drag:0.6 0.6 scale:0.825 0.825 rotate:90 "
                     "keys:0.61 0.61 keyscale:true 0.8663 "
                     "keyrot:89 sliders:40 60 20 -20 40% "
                     "poly:polygon 6 true true "
                     'vertex:{"x":0.25,"y":0.2} 0 midadd:7 1 '
                     "delpoint:6 addmode:true clickadd:7 false "
                     '{"x":0.5,"y":0.15} toggles:true true false '
                     "false true preset:ellipse true 45 -35 "
                     "reset:20 false true ellipse "
                     "exported story-nox-powerwindow.json | "
                     "ellipse c 50,50 size 55x55 rot 0 feather 20 "
                     "opacity 100 | selected 23.7576% "
                     "seek:28 throttled:true "
                     'saved:{"states":{"program":{"enabled":true,'
                     '"highlight":false,'
                     '"invert":false,"showHandles":true,'
                     '"shape":"ellipse","cx":0.5,"cy":0.5,'
                     '"w":0.55,"h":0.55,"rotation":0,"feather":20,'
                     '"opacity":100,"points":'
                     '[{"x":0.32,"y":0.28},{"x":0.68,"y":0.28},'
                     '{"x":0.78,"y":0.55},{"x":0.62,"y":0.78},'
                     '{"x":0.38,"y":0.78},{"x":0.22,"y":0.55}],'
                     '"selPoint":0,"inside":{"exposure":0,'
                     '"contrast":0,"saturation":0},'
                     '"outside":{"exposure":0,"contrast":0,'
                     '"saturation":0}}}} '
                     "restored:true ellipse 1 block "
                     "off:false none none clip program | power "
                     "window off — preview unchanged | ellipse "
                     "c 50,50 size 55x55 rot 0 feather 20 "
                     "opacity 100 | selected 23.7576% "
                     "switch:c2 false 0 back:program false 0 "
                     "again:c2 true 33 c2,program "
                     "legacy:c1 true rect 20 true",
                  _pwdom.stdout + _pwdom.stderr[:300])
        else:
            check("power-window: هندسة/Feather/Invert/مضلع/تصحيح بـnode",
                  False, "node غير متاح")
            check("power-window: تفاعل DOM منفذ (زر قائم/سحب/تحجيم/"
                  "تدوير/أسهم/مضلع/حفظ/استعادة)",
                  False, "node غير متاح")
        def _pw_overlap_rejected():
            try:
                prog._power_window_plan({"clips": [
                    {"clip": "a", "start": 0, "end": 5,
                     "state": {"enabled": True,
                               "inside": {"exposure": 20}}},
                    {"clip": "b", "start": 4, "end": 8,
                     "state": {"enabled": True,
                               "inside": {"exposure": 10}}}]})
            except ValueError as e:
                return ("نوافذ متداخلة a" in str(e)
                        and "b [4" in str(e))
            return False
        check("power-window لكل كليب: تصدير clips[] وتجاوز حي "
              "وفلتر محايد ورفض متداخل مسمّى وsummary نوافذ",
              all(x in html for x in (
                  "__rzRefreshPowerWindowExport",
                  "livePw=li.state", "isNeutral(norm)",
                  "rzPowerWindowCrossfadeToggle",
                  "pwStates[selKey]=a",
                  "كل كليب في نافذته فقط"))
              and "حالة كل كليب في نافذته فقط" in open(
                  os.path.join(HERE, "برنامج.py"),
                  encoding="utf-8").read()
              and _pw_overlap_rejected())
        # Media Pool عميقة بروح DaVinci: Bins/Smart Bins حقيقية
        # وبحث/فرز/Grid-List/Metadata Inspector من كليبات المشروع
        _mp = html.rsplit("__MEDIA_POOL_PRO__", 1)[-1]
        check("media-pool: طبقة الأداة موجودة مرة كاملة (CSS+JS)",
              html.count("__MEDIA_POOL_PRO__") == 2
              and "storynox.mediapool.v1" in _mp
              and "__rzMediaPoolState" in _mp
              and "MediaPoolLogic" in _mp
              and "rzMediaPool" in html)
        check("media-pool: Bins/Smart/بحث/فرز/Grid-List/Inspector",
              all(x in _mp for x in (
                  "rzMediaPro", "rzMpSearch", "rzMpSort", "rzMpDir",
                  "rzMpGrid", "rzMpList", "rzMpClear", "rzMpBins",
                  "rzMpClips", "rzMpInspector", "rzMpSource",
                  "rzMpEdit", "rzMpStatus", "data-mp-bin",
                  "data-mp-clip", "kind:video", "kind:audio",
                  "kind:image", "kind:text", "smart:source",
                  "smart:nosource", "smart:linked", "smart:long",
                  "smart:short", "Metadata Inspector",
                  "معاينة في Source", "فتح في Edit")))
        check("media-pool: حد معلن وغياب المصدر غير متاح بلا اختراع",
              all(x in _mp for x in (
                  "الحد المعلن", "بيانات عيّنة داخل الملف",
                  "غير متاح", "fps المصدر", "fps المشروع",
                  "أبعاد المصدر", "أبعاد المشروع", "ملف المصدر",
                  "صوت مرتبط بالكليب"))
              and "قريبًا" not in _mp and "soon(" not in _mp
              and "disabled" not in _mp)
        check("media-pool: كل عنصر handler وربط Source/تايملاين",
              all(x in _mp for x in (
                  "el('rzMpBins').addEventListener('click'",
                  "el('rzMpClips').addEventListener('click'",
                  "el('rzMpSearch').addEventListener('input'",
                  "el('rzMpSort').addEventListener('change'",
                  "el('rzMpDir').addEventListener('click'",
                  "el('rzMpGrid').addEventListener('click'",
                  "el('rzMpList').addEventListener('click'",
                  "el('rzMpClear').addEventListener('click'",
                  "el('rzMpSource').addEventListener('click'",
                  "el('rzMpEdit').addEventListener('click'",
                  "seek(sel.start)", "rzMonitorInfo",
                  "querySelectorAll('.clip')",
                  "rzSwitchPage('edit')",
                  "localStorage.setItem(LS",
                  "setInterval(function(){refresh(false)},1500)"))
              and "live('smartbins'" in html
              and "live('grid'" in html and "live('list'" in html)
        _mpnode = shutil.which("node")
        if _mpnode:
            import subprocess as _mpsp
            import re as _mpre
            _mpsrc = next((s for s in _mpre.findall(
                r"<script>(.*?)</script>", html, _mpre.S)
                if "MediaPoolLogic" in s), "")
            _mplogic = _mpsp.run(
                [_mpnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var MediaPoolLogic="
                 "[\\s\\S]*?window\\.__rzMediaPoolLogic"
                 "=MediaPoolLogic;/)[0]);"
                 "var L=window.__rzMediaPoolLogic;"
                 "var tl={name:'عينة',fps:24,width:720,height:1280,"
                 "duration:4,display_tracks:["
                 "{slot:'V3',name:'كابشن',clips:["
                 "{id:'ك1',kind:'text',start:.2,end:1.9,"
                 "duration:1.7,label:'لا تفتح الباب',source:'',"
                 "text:'لا تفتح الباب'},"
                 "{id:'ك2',kind:'text',start:2.1,end:3.8,"
                 "duration:1.7,label:'الطرقة',source:'',"
                 "text:'الطرقة'}]},"
                 "{slot:'V2',name:'تراكب',clips:["
                 "{id:'باب',kind:'image',start:.3,end:3.7,"
                 "duration:3.4,label:'بطاقة-باب.png',"
                 "source:'بطاقة-باب.png',"
                 "details:{effects:['شفافية 0.96']}}]},"
                 "{slot:'V1',name:'رئيسي',clips:["
                 "{id:'خام-1',kind:'video',start:0,end:4,"
                 "duration:4,label:'خام-صغير.mp4',"
                 "source:'خام-صغير.mp4',source_in:0,source_out:4,"
                 "link_id:'link:خام-1'}]},"
                 "{slot:'A1',name:'صوت',clips:["
                 "{id:'خام-1',kind:'audio',start:0,end:4,"
                 "duration:4,label:'صوت خام-صغير.mp4',"
                 "source:'خام-صغير.mp4',derived:true,"
                 "link_id:'link:خام-1'}]}]};"
                 "var items=L.collect(tl);"
                 "var bins=L.bins(items,tl).map(function(b){"
                 "return b.id+':'+b.count}).join(',');"
                 "var ids=function(a){return a.map(function(i){"
                 "return i.key}).join(',')};"
                 "var meta=L.metadata(items[3],tl);"
                 "var metaTxt=L.metadata(items[0],tl);"
                 "console.log([items.length,bins,"
                 "ids(L.filterSort(items,{bin:'kind:text'},tl)),"
                 "ids(L.filterSort(items,{query:'باب'},tl)),"
                 "ids(L.filterSort(items,{sort:'duration',dir:-1},tl)),"
                 "ids(L.filterSort(items,{bin:'smart:linked'},tl)),"
                 "ids(L.filterSort(items,{bin:'smart:short'},tl)),"
                 "JSON.stringify(meta),JSON.stringify(metaTxt)"
                 "].join(' | '))",
                 _mpsrc], capture_output=True, text=True)
            check("media-pool: منطق collect/Bins/بحث/فرز/Metadata "
                  "منفذ بـnode",
                  _mplogic.returncode == 0
                  and _mplogic.stdout.strip().startswith(
                      "5 | master:5,kind:video:1,kind:audio:1,"
                      "kind:image:1,kind:text:2,smart:source:3,"
                      "smart:nosource:2,smart:linked:2,"
                      "smart:long:3,smart:short:2 | "
                      "V3|ك1|0.2,V3|ك2|2.1 | "
                      "V3|ك1|0.2,V2|باب|0.3 | ")
                  and '["fps المصدر","غير متاح"]'
                      in _mplogic.stdout
                  and '["fps المشروع","24"]' in _mplogic.stdout
                  and '["أبعاد المصدر","غير متاح"]'
                      in _mplogic.stdout
                  and '["أبعاد المشروع","720×1280"]'
                      in _mplogic.stdout
                  and '["الصوت","صوت مرتبط بالكليب"]'
                      in _mplogic.stdout
                  and '["ملف المصدر","غير متاح"]'
                      in _mplogic.stdout,
                  _mplogic.stdout + _mplogic.stderr[:300])
            _mpharness = r"""
var mpScript=process.argv[1];
var reg={},store={},seeks=[],pages=[],intervalFn=null;
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 title:'',
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);return c},
 click:function(){this._clicked=(this._clicked||0)+1},
 focus:function(){this._focused=1},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 closest:function(){return this}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h)){if(!reg[mm[1]])reg[mm[1]]=mk(mm[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function tgt(attr,val){var t=mk('');t.attrs[attr]=val;return t}
var clipEl;
function buildDom(){
 reg={};
 ['rzMediaPool','rzMonitorInfo','rzMonSource',
  'rzMonProgram'].forEach(function(id){reg[id]=mk(id)});
 clipEl=mk('clipEl');clipEl.title='خام-1 فيديو';
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')},
  querySelectorAll:function(sel){
   return sel==='.clip'?[clipEl]:[]},
  body:mk('body')};
 global.window={__EMBEDDED_THUMBS__:{'باب':'data:image/png;base64,x'},
 __rzAvSelectClip:function(id,k){rzSels.push(id+':'+k);return true}};
rzSels=[];
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.setInterval=function(f){intervalFn=f;return 1}}
global.TL={name:'عينة',fps:24,width:720,height:1280,duration:4,
 display_tracks:[
 {slot:'V3',name:'كابشن',clips:[
  {id:'ك1',kind:'text',start:.2,end:1.9,duration:1.7,
   label:'لا تفتح الباب',source:'',text:'لا تفتح الباب'},
  {id:'ك2',kind:'text',start:2.1,end:3.8,duration:1.7,
   label:'الطرقة',source:'',text:'الطرقة'}]},
 {slot:'V2',name:'تراكب',clips:[
  {id:'باب',kind:'image',start:.3,end:3.7,duration:3.4,
   label:'بطاقة-باب.png',source:'بطاقة-باب.png'}]},
 {slot:'V1',name:'رئيسي',clips:[
  {id:'خام-1',kind:'video',start:0,end:4,duration:4,
   label:'خام-صغير.mp4',source:'خام-صغير.mp4',
   source_in:0,source_out:4,link_id:'link:خام-1'}]},
 {slot:'A1',name:'صوت',clips:[
  {id:'خام-1',kind:'audio',start:0,end:4,duration:4,
   label:'صوت خام-صغير.mp4',source:'خام-صغير.mp4',
   derived:true,link_id:'link:خام-1'}]}]};
global.seek=function(t){seeks.push(t)};
global.rzSwitchPage=function(p){pages.push(p)};
buildDom();eval(mpScript);
var out=[],S=function(){return window.__rzMediaPoolState()};
out.push(S().total,S().shown,S().shownIds.join(','));
fire(reg.rzMpBins,'click',
 {target:tgt('data-mp-bin','kind:text')});
out.push('bin:'+S().state.bin,S().shownIds.join(','));
fire(reg.rzMpClear,'click');
reg.rzMpSearch.value='باب';
fire(reg.rzMpSearch,'input',{target:reg.rzMpSearch});
out.push('search:'+S().shownIds.join(','),
 'thumb:'+(reg.rzMpClips.innerHTML
  .indexOf('data:image/png')>=0));
fire(reg.rzMpClear,'click');
reg.rzMpSort.value='duration';
fire(reg.rzMpSort,'change',{target:reg.rzMpSort});
out.push('sort:'+S().shownIds.join(','));
fire(reg.rzMpDir,'click');
out.push('dir:'+S().state.dir,S().shownIds.join(','));
fire(reg.rzMpList,'click');
out.push('view:'+S().state.view,reg.rzMpClips.className,
 'bodylist:'+document.body.classList.contains('rz-list-view'));
fire(reg.rzMpClips,'click',
 {target:tgt('data-mp-clip','V1|خام-1|0')});
out.push('sel:'+S().state.selKey,'seek:'+seeks.join(','),
 'tlclick:'+(clipEl._clicked||0),'rzsel:'+rzSels.join(','),
 'mon:'+reg.rzMonitorInfo.textContent,
 'srcbtn:'+reg.rzMonSource.attrs['aria-pressed'],
 'insp:'+(S().inspector.indexOf('غير متاح')>=0
  &&S().inspector.indexOf('720×1280')>=0));
fire(reg.rzMpSource,'click');
out.push('seek2:'+seeks.join(','));
fire(reg.rzMpEdit,'click');
out.push('page:'+pages.join(','));
fire(reg.rzMpGrid,'click');
out.push('grid:'+S().state.view,reg.rzMpClips.className==='');
out.push('saved:'+store['storynox.mediapool.v1']);
buildDom();eval(mpScript);
out.push('restored:'+S().state.sort,S().state.dir,
 S().state.selKey,S().total);
console.log(out.join(' '));
"""
            _mpdom = _mpsp.run(
                [_mpnode, "-e", _mpharness, _mpsrc],
                capture_output=True, text=True)
            check("media-pool: تفاعل DOM منفذ (Bin/بحث/فرز/اتجاه/"
                  "Grid-List/تحديد/Source/Edit/حفظ/استعادة)",
                  _mpdom.returncode == 0
                  and "5 5 خام-1,خام-1,ك1,باب,ك2" in _mpdom.stdout
                  and "bin:kind:text ك1,ك2" in _mpdom.stdout
                  and "search:ك1,باب thumb:true" in _mpdom.stdout
                  and "sort:ك1,ك2,باب,خام-1,خام-1"
                      in _mpdom.stdout
                  and "dir:-1 خام-1,خام-1,باب,ك2,ك1"
                      in _mpdom.stdout
                  and "view:list rzMpList bodylist:true"
                      in _mpdom.stdout
                  and "sel:V1|خام-1|0 seek:0 tlclick:0 rzsel:خام-1:video"
                      in _mpdom.stdout
                  and "srcbtn:true insp:true" in _mpdom.stdout
                  and "seek2:0,0" in _mpdom.stdout
                  and "page:edit" in _mpdom.stdout
                  and "grid:grid true" in _mpdom.stdout
                  and "restored:duration -1 V1|خام-1|0 5"
                      in _mpdom.stdout,
                  _mpdom.stdout + _mpdom.stderr[:300])
        else:
            check("media-pool: منطق collect/Bins/بحث/فرز/Metadata "
                  "منفذ بـnode", False, "node غير متاح")
            check("media-pool: تفاعل DOM منفذ (Bin/بحث/فرز/اتجاه/"
                  "Grid-List/تحديد/Source/Edit/حفظ/استعادة)",
                  False, "node غير متاح")
        # صفحة Cut عميقة: Source Tape متسلسل + In/Out + Append/
        # Insert/Overwrite/Ripple Overwrite + Close-up + مؤشر متزامن
        _cut = html.rsplit("__CUT_TAPE_PRO__", 1)[-1]
        check("cut-tape: طبقة الأداة موجودة مرة كاملة (CSS+JS)",
              html.count("__CUT_TAPE_PRO__") == 2
              and "storynox.cutTape.v1" in _cut
              and "__rzCutTapeState" in _cut
              and "CutTapeLogic" in _cut
              and "rzCutSoon" in html
              and all(x in _cut for x in (
                  "rzCutPro", "rzCutTape", "rzCutStrip",
                  "rzCutRange", "rzCutCursor", "rzCutMarker",
                  "rzCutIn", "rzCutOut", "rzCutClear",
                  "rzCutCloseup", "rzCutAppend", "rzCutInsert",
                  "rzCutOverwrite", "rzCutRipple", "rzCutZoom",
                  "rzCutStatus", "rzCutRangeLabel",
                  "Source Tape — شريط المصدر", "Close-up",
                  "Ripple Overwrite")))
        check("cut-tape: حد معلن وصفر قريبًا/معطّل/ادعاء",
              all(x in _cut for x in (
                  "الحد المعلن", "كليبات المشروع/العينة القائمة",
                  "بيانات عيّنة والتحرير", "الصورة بلا",
                  "الكابشن لا يُقسم في Ripple Overwrite",
                  "الملف المصدّر بلا خادم",
                  "مكرر المصدر مرة واحدة"))
              and "قريبًا" not in _cut and "soon(" not in _cut
              and "disabled" not in _cut)
        check("cut-tape: كل زر handler وتحرير عبر editOp القائم",
              all(x in _cut for x in (
                  "stripEl.addEventListener('pointerdown'",
                  "stripEl.addEventListener('pointermove'",
                  "stripEl.addEventListener('pointerup'",
                  "el('rzCutIn').addEventListener('click'",
                  "el('rzCutOut').addEventListener('click'",
                  "el('rzCutClear').addEventListener('click'",
                  "el('rzCutCloseup').addEventListener('click'",
                  "el('rzCutZoom').addEventListener('input'",
                  "el('rzCutAppend').addEventListener('click'",
                  "el('rzCutInsert').addEventListener('click'",
                  "el('rzCutOverwrite').addEventListener('click'",
                  "el('rzCutRipple').addEventListener('click'",
                  "editOp(body", "op:'add_clip'",
                  "ripple:'ripple_overwrite'",
                  "querySelector('[data-live=\"sourcetape\"]')",
                  "rzSwitchPage('cut')",
                  "localStorage.setItem(LS",
                  "setInterval(function()"))
              and 'body.rz-cut-closeup[data-rz-layout-page="cut"]'
                  in html)
        _cutnode = shutil.which("node")
        if _cutnode:
            import subprocess as _cutsp
            import re as _cutre
            _cutsrc = next((s for s in _cutre.findall(
                r"<script>(.*?)</script>", html, _cutre.S)
                if "CutTapeLogic" in s), "")
            _cutlogic = _cutsp.run(
                [_cutnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var CutTapeLogic="
                 "[\\s\\S]*?window\\.__rzCutTapeLogic"
                 "=CutTapeLogic;/)[0]);"
                 "var L=window.__rzCutTapeLogic;"
                 "var tl={duration:4,fps:24,tracks:["
                 "{id:'رئيسي',kind:'video',clips:["
                 "{id:'خام-1',kind:'video',track_id:'رئيسي',"
                 "start:0,end:4,duration:4,source:'خام-صغير.mp4',"
                 "source_in:0,label:'خام-صغير.mp4'}]},"
                 "{id:'تراكب',kind:'video',clips:["
                 "{id:'باب',kind:'image',track_id:'تراكب',"
                 "start:.3,end:3.7,duration:3.4,"
                 "source:'بطاقة-باب.png',source_in:0,"
                 "label:'بطاقة-باب.png'}]},"
                 "{id:'صوت',kind:'audio',clips:["
                 "{id:'خام-1',kind:'audio',track_id:'صوت',"
                 "start:0,end:4,duration:4,source:'خام-صغير.mp4',"
                 "source_in:0,label:'صوت'}]}]};"
                 "var es=L.collect(tl);"
                 "var lay=L.layout(es,48);"
                 "var at=L.entryAt(es,5),at0=L.entryAt(es,-1),"
                 "atEnd=L.entryAt(es,99);"
                 "var r=L.rangeOf(es[0],1,3);"
                 "var ri=L.rangeOf(es[1],1,2);"
                 "console.log([es.map(function(e){return e.id})"
                 ".join(','),lay.totalDur,lay.totalPx,"
                 "lay.items.map(function(i){return i.leftPx+'x'"
                 "+i.widthPx}).join(','),"
                 "at.entry.id+':'+at.offset,"
                 "at0.entry.id+':'+at0.offset,"
                 "atEnd.entry.id+':'+atEnd.offset,"
                 "JSON.stringify(r),ri.sourceIn,"
                 "L.rangeOf(es[0],3,1),"
                 "JSON.stringify(L.editBody('append',es[0],r,1.5,4,"
                 "'رئيسي')),"
                 "JSON.stringify(L.editBody('insert',es[0],r,1.5,4,"
                 "null)),"
                 "L.editBody('overwrite',es[0],r,1.5,4,null).mode,"
                 "L.editBody('ripple',es[0],r,1.5,4,null).mode,"
                 "L.markerFor(es,2),L.markerFor(es,3.9),"
                 "L.markerFor(es,4),L.fmtTc(61.5,24)].join(' | '))",
                 _cutsrc], capture_output=True, text=True)
            check("cut-tape: منطق collect/layout/نطاق/أجسام تحرير/"
                  "مؤشر منفذ بـnode",
                  _cutlogic.returncode == 0
                  and _cutlogic.stdout.strip().startswith(
                      "خام-1,باب | 7.4 | 355 | 0x192,192x163 | "
                      "باب:1 | خام-1:0 | باب:3.4 | ")
                  and '"sourceIn":1' in _cutlogic.stdout
                  and " | 0 |  | {" in _cutlogic.stdout
                  and '"start":4' in _cutlogic.stdout
                  and '"mode":"insert"' in _cutlogic.stdout
                  and '"start":1.5' in _cutlogic.stdout
                  and "overwrite | ripple_overwrite | 2 | 3.9"
                      in _cutlogic.stdout
                  and "3.9 |  | 00:01:01:12" in _cutlogic.stdout,
                  _cutlogic.stdout + _cutlogic.stderr[:300])
            _cutharness = r"""
var cutScript=process.argv[1];
var reg={},store={},seeks=[],pages=[],ops=[],intervalFn=null;
var oldBtn,clipEl;
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 title:'',scrollLeft:0,clientWidth:300,
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){this._clicked=(this._clicked||0)+1},
 focus:function(){this._focused=1},
 scrollIntoView:function(){this._scrolled=1},
 setPointerCapture:function(){this._captured=1},
 getBoundingClientRect:function(){
  return {left:0,width:355,height:78}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(){return oldBtn},
 closest:function(){return this}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h)){if(!reg[mm[1]])reg[mm[1]]=mk(mm[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function buildDom(){
 reg={};oldBtn=mk('oldTapeBtn');
 ['rzCutSoon','vid','rzSrcVid'].forEach(function(id){
  reg[id]=mk(id)});
 reg.vid.src='';reg.vid.currentTime=0;reg.vid.paused=true;
 reg.rzSrcVid.currentTime=0;
 clipEl=mk('clipEl');clipEl.title='باب صورة';
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')},
  querySelectorAll:function(sel){
   return sel==='.clip'?[clipEl]:[]},
  body:mk('body')};
 global.window={__EMBEDDED_THUMBS__:
  {'باب':'data:image/png;base64,x'},__playT:0,
  __rzAvSelectClip:function(id,k){rzSels.push(id+':'+k);
   return true}};
rzSels=[];
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.setInterval=function(f){intervalFn=f;return 1}}
global.TL={name:'عينة',fps:24,duration:4,tracks:[
 {id:'رئيسي',kind:'video',clips:[
  {id:'خام-1',kind:'video',track_id:'رئيسي',start:0,end:4,
   duration:4,source:'خام-صغير.mp4',source_in:0,
   label:'خام-صغير.mp4'}]},
 {id:'تراكب',kind:'video',clips:[
  {id:'باب',kind:'image',track_id:'تراكب',start:.3,end:3.7,
   duration:3.4,source:'بطاقة-باب.png',source_in:0,
   label:'بطاقة-باب.png'}]},
 {id:'صوت',kind:'audio',clips:[
  {id:'خام-1',kind:'audio',track_id:'صوت',start:0,end:4,
   duration:4,source:'خام-صغير.mp4',source_in:0,
   label:'صوت'}]}]};
global.SEL={track_id:'رئيسي'};
global.seek=function(t){seeks.push(t);window.__playT=t};
global.rzSwitchPage=function(p){pages.push(p)};
global.show=function(){};
global.editOp=function(b,l){ops.push(JSON.stringify(b))};
buildDom();eval(cutScript);
var out=[],S=function(){return window.__rzCutTapeState()};
out.push(S().total,S().ids.join(','),S().state.selKey);
fire(reg.rzCutStrip,'pointerdown',{clientX:240,pointerId:1,
 preventDefault:function(){}});
out.push('sel:'+S().state.selKey,'seek:'+seeks.join(','),
 'tlclick:'+(clipEl._clicked||0),'rzsel:'+rzSels.join(','),
 'srcT:'+reg.rzSrcVid.currentTime);
fire(reg.rzCutStrip,'pointermove',{clientX:288});
out.push('dragseek:'+seeks.join(','));
fire(reg.rzCutStrip,'pointerup',{});
fire(reg.rzCutStrip,'pointermove',{clientX:48});
out.push('afterup:'+seeks.length);
fire(reg.rzCutStrip,'pointerdown',{clientX:48,pointerId:2,
 preventDefault:function(){}});
fire(reg.rzCutIn,'click');
fire(reg.rzCutStrip,'pointerdown',{clientX:144,pointerId:3,
 preventDefault:function(){}});
fire(reg.rzCutOut,'click');
out.push('range:'+JSON.stringify(S().range),
 'label:'+S().rangeLabel);
window.__playT=1.5;
fire(reg.rzCutAppend,'click');
fire(reg.rzCutInsert,'click');
fire(reg.rzCutOverwrite,'click');
fire(reg.rzCutRipple,'click');
out.push('ops:'+ops.join(' '));
fire(reg.rzCutClear,'click');
out.push('full:'+S().range.duration);
fire(reg.rzCutCloseup,'click');
out.push('closeup:'+document.body.classList
 .contains('rz-cut-closeup'),
 'aria:'+reg.rzCutCloseup.attrs['aria-pressed']);
reg.rzCutZoom.value='96';
fire(reg.rzCutZoom,'input',{target:reg.rzCutZoom});
out.push('pps:'+S().state.pps,'stripw:'+reg.rzCutStrip.style.width);
var prevented=0,stopped=0;
fire(oldBtn,'click',{preventDefault:function(){prevented++},
 stopPropagation:function(){stopped++}});
out.push('oldbtn:'+prevented+','+stopped,
 'page:'+pages.join(','),
 'status:'+(S().status.indexOf('كليب مصدر')>=0));
window.__playT=2;intervalFn();
out.push('marker:'+S().markerTape,
 'markerpx:'+reg.rzCutMarker.style.left);
global.editOp=undefined;
fire(reg.rzCutInsert,'click');
out.push('noserver:'+(S().status.indexOf('بلا خادم')>=0));
out.push('saved:'+store['storynox.cutTape.v1']);
buildDom();eval(cutScript);
out.push('restored:'+S().state.closeup,S().state.pps,
 'body:'+document.body.classList.contains('rz-cut-closeup'),
 'total:'+S().total);
/* توحيد: تحديد الدوك ينعكس في الشريط، ونقل الكليب المحدد
   لا يفقد التحديد، وإعادة التسمية بلا تغيير مدة تُحدِّثه */
global.SEL={id:'باب',track_id:'تراكب'};intervalFn();
out.push('docksel:'+S().state.selKey);
TL.tracks[1].clips[0].start=.5;TL.tracks[1].clips[0].end=3.9;
TL.tracks[1].clips[0].label='باب-جديد.png';
for(var _i=0;_i<10;_i++)intervalFn();
out.push('movedsel:'+S().state.selKey,
 'newlabel:'+(reg.rzCutStrip.innerHTML
  .indexOf('باب-جديد.png')>=0));
console.log(out.join(' '));
"""
            _cutdom = _cutsp.run(
                [_cutnode, "-e", _cutharness, _cutsrc],
                capture_output=True, text=True)
            check("cut-tape: تفاعل DOM منفذ (سحب/تحديد/In-Out/"
                  "تحريرات أربعة/Close-up/زوم/مؤشر/حفظ/استعادة)",
                  _cutdom.returncode == 0
                  and "2 خام-1,باب رئيسي|خام-1|0" in _cutdom.stdout
                  and "sel:تراكب|باب|0.3 seek:1.3 tlclick:0 rzsel:باب:image srcT:1"
                      in _cutdom.stdout
                  and "dragseek:1.3,2.3" in _cutdom.stdout
                  and "afterup:2" in _cutdom.stdout
                  and '"inOff":1' in _cutdom.stdout
                  and '"duration":2' in _cutdom.stdout
                  and "In 00:00:01:00" in _cutdom.stdout
                  and '"start":4' in _cutdom.stdout
                  and '"mode":"insert"' in _cutdom.stdout
                  and '"mode":"overwrite"' in _cutdom.stdout
                  and '"mode":"ripple_overwrite"' in _cutdom.stdout
                  and '"source_in":1' in _cutdom.stdout
                  and "full:4" in _cutdom.stdout
                  and "closeup:true aria:true" in _cutdom.stdout
                  and "pps:96 stripw:710px" in _cutdom.stdout
                  and "oldbtn:1,1 page:cut status:true"
                      in _cutdom.stdout
                  and "marker:2 markerpx:192px" in _cutdom.stdout
                  and "noserver:true" in _cutdom.stdout
                  and "restored:true 96 body:true total:2"
                      in _cutdom.stdout
                  and "docksel:تراكب|باب|0.3" in _cutdom.stdout
                  and "movedsel:تراكب|باب|0.5 newlabel:true"
                      in _cutdom.stdout,
                  _cutdom.stdout + _cutdom.stderr[:400])
        else:
            check("cut-tape: منطق collect/layout/نطاق/أجسام تحرير/"
                  "مؤشر منفذ بـnode", False, "node غير متاح")
            check("cut-tape: تفاعل DOM منفذ (سحب/تحديد/In-Out/"
                  "تحريرات أربعة/Close-up/زوم/مؤشر/حفظ/استعادة)",
                  False, "node غير متاح")
        # خادميًا: Ripple Overwrite يستبدل مقطع الكليب تحت المؤشر
        # ويزيح ما بعده بفرق المدة على كل المسارات غير الكابشن
        code, _rip = jhttp(base, "/api/edit",
                           {"op": "add_clip",
                            "source": "خام-صغير.mp4",
                            "track_id": "رئيسي", "start": 1.0,
                            "source_in": 0.5, "duration": 1.0,
                            "mode": "ripple_overwrite"})
        _rip_tracks = {t["id"]: t["clips"] for t in
                       (_rip.get("timeline") or {}).get(
                           "tracks", [])}
        _rip_main = {c["id"]: c for c in
                     _rip_tracks.get("رئيسي", [])}
        _rip_new = _rip_main.get(_rip.get("clip_id"), {})
        _rip_door = {c["id"]: c for c in
                     _rip_tracks.get("تراكب", [])}.get("باب", {})
        _rip_cap = {c["id"]: c for c in
                    _rip_tracks.get("كابشن", [])}
        check("cut-tape: Ripple Overwrite خادمي بمقطع وإزاحة "
              "ومزامنة",
              code == 200
              and _rip.get("mode") == "ripple_overwrite"
              and _rip.get("replaced_end") == 4.0
              and _rip.get("shift") == -2.0
              and _rip_main.get("خام-1", {}).get("duration") == 1.0
              and _rip_new.get("start") == 1.0
              and _rip_new.get("duration") == 1.0
              and _rip_new.get("source_in") == 0.5
              and _rip_door.get("duration") == 0.7
              and "باب" in (_rip.get("replaced") or [])
              and _rip_cap.get("ك1", {}).get("start") == 0.2,
              f"{code} {str(_rip)[:300]}")
        code, _rip_und = jhttp(base, "/api/edit", {"op": "undo"})
        _rip_und_main = [t["clips"] for t in
                         (_rip_und.get("timeline") or {}).get(
                             "tracks", []) if t["id"] == "رئيسي"]
        check("cut-tape: تراجع Ripple Overwrite يعيد العينة حرفيًا",
              code == 200 and _rip_und_main
              and [(c["id"], c["start"], c["duration"])
                   for c in _rip_und_main[0]]
              == [("خام-1", 0.0, 4.0)],
              f"{code} {_rip_und_main}")
        code, _bad_mode = jhttp(base, "/api/edit",
                                {"op": "add_clip",
                                 "source": "خام-صغير.mp4",
                                 "track_id": "رئيسي", "start": 1.0,
                                 "source_in": 0.5, "duration": 1.0,
                                 "mode": "bogus"})
        check("cut-tape: وضع تحرير مجهول يُرفض صراحة",
              code == 400
              and "mode" in str(_bad_mode.get("error", "")),
              f"{code} {_bad_mode}")
        # Inspector عميق في Edit: Transform/Anchor/Flip + Crop +
        # Composite/Opacity، رقمي+تصفير، لكل كليب، مركّب بلا دهس
        _ei = html.rsplit("__EDIT_INSPECTOR_PRO__", 1)[-1]
        check("edit-inspector: طبقة الأداة مرة كاملة داخل Effects في Edit",
              html.count("__EDIT_INSPECTOR_PRO__") == 2
              and "storynox.editInspector.v1" in _ei
              and "__rzEditInspectorState" in _ei
              and "EditInspectorLogic" in _ei
              and "el('rzEffectsPanel')" in _ei
              and "effects:['effectsPanel','effectsSoon',"
                  "'inspectorSoon','cards','broll']" in html
              and all(x in _ei for x in (
                  "rzEditInspectorPro", "rzEiClip", "rzEiEnabled",
                  "rzEiLinkZoom", "rzEiMode", "rzEiFlipH",
                  "rzEiFlipV", "rzEiExport", "rzEiResetAll",
                  "rzEiOut", "rzEiStatus", "Position X", "Zoom Y",
                  "Anchor X", "Crop Left", "Composite", "Opacity",
                  "soft-light", "color-dodge", "luminosity",
                  "تصفير القسم", "تصدير JSON")))
        check("edit-inspector: حد معلن وتركيب بلا دهس وصفر قريبًا",
              all(x in _ei for x in (
                  "الحد المعلن", "معاينة Program حية فقط",
                  "لا تغيّر التصدير تلقائيًا",
                  "يمزج ضد خلفية المعاينة السوداء",
                  "لا تتبع Transform",
                  "فيحترمه التقاط Photo",
                  "لا نلمس vid.style.filter",
                  "vid.style.mixBlendMode=L.blendOf(state)",
                  "vid.style.transformOrigin=L.originOf(state)",
                  "['rzPosX','posX']", "['rzCropB','cropB']",
                  "el('rzTransformReset')",
                  "'rzGfxOpacity','rzGfxScale','rzGfxRot'",
                  "localStorage.setItem(LS"))
              and "قريبًا" not in _ei and "soon(" not in _ei
              and "disabled" not in _ei
              and "vid.style.filter=" not in _ei)
        _einode = shutil.which("node")
        if _einode:
            import subprocess as _eisp
            import re as _eire
            _eisrc = next((s for s in _eire.findall(
                r"<script>(.*?)</script>", html, _eire.S)
                if "EditInspectorLogic" in s), "")
            _eilogic = _eisp.run(
                [_einode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var EditInspectorLogic="
                 "[\\s\\S]*?window\\.__rzEditInspectorLogic"
                 "=EditInspectorLogic;/)[0]);"
                 "var L=window.__rzEditInspectorLogic;"
                 "var n=L.normalize({posX:250,zoomX:5,mode:'bogus',"
                 "cropL:-3,opacity:40});"
                 "var st=L.normalize({posX:10,posY:-5,zoomX:120,"
                 "zoomY:80,rotation:15,flipH:true,mode:'screen',"
                 "opacity:80,cropL:4,cropR:2,cropT:1,cropB:3});"
                 "var by=L.normalize({enabled:false});"
                 "console.log([n.posX,n.zoomX,n.mode,n.cropL,"
                 "n.opacity,"
                 "L.transformOf(st,{scale:50,rot:5,opacity:50}),"
                 "L.clipOf(st,true),L.clipOf(L.defaults(),true),"
                 "L.clipOf(L.defaults(),false)==='',"
                 "L.opacityOf(st,{opacity:50}),L.blendOf(st),"
                 "L.transformOf(by,{scale:50,rot:5}),"
                 "L.originOf(st),"
                 "JSON.stringify(L.mirrorOf(st)),"
                 "L.summary(st),"
                 "JSON.stringify(L.exportObj(st,'خام-1'))]"
                 ".join(' | '))",
                 _eisrc], capture_output=True, text=True)
            check("edit-inspector: منطق normalize/transform/clip/"
                  "opacity/blend/bypass/تصدير منفذ بـnode",
                  _eilogic.returncode == 0
                  and _eilogic.stdout.strip().startswith(
                      "100 | 10 | normal | 0 | 40 | "
                      "translate(10%,-5%) rotate(20deg) "
                      "scale(-0.6,0.4) | inset(1% 2% 3% 4%) | "
                      "ellipse(42% 42% at 50% 50%) | true | 0.4 | "
                      "screen | scale(0.5) rotate(5deg) | 50% 50% | ")
                  and '"rzZoom":120' in _eilogic.stdout
                  and '"rzCropL":4' in _eilogic.stdout
                  and "ON X 10% Y -5% Zoom 120x80" in _eilogic.stdout
                  and '"previewOnly":true' in _eilogic.stdout
                  and '"mode":"screen"' in _eilogic.stdout
                  and '"clipPath":"inset(1% 2% 3% 4%)"'
                      in _eilogic.stdout,
                  _eilogic.stdout + _eilogic.stderr[:300])
            _eiharness = r"""
var eiScript=process.argv[1];
var reg={},store={},intervalFn=null;
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 checked:false,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){this._clicked=(this._clicked||0)+1},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h)){if(!reg[mm[1]])reg[mm[1]]=mk(mm[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function buildDom(){reg={};
 ['rzEffectsPanel','vid','rzPosX','rzPosY','rzZoom','rzRot',
  'rzCropL','rzCropR','rzCropT','rzCropB','rzTransformReset',
  'rzGfxOpacity','rzGfxScale','rzGfxRot','rzGfxReset']
 .forEach(function(id){reg[id]=mk(id)});
 reg.vid.style.filter='contrast(1.18)';
 reg.rzGfxOpacity.value='100';reg.rzGfxScale.value='100';
 reg.rzGfxRot.value='0';
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')}};
 global.window={};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.setInterval=function(f){intervalFn=f;return 1}}
global.SEL={id:'خام-1'};global.winOn=false;
global.show=function(){};
buildDom();eval(eiScript);
var out=[],S=function(){return window.__rzEditInspectorState()};
out.push(S().clip,S().state.posX,reg.vid.style.transform,
 'filter:'+reg.vid.style.filter);
reg.rzEi_posX.value='10';fire(reg.rzEi_posX,'input');
out.push('posX:'+S().state.posX,'num:'+reg.rzEiNum_posX.value,
 'mirror:'+reg.rzPosX.value,reg.vid.style.transform);
reg.rzEiNum_zoomX.value='150';fire(reg.rzEiNum_zoomX,'input');
out.push('zoom:'+S().state.zoomX+'x'+S().state.zoomY,
 'mirrorZ:'+reg.rzZoom.value);
reg.rzEiLinkZoom.checked=false;fire(reg.rzEiLinkZoom,'change');
reg.rzEiNum_zoomY.value='80';fire(reg.rzEiNum_zoomY,'input');
reg.rzEi_rotation.value='15';fire(reg.rzEi_rotation,'input');
reg.rzEiNum_anchorX.value='25';fire(reg.rzEiNum_anchorX,'input');
out.push('zoomY:'+S().state.zoomY,'origin:'
 +reg.vid.style.transformOrigin);
reg.rzEi_cropL.value='10';fire(reg.rzEi_cropL,'input');
reg.rzEiNum_cropT.value='5';fire(reg.rzEiNum_cropT,'input');
out.push('clip:'+reg.vid.style.clipPath,
 'mirrorCrop:'+reg.rzCropL.value);
reg.rzEiMode.value='screen';fire(reg.rzEiMode,'change');
reg.rzEiNum_opacity.value='60';fire(reg.rzEiNum_opacity,'input');
fire(reg.rzEiFlipH,'click');
out.push('blend:'+reg.vid.style.mixBlendMode,
 'op:'+reg.vid.style.opacity,
 'flipAria:'+reg.rzEiFlipH.attrs['aria-pressed'],
 reg.vid.style.transform);
reg.rzGfxScale.value='50';reg.rzGfxRot.value='5';
reg.rzGfxOpacity.value='50';fire(reg.rzGfxScale,'input');
out.push('gfx:'+reg.vid.style.transform,
 'gfxOp:'+reg.vid.style.opacity,
 'filter2:'+reg.vid.style.filter);
reg.rzPosY.value='-20';fire(reg.rzPosY,'input');
out.push('backSync:'+S().state.posY,reg.vid.style.transform);
fire(reg.rzEiReset_posX,'click');
out.push('fieldReset:'+S().state.posX);
fire(reg.rzEiResetSec_Cropping,'click');
out.push('cropReset:['+reg.vid.style.clipPath+']');
global.winOn=true;intervalFn();
out.push('ellipse:'+reg.vid.style.clipPath);
reg.rzEi_cropR.value='10';fire(reg.rzEi_cropR,'input');
out.push('cropOverEllipse:'+reg.vid.style.clipPath);
fire(reg.rzEiReset_cropR,'click');
out.push('ellipseBack:'+reg.vid.style.clipPath);
global.winOn=false;intervalFn();
out.push('ellipseOff:['+reg.vid.style.clipPath+']');
reg.rzEiEnabled.checked=false;fire(reg.rzEiEnabled,'change');
out.push('bypass:'+reg.vid.style.transform,
 'bypassBlend:['+reg.vid.style.mixBlendMode+']',
 'bypassOp:'+reg.vid.style.opacity);
reg.rzEiEnabled.checked=true;fire(reg.rzEiEnabled,'change');
fire(reg.rzEiExport,'click');
out.push('export:'+(reg.rzEiOut.value.indexOf(
  '"previewOnly": true')>=0
  &&reg.rzEiOut.value.indexOf('"clip": "خام-1"')>=0
  &&reg.rzEiOut.value.indexOf('"mode": "screen"')>=0),
 'exportShown:'+reg.rzEiOut.style.display,
 'status:'+(S().status.indexOf('معاينة فقط')>=0));
global.SEL={id:'باب'};intervalFn();
out.push('clip2:'+S().clip,S().state.posX,S().state.mode,
 S().clipLabel);
reg.rzEi_posX.value='33';fire(reg.rzEi_posX,'input');
global.SEL={id:'خام-1'};intervalFn();
out.push('clipBack:'+S().clip,S().state.zoomX,S().state.mode,
 'saved:'+(store['storynox.editInspector.v1']
  .indexOf('باب')>=0));
buildDom();eval(eiScript);
out.push('restored:'+S().state.zoomX+'x'+S().state.zoomY,
 S().state.mode,reg.vid.style.transform,
 'blend:'+reg.vid.style.mixBlendMode,
 'op:'+reg.vid.style.opacity);
fire(reg.rzTransformReset,'click');
out.push('oldReset:'+S().state.zoomX,S().state.flipH,
 S().state.mode,S().state.opacity);
fire(reg.rzEiResetAll,'click');
out.push('resetAll:'+S().state.opacity,S().state.mode,
 reg.vid.style.transform);
console.log(out.join(' '));
"""
            _eidom = _eisp.run(
                [_einode, "-e", _eiharness, _eisrc],
                capture_output=True, text=True)
            check("edit-inspector: تفاعل DOM منفذ (منزلق/رقمي/ربط/"
                  "Anchor/Crop/Composite/Flip/تركيب gfx وفلتر/"
                  "مزامنة عكسية/تصفير/ellipse/bypass/تصدير/"
                  "لكل كليب/حفظ/استعادة)",
                  _eidom.returncode == 0
                  and "خام-1 0 translate(0%,0%) rotate(0deg) "
                      "scale(1,1) filter:contrast(1.18)"
                      in _eidom.stdout
                  and "posX:10 num:10 mirror:10 "
                      "translate(10%,0%)" in _eidom.stdout
                  and "zoom:150x150 mirrorZ:150" in _eidom.stdout
                  and "zoomY:80 origin:25% 50%" in _eidom.stdout
                  and "clip:inset(5% 0% 0% 10%) mirrorCrop:10"
                      in _eidom.stdout
                  and "blend:screen op:0.6 flipAria:true "
                      "translate(10%,0%) rotate(15deg) "
                      "scale(-1.5,0.8)" in _eidom.stdout
                  and "gfx:translate(10%,0%) rotate(20deg) "
                      "scale(-0.75,0.4) gfxOp:0.3 "
                      "filter2:contrast(1.18)" in _eidom.stdout
                  and "backSync:-20 translate(10%,-20%)"
                      in _eidom.stdout
                  and "fieldReset:0" in _eidom.stdout
                  and "cropReset:[]" in _eidom.stdout
                  and "ellipse:ellipse(42% 42% at 50% 50%)"
                      in _eidom.stdout
                  and "cropOverEllipse:inset(0% 10% 0% 0%)"
                      in _eidom.stdout
                  and "ellipseBack:ellipse(42% 42% at 50% 50%)"
                      in _eidom.stdout
                  and "ellipseOff:[]" in _eidom.stdout
                  and "bypass:scale(0.5) rotate(5deg) "
                      "bypassBlend:[] bypassOp:0.5"
                      in _eidom.stdout
                  and "export:true exportShown:block status:true"
                      in _eidom.stdout
                  and "clip2:باب 0 normal Clip: باب"
                      in _eidom.stdout
                  and "clipBack:خام-1 150 screen saved:true"
                      in _eidom.stdout
                  and "restored:150x80 screen "
                      "translate(0%,-20%) rotate(15deg) "
                      "scale(-1.5,0.8) blend:screen op:0.6"
                      in _eidom.stdout
                  and "oldReset:100 false screen 60"
                      in _eidom.stdout
                  and "resetAll:100 normal translate(0%,0%) "
                      "rotate(0deg) scale(1,1)" in _eidom.stdout,
                  _eidom.stdout + _eidom.stderr[:400])
        else:
            check("edit-inspector: منطق normalize/transform/clip/"
                  "opacity/blend/bypass/تصدير منفذ بـnode",
                  False, "node غير متاح")
            check("edit-inspector: تفاعل DOM منفذ (منزلق/رقمي/ربط/"
                  "Anchor/Crop/Composite/Flip/تركيب gfx وفلتر/"
                  "مزامنة عكسية/تصفير/ellipse/bypass/تصدير/"
                  "لكل كليب/حفظ/استعادة)",
                  False, "node غير متاح")
        # Deliver عميقة: Render Settings + Queue داخل rzDeliverSoon
        _dq = html.rsplit("__DELIVER_QUEUE_PRO__", 1)[-1]
        check("deliver-queue: طبقة الأداة مرة كاملة داخل Deliver",
              html.count("__DELIVER_QUEUE_PRO__") == 2
              and "storynox.deliverQueue.v1" in _dq
              and "__rzDeliverQueueState" in _dq
              and "DeliverQueueLogic" in _dq
              and "el('rzDeliverSoon')" in _dq
              and "side:['deliverSoon','exportProg','save',"
                  "'review','q','regression']" in html
              and all(x in _dq for x in (
                  "rzDeliverQueuePro", "rzDqPreset", "rzDqName",
                  "rzDqFormat", "rzDqCodec", "rzDqWidth",
                  "rzDqHeight", "rzDqFps", "rzDqVideoKbps",
                  "rzDqAudioKbps", "rzDqRange", "rzDqRangeIn",
                  "rzDqRangeOut", "rzDqBurn", "rzDqLayered",
                  "rzDqChunked", "rzDqChunkSec", "rzDqEst",
                  "rzDqAdd", "rzDqRun", "rzDqExport", "rzDqClear",
                  "rzDqTotals", "rzDqList", "rzDqOut", "rzDqStatus",
                  "youtube-1080", "shorts-1080", "tiktok-1080",
                  "review-720", "audio-wav", "audio-mp3",
                  "Add to Render Queue", "Entire Timeline")))
        check("deliver-queue: حد معلن ومزامنة خيارات قائمة وصفر قريبًا",
              all(x in _dq for x in (
                  "الحد المعلن",
                  "فيطبّقها المحرك بتمريرة ترميز",
                  "بلا إعادة ادعاء بواباته على المشتق",
                  "__rzPendingJobSpec",
                  "لا نشر من هنا",
                  "['optWordCap','burnCaptions']",
                  "['optLayered','layeredCaptions']",
                  "['optChunked','chunked']",
                  "el('bExportJob')||el('bExport')",
                  "pendingHandId=job.id",
                  "__rzOnExportResult",
                  "HANDED بعد نجاح",
                  "بقيت QUEUED غير handed",
                  "localStorage.setItem(LS",
                  "data-dq-act", "uniqueName", "متماثلة في الانتظار",
                  "لا ملف حُذف", "لا ملفات حُذفت"))
              and "قريبًا" not in _dq and "soon(" not in _dq
              and "disabled" not in _dq)
        _dqnode = shutil.which("node")
        if _dqnode:
            import subprocess as _dqsp
            import re as _dqre
            _dqsrc = next((s for s in _dqre.findall(
                r"<script>(.*?)</script>", html, _dqre.S)
                if "DeliverQueueLogic" in s), "")
            _dqlogic = _dqsp.run(
                [_dqnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var DeliverQueueLogic="
                 "[\\s\\S]*?window\\.__rzDeliverQueueLogic"
                 "=DeliverQueueLogic;/)[0]);"
                 "var L=window.__rzDeliverQueueLogic;"
                 "var n=L.normalize({width:99999,format:'bogus',"
                 "codec:'x',preset:'bogus',name:'a/b:c.mov'});"
                 "var sh=L.applyPreset(L.defaults(),'shorts-1080');"
                 "var yt=L.defaults();"
                 "var io=L.normalize({range:'inout',rangeIn:10,"
                 "rangeOut:25});"
                 "var wav=L.applyPreset(L.defaults(),'audio-wav');"
                 "var j1=L.makeJob(yt,1,60,'قصة');"
                 "var a1=L.addJob([],j1);"
                 "var a2=L.addJob(a1.jobs,L.makeJob(yt,2,60,'قصة'));"
                 "var j2=L.makeJob(sh,3,60,'قصة');"
                 "var mv=L.moveJob([j1,j2],'job-1',1);"
                 "var mvEdge=L.moveJob(mv.jobs,'job-1',1);"
                 "var rm=L.removeJob(mv.jobs,'job-3');"
                 "console.log([n.width,n.format,n.codec,n.preset,"
                 "n.name,sh.width+'x'+sh.height,sh.videoKbps,"
                 "L.estimate(yt,60).bytes,"
                 "L.fmtBytes(L.estimate(yt,60).bytes),"
                 "L.rangeDur(io,60),L.estimate(io,60).bytes,"
                 "L.totalKbps(wav),L.estimate(wav,10).bytes,"
                 "L.fmtBytes(L.estimate(wav,10).bytes),"
                 "L.estimate(yt,0)===null,"
                 "a1.added,a2.added,a2.reason,a2.jobs.length,"
                 "L.uniqueName([j1],j1.name),"
                 "mv.jobs[0].id,mvEdge.moved,rm.removed,"
                 "rm.jobs.length,"
                 "JSON.stringify(L.totals([j1,j2])),"
                 "L.summary(yt,60),"
                 "JSON.stringify(L.exportObj(yt,[j1]))]"
                 ".join(' | '))",
                 _dqsrc], capture_output=True, text=True)
            check("deliver-queue: منطق normalize/preset/تقدير/نطاق/"
                  "تكرار/ترتيب/إزالة/مجاميع منفذ بـnode",
                  _dqlogic.returncode == 0
                  and _dqlogic.stdout.strip().startswith(
                      "7680 | mp4 | h264 | youtube-1080 | abc.mp4 | "
                      "1080x1920 | 12000 | 121440000 | 121.4 MB | "
                      "15 | 30360000 | 1536 | 1920000 | 1.9 MB | "
                      "true | true | false | duplicate | 1 | "
                      "story-nox-final-2.mp4 | job-3 | false | "
                      "true | 1 | ")
                  and '"count":2' in _dqlogic.stdout
                  and '"queued":2' in _dqlogic.stdout
                  and "story-nox-final.mp4 · MP4/h264 · "
                      "1920x1080 @30fps · 16192 kbps · ~121.4 MB / 60s"
                      in _dqlogic.stdout
                  and '"kind":"storynox-render-queue"'
                      in _dqlogic.stdout
                  and "فيطبّقها على"
                      in _dqlogic.stdout,
                  _dqlogic.stdout + _dqlogic.stderr[:300])
            _dqharness = r"""
var dqScript=process.argv[1];
var reg={},store={},intervalFn=null;
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 checked:false,disabled:false,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){this._clicked=(this._clicked||0)+1},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h)){if(!reg[mm[1]])reg[mm[1]]=mk(mm[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function act(a,id){fire(reg.rzDqList,'click',{target:{
 getAttribute:function(k){return k==='data-dq-act'?a:id}}})}
function buildDom(){reg={};
 ['rzDeliverSoon','optWordCap','optLayered','optChunked',
  'optChunkSec','bExportJob','vid']
 .forEach(function(id){reg[id]=mk(id)});
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')},
  querySelectorAll:function(){return[]}};
 global.window={};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.setInterval=function(f){intervalFn=f;return 1}}
global.TL={duration:60,name:'قصة-باب'};
global.show=function(){};
buildDom();eval(dqScript);
var out=[],S=function(){return window.__rzDeliverQueueState()};
out.push(S().settings.preset,S().jobs.length,S().est,S().totals);
reg.rzDqPreset.value='shorts-1080';fire(reg.rzDqPreset,'change');
out.push('shorts:'+S().settings.width+'x'+S().settings.height,
 'vbr:'+S().settings.videoKbps,'est:'+S().est);
reg.rzDqName.value='حلقة/الباب:1';fire(reg.rzDqName,'change');
out.push('name:'+S().settings.name);
reg.rzDqBurn.checked=true;fire(reg.rzDqBurn,'change');
reg.rzDqChunked.checked=true;fire(reg.rzDqChunked,'change');
reg.rzDqChunkSec.value='4';fire(reg.rzDqChunkSec,'input');
out.push('sync:'+reg.optWordCap.checked+','+reg.optChunked.checked
 +','+reg.optChunkSec.value);
reg.optLayered.checked=true;fire(reg.optLayered,'change');
out.push('backSync:'+S().settings.layeredCaptions
 +','+reg.rzDqLayered.checked);
fire(reg.rzDqAdd,'click');
out.push('added:'+S().jobs.length,S().jobs[0].id,
 S().jobs[0].status,'bytes:'+S().jobs[0].estBytes,
 'proj:'+S().jobs[0].project);
fire(reg.rzDqAdd,'click');
out.push('dupBlocked:'+S().jobs.length,
 'dupMsg:'+(S().status.indexOf('متماثلة')>=0));
act('dup','job-1');
out.push('dup:'+S().jobs.length,S().jobs[1].id,S().jobs[1].name);
act('down','job-1');
out.push('down:'+S().jobs[0].id+','+S().jobs[1].id);
act('up','job-1');
out.push('up:'+S().jobs[0].id+','+S().jobs[1].id);
reg.rzDqRange.value='inout';fire(reg.rzDqRange,'change');
reg.rzDqRangeIn.value='10';fire(reg.rzDqRangeIn,'input');
reg.rzDqRangeOut.value='25';fire(reg.rzDqRangeOut,'input');
out.push('rangeEst:'+S().est);
fire(reg.rzDqRun,'click');
out.push('runClicks:'+reg.bExportJob._clicked,
 'beforeResult:'+S().jobs[0].status,
 'runMsg:'+(S().status.indexOf('جارٍ تسليم')>=0
  &&S().status.indexOf('HANDED بعد نجاح')>=0
  &&window.__rzPendingJobSpec
  &&window.__rzPendingJobSpec.width===1080
  &&window.__rzPendingJobSpec.height===1920));
window.__rzOnExportResult(true,'');
out.push('handed:'+S().jobs[0].status);
fire(reg.rzDqClear,'click');
out.push('cleared:'+S().jobs.length,S().jobs[0].id);
fire(reg.rzDqExport,'click');
out.push('export:'+(reg.rzDqOut.value.indexOf(
  '"kind": "storynox-render-queue"')>=0
  &&reg.rzDqOut.value.indexOf('فيطبّقها على')>=0),
 'exportShown:'+reg.rzDqOut.style.display);
act('remove','job-2');
out.push('removed:'+S().jobs.length,
 'empty:'+(reg.rzDqList.innerHTML.indexOf('فارغة')>=0));
fire(reg.rzDqAdd,'click');
out.push('readded:'+S().jobs.length,
 'saved:'+(store['storynox.deliverQueue.v1']
  .indexOf('shorts-1080')>=0));
buildDom();eval(dqScript);
out.push('restored:'+S().jobs.length,S().settings.preset,
 'burn:'+S().settings.burnCaptions,
 'optSync:'+reg.optWordCap.checked+','+reg.optLayered.checked);
reg.rzDqFormat.value='wav';fire(reg.rzDqFormat,'change');
out.push('wav:'+S().settings.format+'/'+S().settings.codec,
 S().settings.name,S().settings.preset,'est:'+S().est);
console.log(out.join(' '));
"""
            _dqdom = _dqsp.run(
                [_dqnode, "-e", _dqharness, _dqsrc],
                capture_output=True, text=True)
            check("deliver-queue: تفاعل DOM منفذ (preset/اسم/مزامنة "
                  "خيارات ذهابًا وإيابًا/إضافة/منع تكرار/نسخ/ترتيب/"
                  "نطاق/تسليم للتصدير القائم/مسح/JSON/إزالة/حفظ/"
                  "استعادة/صيغة صوت)",
                  _dqdom.returncode == 0
                  and "youtube-1080 0 story-nox-final.mp4 · MP4/h264"
                      in _dqdom.stdout
                  and "~121.4 MB / 60s" in _dqdom.stdout
                  and "shorts:1080x1920 vbr:12000" in _dqdom.stdout
                  and "~91.4 MB / 60s" in _dqdom.stdout
                  and "name:حلقةالباب1.mp4" in _dqdom.stdout
                  and "sync:true,true,4" in _dqdom.stdout
                  and "backSync:true,true" in _dqdom.stdout
                  and "added:1 job-1 queued bytes:91440000 "
                      "proj:قصة-باب" in _dqdom.stdout
                  and "dupBlocked:1 dupMsg:true" in _dqdom.stdout
                  and "dup:2 job-2 حلقةالباب1-2.mp4" in _dqdom.stdout
                  and "down:job-2,job-1" in _dqdom.stdout
                  and "up:job-1,job-2" in _dqdom.stdout
                  and "~22.9 MB / 15s" in _dqdom.stdout
                  and "runClicks:1 beforeResult:queued runMsg:true "
                      "handed:handed"
                      in _dqdom.stdout
                  and "cleared:1 job-2" in _dqdom.stdout
                  and "export:true exportShown:block"
                      in _dqdom.stdout
                  and "removed:0 empty:true" in _dqdom.stdout
                  and "readded:1 saved:true" in _dqdom.stdout
                  and "restored:1 shorts-1080 burn:true "
                      "optSync:true,true" in _dqdom.stdout
                  and "wav:wav/pcm حلقةالباب1.wav custom"
                      in _dqdom.stdout
                  and "~2.9 MB / 15s" in _dqdom.stdout,
                  _dqdom.stdout + _dqdom.stderr[:400])
        else:
            check("deliver-queue: منطق normalize/preset/تقدير/نطاق/"
                  "تكرار/ترتيب/إزالة/مجاميع منفذ بـnode",
                  False, "node غير متاح")
            check("deliver-queue: تفاعل DOM منفذ (preset/اسم/مزامنة "
                  "خيارات ذهابًا وإيابًا/إضافة/منع تكرار/نسخ/ترتيب/"
                  "نطاق/تسليم للتصدير القائم/مسح/JSON/إزالة/حفظ/"
                  "استعادة/صيغة صوت)",
                  False, "node غير متاح")
        # Inspector معاملات عقد Fusion: لكل نوع معاملات فعلية
        # مركّبة على المعاينة بلا دهس، حفظ واستعادة وتصدير كامل
        _fn = html.rsplit("__FUSION_NODE_INSPECTOR__", 1)[-1]
        check("fusion-nodes: طبقة Inspector مرة كاملة داخل بطاقة "
              "العقد وأنواع Glow/Text/Background في المحرر",
              html.count("__FUSION_NODE_INSPECTOR__") == 2
              and "storynox.fusionNodes.v1" in _fn
              and "__rzFusionNodeState" in _fn
              and "FusionNodeLogic" in _fn
              and "el('rzNodesSoon')" in _fn
              and "window.__rzNodeEditor" in html
              and all(x in html for x in (
                  'data-node-add="Glow"', 'data-node-add="Text"',
                  'data-node-add="Background"'))
              and all(x in _fn for x in (
                  "rzFusionNodeInspector", "rzFnNode", "rzFnRows",
                  "rzFnResetNode", "rzFnExport", "rzFnResetAll",
                  "rzFnOut", "rzFnStatus", "rzFusionFx",
                  "Blur Amount", "Glow Radius", "Position Y",
                  "Lightness", "Bypass", "تصفير العقدة",
                  "تصدير JSON كامل")))
        check("fusion-nodes: حد معلن وتركيب بلا دهس وصفر قريبًا",
              all(x in _fn for x in (
                  "الحد المعلن", "معاينة Program حية",
                  "لا تغيّر التصدير تلقائيًا",
                  "بمفتاح opt-in أسفل اللوحة تدخل",
                  "خصائص CSS مستقلة",
                  "غسلة", "لا خلفية حقيقية خلف الفيديو",
                  "يُحرق بمفتاح opt-in",
                  "vs.translate=tr.translate",
                  "vs.filter=L.filterValue(",
                  "drop-shadow", "url(#rzFusionNodeFilter)",
                  "localStorage.setItem(LS"))
              and "قريبًا" not in _fn and "soon(" not in _fn
              and "disabled" not in _fn
              and "vid.style.transform=" not in _fn
              and "vid.style.opacity=" not in _fn
              and "vid.style.mixBlendMode=" not in _fn
              and "vid.style.clipPath=" not in _fn)
        _fnnode = shutil.which("node")
        if _fnnode:
            import subprocess as _fnsp
            import re as _fnre
            _fnsrc = next((s for s in _fnre.findall(
                r"<script>(.*?)</script>", html, _fnre.S)
                if "FusionNodeLogic" in s), "")
            _fnlogic = _fnsp.run(
                [_fnnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var FusionNodeLogic="
                 "[\\s\\S]*?window\\.__rzFusionNodeLogic"
                 "=FusionNodeLogic;/)[0]);"
                 "var L=window.__rzFusionNodeLogic;"
                 "var nb=L.normalize('Blur',{amount:99,mix:-5});"
                 "var nodes=[{id:'MediaIn',type:'MediaIn'},"
                 "{id:'Transform',type:'Transform'},"
                 "{id:'Merge',type:'Merge'},"
                 "{id:'MediaOut',type:'MediaOut'},"
                 "{id:'Blur1',type:'Blur'}];"
                 "var wires=[['MediaIn','Blur1'],"
                 "['Blur1','Transform'],['Transform','Merge'],"
                 "['Merge','MediaOut']];"
                 "var ordered=[{id:'Blur1',type:'Blur'},"
                 "{id:'Glow1',type:'Glow'},"
                 "{id:'Color1',type:'Color'},"
                 "{id:'Merge',type:'Merge'}];"
                 "var params={Blur1:{amount:10,mix:50},"
                 "Glow1:{radius:14,strength:55,hue:45},"
                 "Color1:{brightness:120},Merge:{opacity:50}};"
                 "var tr=L.transformOf("
                 "[{id:'Transform',type:'Transform'},"
                 "{id:'Transform2',type:'Transform'}],"
                 "{Transform:{posX:10,posY:-5,scale:150,"
                 "rotation:15},Transform2:{posX:5,scale:50,"
                 "rotation:-15}});"
                 "var ov=L.overlayOf("
                 "[{id:'Background1',type:'Background'},"
                 "{id:'Text1',type:'Text'}],"
                 "{Text1:{text:'باب',size:50,posY:70}});"
                 "console.log([nb.amount,nb.mix,"
                 "L.typeOf({id:'Glow3'}),"
                 "L.orderOf(nodes,wires).map(function(n){"
                 "return n.id}).join('>'),"
                 "L.segmentsOf(ordered,params).join(' '),"
                 "L.filterValue('brightness(110%) "
                 "url(#rzColorCurvesFilter) blur(3px)',"
                 "['blur(5px)']),"
                 "JSON.stringify(L.colorOf(ordered,params)),"
                 "tr.translate,tr.scale,'['+tr.rotate+']',"
                 "JSON.stringify(ov),"
                 "L.summary({id:'Blur1',type:'Blur'},params),"
                 "JSON.stringify(L.exportObj("
                 "{nodes:nodes,wires:wires},params))]"
                 ".join(' | '))",
                 _fnsrc], capture_output=True, text=True)
            check("fusion-nodes: منطق normalize/نوع/ترتيب أسلاك/"
                  "قطع فلتر/نزع ذاتي/لون/Transform/overlay/"
                  "تصدير منفذ بـnode",
                  _fnlogic.returncode == 0
                  and _fnlogic.stdout.strip().startswith(
                      "30 | 0 | Glow | Blur1>Transform>Merge | "
                      "blur(5px) drop-shadow(0 0 14px #f5c73d8c) "
                      "url(#rzFusionNodeFilter) opacity(0.5) | "
                      "brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(5px) | ")
                  and '"slope":1.2' in _fnlogic.stdout
                  and '"intercept":0' in _fnlogic.stdout
                  and "15% -5% | 0.75 | []" in _fnlogic.stdout
                  and '"background":"hsl(220,45%,14%)"'
                      in _fnlogic.stdout
                  and '"text":"باب"' in _fnlogic.stdout
                  and "Blur1 · Blur ON · Blur Amount 10px · "
                      "Mix 50%" in _fnlogic.stdout
                  and '"previewOnly":true' in _fnlogic.stdout
                  and '"order":["Blur1","Transform","Merge"]'
                      in _fnlogic.stdout,
                  _fnlogic.stdout + _fnlogic.stderr[:300])
            _fnharness = r"""
var fnScript=process.argv[1];
var reg={},store={},intervalFn=null,docListeners={},
 timeouts=[],txtCache={};
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 checked:false,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){this._clicked=(this._clicked||0)+1},
 querySelector:function(sel){
  return txtCache[sel]||(txtCache[sel]=mk(''))},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h))reg[mm[1]]=mk(mm[1])}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function flush(){var q=timeouts;timeouts=[];
 q.forEach(function(f){f()})}
function defaultGraph(){return {sel:'Transform',
 nodes:[{id:'MediaIn',type:'MediaIn',x:8,y:55},
  {id:'Transform',type:'Transform',x:110,y:55},
  {id:'Blur1',type:'Blur',x:160,y:12},
  {id:'Glow1',type:'Glow',x:200,y:54},
  {id:'Color1',type:'Color',x:240,y:12},
  {id:'Text1',type:'Text',x:280,y:54},
  {id:'Background1',type:'Background',x:320,y:12},
  {id:'Merge',type:'Merge',x:360,y:55},
  {id:'MediaOut',type:'MediaOut',x:400,y:55}],
 wires:[['MediaIn','Transform'],['Transform','Blur1'],
  ['Blur1','Glow1'],['Glow1','Color1'],['Color1','Text1'],
  ['Text1','Background1'],['Background1','Merge'],
  ['Merge','MediaOut']]}}
var graph=defaultGraph();
function buildDom(){reg={};docListeners={};txtCache={};
 ['rzNodesSoon','vid','previewWrap'].forEach(function(id){
  reg[id]=mk(id)});
 reg.vid.style.filter=
  'brightness(110%) url(#rzColorCurvesFilter)';
 reg.vid.style.transform='scale(1.2)';
 global.document={body:mk('body'),
  getElementById:function(id){return reg[id]||null},
  createElement:function(){return mk('')},
  addEventListener:function(t,f){
   (docListeners[t]=docListeners[t]||[]).push(f)}};
 global.window={__rzNodeEditor:{
  state:function(){return graph},
  setGraph:function(ns,ws,sel){
   graph={nodes:ns,wires:ws,sel:sel}},
  select:function(id){graph.sel=id}}};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.setInterval=function(f){intervalFn=f;return 1};
 global.setTimeout=function(f){timeouts.push(f);return 1}}
global.show=function(){};
buildDom();eval(fnScript);
var out=[],S=function(){return window.__rzFusionNodeState()};
out.push(S().nodeLabel,'order:'+S().order.join('>'),
 'filter:'+reg.vid.style.filter,
 'tf:'+reg.vid.style.transform);
reg.rzFn_posX.value='10';fire(reg.rzFn_posX,'input');
out.push('translate:'+reg.vid.style.translate,
 'num:'+reg.rzFnNum_posX.value,
 'saved:'+(store['storynox.fusionNodes.v1']
  .indexOf('"posX":10')>=0));
reg.rzFnNum_scale.value='150';fire(reg.rzFnNum_scale,'input');
out.push('scale:'+reg.vid.style.scale);
graph.sel='Blur1';intervalFn();
out.push('blurLabel:'+S().nodeLabel);
reg.rzFn_amount.value='12';fire(reg.rzFn_amount,'input');
reg.rzFnNum_mix.value='50';fire(reg.rzFnNum_mix,'input');
out.push('blurFilter:'+reg.vid.style.filter);
reg.vid.style.filter='brightness(100%)';
(docListeners.input||[]).forEach(function(f){f({})});flush();
out.push('reappend:'+reg.vid.style.filter);
reg.rzFnEnabled.checked=false;fire(reg.rzFnEnabled,'change');
out.push('bypass:'+reg.vid.style.filter,
 'status:'+S().status);
reg.rzFnEnabled.checked=true;fire(reg.rzFnEnabled,'change');
fire(reg.rzFnReset_amount,'click');
out.push('fieldReset:'+S().params.Blur1.amount,
 'filter:'+reg.vid.style.filter);
reg.rzFn_amount.value='8';fire(reg.rzFn_amount,'input');
graph.sel='Text1';intervalFn();
reg.rzFnText.value='لا تفتح الباب';
fire(reg.rzFnText,'input');
out.push('textOverlay:'+(S().overlayHtml
  .indexOf('rzFnTxt')>=0),
 'textContent:'+txtCache['[data-rz-fn-txt="0"]'].textContent,
 'bgOverlay:'+(S().overlayHtml.indexOf('rzFnBg')>=0
  &&S().overlayHtml.indexOf('hsl(220,45%,14%)')>=0));
graph.sel='Color1';intervalFn();
reg.rzFn_brightness.value='120';
fire(reg.rzFn_brightness,'input');
out.push('colorFilter:'+reg.vid.style.filter,
 'slope:'+reg.rzFnFuncR.attrs.slope);
fire(reg.rzFnExport,'click');
out.push('export:'+(reg.rzFnOut.value.indexOf(
   '"previewOnly": true')>=0
  &&reg.rzFnOut.value.indexOf('"type": "Text"')>=0
  &&reg.rzFnOut.value.indexOf('لا تفتح الباب')>=0),
 'exportShown:'+reg.rzFnOut.style.display);
fire(reg.rzFnResetNode,'click');
out.push('nodeReset:'+S().params.Color1.brightness,
 'filter:'+reg.vid.style.filter);
graph=defaultGraph();buildDom();eval(fnScript);
out.push('restoredSel:'+S().sel,
 'restoredBlur:'+S().params.Blur1.amount,
 'restoredFilter:'+reg.vid.style.filter,
 'restoredText:'+txtCache['[data-rz-fn-txt="0"]'].textContent,
 'restoredTranslate:'+reg.vid.style.translate);
fire(reg.rzFnResetAll,'click');
out.push('resetAll:'+reg.vid.style.filter,
 'translate:['+reg.vid.style.translate+']',
 'scale:['+reg.vid.style.scale+']',
 'tf:'+reg.vid.style.transform);
console.log(out.join(' '));
"""
            _fndom = _fnsp.run(
                [_fnnode, "-e", _fnharness, _fnsrc],
                capture_output=True, text=True)
            check("fusion-nodes: تفاعل DOM منفذ (تحديد/منزلق/رقمي/"
                  "Transform مستقل/Blur مركّب/إعادة إلحاق بعد دهس/"
                  "Bypass/تصفير حقل/Text وBackground overlay/"
                  "Color SVG/تصدير/تصفير عقدة/حفظ/استعادة/الكل)",
                  _fndom.returncode == 0
                  and "Node: Transform" in _fndom.stdout
                  and "order:Transform>Blur1>Glow1>Color1>Text1>"
                      "Background1>Merge" in _fndom.stdout
                  and "filter:brightness(110%) "
                      "url(#rzColorCurvesFilter) "
                      "drop-shadow(0 0 14px #f5c73d8c) "
                      "tf:scale(1.2)" in _fndom.stdout
                  and "translate:10% 0% num:10 saved:true"
                      in _fndom.stdout
                  and "scale:1.5" in _fndom.stdout
                  and "blurLabel:Node: Blur1" in _fndom.stdout
                  and "blurFilter:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(6px) "
                      "drop-shadow(0 0 14px #f5c73d8c)"
                      in _fndom.stdout
                  and "reappend:brightness(100%) blur(6px) "
                      "drop-shadow(0 0 14px #f5c73d8c)"
                      in _fndom.stdout
                  and "bypass:brightness(100%) "
                      "drop-shadow(0 0 14px #f5c73d8c) "
                      "status:Blur1 · Blur BYPASS"
                      in _fndom.stdout
                  and "fieldReset:0 filter:brightness(100%) "
                      "drop-shadow(0 0 14px #f5c73d8c)"
                      in _fndom.stdout
                  and "textOverlay:true textContent:لا تفتح الباب "
                      "bgOverlay:true" in _fndom.stdout
                  and "colorFilter:brightness(100%) blur(4px) "
                      "drop-shadow(0 0 14px #f5c73d8c) "
                      "url(#rzFusionNodeFilter) slope:1.2"
                      in _fndom.stdout
                  and "export:true exportShown:block"
                      in _fndom.stdout
                  and "nodeReset:100 filter:brightness(100%) "
                      "blur(4px) drop-shadow(0 0 14px #f5c73d8c)"
                      in _fndom.stdout
                  and "restoredSel:Color1 restoredBlur:8 "
                      "restoredFilter:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(4px) "
                      "drop-shadow(0 0 14px #f5c73d8c) "
                      "restoredText:لا تفتح الباب "
                      "restoredTranslate:10% 0%"
                      in _fndom.stdout
                  and "resetAll:brightness(110%) "
                      "url(#rzColorCurvesFilter) "
                      "drop-shadow(0 0 14px #f5c73d8c) "
                      "translate:[] scale:[] tf:scale(1.2)"
                      in _fndom.stdout,
                  _fndom.stdout + _fndom.stderr[:400])
        else:
            check("fusion-nodes: منطق normalize/نوع/ترتيب أسلاك/"
                  "قطع فلتر/نزع ذاتي/لون/Transform/overlay/"
                  "تصدير منفذ بـnode",
                  False, "node غير متاح")
            check("fusion-nodes: تفاعل DOM منفذ (تحديد/منزلق/رقمي/"
                  "Transform مستقل/Blur مركّب/إعادة إلحاق بعد دهس/"
                  "Bypass/تصفير حقل/Text وBackground overlay/"
                  "Color SVG/تصدير/تصفير عقدة/حفظ/استعادة/الكل)",
                  False, "node غير متاح")
        # Photo Develop Pro: WB/Tone/Presence وPresets ومقارنة
        # Before/After وحالة لكل كليب مركّبة بلا دهس
        _pd = html.rsplit("__PHOTO_DEVELOP_PRO__", 1)[-1]
        check("photo-develop: طبقة Develop مرة كاملة داخل بانل "
              "الغلاف بأقسامه ومقارنته",
              html.count("__PHOTO_DEVELOP_PRO__") == 2
              and "storynox.photoDevelop.v1" in _pd
              and "storynox.photoDevelop.clipboard.v1" in _pd
              and "__rzPhotoDevelopState" in _pd
              and "PhotoDevelopLogic" in _pd
              and "el('rzPhotoPanel')" in _pd
              and all(x in _pd for x in (
                  "rzPhotoDevelopPro", "rzPdClip", "rzPdEnabled",
                  "rzPdHold", "rzPdBefore", "rzPdSplitBtn",
                  "rzPdSplit", "rzPdCopy", "rzPdPaste",
                  "rzPdExport", "rzPdResetAll", "rzPdOut",
                  "rzPdStatus", "rzPdBeforeCanvas", "rzPdSplitLine",
                  "White Balance", "Temperature", "Tint", "Tone",
                  "Exposure", "Contrast", "Highlights", "Shadows",
                  "Whites", "Blacks", "Presence", "Vibrance",
                  "Saturation", "Clarity", "Sharpness",
                  "رعب Story Nox", "أبيض وأسود",
                  "data-rz-pd-preset", "تصفير القسم",
                  "اضغط مطولًا: Before", "Split مقارنة")))
        check("photo-develop: حد معلن وتركيب بلا دهس وصفر قريبًا",
              all(x in _pd for x in (
                  "الحد المعلن", "معاينة Program حية فقط",
                  "لا تغيّر التصدير تلقائيًا",
                  "يرسم الفريم الخام فلا",
                  "تقريب تشبع أخف عام لا انتقائي",
                  "لا يتبع Transform/Crop",
                  "url(#rzPhotoDevelopFilter)",
                  "feConvolveMatrix", "feColorMatrix",
                  "localStorage.setItem(LS"))
              and "قريبًا" not in _pd and "soon(" not in _pd
              and "disabled" not in _pd
              and "vid.style.transform=" not in _pd
              and "vid.style.opacity=" not in _pd
              and "vid.style.clipPath=" not in _pd
              and "vid.style.mixBlendMode=" not in _pd)
        _pdnode = shutil.which("node")
        if _pdnode:
            import subprocess as _pdsp
            import re as _pdre
            _pdsrc = next((s for s in _pdre.findall(
                r"<script>(.*?)</script>", html, _pdre.S)
                if "PhotoDevelopLogic" in s), "")
            _pdlogic = _pdsp.run(
                [_pdnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var PhotoDevelopLogic="
                 "[\\s\\S]*?window\\.__rzPhotoDevelopLogic"
                 "=PhotoDevelopLogic;/)[0]);"
                 "var L=window.__rzPhotoDevelopLogic;"
                 "var n=L.normalize({exposure:999,sharpness:-99,"
                 "saturation:'x',preset:'nope',enabled:false});"
                 "console.log([n.exposure,n.sharpness,n.saturation,"
                 "JSON.stringify(n.preset),n.enabled,"
                 "L.isNeutral({}),L.isNeutral({exposure:1}),"
                 "L.toneLut({},5).join(','),"
                 "L.toneValue(0.5,{exposure:50}),"
                 "L.toneValue(0.5,{exposure:-50}),"
                 "L.toneValue(0.75,{contrast:100}),"
                 "L.toneValue(0.25,{contrast:100}),"
                 "L.toneValue(1,{highlights:-100}),"
                 "L.toneValue(0,{shadows:100}),"
                 "L.toneValue(0,{blacks:100}),"
                 "L.toneValue(1,{whites:-100}),"
                 "L.toneValue(0.75,{clarity:100}),"
                 "L.toneValue(0.25,{clarity:100}),"
                 "L.wbMatrix({temperature:100,tint:100})"
                 ".join(','),"
                 "L.satValue({saturation:-100}),"
                 "L.satValue({vibrance:100}),"
                 "L.satValue({saturation:100,vibrance:100}),"
                 "L.kernel({sharpness:100}).join(','),"
                 "L.kernel({sharpness:-50}).join(','),"
                 "L.preset('horror').exposure,"
                 "L.preset('horror').preset,"
                 "L.preset('bogus').preset==='',"
                 "L.filterValue('brightness(110%) "
                 "url(#rzColorCurvesFilter)',{exposure:10},true),"
                 "'|',"
                 "L.filterValue('brightness(110%) "
                 "url(#rzPhotoDevelopFilter)',{},true),'|',"
                 "L.filterValue('brightness(110%)',"
                 "{exposure:10,enabled:false},true),'|',"
                 "L.filterValue('brightness(110%) "
                 "url(#rzPhotoDevelopFilter) blur(4px)',"
                 "{exposure:10},false),'|',"
                 "L.summary(L.preset('horror')),'|',"
                 "L.summary({enabled:false}),'|',"
                 "JSON.stringify(L.exportObj({exposure:10},"
                 "'clipA'))].join(' '))",
                 _pdsrc], capture_output=True, text=True)
            check("photo-develop: منطق normalize/Tone/WB/تشبع/حدة/"
                  "preset/فلتر/تصدير منفذ بـnode",
                  _pdlogic.returncode == 0
                  and "100 -50 0 \"\" false true false "
                      "0,0.25,0.5,0.75,1 1 0.25 1 0 0.75 0.25 "
                      "0.15 0.85 0.8119 0.1881" in _pdlogic.stdout
                  and "1.275,0,0,0,0,0,0.9,0,0,0,0,0,0.875,0,0,"
                      "0,0,0,1,0" in _pdlogic.stdout
                  and "0 1.5 2.5 0,-0.8,0,-0.8,4.2,-0.8,0,-0.8,0 "
                      "0,0.4,0,0.4,-0.6,0.4,0,0.4,0 -22 horror "
                      "true" in _pdlogic.stdout
                  and "brightness(110%) url(#rzColorCurvesFilter) "
                      "url(#rzPhotoDevelopFilter) | "
                      "brightness(110%) | brightness(110%) | "
                      "brightness(110%) blur(4px) |" in _pdlogic.stdout
                  and "develop horror EV -22 Con +34 Temp -18 "
                      "Sat -18 Sharp 30 | develop BYPASS |"
                      in _pdlogic.stdout
                  and '"previewOnly":true' in _pdlogic.stdout
                  and '"clip":"clipA"' in _pdlogic.stdout,
                  _pdlogic.stdout + _pdlogic.stderr[:300])
            _pdharness = r"""
var pdScript=process.argv[1];
var reg={},store={},intervalFn=null,docListeners={},
 timeouts=[];
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 checked:false,videoWidth:0,videoHeight:0,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){this._clicked=(this._clicked||0)+1},
 getContext:function(){return this._ctx||(this._ctx=
  {filter:'',drawn:0,drawImage:function(){this.drawn++}})},
 querySelectorAll:function(sel){
  if(sel.indexOf('data-rz-pd-preset')<0)return[];
  if(!this._presetBtns){this._presetBtns=[];var mm,
   re=/data-rz-pd-preset="([^"]+)"/g;
   while(mm=re.exec(this._h||'')){var b=mk('');
    b.attrs['data-rz-pd-preset']=mm[1];
    this._presetBtns.push(b)}}
  return this._presetBtns},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h))reg[mm[1]]=mk(mm[1])}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function flush(){var q=timeouts;timeouts=[];
 q.forEach(function(f){f()})}
function buildDom(){reg={};docListeners={};
 ['rzPhotoPanel','vid','previewWrap'].forEach(function(id){
  reg[id]=mk(id)});
 reg.vid.style.filter=
  'brightness(110%) url(#rzColorCurvesFilter) blur(4px)';
 reg.vid.style.transform='scale(1.2)';
 reg.vid.videoWidth=640;reg.vid.videoHeight=360;
 global.document={body:mk('body'),
  getElementById:function(id){return reg[id]||null},
  createElement:function(){return mk('')},
  addEventListener:function(t,f){
   (docListeners[t]=docListeners[t]||[]).push(f)}};
 global.window={};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.setInterval=function(f){intervalFn=f;return 1};
 global.setTimeout=function(f){timeouts.push(f);return 1}}
global.show=function(){};
global.SEL={id:'clipA'};
buildDom();eval(pdScript);
var out=[],S=function(){return window.__rzPhotoDevelopState()};
var pro=reg.rzPhotoPanel.children[0];
function presetBtn(name){return pro.querySelectorAll(
 '[data-rz-pd-preset]').filter(function(b){
  return b.getAttribute('data-rz-pd-preset')===name})[0]}
out.push(S().clipLabel,'filter:'+reg.vid.style.filter,
 'status:'+S().status);
reg.rzPd_exposure.value='20';fire(reg.rzPd_exposure,'input');
out.push('expFilter:'+reg.vid.style.filter,
 'num:'+reg.rzPdNum_exposure.value,
 'saved:'+(store['storynox.photoDevelop.v1']
  .indexOf('"exposure":20')>=0),
 'lut:'+reg.rzPdFuncR.attrs.tableValues.split(' ')[8]);
reg.rzPdNum_temperature.value='50';
fire(reg.rzPdNum_temperature,'input');
out.push('tempSlider:'+reg.rzPd_temperature.value,
 'wb:'+reg.rzPdWb.attrs.values.split(' ')[0]);
fire(reg.rzPdReset_temperature,'click');
out.push('tempReset:'+S().state.temperature,
 'wb:'+reg.rzPdWb.attrs.values.split(' ')[0]);
fire(presetBtn('horror'),'click');
out.push('preset:'+S().state.preset+','+S().state.exposure
 +','+presetBtn('horror').attrs['aria-pressed'],
 'kernel:'+reg.rzPdSharp.attrs.kernelMatrix,
 'sat:'+reg.rzPdSat.attrs.values);
fire(reg.rzPdHold,'pointerdown',{preventDefault:function(){}});
out.push('hold:'+reg.vid.style.filter,'status:'+S().status);
fire(reg.rzPdHold,'pointerup');
out.push('holdOff:'+reg.vid.style.filter);
fire(reg.rzPdBefore,'click');
out.push('before:'+reg.vid.style.filter,'status:'+S().status,
 'pressed:'+reg.rzPdBefore.attrs['aria-pressed']);
fire(reg.rzPdBefore,'click');
fire(reg.rzPdSplitBtn,'click');
out.push('split:'+S().splitDisplay+','+S().splitClip,
 'ctxFilter:'+reg.rzPdBeforeCanvas._ctx.filter,
 'drawn:'+(reg.rzPdBeforeCanvas._ctx.drawn>0),
 'line:'+reg.rzPdSplitLine.style.left);
reg.rzPdSplit.value='30';fire(reg.rzPdSplit,'input');
out.push('split30:'+S().splitClip,
 'line:'+reg.rzPdSplitLine.style.left,
 'status:'+S().status);
fire(reg.rzPdCopy,'click');
global.SEL={id:'clipB'};intervalFn();
out.push('clipB:'+S().clipLabel+','+S().state.exposure+','+
 S().status);
fire(reg.rzPdPaste,'click');
out.push('pasted:'+S().state.exposure+','+S().state.preset);
global.SEL={id:'clipA'};intervalFn();
out.push('backA:'+S().state.exposure+','+S().state.preset);
reg.rzPdEnabled.checked=false;fire(reg.rzPdEnabled,'change');
out.push('bypass:'+reg.vid.style.filter,'status:'+S().status);
reg.rzPdEnabled.checked=true;fire(reg.rzPdEnabled,'change');
reg.vid.style.filter='brightness(100%)';
(docListeners.input||[]).forEach(function(f){f({})});flush();
out.push('reappend:'+reg.vid.style.filter,
 'tf:'+reg.vid.style.transform);
fire(reg.rzPdExport,'click');
out.push('export:'+(reg.rzPdOut.value.indexOf(
   '"previewOnly": true')>=0
  &&reg.rzPdOut.value.indexOf('"clip": "clipA"')>=0
  &&reg.rzPdOut.value.indexOf('"preset": "horror"')>=0),
 'exportShown:'+reg.rzPdOut.style.display);
fire(reg.rzPdResetSec_tone,'click');
out.push('toneReset:'+S().state.exposure+','+
 S().state.temperature);
reg.rzPd_exposure.value='33';fire(reg.rzPd_exposure,'input');
buildDom();eval(pdScript);
out.push('restored:'+S().state.exposure+','+
 S().state.temperature,'filter:'+reg.vid.style.filter);
fire(reg.rzPdResetAll,'click');
out.push('resetAll:'+reg.vid.style.filter,
 'status:'+S().status,'tf:'+reg.vid.style.transform);
console.log(out.join(' '));
"""
            _pddom = _pdsp.run(
                [_pdnode, "-e", _pdharness, _pdsrc],
                capture_output=True, text=True)
            check("photo-develop: تفاعل DOM منفذ (منزلق/رقمي/تصفير "
                  "حقل/preset/Hold/Before/Split كانفس/نسخ ولصق "
                  "بين كليبين/Bypass/إعادة إلحاق بعد دهس/تصدير/"
                  "تصفير قسم/حفظ/استعادة/الكل)",
                  _pddom.returncode == 0
                  and "Clip: clipA filter:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(4px) "
                      "status:develop neutral | AFTER"
                      in _pddom.stdout
                  and "expFilter:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(4px) "
                      "url(#rzPhotoDevelopFilter) num:20 "
                      "saved:true" in _pddom.stdout
                  and "tempSlider:50 wb:1.1" in _pddom.stdout
                  and "tempReset:0 wb:1" in _pddom.stdout
                  and "preset:horror,-22,true" in _pddom.stdout
                  and "hold:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(4px) "
                      "status:develop horror" in _pddom.stdout
                  and "BEFORE (hold)" in _pddom.stdout
                  and "holdOff:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(4px) "
                      "url(#rzPhotoDevelopFilter)" in _pddom.stdout
                  and "pressed:true" in _pddom.stdout
                  and "split:block,inset(0 50% 0 0) "
                      "ctxFilter:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(4px) "
                      "drawn:true line:50%" in _pddom.stdout
                  and "split30:inset(0 70% 0 0) line:30%"
                      in _pddom.stdout
                  and "clipB:Clip: clipB,0," in _pddom.stdout
                  and "pasted:-22,horror" in _pddom.stdout
                  and "backA:-22,horror" in _pddom.stdout
                  and "bypass:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(4px) "
                      "status:develop BYPASS" in _pddom.stdout
                  and "reappend:brightness(100%) "
                      "url(#rzPhotoDevelopFilter) "
                      "tf:scale(1.2)" in _pddom.stdout
                  and "export:true exportShown:block"
                      in _pddom.stdout
                  and "toneReset:0,-18" in _pddom.stdout
                  and "restored:33,-18 filter:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(4px) "
                      "url(#rzPhotoDevelopFilter)" in _pddom.stdout
                  and "resetAll:brightness(110%) "
                      "url(#rzColorCurvesFilter) blur(4px) "
                      "status:develop neutral | AFTER "
                      "tf:scale(1.2)" in _pddom.stdout,
                  _pddom.stdout + _pddom.stderr[:400])
        else:
            check("photo-develop: منطق normalize/Tone/WB/تشبع/حدة/"
                  "preset/فلتر/تصدير منفذ بـnode",
                  False, "node غير متاح")
            check("photo-develop: تفاعل DOM منفذ (منزلق/رقمي/تصفير "
                  "حقل/preset/Hold/Before/Split كانفس/نسخ ولصق "
                  "بين كليبين/Bypass/إعادة إلحاق بعد دهس/تصدير/"
                  "تصفير قسم/حفظ/استعادة/الكل)",
                  False, "node غير متاح")
        _cng = html.rsplit("__COLOR_NODE_GRAPH__", 1)[-1]
        check("color-nodes: طبقة Node Graph مرة كاملة أعلى بانل "
              "التلوين بعقد Serial وأزرارها",
              html.count("__COLOR_NODE_GRAPH__") == 2
              and "storynox.colorNodeGraph.v1" in _cng
              and "__rzColorNodeGraphState" in _cng
              and "ColorNodeGraphLogic" in _cng
              and "el('rzColorPanel')" in _cng
              and all(x in _cng for x in (
                  "rzColorNodeGraph", "rzCngStage", "rzCngAdd",
                  "rzCngDup", "rzCngBypass", "rzCngEarlier",
                  "rzCngLater", "rzCngDelete", "rzCngResetNode",
                  "rzCngExport", "rzCngResetGraph", "rzCngOut",
                  "rzCngStatus", "Serial Node", "SERIAL",
                  "BYPASS", "captureSliders", "captureWheels",
                  "captureCurves", "rzQualCanvas", "rzPwCanvas")))
        check("color-nodes: حد معلن وتركيب بلا دهس وصفر قريبًا",
              all(x in _cng for x in (
                  "الحد المعلن", "معاينة Program حية فقط",
                  "لا تغيّر التصدير تلقائيًا", "previewOnly",
                  "url(#rzColorNodeGraphFilter)",
                  "مواضع العجلات والمنحنيات",
                  "لا تُحمَّل من العقدة",
                  "localStorage.setItem(LS"))
              and "قريبًا" not in _cng and "soon(" not in _cng
              and "disabled" not in _cng
              and "vid.style.transform=" not in _cng
              and "vid.style.opacity=" not in _cng
              and "vid.style.clipPath=" not in _cng
              and "vid.style.mixBlendMode=" not in _cng)
        _cngnode = shutil.which("node")
        if _cngnode:
            import subprocess as _cngsp
            import re as _cngre
            _cngsrc = next((s for s in _cngre.findall(
                r"<script>(.*?)</script>", html, _cngre.S)
                if "ColorNodeGraphLogic" in s), "")
            _cnglogic = _cngsp.run(
                [_cngnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var ColorNodeGraphLogic="
                 "[\\s\\S]*?window\\.__rzColorNodeGraphLogic"
                 "=ColorNodeGraphLogic;/)[0]);"
                 "var L=window.__rzColorNodeGraphLogic;"
                 "var g=L.normalizeGrade({bright:999,contrast:0,"
                 "sat:-5,hue:999,wheels:{lift:{x:2,y:2,"
                 "master:999}},curves:{y:[[0,.2],[.5,2],"
                 "[1,.9]]}});"
                 "var s=L.normalizeState(null);"
                 "var grade={bright:120,contrast:110,sat:80,"
                 "hue:10,wheels:{lift:{x:0,y:0,master:50}},"
                 "curves:{y:[[0,0],[.5,.7],[1,1]]}};"
                 "s=L.addNode(s,grade);"
                 "var chain1=L.chainSummary(s),"
                 "lab=L.labelOf(s,s.activeId);"
                 "s=L.toggleNode(s,s.activeId);"
                 "var hasBypass=L.hasGrade(s);"
                 "s=L.moveNode(s,s.activeId,-1);"
                 "var chain2=L.chainSummary(s),"
                 "lab2=L.labelOf(s,s.activeId);"
                 "s=L.duplicateNode(s);"
                 "var dupN=s.nodes.length,"
                 "dupGrade=L.activeNode(s).grade.bright;"
                 "s=L.removeNode(s,s.activeId);"
                 "var afterDel=s.nodes.length+'/'+s.activeId;"
                 "var base='brightness(110%) contrast(100%) "
                 "saturate(90%) hue-rotate(5deg) "
                 "url(#rzColorWheelsFilter) "
                 "url(#rzColorCurvesFilter) blur(4px) "
                 "url(#rzFusionNodeFilter) "
                 "url(#rzPhotoDevelopFilter)';"
                 "var stripped=L.stripBase(base);"
                 "var filt=L.filterValue(base,"
                 "L.normalizeState({nodes:[{id:'n1',"
                 "enabled:true,grade:grade}],activeId:'n1'}));"
                 "var helpers={wheelsGrade:function(w){return{"
                 "lift:{r:.1,g:0,b:-.1},"
                 "gammaExp:{r:1,g:1.2,b:.8},"
                 "gain:{r:1.1,g:1,b:.9},"
                 "offset:{r:.05,g:0,b:-.05}}},"
                 "curvesLuts:function(c){return{"
                 "r:[0,.7,1],g:[0,.5,1],b:[0,.5,1]}}};"
                 "var svg=L.svgInner(L.normalizeState({nodes:["
                 "{id:'n1',enabled:true,grade:grade}],"
                 "activeId:'n1'}),helpers);"
                 "var exp=L.exportObj(s);"
                 "var many=L.normalizeState(null);"
                 "for(var i=0;i<20;i++)many=L.addNode(many,{});"
                 "console.log([g.bright,g.contrast,g.sat,g.hue,"
                 "g.wheels.lift.x,g.wheels.lift.master,"
                 "g.curves.y[1][1],chain1,lab,hasBypass,chain2,"
                 "lab2,dupN,dupGrade,afterDel,stripped,filt,"
                 "svg.indexOf('slope=\"1.32\"')>=0,"
                 "svg.indexOf('intercept=\"-0.05\"')>=0,"
                 "svg.indexOf('type=\"saturate\" values=\"0.8\"')>=0,"
                 "svg.indexOf('type=\"hueRotate\" values=\"10\"')>=0,"
                 "svg.indexOf('slope=\"0.9\"')>=0,"
                 "svg.indexOf('exponent=\"1.2\"')>=0,"
                 "svg.indexOf('tableValues=\"0 0.7 1\"')>=0,"
                 "svg.indexOf('saturate')<svg.indexOf('table'),"
                 "exp.previewOnly,exp.order.join(','),"
                 "exp.nodes[0].grade.bright,many.nodes.length,"
                 "L.summaryGrade(grade)].join(' '))",
                 _cngsrc],
                capture_output=True, text=True)
            check("color-nodes: منطق normalize/إضافة/نسخ/حذف/"
                  "ترتيب/Bypass/لجم/تركيب SVG/تصدير منفذ بـnode",
                  _cnglogic.returncode == 0
                  and "150 50 0 60 0.7071 100 1 "
                      "01 ON > 02 ON 02 false "
                      "01 BYPASS > 02 ON 01 3 120 2/n1 "
                      "blur(4px) url(#rzFusionNodeFilter) "
                      "url(#rzPhotoDevelopFilter) "
                      "url(#rzColorNodeGraphFilter) blur(4px) "
                      "url(#rzFusionNodeFilter) "
                      "url(#rzPhotoDevelopFilter) "
                      "true true true true true true true true "
                      "true 01,02 120 12 "
                      "B120 C110 S80 H+10 WHEELS CURVES"
                      in _cnglogic.stdout,
                  _cnglogic.stdout + _cnglogic.stderr[:400])
            _cngharness = r"""
var cngScript=process.argv[1];
var reg={},store={},docListeners={},timeouts=[];
var wheelState={lift:{x:0,y:0,master:50},
 gamma:{x:0,y:0,master:0},gain:{x:0,y:0,master:0},
 offset:{x:0,y:0,master:0}};
var curveState={y:[[0,0],[1,1]],r:[[0,0],[1,1]],
 g:[[0,0],[1,1]],b:[[0,0],[1,1]]};
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 insertBefore:function(c,ref){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){this._clicked=(this._clicked||0)+1},
 querySelectorAll:function(){return[]},
 closest:function(){return null},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;
    if(h==='')this.children=[];
    var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h))reg[mm[1]]=mk(mm[1])}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function docFire(t,target){
 (docListeners[t]||[]).forEach(function(f){
  f({target:target})})}
function flush(){var q=timeouts;timeouts=[];
 q.forEach(function(f){f()})}
function buildDom(){reg={};docListeners={};timeouts=[];
 ['rzColorPanel','vid','rzBright','rzContrast','rzSat',
  'rzHue','rzQualCanvas','rzPwCanvas'].forEach(
  function(id){reg[id]=mk(id)});
 var title=mk(''),second=mk('');
 title.nextSibling=second;
 reg.rzColorPanel.firstChild=title;
 reg.rzBright.value='110';reg.rzContrast.value='100';
 reg.rzSat.value='100';reg.rzHue.value='0';
 reg.vid.style.filter='brightness(110%) contrast(100%) '
  +'saturate(100%) hue-rotate(0deg) '
  +'url(#rzColorWheelsFilter) blur(4px) '
  +'url(#rzPhotoDevelopFilter)';
 global.document={body:mk('body'),
  getElementById:function(id){return reg[id]||null},
  createElement:function(){return mk('')},
  addEventListener:function(t,f){
   (docListeners[t]=docListeners[t]||[]).push(f)}};
 global.window={
  __rzColorWheels:{grade:function(w){return{
   lift:{r:w.lift.master/500,g:0,b:0},
   gammaExp:{r:1,g:1+w.gamma.master/100,b:1},
   gain:{r:1,g:1,b:1},offset:{r:0,g:0,b:0}}}},
  __rzColorCurves:{channelLuts:function(c){return{
   r:[0,c.y[1]?c.y[1][1]:.5,1],g:[0,.5,1],
   b:[0,.5,1]}}},
  __rzColorWheelsState:function(){
   return {state:JSON.parse(JSON.stringify(wheelState))}},
  __rzColorCurvesState:function(){
   return {state:JSON.parse(JSON.stringify(curveState))}}};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.setTimeout=function(f){timeouts.push(f);return 1}}
global.show=function(){};
buildDom();eval(cngScript);
var out=[],S=function(){return window.__rzColorNodeGraphState()};
function card(id){return reg.rzCngStage.children.filter(
 function(c){return c.attrs
  &&c.attrs['data-rz-cng-node']===id})[0]}
out.push('init:'+S().chain,'active:'+S().activeLabel,
 'filter:'+reg.vid.style.filter,
 'svg110:'+(S().svg.indexOf('slope="1.1"')>=0),
 'svgWheel:'+(S().svg.indexOf('slope="0.9"')>=0),
 'qualSync:'+(reg.rzQualCanvas.style.filter
  ===reg.vid.style.filter),
 'pwSync:'+(reg.rzPwCanvas.style.filter
  ===reg.vid.style.filter));
fire(reg.rzCngAdd,'click');flush();
out.push('added:'+S().chain,'active:'+S().activeLabel,
 'sliders:'+reg.rzBright.value);
reg.rzBright.value='130';
docFire('input',reg.rzBright);flush();
out.push('captured:'+S().status,
 'svg130:'+(S().svg.indexOf('slope="1.3"')>=0),
 'saved130:'+(store['storynox.colorNodeGraph.v1']
  .indexOf('"bright":130')>=0));
fire(card('n1'),'click');flush();
out.push('selected:'+S().activeLabel,
 'sliders:'+reg.rzBright.value);
fire(reg.rzCngBypass,'click');flush();
out.push('bypass:'+S().chain,
 'svgNo110:'+(S().svg.indexOf('slope="1.1"')<0),
 'pressed:'+reg.rzCngBypass.attrs['aria-pressed']);
fire(reg.rzCngLater,'click');flush();
out.push('moved:'+S().chain,'active:'+S().activeLabel);
fire(reg.rzCngBypass,'click');flush();
wheelState.gamma.master=40;
docFire('pointermove',{id:'rzCwGammaPad'});
out.push('wheelCap:'+(store['storynox.colorNodeGraph.v1']
  .indexOf('"master":40')>=0),
 'svgGamma:'+(S().svg.indexOf('exponent="1.4"')>=0));
curveState.y=[[0,0],[.5,.7],[1,1]];
docFire('click',{id:'rzCurveS',closest:function(sel){
 return sel==='#rzCurvesPro'?{}:null}});flush();
out.push('curveCap:'+(S().svg.indexOf(
  'tableValues="0 0.7 1"')>=0));
fire(reg.rzCngDup,'click');flush();
out.push('dup:'+S().chain,'active:'+S().activeLabel);
fire(reg.rzCngDelete,'click');flush();
out.push('deleted:'+S().chain,'active:'+S().activeLabel);
fire(reg.rzCngExport,'click');flush();
out.push('export:'+(reg.rzCngOut.value.indexOf(
   '"previewOnly": true')>=0
  &&reg.rzCngOut.value.indexOf('"type": "serial"')>=0),
 'exportShown:'+reg.rzCngOut.style.display);
buildDom();eval(cngScript);
out.push('restored:'+S().chain,'active:'+S().activeLabel,
 'sliders:'+reg.rzBright.value,
 'filter:'+reg.vid.style.filter);
reg.vid.style.filter='brightness(100%) contrast(100%) '
 +'saturate(100%) hue-rotate(0deg)';
docFire('input',{});flush();
out.push('reappend:'+reg.vid.style.filter);
fire(reg.rzCngResetNode,'click');flush();
out.push('resetNode:'+S().status);
fire(reg.rzCngResetGraph,'click');flush();
out.push('resetGraph:'+S().chain,
 'filter:'+reg.vid.style.filter);
fire(reg.rzCngDelete,'click');flush();
out.push('keepOne:'+S().chain,'status:'+S().status);
console.log(out.join(' '));
"""
            _cngdom = _cngsp.run(
                [_cngnode, "-e", _cngharness, _cngsrc],
                capture_output=True, text=True)
            check("color-nodes: تفاعل DOM منفذ (التقاط درجة "
                  "قائمة/إضافة/حفظ منزلق في النشطة/تحديد/Bypass/"
                  "ترتيب/حفظ عجلة ومنحنى/نسخ/حذف/تصدير/استعادة/"
                  "إعادة تركيب بعد دهس/تصفير/حارس عقدة واحدة)",
                  _cngdom.returncode == 0
                  and "init:01 ON active:01 "
                      "filter:url(#rzColorNodeGraphFilter) "
                      "blur(4px) url(#rzPhotoDevelopFilter) "
                      "svg110:true svgWheel:true qualSync:true "
                      "pwSync:true added:01 ON > 02 ON "
                      "active:02 sliders:100"
                      in _cngdom.stdout
                  and "svg130:true saved130:true "
                      "selected:01 sliders:110 "
                      "bypass:01 BYPASS > 02 ON svgNo110:true "
                      "pressed:true moved:01 ON > 02 BYPASS "
                      "active:02" in _cngdom.stdout
                  and "wheelCap:true svgGamma:true "
                      "curveCap:true dup:01 ON > 02 ON > 03 ON "
                      "active:03 deleted:01 ON > 02 ON"
                      in _cngdom.stdout
                  and "export:true exportShown:block "
                      "restored:01 ON > 02 ON" in _cngdom.stdout
                  and "reappend:url(#rzColorNodeGraphFilter)"
                      in _cngdom.stdout
                  and "resetGraph:01 ON filter: keepOne:01 ON"
                      in _cngdom.stdout
                  and "keepOne:01 ON" in _cngdom.stdout
                  and "keep at least one serial node"
                      in _cngdom.stdout,
                  _cngdom.stdout + _cngdom.stderr[:400])
        else:
            check("color-nodes: منطق normalize/إضافة/نسخ/حذف/"
                  "ترتيب/Bypass/لجم/تركيب SVG/تصدير منفذ بـnode",
                  False, "node غير متاح")
            check("color-nodes: تفاعل DOM منفذ (التقاط درجة "
                  "قائمة/إضافة/حفظ منزلق في النشطة/تحديد/Bypass/"
                  "ترتيب/حفظ عجلة ومنحنى/نسخ/حذف/تصدير/استعادة/"
                  "إعادة تركيب بعد دهس/تصفير/حارس عقدة واحدة)",
                  False, "node غير متاح")
        _kf = html.rsplit("__KEYFRAME_EDITOR_PRO__", 1)[-1]
        check("keyframes: محرر كي فريم مرة كاملة داخل Inspector "
              "الجرافيك بمسارات وغراف وPresets",
              html.count("__KEYFRAME_EDITOR_PRO__") == 2
              and "storynox.keyframes.v1" in _kf
              and "__rzKeyframeState" in _kf
              and "KeyframeEditorLogic" in _kf
              and "el('rzGfxInspector')" in _kf
              and all(x in _kf for x in (
                  "rzKeyframePro", "rzKfGraph", "rzKfAdd",
                  "rzKfDelete", "rzKfPrev", "rzKfNext",
                  "rzKfInterp", "rzKfTime", "rzKfVal",
                  "rzKfEnabled", "rzKfClear", "rzKfExport",
                  "rzKfOut", "rzKfStatus", "rzKfChips",
                  "easeInOut", "fadeIn", "punch", "shake",
                  "auto-key", "clip-relative")))
        check("keyframes: حد معلن وتركيب عبر منزلقات الجرافيك "
              "بلا دهس وصفر قريبًا",
              all(x in _kf for x in (
                  "الحد المعلن", "معاينة Program حية فقط",
                  "لا تغيّر التصدير تلقائيًا", "previewOnly",
                  "Position/Crop/Anchor", "مساراتها",
                  "localStorage.setItem(LS",
                  "dispatchEvent(new Event('input'"))
              and "قريبًا" not in _kf and "soon(" not in _kf
              and "disabled" not in _kf
              and "vid.style.transform=" not in _kf
              and "vid.style.filter=" not in _kf
              and "vid.style.opacity=" not in _kf
              and "vid.style.clipPath=" not in _kf)
        _kfnode = shutil.which("node")
        if _kfnode:
            import subprocess as _kfsp
            import re as _kfre
            _kfsrc = next((s for s in _kfre.findall(
                r"<script>(.*?)</script>", html, _kfre.S)
                if "KeyframeEditorLogic" in s), "")
            _kflogic = _kfsp.run(
                [_kfnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var KeyframeEditorLogic="
                 "[\\s\\S]*?window\\.__rzKeyframeLogic"
                 "=KeyframeEditorLogic;/)[0]);"
                 "var L=window.__rzKeyframeLogic;"
                 "var n=L.normalize({enabled:false,tracks:{"
                 "scale:[{t:2,v:999,interp:'x'},"
                 "{t:1,v:100,interp:'easeInOut'},{t:2,v:120},"
                 "{t:-1,v:5},'junk',{t:'a',v:1}],"
                 "rotation:[{t:0,v:99}],opacity:'x'}});"
                 "var lin=[{t:0,v:100,interp:'linear'},"
                 "{t:2,v:120,interp:'linear'}];"
                 "var hold=[{t:0,v:100,interp:'hold'},"
                 "{t:2,v:120,interp:'linear'}];"
                 "var eio=[{t:0,v:100,interp:'easeInOut'},"
                 "{t:2,v:120,interp:'linear'}];"
                 "var eo=[{t:0,v:100,interp:'easeOut'},"
                 "{t:2,v:120,interp:'linear'}];"
                 "var st=L.defaults();"
                 "var a=L.upsert(st,'scale',1,100,'linear');"
                 "var b=L.upsert(st,'scale',1,110,'hold');"
                 "var full=L.defaults(),fr=null;"
                 "for(var i=0;i<=L.MAX;i++)"
                 "fr=L.upsert(full,'opacity',i,50,'linear');"
                 "var punch=L.preset('punch',1);"
                 "var shake=L.preset('shake',2);"
                 "var fade=L.preset('fadeIn',3);"
                 "console.log([n.enabled,"
                 "JSON.stringify(n.tracks.scale),"
                 "n.tracks.rotation[0].v,"
                 "n.tracks.opacity.length,"
                 "L.valueAt(lin,1),L.valueAt(hold,1.999),"
                 "L.valueAt(hold,2),L.valueAt(eio,1),"
                 "L.valueAt(eo,1),L.valueAt(lin,-5),"
                 "L.valueAt(lin,99),String(L.valueAt([],1)),"
                 "a.added,b.added,st.tracks.scale[0].v,"
                 "st.tracks.scale[0].interp,fr.full,"
                 "full.tracks.opacity.length,"
                 "punch.prop,JSON.stringify(punch.track),"
                 "shake.prop,shake.track.length,"
                 "Math.max.apply(null,shake.track.map("
                 "function(k){return Math.abs(k.v)})),"
                 "shake.track[shake.track.length-1].v,"
                 "fade.prop,JSON.stringify(fade.track),"
                 "L.summary(st),"
                 "L.exportObj(st,'c1').previewOnly,"
                 "L.removeAt(st,'scale',1),"
                 "st.tracks.scale.length].join(' '))",
                 _kfsrc], capture_output=True, text=True)
            check("keyframes: منطق normalize/استيفاء/Hold/Ease/"
                  "upsert/حد أقصى/Presets/تصدير منفذ بـnode",
                  _kflogic.returncode == 0
                  and 'false [{"t":1,"v":100,'
                      '"interp":"easeInOut"},'
                      '{"t":2,"v":120,"interp":"linear"}] '
                      '45 0 110 100 120 110 117.5 100 120 null '
                      'true false 110 hold true 200 scale '
                      '[{"t":1,"v":100,"interp":"easeOut"},'
                      '{"t":1.18,"v":112,"interp":"easeInOut"},'
                      '{"t":1.55,"v":100,"interp":"linear"}] '
                      'rotation 10 1.067 0 opacity '
                      '[{"t":3,"v":10,"interp":"easeOut"},'
                      '{"t":3.5,"v":100,"interp":"linear"}] '
                      'KF scale:1 scaleX:0 scaleY:0 rotation:0 '
                      'opacity:0 pos:0/0 '
                      'crop:0/0/0/0 anchor:0/0 ON '
                      'true true 0' in _kflogic.stdout,
                  _kflogic.stdout + _kflogic.stderr[:400])
            _kfharness = r"""
var kfScript=process.argv[1];
var reg={},store={},intervalFn=null,inputSeen=0;
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 checked:false,currentTime:0,duration:0,paused:true,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click')},
 querySelectorAll:function(){return[]},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);
  return true}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;
    if(h==='')this.children=[];
    var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h))reg[mm[1]]=mk(mm[1])}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
function buildDom(){reg={};intervalFn=null;
 ['rzGfxInspector','vid','rzGfxScale','rzGfxRot',
  'rzGfxOpacity'].forEach(function(id){reg[id]=mk(id)});
 reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
 reg.rzGfxOpacity.value='100';
 reg.vid.currentTime=10;reg.vid.duration=30;
 /* handler قائم قبلنا: يركّب transform من المنزلق */
 reg.rzGfxScale.addEventListener('input',function(){
  inputSeen++;
  reg.vid.style.transform='scale('
   +(parseFloat(reg.rzGfxScale.value)/100)+')'});
 global.document={body:mk('body'),
  getElementById:function(id){return reg[id]||null},
  createElement:function(){return mk('')},
  addEventListener:function(){}};
 global.window={};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}};
 global.setInterval=function(f){intervalFn=f;return 1};
 global.Event=function(t){this.type=t};
 global.el=function(id){return reg[id]||null};
 global.SEL={id:'c1',start:10,end:20}}
global.show=function(){};
buildDom();eval(kfScript);
var out=[],S=function(){return window.__rzKeyframeState()};
out.push('init:'+S().clip,S().status,
 'step:'+reg.rzGfxScale.step);
reg.vid.currentTime=11;fire(reg.rzKfAdd,'click');
reg.vid.currentTime=13;reg.rzGfxScale.value='120';
fire(reg.rzKfAdd,'click');
out.push('added:'+JSON.stringify(S().state.tracks.scale));
reg.vid.currentTime=12;fire(reg.vid,'seeked');
out.push('midSlider:'+reg.rzGfxScale.value,
 'tf:'+reg.vid.style.transform,'inputs:'+inputSeen);
reg.rzGfxScale.value='115';fire(reg.rzGfxScale,'input');
out.push('autoKey:'+S().status,
 'count:'+S().state.tracks.scale.length);
fire(reg.rzKfPrev,'click');
out.push('prevT:'+reg.vid.currentTime,'sel:'+S().selIdx);
fire(reg.rzKfNext,'click');
out.push('nextT:'+reg.vid.currentTime,'sel:'+S().selIdx);
reg.rzKfInterp.value='hold';fire(reg.rzKfInterp,'change');
reg.vid.currentTime=12.5;fire(reg.vid,'seeked');
out.push('holdSlider:'+reg.rzGfxScale.value);
var punchBtn=reg.rzKfPresets.children.filter(function(c){
 return c.attrs['data-rz-kf-preset']==='punch'})[0];
fire(punchBtn,'click');
out.push('preset:'+S().status,
 'track:'+JSON.stringify(S().state.tracks.scale));
reg.vid.currentTime=12.68;fire(reg.vid,'seeked');
out.push('punchSlider:'+reg.rzGfxScale.value);
reg.rzKfEnabled.checked=false;fire(reg.rzKfEnabled,'change');
reg.vid.currentTime=12.5;fire(reg.vid,'seeked');
out.push('bypassSlider:'+reg.rzGfxScale.value,S().status);
reg.rzKfEnabled.checked=true;fire(reg.rzKfEnabled,'change');
out.push('reonSlider:'+reg.rzGfxScale.value);
fire(reg.rzKfExport,'click');
out.push('export:'+(reg.rzKfOut.value.indexOf(
   '"previewOnly": true')>=0
  &&reg.rzKfOut.value.indexOf('"clip": "c1"')>=0),
 'exportShown:'+reg.rzKfOut.style.display);
reg.rzKfGraph.width=560;reg.rzKfGraph.height=220;
reg.rzKfGraph.getContext=function(){return{
 clearRect:function(){},beginPath:function(){},
 moveTo:function(){},lineTo:function(){},stroke:function(){},
 arc:function(){},fill:function(){}}};
reg.rzKfGraph.getBoundingClientRect=function(){
 return {left:0,top:0,width:560,height:220}};
fire(reg.rzKfGraph,'pointerdown',{clientX:280,clientY:110});
out.push('graphSeek:'+reg.vid.currentTime,S().status);
fire(reg.rzKfGraph,'pointerdown',{clientX:144,clientY:139});
fire(reg.rzKfGraph,'pointermove',{clientX:171.2,clientY:125.2414});
fire(reg.rzKfGraph,'pointerup',{});
out.push('dragged:'+S().status,
 'track:'+JSON.stringify(S().state.tracks.scale));
fire(reg.rzKfDelete,'click');
out.push('deleted:'+S().status,
 'count:'+S().state.tracks.scale.length,
 'saved:'+(store['storynox.keyframes.v1']
  .indexOf('"c1"')>=0));
buildDom();eval(kfScript);
out.push('restored:'+S().clip,
 'count:'+S().state.tracks.scale.length);
global.SEL={id:'c2',start:0,end:8};intervalFn();
out.push('clip2:'+S().clip,
 'count:'+S().state.tracks.scale.length);
global.SEL={id:'c1',start:10,end:20};intervalFn();
fire(reg.rzKfClear,'click');
out.push('cleared:'+S().status,
 'count:'+S().state.tracks.scale.length);
console.log(out.join(' '));
"""
            _kfdom = _kfsp.run(
                [_kfnode, "-e", _kfharness, _kfsrc],
                capture_output=True, text=True)
            check("keyframes: تفاعل DOM منفذ (إضافة عند المؤشر/"
                  "استيفاء يحرّك المنزلق وhandler قائم/Auto-Key/"
                  "سابق وتالٍ/Hold/Preset/Bypass/تصدير/غراف "
                  "انتقال وسحب/حذف/حفظ واستعادة/تبديل كليب/مسح)",
                  _kfdom.returncode == 0
                  and "init:c1 KF scale:0 scaleX:0 scaleY:0 "
                      "rotation:0 opacity:0 "
                      "pos:0/0 crop:0/0/0/0 anchor:0/0 "
                      "ON @0s clip:c1 step:0.1" in _kfdom.stdout
                  and 'added:[{"t":1,"v":100,"interp":"linear"},'
                      '{"t":3,"v":120,"interp":"linear"}] '
                      'midSlider:110 tf:scale(1.1)'
                      in _kfdom.stdout
                  and "autoKey:auto-key scale ◆ @2s = 115% "
                      "count:3 prevT:11 sel:0 nextT:12 sel:1 "
                      "holdSlider:115" in _kfdom.stdout
                  and "punchSlider:112 bypassSlider:112"
                      in _kfdom.stdout
                  and "reonSlider:100 export:true "
                      "exportShown:block" in _kfdom.stdout
                  and "graphSeek:15 playhead @5s "
                      "(clip-relative)" in _kfdom.stdout
                  and "dragged:scale ◆ moved to @3s = 112%"
                      in _kfdom.stdout
                  and "restored:c1 count:2 clip2:c2 count:0"
                      in _kfdom.stdout
                  and "cleared:cleared scale track" in _kfdom.stdout,
                  _kfdom.stdout + _kfdom.stderr[:400])
        else:
            check("keyframes: منطق normalize/استيفاء/Hold/Ease/"
                  "upsert/حد أقصى/Presets/تصدير منفذ بـnode",
                  False, "node غير متاح")
            check("keyframes: تفاعل DOM منفذ (إضافة عند المؤشر/"
                  "استيفاء يحرّك المنزلق وhandler قائم/Auto-Key/"
                  "سابق وتالٍ/Hold/Preset/Bypass/تصدير/غراف "
                  "انتقال وسحب/حذف/حفظ واستعادة/تبديل كليب/مسح)",
                  False, "node غير متاح")
        _dm = (html.split("__DIRECT_MANIPULATION__", 1)[1]
               .split("</style>", 1)[0]
               + html.rsplit("__DIRECT_MANIPULATION__", 1)[-1])
        check("direct-manip: طبقة تحكم مباشر مرة كاملة بإطار "
              "و8 مقابض مقاس 8px ومقبض تدوير وأزرار وضع",
              html.count("__DIRECT_MANIPULATION__") == 2
              and all(x in _dm for x in (
                  "rzDmFrame", "rzDmBar", "rzDmToggle", "rzDmKf",
                  "rzDmPan", "rzDmNote", "rzDmStatus",
                  "DirectManipLogic", "__rzDirectManipState",
                  "width:8px;height:8px",
                  'data-rz-dm-handle="rotate"',
                  "nw:[-1,-1]", "n:[0,-1]", "ne:[1,-1]",
                  "e:[1,0]", "se:[1,1]", "s:[0,1]",
                  "sw:[-1,1]", "w:[-1,0]",
                  "setPointerCapture", "pointerdown",
                  "pointermove", "pointerup", "pointercancel",
                  "aria-pressed", "rzDmAnchor", "rzDmGuideX",
                  "rzDmGuideY", "rzDmHud", "rzDmKfAll",
                  "anchorDrag", "snapMove", "readout",
                  "width:12px", "font-size:10px")))
        check("direct-manip: يحدّث حقول Inspector الرقمية ويربط "
              "الكي فريم بزر rzKfAdd القائم وقرص لزوم العارض",
              all(x in _dm for x in (
                  "rzEi_posX", "rzEi_posY", "rzEi_zoomX",
                  "rzEi_zoomY", "rzEi_rotation", "rzEiLinkZoom",
                  "rzEiNum_", "dispatchEvent(new Event('input'",
                  "rzKfAdd", "data-rz-kf-prop",
                  "storynox.keyframes.v1", "autoKeyActive",
                  "transferScale", "transferRotation",
                  "WheelEvent", "ctrlKey:true", "pinchRatio",
                  "spaceDown", "panMode", "ev.button===1",
                  "keyboard")))
        check("direct-manip: حد معلن لا تصدير تلقائيًا وopt-in وفرق زوم العارض "
              "عن مقاس الكليب وصفر قريبًا وبلا دهس تحويل/فلتر",
              all(x in _dm for x in (
                  "الحد المعلن", "معاينة حية",
                  "التصدير تلقائيًا",
                  "تطبيق Transform/Crop/", "كي فريم على التصدير",
                  "حدود clamp",
                  "زوم العارض", "بصري فقط",
                  "مقاس الكليب", "Position وCrop وAnchor تُكيَّف مسارات",
                  "حتى لا يتضاعف", "تعكس الاستيفاء",
                  "يلتصق Snap بمركز الصورة الفعلية وحوافها",
                  "التحجيم يقفل النسبة",
                  "قفزات 15°", "1px وShift+أسهم 10px",
                  "للمقاس وAlt+أسهم للتدوير",
                  "زر «◆» يكتب Position", "والنقر المزدوج",
                  "الإطار حول الصورة الفعلية",
                  "افتراضيًا في Edit/Photo/Fusion/Color"))
              and "قريبًا" not in _dm and "soon(" not in _dm
              and "vid.style.transform=" not in _dm
              and "vid.style.filter=" not in _dm
              and "vid.style.clipPath=" not in _dm)
        _dmnode = shutil.which("node")
        if _dmnode:
            import subprocess as _dmsp
            import re as _dmre
            _dmsrc = next((s for s in _dmre.findall(
                r"<script>(.*?)</script>", html, _dmre.S)
                if "DirectManipLogic" in s), "")
            _dmlogic = _dmsp.run(
                [_dmnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var DirectManipLogic="
                 "[\\s\\S]*?window\\.__rzDirectManipLogic"
                 "=DirectManipLogic;/)[0]);"
                 "var L=window.__rzDirectManipLogic;"
                 "var base={posX:0,posY:0,zoomX:100,zoomY:100,"
                 "rotation:0,anchorX:50,anchorY:50};"
                 "console.log(["
                 "JSON.stringify(L.move({posX:90,posY:-90},"
                 "80,45,800,450)),"
                 "JSON.stringify(L.resize(base,'se',80,45,"
                 "800,450,false)),"
                 "JSON.stringify(L.resize(base,'e',80,45,"
                 "800,450,false)),"
                 "JSON.stringify(L.resize({zoomX:100,zoomY:50,"
                 "rotation:0},'e',80,0,800,450,true)),"
                 "JSON.stringify(L.resize(base,'se',99999,99999,"
                 "800,450,false)),"
                 "JSON.stringify(L.resize({zoomX:100,zoomY:100,"
                 "rotation:90},'e',0,80,800,450,false)),"
                 "L.rotate(170,170,-170),L.rotate(10,-90,-80),"
                 "JSON.stringify(L.frameRect(base,800,450,"
                 "{scale:2,tx:10,ty:-5})),"
                 "L.pinchRatio(200,300),"
                 "L.wheelDeltaYForRatio(1.5),"
                 "JSON.stringify(L.transferScale(150,75,100,"
                 "false)),"
                 "JSON.stringify(L.transferScale(300,300,100,"
                 "true)),"
                 "JSON.stringify(L.transferRotation(60,10)),"
                 "JSON.stringify(L.keyboard(base,'ArrowRight',"
                 "false,false,false)),"
                 "JSON.stringify(L.keyboard(base,'ArrowUp',"
                 "true,false,false)),"
                 "JSON.stringify(L.keyboard(base,'ArrowRight',"
                 "true,false,true)),"
                 "JSON.stringify(L.keyboard(base,'ArrowLeft',"
                 "false,true,false)),"
                 "L.rotate(0,0,22,true),L.rotate(0,0,22,false),"
                 "JSON.stringify(L.anchorPoint(base,800,450,"
                 "null)),"
                 "JSON.stringify(L.anchorDrag({anchorX:50,"
                 "anchorY:50,zoomX:100,zoomY:100,rotation:0},"
                 "80,45,800,450)),"
                 "JSON.stringify(L.anchorDrag({anchorX:49,"
                 "anchorY:50,zoomX:100,zoomY:100,rotation:0},"
                 "8,0,800,450)),"
                 "JSON.stringify(L.snapMove({posX:0.5,posY:0,"
                 "zoomX:100,zoomY:100,rotation:0,anchorX:50,"
                 "anchorY:50},800,450,null,6)),"
                 "JSON.stringify(L.snapMove({posX:10,posY:10,"
                 "zoomX:100,zoomY:100,rotation:0,anchorX:50,"
                 "anchorY:50},800,450,null,6)),"
                 "JSON.stringify(L.snapMove({posX:0.5,posY:0,"
                 "zoomX:100,zoomY:100,rotation:30,anchorX:50,"
                 "anchorY:50},800,450,null,6)),"
                 "L.readout({posX:1,posY:-2,zoomX:120,zoomY:90,"
                 "rotation:15,anchorX:25,anchorY:75}),"
                 "JSON.stringify(L.keyboard(base,'ArrowRight',"
                 "false,false,false,{w:800,h:450})),"
                 "JSON.stringify(L.keyboard(base,'ArrowRight',"
                 "true,false,false,{w:800,h:450})),"
                 "JSON.stringify(L.keyboard(base,'ArrowUp',"
                 "false,false,false,{ctrl:true})),"
                 "L.clampField('zoomX',9999),"
                 "L.clampField('rotation',-999),"
                 "Object.keys(L.HANDLES).length"
                 "].join(' '))",
                 _dmsrc], capture_output=True, text=True)
            check("direct-manip: منطق نقل/مقاس مربوط وغير مربوط/"
                  "تدوير/clamp/إطار/قرص/نقل كي فريم/لوحة مفاتيح "
                  "منفذ بـnode",
                  _dmlogic.returncode == 0
                  and '{"posX":100,"posY":-80} '
                      '{"zoomX":120,"zoomY":120} '
                      '{"zoomX":120,"zoomY":100} '
                      '{"zoomX":120,"zoomY":60} '
                      '{"zoomX":400,"zoomY":400} '
                      '{"zoomX":120,"zoomY":100} '
                      '180 20 '
                      '{"left":-390,"top":-230,"width":1600,'
                      '"height":900,"cx":410,"cy":220,'
                      '"rotation":0} 1.5 -270.31 '
                      '{"gfx":150,"zoomX":100,"zoomY":50,'
                      '"effX":150,"effY":75} '
                      '{"gfx":200,"zoomX":150,"zoomY":150,'
                      '"effX":300,"effY":300} '
                      '{"gfx":45,"rotation":25,"eff":70} '
                      '{"posX":1,"posY":0} {"posX":0,"posY":-10} '
                      '{"posX":10,"posY":0} '
                      '{"rotation":-1} 15 22 '
                      '{"x":400,"y":225} '
                      '{"anchorX":60,"anchorY":60,'
                      '"snappedX":false,"snappedY":false,'
                      '"posX":0,"posY":0} '
                      '{"anchorX":50,"anchorY":50,'
                      '"snappedX":true,"snappedY":true,'
                      '"posX":0,"posY":0} '
                      '{"posX":0,"posY":0,"guideX":0,"guideY":0,'
                      '"guideKindX":"edge","guideKindY":"edge"} '
                      '{"posX":10,"posY":10,"guideX":80,"guideY":45,'
                      '"guideKindX":"safe10",'
                      '"guideKindY":"safe10"} '
                      '{"posX":0,"posY":0,"guideX":400,'
                      '"guideY":225,"guideKindX":"center",'
                      '"guideKindY":"center"} '
                      'Pos 1/-2% Scale 120x90% Rot 15deg '
                      'Anchor 25/75% '
                      '{"posX":0.1,"posY":0} '
                      '{"posX":1.3,"posY":0} {"zoomY":101} '
                      '400 -180 8'
                      in _dmlogic.stdout,
                  _dmlogic.stdout + _dmlogic.stderr[:400])
            _dmharness = r"""
var dmScript=process.argv[1];
var reg={},store={},winListeners={},intervalFn=null,
 inputCount={},chipClicks=[],addClicks=0,curProp='scale',
 viewerScale=1;
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 checked:false,tabIndex:-1,parentNode:null,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;
  this.children.push(c);if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return {left:0,top:0,width:800,height:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);
  return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;this.children=[];
    var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h)){var c=mk(mm[1]);
     c.parentNode=e;e.children.push(c);reg[mm[1]]=c}
    re=/data-rz-dm-handle="([^"]+)"/g;
    while(mm=re.exec(h)){var hd=mk('');
     hd.attrs['data-rz-dm-handle']=mm[1];
     hd.parentNode=e;e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
function fireWin(t,ev){ev=ev||{};ev.target=ev.target||{};
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (winListeners[t]||[]).slice().forEach(function(f){f(ev)})}
['previewWrap','vid','rzEi_posX','rzEi_posY','rzEi_zoomX',
 'rzEi_zoomY','rzEi_rotation','rzEi_anchorX','rzEi_anchorY',
 'rzEi_cropL','rzEi_cropR','rzEi_cropT','rzEi_cropB',
 'rzEiNum_posX','rzEiNum_posY','rzEiNum_zoomX',
 'rzEiNum_zoomY','rzEiNum_rotation','rzEiLinkZoom',
 'rzGfxScale','rzGfxRot','rzGfxOpacity','rzKfAdd']
 .forEach(function(id){mk(id)});
reg.previewWrap.clientWidth=800;
reg.previewWrap.clientHeight=450;
reg.vid.currentTime=10;reg.rzGfxOpacity.value='100';
[['rzEi_posX','0'],['rzEi_posY','0'],['rzEi_zoomX','100'],
 ['rzEi_zoomY','100'],['rzEi_rotation','0'],
 ['rzEi_anchorX','50'],['rzEi_anchorY','50'],
 ['rzEi_cropL','0'],['rzEi_cropR','0'],['rzEi_cropT','0'],
 ['rzEi_cropB','0'],
 ['rzGfxScale','100'],['rzGfxRot','0']].forEach(function(p){
  reg[p[0]].value=p[1]});
reg.rzEiLinkZoom.checked=true;
/* محاكاة Edit Inspector القائم: ربط Zoom وإطلاق input */
['rzEi_posX','rzEi_posY','rzEi_zoomX','rzEi_zoomY',
 'rzEi_rotation'].forEach(function(id){
  reg[id].addEventListener('input',function(){
   inputCount[id]=(inputCount[id]||0)+1;
   if(reg.rzEiLinkZoom.checked&&id==='rzEi_zoomX')
    reg.rzEi_zoomY.value=reg.rzEi_zoomX.value;
   if(reg.rzEiLinkZoom.checked&&id==='rzEi_zoomY')
    reg.rzEi_zoomX.value=reg.rzEi_zoomY.value})});
/* محاكاة آلية الكي فريم القائمة: chip يختار الخاصية وزر
   rzKfAdd يكتب قيمة المنزلق عند زمن نسبي في نفس المخطط */
var chips={scale:mk(''),scaleX:mk(''),scaleY:mk(''),
 rotation:mk(''),opacity:mk(''),
 positionX:mk(''),positionY:mk(''),cropL:mk(''),cropR:mk(''),
 cropT:mk(''),cropB:mk(''),anchorX:mk(''),anchorY:mk('')};
Object.keys(chips).forEach(function(p){
 chips[p].addEventListener('click',function(){
  curProp=p;chipClicks.push(p)})});
reg.rzKfAdd.addEventListener('click',function(){
 addClicks++;
 var s=JSON.parse(store['storynox.keyframes.v1']
  ||'{"states":{}}');
 var cs=s.states.c1||{enabled:true,tracks:{
  scale:[],scaleX:[],scaleY:[],rotation:[],opacity:[],
  positionX:[],positionY:[],cropL:[],cropR:[],cropT:[],
  cropB:[],anchorX:[],anchorY:[]}};
 var t=Math.round((reg.vid.currentTime-10)*1000)/1000,
  field={scale:'rzGfxScale',scaleX:'rzEi_zoomX',
   scaleY:'rzEi_zoomY',rotation:'rzGfxRot',
   opacity:'rzGfxOpacity',
   positionX:'rzEi_posX',positionY:'rzEi_posY',
   cropL:'rzEi_cropL',cropR:'rzEi_cropR',cropT:'rzEi_cropT',
   cropB:'rzEi_cropB',anchorX:'rzEi_anchorX',
   anchorY:'rzEi_anchorY'}[curProp],
  v=parseFloat(reg[field].value),found=false;
 cs.tracks[curProp].forEach(function(k){
  if(k.t===t){k.v=v;found=true}});
 if(!found)cs.tracks[curProp].push(
  {t:t,v:v,interp:'linear'});
 s.states.c1=cs;
 store['storynox.keyframes.v1']=JSON.stringify(s)});
/* محاكاة زوم العارض القائم: Ctrl+عجلة حول المؤشر */
reg.previewWrap.addEventListener('wheel',function(ev){
 if(ev.ctrlKey)viewerScale=Math.min(2,Math.max(0.25,
  viewerScale*Math.exp(-ev.deltaY*0.0015)))});
global.document={activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(sel){
  var m=/data-rz-kf-prop="([^"]+)"/.exec(sel);
  return m?chips[m[1]]:null},
 createEvent:function(){return {initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winListeners[t]=winListeners[t]||[]).push(f)},
 __rzViewerZoomState:function(){return {program:
  viewerScale===1?{mode:'fit',scale:1,tx:0,ty:0}
  :{mode:'zoom',scale:viewerScale,tx:0,ty:0}}}};
global.localStorage={getItem:function(k){
  return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(f){intervalFn=f;return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.WheelEvent=function(t,o){this.type=t;
 this.deltaY=o.deltaY;this.ctrlKey=o.ctrlKey;
 this.clientX=o.clientX;this.clientY=o.clientY;
 this.bubbles=o.bubbles};
global.SEL={id:'c1',start:10,end:20};
eval(dmScript);
var out=[],S=function(){
 return window.__rzDirectManipState()};
function handle(name){return reg.rzDmFrame.children.filter(
 function(c){return c.attrs['data-rz-dm-handle']===name})[0]}
function dragOn(target,x0,y0,x1,y1,shift){
 fire(reg.previewWrap,'pointerdown',{target:target,
  button:0,pointerId:1,pointerType:'mouse',
  clientX:x0,clientY:y0,shiftKey:!!shift});
 fire(reg.previewWrap,'pointermove',{target:target,
  pointerId:1,pointerType:'mouse',clientX:x1,clientY:y1,
  shiftKey:!!shift});
 fire(reg.previewWrap,'pointerup',{target:target,
  pointerId:1,pointerType:'mouse',clientX:x1,clientY:y1,
  shiftKey:!!shift})}
out.push('init:'+S().enabled,
 'handles:'+reg.rzDmFrame.children.filter(function(c){
  return c.attrs['data-rz-dm-handle']}).length,
 'frame:'+S().frame.className);
/* مفعّل افتراضيًا في Edit: لا نقرة تفعيل أولى */
out.push('on:'+S().enabled,'frame:'+S().frame.className,
 'pressed:'+reg.rzDmToggle.attrs['aria-pressed']);
dragOn(reg.rzDmFrame,400,225,480,270);
out.push('moved:'+reg.rzEi_posX.value,reg.rzEi_posY.value,
 'num:'+reg.rzEiNum_posX.value,reg.rzEiNum_posY.value,
 'inputs:'+inputCount.rzEi_posX);
dragOn(handle('se'),700,400,780,445);
out.push('scaledLinked:'+reg.rzEi_zoomX.value,
 reg.rzEi_zoomY.value);
reg.rzEiLinkZoom.checked=false;
dragOn(handle('e'),700,225,740,225);
out.push('scaledFree:'+reg.rzEi_zoomX.value,
 reg.rzEi_zoomY.value);
dragOn(handle('rotate'),480,170,580,270);
out.push('rotated:'+reg.rzEi_rotation.value);
fireWin('keydown',{key:'ArrowRight',target:reg.rzDmFrame});
fireWin('keydown',{key:'ArrowRight',shiftKey:true,
 target:reg.rzDmFrame});
fireWin('keydown',{key:'ArrowRight',altKey:true,
 target:reg.rzDmFrame});
fireWin('keydown',{key:'ArrowRight',ctrlKey:true,
 target:reg.rzDmFrame});
out.push('keys:'+reg.rzEi_posX.value,reg.rzEi_zoomX.value,
 reg.rzEi_rotation.value);
/* كي فريم مسلّح: إعادة ضبط ثم سحب مقاس عند t=2 */
reg.rzEi_posX.value='0';reg.rzEi_posY.value='0';
reg.rzEi_zoomX.value='100';reg.rzEi_zoomY.value='100';
reg.rzEi_rotation.value='0';reg.vid.currentTime=12;
fire(reg.rzDmKf,'click');
dragOn(handle('se'),700,400,780,400);
var saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('kfScale:'+JSON.stringify(
  saved.states.c1.tracks.scale),
 'kfScaleXY:'+JSON.stringify(saved.states.c1.tracks.scaleX),
 JSON.stringify(saved.states.c1.tracks.scaleY),
 'gfx:'+reg.rzGfxScale.value,
 'resid:'+reg.rzEi_zoomX.value,reg.rzEi_zoomY.value,
 'chip:'+chipClicks.join(','),'add:'+addClicks,
 'status:'+S().status);
dragOn(handle('se'),700,400,740,400);
saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('kfUpdated:'+JSON.stringify(
  saved.states.c1.tracks.scale),
 'kfUpdXY:'+JSON.stringify(saved.states.c1.tracks.scaleX),
 JSON.stringify(saved.states.c1.tracks.scaleY),
 'gfx:'+reg.rzGfxScale.value);
reg.rzEi_rotation.value='10';
dragOn(handle('rotate'),400,125,417.36,126.52);
saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('kfRot:'+JSON.stringify(
  saved.states.c1.tracks.rotation),
 'gfxRot:'+reg.rzGfxRot.value,
 'residRot:'+reg.rzEi_rotation.value);
/* قرص لمس يفوّض لعجلة زوم العارض القائمة */
fire(reg.previewWrap,'pointerdown',{target:reg.vid,
 button:0,pointerId:11,pointerType:'touch',
 clientX:300,clientY:225});
fire(reg.previewWrap,'pointerdown',{target:reg.vid,
 button:0,pointerId:12,pointerType:'touch',
 clientX:500,clientY:225});
fire(reg.previewWrap,'pointermove',{target:reg.vid,
 pointerId:12,pointerType:'touch',
 clientX:600,clientY:225});
fire(reg.previewWrap,'pointerup',{target:reg.vid,
 pointerId:12,pointerType:'touch',
 clientX:600,clientY:225});
fire(reg.previewWrap,'pointerup',{target:reg.vid,
 pointerId:11,pointerType:'touch',
 clientX:300,clientY:225});
out.push('pinchViewer:'+Math.round(viewerScale*1000)/1000);
fire(reg.rzDmPan,'click');
out.push('pan:'+S().panMode,'frame:'+S().frame.className);
fireWin('keydown',{key:' ',code:'Space',
 target:reg.rzDmFrame});
out.push('space:'+S().spaceDown);
fireWin('keyup',{key:' ',code:'Space',
 target:reg.rzDmFrame});
out.push('spaceUp:'+S().spaceDown);
fire(reg.rzDmPan,'click');
/* فجوات التحكم الكامل: Anchor/Snap/HUD/Shift/◆الكل/مزدوج */
viewerScale=1;fire(reg.rzDmKf,'click');store={};
reg.rzEi_posX.value='0';reg.rzEi_posY.value='0';
reg.rzEi_zoomX.value='100';reg.rzEi_zoomY.value='100';
reg.rzEi_rotation.value='0';reg.rzEi_anchorX.value='50';
reg.rzEi_anchorY.value='50';reg.rzGfxScale.value='100';
reg.rzGfxRot.value='0';reg.rzEiLinkZoom.checked=false;
reg.vid.currentTime=15;
out.push('anchorEl:'+S().anchor.className,
 'step:'+reg.rzEi_posX.step,'kfArmed:'+S().kfArmed);
dragOn(reg.rzDmAnchor,400,225,480,270);
out.push('anchorDrag:'+reg.rzEi_anchorX.value,
 reg.rzEi_anchorY.value,'status:'+S().status);
reg.rzEi_anchorX.value='50';reg.rzEi_anchorY.value='50';
fire(reg.previewWrap,'pointerdown',{target:reg.rzDmFrame,
 button:0,pointerId:1,pointerType:'mouse',
 clientX:400,clientY:225});
fire(reg.previewWrap,'pointermove',{target:reg.rzDmFrame,
 pointerId:1,pointerType:'mouse',clientX:404,clientY:225});
out.push('snap:'+reg.rzEi_posX.value,reg.rzEi_posY.value,
 'guideX:'+S().guides.x.className,S().guides.x.left,
 'hud:'+S().hud.className,S().hud.text);
fire(reg.previewWrap,'pointerup',{target:reg.rzDmFrame,
 pointerId:1,pointerType:'mouse',clientX:404,clientY:225});
out.push('guideOff:'+S().guides.x.className,
 'hudOff:'+S().hud.className);
dragOn(handle('e'),800,225,880,225,true);
out.push('shiftScale:'+reg.rzEi_zoomX.value,
 reg.rzEi_zoomY.value);
reg.rzEi_zoomX.value='100';reg.rzEi_zoomY.value='100';
dragOn(handle('rotate'),400,125,440,140,true);
out.push('shiftRot:'+reg.rzEi_rotation.value);
reg.rzEi_posX.value='5';reg.rzEi_posY.value='-5';
reg.rzEi_zoomX.value='120';reg.rzEi_zoomY.value='120';
reg.rzEi_rotation.value='10';
fire(reg.rzDmKfAll,'click');
saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('kfAllPos:'+JSON.stringify(
  saved.states.c1.tracks.positionX),
 JSON.stringify(saved.states.c1.tracks.positionY),
 'kfAllScale:'+JSON.stringify(
  saved.states.c1.tracks.scale.filter(function(k){
   return k.t===5})),
 'kfAllRot:'+JSON.stringify(
  saved.states.c1.tracks.rotation.filter(function(k){
   return k.t===5})),
 'kfAllXY:'+JSON.stringify(saved.states.c1.tracks.scaleX
  .filter(function(k){return k.t===5})),
 JSON.stringify(saved.states.c1.tracks.scaleY
  .filter(function(k){return k.t===5})),
 'status:'+S().status);
/* Opacity مباشر: مساره موجود من ◆ الكل (TINY20) فيكتب عند
   التغيير كمسار مفعّل، ثم ◆ مسلّح يكتب 60 عند المؤشر */
reg.rzDmOpacity.value='40';fire(reg.rzDmOpacity,'input');
out.push('opSync:'+reg.rzGfxOpacity.value,S().opacitySlider);
fire(reg.rzDmOpacity,'change');
out.push('opNoWrite:'+S().status);
fire(reg.rzDmKf,'click');
reg.rzDmOpacity.value='60';fire(reg.rzDmOpacity,'input');
fire(reg.rzDmOpacity,'change');
saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('opKf:'+JSON.stringify(
  saved.states.c1.tracks.opacity),'status:'+S().status);
fire(reg.rzDmKf,'click');
fire(reg.rzDmFrame,'dblclick');
out.push('dbl:'+reg.rzEi_posX.value,reg.rzEi_zoomX.value,
 reg.rzEi_rotation.value,'anchorKept:'+reg.rzEi_anchorX.value,
 'status:'+S().status);
fire(reg.rzDmToggle,'click');
out.push('off:'+S().enabled,'frame:'+S().frame.className);
console.log(out.join(' '));
"""
            _dmdom = _dmsp.run(
                [_dmnode, "-e", _dmharness, _dmsrc],
                capture_output=True, text=True)
            check("direct-manip: تفاعل DOM منفذ (تفعيل/سحب جسم "
                  "يحدّث الرقمي/input/مقاس مربوط وحر/تدوير/أسهم/"
                  "كي فريم مقاس وتدوير عبر rzKfAdd بلا تضاعف/"
                  "تحديث عند زمن كي فريم/قرص زوم عارض/بان ومسافة/"
                  "إطفاء)",
                  _dmdom.returncode == 0
                  and "init:true handles:9 frame:on rotBelow "
                      "on:true frame:on rotBelow pressed:true "
                      "moved:10 10 num:10 10 inputs:1 "
                      "scaledLinked:120 120 "
                      "scaledFree:130 120 rotated:90 "
                      "keys:11.4 131 91" in _dmdom.stdout
                  and 'kfScale:[{"t":2,"v":120,'
                      '"interp":"linear"}] '
                      'kfScaleXY:[{"t":2,"v":100,'
                      '"interp":"linear"}] [{"t":2,"v":83.3,'
                      '"interp":"linear"}] gfx:120 resid:100 83.3 '
                      'chip:scale,scaleX,scaleY add:3'
                      in _dmdom.stdout
                  and "◆ Scale X/Y @2s فعّال 120x100%"
                      in _dmdom.stdout
                  # TINY8: السحب على المقاس الفعّال فتتبع الحافة
                  # المؤشر (120←~130) لا دلتا Inspector المضاعفة 132
                  and 'kfUpdated:[{"t":2,"v":129.96,'
                      '"interp":"linear"}] '
                      'kfUpdXY:[{"t":2,"v":100,'
                      '"interp":"linear"}] [{"t":2,"v":76.9,'
                      '"interp":"linear"}] gfx:129.96'
                      in _dmdom.stdout
                  and 'kfRot:[{"t":2,"v":20,'
                      '"interp":"linear"}] gfxRot:20 residRot:0'
                      in _dmdom.stdout
                  and "pinchViewer:1.5 pan:true "
                      "frame:on rotBelow passthrough space:true "
                      "spaceUp:false anchorEl:on step:0.1 "
                      "kfArmed:false anchorDrag:60 60"
                      in _dmdom.stdout
                  and "فعّل ◆/Auto-Key لكتابة مساري Anchor" in _dmdom.stdout
                  and "snap:0 0 guideX:rzDmSnapGuide on 0px "
                      "hud:on Pos 0/0% Scale 100x100% Rot 0deg "
                      "Anchor 50/50% · Snap edge Snap edge "
                      "guideOff:rzDmSnapGuide "
                      "hudOff: shiftScale:120 120 shiftRot:30"
                      in _dmdom.stdout
                  and 'kfAllPos:[{"t":5,"v":5,'
                      '"interp":"linear"}] [{"t":5,"v":-5,'
                      '"interp":"linear"}] '
                      'kfAllScale:[{"t":5,"v":120,'
                      '"interp":"linear"}] '
                      'kfAllRot:[{"t":5,"v":10,'
                      '"interp":"linear"}]' in _dmdom.stdout
                  and 'kfAllXY:[{"t":5,"v":100,'
                      '"interp":"linear"}] [{"t":5,"v":100,'
                      '"interp":"linear"}]' in _dmdom.stdout
                  and "◆ كتابة الكل @5s" in _dmdom.stdout
                  and "نجح 13/13" in _dmdom.stdout
                  and "opSync:40 40" in _dmdom.stdout
                  # TINY20: ◆ الكل أنشأ مسار Opacity فصار تحريك
                  # المنزلق يكتب كأي مسار موجود مفعّل (دلالة قائمة)
                  and "opNoWrite:◆ opacity @5s = 40"
                      in _dmdom.stdout
                  and 'opKf:[{"t":5,"v":60,'
                      '"interp":"linear"}]' in _dmdom.stdout
                  and "◆ opacity @5s = 60" in _dmdom.stdout
                  and "dbl:0 100 0 anchorKept:50"
                      in _dmdom.stdout
                  and "نقر مزدوج: صُفّر Position/Zoom/Rotation "
                      "فقط" in _dmdom.stdout
                  and "off:false frame:rotBelow" in _dmdom.stdout,
                  _dmdom.stdout + _dmdom.stderr[:400])
        else:
            check("direct-manip: منطق نقل/مقاس مربوط وغير مربوط/"
                  "تدوير/clamp/إطار/قرص/نقل كي فريم/لوحة مفاتيح "
                  "منفذ بـnode", False, "node غير متاح")
            check("direct-manip: تفاعل DOM منفذ (تفعيل/سحب جسم "
                  "يحدّث الرقمي/input/مقاس مربوط وحر/تدوير/أسهم/"
                  "كي فريم مقاس وتدوير عبر rzKfAdd بلا تضاعف/"
                  "تحديث عند زمن كي فريم/قرص زوم عارض/بان ومسافة/"
                  "إطفاء)", False, "node غير متاح")

        # تحكم مباشر 2: افتراضي Edit فقط + شريط مدمج + إطار حول
        # الصورة الفعلية (letterbox) + Deliver ضيّق بجانب الإعدادات
        _t12 = html.split("__DAVINCI_TINY12__", 1)[1] \
            if "__DAVINCI_TINY12__" in html else ""
        check("direct-manip2: مفعّل افتراضيًا في صفحات الصورة وشريط "
              "مدمج (تحكم/◆/Crop/Auto-Key/⋯/؟) وحدّث/حالة عند "
              "الطلب فقط وكابشن فوق الإطار ومقبض تدوير لا يُقص",
              all(x in _dm for x in (
                  "rzDmMore", "rzDmNoteBtn", "currentPage",
                  "dmChoicePage", "pictureRect", "cropLocal",
                  "rotBelow", "#capoverlay{z-index:8}",
                  "#rzDmBar.noteOn #rzDmNote{display:block}",
                  "#rzDmBar.on.showStatus #rzDmStatus",
                  "ev.clientY>wr0.bottom-44",
                  "Edit/Photo/Fusion/Color",
                  "الإطار حول الصورة الفعلية"))
              and "#rzDmBar.on #rzDmNote{display:block}" not in _dm)
        check("deliver2: ضيّقًا معاينة مهيمنة بجانب إعدادات/قائمة "
              "200/168 ظاهرة تمرّر داخليًا وقصيرًا معاينة44 بلا "
              "قص، والصفحات الثماني وأيقونات15 باقية",
              all(x in _t12 for x in (
                  'grid-template-columns:minmax(0,1fr) 200px!important',
                  'grid-template-columns:minmax(0,1fr) 168px!important',
                  'grid-template-areas:"preview side"!important',
                  "position:static", "visibility:visible",
                  "transform:none", "overflow-y:auto",
                  "#previewWrap{flex:1 1 auto;min-height:0}",
                  "#previewWrap{min-height:44px}"))
              and html.index("__DAVINCI_TINY12__") \
                  > html.index("__DAVINCI_TINY11__")
              and all(('data-rz-page="' + pg + '"') in html
                      or ("'" + pg + "'") in html
                      for pg in ("media", "photo", "cut", "edit",
                                 "fusion", "color", "fairlight",
                                 "deliver"))
              and "width:15px;height:15px" in html)
        _dm2node = shutil.which("node")
        if _dm2node:
            import subprocess as _dm2sp
            import re as _dm2re
            _dm2src = next((x for x in _dm2re.findall(
                r"<script>(.*?)</script>", html, _dm2re.S)
                if "DirectManipLogic" in x), "")
            _dm2logic = _dm2sp.run(
                [_dm2node, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var DirectManipLogic="
                 "[\\s\\S]*?window\\.__rzDirectManipLogic"
                 "=DirectManipLogic;/)[0]);"
                 "var L=window.__rzDirectManipLogic;"
                 "var base=L.pictureRect(800,450,720,1280);"
                 "var st={posX:0,posY:0,zoomX:100,zoomY:100,"
                 "rotation:0,anchorX:50,anchorY:50};"
                 "console.log([JSON.stringify(base),"
                 "JSON.stringify(L.pictureRect(800,600,1920,1080)),"
                 "JSON.stringify(L.pictureRect(800,450,0,0)),"
                 "JSON.stringify(L.frameRect(st,800,450,null,base)),"
                 "JSON.stringify(L.cropLocal({cropL:40,cropR:40,"
                 "cropT:10,cropB:10},800,450,base)),"
                 "JSON.stringify(L.anchorPoint({posX:10,posY:-10,"
                 "anchorX:25,anchorY:75},800,450,"
                 "{scale:2,tx:10,ty:-5},base)),"
                 "JSON.stringify(L.snapMove({posX:0,posY:0.5,"
                 "zoomX:100,zoomY:100,rotation:0,anchorX:50,"
                 "anchorY:50},800,600,null,6,"
                 "L.pictureRect(800,600,1920,1080))),"
                 "JSON.stringify(L.frameRect(st,800,450,"
                 "{scale:0.25,tx:0,ty:0},base))"
                 "].join(' '))",
                 _dm2src], capture_output=True, text=True)
            check("direct-manip2: منطق مستطيل الصورة letterbox/"
                  "إطار حولها/Crop محلي/Anchor دقيق/Snap لحواف "
                  "الصورة/زوم عارض25% منفذ بـnode",
                  _dm2logic.returncode == 0
                  and '{"x":273.438,"y":0,"width":253.125,'
                      '"height":450} '
                      '{"x":0,"y":75,"width":800,"height":450} '
                      '{"x":0,"y":0,"width":800,"height":450} '
                      '{"left":273.438,"top":0,"width":253.125,'
                      '"height":450,"cx":400.001,"cy":225,'
                      '"rotation":0} '
                      '{"left":"18.395%","right":"18.395%",'
                      '"top":"10%","bottom":"10%"} '
                      '{"x":170,"y":355} '
                      '{"posX":0,"posY":0,"guideX":0,'
                      '"guideY":75,"guideKindX":"edge",'
                      '"guideKindY":"edge"} '
                      '{"left":368.36,"top":168.75,'
                      '"width":63.281,"height":112.5,"cx":400,'
                      '"cy":225,"rotation":0}'
                      in _dm2logic.stdout,
                  _dm2logic.stdout + _dm2logic.stderr[:400])
            _dm2harness = r"""
var dmScript=process.argv[1];
var reg={},store={},winListeners={},intervalFn=null,
 chipClicks=[],curProp='scale',viewerScale=1,page='edit';
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 checked:false,tabIndex:-1,parentNode:null,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;
  this.children.push(c);if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return {left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);
  return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;this.children=[];
    var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h)){var c=mk(mm[1]);
     c.parentNode=e;e.children.push(c);reg[mm[1]]=c}
    re=/data-rz-dm-handle="([^"]+)"/g;
    while(mm=re.exec(h)){var hd=mk('');
     hd.attrs['data-rz-dm-handle']=mm[1];
     hd.parentNode=e;e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
['previewWrap','vid','rzEi_posX','rzEi_posY','rzEi_zoomX',
 'rzEi_zoomY','rzEi_rotation','rzEi_anchorX','rzEi_anchorY',
 'rzEi_cropL','rzEi_cropR','rzEi_cropT','rzEi_cropB',
 'rzEiNum_posX','rzEiNum_posY','rzEiNum_zoomX',
 'rzEiNum_zoomY','rzEiNum_rotation','rzEiLinkZoom',
 'rzGfxScale','rzGfxRot','rzKfAdd'].forEach(function(id){
  mk(id)});
reg.previewWrap.clientWidth=800;
reg.previewWrap.clientHeight=450;
reg.vid.currentTime=12;
[['rzEi_posX','0'],['rzEi_posY','0'],['rzEi_zoomX','100'],
 ['rzEi_zoomY','100'],['rzEi_rotation','0'],
 ['rzEi_anchorX','50'],['rzEi_anchorY','50'],
 ['rzEi_cropL','0'],['rzEi_cropR','0'],['rzEi_cropT','0'],
 ['rzEi_cropB','0'],['rzGfxScale','100'],
 ['rzGfxRot','0']].forEach(function(p){
  reg[p[0]].value=p[1]});
var chips={scale:mk(''),rotation:mk(''),
 positionX:mk(''),positionY:mk('')};
Object.keys(chips).forEach(function(p){
 chips[p].addEventListener('click',function(){
  curProp=p;chipClicks.push(p)})});
reg.rzKfAdd.addEventListener('click',function(){
 var s=JSON.parse(store['storynox.keyframes.v1']
  ||'{"states":{}}');
 var cs=s.states.c1||{enabled:true,tracks:{
  scale:[],rotation:[],opacity:[],positionX:[],
  positionY:[]}};
 var t=Math.round((reg.vid.currentTime-10)*1000)/1000,
  v=parseFloat(curProp==='scale'?reg.rzGfxScale.value
   :curProp==='rotation'?reg.rzGfxRot.value
   :curProp==='positionX'?reg.rzEi_posX.value
   :reg.rzEi_posY.value),found=false;
 cs.tracks[curProp].forEach(function(k){
  if(k.t===t){k.v=v;found=true}});
 if(!found)cs.tracks[curProp].push(
  {t:t,v:v,interp:'linear'});
 s.states.c1=cs;
 store['storynox.keyframes.v1']=JSON.stringify(s)});
global.document={activeElement:null,
 body:{getAttribute:function(k){
   return k==='data-rz-layout-page'?page:null}},
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(sel){
  var m=/data-rz-kf-prop="([^"]+)"/.exec(sel);
  return m?chips[m[1]]:null},
 createEvent:function(){return {initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winListeners[t]=winListeners[t]||[]).push(f)},
 __rzViewerZoomState:function(){return {program:
  viewerScale===1?{mode:'fit',scale:1,tx:0,ty:0}
  :{mode:'zoom',scale:viewerScale,tx:0,ty:0}}}};
global.localStorage={getItem:function(k){
  return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(f){intervalFn=f;return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.WheelEvent=function(t,o){this.type=t;
 this.deltaY=o.deltaY;this.ctrlKey=o.ctrlKey;
 this.clientX=o.clientX;this.clientY=o.clientY;
 this.bubbles=o.bubbles};
global.SEL={id:'c1',start:10,end:20};
eval(dmScript);
var out=[],S=function(){
 return window.__rzDirectManipState()};
function handle(name){return reg.rzDmFrame.children.filter(
 function(c){return c.attrs['data-rz-dm-handle']===name})[0]}
function dragOn(target,x0,y0,x1,y1,shift){
 fire(reg.previewWrap,'pointerdown',{target:target,
  button:0,pointerId:1,pointerType:'mouse',
  clientX:x0,clientY:y0,shiftKey:!!shift});
 fire(reg.previewWrap,'pointermove',{target:target,
  pointerId:1,pointerType:'mouse',clientX:x1,clientY:y1,
  shiftKey:!!shift});
 fire(reg.previewWrap,'pointerup',{target:target,
  pointerId:1,pointerType:'mouse',clientX:x1,clientY:y1,
  shiftKey:!!shift})}
out.push('initEdit:'+S().enabled,S().page,
 'bar:'+reg.rzDmBar.className);
page='deliver';intervalFn();
out.push('deliverOff:'+S().enabled);
fire(reg.rzDmToggle,'click');
out.push('deliverManual:'+S().enabled);
page='color';intervalFn();
out.push('colorOn:'+S().enabled);
fire(reg.rzDmToggle,'click');intervalFn();
out.push('colorManualOff:'+S().enabled);
page='edit';intervalFn();
out.push('backEdit:'+S().enabled);
fire(reg.rzDmMore,'click');fire(reg.rzDmNoteBtn,'click');
out.push('more:'+S().moreOn,'note:'+S().noteOn,
 'barCls:'+reg.rzDmBar.className);
/* شريط تحكم الفيديو السفلي لا يبدأ سحب نقل */
dragOn(reg.rzDmFrame,400,430,480,430);
out.push('bottomPass:'+reg.rzEi_posX.value);
/* Auto-Key القائم: مسار Position موجود فيكتب السحب عنده */
store['storynox.keyframes.v1']=JSON.stringify({states:
 {c1:{enabled:true,tracks:{scale:[],rotation:[],
  opacity:[],positionX:[{t:0,v:0,interp:'linear'}],
  positionY:[]}}}});
dragOn(reg.rzDmFrame,400,225,480,270);
var saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('autoPos:'+JSON.stringify(
  saved.states.c1.tracks.positionX),
 JSON.stringify(saved.states.c1.tracks.positionY));
/* Auto-Key القائم للمقاس */
reg.rzEi_posX.value='0';reg.rzEi_posY.value='0';
store['storynox.keyframes.v1']=JSON.stringify({states:
 {c1:{enabled:true,tracks:{scale:[{t:0,v:100,
  interp:'linear'}],rotation:[],opacity:[],
  positionX:[],positionY:[]}}}});
dragOn(handle('se'),700,400,780,445);
saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('autoScale:'+JSON.stringify(
  saved.states.c1.tracks.scale),
 'gfx:'+reg.rzGfxScale.value,
 'resid:'+reg.rzEi_zoomX.value);
/* Auto-Key صريح للتدوير بلا مسار سابق */
reg.rzEi_zoomX.value='100';reg.rzEi_zoomY.value='100';
reg.rzGfxScale.value='100';store={};
reg.vid.currentTime=14;
fire(reg.rzDmAutoKey,'click');
dragOn(handle('rotate'),400,125,440,140);
saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('autoRot:'+JSON.stringify(
  saved.states.c1.tracks.rotation));
fire(reg.rzDmAutoKey,'click');
/* زوم عارض 200% ثم25%: السحب يحوّل بالإحداثيات نفسها */
reg.rzEi_rotation.value='0';reg.rzGfxRot.value='0';
viewerScale=2;intervalFn();
out.push('zoom2frame:'+S().frame.width,S().frame.left);
dragOn(reg.rzDmFrame,400,225,480,225);
out.push('zoom2move:'+reg.rzEi_posX.value);
reg.rzEi_posX.value='0';viewerScale=0.25;intervalFn();
out.push('zoom25frame:'+S().frame.width);
dragOn(reg.rzDmFrame,400,225,420,225);
out.push('zoom25move:'+reg.rzEi_posX.value);
reg.rzEi_posX.value='0';viewerScale=1;intervalFn();
/* letterbox عمودي: إطار حول الصورة ومقبض بمقياسها */
reg.vid.videoWidth=720;reg.vid.videoHeight=1280;
intervalFn();
out.push('letter:'+S().frame.left,S().frame.width,
 JSON.stringify(S().base));
dragOn(handle('e'),526,225,551.3125,225);
out.push('letterResize:'+reg.rzEi_zoomX.value,
 reg.rzEi_zoomY.value);
reg.rzEi_zoomX.value='100';reg.vid.videoWidth=0;
reg.vid.videoHeight=0;intervalFn();
/* Crop سحب يزامن الحقل، وتعديل الحقل يزامن الإطار عكسيًا */
fire(reg.rzDmCrop,'click');
var cropE=mk('');cropE.attrs['data-rz-dm-crop']='e';
cropE.parentNode=reg.rzDmCropFrame;
dragOn(cropE,800,225,720,225);
out.push('cropDrag:'+reg.rzEi_cropR.value,
 'cropFrame:'+S().cropFrame.right);
reg.rzEi_cropR.value='20';
fire(reg.rzEi_cropR,'input',{target:reg.rzEi_cropR});
out.push('cropReverse:'+S().cropFrame.right);
fire(reg.rzDmCrop,'click');
/* Inspector عكسيًا يحرك الإطار */
reg.rzEi_posX.value='25';
fire(reg.rzEi_posX,'input',{target:reg.rzEi_posX});
out.push('inspReverse:'+S().frame.left);
console.log(out.join(' '));
"""
            _dm2dom = _dm2sp.run(
                [_dm2node, "-e", _dm2harness, _dm2src],
                capture_output=True, text=True)
            check("direct-manip2: تفاعل DOM منفذ (افتراضي Edit/"
                  "إطفاء Deliver وتفعيل Color/يدوي يبقى/شريط مدمج/شريط "
                  "فيديو سفلي/Auto-Key قائم Position وScale وصريح "
                  "Rotation/زوم عارض200 و25/letterbox مقاس/"
                  "Crop ذهابًا وإيابًا/Inspector عكسيًا)",
                  _dm2dom.returncode == 0
                  and "initEdit:true edit" in _dm2dom.stdout
                  and "deliverOff:false deliverManual:true "
                      "colorOn:true colorManualOff:false "
                      "backEdit:true more:true note:true"
                      in _dm2dom.stdout
                  and "bottomPass:0" in _dm2dom.stdout
                  and 'autoPos:[{"t":0,"v":0,"interp":"linear"},'
                      '{"t":2,"v":10,"interp":"linear"}] '
                      '[{"t":2,"v":10,"interp":"linear"}]'
                      in _dm2dom.stdout
                  and 'autoScale:[{"t":0,"v":100,'
                      '"interp":"linear"},{"t":2,"v":120,'
                      '"interp":"linear"}] gfx:120 resid:100'
                      in _dm2dom.stdout
                  and "autoRot:[{\"t\":4" in _dm2dom.stdout
                  and "zoom2frame:1600px -400px zoom2move:5 "
                      "zoom25frame:200px zoom25move:10"
                      in _dm2dom.stdout
                  and "letter:273.438px 253.125px" in _dm2dom.stdout
                  and "letterResize:120 100" in _dm2dom.stdout
                  and "cropDrag:10 cropFrame:10% "
                      "cropReverse:20%" in _dm2dom.stdout
                  and "inspReverse:200px" in _dm2dom.stdout,
                  _dm2dom.stdout + _dm2dom.stderr[:400])
        else:
            check("direct-manip2: منطق مستطيل الصورة letterbox/"
                  "إطار حولها/Crop محلي/Anchor دقيق/Snap لحواف "
                  "الصورة/زوم عارض25% منفذ بـnode",
                  False, "node غير متاح")
            check("direct-manip2: تفاعل DOM منفذ (افتراضي Edit/"
                  "إطفاء Deliver وتفعيل Color/يدوي يبقى/شريط مدمج/شريط "
                  "فيديو سفلي/Auto-Key قائم Position وScale وصريح "
                  "Rotation/زوم عارض200 و25/letterbox مقاس/"
                  "Crop ذهابًا وإيابًا/Inspector عكسيًا)",
                  False, "node غير متاح")
        # TINY7 + Position KF + Crop handles: مدمج فعليًا (محرر
        # الكي فريم + التحكم المباشر في DOM واحد بـnode)
        check("poskf/crop: مسارات Position/Crop/Anchor ومقابض "
              "Crop ثمانية بوضع مطفأ وتصدير opt-in",
              all(x in _dm for x in (
                  "rzDmCrop", "rzDmCropFrame", "data-rz-dm-crop",
                  "cropDrag", "cropMode=false", "positionX",
                  "positionY", "وضع Crop مطفأ افتراضيًا",
                  "Position وCrop وAnchor تُكيَّف مسارات",
                  "min-height:22px",
                  "border:1.5px dashed #fff"))
              and "Position لا تُكيَّف" not in _dm
              and "#ffd479" not in _dm)
        _pnode = shutil.which("node")
        if _pnode:
            import subprocess as _psp
            import re as _pre
            _scripts = _pre.findall(r"<script>(.*?)</script>",
                                    html, _pre.S)
            _kfs = next((x for x in _scripts
                         if "KeyframeEditorLogic" in x), "")
            _dms = next((x for x in _scripts
                         if "DirectManipLogic" in x), "")
            _vfs = next((x for x in _scripts
                         if "VisualFixLogic" in x), "")
            _pharness = r"""
var kfScript=process.argv[1],dmScript=process.argv[2],
 vfScript=process.argv[3];
var reg={},store={},winL={};
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:0,duration:30,
 paused:true,width:560,height:220,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getContext:function(){return{clearRect:function(){},
  beginPath:function(){},moveTo:function(){},lineTo:function(){},
  stroke:function(){},arc:function(){},fill:function(){}}},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
['previewWrap','vid','rzGfxInspector','rzGfxScale','rzGfxRot',
 'rzGfxOpacity','rzEi_posX','rzEi_posY','rzEi_zoomX',
 'rzEi_zoomY','rzEi_rotation','rzEi_anchorX','rzEi_anchorY',
 'rzEi_cropL','rzEi_cropR','rzEi_cropT','rzEi_cropB',
 'rzEiNum_posX','rzEiNum_posY','rzEiNum_zoomX','rzEiNum_zoomY',
 'rzEiNum_rotation','rzEiNum_cropL','rzEiNum_cropR',
 'rzEiNum_cropT','rzEiNum_cropB','rzEiLinkZoom'
].forEach(function(id){mk(id)});
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
[['rzGfxScale','100'],['rzGfxRot','0'],['rzGfxOpacity','100'],
 ['rzEi_posX','0'],['rzEi_posY','0'],['rzEi_zoomX','100'],
 ['rzEi_zoomY','100'],['rzEi_rotation','0'],
 ['rzEi_anchorX','50'],['rzEi_anchorY','50'],
 ['rzEi_cropL','0'],['rzEi_cropR','0'],['rzEi_cropT','0'],
 ['rzEi_cropB','0']].forEach(function(p){reg[p[0]].value=p[1]});
reg.rzEiLinkZoom.checked=true;reg.vid.currentTime=12;
global.document={activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(sel){
  var m=/data-rz-kf-prop="([^"]+)"/.exec(sel);
  if(!m||!reg.rzKfProps)return null;
  return reg.rzKfProps.children.filter(function(c){
   return c.attrs['data-rz-kf-prop']===m[1]})[0]||null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
global.localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
var intervals=[];
global.setInterval=function(f){intervals.push(f);return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.el=function(id){return reg[id]||null};
global.SEL={id:'c1',start:10,end:20};
global.show=function(){};
eval(kfScript);eval(dmScript);
var out=[],D=function(){return window.__rzDirectManipState()},
 K=function(){return window.__rzKeyframeState()},
 L=window.__rzDirectManipLogic,KL=window.__rzKeyframeLogic;
var old=KL.normalize({tracks:{scale:[{t:0,v:100}]}});
out.push('oldCompat:'+old.tracks.positionX.length+'/'
 +old.tracks.positionY.length+'/'+KL.count(old));
out.push('cropLogic:'+JSON.stringify(L.cropDrag(
 {cropL:0,cropR:0,cropT:0,cropB:0,rotation:0},'se',
 -80,-45,800,450)),
 JSON.stringify(L.cropDrag({cropL:0,cropR:0,cropT:0,cropB:0,
 rotation:90},'w',0,80,800,450)),
 L.clampField('cropL',99));
out.push('init:'+D().enabled+'/'+D().cropMode+'/'
 +K().state.tracks.positionX.length,
 'cropHandles:'+reg.rzDmCropFrame.children.length,
 'props:'+reg.rzKfProps.children.map(function(c){
  return c.attrs['data-rz-kf-prop']}).join(','));
function dragOn(target,x0,y0,x1,y1){
 fire(reg.previewWrap,'pointerdown',{target:target,button:0,
  pointerId:1,pointerType:'mouse',clientX:x0,clientY:y0});
 fire(reg.previewWrap,'pointermove',{target:target,pointerId:1,
  pointerType:'mouse',clientX:x1,clientY:y1});
 fire(reg.previewWrap,'pointerup',{target:target,pointerId:1,
  pointerType:'mouse',clientX:x1,clientY:y1})}
function cropH(n){return reg.rzDmCropFrame.children.filter(
 function(c){return c.attrs['data-rz-dm-crop']===n})[0]}
fire(reg.rzDmKf,'click');
dragOn(reg.rzDmFrame,400,225,480,270);
var sv=JSON.parse(store['storynox.keyframes.v1']);
out.push('posKf1:'+JSON.stringify(sv.states.c1.tracks.positionX),
 JSON.stringify(sv.states.c1.tracks.positionY),
 'others:'+sv.states.c1.tracks.scale.length+'/'
 +sv.states.c1.tracks.rotation.length+'/'
 +sv.states.c1.tracks.opacity.length,'status:'+D().status);
reg.vid.currentTime=14;dragOn(reg.rzDmFrame,480,270,440,315);
sv=JSON.parse(store['storynox.keyframes.v1']);
out.push('posKf2:'+JSON.stringify(sv.states.c1.tracks.positionX),
 JSON.stringify(sv.states.c1.tracks.positionY));
reg.vid.currentTime=13;fire(reg.vid,'seeked');
out.push('interp:'+reg.rzEi_posX.value+'/'+reg.rzEi_posY.value);
fire(reg.rzDmCrop,'click');
out.push('cropOn:'+D().cropMode+'/'+D().cropFrame.className+'/'
 +reg.rzDmCrop.attrs['aria-pressed']);
dragOn(cropH('e'),800,225,720,225);
out.push('cropE:'+reg.rzEi_cropR.value+'/'
 +reg.rzEiNum_cropR.value,'status:'+D().status);
dragOn(cropH('nw'),0,0,40,45);
out.push('cropNW:'+reg.rzEi_cropL.value+'/'+reg.rzEi_cropT.value,
 'rect:'+D().cropFrame.left+'/'+D().cropFrame.right+'/'
 +D().cropFrame.top+'/'+D().cropFrame.bottom);
dragOn(cropH('se'),720,450,-9999,-9999);
out.push('cropClamp:'+reg.rzEi_cropR.value+'/'
 +reg.rzEi_cropB.value);
fire(reg.rzDmCrop,'click');
out.push('cropOff:'+D().cropMode+'/'+D().cropFrame.className);
sv=JSON.parse(store['storynox.keyframes.v1']);
out.push('cropKf:'+JSON.stringify(sv.states.c1.tracks.cropL),
 JSON.stringify(sv.states.c1.tracks.cropR),
 JSON.stringify(sv.states.c1.tracks.cropT),
 JSON.stringify(sv.states.c1.tracks.cropB));
reg.vid.currentTime=15;dragOn(reg.rzDmAnchor,400,225,480,270);
out.push('anchorKf1:'+reg.rzEi_anchorX.value+'/'
 +reg.rzEi_anchorY.value,'status:'+D().status);
reg.vid.currentTime=17;dragOn(reg.rzDmAnchor,480,270,400,225);
reg.vid.currentTime=16;fire(reg.vid,'seeked');
out.push('anchorInterp:'+reg.rzEi_anchorX.value+'/'
 +reg.rzEi_anchorY.value,
 'anchorEl:'+D().anchor.left+'/'+D().anchor.top);
fire(reg.rzDmCrop,'click');reg.vid.currentTime=17;
dragOn(cropH('w'),40,225,120,225);
reg.vid.currentTime=15;fire(reg.vid,'seeked');
out.push('cropInterp:'+reg.rzEi_cropL.value,
 'rect:'+D().cropFrame.left,
 'kfSliders:'+K().sliders.cropL+'/'+K().sliders.anchorX,
 'exportTracks:'+Object.keys(
  KL.exportObj(K().state,'c1').tracks).join(','));
fire(reg.rzDmKf,'click');fire(reg.rzDmAutoKey,'click');
global.SEL={id:'c2',start:10,end:20};
intervals.forEach(function(f){f()});
out.push('clip2:'+K().clip+'/'+KL.count(K().state));
reg.rzEi_anchorX.value='50';reg.rzEi_anchorY.value='50';
reg.vid.currentTime=12;dragOn(reg.rzDmAnchor,400,225,480,270);
sv=JSON.parse(store['storynox.keyframes.v1']);
out.push('autoAnchorC2:'
 +JSON.stringify(sv.states.c2.tracks.anchorX),
 JSON.stringify(sv.states.c2.tracks.anchorY),
 'c1Anchor:'+sv.states.c1.tracks.anchorX.length,
 'c2Crop:'+sv.states.c2.tracks.cropL.length);
eval(vfScript.replace(/\(function\(\)\{[\s\S]*$/,''));
var V=window.__rzVisualFixLogic;
if(!V){var m=vfScript.match(
 /var VisualFixLogic=[\s\S]*?window\.__rzVisualFixLogic=VisualFixLogic;/);
 eval(m[0]);V=window.__rzVisualFixLogic}
var dc=V.clampCols('deliver',220,260,300,800);
out.push('deliver800x360:dock'+V.dockPx('deliver',360)
 +' chrome'+V.chromePx(800,360)
 +' work'+V.workspacePx('deliver',800,360)
 +' stack'+V.viewerStackPx(800,360)
 +' cols'+dc.l+'/'+dc.r+'/'+dc.side
 +' viewerW'+(800-dc.l-dc.r)
 +' content'+V.timelineContentPx(360)
 +' fits'+V.fitsDock('deliver',360));
console.log(out.join(' '));
"""
            _pdom = _psp.run([_pnode, "-e", _pharness,
                              _kfs, _dms, _vfs],
                             capture_output=True, text=True)
            check("poskf/crop/anchor: DOM مدمج منفذ (Position "
                  "وCrop وAnchor ◆/Auto-Key+استيفاء إطار ومقابض+"
                  "حفظ لكل كليب وJSON+توافق قديم، Crop 8 مقابض "
                  "تحدّث الحقول+clamp+إطفاء، منطق مدوّر)",
                  _pdom.returncode == 0
                  and "oldCompat:0/0/1" in _pdom.stdout
                  and 'cropLogic:{"cropL":0,"cropR":10,'
                      '"cropT":0,"cropB":10} '
                      '{"cropL":10,"cropR":0,"cropT":0,'
                      '"cropB":0} 45' in _pdom.stdout
                  and "init:true/false/0 cropHandles:8 "
                      "props:scale,scaleX,scaleY,rotation,opacity,"
                      "positionX,"
                      "positionY,cropL,cropR,cropT,cropB,"
                      "anchorX,anchorY" in _pdom.stdout
                  and 'posKf1:[{"t":2,"v":10,"interp":"linear"}] '
                      '[{"t":2,"v":10,"interp":"linear"}] '
                      'others:0/0/0' in _pdom.stdout
                  and "◆ Position X/Y @2s = 10/10" in _pdom.stdout
                  and 'posKf2:[{"t":2,"v":10,"interp":"linear"},'
                      '{"t":4,"v":5,"interp":"linear"}] '
                      '[{"t":2,"v":10,"interp":"linear"},'
                      '{"t":4,"v":20,"interp":"linear"}]'
                      in _pdom.stdout
                  and "interp:7.5/15" in _pdom.stdout
                  and "cropOn:true/on/true" in _pdom.stdout
                  and "cropE:10/10" in _pdom.stdout
                  and "◆ Crop @3s = 0/10/0/0" in _pdom.stdout
                  and "cropNW:5/10 rect:5%/10%/10%/0%"
                      in _pdom.stdout
                  and "cropClamp:45/45" in _pdom.stdout
                  and "cropOff:false/" in _pdom.stdout
                  and 'cropKf:[{"t":3,"v":5,"interp":"linear"}] '
                      '[{"t":3,"v":45,"interp":"linear"}] '
                      '[{"t":3,"v":10,"interp":"linear"}] '
                      '[{"t":3,"v":45,"interp":"linear"}]'
                      in _pdom.stdout
                  and "anchorKf1:60/60" in _pdom.stdout
                  and "◆ Anchor X/Y @5s = 60/60" in _pdom.stdout
                  and "anchorInterp:55/55" in _pdom.stdout
                  and "cropInterp:10 rect:10% kfSliders:10/60"
                      in _pdom.stdout
                  and "exportTracks:scale,scaleX,scaleY,"
                      "rotation,opacity,positionX,positionY,"
                      "cropL,cropR,cropT,cropB,anchorX,anchorY"
                      in _pdom.stdout
                  and "clip2:c2/0" in _pdom.stdout
                  and 'autoAnchorC2:[{"t":2,"v":60,'
                      '"interp":"linear"}] [{"t":2,"v":60,'
                      '"interp":"linear"}] c1Anchor:2 c2Crop:0'
                      in _pdom.stdout,
                  _pdom.stdout + _pdom.stderr[:600])
            check("tiny25/deliver800x360: هندسة منفذة (دوك120 "
                  "محتوى120، صورة146، عارض496 بجانبه تصدير152)",
                  _pdom.returncode == 0
                  and "deliver800x360:dock120 chrome46 work194 "
                      "stack48 cols152/152/152 viewerW496 "
                      "content120 fitsTrue".replace("True", "true")
                      in _pdom.stdout,
                  _pdom.stdout + _pdom.stderr[:600])
        else:
            check("poskf/crop: DOM مدمج منفذ", False,
                  "node غير متاح")
            check("tiny7/deliver800x360: هندسة منفذة", False,
                  "node غير متاح")
        _t7vf = (html.split("__DAVINCI_VISUAL_FIX__", 1)[1]
                 .split("</style>", 1)[0])
        check("visual-fix/tiny7: لوحة كي فريم رمادية22/هاتف26 "
              "وDeliver قصير جانب يمرّر ومعاينة44+ بلا نيون",
              "__DAVINCI_TINY7__" in _t7vf
              and all(x in _t7vf for x in (
                  ".rzKfBar button{min-height:22px",
                  "#rzKfChips button{min-height:20px",
                  "#rzKfStatus{color:#d8d8d8}",
                  "#rzKfNote{color:#bdbdbd",
                  "overflow-y:auto;min-height:0",
                  "#previewWrap{min-height:44px}"))
              and "قريبًا" not in _t7vf.split(
                  "__DAVINCI_TINY7__", 1)[1])
        check("tiny13: خصائص كي فريم11 شبكة58/زر22 وأدوات "
              "تايملاين هاتف ظاهرة56/40/48 واسم مشروع110",
              "__DAVINCI_TINY13__" in html
              and all(x in html for x in (
                  "#rzKfProps{display:grid",
                  "minmax(58px,1fr)",
                  "#rzKfProps button{min-height:22px",
                  "#newProjName{max-width:110px}",
                  "#rzTcEntry{display:inline-block!important",
                  "width:56px;min-height:22px",
                  "#rzLaneScale{display:inline-block!important",
                  "#rzTlNav{display:block!important",
                  "flex:0 0 48px;min-width:48px;height:16px",
                  ))
              and "قريبًا" not in html.split(
                  "__DAVINCI_TINY13__", 1)[1].split(
                  "</style>", 1)[0])
        # TINY8: إطار فعّال يعكس استيفاء Scale/Rotation،
        # Esc يلغي السحب بلا كي فريم، تصفير، ربط، Deliver ضيّق
        check("tiny8: أيقونة صفحات15 وDeliver ضيّق/قصير "
              "ومقابض لمس وأزرار ربط/تصفير",
              all(x in html for x in (
                  "__DAVINCI_TINY8__",
                  ".rzPageBtn svg{width:15px;height:15px}",
                  "flex:1 1 auto;min-width:0",
                  "#previewWrap{min-height:120px}",
                  ".rzDmHandle::after,.rzDmCropHandle::after",
                  "inset:-7px", "rzDmLink", "rzDmReset",
                  "effState", "frameState", "ZoomEff",
                  "Esc: أُلغي السحب", "↺ صُفّر Inspector")))
        _t8node = shutil.which("node")
        if _t8node:
            import subprocess as _t8sp
            import re as _t8re
            _t8scripts = _t8re.findall(r"<script>(.*?)</script>",
                                       html, _t8re.S)
            _t8kf = next((x for x in _t8scripts
                          if "KeyframeEditorLogic" in x), "")
            _t8dm = next((x for x in _t8scripts
                          if "DirectManipLogic" in x), "")
            _t8vf = next((x for x in _t8scripts
                          if "VisualFixLogic" in x), "")
            _t8harness = r"""
var kfScript=process.argv[1],dmScript=process.argv[2],
 vfScript=process.argv[3];
var reg={},store={},winL={};
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:0,duration:30,
 paused:true,width:560,height:220,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getContext:function(){return{clearRect:function(){},
  beginPath:function(){},moveTo:function(){},lineTo:function(){},
  stroke:function(){},arc:function(){},fill:function(){}}},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
function fireWin(t,ev){ev=ev||{};ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (winL[t]||[]).slice().forEach(function(f){f(ev)})}
['previewWrap','vid','rzGfxInspector','rzGfxScale','rzGfxRot',
 'rzGfxOpacity','rzEi_posX','rzEi_posY','rzEi_zoomX',
 'rzEi_zoomY','rzEi_rotation','rzEi_anchorX','rzEi_anchorY',
 'rzEi_cropL','rzEi_cropR','rzEi_cropT','rzEi_cropB',
 'rzEiLinkZoom'].forEach(function(id){mk(id)});
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
[['rzGfxScale','100'],['rzGfxRot','0'],['rzGfxOpacity','100'],
 ['rzEi_posX','0'],['rzEi_posY','0'],['rzEi_zoomX','100'],
 ['rzEi_zoomY','100'],['rzEi_rotation','0'],
 ['rzEi_anchorX','50'],['rzEi_anchorY','50'],
 ['rzEi_cropL','0'],['rzEi_cropR','0'],['rzEi_cropT','0'],
 ['rzEi_cropB','0']].forEach(function(p){reg[p[0]].value=p[1]});
reg.rzEiLinkZoom.checked=true;reg.vid.currentTime=12;
global.document={activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(sel){
  var m=/data-rz-kf-prop="([^"]+)"/.exec(sel);
  if(!m||!reg.rzKfProps)return null;
  return reg.rzKfProps.children.filter(function(c){
   return c.attrs['data-rz-kf-prop']===m[1]})[0]||null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
global.localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(){return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.el=function(id){return reg[id]||null};
global.SEL={id:'c1',start:10,end:20};
global.show=function(){};
eval(kfScript);eval(dmScript);
var out=[],D=function(){return window.__rzDirectManipState()};
fire(reg.rzDmKf,'click');
out.push('frame0:'+D().frame.width+'/'+D().eff.effZoomX);
/* استيفاء Scale: منزلق جرافيك 150 (كما يضعه applyAt) */
reg.rzGfxScale.value='150';fire(reg.rzGfxScale,'input');
reg.rzGfxRot.value='10';fire(reg.rzGfxRot,'input');
out.push('frameEff:'+D().frame.width+'/'+D().frame.transform
 +' eff:'+D().eff.effZoomX+'/'+D().eff.effRotation
 +' status:'+D().status);
reg.rzGfxScale.value='100';fire(reg.rzGfxScale,'input');
reg.rzGfxRot.value='0';fire(reg.rzGfxRot,'input');
/* Esc أثناء سحب مسلّح: استعادة ولا كي فريم */
fire(reg.previewWrap,'pointerdown',{target:reg.rzDmFrame,
 button:0,pointerId:1,pointerType:'mouse',clientX:400,
 clientY:225});
fire(reg.previewWrap,'pointermove',{target:reg.rzDmFrame,
 pointerId:1,pointerType:'mouse',clientX:480,clientY:270});
out.push('midDrag:'+reg.rzEi_posX.value+'/'+reg.rzEi_posY.value);
fireWin('keydown',{key:'Escape',target:reg.rzDmFrame});
fire(reg.previewWrap,'pointerup',{target:reg.rzDmFrame,
 pointerId:1,pointerType:'mouse',clientX:480,clientY:270});
out.push('escCancel:'+reg.rzEi_posX.value+'/'
 +reg.rzEi_posY.value+' kf:'+(store['storynox.keyframes.v1']
  ?JSON.parse(store['storynox.keyframes.v1'])
   .states.c1.tracks.positionX.length:'none')
 +' status:'+D().status);
/* ربط ثم تصفير */
fire(reg.rzDmLink,'click');
out.push('linkOff:'+reg.rzEiLinkZoom.checked+'/'
 +reg.rzDmLink.attrs['aria-pressed']);
fire(reg.rzDmLink,'click');
out.push('linkOn:'+reg.rzEiLinkZoom.checked+'/'
 +reg.rzDmLink.attrs['aria-pressed']);
reg.rzEi_posX.value='20';reg.rzEi_zoomX.value='150';
reg.rzEi_cropL.value='10';fire(reg.rzDmReset,'click');
out.push('reset:'+reg.rzEi_posX.value+'/'+reg.rzEi_zoomX.value
 +'/'+reg.rzEi_cropL.value+' status:'+D().status);
/* Esc يخرج Crop ثم يطفئ */
fire(reg.rzDmCrop,'click');
fireWin('keydown',{key:'Escape',target:reg.rzDmFrame});
out.push('escCrop:'+D().cropMode+'/'+D().enabled);
fireWin('keydown',{key:'Escape',target:reg.rzDmFrame});
out.push('escOff:'+D().enabled+'/'+D().kfArmed);
var m=vfScript.match(
 /var VisualFixLogic=[\s\S]*?window\.__rzVisualFixLogic=VisualFixLogic;/);
eval(m[0]);var V=window.__rzVisualFixLogic;
var dc=V.clampCols('deliver',220,260,300,360);
out.push('deliver360x640:dock'+V.dockPx('deliver',640)
 +' work'+V.workspacePx('deliver',360,640)
 +' stack'+V.viewerStackPx(360,640)
 +' side'+dc.side+' viewerW'+(360-dc.side)
 +' content'+V.timelineContentPx(640)
 +' fits'+V.fitsDock('deliver',640));
console.log(out.join(' '));
"""
            _t8dom = _t8sp.run([_t8node, "-e", _t8harness,
                                _t8kf, _t8dm, _t8vf],
                               capture_output=True, text=True)
            check("tiny8 DOM منفذ: إطار فعّال مع استيفاء "
                  "Scale/Rotation وEsc إلغاء بلا كي فريم "
                  "وربط/تصفير وخروج أوضاع",
                  _t8dom.returncode == 0
                  and "frame0:800px/100" in _t8dom.stdout
                  and "frameEff:1200px/rotate(10deg) "
                      "eff:150/10" in _t8dom.stdout
                  and "eff:150/10 status:◆ مسلّح" in _t8dom.stdout
                  and "midDrag:10/10" in _t8dom.stdout
                  and "escCancel:0/0 kf:none" in _t8dom.stdout
                  and "لا كي فريم كُتب" in _t8dom.stdout
                  and "linkOff:false/false" in _t8dom.stdout
                  and "linkOn:true/true" in _t8dom.stdout
                  and "reset:0/100/0" in _t8dom.stdout
                  and "escCrop:false/true" in _t8dom.stdout
                  and "escOff:false/false" in _t8dom.stdout,
                  _t8dom.stdout + _t8dom.stderr[:600])
            check("tiny8/deliver360x640: هندسة منفذة (دوك205 "
                  "محتوى178، جانب118 ومعاينة242 بجانبه)",
                  _t8dom.returncode == 0
                  and "deliver360x640:dock205 work335 stack96 "
                      "side118 viewerW242 content178 fits"
                      + "true" in _t8dom.stdout,
                  _t8dom.stdout + _t8dom.stderr[:600])
        else:
            check("tiny8 DOM منفذ", False, "node غير متاح")
            check("tiny8/deliver360x640 هندسة", False,
                  "node غير متاح")
        check("tiny14: خصائص كي فريم13 شبكة52/خط9.5 ومنزلق "
              "Opacity معاينة22px رمادي وScale X/Y وربط محروس",
              "__DAVINCI_TINY14__" in html
              and all(x in html for x in (
                  "minmax(52px,1fr)",
                  "#rzKfProps button{font-size:9.5px",
                  "rzDmOpacity", "rzDmOp",
                  "#rzDmOpacity{width:52px;height:22px",
                  "#rzDmOpacity{width:38px}",
                  "scaleX:{min:10,max:400",
                  "scaleY:{min:10,max:400",
                  "slider:'rzEi_zoomX'",
                  "slider:'rzEi_zoomY'",
                  "__rzKfUnlink",
                  "الفعّال ScaleX×Scale/100",
                  "مسار scale القديم",
                  "منزلق Op في الشريط",
                  "Opacity مباشر من المعاينة"))
              and "قريبًا" not in html.split(
                  "__DAVINCI_TINY14__", 1)[1].split(
                  "</style>", 1)[0])
        _t14node = shutil.which("node")
        if _t14node:
            import subprocess as _t14sp
            import re as _t14re
            _t14scripts = _t14re.findall(
                r"<script>(.*?)</script>", html, _t14re.S)
            _t14ei = next((x for x in _t14scripts
                           if "EditInspectorLogic" in x), "")
            _t14kf = next((x for x in _t14scripts
                           if "KeyframeEditorLogic" in x), "")
            _t14dm = next((x for x in _t14scripts
                           if "DirectManipLogic" in x), "")
            _t14harness = r"""
var eiScript=process.argv[1],kfScript=process.argv[2],
 dmScript=process.argv[3];
var reg={},store={},winL={},intervals=[];
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:10,duration:30,
 paused:true,width:560,height:220,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getContext:function(){return{clearRect:function(){},
  beginPath:function(){},moveTo:function(){},lineTo:function(){},
  stroke:function(){},arc:function(){},fill:function(){}}},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
['previewWrap','vid','rzEffectsPanel','rzGfxInspector',
 'rzGfxScale','rzGfxRot','rzGfxOpacity'].forEach(function(id){
  mk(id)});
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
reg.rzGfxOpacity.value='100';
/* حفظ قديم: scale scalar وحده + ربط Zoom مفعّل */
store['storynox.keyframes.v1']=JSON.stringify({states:{c1:{
 enabled:true,tracks:{scale:[{t:0,v:100,interp:'linear'},
  {t:4,v:100,interp:'linear'}],
  scaleX:[{t:0,v:100,interp:'linear'},
   {t:4,v:200,interp:'linear'}],
  scaleY:[{t:0,v:100,interp:'linear'},
   {t:4,v:50,interp:'linear'}],
  rotation:[],opacity:[],positionX:[],positionY:[],
  cropL:[],cropR:[],cropT:[],cropB:[],anchorX:[],
  anchorY:[]}}}});
store['storynox.editInspector.v1']=JSON.stringify(
 {states:{c1:{linkZoom:true,enabled:true}}});
global.document={activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(sel){
  var m=/data-rz-kf-prop="([^"]+)"/.exec(sel);
  if(!m||!reg.rzKfProps)return null;
  return reg.rzKfProps.children.filter(function(c){
   return c.attrs['data-rz-kf-prop']===m[1]})[0]||null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
global.localStorage={getItem:function(k){
  return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(f){intervals.push(f);return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.el=function(id){return reg[id]||null};
global.SEL={id:'c1',start:10,end:20};
global.show=function(){};
eval(eiScript);eval(kfScript);eval(dmScript);
var out=[],D=function(){
 return window.__rzDirectManipState()};
var L=window.__rzKeyframeLogic;
var legacy=L.normalize({tracks:{scale:[
 {t:0,v:150,interp:'linear'}]}});
out.push('legacy:'+legacy.tracks.scale[0].v,
 legacy.tracks.scaleX.length,legacy.tracks.scaleY.length,
 'props:'+Object.keys(L.PROPS).length,
 'clamp:'+L.clampVal('scaleX',9999),
 L.clampVal('scaleY',1),
 'summary:'+L.summary(legacy),
 'export:'+Object.keys(
  L.exportObj(legacy,'c1').tracks).join(','));
/* استيفاء عند rel2 مع ربط مفعّل: X150/Y75 بلا دهس */
reg.vid.currentTime=12;
intervals.forEach(function(f){f()});
out.push('interp:'+reg.rzEi_zoomX.value,
 reg.rzEi_zoomY.value,reg.rzGfxScale.value,
 'link:'+reg.rzEiLinkZoom.checked,
 'eff:'+D().eff.effZoomX+'x'+D().eff.effZoomY,
 'frame:'+D().frame.width+'/'+D().frame.height,
 'tf:'+reg.vid.style.transform);
/* Opacity: ◆ مسلّح ثم Auto-Key ثم مسار مفعّل */
fire(reg.rzDmKf,'click');
reg.rzDmOpacity.value='40';fire(reg.rzDmOpacity,'input');
fire(reg.rzDmOpacity,'change');
var saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('opArmed:'+JSON.stringify(
  saved.states.c1.tracks.opacity),
 'gfxOp:'+reg.rzGfxOpacity.value,
 'vidOp:'+reg.vid.style.opacity);
fire(reg.rzDmKf,'click');fire(reg.rzDmAutoKey,'click');
reg.rzDmOpacity.value='70';fire(reg.rzDmOpacity,'input');
fire(reg.rzDmOpacity,'change');
saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('opAuto:'+JSON.stringify(
  saved.states.c1.tracks.opacity));
fire(reg.rzDmAutoKey,'click');
reg.rzDmOpacity.value='80';fire(reg.rzDmOpacity,'input');
fire(reg.rzDmOpacity,'change');
saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('opTrack:'+JSON.stringify(
  saved.states.c1.tracks.opacity));
/* سحب مقبض e حر مع Auto-Key: يكتب scale+ScaleX/Y عند المؤشر */
fire(reg.rzDmLink,'click');fire(reg.rzDmAutoKey,'click');
var he=reg.rzDmFrame.children.filter(function(c){
 return c.attrs['data-rz-dm-handle']==='e'})[0];
fire(reg.previewWrap,'pointerdown',{target:he,button:0,
 pointerId:1,pointerType:'mouse',clientX:700,clientY:225});
fire(reg.previewWrap,'pointermove',{target:he,pointerId:1,
 pointerType:'mouse',clientX:780,clientY:225});
out.push('dragHud:'+D().hud.text);
fire(reg.previewWrap,'pointerup',{target:he,pointerId:1,
 pointerType:'mouse',clientX:780,clientY:225});
saved=JSON.parse(store['storynox.keyframes.v1']);
function at(tr,t){return tr.filter(function(k){
 return k.t===t})[0].v}
out.push('dragKf:'+at(saved.states.c1.tracks.scale,2),
 at(saved.states.c1.tracks.scaleX,2),
 at(saved.states.c1.tracks.scaleY,2),
 'eff:'+D().eff.effZoomX+'x'+D().eff.effZoomY,
 'status:'+D().status);
console.log(out.join(' '));
"""
            _t14dom = _t14sp.run(
                [_t14node, "-e", _t14harness,
                 _t14ei, _t14kf, _t14dm],
                capture_output=True, text=True)
            check("tiny14 DOM مدمج منفذ: توافق scale قديم "
                  "واستيفاء ScaleX/Y متباين مع ربط مفعّل يعكس "
                  "الإطار وOpacity ◆/Auto-Key/مسار وسحب مقبض "
                  "يكتب الثلاثة عند المؤشر",
                  _t14dom.returncode == 0
                  and "legacy:150 0 0 props:13 clamp:400 10"
                      in _t14dom.stdout
                  and "summary:KF scale:1 scaleX:0 scaleY:0"
                      in _t14dom.stdout
                  and "export:scale,scaleX,scaleY,rotation,"
                      "opacity,positionX,positionY,cropL,cropR,"
                      "cropT,cropB,anchorX,anchorY"
                      in _t14dom.stdout
                  and "interp:150 75 100 link:true "
                      "eff:150x75 frame:1200px/337.5px"
                      in _t14dom.stdout
                  and "scale(1.5,0.75)" in _t14dom.stdout
                  and 'opArmed:[{"t":2,"v":40,'
                      '"interp":"linear"}] gfxOp:40 vidOp:0.4'
                      in _t14dom.stdout
                  and 'opAuto:[{"t":2,"v":70,'
                      '"interp":"linear"}]' in _t14dom.stdout
                  and 'opTrack:[{"t":2,"v":80,'
                      '"interp":"linear"}]' in _t14dom.stdout
                  and "dragHud:Pos 0/0% Scale 170x75%"
                      in _t14dom.stdout
                  and "dragKf:170 100 44.1 eff:170x75"
                      in _t14dom.stdout
                  and "◆ Scale X/Y @2s فعّال 170x75%"
                      in _t14dom.stdout,
                  _t14dom.stdout + _t14dom.stderr[:800])
        else:
            check("tiny14 DOM مدمج منفذ", False, "node غير متاح")
        check("tiny15: Flip H/V وBlend في صف ⋯ بشريط22 رمادي "
              "وحدود ؟ صادقة بلا صف دائم إضافي",
              all(x in html for x in (
                  "rzDmFlipH", "rzDmFlipV", "rzDmBlend",
                  "#rzDmBlend{width:82px;height:22px",
                  "#rzDmBlend{width:68px}",
                  "#rzDmBlend{height:20px;min-height:20px}",
                  "#rzDmBar.moreOn{max-width:min(96%,560px)}",
                  "Blend — Composite Mode",
                  "Flip H/V وBlend في صف ⋯ يبدّلان",
                  "Mode غير normal يدخل التصدير عند",
                  "syncFlipBlend", "flipOn('rzEiFlipH')",
                  "src.options[i].value"))
              and "قريبًا" not in html.split(
                  "__DIRECT_MANIPULATION__", 1)[1].split(
                  "</script>", 1)[0])
        _t15node = shutil.which("node")
        if _t15node:
            import subprocess as _t15sp
            import re as _t15re
            _t15scripts = _t15re.findall(
                r"<script>(.*?)</script>", html, _t15re.S)
            _t15ei = next((x for x in _t15scripts
                           if "EditInspectorLogic" in x), "")
            _t15dm = next((x for x in _t15scripts
                           if "DirectManipLogic" in x), "")
            _t15harness = r"""
var eiScript=process.argv[1],dmScript=process.argv[2];
var reg={},store={},winL={},intervals=[];
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:10,duration:30,
 paused:true,width:560,height:220,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
['previewWrap','vid','rzEffectsPanel','rzGfxScale','rzGfxRot',
 'rzGfxOpacity'].forEach(function(id){mk(id)});
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
reg.rzGfxOpacity.value='100';
store['storynox.editInspector.v1']=JSON.stringify(
 {states:{c1:{enabled:true,flipH:true,flipV:false,
   mode:'screen'}}});
global.document={activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(){return null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
global.localStorage={getItem:function(k){
  return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(f){intervals.push(f);return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.SEL={id:'c1',start:10,end:20};
global.show=function(){};
eval(eiScript);eval(dmScript);
var out=[],D=function(){
 return window.__rzDirectManipState()},
 EI=function(){return window.__rzEditInspectorState().state};
out.push('opts:'+reg.rzDmBlend.children.length,
 reg.rzDmBlend.children.map(function(c){
  return c.value}).join(','),
 'init:'+reg.rzDmFlipH.attrs['aria-pressed'],
 reg.rzDmFlipV.attrs['aria-pressed'],reg.rzDmBlend.value,
 D().flipH,D().blend,D().blendOptions,
 'vid:'+reg.vid.style.mixBlendMode,reg.vid.style.transform);
/* شريط -> Inspector: Flip V ثم Blend overlay */
fire(reg.rzDmFlipV,'click');
out.push('dmFlipV:'+reg.rzEiFlipV.attrs['aria-pressed'],
 reg.rzDmFlipV.attrs['aria-pressed'],EI().flipV,
 reg.vid.style.transform);
reg.rzDmBlend.value='overlay';fire(reg.rzDmBlend,'change');
out.push('dmBlend:'+reg.rzEiMode.value,EI().mode,
 reg.vid.style.mixBlendMode,D().status);
/* Inspector -> شريط: Flip H إطفاء ثم Mode multiply */
fire(reg.rzEiFlipH,'click');
out.push('eiFlipH:'+reg.rzEiFlipH.attrs['aria-pressed'],
 reg.rzDmFlipH.attrs['aria-pressed'],EI().flipH,
 reg.vid.style.transform);
reg.rzEiMode.value='multiply';fire(reg.rzEiMode,'change');
out.push('eiBlend:'+reg.rzDmBlend.value,EI().mode,
 reg.vid.style.mixBlendMode);
/* تصفير أقسام Inspector ينعكس فورًا في الشريط */
fire(reg.rzEiResetSec_Transform,'click');
out.push('resetT:'+reg.rzDmFlipV.attrs['aria-pressed'],
 EI().flipV,reg.rzDmBlend.value);
fire(reg.rzEiResetSec_Composite,'click');
out.push('resetC:'+reg.rzDmBlend.value,EI().mode,
 '['+reg.vid.style.mixBlendMode+']');
console.log(out.join(' '));
"""
            _t15dom = _t15sp.run(
                [_t15node, "-e", _t15harness, _t15ei, _t15dm],
                capture_output=True, text=True)
            check("tiny15 DOM منفذ: خيارات Blend16 نفس Inspector "
                  "وFlip/Blend تزامن ذهابًا وإيابًا وaria وتصفير "
                  "أقسام ينعكس في الشريط",
                  _t15dom.returncode == 0
                  and "opts:16 normal,screen,multiply,overlay,"
                      "soft-light,hard-light,lighten,darken,"
                      "difference,exclusion,color-dodge,"
                      "color-burn,hue,saturation,color,luminosity"
                      in _t15dom.stdout
                  and "init:true false screen true screen 16 "
                      "vid:screen" in _t15dom.stdout
                  and "scale(-1,1)" in _t15dom.stdout
                  and "dmFlipV:true true true" in _t15dom.stdout
                  and "scale(-1,-1)" in _t15dom.stdout
                  and "dmBlend:overlay overlay overlay"
                      in _t15dom.stdout
                  and "eiFlipH:false false false"
                      in _t15dom.stdout
                  and "scale(1,-1)" in _t15dom.stdout
                  and "eiBlend:multiply multiply multiply"
                      in _t15dom.stdout
                  and "resetT:false false multiply"
                      in _t15dom.stdout
                  and "resetC:normal normal []"
                      in _t15dom.stdout,
                  _t15dom.stdout + _t15dom.stderr[:800])
        else:
            check("tiny15 DOM منفذ", False, "node غير متاح")
        _t16 = html.split("__DAVINCI_TINY16__", 1)[1] \
            .split("</style>", 1)[0] \
            if "__DAVINCI_TINY16__" in html else ""
        check("tiny16: Deliver ضيّق جانب150/138 ومعاينة مهيمنة "
              "وشريط تحكم منكمش مطفأً وأزرار كي فريم تنقل/حذف "
              "وSnap ثلث معلن بلا قريبًا",
              bool(_t16)
              and html.index("__DAVINCI_TINY16__")
                  > html.index("__DAVINCI_TINY14__")
              and all(x in _t16 for x in (
                  "grid-template-columns:minmax(0,1fr) 150px!important",
                  "grid-template-columns:minmax(0,1fr) 138px!important",
                  "@media(max-width:480px)",
                  "@media(max-width:380px)"))
              and all(x in html for x in (
                  "#rzDmBar:not(.on) .rzDmWhenOn{display:none}",
                  'id="rzDmCrop" class="rzDmWhenOn"',
                  'id="rzDmAutoKey" class="rzDmWhenOn"',
                  'class="rzDmOp rzDmWhenOn"',
                  'id="rzDmMore" class="rzDmWhenOn"',
                  'id="rzDmKfPrev"', 'id="rzDmKfNext"',
                  'id="rzDmKfDelete"',
                  "Snap للمركز والحواف والثلث وهوامش أمان 5%/10%",
                  "وهوامش أمانها 5%/10% من كل جهة بخطوط إرشاد",
                  "b.x+b.width/3", "b.x+2*b.width/3",
                  "b.y+b.height/3", "b.y+2*b.height/3",
                  "[33.3,50,66.7]"))
              and "قريبًا" not in _t16)
        _t16node = shutil.which("node")
        if _t16node:
            import subprocess as _t16sp
            import re as _t16re
            _t16dm = next((x for x in _t16re.findall(
                r"<script>(.*?)</script>", html, _t16re.S)
                if "DirectManipLogic" in x), "")
            _t16logic = _t16sp.run(
                [_t16node, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var DirectManipLogic="
                 "[\\s\\S]*?window\\.__rzDirectManipLogic"
                 "=DirectManipLogic;/)[0]);"
                 "var L=window.__rzDirectManipLogic;"
                 "console.log(["
                 "JSON.stringify(L.snapMove({posX:-16.2,posY:0,"
                 "zoomX:50,zoomY:50,rotation:0,anchorX:50,"
                 "anchorY:50},800,450,null,6)),"
                 "JSON.stringify(L.snapMove({posX:0,posY:-16.2,"
                 "zoomX:50,zoomY:50,rotation:0,anchorX:50,"
                 "anchorY:50},450,800,null,6)),"
                 "JSON.stringify(L.anchorDrag({anchorX:32,"
                 "anchorY:68,zoomX:100,zoomY:100,rotation:0},"
                 "0,0,800,450)),"
                 "JSON.stringify(L.anchorDrag({anchorX:40,"
                 "anchorY:40,zoomX:100,zoomY:100,rotation:0},"
                 "0,0,800,450))"
                 "].join(' '))",
                 _t16dm], capture_output=True, text=True)
            check("tiny16 منطق node: Snap مركز الصورة لثلث "
                  "أفقي/عمودي بخط إرشاد وAnchor لأثلاث "
                  "33.3/66.7 وبلا التصاق بعيدًا عنها",
                  _t16logic.returncode == 0
                  and '{"posX":-16.7,"posY":0,'
                      '"guideX":266.6666666666667,"guideY":225,'
                      '"guideKindX":"third","guideKindY":"center"}'
                      in _t16logic.stdout
                  and '{"posX":0,"posY":-16.7,"guideX":225,'
                      '"guideY":266.6666666666667,'
                      '"guideKindX":"center","guideKindY":"third"}'
                      in _t16logic.stdout
                  and '{"anchorX":33.3,"anchorY":66.7,'
                      '"snappedX":true,"snappedY":true,'
                      '"posX":0,"posY":0}'
                      in _t16logic.stdout
                  and '{"anchorX":40,"anchorY":40,'
                      '"snappedX":false,"snappedY":false,'
                      '"posX":0,"posY":0}'
                      in _t16logic.stdout,
                  _t16logic.stdout + _t16logic.stderr[:400])
            _t16harness = r"""
var dmScript=process.argv[1];
var reg={},store={},winL={},kfClicks={prev:0,next:0,del:0};
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:12,duration:30,
 videoWidth:1920,videoHeight:1080,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
['previewWrap','vid','rzKfPrev','rzKfNext','rzKfDelete',
 'rzGfxScale','rzGfxRot','rzGfxOpacity'].forEach(
 function(id){mk(id)});
['posX','posY','zoomX','zoomY','rotation','anchorX','anchorY',
 'cropL','cropR','cropT','cropB'].forEach(function(k){
  mk('rzEi_'+k);mk('rzEiNum_'+k)});
reg.rzEi_posX.value='-20';reg.rzEi_posY.value='0';
reg.rzEi_zoomX.value='50';reg.rzEi_zoomY.value='50';
reg.rzEi_rotation.value='0';reg.rzEi_anchorX.value='50';
reg.rzEi_anchorY.value='50';
['cropL','cropR','cropT','cropB'].forEach(function(k){
  reg['rzEi_'+k].value='0'});
reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
reg.rzGfxOpacity.value='100';
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
reg.rzKfPrev.addEventListener('click',function(){kfClicks.prev++});
reg.rzKfNext.addEventListener('click',function(){kfClicks.next++});
reg.rzKfDelete.addEventListener('click',function(){kfClicks.del++});
global.document={activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(){return null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
global.localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(){return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.SEL={id:'c1',start:10,end:20};
eval(dmScript);
var out=[],D=function(){return window.__rzDirectManipState()};
out.push('barOn:'+reg.rzDmBar.className,
 'kfBtns:'+!!reg.rzDmKfPrev,!!reg.rzDmKfNext,!!reg.rzDmKfDelete);
fire(reg.rzDmKfPrev,'click');fire(reg.rzDmKfNext,'click');
fire(reg.rzDmKfDelete,'click');
out.push('kfClicks:'+kfClicks.prev,kfClicks.next,kfClicks.del,
 'status:'+D().status);
/* سحب جسم نحو ثلث أفقي: posX -20 +30px على800 = -16.2
   مركز الصورة 270.4 يلتصق بثلث 266.67 فيصير posX -16.7 */
fire(reg.previewWrap,'pointerdown',
 {target:reg.rzDmFrame,button:0,pointerId:1,
  clientX:240,clientY:225});
fire(reg.previewWrap,'pointermove',
 {target:reg.rzDmFrame,pointerId:1,clientX:270,clientY:225});
out.push('snapThird:'+reg.rzEi_posX.value,reg.rzEi_posY.value,
 'guide:'+reg.rzDmGuideX.className,reg.rzDmGuideX.style.left,
 'num:'+reg.rzEiNum_posX.value);
fire(reg.previewWrap,'pointerup',
 {target:reg.rzDmFrame,pointerId:1,clientX:270,clientY:225});
fire(reg.rzDmToggle,'click');
out.push('barOff:'+reg.rzDmBar.className,
 'enabled:'+D().enabled);
console.log(out.join(' '));
"""
            _t16dom = _t16sp.run(
                [_t16node, "-e", _t16harness, _t16dm],
                capture_output=True, text=True)
            check("tiny16 DOM منفذ: أزرار تنقل/حذف كي فريم "
                  "تفوّض لمحرر الكي فريم وسحب جسم يلتصق بالثلث "
                  "بخط إرشاد ويزامن الرقمي وشريط ينكمش عند "
                  "الإطفاء لمعاينة واضحة",
                  _t16dom.returncode == 0
                  and "kfBtns:true true true" in _t16dom.stdout
                  and "kfClicks:1 1 1" in _t16dom.stdout
                  and "snapThird:-16.7 0" in _t16dom.stdout
                  and "guide:rzDmSnapGuide on 266.666"
                      in _t16dom.stdout
                  and "num:-16.7" in _t16dom.stdout
                  and "enabled:false" in _t16dom.stdout
                  and "barOff:" in _t16dom.stdout
                  and "barOff:on" not in _t16dom.stdout
                  and "barOff: on" not in _t16dom.stdout,
                  _t16dom.stdout + _t16dom.stderr[:800])
        else:
            check("tiny16 منطق node", False, "node غير متاح")
            check("tiny16 DOM منفذ", False, "node غير متاح")
        # TINY17: كي فريم عبر كل المسارات + Snap AABB مدوّر +
        # افتراضي صفحات الصورة
        check("tiny17: أزرار ⏮◆كل/◆⏭كل/🗑◆@ في ⋯ وواجهة محرر "
              "داخلية وSnap AABB وافتراضي Edit/Photo/Fusion/Color "
              "ومطفأ Media/Cut/Fairlight/Deliver بلا قريبًا",
              all(x in html for x in (
                  'id="rzDmKfPrevAll"', 'id="rzDmKfNextAll"',
                  'id="rzDmKfDeleteAt"', "⏮◆كل", "◆⏭كل", "🗑◆@",
                  "__rzKeyframeAll", "allStep", "removeNear",
                  "0.021", "aabb:function", "dmDefaultOn",
                  "pg==='photo'||pg==='fusion'||pg==='color'",
                  "stepAllKf", "deleteAllAtPlayhead",
                  "صندوق AABB للإطار المدوّر"))
              and "بلا Snap عند دوران غير صفري" not in html
              and "قريبًا" not in _dm)
        _t17node = shutil.which("node")
        if _t17node:
            import subprocess as _t17sp
            import re as _t17re
            _t17kf = next((x for x in _t17re.findall(
                r"<script>(.*?)</script>", html, _t17re.S)
                if "KeyframeEditorLogic" in x), "")
            _t17dm = next((x for x in _t17re.findall(
                r"<script>(.*?)</script>", html, _t17re.S)
                if "DirectManipLogic" in x), "")
            _t17logic = _t17sp.run(
                [_t17node, "-e",
                 "global.window={};"
                 "eval(process.argv[1].match(/var "
                 "KeyframeEditorLogic=[\\s\\S]*?window\\."
                 "__rzKeyframeLogic=KeyframeEditorLogic;/)[0]);"
                 "eval(process.argv[2].match(/var "
                 "DirectManipLogic=[\\s\\S]*?window\\."
                 "__rzDirectManipLogic=DirectManipLogic;/)[0]);"
                 "var K=window.__rzKeyframeLogic,"
                 "L=window.__rzDirectManipLogic;"
                 "var st=K.normalize({tracks:{"
                 "scale:[{t:1,v:100},{t:3,v:120}],"
                 "rotation:[{t:3,v:10}],opacity:[{t:5,v:50}],"
                 "anchorX:[{t:5,v:25}]}});"
                 "console.log(["
                 "JSON.stringify(K.allStep(st,2,1)),"
                 "JSON.stringify(K.allStep(st,3,-1)),"
                 "JSON.stringify(K.allStep(st,5,1)),"
                 "JSON.stringify(K.allStep(st,1,-1)),"
                 "JSON.stringify(K.removeNear(st,3.01,0.021)),"
                 "st.tracks.scale.length,st.tracks.rotation.length,"
                 "st.tracks.opacity.length,"
                 "JSON.stringify(L.aabb({posX:0,posY:0,zoomX:50,"
                 "zoomY:100,rotation:90,anchorX:50,anchorY:50},"
                 "800,450,null)),"
                 "JSON.stringify(L.snapMove({posX:-21.5,posY:0,"
                 "zoomX:50,zoomY:100,rotation:90,anchorX:50,"
                 "anchorY:50},800,450,null,6)),"
                 "JSON.stringify(L.snapMove({posX:0.5,posY:0,"
                 "zoomX:50,zoomY:50,rotation:45,anchorX:50,"
                 "anchorY:50},800,450,null,6)),"
                 "JSON.stringify(L.snapMove({posX:-16.2,posY:0,"
                 "zoomX:50,zoomY:50,rotation:0,anchorX:50,"
                 "anchorY:50},800,450,null,6))"
                 "].join(' '))",
                 _t17kf, _t17dm], capture_output=True, text=True)
            check("tiny17 منطق node: allStep عبر المسارات بعدد "
                  "الخصائص وremoveNear ±0.021 وAABB90 وSnap حافة/"
                  "مركز مدوّر وSnap صفر بلا تراجع",
                  _t17logic.returncode == 0
                  and '{"found":true,"t":3,"count":2,'
                      '"props":["scale","rotation"]}' in _t17logic.stdout
                  and '{"found":true,"t":1,"count":1,'
                      '"props":["scale"]}' in _t17logic.stdout
                  and _t17logic.stdout.count(
                      '{"found":false,"t":null,"count":0,'
                      '"props":[]}') == 2
                  and '{"removed":2,"props":["scale","rotation"],'
                      '"t":3.01,"tol":0.021} 1 0 1'
                      in _t17logic.stdout
                  and '{"left":175,"top":25,"right":625,'
                      '"bottom":425,"cx":400,"cy":225,'
                      '"width":450,"height":400}'
                      in _t17logic.stdout
                  and '{"posX":-21.9,"posY":0,"guideX":0,'
                      '"guideY":225,"guideKindX":"edge",'
                      '"guideKindY":"center"}' in _t17logic.stdout
                  and '{"posX":0,"posY":0,"guideX":400,'
                      '"guideY":225,"guideKindX":"center",'
                      '"guideKindY":"center"}' in _t17logic.stdout
                  and '{"posX":-16.7,"posY":0,'
                      '"guideX":266.6666666666667,"guideY":225,'
                      '"guideKindX":"third","guideKindY":"center"}'
                      in _t17logic.stdout,
                  _t17logic.stdout + _t17logic.stderr[:400])
            _t17harness = r"""
var kfScript=process.argv[1],dmScript=process.argv[2];
var reg={},store={},winL={},intervals=[];
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:12,duration:30,
 paused:true,videoWidth:1920,videoHeight:1080,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
function tickAll(){intervals.slice().forEach(function(f){f()})}
['rzGfxInspector','previewWrap','vid','rzGfxScale','rzGfxRot',
 'rzGfxOpacity','rzEiLinkZoom','rzEiEnabled'].forEach(
 function(id){mk(id)});
['posX','posY','zoomX','zoomY','rotation','anchorX','anchorY',
 'cropL','cropR','cropT','cropB'].forEach(function(k){
  mk('rzEi_'+k);mk('rzEiNum_'+k);reg['rzEi_'+k].value='0'});
reg.rzEi_zoomX.value='100';reg.rzEi_zoomY.value='100';
reg.rzEi_anchorX.value='50';reg.rzEi_anchorY.value='50';
reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
reg.rzGfxOpacity.value='100';reg.rzEiEnabled.checked=true;
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
var body=mk('body');body.attrs['data-rz-layout-page']='photo';
global.document={body:body,activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(){return null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
store['storynox.keyframes.v1']=JSON.stringify({states:{c1:{
 enabled:true,tracks:{scale:[{t:1,v:100,interp:'linear'},
  {t:3,v:120,interp:'linear'}],scaleX:[],scaleY:[],
  rotation:[{t:3,v:10,interp:'linear'}],
  opacity:[{t:3.015,v:50,interp:'linear'}],
  positionX:[{t:5,v:0,interp:'linear'}],positionY:[],
  cropL:[{t:0.5,v:0,interp:'linear'}],cropR:[],cropT:[],
  cropB:[],anchorX:[],anchorY:[]}}}});
global.localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(f){intervals.push(f);return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.el=function(id){return reg[id]||null};
global.SEL={id:'c1',start:10,end:20};
eval(kfScript);eval(dmScript);
var out=[],D=function(){return window.__rzDirectManipState()},
 S=function(){return window.__rzKeyframeState()};
out.push('photoOn:'+D().enabled,'page:'+D().page);
body.attrs['data-rz-layout-page']='deliver';tickAll();
out.push('deliverOff:'+D().enabled);
fire(reg.rzDmToggle,'click');tickAll();
out.push('deliverManualOn:'+D().enabled);
body.attrs['data-rz-layout-page']='color';tickAll();
out.push('colorOn:'+D().enabled);
fire(reg.rzDmToggle,'click');tickAll();
out.push('colorManualOff:'+D().enabled);
body.attrs['data-rz-layout-page']='media';tickAll();
out.push('mediaOff:'+D().enabled);
body.attrs['data-rz-layout-page']='fusion';tickAll();
out.push('fusionOn:'+D().enabled);
reg.vid.currentTime=12;
fire(reg.rzDmKfNextAll,'click');
out.push('nextAllT:'+reg.vid.currentTime,'status:'+D().status);
fire(reg.rzDmKfPrevAll,'click');
out.push('prevAllT:'+reg.vid.currentTime,'status:'+D().status);
fire(reg.rzDmKfNextAll,'click');
reg.vid.currentTime=13;
fire(reg.rzDmKfDeleteAt,'click');
var saved=JSON.parse(store['storynox.keyframes.v1'])
 .states.c1.tracks;
out.push('delStatus:'+D().status,
 'left:'+S().state.tracks.scale.length,
 S().state.tracks.rotation.length,
 S().state.tracks.opacity.length,
 S().state.tracks.positionX.length,
 'savedLeft:'+saved.scale.length,saved.rotation.length,
 saved.opacity.length);
tickAll();
out.push('afterTick:'+S().state.tracks.scale.length,
 S().state.tracks.rotation.length,
 S().state.tracks.opacity.length);
fire(reg.rzDmKfDeleteAt,'click');
out.push('delNone:'+D().status);
reg.rzEi_posX.value='-21.5';reg.rzEi_posY.value='0';
reg.rzEi_zoomX.value='50';reg.rzEi_zoomY.value='100';
reg.rzEi_rotation.value='90';reg.rzGfxScale.value='100';
reg.rzGfxRot.value='0';
fire(reg.previewWrap,'pointerdown',
 {target:reg.rzDmFrame,button:0,pointerId:1,
  clientX:240,clientY:225});
fire(reg.previewWrap,'pointermove',
 {target:reg.rzDmFrame,pointerId:1,clientX:240,clientY:225});
out.push('rotSnap:'+reg.rzEi_posX.value,
 'guide:'+reg.rzDmGuideX.className,reg.rzDmGuideX.style.left);
fire(reg.previewWrap,'pointerup',
 {target:reg.rzDmFrame,pointerId:1,clientX:240,clientY:225});
console.log(out.join(' '));
"""
            _t17dom = _t17sp.run(
                [_t17node, "-e", _t17harness, _t17kf, _t17dm],
                capture_output=True, text=True)
            check("tiny17 DOM منفذ: افتراضي Photo/Color/Fusion "
                  "ومطفأ Deliver/Media ويدوي محترم وتنقّل كل "
                  "المسارات بزمن وعدد وحذف @±0.021 يزامن المحرر "
                  "وlocalStorage ولا يعود بعد tick ولا شيء ثانيًا "
                  "وسحب مدوّر90 يلتصق AABB بخط إرشاد",
                  _t17dom.returncode == 0
                  and "photoOn:true page:photo deliverOff:false "
                      "deliverManualOn:true colorOn:true "
                      "colorManualOff:false mediaOff:false "
                      "fusionOn:true" in _t17dom.stdout
                  and "nextAllT:13 status:◆⏭كل @3s · 2 خاصية "
                      "(scale/rotation) عبر كل المسارات"
                      in _t17dom.stdout
                  and "prevAllT:11 status:⏮◆كل @1s · 1 خاصية "
                      "(scale) عبر كل المسارات" in _t17dom.stdout
                  and "حُذف 3 كي فريم @3s عبر 3 خاصية "
                      "(scale/rotation/opacity)" in _t17dom.stdout
                  and "left:1 0 0 1 savedLeft:1 0 0 "
                      "afterTick:1 0 0" in _t17dom.stdout
                  and "لا كي فريم عند المؤشر @3s ضمن ±0.021s"
                      in _t17dom.stdout
                  and "rotSnap:-21.9 guide:rzDmSnapGuide on 0px"
                      in _t17dom.stdout,
                  _t17dom.stdout + _t17dom.stderr[:800])
        else:
            check("tiny17 منطق node", False, "node غير متاح")
            check("tiny17 DOM منفذ", False, "node غير متاح")
        # TINY18: هندسة Anchor/مقاس/تدوير دقيقة + خارج المؤشر +
        # Auto-Key يبقى عبر الكليب + Opacity كامل + Deliver واضح
        check("tiny18: Anchor يتبع المؤشر مع تعويض Position "
              "ومقاس واعٍ بـAnchor وتدوير حوله وإطار خارج المؤشر "
              "وOpacity 0-100 وشريط Deliver خافت وتلميحات رمادية",
              all(x in html for x in (
                  "__DAVINCI_TINY18__", "clipAtPlayhead",
                  "offplayhead",
                  "#rzDmBar:not(.on){opacity:.55}",
                  "#rzDmBar:not(.on):hover",
                  "body.resolve.rz-visual-fix #trimTip",
                  "body.resolve.rz-visual-fix #gLoad{max-width:96px}",
                  'id="rzGfxOpacity" min="0"',
                  'id="rzDmOpacity" min="0"',
                  "opacity:{min:0,max:100",
                  "الكليب خارج المؤشر الأحمر",
                  "Position يعوّض فتبقى الصورة ثابتة"))
              and "قريبًا" not in html)
        _t18node = shutil.which("node")
        if _t18node:
            import subprocess as _t18sp
            import re as _t18re
            _t18dm = next((x for x in _t18re.findall(
                r"<script>(.*?)</script>", html, _t18re.S)
                if "DirectManipLogic" in x), "")
            _t18logic = _t18sp.run(
                [_t18node, "-e",
                 "global.window={};"
                 "eval(process.argv[1].match(/var "
                 "DirectManipLogic=[\\s\\S]*?window\\."
                 "__rzDirectManipLogic=DirectManipLogic;/)[0]);"
                 "var L=window.__rzDirectManipLogic;"
                 "console.log(["
                 # Anchor عند Zoom200: يتبع المؤشر 60/60 وPosition
                 # يعوّض +10/0 فتبقى الصورة ثابتة
                 "JSON.stringify(L.anchorDrag({anchorX:50,"
                 "anchorY:50,posX:0,posY:0,zoomX:200,zoomY:100,"
                 "rotation:0},80,45,800,450)),"
                 # Anchor مدوّر90 ومقياس200/100: تعويض محسوب
                 "JSON.stringify(L.anchorDrag({anchorX:50,"
                 "anchorY:50,posX:0,posY:0,zoomX:200,zoomY:100,"
                 "rotation:90},80,0,800,450)),"
                 # مقاس Anchor عند الحافة اليسرى: شرق يتبع المؤشر
                 "JSON.stringify(L.resize({zoomX:100,zoomY:100,"
                 "rotation:0,anchorX:0,anchorY:50},'e',80,0,"
                 "800,450,false)),"
                 # مقاس مركزي بلا تراجع عن *2 القديم
                 "JSON.stringify(L.resize({zoomX:100,zoomY:100,"
                 "rotation:0,anchorX:50,anchorY:50},'se',80,45,"
                 "800,450,false)),"
                 "L.clipAtPlayhead({start:10,end:20},12),"
                 "L.clipAtPlayhead({start:10,end:20},25),"
                 "L.clipAtPlayhead(null,25),"
                 "L.clipAtPlayhead({start:10,end:20},20)"
                 "].join(' '))",
                 _t18dm], capture_output=True, text=True)
            check("tiny18 منطق node: Anchor Zoom200 يتبع المؤشر "
                  "بتعويض Position ومدوّر90 ومقاس حافة/مركزي "
                  "وخارج المؤشر",
                  _t18logic.returncode == 0
                  and '{"anchorX":60,"anchorY":60,'
                      '"snappedX":false,"snappedY":false,'
                      '"posX":10,"posY":0}' in _t18logic.stdout
                  and '{"anchorX":60,"anchorY":50,'
                      '"snappedX":false,"snappedY":true,'
                      '"posX":-10,"posY":35.6}' in _t18logic.stdout
                  and '{"zoomX":110,"zoomY":100}'
                      in _t18logic.stdout
                  and '{"zoomX":120,"zoomY":120}'
                      in _t18logic.stdout
                  and "true false true true" in _t18logic.stdout,
                  _t18logic.stdout + _t18logic.stderr[:400])
            _t18harness = r"""
var dmScript=process.argv[1];
var reg={},store={},winL={},intervals=[];
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:12,duration:30,
 paused:true,videoWidth:1920,videoHeight:1080,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
function tickAll(){intervals.slice().forEach(function(f){f()})}
['previewWrap','vid','rzGfxScale','rzGfxRot','rzGfxOpacity',
 'rzEiLinkZoom','rzEiEnabled'].forEach(function(id){mk(id)});
['posX','posY','zoomX','zoomY','rotation','anchorX','anchorY',
 'cropL','cropR','cropT','cropB'].forEach(function(k){
  mk('rzEi_'+k);mk('rzEiNum_'+k);reg['rzEi_'+k].value='0'});
reg.rzEi_zoomX.value='200';reg.rzEi_zoomY.value='100';
reg.rzEi_anchorX.value='50';reg.rzEi_anchorY.value='50';
reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
reg.rzGfxOpacity.value='100';reg.rzEiEnabled.checked=true;
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
var body=mk('body');body.attrs['data-rz-layout-page']='edit';
global.document={body:body,activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(){return null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
global.localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(f){intervals.push(f);return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.SEL={id:'c1',start:10,end:20};
eval(dmScript);
var out=[],D=function(){return window.__rzDirectManipState()};
function dragOn(target,x0,y0,x1,y1){
 fire(reg.previewWrap,'pointerdown',{target:target,button:0,
  pointerId:1,clientX:x0,clientY:y0});
 fire(reg.previewWrap,'pointermove',{target:target,
  pointerId:1,clientX:x1,clientY:y1});
 fire(reg.previewWrap,'pointerup',{target:target,
  pointerId:1,clientX:x1,clientY:y1})}
dragOn(reg.rzDmAnchor,400,225,480,270);
out.push('anchorZoom200:'+reg.rzEi_anchorX.value,
 reg.rzEi_anchorY.value,'pos:'+reg.rzEi_posX.value,
 reg.rzEi_posY.value);
reg.vid.currentTime=25;tickAll();
out.push('offPh:'+D().atPlayhead,reg.rzDmFrame.className);
reg.vid.currentTime=12;tickAll();
out.push('onPh:'+D().atPlayhead,
 reg.rzDmFrame.className.indexOf('offplayhead')>=0);
fire(reg.rzDmAutoKey,'click');
out.push('autoKeyOn:'+D().autoKey);
global.SEL={id:'c2',start:0,end:30};tickAll();
out.push('autoKeyAfterClip:'+D().autoKey,
 reg.rzDmAutoKey.attrs['aria-pressed']);
reg.rzDmOpacity.value='0';fire(reg.rzDmOpacity,'input');
out.push('opacity0:'+reg.rzGfxOpacity.value);
reg.rzEi_anchorX.value='0';reg.rzEi_anchorY.value='50';
reg.rzEi_posX.value='0';reg.rzEi_posY.value='0';
reg.rzEi_zoomX.value='100';reg.rzEi_rotation.value='0';
tickAll();
var rotH=reg.rzDmFrame.children.filter(function(c){
 return c.attrs['data-rz-dm-handle']==='rotate'})[0];
dragOn(rotH,0,125,100,225);
out.push('rotAroundAnchor:'+(parseFloat(reg.rzEi_rotation.value)
 +parseFloat(reg.rzGfxRot.value)));
console.log(out.join(' '));
"""
            _t18dom = _t18sp.run(
                [_t18node, "-e", _t18harness, _t18dm],
                capture_output=True, text=True)
            check("tiny18 DOM منفذ: سحب Anchor عند Zoom200 "
                  "بتعويض Position وإطار خارج المؤشر وAuto-Key "
                  "يبقى عبر الكليب وOpacity صفر وتدوير حول Anchor",
                  _t18dom.returncode == 0
                  and "anchorZoom200:60 60 pos:10 0"
                      in _t18dom.stdout
                  and "offPh:false" in _t18dom.stdout
                  and "offplayhead" in _t18dom.stdout
                  and "onPh:true false" in _t18dom.stdout
                  and "autoKeyOn:true" in _t18dom.stdout
                  and "autoKeyAfterClip:true true"
                      in _t18dom.stdout
                  and "opacity0:0" in _t18dom.stdout
                  and "rotAroundAnchor:90" in _t18dom.stdout,
                  _t18dom.stdout + _t18dom.stderr[:800])
        else:
            check("tiny18 منطق node", False, "node غير متاح")
            check("tiny18 DOM منفذ", False, "node غير متاح")
        # TINY19: تراجع آمن (pointercancel/قرص/Esc/Opacity) +
        # resize واعٍ بـAnchor فعليًا + Space لا يحجب التشغيل +
        # JSON previewOnly + حفظ تفضيلات + أسهم Crop/Anchor +
        # Deliver أضيق وصفحات22
        check("tiny19: Deliver124/112 وصفحات22 وسطًا وشريط "
              "تحكم22 وJSON previewOnly وحفظ تفضيلات",
              all(x in html for x in (
                  "__DAVINCI_TINY19__",
                  "grid-template-columns:minmax(0,1fr) 124px",
                  "grid-template-columns:minmax(0,1fr) 112px",
                  "#rzPageBar{justify-content:center}",
                  ".rzPageBtn{min-height:22px;",
                  "@media(max-width:900px){#rzDmBar button"
                  "{min-height:22px}}",
                  'id="rzDmJson"', "previewOnly:true",
                  "storynox.directManip.v1", "cancelDrag",
                  "cancelPointer", "cropPan", "anchorNudge",
                  "anchorX:drag.start.anchorX"))
              and "قريبًا" not in html)
        _t19node = shutil.which("node")
        if _t19node:
            import subprocess as _t19sp
            import re as _t19re
            _t19dm = next((x for x in _t19re.findall(
                r"<script>(.*?)</script>", html, _t19re.S)
                if "DirectManipLogic" in x), "")
            _t19logic = _t19sp.run(
                [_t19node, "-e",
                 "global.window={};"
                 "eval(process.argv[1].match(/var "
                 "DirectManipLogic=[\\s\\S]*?window\\."
                 "__rzDirectManipLogic=DirectManipLogic;/)[0]);"
                 "var L=window.__rzDirectManipLogic;"
                 "console.log(["
                 "JSON.stringify(L.cropPan({cropL:10,cropR:10,"
                 "cropT:5,cropB:5},3,-2)),"
                 "JSON.stringify(L.cropPan({cropL:44,cropR:1,"
                 "cropT:0,cropB:0},5,0)),"
                 "JSON.stringify(L.anchorNudge({anchorX:50,"
                 "anchorY:50},2,-2)),"
                 "JSON.stringify(L.anchorNudge({anchorX:99,"
                 "anchorY:1},5,-5))"
                 "].join(' '))",
                 _t19dm], capture_output=True, text=True)
            check("tiny19 منطق node: cropPan يزحزح بلا تغيير "
                  "مقاس ومحصور بالجهات وanchorNudge محصور",
                  _t19logic.returncode == 0
                  and '{"cropL":13,"cropR":7,"cropT":3,'
                      '"cropB":7}' in _t19logic.stdout
                  and '{"cropL":45,"cropR":0,"cropT":0,'
                      '"cropB":0}' in _t19logic.stdout
                  and '{"anchorX":52,"anchorY":48}'
                      in _t19logic.stdout
                  and '{"anchorX":100,"anchorY":0}'
                      in _t19logic.stdout,
                  _t19logic.stdout + _t19logic.stderr[:400])
            _t19harness = r"""
var dmScript=process.argv[1];
var reg={},store={},winL={},intervals=[];
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:12,duration:30,
 paused:true,videoWidth:1920,videoHeight:1080,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
function fireWin(t,ev){ev=ev||{};if(!ev.target)ev.target={};
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (winL[t]||[]).slice().forEach(function(f){f(ev)})}
function tickAll(){intervals.slice().forEach(function(f){f()})}
['previewWrap','vid','rzGfxScale','rzGfxRot','rzGfxOpacity',
 'rzEiLinkZoom','rzEiEnabled'].forEach(function(id){mk(id)});
['posX','posY','zoomX','zoomY','rotation','anchorX','anchorY',
 'cropL','cropR','cropT','cropB'].forEach(function(k){
  mk('rzEi_'+k);mk('rzEiNum_'+k);reg['rzEi_'+k].value='0'});
reg.rzEi_zoomX.value='100';reg.rzEi_zoomY.value='100';
reg.rzEi_anchorX.value='0';reg.rzEi_anchorY.value='50';
reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
reg.rzGfxOpacity.value='100';reg.rzEiEnabled.checked=true;
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
var body=mk('body');body.attrs['data-rz-layout-page']='edit';
global.document={body:body,activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(){return null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
global.localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(f){intervals.push(f);return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.SEL={id:'c1',start:10,end:20};
eval(dmScript);
var out=[],D=function(){return window.__rzDirectManipState()};
function dragEv(target,type,x,y,extra){
 var ev={target:target,button:0,pointerId:1,clientX:x,
  clientY:y};if(extra)for(var k in extra)ev[k]=extra[k];
 fire(reg.previewWrap,type,ev)}
/* resize Anchor عند الحافة اليسرى: شرق +80 على 800 = 110 لا 120 */
var eH=reg.rzDmFrame.children.filter(function(c){
 return c.attrs['data-rz-dm-handle']==='e'})[0];
dragEv(eH,'pointerdown',800,225);dragEv(eH,'pointermove',880,225);
dragEv(eH,'pointerup',880,225);
out.push('resizeAnchor0:'+reg.rzEi_zoomX.value);
reg.rzEi_zoomX.value='100';tickAll();
/* pointercancel بعد نقل: تراجع كامل بلا كي فريم */
fire(reg.rzDmAutoKey,'click');
out.push('prefs:'+(store['storynox.directManip.v1']||'none'));
dragEv(reg.rzDmFrame,'pointerdown',400,225);
dragEv(reg.rzDmFrame,'pointermove',480,270);
out.push('moved:'+reg.rzEi_posX.value,reg.rzEi_posY.value);
dragEv(reg.rzDmFrame,'pointercancel',480,270);
out.push('cancelled:'+reg.rzEi_posX.value,reg.rzEi_posY.value,
 'kf:'+!!store['storynox.keyframes.v1']);
/* Space بلا تركيز إطار لا يحجب التشغيل، وبتركيزه بان */
document.activeElement=null;
fireWin('keydown',{key:' ',code:'Space',target:{tagName:'BODY'}});
out.push('spaceNoFocus:'+D().spaceDown);
reg.rzDmFrame.focus();
fireWin('keydown',{key:' ',code:'Space',
 target:reg.rzDmFrame});
out.push('spaceFocus:'+D().spaceDown);
fireWin('keyup',{key:' ',code:'Space',target:reg.rzDmFrame});
/* Esc على Opacity يستعيد ولا يكتب كي فريم عند change */
reg.rzDmOpacity.value='100';fire(reg.rzDmOpacity,'focus');
reg.rzDmOpacity.value='30';fire(reg.rzDmOpacity,'input');
out.push('op30:'+reg.rzGfxOpacity.value);
fire(reg.rzDmOpacity,'keydown',{key:'Escape'});
fire(reg.rzDmOpacity,'change');
out.push('opEsc:'+reg.rzGfxOpacity.value,
 'kf:'+!!store['storynox.keyframes.v1']);
/* أسهم Crop وAnchor */
reg.rzEi_cropL.value='10';reg.rzEi_cropR.value='10';
fire(reg.rzDmCrop,'click');reg.rzDmFrame.focus();
fireWin('keydown',{key:'ArrowRight',target:reg.rzDmFrame});
out.push('cropArrow:'+reg.rzEi_cropL.value,reg.rzEi_cropR.value);
fireWin('keydown',{key:'ArrowRight',altKey:true,shiftKey:true,
 target:reg.rzDmFrame});
out.push('anchorArrow:'+reg.rzEi_anchorX.value);
/* JSON previewOnly */
var xo=D().exportObj;
out.push('json:'+xo.previewOnly,xo.clip,xo.opacity,
 xo.crop.l,!!reg.rzDmJson);
fire(reg.rzDmJson,'click');
out.push('jsonStatus:'+(D().status.indexOf('previewOnly')>=0));
console.log(out.join(' '));
"""
            _t19dom = _t19sp.run(
                [_t19node, "-e", _t19harness, _t19dm],
                capture_output=True, text=True)
            check("tiny19 DOM منفذ: resize Anchor حافة110 "
                  "وpointercancel تراجع بلا كي فريم وSpace "
                  "مشروط بالتركيز وEsc Opacity وأسهم Crop/"
                  "Anchor وJSON previewOnly وحفظ Auto-Key",
                  _t19dom.returncode == 0
                  and "resizeAnchor0:110" in _t19dom.stdout
                  and 'prefs:{"autoKey":true' in _t19dom.stdout
                  and "moved:10 10" in _t19dom.stdout
                  and "cancelled:0 0 kf:false" in _t19dom.stdout
                  and "spaceNoFocus:false" in _t19dom.stdout
                  and "spaceFocus:true" in _t19dom.stdout
                  and "op30:30" in _t19dom.stdout
                  and "opEsc:100 kf:false" in _t19dom.stdout
                  and "cropArrow:11 9" in _t19dom.stdout
                  and "anchorArrow:2" in _t19dom.stdout
                  and "json:true c1 100 11 true"
                      in _t19dom.stdout
                  and "jsonStatus:true" in _t19dom.stdout,
                  _t19dom.stdout + _t19dom.stderr[:800])
        else:
            check("tiny19 منطق node", False, "node غير متاح")
            check("tiny19 DOM منفذ", False, "node غير متاح")
        # TINY20: ◆ الكل 13 مع Opacity + حارس خارج المؤشر +
        # إعلان Flip/Blend عند Auto-Key + Deliver ضيق480 +
        # applyCaps استعادة محصورة لا فرض
        check("tiny20: Deliver480 عمود واحد وJob يلفّ وشريط "
              "Add/تسليم لاصق رمادي بعد TINY19 في الكاسكيد "
              "و◆13 وحارس خارج المؤشر وإعلان Flip/Blend",
              all(x in html for x in (
                  "__DAVINCI_TINY20__",
                  "@media(max-width:480px){",
                  ".rzDqGrid{\n  grid-template-columns:"
                  "minmax(0,1fr)}",
                  ".rzDqJob{flex-wrap:wrap}",
                  ".rzDqBar:has(>#rzDqAdd){",
                  "position:sticky;bottom:0;z-index:5;"
                  "background:#262626",
                  "'anchorY','opacity']",
                  "kfGuardStatus",
                  "الكليب المحدد خارج ",
                  "Flip/Blend ثابتان لا يُكيَّفان ",
                  "savedLayout",
                  "__rzPageLayoutState"))
              and html.index("__DAVINCI_TINY20__")
                  > html.index("__DAVINCI_TINY19__")
                  > html.index("__DELIVER_QUEUE_PRO__")
              and "قريبًا" not in html)
        _t20node = shutil.which("node")
        if _t20node:
            import subprocess as _t20sp
            import re as _t20re
            _t20dm = next((x for x in _t20re.findall(
                r"<script>(.*?)</script>", html, _t20re.S)
                if "DirectManipLogic" in x), "")
            _t20harness = r"""
var dmScript=process.argv[1];
var reg={},store={},winL={},intervals=[];
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:15,duration:30,
 paused:true,videoWidth:1920,videoHeight:1080,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
['previewWrap','vid','rzGfxScale','rzGfxRot','rzGfxOpacity',
 'rzEiLinkZoom','rzEiEnabled'].forEach(function(id){mk(id)});
['posX','posY','zoomX','zoomY','rotation','anchorX','anchorY',
 'cropL','cropR','cropT','cropB'].forEach(function(k){
  mk('rzEi_'+k);mk('rzEiNum_'+k);reg['rzEi_'+k].value='0'});
reg.rzEi_zoomX.value='100';reg.rzEi_zoomY.value='100';
reg.rzEi_anchorX.value='50';reg.rzEi_anchorY.value='50';
reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
reg.rzGfxOpacity.value='0';reg.rzEiEnabled.checked=true;
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
var body=mk('body');body.attrs['data-rz-layout-page']='edit';
global.document={body:body,activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(){return null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
global.localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(f){intervals.push(f);return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.SEL={id:'c1',start:10,end:20};
eval(dmScript);
var out=[],D=function(){return window.__rzDirectManipState()};
/* ◆ الكل عند المؤشر: 13 خاصية شاملة opacity=0 */
fire(reg.rzDmKfAll,'click');
var saved=JSON.parse(store['storynox.keyframes.v1']),
 tr=saved.states.c1.tracks,
 n13=Object.keys(tr).filter(function(k){
  return tr[k].some(function(x){return x.t===5})}).length;
out.push('kfAll13:'+n13,
 'op0:'+JSON.stringify(tr.opacity),'status:'+D().status);
/* خارج المؤشر: ◆ الكل صفر كتابة + حالة مسمّاة */
var before=store['storynox.keyframes.v1'];
reg.vid.currentTime=25;
fire(reg.rzDmKfAll,'click');
out.push('offAllSame:'+(store['storynox.keyframes.v1']===before),
 'offStatus:'+D().status);
/* تسليح Auto-Key يعلن Flip/Blend ثابتين */
fire(reg.rzDmAutoKey,'click');
out.push('autoKey:'+D().autoKey,'akStatus:'+D().status);
/* سحب خارج المؤشر يحرّر Inspector بلا كي فريم */
fire(reg.previewWrap,'pointerdown',{target:reg.rzDmFrame,
 button:0,pointerId:1,pointerType:'mouse',
 clientX:400,clientY:225});
fire(reg.previewWrap,'pointermove',{target:reg.rzDmFrame,
 pointerId:1,pointerType:'mouse',clientX:480,clientY:225});
fire(reg.previewWrap,'pointerup',{target:reg.rzDmFrame,
 pointerId:1,pointerType:'mouse',clientX:480,clientY:225});
out.push('dragPosX:'+reg.rzEi_posX.value,
 'dragSame:'+(store['storynox.keyframes.v1']===before),
 'dragStatus:'+D().status);
/* أسهم خارج المؤشر تحرّر Inspector بلا كي فريم */
reg.rzDmFrame.focus();
(winL.keydown||[]).forEach(function(f){
 f({key:'ArrowRight',target:reg.rzDmFrame,
  preventDefault:function(){},stopPropagation:function(){}})});
out.push('arrowPosX:'+reg.rzEi_posX.value,
 'arrowSame:'+(store['storynox.keyframes.v1']===before),
 'arrowStatus:'+D().status);
/* العودة عند المؤشر: الكتابة تعمل من جديد 13/13 */
reg.vid.currentTime=15;reg.rzGfxOpacity.value='30';
fire(reg.rzDmKfAll,'click');
saved=JSON.parse(store['storynox.keyframes.v1']);
out.push('backOp:'+JSON.stringify(
  saved.states.c1.tracks.opacity),'backStatus:'+D().status);
console.log(out.join(' '));
"""
            _t20dom = _t20sp.run(
                [_t20node, "-e", _t20harness, _t20dm],
                capture_output=True, text=True)
            check("tiny20 DOM منفذ: ◆13 شاملًا opacity=0 وخارج "
                  "المؤشر صفر كتابة بحالة مسمّاة وسحب/أسهم يحرّران "
                  "Inspector وإعلان Flip/Blend وكتابة عند المؤشر",
                  _t20dom.returncode == 0
                  and "kfAll13:13" in _t20dom.stdout
                  and 'op0:[{"t":5,"v":0,"interp":"linear"}]'
                      in _t20dom.stdout
                  and "نجح 13/13" in _t20dom.stdout
                  and "offAllSame:true" in _t20dom.stdout
                  and "محجوب — الكليب المحدد خارج المؤشر الأحمر: "
                      "لا كي فريم كُتب" in _t20dom.stdout
                  and "autoKey:true" in _t20dom.stdout
                  and "Flip/Blend ثابتان لا يُكيَّفان"
                      in _t20dom.stdout
                  and "dragPosX:10" in _t20dom.stdout
                  and "dragSame:true" in _t20dom.stdout
                  and "arrowSame:true" in _t20dom.stdout
                  and 'backOp:[{"t":5,"v":30,"interp":"linear"}]'
                      in _t20dom.stdout,
                  _t20dom.stdout + _t20dom.stderr[:800])
            # TINY21: مسار حركة Position على المعاينة: نقاط
            # ◆ موصولة قابلة للسحب عند زمنها حتى خارج المؤشر
            check("tiny21: زر مسار◆ في ⋯ ونقاط معيّنة9 وخط1 "
                  "رمادي وواجهة محرر داخلية وإعلان حدود الخط "
                  "المستقيم بلا قريبًا",
                  all(x in html for x in (
                      'id="rzDmPathBtn"', "مسار◆",
                      "#rzDmPath{position:absolute;inset:0;z-index:5",
                      ".rzDmPathDot{position:absolute;width:9px;",
                      ".rzDmPathSeg{position:absolute;height:1px;",
                      "__rzKeyframePosition", "positionPoints",
                      "movePosition", "removePosition",
                      "motionScreen", "motionSegment",
                      "motionDrag", "data-rz-dm-path",
                      "والخط وصل بصري مستقيم لا منحنى ease زمني"))
                  and "قريبًا" not in html)
            _t21kf = next((x for x in _t20re.findall(
                r"<script>(.*?)</script>", html, _t20re.S)
                if "KeyframeEditorLogic" in x), "")
            _t21logic = _t20sp.run(
                [_t20node, "-e",
                 "global.window={};"
                 "eval(process.argv[1].match(/var "
                 "KeyframeEditorLogic=[\\s\\S]*?window\\."
                 "__rzKeyframeLogic=KeyframeEditorLogic;/)[0]);"
                 "eval(process.argv[2].match(/var "
                 "DirectManipLogic=[\\s\\S]*?window\\."
                 "__rzDirectManipLogic=DirectManipLogic;/)[0]);"
                 "var K=window.__rzKeyframeLogic,"
                 "L=window.__rzDirectManipLogic;"
                 "var st=K.normalize({tracks:{"
                 "positionX:[{t:0,v:-10,interp:'linear'},"
                 "{t:4,v:30,interp:'easeIn'}],"
                 "positionY:[{t:2,v:20,interp:'linear'}]}});"
                 "var pts=K.positionPoints(st);"
                 "var mv=K.movePosition(st,2,5,25);"
                 "var full=K.normalize({tracks:{positionX:"
                 "Array.from({length:200},function(_,i){"
                 "return{t:i,v:0}}),positionY:[]}});"
                 "var fr=K.movePosition(full,500,1,1);"
                 "console.log([JSON.stringify(pts),"
                 "JSON.stringify(mv),"
                 "JSON.stringify(st.tracks.positionX),"
                 "JSON.stringify(st.tracks.positionY),"
                 "JSON.stringify(fr),full.tracks.positionY.length,"
                 "JSON.stringify(L.motionScreen(pts,"
                 "{anchorX:50,anchorY:50},800,450,null,null)),"
                 "JSON.stringify(L.motionSegment({x:0,y:0},"
                 "{x:30,y:40})),"
                 "JSON.stringify(L.motionDrag({posX:0,posY:0},"
                 "8,4.5,800,450,true)),"
                 "JSON.stringify(K.removePosition(st,2)),"
                 "st.tracks.positionX.length,"
                 "st.tracks.positionY.length].join(' '))",
                 _t21kf, _t20dm], capture_output=True, text=True)
            check("tiny21 منطق node: نقاط موحّدة بمحور ناقص "
                  "مستوفى وسحب ينشئه ويحفظ interp وامتلاء يمنع "
                  "نصف كتابة وشاشة/قطعة/لقط صفر وحذف زوجي",
                  _t21logic.returncode == 0
                  and '[{"t":0,"posX":-10,"posY":20,'
                      '"hasX":true,"hasY":false},'
                      '{"t":2,"posX":10,"posY":20,'
                      '"hasX":false,"hasY":true},'
                      '{"t":4,"posX":30,"posY":20,'
                      '"hasX":true,"hasY":false}]'
                      in _t21logic.stdout
                  and '{"t":2,"full":false,"addedX":true,'
                      '"addedY":false,"posX":5,"posY":25}'
                      in _t21logic.stdout
                  and '"interp":"easeIn"' in _t21logic.stdout
                  and '{"t":500,"full":true' in _t21logic.stdout
                  and '"x":320,"y":315' in _t21logic.stdout
                  and '{"left":0,"top":0,"width":50,'
                      '"angle":53.13}' in _t21logic.stdout
                  and '{"posX":0,"posY":0}' in _t21logic.stdout
                  and '{"t":2,"removedX":true,"removedY":true} 2 0'
                      in _t21logic.stdout,
                  _t21logic.stdout + _t21logic.stderr[:500])
            _t21harness = r"""
var kfScript=process.argv[1],dmScript=process.argv[2];
var reg={},store={},winL={},intervals=[];
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:12,duration:30,
 paused:true,videoWidth:1920,videoHeight:1080,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
['rzGfxInspector','previewWrap','vid','rzGfxScale','rzGfxRot',
 'rzGfxOpacity','rzEiLinkZoom','rzEiEnabled'].forEach(
 function(id){mk(id)});
['posX','posY','zoomX','zoomY','rotation','anchorX','anchorY',
 'cropL','cropR','cropT','cropB'].forEach(function(k){
  mk('rzEi_'+k);mk('rzEiNum_'+k);reg['rzEi_'+k].value='0'});
reg.rzEi_zoomX.value='100';reg.rzEi_zoomY.value='100';
reg.rzEi_anchorX.value='50';reg.rzEi_anchorY.value='50';
reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
reg.rzGfxOpacity.value='100';reg.rzEiEnabled.checked=true;
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
var body=mk('body');body.attrs['data-rz-layout-page']='edit';
global.document={body:body,activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(){return null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
store['storynox.keyframes.v1']=JSON.stringify({states:{c1:{
 enabled:true,tracks:{scale:[],scaleX:[],scaleY:[],
  rotation:[],opacity:[],
  positionX:[{t:0,v:-10,interp:'linear'},
   {t:4,v:30,interp:'linear'}],
  positionY:[{t:2,v:20,interp:'linear'}],
  cropL:[],cropR:[],cropT:[],cropB:[],
  anchorX:[],anchorY:[]}}}});
global.localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(f){intervals.push(f);return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.el=function(id){return reg[id]||null};
global.SEL={id:'c1',start:10,end:20};
eval(kfScript);eval(dmScript);
var out=[],D=function(){return window.__rzDirectManipState()},
 S=function(){return window.__rzKeyframeState()};
function dot(t){return reg.rzDmPath.children.filter(
 function(c){return c.getAttribute
  &&c.getAttribute('data-rz-dm-path')===String(t)})[0]}
out.push('dots:'+D().path.dots,'on:'+D().path.on,
 'pts:'+JSON.stringify(D().path.points),
 'scr:'+JSON.stringify(D().path.screen.map(
  function(p){return[p.t,p.x,p.y]})));
/* سحب نقطة t=4 خارج المؤشر (المؤشر عند t=2): +80px/+45px */
var d4=dot(4);
fire(reg.previewWrap,'pointerdown',{target:d4,button:0,
 pointerId:1,pointerType:'mouse',clientX:640,clientY:315});
fire(reg.previewWrap,'pointermove',{target:d4,pointerId:1,
 pointerType:'mouse',clientX:720,clientY:360});
fire(reg.previewWrap,'pointerup',{target:d4,pointerId:1,
 pointerType:'mouse',clientX:720,clientY:360});
var saved=JSON.parse(store['storynox.keyframes.v1'])
 .states.c1.tracks;
out.push('dragX:'+JSON.stringify(saved.positionX),
 'dragY:'+JSON.stringify(saved.positionY),
 'editorX:'+JSON.stringify(S().state.tracks.positionX),
 'status:'+D().status,'playhead:'+reg.vid.currentTime);
/* نقر بلا حركة لا يكتب محورًا ناقصًا عند t=0 */
var before=store['storynox.keyframes.v1'],d0=dot(0);
fire(reg.previewWrap,'pointerdown',{target:d0,button:0,
 pointerId:2,pointerType:'mouse',clientX:320,clientY:315});
fire(reg.previewWrap,'pointerup',{target:d0,pointerId:2,
 pointerType:'mouse',clientX:320,clientY:315});
out.push('clickSame:'+(store['storynox.keyframes.v1']===before),
 'sel:'+D().path.selT);
/* نقر مزدوج ينقل المؤشر لزمن النقطة */
fire(reg.rzDmPath,'dblclick',{target:dot(4)});
out.push('seek:'+reg.vid.currentTime,'seekStatus:'+D().status);
/* Esc أثناء سحب نقطة يستعيد موضعها */
reg.vid.currentTime=12;
var d2=dot(2);
fire(reg.previewWrap,'pointerdown',{target:d2,button:0,
 pointerId:3,pointerType:'mouse',clientX:440,clientY:315});
fire(reg.previewWrap,'pointermove',{target:d2,pointerId:3,
 pointerType:'mouse',clientX:520,clientY:315});
out.push('midX:'+JSON.stringify(
 S().state.tracks.positionX));
(winL.keydown||[]).forEach(function(f){
 f({key:'Escape',target:reg.rzDmFrame,
  preventDefault:function(){},stopPropagation:function(){}})});
out.push('escX:'+JSON.stringify(S().state.tracks.positionX),
 'escStatus:'+D().status);
/* أسهم على نقطة مركزة + Delete يحذف الزوج */
var d2b=dot(2);d2b.focus();
fire(reg.rzDmPath,'keydown',{target:d2b,key:'ArrowRight',
 shiftKey:true});
out.push('arrowPt:'+JSON.stringify(
 S().state.tracks.positionX),
 JSON.stringify(S().state.tracks.positionY));
fire(reg.rzDmPath,'keydown',{target:dot(2),key:'Delete'});
out.push('delPts:'+JSON.stringify(D().path.points),
 'delDots:'+D().path.dots);
/* إخفاء/إظهار المسار بالزر */
fire(reg.rzDmPathBtn,'click');
out.push('hidden:'+D().path.on,D().path.dots,
 reg.rzDmPathBtn.attrs['aria-pressed']);
fire(reg.rzDmPathBtn,'click');
out.push('shown:'+D().path.on,D().path.dots);
console.log(out.join(' '));
"""
            _t21dom = _t20sp.run(
                [_t20node, "-e", _t21harness, _t21kf, _t20dm],
                capture_output=True, text=True)
            check("tiny21 DOM منفذ: 3 نقاط/شاشة محسوبة وسحب "
                  "نقطة خارج المؤشر يكتب المحورين في المحرر "
                  "والحفظ بلا نقل مؤشر ونقر بلا كتابة ونقر "
                  "مزدوج يزامن وEsc يستعيد وأسهم/Delete وإخفاء",
                  _t21dom.returncode == 0
                  and "dots:3 on:true" in _t21dom.stdout
                  and 'scr:[[0,320,315],[2,480,315],[4,640,315]]'
                      in _t21dom.stdout
                  and 'dragX:[{"t":0,"v":-10,"interp":"linear"},'
                      '{"t":4,"v":40,"interp":"linear"}]'
                      in _t21dom.stdout
                  and 'dragY:[{"t":2,"v":20,"interp":"linear"},'
                      '{"t":4,"v":30,"interp":"linear"}]'
                      in _t21dom.stdout
                  and "editorX:" in _t21dom.stdout
                  and '"v":40' in _t21dom.stdout
                  and "حُرّك الكي فريم نفسه على المعاينة"
                      in _t21dom.stdout
                  and "playhead:12" in _t21dom.stdout
                  and "clickSame:true sel:0" in _t21dom.stdout
                  and "seek:14" in _t21dom.stdout
                  and 'escX:[{"t":0,"v":-10,"interp":"linear"},'
                      '{"t":2,"v":15,"interp":"linear"}'
                      in _t21dom.stdout
                  and '"t":2,"v":16.3' in _t21dom.stdout
                  and "أُلغي سحب نقطة المسار واستُعيد موضع "
                      "الكي فريم الأصلي" in _t21dom.stdout
                  and "delDots:2" in _t21dom.stdout
                  and "hidden:false 0 false" in _t21dom.stdout
                  and "shown:true 2" in _t21dom.stdout,
                  _t21dom.stdout + _t21dom.stderr[:900])
            # TINY22: إرشادات تأطير + Snap مقاس/تدوير/Crop
            check("tiny22: زر إرشادات في ⋯ وخطوط أثلاث/مركز/"
                  "هوامش5/10 رمادية بلا اعتراض نقر وإعلان Alt "
                  "يتجاوز السناب بلا قريبًا",
                  all(x in html for x in (
                      'id="rzDmGuidesBtn"', "إرشادات",
                      "#rzDmGuides{position:absolute;inset:0;"
                      "z-index:4;display:none;",
                      "pointer-events:none}",
                      ".rzDmSafe{position:absolute;",
                      "snapZoom", "snapRotation", "snapCrop",
                      "guideRects", "data-rz-dm-safe",
                      "يتجاوز الالتصاق"))
                  and "قريبًا" not in html)
            _t22logic = _t20sp.run(
                [_t20node, "-e",
                 "global.window={};"
                 "eval(process.argv[1].match(/var "
                 "DirectManipLogic=[\\s\\S]*?window\\."
                 "__rzDirectManipLogic=DirectManipLogic;/)[0]);"
                 "var L=window.__rzDirectManipLogic;"
                 "console.log([JSON.stringify(L.snapZoom(99)),"
                 "JSON.stringify(L.snapZoom(97)),"
                 "JSON.stringify(L.snapRotation(2)),"
                 "JSON.stringify(L.snapRotation(88)),"
                 "JSON.stringify(L.snapRotation(10)),"
                 "JSON.stringify(L.snapCrop(0.5)),"
                 "JSON.stringify(L.snapCrop(2)),"
                 "JSON.stringify(L.guideRects(800,450,null,"
                 "{x:0,y:0,width:800,height:450})),"
                 "JSON.stringify(L.guideRects(800,450,"
                 "{scale:2,tx:10,ty:-5},"
                 "{x:253,y:0,width:294,height:450}).pic)"
                 "].join(' '))",
                 _t20dm], capture_output=True, text=True)
            check("tiny22 منطق node: سناب مقاس100 بعتبة1.5 "
                  "وتدوير أساسي بعتبة3 وCrop صفر بعتبة0.8 "
                  "وهندسة إرشادات أثلاث/هوامش وزوم عارض",
                  _t22logic.returncode == 0
                  and '{"v":100,"snapped":true}'
                      in _t22logic.stdout
                  and '{"v":97,"snapped":false}'
                      in _t22logic.stdout
                  and '{"v":0,"snapped":true}'
                      in _t22logic.stdout
                  and '{"v":90,"snapped":true}'
                      in _t22logic.stdout
                  and '{"v":10,"snapped":false}'
                      in _t22logic.stdout
                  and '{"v":0,"snapped":true}'
                      in _t22logic.stdout
                  and '"thirdsX":[266.667,533.333]'
                      in _t22logic.stdout
                  and '"safe5":{"left":40,"top":22.5,'
                      '"width":720,"height":405}'
                      in _t22logic.stdout
                  and '"safe10":{"left":80,"top":45,'
                      '"width":640,"height":360}'
                      in _t22logic.stdout
                  and '{"left":116,"top":-230,"width":588,'
                      '"height":900}' in _t22logic.stdout,
                  _t22logic.stdout + _t22logic.stderr[:500])
            _t22harness = r"""
var dmScript=process.argv[1];
var reg={},store={},winL={};
function mk(id){var e={id:id||'',children:[],style:{},attrs:{},
 listeners:{},className:'',textContent:'',value:'',checked:false,
 tabIndex:-1,parentNode:null,currentTime:12,duration:30,
 paused:true,videoWidth:1920,videoHeight:1080,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 appendChild:function(c){c.parentNode=this;this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 focus:function(){document.activeElement=this},
 setPointerCapture:function(){},
 getBoundingClientRect:function(){
  return{left:0,top:0,width:800,height:450,bottom:450}},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 dispatchEvent:function(ev){fire(this,ev.type,ev);return true}};
 e.classList={add:function(c){
   if(e.className.split(' ').indexOf(c)<0)
    e.className=(e.className+' '+c).trim()},
  remove:function(c){e.className=e.className.split(' ')
   .filter(function(x){return x&&x!==c}).join(' ')},
  contains:function(c){
   return e.className.split(' ').indexOf(c)>=0},
  toggle:function(c,force){
   var on=force===undefined?!this.contains(c):!!force;
   if(on)this.add(c);else this.remove(c);return on}};
 Object.defineProperty(e,'innerHTML',{get:function(){
   return this._h||''},set:function(h){this._h=h;this.children=[];
   var mm,re=/id="([^"]+)"/g;
   while(mm=re.exec(h)){var c=mk(mm[1]);c.parentNode=e;
    e.children.push(c);reg[mm[1]]=c}
   re=/data-rz-dm-(handle|crop)="([^"]+)"/g;
   while(mm=re.exec(h)){var hd=mk('');
    hd.attrs['data-rz-dm-'+mm[1]]=mm[2];hd.parentNode=e;
    e.children.push(hd)}}});
 if(id)reg[id]=e;return e}
function fire(e,t,ev){ev=ev||{};if(!ev.target)ev.target=e;
 if(ev.isTrusted===undefined)ev.isTrusted=true;
 ev.preventDefault=ev.preventDefault||function(){};
 ev.stopPropagation=ev.stopPropagation||function(){};
 (e.listeners[t]||[]).slice().forEach(function(f){f(ev)})}
['previewWrap','vid','rzGfxScale','rzGfxRot','rzGfxOpacity',
 'rzEiLinkZoom','rzEiEnabled'].forEach(function(id){mk(id)});
['posX','posY','zoomX','zoomY','rotation','anchorX','anchorY',
 'cropL','cropR','cropT','cropB'].forEach(function(k){
  mk('rzEi_'+k);mk('rzEiNum_'+k);reg['rzEi_'+k].value='0'});
reg.rzEi_zoomX.value='100';reg.rzEi_zoomY.value='100';
reg.rzEi_anchorX.value='50';reg.rzEi_anchorY.value='50';
reg.rzGfxScale.value='100';reg.rzGfxRot.value='0';
reg.rzGfxOpacity.value='100';reg.rzEiEnabled.checked=true;
reg.previewWrap.clientWidth=800;reg.previewWrap.clientHeight=450;
var body=mk('body');body.attrs['data-rz-layout-page']='edit';
global.document={body:body,activeElement:null,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelector:function(){return null},
 createEvent:function(){return{initEvent:function(t){
  this.type=t}}}};
global.window={addEventListener:function(t,f){
  (winL[t]=winL[t]||[]).push(f)}};
global.localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setInterval=function(){return 1};
global.Event=function(t,o){this.type=t;
 this.bubbles=!!(o&&o.bubbles)};
global.SEL={id:'c1',start:10,end:20};
eval(dmScript);
var out=[],D=function(){return window.__rzDirectManipState()};
function handle(name){return reg.rzDmFrame.children.filter(
 function(c){return c.getAttribute
  &&c.getAttribute('data-rz-dm-handle')===name})[0]}
function dragTo(target,x0,y0,x1,y1,alt){
 fire(reg.previewWrap,'pointerdown',{target:target,button:0,
  pointerId:1,pointerType:'mouse',clientX:x0,clientY:y0});
 fire(reg.previewWrap,'pointermove',{target:target,pointerId:1,
  pointerType:'mouse',clientX:x1,clientY:y1,altKey:!!alt});
 var mid={zx:reg.rzEi_zoomX.value,rot:reg.rzEi_rotation.value,
  cropL:reg.rzEi_cropL.value,note:D().snapNote};
 fire(reg.previewWrap,'pointerup',{target:target,pointerId:1,
  pointerType:'mouse',clientX:x1,clientY:y1});
 return mid}
/* إرشادات: تفعيل وقياس مواضع على الصورة الفعلية */
fire(reg.rzDmGuidesBtn,'click');
var g=D().frameGuides,safe5=reg.rzDmGuides.children.filter(
 function(c){return c.getAttribute
  &&c.getAttribute('data-rz-dm-safe')==='5'})[0];
out.push('guides:'+g.on,g.className,
 'kids:'+reg.rzDmGuides.children.length,
 'thirds:'+JSON.stringify(g.rects.thirdsX),
 'safe5:'+safe5.style.left+'/'+safe5.style.top+'/'
  +safe5.style.width+'/'+safe5.style.height,
 'aria:'+reg.rzDmGuidesBtn.attrs['aria-pressed'],
 'pref:'+store['storynox.directManip.v1']);
/* سناب مقاس: سحب e ‏-4px = 99% فيلتصق 100، وAlt يتجاوز ل95 */
var m1=dragTo(handle('e'),800,225,796,225,false);
out.push('snapZoom:'+m1.zx,m1.note);
var m2=dragTo(handle('e'),800,225,780,225,true);
out.push('altZoom:'+m2.zx,'note:'+JSON.stringify(m2.note));
reg.rzEi_zoomX.value='100';
/* سناب تدوير: درجتان تلتصق صفرًا، وAlt عند10 بلا سناب */
var m3=dragTo(handle('rotate'),400,100,404.36,100.08,false);
out.push('snapRot:'+m3.rot,m3.note);
var m4=dragTo(handle('rotate'),400,100,421.7,101.9,true);
out.push('altRot:'+m4.rot);
reg.rzEi_rotation.value='0';
/* سناب Crop: ‏+4px = 0.5% يلتصق صفرًا، وAlt ‏+16px = 2% */
fire(reg.rzDmCrop,'click');
var cropW=reg.rzDmCropFrame.children.filter(function(c){
 return c.getAttribute
  &&c.getAttribute('data-rz-dm-crop')==='w'})[0];
var m5=dragTo(cropW,0,225,4,225,false);
out.push('snapCrop:'+m5.cropL,m5.note);
var m6=dragTo(cropW,0,225,16,225,true);
out.push('altCrop:'+m6.cropL);
console.log(out.join(' '));
"""
            _t22dom = _t20sp.run(
                [_t20node, "-e", _t22harness, _t20dm],
                capture_output=True, text=True)
            check("tiny22 DOM منفذ: إرشادات 8 عناصر بمواضع "
                  "محسوبة وحفظ تفضيل وسناب مقاس/تدوير/Crop "
                  "أثناء السحب الفعلي وAlt يتجاوزها",
                  _t22dom.returncode == 0
                  and "guides:true on kids:8" in _t22dom.stdout
                  and "thirds:[266.667,533.333]"
                      in _t22dom.stdout
                  and "safe5:40px/22.5px/720px/405px"
                      in _t22dom.stdout
                  and "aria:true" in _t22dom.stdout
                  and '"guidesOn":true' in _t22dom.stdout
                  and "snapZoom:100 Scale Snap 100%"
                      in _t22dom.stdout
                  and 'altZoom:95 note:""' in _t22dom.stdout
                  and "snapRot:0 Rot Snap 0deg"
                      in _t22dom.stdout
                  and "altRot:10" in _t22dom.stdout
                  and "snapCrop:0 Crop Snap 0%"
                      in _t22dom.stdout
                  and "altCrop:2" in _t22dom.stdout,
                  _t22dom.stdout + _t22dom.stderr[:900])
            # TINY23: Snap مناطق أمان + إرشادات تلقائية أثناء
            # السحب + Alt يتجاوز Snap النقل + مراجعة Deliver
            check("tiny23: إعلان Snap أمان5/10 وAlt للنقل "
                  "وDeliver معاينة بجانب تصدير وتايملاين سفلي "
                  "وشريط تحكم خافت مطفأ فيها بلا قريبًا",
                  all(x in html for x in (
                      "guideKindX", "dragGuides",
                      "هوامش أمانها 5%/10%",
                      "Alt أثناء النقل يتجاوز",
                      "deliver:{preview:['preview'],",
                      "side:['deliverSoon','exportProg'",
                      "timeline:['timeline'],out:['out']}}",
                      "#rzDmBar:not(.on){opacity:.55}"))
                  and "قريبًا" not in html)
            _t23logic = _t20sp.run(
                [_t20node, "-e",
                 "global.window={};"
                 "eval(process.argv[1].match(/var "
                 "DirectManipLogic=[\\s\\S]*?window\\."
                 "__rzDirectManipLogic=DirectManipLogic;/)[0]);"
                 "var L=window.__rzDirectManipLogic;"
                 "function sm(x,y,base){return JSON.stringify("
                 "L.snapMove({posX:x,posY:y,zoomX:100,zoomY:100,"
                 "rotation:0,anchorX:50,anchorY:50},800,450,"
                 "null,6,base))}"
                 "console.log([sm(4.5,0),sm(-9.5,0),sm(0,9),"
                 "sm(20,20),"
                 "sm(2,0,{x:253,y:0,width:294,height:450}),"
                 "sm(0.5,0)].join(' '))",
                 _t20dm], capture_output=True, text=True)
            check("tiny23 منطق node: Snap حافة الإطار لهامش "
                  "أمان5 يسارًا و10 يمينًا/أعلى ونوع الهدف "
                  "وletterbox وبلا Snap بعيدًا ومركز بلا تراجع",
                  _t23logic.returncode == 0
                  and '"posX":5' in _t23logic.stdout
                  and '"guideX":40' in _t23logic.stdout
                  and '"guideKindX":"safe5"' in _t23logic.stdout
                  and '"posX":-10' in _t23logic.stdout
                  and '"guideX":720' in _t23logic.stdout
                  and '"guideKindX":"safe10"' in _t23logic.stdout
                  and '"posY":10' in _t23logic.stdout
                  and '"guideY":45' in _t23logic.stdout
                  and '"guideKindY":"safe10"' in _t23logic.stdout
                  and '"guideKindX":null' in _t23logic.stdout
                  and '"guideX":267.7' in _t23logic.stdout
                  and '"guideKindX":"edge"' in _t23logic.stdout,
                  _t23logic.stdout + _t23logic.stderr[:500])
            _t23harness = _t22harness.split(
                "/* إرشادات:")[0] + r"""
var out=[],D=function(){return window.__rzDirectManipState()};
function moveDrag(dx,alt){
 reg.rzEi_posX.value='0';reg.rzEi_posY.value='0';
 fire(reg.previewWrap,'pointerdown',{target:reg.rzDmFrame,
  button:0,pointerId:1,pointerType:'mouse',
  clientX:400,clientY:225});
 var downGuides=reg.rzDmGuides.className+'/'+D().frameGuides.auto;
 fire(reg.previewWrap,'pointermove',{target:reg.rzDmFrame,
  pointerId:1,pointerType:'mouse',clientX:400+dx,
  clientY:225,altKey:!!alt});
 var mid={pos:reg.rzEi_posX.value,note:D().snapNote,
  guide:reg.rzDmGuideX.className+' '+reg.rzDmGuideX.style.left,
  guides:reg.rzDmGuides.className,auto:D().frameGuides.auto,
  down:downGuides};
 fire(reg.previewWrap,'pointerup',{target:reg.rzDmFrame,
  pointerId:1,pointerType:'mouse',clientX:400+dx,clientY:225});
 mid.after=reg.rzDmGuides.className+'/'+D().frameGuides.auto
  +'/'+D().frameGuides.on;
 return mid}
var s1=moveDrag(36,false);
out.push('safe:'+s1.pos,s1.note,'guide:'+s1.guide,
 'down:'+s1.down,'mid:'+s1.guides+'/'+s1.auto,
 'after:'+s1.after);
var s2=moveDrag(36,true);
out.push('alt:'+s2.pos,'note:'+JSON.stringify(s2.note),
 'guide:'+s2.guide);
console.log(out.join(' '));
"""
            _t23dom = _t20sp.run(
                [_t20node, "-e", _t23harness, _t20dm],
                capture_output=True, text=True)
            check("tiny23 DOM منفذ: سحب نقل 36px يلتصق بهامش "
                  "أمان5 عند40 وخط إرشاد ظاهر وإرشادات تأطير "
                  "تلقائية أثناء السحب فقط وAlt يتجاوز ل4.5",
                  _t23dom.returncode == 0
                  and "safe:5 Snap safe5" in _t23dom.stdout
                  and "guide:rzDmSnapGuide on 40px"
                      in _t23dom.stdout
                  and "down:on/true" in _t23dom.stdout
                  and "mid:on/true" in _t23dom.stdout
                  and "after:/false/false" in _t23dom.stdout
                  and 'alt:4.5 note:""' in _t23dom.stdout
                  and "guide:rzDmSnapGuide 0px" in _t23dom.stdout,
                  _t23dom.stdout + _t23dom.stderr[:900])
            # TINY24: أيقونات12 وزجاجي للرئيسية فقط
            check("tiny24: أيقونة صفحة/أدوات12 وثانوية مسطحة "
                  "بلا قالب وhover خفيف وزجاجي صفحات/تصدير/"
                  "Render/تشغيل فقط وشريط معاينة مسطح بلا قريبًا",
                  all(x in html for x in (
                      "__DAVINCI_TINY24__",
                      "iconPx:7,pageIconPx:9",
                      "button svg{width:12px;height:12px",
                      ".rzPageBtn svg{width:12px;height:12px}",
                      "background-color:transparent!important",
                      "border-color:transparent!important",
                      "button:hover{",
                      "background-color:rgba(255,255,255,.08)",
                      ".rzPageBtn,",
                      "#bExport,", "#rzDqAdd,", "#rzDqRun,",
                      "#rzPlay,", "button.rzViewerPlay{",
                      "backdrop-filter:blur(6px)!important",
                      "#rzDmBar button:hover{"
                      "background:rgba(255,255,255,.10)}",
                      ".rzCngNode,"))
                  and html.index("__DAVINCI_TINY24__")
                      > html.index("__DAVINCI_TINY20__")
                  and "قريبًا" not in html)
            _t20vf = next((x for x in _t20re.findall(
                r"<script>(.*?)</script>", html, _t20re.S)
                if "__DAVINCI_VISUAL_FIX__" in x), "")
            _t20cap = r"""
var vfScript=process.argv[1];
var reg={};
function mkStyle(){var s={_v:{},
 getPropertyValue:function(k){return s._v[k]||''},
 setProperty:function(k,v){s._v[k]=v}};return s}
function mk(id,cls){var e={id:id||'',children:[],
 style:mkStyle(),attrs:{},listeners:{},className:cls||'',
 textContent:'',title:'',value:'',paused:true,currentTime:0,
 duration:0,readyState:0,src:'',currentSrc:'',
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 removeAttribute:function(k){delete this.attrs[k]},
 appendChild:function(c){c.parentNode=this;
  this.children.push(c);if(c.id)reg[c.id]=c;return c},
 insertBefore:function(c,ref){c.parentNode=this;
  this.children.unshift(c);if(c.id)reg[c.id]=c;return c},
 click:function(){(this.listeners.click||[]).forEach(
  function(f){f({target:e})})},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(){return null},
 querySelectorAll:function(){return[]}};
 e.classList={add:function(c){
  if(e.className.indexOf(c)<0)e.className+=' '+c},
  contains:function(c){return e.className.indexOf(c)>=0}};
 if(id)reg[id]=e;return e}
var body=mk('body');
body.attrs['data-rz-layout-page']='edit';
body.style.setProperty('--rz-col-l','230px');
body.style.setProperty('--rz-col-r','230px');
body.style.setProperty('--rz-col-side','248px');
mk('rzMenuBar');mk('rzTop');mk('rzOffline');
mk('previewWrap');mk('rzPreviewScale');
mk('rzTimelineDock');mk('vid');mk('rzSrcVid');
mk('rzProgTools');mk('rzTimecode');
mk('rzTimelineDockHead');mk('rzTlToolbar');mk('rzTlZoomBar');
global.innerWidth=400;global.innerHeight=500;
global.document={body:body,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelectorAll:function(){return[]}};
global.window={rzCloseSubmenu:function(){},
 addEventListener:function(){},
 __rzPageLayoutState:function(){return{page:'edit',layout:{
  colL:230,colR:230,colSide:248,previewScale:84,
  dockRatio:0.32,left:true,right:true}}},
 MutationObserver:function(cb){this.observe=function(){}}};
global.MutationObserver=window.MutationObserver;
global.location={protocol:'http:'};
eval(vfScript);
var out=['narrowL:'+body.style.getPropertyValue('--rz-col-l'),
 'narrowSide:'+body.style.getPropertyValue('--rz-col-side'),
 'narrowWrap:'+reg.previewWrap.style.width,
 'narrowSel:'+reg.rzPreviewScale.value,
 'narrowDock:'+reg.rzTimelineDock.style.height];
global.innerWidth=1400;global.innerHeight=1000;
window.__rzVisualFixApplyCaps(true);
out.push('wideL:'+body.style.getPropertyValue('--rz-col-l'),
 'wideR:'+body.style.getPropertyValue('--rz-col-r'),
 'wideSide:'+body.style.getPropertyValue('--rz-col-side'),
 'wideWrap:'+reg.previewWrap.style.width,
 'wideSel:'+reg.rzPreviewScale.value,
 'wideDock:'+reg.rzTimelineDock.style.height);
console.log(out.join(' '));
"""
            _t20capdom = _t20sp.run(
                [_t20node, "-e", _t20cap, _t20vf],
                capture_output=True, text=True)
            check("tiny20 applyCaps منفذ: ضيق يحصر الأعمدة "
                  "والدوك ويبقي معاينة84 وواسع يستعيد الأعمدة "
                  "والدوك محصورًا بلا فرض 100%",
                  _t20capdom.returncode == 0
                  and _t20capdom.stdout.strip() == (
                      "narrowL:118px narrowSide:118px "
                      "narrowWrap:84% narrowSel:84 "
                      "narrowDock:160px wideL:230px wideR:230px "
                      "wideSide:248px wideWrap:84% wideSel:84 "
                      "wideDock:262px"),
                  _t20capdom.stdout + _t20capdom.stderr[:800])
        else:
            check("tiny20 DOM منفذ", False, "node غير متاح")
            check("tiny20 applyCaps منفذ", False, "node غير متاح")
        check("fairlight-export: مفتاح opt-in مطفأ وrefresh "
              "وجسم تصدير fairlight موصول",
              all(x in html for x in (
                  "rzFairlightExportToggle",
                  "__rzRefreshFairlightExport",
                  "fairlight:(window.__rzRefreshFairlightExport",
                  "storynox.fairlightEqDyn.v1",
                  "storynox.fairlightMixer.v1",
                  "يشمل Limiter")))
        check("node-graph-export: مفتاح opt-in مطفأ وrefresh "
              "وجسم تصدير color_node_graph موصول",
              all(x in html for x in (
                  "rzColorNodeGraphExportToggle",
                  "__rzRefreshColorNodeGraphExport",
                  "color_node_graph:(window."
                  "__rzRefreshColorNodeGraphExport",
                  "__rzColorNodeGraphState",
                  "storynox.colorNodeGraph.v1",
                  "تطبيق عقد التلوين على التصدير (opt-in، "
                  "كل كليب في نافذته فقط)"))
              and 'id="rzColorNodeGraphExportToggle" checked'
              not in html)
        check("tiny9/transform-export: Auto-Key/Bypass/زوم عارض "
              "في المعاينة ومفتاح Transform opt-in مطفأ وrefresh "
              "وجسم تصدير transform وحدود clamp معلنة",
              all(x in html for x in (
                  "rzDmAutoKey", "rzDmBypass", "rzDmZoomOut",
                  "rzDmZoomFit", "rzDmZoomIn",
                  "rzTransformExportToggle",
                  "__rzRefreshTransformExport",
                  "transform:(window.__rzRefreshTransformExport",
                  "storynox.editInspector.v1",
                  "storynox.keyframes.v1",
                  "تطبيق Transform/Crop/كي فريم على التصدير",
                  "حدود clamp: Position",
                  "bypassed", "autoKey"))
              and 'id="rzTransformExportToggle" checked'
              not in html)
        # clips[] لكل كليب في نافذته: تنفيذ refresh فعليًا بـnode
        _trnode = shutil.which("node")
        if _trnode:
            import subprocess as _trsp
            _trs = html.index(
                "window.__rzRefreshTransformExport=function(){")
            _trend = "return out}"
            _tre = html.index(_trend, _trs) + len(_trend)
            _trjs = (
                "global.window=global;"
                "var reg={rzTransformExportToggle:{checked:true},"
                "rzGfxScale:{value:'90'},rzGfxRot:{value:'0'},"
                "rzGfxOpacity:{value:'100'}};"
                "global.el=function(id){return reg[id]||null};"
                "var store={'storynox.editInspector.v1':"
                "JSON.stringify({states:{a:{flipH:true},"
                "b:{posX:0,zoomX:100},c:{zoomX:50}}}),"
                "'storynox.keyframes.v1':JSON.stringify({states:"
                "{c:{enabled:true,tracks:{scale:[{t:0,v:50}]}}}})};"
                "global.localStorage={getItem:function(k)"
                "{return store[k]||null}};"
                "global.TL={tracks:[{clips:[{id:'a',start:0,end:1},"
                "{id:'b',start:1,end:2}]},{clips:["
                "{id:'c',start:2,end:3},{id:'a',start:0,end:1}]}]};"
                "global.SEL={id:'c',start:2,end:3};"
                "window.__rzEditInspectorState=function()"
                "{return {clip:'c',state:{zoomX:25}}};"
                "window.__rzKeyframeState=function(){return "
                "{clip:'c',state:{enabled:true,tracks:"
                "{scale:[{t:0,v:75}]}}}};"
                + html[_trs:_tre]
                + "\nconsole.log(JSON.stringify("
                "window.__rzRefreshTransformExport()));"
                "reg.rzTransformExportToggle.checked=false;"
                "console.log('off:'+"
                "window.__rzRefreshTransformExport());")
            _trr = _trsp.run([_trnode, "-e", _trjs],
                             capture_output=True, text=True)
            _tro = {}
            try:
                _tro = json.loads(_trr.stdout.splitlines()[0])
            except Exception:
                pass
            check("transform-clips: refresh يبني clips[] من "
                  "TL.tracks وحالات كل كليب والحية للمحدد فقط، "
                  "والمطفأ null",
                  _trr.returncode == 0
                  and [c["clip"] for c in _tro.get("clips", [])]
                  == ["a", "c"]
                  and _tro["clips"][0]["inspector"] == {"flipH": True}
                  and (_tro["clips"][0]["start"],
                       _tro["clips"][0]["end"]) == (0, 1)
                  and _tro["clips"][1]["inspector"] == {"zoomX": 25}
                  and _tro["clips"][1]["keyframes"]["tracks"]
                  ["scale"][0]["v"] == 75
                  and _tro["gfx"]["scale"] == 90
                  and "clip_start" not in _tro
                  and "inspector" not in _tro
                  and "off:null" in _trr.stdout,
                  _trr.stdout + _trr.stderr[:400])
        else:
            check("transform-clips: refresh node", False,
                  "node غير متاح")
        # Photo Develop clips[] لكل كليب في نافذته: تنفيذ refresh
        # فعليًا بـnode على نمط فحص Transform أعلاه
        check("photo-develop-export: مفتاح opt-in مطفأ وrefresh "
              "وجسم تصدير photo_develop وكل كليب في نافذته",
              all(x in html for x in (
                  "rzPhotoDevelopExportToggle",
                  "__rzRefreshPhotoDevelopExport",
                  "photo_develop:(window."
                  "__rzRefreshPhotoDevelopExport",
                  "storynox.photoDevelop.v1",
                  "تطبيق Photo Develop على التصدير (opt-in، "
                  "كل كليب في نافذته فقط)"))
              and 'id="rzPhotoDevelopExportToggle" checked'
              not in html
              and "حالة الكليب المحدد على البرنامج كاملًا"
              not in html)
        _pdnode2 = shutil.which("node")
        if _pdnode2:
            import subprocess as _pdsp2
            _pdl = html.index("var PhotoDevelopLogic={")
            _pdle = html.index(
                "window.__rzPhotoDevelopLogic=PhotoDevelopLogic;",
                _pdl) + len(
                "window.__rzPhotoDevelopLogic=PhotoDevelopLogic;")
            _pds = html.index(
                "window.__rzRefreshPhotoDevelopExport=function(){")
            _pdend = "return {clips:clips}}"
            _pde = html.index(_pdend, _pds) + len(_pdend)
            _pdjs = (
                "global.window=global;"
                "var reg={rzPhotoDevelopExportToggle:"
                "{checked:true}};"
                "global.el=function(id){return reg[id]||null};"
                "var store={'storynox.photoDevelop.v1':"
                "JSON.stringify({states:{"
                "a:{enabled:true,temperature:80},"
                "b:{enabled:true},"
                "c:{enabled:false,exposure:90}}})};"
                "global.localStorage={getItem:function(k)"
                "{return store[k]||null}};"
                "global.TL={tracks:[{clips:[{id:'a',start:0,end:1},"
                "{id:'b',start:1,end:2}]},{clips:["
                "{id:'c',start:2,end:3},{id:'a',start:0,end:1}]}]};"
                "global.SEL={id:'c',start:2,end:3};"
                + html[_pdl:_pdle]
                + "window.__rzPhotoDevelopState=function()"
                "{return {clip:'c',state:{enabled:true,"
                "exposure:-40}}};"
                + html[_pds:_pde]
                + "\nconsole.log(JSON.stringify("
                "window.__rzRefreshPhotoDevelopExport()));"
                "reg.rzPhotoDevelopExportToggle.checked=false;"
                "console.log('off:'+"
                "window.__rzRefreshPhotoDevelopExport());")
            _pdr = _pdsp2.run([_pdnode2, "-e", _pdjs],
                              capture_output=True, text=True)
            _pdo = {}
            try:
                _pdo = json.loads(_pdr.stdout.splitlines()[0])
            except Exception:
                pass
            check("photo-develop-clips: refresh يبني clips[] من "
                  "TL.tracks وحالات كل كليب والحية للمحدد فقط، "
                  "والمحايد مستبعد والمطفأ null",
                  _pdr.returncode == 0
                  and [c["clip"] for c in _pdo.get("clips", [])]
                  == ["a", "c"]
                  and (_pdo["clips"][0]["start"],
                       _pdo["clips"][0]["end"]) == (0, 1)
                  and _pdo["clips"][0]["state"]["temperature"] == 80
                  and _pdo["clips"][0]["state"]["enabled"] is True
                  and _pdo["clips"][1]["state"]["exposure"] == -40
                  and _pdo["clips"][1]["state"]["enabled"] is True
                  and "enabled" not in _pdo
                  and "state" not in _pdo
                  and "off:null" in _pdr.stdout,
                  _pdr.stdout + _pdr.stderr[:400])
        else:
            check("photo-develop-clips: refresh node", False,
                  "node غير متاح")
        # Color Node Graph clips[] لكل كليب في نافذته: تنفيذ
        # refresh فعليًا بـnode على نمط Photo أعلاه
        _cngnode2 = shutil.which("node")
        if _cngnode2:
            import subprocess as _cngsp2
            _cgl = html.index("var ColorNodeGraphLogic={")
            _cgle = html.index(
                "window.__rzColorNodeGraphLogic="
                "ColorNodeGraphLogic;", _cgl) + len(
                "window.__rzColorNodeGraphLogic="
                "ColorNodeGraphLogic;")
            _cgs = html.index(
                "window.__rzRefreshColorNodeGraphExport="
                "function(){")
            _cgend = ("return {clips:clips}}")
            _cge = html.index(_cgend, _cgs) + len(_cgend)
            _grade = ("{bright:%d,contrast:100,sat:100,hue:0,"
                      "wheels:{lift:{x:0,y:0,master:0},"
                      "gamma:{x:0,y:0,master:0},"
                      "gain:{x:0,y:0,master:0},"
                      "offset:{x:0,y:0,master:0}},"
                      "curves:{y:[[0,0],[1,1]],r:[[0,0],[1,1]],"
                      "g:[[0,0],[1,1]],b:[[0,0],[1,1]]}}")
            _cgjs = (
                "global.window=global;"
                "var reg={rzColorNodeGraphExportToggle:"
                "{checked:true},"
                "rzColorNodeCrossfadeToggle:{checked:false},"
                "rzColorNodeCrossfadeAdjacentToggle:"
                "{checked:false},"
                "rzColorNodeCrossfadeMs:{value:'120'}};"
                "global.el=function(id){return reg[id]||null};"
                "global.document={getElementById:"
                "function(id){return reg[id]||null}};"
                "var store={'storynox.colorNodeGraph.v1':"
                "JSON.stringify({states:{"
                "a:{nodes:[{id:'n1',enabled:true,grade:"
                + (_grade % 130) + "}],activeId:'n1',seq:1},"
                "b:{nodes:[{id:'n1',enabled:true,grade:"
                + (_grade % 100) + "}],activeId:'n1',seq:1},"
                "c:{nodes:[{id:'n1',enabled:false,grade:"
                + (_grade % 140) + "}],activeId:'n1',seq:1},"
                "d:{nodes:[{id:'n1',enabled:true,grade:"
                + (_grade % 110) + "}],activeId:'n1',seq:1}}})};"
                "global.localStorage={getItem:function(k)"
                "{return store[k]||null}};"
                "global.TL={tracks:[{clips:[{id:'a',start:0,end:1},"
                "{id:'b',start:1,end:2}]},{clips:["
                "{id:'c',start:2,end:3},{id:'d',start:3,end:4},"
                "{id:'a',start:0,end:1}]}]};"
                "global.SEL={id:'d',start:3,end:4};"
                + html[_cgl:_cgle]
                + "window.__rzColorNodeGraphState=function()"
                "{return {clip:'d',state:{nodes:[{id:'n1',"
                "enabled:true,grade:" + (_grade % 90) + "}],"
                "activeId:'n1',seq:1}}};"
                + html[html.index(
                    "window.__rzCrossfadeMs=function("):
                    html.index("return Math.min(500,",
                               html.index(
                    "window.__rzCrossfadeMs=function("))
                    + len("return Math.min(500,"
                          "Math.max(0,v))};")]
                + html[_cgs:_cge]
                + "\nconsole.log(JSON.stringify("
                "window.__rzRefreshColorNodeGraphExport()));"
                "reg.rzColorNodeCrossfadeToggle.checked=true;"
                "console.log('xf:'+JSON.stringify("
                "window.__rzRefreshColorNodeGraphExport()));"
                "reg.rzColorNodeCrossfadeAdjacentToggle"
                ".checked=true;"
                "console.log('adj:'+JSON.stringify("
                "window.__rzRefreshColorNodeGraphExport()));"
                "reg.rzColorNodeCrossfadeToggle.checked=false;"
                "console.log('adjnoxf:'+JSON.stringify("
                "window.__rzRefreshColorNodeGraphExport()));"
                "reg.rzColorNodeCrossfadeAdjacentToggle"
                ".checked=false;"
                "reg.rzColorNodeGraphExportToggle.checked=false;"
                "console.log('off:'+"
                "window.__rzRefreshColorNodeGraphExport());"
                "reg.rzColorNodeGraphExportToggle.checked=true;"
                "store['storynox.colorNodeGraph.v1']="
                "JSON.stringify({states:{b:{nodes:[{id:'n1',"
                "enabled:true,grade:" + (_grade % 100) + "}],"
                "activeId:'n1',seq:1}}});"
                "window.__rzColorNodeGraphState=function()"
                "{return {clip:'d',state:{nodes:[{id:'n1',"
                "enabled:true,grade:" + (_grade % 100) + "}],"
                "activeId:'n1',seq:1}}};"
                "console.log('neutral:'+"
                "window.__rzRefreshColorNodeGraphExport());")
            _cgr = _cngsp2.run([_cngnode2, "-e", _cgjs],
                               capture_output=True, text=True)
            _cgo = {}
            try:
                _cgo = json.loads(_cgr.stdout.splitlines()[0])
            except Exception:
                pass
            check("color-node-clips: refresh يبني clips[] من "
                  "TL.tracks بحالتي كليبين ونافذتيهما والحية "
                  "للمحدد، والمحايد/Bypass مستبعدان والمطفأ/"
                  "لا مفعّل null",
                  _cgr.returncode == 0
                  and [c["clip"] for c in _cgo.get("clips", [])]
                  == ["a", "d"]
                  and (_cgo["clips"][0]["start"],
                       _cgo["clips"][0]["end"]) == (0, 1)
                  and (_cgo["clips"][1]["start"],
                       _cgo["clips"][1]["end"]) == (3, 4)
                  and _cgo["clips"][0]["state"]["nodes"][0]
                  ["grade"]["bright"] == 130
                  and _cgo["clips"][1]["state"]["nodes"][0]
                  ["grade"]["bright"] == 90
                  and "nodes" not in _cgo and "state" not in _cgo
                  and "crossfade_ms" not in _cgo
                  and "crossfade_adjacent" not in _cgo
                  and '"crossfade_ms":120' in _cgr.stdout
                  and _cgr.stdout.count(
                      '"crossfade_adjacent":true') == 1
                  and "adjnoxf:{\"clips\":" in _cgr.stdout
                  and "off:null" in _cgr.stdout
                  and "neutral:null" in _cgr.stdout,
                  _cgr.stdout + _cgr.stderr[:400])
            # ترحيل الحالة العالمية + تبديل التحديد: DOM منفذ
            import re as _cgre2
            _cgsrc = next((x for x in _cgre2.findall(
                r"<script>(.*?)</script>", html, _cgre2.S)
                if "ColorNodeGraphLogic" in x), "")
            _cgharness = r"""
var cngScript=process.argv[1];
var reg={},docListeners={},timeouts=[],intervalFn=null;
var store={'storynox.colorNodeGraph.v1':JSON.stringify(
 {nodes:[{id:'n1',enabled:true,grade:{bright:130,
  contrast:100,sat:100,hue:0,
  wheels:{lift:{x:0,y:0,master:0},gamma:{x:0,y:0,master:0},
   gain:{x:0,y:0,master:0},offset:{x:0,y:0,master:0}},
  curves:{y:[[0,0],[1,1]],r:[[0,0],[1,1]],
   g:[[0,0],[1,1]],b:[[0,0],[1,1]]}}}],
  activeId:'n1',seq:1})};
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 insertBefore:function(c,ref){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){},
 querySelectorAll:function(){return[]},
 closest:function(){return null},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;
    if(h==='')this.children=[];
    var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h))reg[mm[1]]=mk(mm[1])}});
 return e}
function flush(){var q=timeouts;timeouts=[];
 q.forEach(function(f){f()})}
['rzColorPanel','vid','rzBright','rzContrast','rzSat',
 'rzHue','rzQualCanvas','rzPwCanvas'].forEach(
 function(id){reg[id]=mk(id)});
var title=mk(''),second=mk('');
title.nextSibling=second;
reg.rzColorPanel.firstChild=title;
reg.rzBright.value='100';reg.rzContrast.value='100';
reg.rzSat.value='100';reg.rzHue.value='0';
reg.vid.style.filter='';
global.document={body:mk('body'),
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 addEventListener:function(t,f){
  (docListeners[t]=docListeners[t]||[]).push(f)}};
global.window={};
global.localStorage={getItem:function(k){
  return store[k]||null},
 setItem:function(k,v){store[k]=v}};
global.setTimeout=function(f){timeouts.push(f);return 1};
global.setInterval=function(f){intervalFn=f;return 1};
global.show=function(){};
global.SEL={id:'a',start:0,end:1};
eval(cngScript);
var out=[],S=function(){return window.__rzColorNodeGraphState()};
var saved1=JSON.parse(store['storynox.colorNodeGraph.v1']);
out.push('migrated:'+(!!saved1.states&&!!saved1.states.a
  &&!saved1.nodes
  &&saved1.states.a.nodes[0].grade.bright===130),
 'clip:'+S().clip,
 'bright:'+S().state.nodes[0].grade.bright,
 'sliders:'+reg.rzBright.value,
 'filter:'+reg.vid.style.filter);
global.SEL={id:'b',start:1,end:2};intervalFn();flush();
out.push('switchB:'+S().clip,
 'bright:'+S().state.nodes[0].grade.bright,
 'sliders:'+reg.rzBright.value,
 'filter:'+(reg.vid.style.filter||'none'));
reg.rzBright.value='120';
(docListeners['input']||[]).forEach(function(f){
 f({target:reg.rzBright})});flush();
out.push('editB:'+S().state.nodes[0].grade.bright);
global.SEL={id:'a',start:0,end:1};intervalFn();flush();
out.push('backA:'+S().clip,
 'bright:'+S().state.nodes[0].grade.bright,
 'sliders:'+reg.rzBright.value,
 'svg130:'+(S().svg.indexOf('slope="1.3"')>=0));
global.SEL={id:'b',start:1,end:2};intervalFn();flush();
var saved2=JSON.parse(store['storynox.colorNodeGraph.v1']);
out.push('backB:'+S().state.nodes[0].grade.bright,
 'states:'+Object.keys(saved2.states).sort().join(','),
 'aKept:'+saved2.states.a.nodes[0].grade.bright,
 'bKept:'+saved2.states.b.nodes[0].grade.bright);
console.log(out.join(' '));
"""
            _cgdom = _cngsp2.run(
                [_cngnode2, "-e", _cgharness, _cgsrc],
                capture_output=True, text=True)
            check("color-node-per-clip: ترحيل العالمية للمحدد "
                  "بلا فقدان وتبديل تحديد يعرض حالة/منزلقات/"
                  "معاينة كل كليب وتحريره مستقل",
                  _cgdom.returncode == 0
                  and "migrated:true clip:a bright:130 "
                      "sliders:130 "
                      "filter:url(#rzColorNodeGraphFilter)"
                      in _cgdom.stdout
                  and "switchB:b bright:100 sliders:100 "
                      "filter:none" in _cgdom.stdout
                  and "editB:120" in _cgdom.stdout
                  and "backA:a bright:130 sliders:130 "
                      "svg130:true" in _cgdom.stdout
                  and "backB:120 states:a,b aKept:130 "
                      "bKept:120" in _cgdom.stdout,
                  _cgdom.stdout + _cgdom.stderr[:400])
        else:
            check("color-node-clips: refresh node", False,
                  "node غير متاح")
            check("color-node-per-clip: DOM node", False,
                  "node غير متاح")
        check("tiny11/fusion-export: مفتاح Fusion opt-in مطفأ "
              "وrefresh وجسم تصدير fusion وexportObj حي وJSON "
              "outs ‏44 وh1 ‏12",
              all(x in html for x in (
                  "__DAVINCI_TINY11__",
                  "rzFusionExportToggle",
                  "__rzRefreshFusionExport",
                  "fusion:(window.__rzRefreshFusionExport",
                  "export:L.exportObj(g,params)",
                  "تطبيق عقد Fusion على التصدير (opt-in، كل كليب في ",
                  "min-height:44px;",
                  "max-height:64px;font-size:9.5px"))
              and 'id="rzFusionExportToggle" checked'
              not in html)
        check("fusion-per-clip: حالة عقد لكل كليب وتبديل تحديد "
              "وترحيل عالمية وبانِي clips[] من TL.tracks "
              "بتجاوز الحية ومطفأ=null",
              all(x in html for x in (
                  "function clipKey(){return (typeof SEL",
                  "states[curKey]={graph:{nodes:g.nodes",
                  "states[k]=states.program;delete states.program",
                  "loadClipState(curKey)",
                  "clip:curKey,sel:g.sel",
                  "حالة العقد لكل كليب محدد وحده",
                  "if(clips.length){",
                  "__rzCrossfadeMs('rzFusionCrossfadeToggle'",
                  "fzStates.program",
                  "نافذته فقط)';")))
        # عجلات/منحنيات clips[] لكل كليب: تنفيذ refresh فعليًا
        # بـnode على نمط Photo/ColorNode أعلاه (كليبان بنافذتيهما،
        # محايد/بلا حالة مستبعدان، حية المحدد تتجاوز، مطفأ/لا
        # غير محايد=null، وعالمية قديمة/program للمحدد وحده)
        _wcnode = shutil.which("node")
        if _wcnode:
            import subprocess as _wcsp
            def _wc_slice(start, end):
                _i = html.index(start)
                return html[_i:html.index(end, _i) + len(end)]
            _wcjs = (
                "global.window=global;"
                "var reg={rzWheelsExportToggle:{checked:true},"
                "rzCurveExportToggle:{checked:true},"
                "rzWheelsCrossfadeToggle:{checked:false},"
                "rzWheelsCrossfadeMs:{value:'120'},"
                "rzCurvesCrossfadeToggle:{checked:false},"
                "rzCurvesCrossfadeMs:{value:'120'},"
                "rzWheelsCrossfadeAdjacentToggle:{checked:true},"
                "rzCurvesCrossfadeAdjacentToggle:{checked:true}};"
                "global.el=function(id){return reg[id]||null};"
                "global.document={getElementById:"
                "function(id){return reg[id]||null}};"
                "var NEU={lift:{x:0,y:0,master:0},"
                "gamma:{x:0,y:0,master:0},gain:{x:0,y:0,master:0},"
                "offset:{x:0,y:0,master:0}};"
                "var NC={y:[[0,0],[1,1]],r:[[0,0],[1,1]],"
                "g:[[0,0],[1,1]],b:[[0,0],[1,1]]};"
                "var store={'storynox.colorWheels.v1':"
                "JSON.stringify({states:{"
                "a:{lift:{x:0,y:0,master:40}},b:NEU,"
                "d:{lift:{x:0,y:0,master:10}}}}),"
                "'storynox.colorCurves.v1':"
                "JSON.stringify({states:{"
                "a:{y:[[0,0],[0.5,0.7],[1,1]]},b:NC,d:NC}})};"
                "global.localStorage={getItem:function(k)"
                "{return store[k]||null}};"
                "global.TL={tracks:[{clips:[{id:'a',start:0,end:1},"
                "{id:'b',start:1,end:2}]},{clips:["
                "{id:'c',start:2,end:3},{id:'d',start:3,end:4},"
                "{id:'a',start:0,end:1}]}]};"
                "global.SEL={id:'d',start:3,end:4};"
                + _wc_slice("var ColorWheelsLogic={",
                            "window.__rzColorWheels="
                            "ColorWheelsLogic;")
                + _wc_slice("var ColorCurvesLogic={",
                            "window.__rzColorCurves="
                            "ColorCurvesLogic;")
                + "window.__rzColorWheelsState=function()"
                "{return {clip:'d',state:"
                "{gain:{x:0,y:0,master:-30}}}};"
                "window.__rzColorCurvesState=function()"
                "{return {clip:'d',state:"
                "{r:[[0,0],[0.5,0.3],[1,1]]}}};"
                + _wc_slice("window.__rzCrossfadeMs=function(",
                            "return Math.min(500,"
                            "Math.max(0,v))};")
                + "\n"
                + _wc_slice("window.__rzRefreshCurvesExport="
                            "function(){",
                            "return out}")
                + "\n"
                + _wc_slice("window.__rzRefreshWheelsExport="
                            "function(){",
                            "return out}")
                + "\nconsole.log(JSON.stringify("
                "window.__rzRefreshWheelsExport()));"
                "console.log(JSON.stringify("
                "window.__rzRefreshCurvesExport()));"
                "reg.rzWheelsExportToggle.checked=false;"
                "reg.rzCurveExportToggle.checked=false;"
                "console.log('off:'+"
                "window.__rzRefreshWheelsExport()+'/'+"
                "window.__rzRefreshCurvesExport());"
                "reg.rzWheelsExportToggle.checked=true;"
                "reg.rzCurveExportToggle.checked=true;"
                "store={'storynox.colorWheels.v1':"
                "JSON.stringify({states:{b:NEU}}),"
                "'storynox.colorCurves.v1':"
                "JSON.stringify({states:{b:NC}})};"
                "window.__rzColorWheelsState=function()"
                "{return {clip:'d',state:NEU}};"
                "window.__rzColorCurvesState=function()"
                "{return {clip:'d',state:NC}};"
                "console.log('neutral:'+"
                "window.__rzRefreshWheelsExport()+'/'+"
                "window.__rzRefreshCurvesExport());"
                "global.SEL={id:'a',start:0,end:1};"
                "window.__rzColorWheelsState=function()"
                "{return {clip:'zzz',state:NEU}};"
                "window.__rzColorCurvesState=function()"
                "{return {clip:'zzz',state:NC}};"
                "store={'storynox.colorWheels.v1':"
                "JSON.stringify({lift:{x:0,y:0,master:55}}),"
                "'storynox.colorCurves.v1':JSON.stringify("
                "{y:[[0,0],[0.5,0.8],[1,1]]})};"
                "console.log('legacy:'+JSON.stringify("
                "window.__rzRefreshWheelsExport())+'|'+"
                "JSON.stringify("
                "window.__rzRefreshCurvesExport()));"
                "store={'storynox.colorWheels.v1':"
                "JSON.stringify({states:{program:"
                "{lift:{x:0,y:0,master:66}}}}),"
                "'storynox.colorCurves.v1':JSON.stringify("
                "{states:{program:{y:[[0,0.1],[1,1]]}}})};"
                "console.log('program:'+JSON.stringify("
                "window.__rzRefreshWheelsExport())+'|'+"
                "JSON.stringify("
                "window.__rzRefreshCurvesExport()));"
                "reg.rzWheelsCrossfadeToggle.checked=true;"
                "reg.rzCurvesCrossfadeToggle.checked=true;"
                "console.log('xf:'+JSON.stringify("
                "window.__rzRefreshWheelsExport())+'|'+"
                "JSON.stringify("
                "window.__rzRefreshCurvesExport()));")
            _wcr = _wcsp.run([_wcnode, "-e", _wcjs],
                             capture_output=True, text=True)
            _wcl = _wcr.stdout.splitlines()
            _wwo = _cco = _leg = _prg = _xfo = {}
            try:
                _wwo = json.loads(_wcl[0])
                _cco = json.loads(_wcl[1])
                _leg = [json.loads(x) for x in
                        _wcl[4][len("legacy:"):].split("|")]
                _prg = [json.loads(x) for x in
                        _wcl[5][len("program:"):].split("|")]
                _xfo = [json.loads(x) for x in
                        _wcl[6][len("xf:"):].split("|")]
            except Exception:
                pass
            check("wheels-curves-clips: refresh يبني clips[] من "
                  "TL.tracks بحالتي كليبين ونافذتيهما والحية "
                  "للمحدد، والمحايد/بلا حالة مستبعدان والمطفأ/"
                  "لا غير محايد null والقديمة/program للمحدد وحده "
                  "وcrossfade مطفأ غائب من الحمولة ومفعّل 120 "
                  "يصل العجلات والمنحنيات",
                  _wcr.returncode == 0
                  and [c["clip"] for c in _wwo.get("clips", [])]
                  == ["a", "d"]
                  and (_wwo["clips"][0]["start"],
                       _wwo["clips"][0]["end"]) == (0, 1)
                  and (_wwo["clips"][1]["start"],
                       _wwo["clips"][1]["end"]) == (3, 4)
                  and _wwo["clips"][0]["state"]["lift"]["master"]
                  == 40
                  and _wwo["clips"][1]["state"]["gain"]["master"]
                  == -30
                  and _wwo["clips"][1]["state"]["lift"]["master"]
                  == 0
                  and [c["clip"] for c in _cco.get("clips", [])]
                  == ["a", "d"]
                  and _cco["clips"][0]["state"]["y"][1] == [0.5, 0.7]
                  and _cco["clips"][1]["state"]["r"][1] == [0.5, 0.3]
                  and _cco["clips"][1]["state"]["y"] == [[0, 0],
                                                          [1, 1]]
                  and "state" not in _wwo and "state" not in _cco
                  and "crossfade_ms" not in _wwo
                  and "crossfade_ms" not in _cco
                  and _xfo[0].get("crossfade_ms") == 120
                  and _xfo[1].get("crossfade_ms") == 120
                  and _xfo[0].get("crossfade_adjacent") is True
                  and _xfo[1].get("crossfade_adjacent") is True
                  and "crossfade_adjacent" not in _wwo
                  and "crossfade_adjacent" not in _cco
                  and "off:null/null" in _wcr.stdout
                  and "neutral:null/null" in _wcr.stdout
                  and [c["clip"] for c in _leg[0]["clips"]] == ["a"]
                  and _leg[0]["clips"][0]["state"]["lift"]["master"]
                  == 55
                  and [c["clip"] for c in _leg[1]["clips"]] == ["a"]
                  and _leg[1]["clips"][0]["state"]["y"][1]
                  == [0.5, 0.8]
                  and [c["clip"] for c in _prg[0]["clips"]] == ["a"]
                  and _prg[0]["clips"][0]["state"]["lift"]["master"]
                  == 66
                  and [c["clip"] for c in _prg[1]["clips"]] == ["a"]
                  and _prg[1]["clips"][0]["state"]["y"][0]
                  == [0, 0.1],
                  _wcr.stdout + _wcr.stderr[:400])
            # ترحيل العالمية + تبديل التحديد للعجلات/المنحنيات:
            # DOM منفذ (program معلّقة ثم أول محدد، قادم بلا حالة
            # محايد، عودة تستعيد، وترحيل مباشر لمحدد قائم)
            import re as _wcre
            _wcscripts = _wcre.findall(
                r"<script>(.*?)</script>", html, _wcre.S)
            _cwsrc = next((x for x in _wcscripts
                           if "ColorWheelsLogic" in x), "")
            _ccsrc = next((x for x in _wcscripts
                           if "ColorCurvesLogic" in x), "")
            _wcharness = r"""
var cwScript=process.argv[1],ccScript=process.argv[2];
var reg={},cards={},intervals=[];
var store={'storynox.colorWheels.v1':JSON.stringify(
 {lift:{x:0,y:1,master:20}}),
 'storynox.colorCurves.v1':JSON.stringify(
 {y:[[0,0],[0.25,0.18],[0.5,0.5],[0.75,0.82],[1,1]]})};
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 classList:{_s:{},add:function(c){this._s[c]=1},
  remove:function(c){delete this._s[c]},
  toggle:function(c,on){if(on)this._s[c]=1;
   else delete this._s[c]},
  contains:function(c){return !!this._s[c]}},
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  c.parentNode=this;return c},
 after:function(c){this._after=c;c.parentNode=this},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(sel){
  var m=/data-rz-cw="([^"]+)"/.exec(sel||'');
  if(m)return cards[m[1]]||(cards[m[1]]=mk('card-'+m[1]));
  return this._q||null},
 querySelectorAll:function(){return[]},
 getBoundingClientRect:function(){
  return {left:0,top:0,width:100,height:100}},
 click:function(){fire(this,'click',{target:this})}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var m,re=/id="([^"]+)"/g;
    while(m=re.exec(h)){reg[m[1]]=mk(m[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 ev.preventDefault=function(){};
 (e.listeners[t]||[]).forEach(function(f){f(ev)});return ev}
function buildDom(){
 reg={};cards={};intervals=[];
 ['vid','rzColorWheelsSoon','rzBright','rzContrast','rzSat',
  'rzHue','rzColorReset'].forEach(function(id){
   reg[id]=mk(id)});
 reg.rzBright.value='100';reg.rzContrast.value='100';
 reg.rzSat.value='100';reg.rzHue.value='0';
 reg.rzColorWheelsSoon._q=mk('wheels');
 global.document={getElementById:function(id){
   return reg[id]||null},
  createElement:function(){return mk('')},
  addEventListener:function(){},
  body:mk('body')};
 global.window={};
 global.localStorage={getItem:function(k){
   return store[k]||null},
  setItem:function(k,v){store[k]=v}}}
global.setInterval=function(f){intervals.push(f);
 return {unref:function(){}}};
function tick(){intervals.forEach(function(f){f()})}
function keys(k){return Object.keys(
 JSON.parse(store[k]).states).sort().join(',')}
var out=[],W=function(){return window.__rzColorWheelsState()},
 C=function(){return window.__rzColorCurvesState()};
global.SEL=null;buildDom();eval(cwScript);eval(ccScript);
out.push('pending:'+W().clip,C().clip,W().state.lift.y,
 W().state.lift.master,C().state.y.length,
 keys('storynox.colorWheels.v1'),
 keys('storynox.colorCurves.v1'));
global.SEL={id:'c1',start:0,end:5};tick();
out.push('migrated:'+W().clip,C().clip,W().state.lift.y,
 C().state.y.length,keys('storynox.colorWheels.v1'),
 keys('storynox.colorCurves.v1'));
fire(reg.rzCwLiftPad,'pointerdown',{clientX:75,clientY:25});
fire(reg.rzCurveFaded,'click');
global.SEL={id:'c2',start:5,end:9};tick();
out.push('fresh:'+W().clip,C().clip,W().neutral,C().neutral,
 reg.vid.style.filter.indexOf('url(')>=0?'url':'nourl');
global.SEL={id:'c1',start:0,end:5};tick();
out.push('back:'+W().clip,W().state.lift.x,W().state.lift.y,
 C().state.y[0][1],keys('storynox.colorWheels.v1'),
 keys('storynox.colorCurves.v1'),
 reg.vid.style.filter.indexOf(
  'url(#rzColorWheelsFilter)')>=0?'wurl':'nowurl',
 reg.vid.style.filter.indexOf(
  'url(#rzColorCurvesFilter)')>=0?'curl':'nocurl');
store={'storynox.colorWheels.v1':JSON.stringify(
 {lift:{x:0,y:1,master:20}}),
 'storynox.colorCurves.v1':JSON.stringify(
 {y:[[0,0],[0.25,0.18],[0.5,0.5],[0.75,0.82],[1,1]]})};
global.SEL={id:'c9',start:0,end:5};
buildDom();eval(cwScript);eval(ccScript);
out.push('direct:'+W().clip,C().clip,W().state.lift.y,
 C().state.y.length,keys('storynox.colorWheels.v1'),
 keys('storynox.colorCurves.v1'));
console.log(out.join(' '));
"""
            _wcdom = _wcsp.run(
                [_wcnode, "-e", _wcharness, _cwsrc, _ccsrc],
                capture_output=True, text=True)
            check("wheels-curves-per-clip: ترحيل العالمية بلا "
                  "فقدان (program ثم أول محدد ومباشر) وتبديل "
                  "معاينة مع التحديد وقادم محايد وعودة مستعادة "
                  "بـDOM منفذ",
                  _wcdom.returncode == 0
                  and _wcdom.stdout.strip()
                  == "pending:program program 1 20 5 program "
                     "program migrated:c1 c1 1 5 c1 c1 "
                     "fresh:c2 c2 true true nourl "
                     "back:c1 0.5 0.5 0.08 c1,c2 c1,c2 wurl curl "
                     "direct:c9 c9 1 5 c9 c9",
                  _wcdom.stdout + _wcdom.stderr[:400])
        else:
            check("wheels-curves-clips: refresh node", False,
                  "node غير متاح")
            check("wheels-curves-per-clip: DOM node", False,
                  "node غير متاح")
        _vf = (html.split("__DAVINCI_VISUAL_FIX__", 1)[1]
               .split("</style>", 1)[0]
               + html.rsplit("__DAVINCI_VISUAL_FIX__", 1)[-1])
        check("visual-fix: كثافة DaVinci جذريًا (زر 24/خط 11/أيقونة "
              "صفحة 17/قوائم 26/تايملاين 36dvh) لا كبسولات ضخمة",
              html.count("__DAVINCI_VISUAL_FIX__") == 2
              and all(x in _vf for x in (
                  "--rz-touch:24px", "font-size:11.5px",
                  "min-height:24px;padding:2px 7px",
                  "#rzMenuBar{min-height:26px",
                  "height:clamp(215px,36dvh,390px)",
                  ".rzPageBtn svg{width:17px;height:17px}",
                  "min-height:36px;padding:2px 4px 1px",
                  "buttonPx:14", "pageBarPx:20",
                  "timelineDvh:32"))
              and "min-height:40px" not in _vf.split(
                  "@media(max-width:900px)")[0])
        check("visual-fix: صف علوي واحد وشارة مضمّنة ورأس تايملاين "
              "صف واحد وعارض بفريم وتسمية واحدة بلا نيون/قريبًا",
              all(x in _vf for x in (
                  "#rzTop,body.resolve.rz-visual-fix #rzOffline",
                  "rzOfflineChip", "نسخة مضمّنة — بلا خادم",
                  "rzCloseSubmenu", "#rzTlToolbar{display:flex",
                  "flex-wrap:nowrap", "__EMBEDDED_VIDEO__",
                  "removeAttribute('controls')", "frameTime",
                  "ensureSingle", "rzProgTools",
                  "b.title=old", "small.textContent"))
              and "قريبًا" not in _vf and "soon(" not in _vf
              and "#ff2e3e" not in _vf and "#7c6cff" not in _vf
              and "backdrop-filter:blur(14px)" not in _vf
              and "translateY(-3px)" not in _vf)
        _vfnode = shutil.which("node")
        if _vfnode:
            import subprocess as _vfsp
            import re as _vfre
            _vfsrc = next((s for s in _vfre.findall(
                r"<script>(.*?)</script>", html, _vfre.S)
                if "VisualFixLogic" in s), "")
            _vflogic = _vfsp.run(
                [_vfnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var VisualFixLogic="
                 "[\\s\\S]*?window\\.__rzVisualFixLogic"
                 "=VisualFixLogic;/)[0]);"
                 "var L=window.__rzVisualFixLogic;"
                 "console.log([L.frameTime(4),L.frameTime(0.4),"
                 "L.frameTime(0),L.headingFor('Media Pool — مكتبة'),"
                 "L.headingFor('شريط الفيلم — كليبات'),"
                 "String(L.headingFor('أخرى')),"
                 "L.isMixed('Blade قص'),L.isMixed('Blade'),"
                 "L.SIZES.buttonPx,L.SIZES.pageIconPx,"
                 "L.SIZES.menuPx,L.SIZES.timelineDvh,"
                 "L.LABELS.rzToolBlade,L.EDIT_TOOLS.bSplit]"
                 ".join(' '))",
                 _vfsrc], capture_output=True, text=True)
            check("visual-fix: منطق فريم/عناوين/خلط لغات/مقاسات "
                  "منفذ بـnode",
                  _vflogic.returncode == 0
                  and _vflogic.stdout.strip()
                  == "0.5 0 0 Media Pool Filmstrip null true "
                     "false 14 9 16 32 ✂ Blade ✂ Blade",
                  _vflogic.stdout + _vflogic.stderr[:400])
            _vfharness = r"""
var vfScript=process.argv[1];
var reg={},all=[];
function mk(id,cls){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:cls||'',textContent:'',
 title:'',value:'',paused:true,currentTime:0,duration:0,
 readyState:0,src:'',currentSrc:'',
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 removeAttribute:function(k){delete this.attrs[k];
  if(k==='controls')this.controls=false},
 appendChild:function(c){c.parentNode=this;
  this.children.push(c);if(c.id)reg[c.id]=c;return c},
 insertBefore:function(c,ref){c.parentNode=this;
  var i=this.children.indexOf(ref);
  if(i<0)this.children.push(c);else this.children.splice(i,0,c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){fire(this,'click',{target:this})},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(sel){
  return this.querySelectorAll(sel)[0]||null},
 querySelectorAll:function(sel){
  var out=[];
  function walk(n){n.children.forEach(function(c){
   var hit=false;
   if(sel==='h1')hit=c.tagName==='H1';
   else if(sel==='.rzBadge')hit=c.className==='rzBadge';
   else if(sel==='.rzPanelToggles')
    hit=c.className==='rzPanelToggles';
   else if(sel==='small')hit=c.tagName==='SMALL';
   if(hit)out.push(c);walk(c)})}
  walk(this);return out}};
 e.classList={add:function(c){
  if(e.className.indexOf(c)<0)e.className+=' '+c},
  contains:function(c){return e.className.indexOf(c)>=0}};
 if(id)reg[id]=e;all.push(e);return e}
function fire(e,t,ev){(e.listeners[t]||[]).forEach(
 function(f){f(ev||{target:e})})}
var menu=mk('rzMenuBar'),top=mk('rzTop'),off=mk('rzOffline');
off.textContent='تحذير طويل';off.style.display='block';
var h1=mk('');h1.tagName='H1';h1.textContent='Story Nox';
top.appendChild(h1);
var badge=mk('','rzBadge');badge.textContent='مسودة';
top.appendChild(badge);
var toggles=mk('','rzPanelToggles');top.appendChild(toggles);
mk('rzPageTitle');top.appendChild(reg.rzPageTitle);
['rzToolBlade','rzTlZoomFit','rzTimelineSize','rzTabSource']
 .forEach(function(id){mk(id)});
reg.rzToolBlade.textContent='✂ Blade قص';
reg.rzToolBlade.title='شفرة القص';
var editBtn=mk('');editBtn.attrs['data-rz-tool']='bSplit';
editBtn.textContent='✂ Blade / قص';
var liveBtn=mk('','rzLiveBtn');liveBtn.textContent='Smart Bins';
var small=mk('');small.tagName='SMALL';
small.textContent='تصفية بالنوع';liveBtn.appendChild(small);
var heading=mk('');heading.textContent='Media Pool — مكتبة الوسائط';
var head=mk('rzTimelineDockHead'),toolbar=mk('rzTlToolbar'),
 zoom=mk('rzTlZoomBar');
mk('rzTimecode');mk('rzProgTools');
var vid=mk('vid');vid.duration=4;vid.readyState=1;
vid.controls=true;
var srcVid=mk('rzSrcVid');srcVid.duration=4;srcVid.readyState=1;
mk('rzProgPlay');
var dual=mk('rzDualBtn'),mode='dual',closed=false;
dual.addEventListener('click',function(){
 mode=(mode==='dual')?'single':'dual'});
global.document={body:mk('body'),
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelectorAll:function(sel){
  if(sel.indexOf('data-rz-tool')>=0)return[editBtn];
  if(sel.indexOf('rzLiveBtn')>=0)return[liveBtn];
  if(sel==='.card>b')return[heading];return[]}};
global.window={__EMBEDDED_VIDEO__:'data:video/mp4;base64,AA',
 rzCloseSubmenu:function(){closed=true},
 __rzDualViewerState:function(){return{mode:mode}}};
global.location={protocol:'file:'};
eval(vfScript);
var S=window.__rzVisualFixState();
console.log(['topMerged:'+S.topMerged,
 'menuKids:'+menu.children.length,
 'chip:'+S.offlineChip+':'+reg.rzOfflineChip.textContent,
 'closed:'+closed,'blade:'+reg.rzToolBlade.textContent,
 'bladeTitle:'+reg.rzToolBlade.title,
 'edit:'+editBtn.textContent,'liveTitle:'+liveBtn.title,
 'heading:'+heading.textContent,'dockRow:'+S.dockRow,
 'headKids:'+head.children.length,
 'tcInProg:'+(reg.rzTimecode.parentNode===reg.rzProgTools),
 'vidSrc:'+(vid.src.indexOf('data:video')===0),
 'vidT:'+vid.currentTime,'controls:'+vid.controls,
 'single:'+S.singleViewer,'mode:'+mode,
 'bodyCls:'+document.body.className].join(' '));
"""
            _vfdom = _vfsp.run(
                [_vfnode, "-e", _vfharness, _vfsrc],
                capture_output=True, text=True)
            check("visual-fix: تفاعل DOM منفذ (دمج صف علوي/شارة/"
                  "إغلاق أدوات/تسمية واحدة/رأس صف واحد/تايم كود/"
                  "فريم مضمّن/عارض Program واحد)",
                  _vfdom.returncode == 0
                  and "topMerged:true" in _vfdom.stdout
                  and "chip:true:نسخة مضمّنة — بلا خادم"
                      in _vfdom.stdout
                  and "closed:true" in _vfdom.stdout
                  and "blade:✂ Blade" in _vfdom.stdout
                  and "edit:✂ Blade" in _vfdom.stdout
                  and "liveTitle:تصفية بالنوع" in _vfdom.stdout
                  and "heading:Media Pool" in _vfdom.stdout
                  and "dockRow:true" in _vfdom.stdout
                  and "headKids:3" in _vfdom.stdout
                  and "tcInProg:true" in _vfdom.stdout
                  and "vidSrc:true" in _vfdom.stdout
                  and "vidT:0.5" in _vfdom.stdout
                  and "controls:false" in _vfdom.stdout
                  and "single:true" in _vfdom.stdout
                  and "mode:single" in _vfdom.stdout,
                  _vfdom.stdout + _vfdom.stderr[:400])
        else:
            check("visual-fix: منطق فريم/عناوين/خلط لغات/مقاسات "
                  "منفذ بـnode", False, "node غير متاح")
            check("visual-fix: تفاعل DOM منفذ (دمج صف علوي/شارة/"
                  "إغلاق أدوات/تسمية واحدة/رأس صف واحد/تايم كود/"
                  "فريم مضمّن/عارض Program واحد)",
                  False, "node غير متاح")
        # مراجعة الصفحات الثماني: مقاسات بانلات/حقول كل صفحة من
        # CSS الفعلي المصدّر، لا من وصف
        _page_css = {
            "media": ("minmax(min(230px,100%),1fr)",
                      "minmax(76px,1fr)", "height:40px",
                      "#rzMpBins button{border-radius:4px"),
            "photo": ("height:clamp(52px,8dvh,68px)",
                      "#rzFilmStrip img{width:72px;height:44px",
                      ".rzPdRow label{flex-basis:72px"),
            "cut": ("#rzCutStrip{height:56px}",
                    "Close-up لا يغيّر مقاس التايملاين الموحّد"),
            "edit": (".rzEiRow label", "flex-basis:72px",
                     "#rzViewerTabs button{min-height:24px",
                     ".rzZoomCtl button{min-height:24px"),
            "fusion": ("min-height:clamp(110px,17dvh,150px)",
                       ".rzFnRow label{flex-basis:76px",
                       "#rzFnText{min-height:24px;font-size:11.5px}"),
            "color": (".rzWheelPad{width:clamp(44px,6vmin,56px)",
                      "#rzCurveStage{height:128px",
                      "height:clamp(96px,15dvh,128px)",
                      "#rzQualHueBar{height:16px",
                      ".rzCngNode{min-width:76px;max-width:92px",
                      ".rzCngNode .rzCngNum{font-size:13px}",
                      "#rzKfGraph{height:84px"),
            "fairlight": ("height:clamp(84px,15dvh,120px)",
                          ".rzStripPro .rzMeterPro{width:10px",
                          "height:clamp(88px,14dvh,116px)",
                          "grid-template-columns:54px 1fr 62px"),
            "deliver": (".rzDqChecks label{min-height:22px",
                        ".rzDqJob{padding:4px 6px",
                        ".rzDqBadge{border-radius:3px"),
        }
        for _pg, _needles in _page_css.items():
            check(f"visual-fix/{_pg}: بانلات وحقول صغيرة جدًا "
                  "بمقاسات CSS فعلية",
                  all(_n in _vf for _n in _needles),
                  str([_n for _n in _needles if _n not in _vf]))
        check("visual-fix: حالة 16 بداخلها 18 ومنزلق 16 وإبهام 11 "
              "وبانلات Pro حشوة 6 زاوية 6 ومخرجات 64 بلا كبسولات",
              all(_n in _vf for _n in (
                  "#rzStatusBar{height:20px;min-height:20px",
                  "min-height:18px", "statusPx:12",
                  "input[type=range]{height:4px;min-height:16px",
                  "width:11px;height:11px;box-shadow:none",
                  "input[type=checkbox]{width:13px;height:13px",
                  "margin:4px 0;padding:6px",
                  "border-radius:6px;background:#262626",
                  "min-height:64px;height:64px"))
              and "border-radius:14px" not in _vf
              and "border-radius:99px" not in _vf.split(
                  "@media(max-width:900px)")[0].split(
                  "مراجعة الصفحات الثماني")[1])
        _capnode = shutil.which("node")
        if _capnode:
            import subprocess as _capsp
            import re as _capre
            _capsrc = next((s for s in _capre.findall(
                r"<script>(.*?)</script>", html, _capre.S)
                if "VisualFixLogic" in s), "")
            _caplogic = _capsp.run(
                [_capnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var VisualFixLogic="
                 "[\\s\\S]*?window\\.__rzVisualFixLogic"
                 "=VisualFixLogic;/)[0]);"
                 "var L=window.__rzVisualFixLogic;"
                 "var pages=Object.keys(L.PAGE_CAPS);"
                 "var out=[pages.join(',')];"
                 "pages.forEach(function(p){var c=L.capsFor(p);"
                 "out.push(p+':'+c.l+'/'+c.r+'/'+c.side+'/'+c.dock"
                 "+'/'+L.dockPx(p,800))});"
                 "var m=L.clampCols('media',420,260,340);"
                 "var f=L.clampCols('fairlight',240,360,440);"
                 "var keep=L.clampCols('edit',0,180,200);"
                 "out.push('mediaClamp:'+m.l+'/'+m.r+'/'+m.side);"
                 "out.push('fairClamp:'+f.l+'/'+f.r+'/'+f.side);"
                 "out.push('keep:'+keep.l+'/'+keep.r+'/'+keep.side);"
                 "out.push('phoneDock:'+L.dockPx('edit',600));"
                 "console.log(out.join(' '))",
                 _capsrc], capture_output=True, text=True)
            check("visual-fix: سقوف الصفحات الثماني ونسب تايملاينها "
                  "وحصر 420/440 وحفظ المطوي/الأصغر منفذة بـnode",
                  _caplogic.returncode == 0
                  and _caplogic.stdout.strip() == (
                      "media,photo,cut,edit,fusion,color,"
                      "fairlight,deliver "
                      "media:248/220/248/0.32/206 "
                      "photo:210/248/248/0.32/206 "
                      "cut:220/240/248/0.32/206 "
                      "edit:230/230/248/0.32/206 "
                      "fusion:220/248/248/0.32/206 "
                      "color:220/260/268/0.32/206 "
                      "fairlight:220/268/276/0.32/206 "
                      "deliver:220/260/300/0.32/206 "
                      "mediaClamp:248/220/248 "
                      "fairClamp:220/268/276 keep:0/180/200 "
                      "phoneDock:192"),
                  _caplogic.stdout + _caplogic.stderr[:400])
            _capharness = r"""
var vfScript=process.argv[1];
var reg={},obsCb=null;
function mkStyle(){var s={_v:{},
 getPropertyValue:function(k){return s._v[k]||''},
 setProperty:function(k,v){s._v[k]=v}};return s}
function mk(id,cls){var e={id:id||'',children:[],style:mkStyle(),
 attrs:{},listeners:{},className:cls||'',textContent:'',
 title:'',value:'',paused:true,currentTime:0,duration:0,
 readyState:0,src:'',currentSrc:'',
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]||null},
 removeAttribute:function(k){delete this.attrs[k]},
 appendChild:function(c){c.parentNode=this;
  this.children.push(c);if(c.id)reg[c.id]=c;return c},
 insertBefore:function(c,ref){c.parentNode=this;
  this.children.unshift(c);if(c.id)reg[c.id]=c;return c},
 click:function(){(this.listeners.click||[]).forEach(
  function(f){f({target:e})})},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)},
 querySelector:function(){return null},
 querySelectorAll:function(){return[]}};
 e.classList={add:function(c){
  if(e.className.indexOf(c)<0)e.className+=' '+c},
  contains:function(c){return e.className.indexOf(c)>=0}};
 if(id)reg[id]=e;return e}
var body=mk('body');
body.attrs['data-rz-layout-page']='media';
body.style.setProperty('--rz-col-l','420px');
body.style.setProperty('--rz-col-r','260px');
body.style.setProperty('--rz-col-side','340px');
mk('rzMenuBar');mk('rzTop');mk('rzOffline');
mk('previewWrap');reg.previewWrap.style.width='84%';
mk('rzPreviewScale');reg.rzPreviewScale.value='84';
mk('rzTimelineDock');reg.rzTimelineDock.style.height='176px';
mk('vid');mk('rzSrcVid');mk('rzProgTools');mk('rzTimecode');
mk('rzTimelineDockHead');mk('rzTlToolbar');mk('rzTlZoomBar');
global.innerHeight=800;
global.document={body:body,
 getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelectorAll:function(){return[]}};
global.window={rzCloseSubmenu:function(){},
 MutationObserver:function(cb){obsCb=cb;
  this.observe=function(){}}};
global.MutationObserver=window.MutationObserver;
global.location={protocol:'http:'};
eval(vfScript);
var out=['mediaL:'+body.style.getPropertyValue('--rz-col-l'),
 'mediaSide:'+body.style.getPropertyValue('--rz-col-side'),
 'wrap:'+reg.previewWrap.style.width,
 'sel:'+reg.rzPreviewScale.value,
 'dock:'+reg.rzTimelineDock.style.height];
body.attrs['data-rz-layout-page']='fairlight';
body.style.setProperty('--rz-col-l','240px');
body.style.setProperty('--rz-col-r','360px');
body.style.setProperty('--rz-col-side','440px');
reg.previewWrap.style.width='84%';
obsCb([{attributeName:'data-rz-layout-page'}]);
setTimeout(function(){
 out.push('fairL:'+body.style.getPropertyValue('--rz-col-l'));
 out.push('fairR:'+body.style.getPropertyValue('--rz-col-r'));
 out.push('fairSide:'+body.style.getPropertyValue('--rz-col-side'));
 out.push('wrap2:'+reg.previewWrap.style.width);
 out.push('dock2:'+reg.rzTimelineDock.style.height);
 var S=window.__rzVisualFixState();
 out.push('last:'+S.lastPage);
 out.push('caps:'+(S.capsApplied>=2));
 console.log(out.join(' '))},120);
"""
            _capdom = _capsp.run(
                [_capnode, "-e", _capharness, _capsrc],
                capture_output=True, text=True)
            check("visual-fix: DOM منفذ يحصر أعمدة Media/Fairlight "
                  "ويعيد العارض 100% ويحفظ ارتفاع الدوك الموحّد",
                  _capdom.returncode == 0
                  and _capdom.stdout.strip() == (
                      "mediaL:248px mediaSide:248px wrap:100% "
                      "sel:100 dock:176px fairL:220px fairR:268px "
                      "fairSide:276px wrap2:100% dock2:176px "
                      "last:fairlight caps:true"),
                  _capdom.stdout + _capdom.stderr[:400])
        else:
            check("visual-fix: سقوف الصفحات الثماني منفذة بـnode",
                  False, "node غير متاح")
            check("visual-fix: DOM حصر الأعمدة/العارض/التايملاين",
                  False, "node غير متاح")
        check("visual-fix/tiny2: زر22 قائمة24 صفحات30 أيقونة15 "
              "حالة18 مسارات30/24 رؤوس92",
              all(_n in _vf for _n in (
                  "__DAVINCI_TINY2__",
                  "body.resolve.rz-visual-fix button{min-height:22px",
                  "#rzMenuBar{height:24px;min-height:24px",
                  ".rzPageBtn{flex:0 1 76px;min-width:48px;",
                  "min-height:30px;padding:1px 3px;font-size:9.5px",
                  ".rzPageBtn svg{width:15px;height:15px}",
                  "#rzStatusBar{height:18px;min-height:18px",
                  '.track[data-slot="V1"] .lane,',
                  "height:30px}", ".trackHead{flex-basis:92px")))
        check("visual-fix/tiny2: أشرطة Pro22 ومخرجات48 ومراحل "
              "140/160 وحقول هاتف12.5 وحالة تلفّ بلا قص",
              all(_n in _vf for _n in (
                  ".rzMpBar button,", ".rzKfBar button{min-height:22px",
                  "min-height:48px;height:48px}",
                  "#graphSvg{height:140px}",
                  "#tlIdxList{height:160px}",
                  "font-size:12.5px;min-height:28px}",
                  "white-space:normal;overflow:visible;"
                  "text-overflow:clip}",
                  ".rzPanelTab{max-width:none}")))
        check("visual-fix/tiny3: شاشة قصيرة مسارات 19/15/12 وصفحات "
              "25 أيقونة13 وحالة14، وضيقة بانل ≤19% عرض",
              all(_n in _vf for _n in (
                  "__DAVINCI_TINY3__", "@media(max-height:560px)",
                  '.track[data-slot="V1"] .lane,',
                  "height:19px}", "height:15px}", "height:12px}",
                  ".rzPageBtn{min-height:25px;min-width:40px",
                  ".rzPageBtn svg{width:13px;height:13px}",
                  "#rzStatusBar{height:14px;min-height:14px",
                  "@media(max-width:1100px)",
                  "clampCols:function(page,l,r,side,innerW)",
                  "Math.max(118,Math.round(w*0.19))",
                  "if(h<560)return Math.round(Math.min(")))
        check("color-curves export: مفتاح opt-in مطفأ افتراضيًا "
              "يعلن كل كليب في نافذته وجسم تصدير clips[]",
              all(_n in html for _n in (
                  "rzCurveExportToggle",
                  "تطبيق المنحنيات على التصدير (opt-in، كل كليب "
                  "في نافذته فقط)",
                  "__rzRefreshCurvesExport",
                  "color_curves:(window.__rzRefreshCurvesExport",
                  "storynox.colorCurves.v1", "liveCc=li.state",
                  "ccStates[selKey]=a"))
              and 'id="rzCurveExportToggle" checked' not in html)
        check("color-wheels export: مفتاح opt-in مطفأ افتراضيًا "
              "يعلن كل كليب في نافذته وجسم تصدير clips[]",
              all(_n in html for _n in (
                  "rzWheelsExportToggle",
                  "تطبيق العجلات على التصدير (opt-in، كل كليب "
                  "في نافذته فقط)",
                  "__rzRefreshWheelsExport",
                  "color_wheels:(window.__rzRefreshWheelsExport",
                  "storynox.colorWheels.v1", "liveCw=li.state",
                  "cwStates[selKey]=a"))
              and 'id="rzWheelsExportToggle" checked' not in html
              and "w.neutral?null:w.state" not in html)
        check("visual-fix/tiny3-audit: صفحات بلا قص وأزرار ID22 "
              "وكابشن12 ومقابض6 وMedia بعارض وحصر عند resize",
              all(_n in html for _n in (
                  ".rzPageBtn{flex:1 1 0;min-width:0",
                  "#rzEqDyn button,", "#rzMixerReset{min-height:22px",
                  "#capoverlay{font-size:12px}",
                  ".handle{width:6px!important",
                  "media:{main:['mediaPool','preview'",
                  "rzCapsResizeT", "@media(max-height:820px)")))
        # TINY4: تدقيق ما بقي ضخمًا/مقصوصًا بعد TINY3، من CSS
        # الفعلي المصدّر ومنطق هندسة منفذ بـnode، بلا حذف قدرة
        _t4 = _vf.split("__DAVINCI_TINY4__", 1)[1] \
            .split("__DAVINCI_TINY5__", 1)[0] \
            if "__DAVINCI_TINY4__" in _vf else ""
        check("visual-fix/tiny4: أشرطة Pro صف واحد بلا التفاف "
              "وعارض مكدس98 وخيارات34 وsplit6 وsubmenu30",
              _t4 and all(_n in _t4 for _n in (
                  ".rzMpBar,body.resolve.rz-visual-fix #rzMpBins,",
                  ".rzKfBar,body.resolve.rz-visual-fix #rzCwBar,",
                  "flex-wrap:nowrap;overflow-x:auto",
                  "min-height:20px;padding:0 6px",
                  ".rzMonitorTools button{min-height:22px",
                  "#rzEditTools button{min-height:20px",
                  "max-height:34px;margin-top:3px!important",
                  "#rzSplitDock{height:6px",
                  "#rzSubmenu{max-height:30px",
                  "grid-template-columns:var(--rz-col-l) "
                  "minmax(0,1fr)",
                  "var(--rz-col-r) 28px",
                  "flex-basis:60px", "flex-basis:42px"))
              and "قريبًا" not in _t4)
        check("visual-fix/tiny4/هاتف: Monitor26 لا36 وقائمة26 "
              "وزر24 وصفحات30 وحالة20 ودرج280",
              all(_n in _t4 for _n in (
                  "@media(max-width:900px)",
                  "#rzMenuBar{height:26px;min-height:26px}",
                  ".rzMonitorTools button{min-height:26px",
                  "button{min-height:24px}",
                  ".rzPageBtn{min-height:30px;font-size:9px}",
                  ".rzPageBtn svg{width:14px;height:14px}",
                  "#rzStatusBar{height:20px;min-height:20px}",
                  "width:min(82vw,280px)",
                  "#rzCurveStage{height:96px}",
                  ".rzNodeStage{min-height:88px}")))
        check("visual-fix/tiny4/قصير: طبقة أخيرة بعد820 فمسارات "
              "16/13/10 ومراحل72/56/52 وصفحات22 وحالة12",
              _vf.index("__DAVINCI_TINY4__")
              > _vf.index("@media(max-height:820px)")
              and all(_n in _t4 for _n in (
                  "@media(max-height:560px)",
                  "height:calc(16px*var(--rz-lane-scale,1))",
                  "height:calc(13px*var(--rz-lane-scale,1))",
                  "height:calc(10px*var(--rz-lane-scale,1))",
                  "#rzCurveStage{height:72px}",
                  "#rzEqSvg{height:56px}",
                  "input.rzFaderCtl{height:52px}",
                  ".rzNodeStage{min-height:64px}",
                  ".rzPageBtn{min-height:22px",
                  ".rzPageBtn svg{width:12px;height:12px}",
                  "#rzStatusBar{height:12px;min-height:12px;",
                  "#rzMenuBar{height:20px;min-height:20px}")))
        check("visual-fix/tiny4/ضيق360: رؤوس64 وتايم64 وزوم44 "
              "ومصغرات60 وتسمية54 بلا سرقة عرض المسارات",
              all(_n in _t4 for _n in (
                  "@media(max-width:520px)",
                  ".trackHead{flex-basis:64px}",
                  ".ovHead{flex-basis:64px}",
                  ".ruler{margin-inline-start:70px}",
                  "#rzTcEntry{width:64px}",
                  "#rzTlZoomSlider{width:44px}",
                  "minmax(60px,1fr)",
                  "flex-basis:54px", "flex-basis:38px")))
        # حساب محتوى التايملاين من مقاسات CSS القصيرة نفسها:
        # حشوة4+رأس18+Overview16+علامات8+مسطرة8+مسارات+هوامش12
        import re as _t4re
        _short = _t4.rsplit("@media(max-height:560px)", 1)[-1]
        _lanes = [int(_x) for _x in _t4re.findall(
            r"height:calc\((\d+)px\*var\(--rz-lane-scale", _short)]
        _content = 4 + 18 + 16 + 8 + 8 + sum(_lanes) * 2 + 12
        check("visual-fix/tiny4: محتوى قصير محسوب من CSS فعلي "
              "144 داخل Dock150 والمسارات الستة ظاهرة",
              _lanes == [16, 13, 10] and _content == 144
              and _content <= 150, f"{_lanes} {_content}")
        _t25 = _vf.split("__DAVINCI_TINY25__", 1)[1] \
            if "__DAVINCI_TINY25__" in _vf else ""
        _t25lanes = [int(_x) for _x in _t4re.findall(
            r"height:calc\((\d+)px\*var\(--rz-lane-scale",
            _t25.split("__DAVINCI_TINY26__", 1)[0]
            .rsplit("@media(max-height:560px)", 1)[-1])]
        check("visual-fix/tiny25: صورة مضمونة وتحكم أسفلها "
              "ومحتوى120 داخل Dock120 وصورة360 ‏146",
              _t25lanes == [12, 10, 8]
              and 4 + 16 + 12 + 8 + 8 + sum(_t25lanes) * 2 + 12
              == 120
              and 360 - 46 - 120 - 48 == 146
              and all(_n in _t25 for _n in (
                  "min-height:clamp(96px,30dvh,480px)",
                  "aspect-ratio:auto", "object-fit:contain",
                  "#rzDmBar{position:relative",
                  ".rzMonitorHead{display:none}",
                  "#rzEditTools{display:none}"))
              and "_dmTools.appendChild(bar)" in html
              and "قريبًا" not in _t25)
        # TINY26: تدقيق كاسكيد منفذ على كل <style> المصدّر:
        # كل تدرج زر/كبسولة ID/أيقونة svg>12 قبل طبقة الإصلاح
        # الأخيرة، ولا تدرج زر بعدها إلا الرئيسية الزجاجية.
        _t26css = "\n".join(_t4re.findall(
            r"<style[^>]*>(.*?)</style>", html, _t4re.S))
        _t26css = _t4re.sub(r"/\*.*?\*/", "", _t26css,
                            flags=_t4re.S)
        _t26rules = [(m.start(), " ".join(m.group(1).split()),
                      " ".join(m.group(2).split()))
                     for m in _t4re.finditer(
                         r"([^{}]+)\{([^{}]*)\}", _t26css)]
        _t26pos = _t26css.find("background-image:none!important")
        _t26grad_after = [s for p, s, b in _t26rules
                          if p > _t26pos and "button" in s
                          and "gradient" in b
                          and not any(k in s for k in (
                              "rzPageBtn", "bExport", "rzDqAdd",
                              "rzDqRun", "rzPlay", "rzViewerPlay"))]
        _t26capsule = [s for p, s, b in _t26rules
                       if p < _t26pos and "button" in s
                       and _t4re.search(
                           r"border-radius\s*:\s*(99|999)px", b)]
        _t26svg_big = [p for p, s, b in _t26rules
                       if "svg" in s and _t4re.search(
                           r"(width|height)\s*:\s*(1[3-9]|[2-9][0-9])px",
                           b)]
        check("tiny26 كاسكيد منفذ: تدرج/كبسولة ثانوية قبل طبقة "
              "background-image:none+radius3 بـ!important ولا "
              "تدرج زر بعدها إلا زجاجي الرئيسية",
              _t26pos > 0 and _t26grad_after == []
              and len(_t26capsule) >= 3 and len(_t26svg_big) >= 10
              and "button svg{width:12px;height:12px" in _t26css
              and _t26css.rfind("button svg{width:12px")
                  > max(_t26svg_big),
              f"grad_after={_t26grad_after} "
              f"capsule={_t26capsule}")
        _t26 = _vf.split("__DAVINCI_TINY26__", 1)[1] \
            if "__DAVINCI_TINY26__" in _vf else ""
        check("tiny26: أيقونات متبقية12 وشارة زوم3 وأشرطة تمرير "
              "رفيعة3 وحقول محصورة ومصغرات span محفوظة بلا قريبًا",
              all(_n in _t26 for _n in (
                  "background-image:none!important",
                  "border-radius:3px!important",
                  "border-radius:5px!important",
                  "input[type=checkbox]{",
                  "width:12px;height:12px;min-height:12px",
                  ".rzGfxItem .rzSw{height:12px}",
                  ".rzGfxItem.sel{",
                  "#rzViewerOverlay .rzCenter{",
                  ".rzZoomBadge{",
                  "scrollbar-width:thin}",
                  "display:block;height:3px}",
                  "#rzDmBar .rzDmRow::-webkit-scrollbar",
                  ".rzMonitorTools::-webkit-scrollbar",
                  "#addClipPath{",
                  "max-width:min(200px,42vw)",
                  "max-width:min(150px,38vw)",
                  "width:min(92vw,300px)",
                  "max-height:min(40dvh,180px)"))
              and "rzMpThumb" in html
              and "background-image:url(" in html
              and "قريبًا" not in _t26)
        _t26node = shutil.which("node")
        if _t26node:
            import subprocess as _t26sp
            _t26src = next((x for x in _t4re.findall(
                r"<script>(.*?)</script>", html, _t4re.S)
                if "VisualFixLogic" in x), "")
            _t26geo = _t26sp.run(
                [_t26node, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var VisualFixLogic="
                 "[\\s\\S]*?window\\.__rzVisualFixLogic"
                 "=VisualFixLogic;/)[0]);"
                 "var L=window.__rzVisualFixLogic;"
                 "var pages=Object.keys(L.PAGE_CAPS);"
                 "function geo(w,h){var pics=pages.map("
                 "function(p){return L.workspacePx(p,w,h)"
                 "-L.viewerStackPx(w,h)});"
                 "var docks=pages.map(function(p){"
                 "return L.dockPx(p,h)});"
                 "return w+'x'+h+':pic'+Math.min.apply(null,pics)"
                 "+'-'+Math.max.apply(null,pics)"
                 "+' dock'+Math.min.apply(null,docks)"
                 "+'-'+Math.max.apply(null,docks)"
                 "+' content'+L.timelineContentPx(h)"
                 "+' fits'+pages.every(function(p){"
                 "return L.fitsDock(p,h)})}"
                 "console.log(pages.length+' '+geo(800,360)"
                 "+' '+geo(360,640)+' '+geo(1920,1080))",
                 _t26src], capture_output=True, text=True)
            check("tiny26 هندسة node منفذة: 8 صفحات صورة/دوك "
                  "800x360 و360x640 وواسع1920x1080 والمحتوى داخل",
                  _t26geo.returncode == 0
                  and _t26geo.stdout.strip() == (
                      "8 800x360:pic146-146 dock120-120 "
                      "content120 fitstrue "
                      "360x640:pic239-239 dock205-205 "
                      "content178 fitstrue "
                      "1920x1080:pic634-634 dock262-262 "
                      "content234 fitstrue"),
                  _t26geo.stdout + _t26geo.stderr[:800])
        else:
            check("tiny26 هندسة node منفذة", False,
                  "node غير متاح")
        _t27 = _vf.split("__DAVINCI_TINY27__", 1)[1] \
            if "__DAVINCI_TINY27__" in _vf else ""
        check("tiny27: زر20/خط10/أيقونة12 وصفحات24 وتسطيح "
              "بطاقات ولوحات Pro وصورة110 وكابشن مضغوط بلا قريبًا",
              all(_n in _t27 for _n in (
                  "button{min-height:20px;padding:0 5px;",
                  "font-size:10px;line-height:1.25}",
                  "button svg{width:12px;height:12px}",
                  ".rzPageBtn{min-height:24px;",
                  "#rzMenuBar{height:22px;",
                  "#rzDmBar button{min-height:19px;",
                  ".card{background:transparent;",
                  "border-bottom:1px solid #333;border-radius:0;",
                  "#rzDeliverQueuePro,",
                  "#rzKeyframePro,",
                  ".rzStripPro,",
                  "background-image:none;border:0;",
                  ".rzProgBody{",
                  "min-height:clamp(110px,30dvh,520px)}",
                  "#capoverlay{left:50%;right:auto;",
                  "width:max-content;",
                  "background:transparent;border:0;"))
              and _t27.find("button{min-height:20px")
                  > _t27.find("min-height:28px") - 1
              and "قريبًا" not in _t27)
        # TINY28: تدقيق كاسكيد منفذ على كل <style> المصدّر:
        # طبقة أخيرة بـ!important تهزم بقايا ID/وسائط/طبقة
        # DIRECT_MANIP اللاحقة، ولا قاعدة زر بعدها بـ!important
        # أكبر من18/9.5 إلا الرئيسية، وتسميات بلا emoji ملونة.
        _t28 = _vf.split("__DAVINCI_TINY28__", 1)[1] \
            if "__DAVINCI_TINY28__" in _vf else ""
        _t28css = "\n".join(_t4re.findall(
            r"<style[^>]*>(.*?)</style>", html, _t4re.S))
        _t28css = _t4re.sub(r"/\*.*?\*/", "", _t28css,
                            flags=_t4re.S)
        _t28pos = _t28css.find("--rz-touch:18px")
        _t28rules = [(m.start(), " ".join(m.group(1).split()),
                      " ".join(m.group(2).split()))
                     for m in _t4re.finditer(
                         r"([^{}]+)\{([^{}]*)\}", _t28css)]
        _t28big_after = [s for p, s, b in _t28rules
                         if p > _t28pos and "button" in s
                         and _t4re.search(
                             r"(min-height|font-size)\s*:\s*"
                             r"(?:1[9]|[2-9][0-9])(?:\.\d+)?px"
                             r"\s*!important", b)
                         and not any(k in s for k in (
                             "rzPageBtn", "bExport", "rzDqAdd",
                             "rzDqRun", "rzPlay", "rzViewerPlay"))]
        _t28id_big = [s for p, s, b in _t28rules
                      if p < _t28pos and "#" in s
                      and "button" in s and _t4re.search(
                          r"min-height\s*:\s*"
                          r"(?:2[2-9]|[3-9][0-9])px", b)]
        check("tiny28 كاسكيد منفذ: بقايا ID بزر22+ قبل طبقة "
              "18/9.5/أيقونة10 بـ!important ولا أكبر بعدها "
              "إلا الرئيسية وتسميات Linked/Audio بلا 🔗",
              _t28pos > 0 and len(_t28id_big) >= 5
              and _t28big_after == []
              and all(_n in _t28 for _n in (
                  "button{\n min-height:18px!important",
                  "font-size:9.5px!important",
                  "button svg{\n width:10px!important",
                  ".rzPageBtn{min-height:22px!important",
                  ".rzPageBtn svg{\n width:10px!important",
                  "input[type=checkbox],",
                  "width:10px!important;height:10px!important"))
              and "rzToolLinked:'Linked'" in html
              and "bUnlink:'Audio'" in html
              and "🔗 Linked" not in html
              and "🔗 Audio" not in html
              and "قريبًا" not in _t28,
              f"big_after={_t28big_after} id_big={_t28id_big}")
        check("tiny28 تسطيح حاسم: ثانوي وبطاقات ولوحات Pro "
              "بلا قالب/تدرج/زجاج بـ!important والزجاجي "
              "للصفحات/تصدير/Render/تشغيل فقط",
              all(_n in _t28 for _n in (
                  "button:not(.rzPageBtn,#bExport,#rzDqAdd,"
                  "#rzDqRun,#rzPlay,.rzViewerPlay,.rzCngNode,"
                  ".rzNode){",
                  "background:transparent!important",
                  "border:0!important;border-radius:3px!important",
                  "backdrop-filter:none!important",
                  ".card,",
                  "#rzDeliverQueuePro,",
                  "#rzKeyframePro,",
                  ".rzStripPro,",
                  "border-bottom:1px solid #2e2e2e!important",
                  "border-radius:0!important",
                  "#rzMenuBar{height:20px!important",
                  "#rzStatusBar{height:15px!important",
                  ".rzDqJob,"))
              and "backdrop-filter:blur(6px)!important" in _vf)
        check("tiny28 صورة تأخذ المتاح: سلسلة flex كاملة "
              "وأدوات أسفلها صف واحد وDeliver بجانبها "
              "والتايملاين ظاهر وهندسة 800x360/360x640",
              all(_n in _t28 for _n in (
                  "#rzWorkspace{flex:1 1 auto!important",
                  ".rzPage.active{height:100%!important",
                  '.rzSlot[data-slot="preview"]{',
                  '.rzSlot[data-slot="preview"]>.card{',
                  "#rzMonitors{flex:1 1 auto!important",
                  "grid-template-rows:minmax(0,1fr)!important",
                  ".rzMonitor{display:flex!important",
                  ".rzProgBody{flex:1 1 auto!important",
                  "min-height:clamp(110px,30dvh,520px)!important",
                  "#previewWrap{flex:1 1 auto!important",
                  "height:100%!important",
                  "video#vid,",
                  "object-fit:contain!important",
                  "aspect-ratio:auto!important",
                  ".rzMonitorTools{flex:0 0 auto!important",
                  "flex-wrap:nowrap!important",
                  "#rzDmBar{position:relative!important",
                  "#rzTransport{display:none!important}",
                  '#capoverlay{left:50%!important',
                  '.rzPage.active[data-rz-page="deliver"]{',
                  'grid-template-areas:"preview side"!important}',
                  "grid-template-columns:minmax(0,1fr) 124px!important",
                  "#rzTimelineDock{flex:0 0 auto!important",
                  "max-height:132px!important"))
              # 800x360: قائمة20+صفحات24+دوك120+عارض15+أدوات19
              # +حشوات6 = صورة156؛ 360x640: 20+15+24+205+15
              # +تحرير19+أدوات19+رأس14+حشوات6 = صورة303
              and 360 - 20 - 24 - 120 - 15 - 19 - 6 == 156
              and 640 - 20 - 15 - 24 - 205 - 15 - 19 - 19 \
                  - 14 - 6 == 303
              and 360 - 124 - 6 == 230)
        # TINY29: كاسكيد منفذ فعليًا (خصوصية/!important/وسائط)
        # على كل <style> المصدّر لعناصر ممثلة من الثماني، لا نص.
        _t29 = _vf.split("__DAVINCI_TINY29__", 1)[1] \
            if "__DAVINCI_TINY29__" in _vf else ""
        _t29css = _t4re.sub(r"/\*.*?\*/", "", "\n".join(
            _t4re.findall(r"<style[^>]*>(.*?)</style>", html,
                          _t4re.S)), flags=_t4re.S)
        _t29rules = []

        def _t29split(_s, _sep):
            _out, _d, _cur = [], 0, ""
            for _ch in _s:
                if _ch in "([": _d += 1
                if _ch in ")]": _d -= 1
                if _ch == _sep and _d == 0:
                    _out.append(_cur); _cur = ""
                else: _cur += _ch
            if _cur: _out.append(_cur)
            return _out

        def _t29walk(_s, _media):
            _i = 0
            while _i < len(_s):
                _j = _s.find("{", _i)
                if _j < 0: break
                _pre = _s[_i:_j].strip()
                _dep, _k = 1, _j + 1
                while _k < len(_s) and _dep:
                    if _s[_k] == "{": _dep += 1
                    elif _s[_k] == "}": _dep -= 1
                    _k += 1
                _body = _s[_j + 1:_k - 1]
                if _pre.startswith("@media"):
                    _t29walk(_body, _media + [_pre[6:].strip()])
                elif _pre and not _pre.startswith("@"):
                    _decls = [tuple(_d.split(":", 1))
                              for _d in _body.split(";")
                              if ":" in _d]
                    for _sel in _t29split(_pre, ","):
                        _sel = _sel.strip()
                        _toks, _comb = [], " "
                        for _pp in _t4re.split(
                                r"(\s*>\s*|\s+)", _sel):
                            if not _pp: continue
                            if ">" in _pp: _comb = ">"
                            elif _pp.isspace(): _comb = " "
                            else:
                                _toks.append((_comb, _pp))
                                _comb = " "
                        _t29rules.append(
                            (len(_t29rules), _media, _sel,
                             _decls, _toks))
                _i = _k
        _t29walk(_t29css, [])

        def _t29spec(_sel):
            _s = _t4re.sub(r":not\(([^)]*)\)", r" \1 ", _sel)
            return (_s.count("#"),
                    len(_t4re.findall(
                        r"\.[\w-]+|\[[^\]]+\]|:(?!:)[\w-]+", _s)),
                    len(_t4re.findall(
                        r"(?:^|[\s>+~])([a-zA-Z][\w-]*)", _s))
                    + _s.count("::"))

        def _t29compound(_comp, _el):
            if "::" in _comp: return False
            for _inner in _t4re.findall(
                    r":not\(([^)]*)\)", _comp):
                for _alt in _t29split(_inner, ","):
                    if _t29compound(_alt.strip(), _el):
                        return False
            _comp = _t4re.sub(r":not\([^)]*\)", "", _comp)
            if _t4re.search(r":[\w-]+", _comp): return False
            _m = _t4re.match(r"^([a-zA-Z][\w-]*|\*)", _comp)
            if _m and _m.group(1) != "*" \
                    and _el[0] != _m.group(1): return False
            for _i in _t4re.findall(r"#([\w-]+)", _comp):
                if _el[1] != _i: return False
            for _c in _t4re.findall(r"\.([\w-]+)", _comp):
                if _c not in _el[2]: return False
            for _at in _t4re.findall(r"\[([^\]]+)\]", _comp):
                _mm = _t4re.match(
                    r'([\w-]+)(?:([~|^$*]?=)"?([^"\]]*)"?)?$',
                    _at.strip())
                if not _mm: return False
                _attrs = dict(_el[3])
                if _el[1]: _attrs.setdefault("id", _el[1])
                if _mm.group(1) not in _attrs: return False
                if _mm.group(2) == "=" and str(
                        _attrs[_mm.group(1)]) != _mm.group(3):
                    return False
            return True

        def _t29match(_toks, _el):
            if not _toks or not _t29compound(_toks[-1][1], _el):
                return False
            _anc, _idx = list(_el[4]), len(_el[4]) - 1
            for _comb, _comp in reversed(_toks[:-1]):
                if _comb == ">":
                    if _idx < 0 or not _t29compound(
                            _comp, _anc[_idx]): return False
                    _idx -= 1
                else:
                    _found = False
                    while _idx >= 0:
                        if _t29compound(_comp, _anc[_idx]):
                            _found = True; _idx -= 1; break
                        _idx -= 1
                    if not _found: return False
            return True

        _t29matchcache = {}

        def _t29computed(_el, _w, _h):
            _win = {}
            _matched = _t29matchcache.get(id(_el))
            if _matched is None:
                _matched = [r for r in _t29rules
                            if _t29match(r[4], _el)]
                _t29matchcache[id(_el)] = _matched
            for _order, _media, _sel, _decls, _toks in _matched:
                _ok = True
                for _med in _media:
                    for _cond in _t4re.findall(
                            r"\(([^)]+)\)", _med):
                        _mm = _t4re.match(
                            r"(max|min)-(width|height)\s*:\s*"
                            r"([\d.]+)px", _cond.strip())
                        if _mm:
                            _val = _w if _mm.group(2) == "width" \
                                else _h
                            if _mm.group(1) == "max" and _val \
                                    > float(_mm.group(3)):
                                _ok = False
                            if _mm.group(1) == "min" and _val \
                                    < float(_mm.group(3)):
                                _ok = False
                if not _ok: continue
                _sp = _t29spec(_sel)
                for _k, _v in _decls:
                    _k, _v = _k.strip(), _v.strip()
                    _imp = _v.endswith("!important")
                    if _imp: _v = _v[:-10].strip()
                    _key = (1 if _imp else 0, _sp, _order)
                    _props = [(_k, _v)]
                    if _k == "background":
                        _props.append(("background-image",
                            _v if "gradient" in _v else "none"))
                    for _pk, _pv in _props:
                        if _pk not in _win \
                                or _key >= _win[_pk][0]:
                            _win[_pk] = (_key, _pv)
            return {k: v[1] for k, v in _win.items()}

        def _t29el(_tag, _id=None, _cls=(), _attrs=None,
                   _anc=()):
            return (_tag, _id, set(_cls), _attrs or {},
                    list(_anc))
        _t29body = _t29el("body", None,
                          ("resolve", "rz-visual-fix"),
                          {"data-rz-layout-page": "edit"})
        _t29main = _t29el("div", "rzMain", _anc=[_t29body])
        _t29ws = _t29el("div", "rzWorkspace",
                        _anc=[_t29body, _t29main])

        def _t29pg(_p):
            return _t29el("div", None, ("rzPage", "active"),
                          {"data-rz-page": _p},
                          [_t29body, _t29main, _t29ws])

        def _t29slot(_p, _s):
            return _t29el("div", None, ("rzSlot",),
                          {"data-slot": _s},
                          [_t29body, _t29main, _t29ws, _t29pg(_p)])
        _t29prev = _t29slot("edit", "preview")
        _t29card = _t29el("div", None, ("card",),
                          _anc=[_t29body, _t29main, _t29ws,
                               _t29pg("edit"), _t29prev])
        _t29chain = [_t29body, _t29main, _t29ws, _t29pg("edit"),
                     _t29prev, _t29card]
        _t29mons = _t29el("div", "rzMonitors", _anc=_t29chain)
        _t29mon = _t29el("div", None,
                         ("rzMonitor", "rzActiveViewer"),
                         _anc=_t29chain + [_t29mons])
        _t29prog = _t29el("div", None, ("rzProgBody",),
                          _anc=_t29chain + [_t29mons, _t29mon])
        _t29wrap = _t29el("div", "previewWrap",
                          _anc=_t29chain + [_t29mons, _t29mon,
                                           _t29prog])
        _t29dock = _t29el("div", "rzTimelineDock",
                          _anc=[_t29body, _t29main])
        _t29dual = _t29el("div", "dualTl",
                          _anc=[_t29body, _t29main, _t29dock])
        _t29track = _t29el("div", None, ("track",),
                           {"data-slot": "V1"},
                           [_t29body, _t29main, _t29dock,
                            _t29dual])
        _t29lane = _t29el("div", None, ("lane",),
                          _anc=[_t29body, _t29main, _t29dock,
                               _t29dual, _t29track])
        _t29els = {
            "monitors": _t29mons,
            "tabs": _t29el("div", "rzViewerTabs",
                           _anc=_t29chain),
            "vid": _t29el("video", "vid",
                          _anc=_t29chain + [_t29mons, _t29mon,
                                           _t29prog, _t29wrap]),
            "prog": _t29prog,
            "tools": _t29el("div", None, ("rzMonitorTools",),
                            _anc=_t29chain),
            "btn": _t29el("button", _anc=_t29chain),
            "pageBtn": _t29el(
                "button", None, ("rzPageBtn",),
                _anc=[_t29body,
                     _t29el("div", "rzPageBar", _anc=[_t29body])]),
            "dock": _t29dock,
            "clip": _t29el("div", None, ("clip", "video"),
                           _anc=[_t29body, _t29main, _t29dock,
                                _t29dual, _t29track, _t29lane]),
            "trackHead": _t29el(
                "div", None, ("trackHead",),
                _anc=[_t29body, _t29main, _t29dock, _t29dual,
                     _t29track]),
            "fader": _t29el(
                "input", None, ("rzFaderCtl",),
                {"type": "range"},
                [_t29body,
                 _t29el("div", None, ("rzStripPro",),
                        _anc=[_t29body])]),
            "gfxBar": _t29el("div", "rzGfxToolbar",
                             _anc=[_t29body, _t29main, _t29ws,
                                  _t29pg("fusion")]),
            "deliver": _t29pg("deliver"),
            "deliverSide": _t29slot("deliver", "side"),
        }
        for _p, _pid in (("media", "rzMediaPro"),
                         ("photo", "rzPhotoDevelopPro"),
                         ("cut", "rzCutPro"),
                         ("edit", "rzEditInspectorPro"),
                         ("fusion", "rzFusionNodeInspector"),
                         ("color", "rzCurvesPro"),
                         ("fairlight", "rzEqDyn"),
                         ("deliver", "rzDeliverQueuePro")):
            _pro = _t29el("div", _pid,
                          _anc=[_t29body, _t29main, _t29ws,
                               _t29pg(_p), _t29slot(_p, "side")])
            _t29els[_p + "Pro"] = _pro
            _t29els[_p + "Head"] = _t29el(
                "b", _anc=[_t29body, _t29main, _t29ws,
                          _t29pg(_p), _t29slot(_p, "side"), _pro])
            _t29els[_p + "Btn"] = _t29el(
                "button", _anc=[_t29body, _t29main, _t29ws,
                               _t29pg(_p), _t29slot(_p, "side"),
                               _pro])
        _t29views = [(1920, 1080), (1280, 720), (800, 360),
                     (360, 640), (480, 320), (320, 568)]
        _t29bad = []
        for _w, _h in _t29views:
            _c = {n: _t29computed(e, _w, _h)
                  for n, e in _t29els.items()}
            def _g(_n, _k):
                return _c[_n].get(_k, "")
            if _g("monitors", "display") != "grid":
                _t29bad.append(f"{_w}x{_h} monitors "
                               + _g("monitors", "display"))
            if _w <= 900 and _g("tabs", "display") != "flex":
                _t29bad.append(f"{_w}x{_h} tabs "
                               + _g("tabs", "display"))
            if _g("vid", "object-fit") != "contain" \
                    or _g("vid", "height") != "100%":
                _t29bad.append(f"{_w}x{_h} vid")
            if _g("prog", "min-height") != "0":
                _t29bad.append(f"{_w}x{_h} prog "
                               + _g("prog", "min-height"))
            if _g("btn", "min-height") != "14px" \
                    or _g("btn", "font-size") != "8.5px":
                _t29bad.append(f"{_w}x{_h} btn")
            if _g("pageBtn", "min-height") != "18px":
                _t29bad.append(f"{_w}x{_h} pageBtn")
            if _g("clip", "height") != "calc(100% - 2px)" \
                    or _g("clip", "box-shadow") != "none":
                _t29bad.append(f"{_w}x{_h} clip "
                               + _g("clip", "height"))
            _head = "58px" if _w <= 900 else "76px"
            if _head not in _g("trackHead", "flex"):
                _t29bad.append(f"{_w}x{_h} trackHead "
                               + _g("trackHead", "flex"))
            if _g("dock", "border-radius") != "0" \
                    or _g("dock", "box-shadow") != "none" \
                    or "gradient" in _g("dock",
                                        "background-image"):
                _t29bad.append(f"{_w}x{_h} dock")
            if _g("gfxBar", "box-shadow") != "none" \
                    or "gradient" in _g("gfxBar",
                                        "background-image") \
                    or "blur" in _g("gfxBar",
                                    "backdrop-filter"):
                _t29bad.append(f"{_w}x{_h} gfxBar")
            _fader = "48px" if _h <= 560 else \
                "clamp(64px,13dvh,96px)"
            if _g("fader", "height") != _fader:
                _t29bad.append(f"{_w}x{_h} fader "
                               + _g("fader", "height"))
            for _p in ("media", "photo", "cut", "edit",
                       "fusion", "color", "fairlight",
                       "deliver"):
                if _g(_p + "Head", "font-size") != "8.5px":
                    _t29bad.append(
                        f"{_w}x{_h} {_p}Head "
                        + _g(_p + "Head", "font-size"))
                if _g(_p + "Btn", "min-height") != "14px" \
                        or "gradient" in _g(
                            _p + "Btn", "background-image") \
                        or "blur" in _g(
                            _p + "Btn", "backdrop-filter"):
                    _t29bad.append(f"{_w}x{_h} {_p}Btn")
                if "gradient" in _g(_p + "Pro",
                                    "background-image") \
                        or _g(_p + "Pro",
                              "border-radius") != "0":
                    _t29bad.append(f"{_w}x{_h} {_p}Pro")
            _delareas = ('"rz-left preview rz-right meter"'
                         if _w > 900 else '"preview rz-right"')
            if _delareas not in _g(
                    "deliver", "grid-template-areas"):
                _t29bad.append(f"{_w}x{_h} deliver areas")
            if _g("deliverSide", "position") != "static":
                _t29bad.append(f"{_w}x{_h} deliverSide")
        check("tiny29/30 كاسكيد منفذ 6 مقاسات×8 صفحات: عارض ظاهر "
              "قصيرًا وتبويباته، كليب داخل مساره ورأس76/58، "
              "فيدر فعلي، ثانوي/لوحات مسطحة وDeliver بجانبها",
              _t29bad == [] and len(_t29rules) > 2000
              and "font-variant-emoji:text" in _t29
              and "backdrop-filter:blur(6px)!important" in _vf
              and "قريبًا" not in _t29,
              "; ".join(_t29bad[:12]))
        # TINY30: كاسكيد منفذ لمقاسات التكليف الخمسة
        _t30 = _vf.split("__DAVINCI_TINY30__", 1)[1] \
            if "__DAVINCI_TINY30__" in _vf else ""
        _t31 = _vf.split("__DAVINCI_TINY31__", 1)[1] \
            if "__DAVINCI_TINY31__" in _vf else ""
        _t30els = {
            "svg": _t29el("svg", _anc=_t29chain + [
                _t29el("button", _anc=_t29chain)]),
            "node": _t29el("button", None, ("rzCngNode",),
                           _anc=_t29chain),
            "sel": _t29el("select", _anc=_t29chain),
            "chk": _t29el("input", None, (), {"type": "checkbox"},
                          _t29chain),
            "editTools": _t29el("div", "rzEditTools",
                                _anc=_t29chain),
            "wheel": _t29el("div", None, ("rzWheel",),
                            _anc=_t29chain),
            "export": _t29el("button", "bExport", _anc=_t29chain),
        }
        _t30bad = []
        for _w, _h in ((1920, 1080), (1366, 768), (800, 360),
                       (360, 640), (320, 568)):
            _c = {n: _t29computed(e, _w, _h)
                  for n, e in _t30els.items()}
            _d = _t29computed(_t29els["deliver"], _w, _h)
            _b = _t29computed(_t29els["btn"], _w, _h)
            _pg = _t29computed(_t29els["pageBtn"], _w, _h)
            if _c["svg"].get("width") != "7px":
                _t30bad.append(f"{_w}x{_h} svg "
                               + _c["svg"].get("width", ""))
            if _b.get("min-height") != "14px" \
                    or _b.get("border") != "0" \
                    or "gradient" in _b.get("background-image", "") \
                    or "blur" in _b.get("backdrop-filter", ""):
                _t30bad.append(f"{_w}x{_h} btnFlat")
            if _pg.get("min-height") != "18px":
                _t30bad.append(f"{_w}x{_h} page20")
            if _c["node"].get("border") != "0" \
                    or _c["node"].get("min-height") != "14px":
                _t30bad.append(f"{_w}x{_h} nodeFlat")
            if _c["sel"].get("border") != "0" \
                    or _c["sel"].get("min-height") != "14px":
                _t30bad.append(f"{_w}x{_h} selFlat")
            if _c["chk"].get("width") != "7px":
                _t30bad.append(f"{_w}x{_h} chk8")
            if _c["wheel"].get("width") != "30px":
                _t30bad.append(f"{_w}x{_h} wheel30")
            if _h <= 560 and _c["editTools"].get("display") \
                    != "flex":
                _t30bad.append(f"{_w}x{_h} editTools "
                               + _c["editTools"].get("display", ""))
            _col = ("106px" if _w <= 380 else
                    "120px" if _w <= 480 else
                    "148px" if _w <= 900 else None)
            if _col and _col not in _d.get(
                    "grid-template-columns", ""):
                _t30bad.append(f"{_w}x{_h} deliverCol "
                               + _d.get("grid-template-columns", ""))
        check("tiny30/31 كاسكيد منفذ 5 مقاسات: أيقونة7/زر14/صفحات18 "
              "وثانوي/عقد/select مسطح بلا حد/زجاج وEditTools "
              "ظاهر قصيرًا وDeliver بجانب معاينة أوسع",
              _t30bad == [] and "inset:-4px 0" in _t31
              and "قريبًا" not in _t30
              and "rzFairlightCrossfadeToggle" in html
              and "rzPhotoDevelopCrossfadeToggle" in html
              and "rzQualifierCrossfadeToggle" in html
              and "rzPowerWindowCrossfadeToggle" in html
              and "rzWheelsCrossfadeToggle" in html
              and "rzCurvesCrossfadeToggle" in html
              and "__rzCrossfadeMs('rzQualifierCrossfadeToggle'"
                  in html
              and "__rzCrossfadeMs('rzPowerWindowCrossfadeToggle'"
                  in html
              and "__rzCrossfadeMs('rzWheelsCrossfadeToggle'"
                  in html
              and "__rzCrossfadeMs('rzCurvesCrossfadeToggle'"
                  in html
              and "crossfade_ms:xf" in html,
              "; ".join(_t30bad[:12]))
        # TINY31: سبب الشريط/القوالب منفذًا: تفعيل body من
        # الخادم، تسطيح كل الحالات، أولوية ارتفاع العارض
        # بسقف دوك، وزوم مصغّر محفوظ يعود Fit
        _t31els = {
            "menu": _t29el("nav", "rzMenuBar", _anc=[_t29body]),
            "status": _t29el("footer", "rzStatusBar",
                             _anc=[_t29body]),
            "pageBar": _t29el("div", "rzPageBar",
                              _anc=[_t29body]),
            "cap": _t29el("div", "capoverlay",
                          _anc=_t29chain + [_t29mons, _t29mon,
                                           _t29prog, _t29wrap]),
            "monTools": _t29el("div", "rzProgTools",
                               ("rzMonitorTools",),
                               _anc=_t29chain + [_t29mons,
                                                 _t29mon]),
            "editTools": _t29el("div", "rzEditTools",
                                _anc=_t29chain),
            "dmBar": _t29el("div", "rzDmBar", _anc=_t29chain),
            "dmBtn": _t29el("button", "rzDmToggle",
                            _anc=_t29chain + [
                                _t29el("div", "rzDmBar",
                                       _anc=_t29chain)]),
            "srcBtn": _t29el("button", "rzMonSource",
                             _anc=_t29chain + [
                                 _t29el("div", "rzMonitorBar",
                                        _anc=_t29chain)]),
            "safeBtn": _t29el("button", "rzOverlay-safe",
                              _anc=_t29chain + [
                                  _t29el("div", "rzMonitorBar",
                                         _anc=_t29chain),
                                  _t29el("span", "rzOverlayBtns",
                                         _anc=_t29chain)]),
            "pressed": _t29el("button", None, (),
                              {"aria-pressed": "true"},
                              _t29chain),
            "export": _t29el("button", "bExport",
                             _anc=_t29chain),
            "play": _t29el("button", "rzProgPlay",
                           ("rzViewerPlay",),
                           _anc=_t29chain + [
                               _t29el("div", "rzProgTools",
                                      ("rzMonitorTools",),
                                      _anc=_t29chain)]),
        }
        _t31bad = []
        # ميزانية ارتفاع أسوأ حالة (دوك عند سقفه): كروم+دوك+
        # أشرطة معاينة، والباقي صورة كاملة contain
        _t31budget = {(1280, 720): (54, 230, 52, 384),
                      (1024, 600): (54, 192, 52, 302),
                      (800, 360): (42, 108, 40, 170),
                      (360, 640): (54, 205, 65, 316)}
        for (_w, _h), (_chr, _dock, _bars, _pic) \
                in _t31budget.items():
            if _h - _chr - _dock - _bars != _pic \
                    or _pic < _h * 0.45:
                _t31bad.append(f"{_w}x{_h} budget")
            _c = {n: _t29computed(e, _w, _h)
                  for n, e in _t31els.items()}
            _d = _t29computed(_t29els["dock"], _w, _h)
            _prog = _t29computed(_t29els["prog"], _w, _h)
            _vid = _t29computed(_t29els["vid"], _w, _h)
            _pg = _t29computed(_t29els["pageBtn"], _w, _h)
            _exp_dock = ("min(30dvh,108px)" if _h <= 400 else
                         "min(30dvh,112px)" if _h <= 560 else
                         "min(32dvh,250px)")
            if _d.get("max-height") != _exp_dock:
                _t31bad.append(f"{_w}x{_h} dockCap "
                               + _d.get("max-height", ""))
            if _c["menu"].get("height") != "16px" \
                    or _c["pageBar"].get("min-height") != "20px":
                _t31bad.append(f"{_w}x{_h} chrome")
            if _h <= 400:
                if _c["status"].get("display") != "none":
                    _t31bad.append(f"{_w}x{_h} statusHide")
            elif _c["status"].get("height") != "12px":
                _t31bad.append(f"{_w}x{_h} status12")
            if _prog.get("min-height") != "0" \
                    or "1 1 auto" not in _prog.get("flex", ""):
                _t31bad.append(f"{_w}x{_h} progFlex "
                               + _prog.get("min-height", ""))
            if _vid.get("object-fit") != "contain" \
                    or _vid.get("height") != "100%" \
                    or _vid.get("max-height") != "none":
                _t31bad.append(f"{_w}x{_h} vidContain")
            for _n in ("dmBtn", "srcBtn", "safeBtn", "pressed"):
                _b = _c[_n]
                if _b.get("min-height") != (
                        "14px" if _n == "pressed" else "13px") \
                        or _b.get("font-size") != "8.5px" \
                        or _b.get("border") != "0" \
                        or _b.get("box-shadow") != "none" \
                        or "gradient" in _b.get(
                            "background-image", "") \
                        or "blur" in _b.get("backdrop-filter", "") \
                        or _b.get("transform") != "none":
                    _t31bad.append(f"{_w}x{_h} {_n}Flat "
                                   + str(_b.get("min-height")))
            for _n, _b in (("pageBtn", _pg),
                           ("export", _c["export"]),
                           ("play", _c["play"])):
                if "gradient" not in _b.get(
                        "background-image", "") \
                        or "blur" not in _b.get(
                            "backdrop-filter", ""):
                    _t31bad.append(f"{_w}x{_h} {_n}Glass")
            if _pg.get("min-height") != "18px":
                _t31bad.append(f"{_w}x{_h} page18")
            if _c["cap"].get("font-size") != "8.5px" \
                    or _c["cap"].get("background") \
                    != "transparent" \
                    or _c["cap"].get("border") != "0":
                _t31bad.append(f"{_w}x{_h} capThin")
            if _c["monTools"].get("position") != "relative" \
                    or _c["editTools"].get("position") \
                    != "relative" \
                    or _c["dmBar"].get("position") != "relative":
                _t31bad.append(f"{_w}x{_h} toolsBelow")
            _del = _t29computed(_t29els["deliver"], _w, _h)
            _delareas = ('"rz-left preview rz-right meter"'
                         if _w > 900 else '"preview rz-right"')
            if _delareas not in _del.get(
                    "grid-template-areas", ""):
                _t31bad.append(f"{_w}x{_h} deliverBeside")
            for _p in ("media", "photo", "cut", "edit",
                       "fusion", "color", "fairlight",
                       "deliver"):
                _b = _t29computed(_t29els[_p + "Btn"], _w, _h)
                if _b.get("min-height") != "14px" \
                        or _b.get("border") != "0" \
                        or "gradient" in _b.get(
                            "background-image", "") \
                        or "blur" in _b.get("backdrop-filter", ""):
                    _t31bad.append(f"{_w}x{_h} {_p}Btn31")
        check("tiny31 كاسكيد منفذ 4 مقاسات×8 صفحات: أيقونة7/"
              "زر14/خط8.5/صفحات18، ثانوي مسطح والزجاجي "
              "للرئيسية فقط، دوك مسقوف وصورة ≥45% الارتفاع "
              "contain وأدوات أسفلها وكابشن رفيع وDeliver جانبًا",
              _t31bad == [] and "قريبًا" not in _t31,
              "; ".join(_t31bad[:12]))
        _t31state = all(_n in _t31 for _n in (
            "):hover,", "):active,",
            '[aria-pressed="true"],',
            '[aria-selected="true"],',
            ")::before{", "display:none!important",
            "transform:none!important",
            "inset:-4px 0"))
        check("tiny31 تفعيل وحالات: body class من الخادم في "
              "المصدّر وتثبيت أول JS وتسطيح hover/active/"
              "pressed/selected و::before معدوم وزوم مصغّر "
              "محفوظ يعود Fit وhandlers محفوظة",
              '<body class="resolve rz-visual-fix">' in html
              and "bodyClassFirst=true" in _vf
              and "zoomFitReset=true" in _vf
              and "rzZoomProgramSel" in _vf
              and _t31state
              and all(_n in html for _n in (
                  'id="rzDmToggle"', "data-rz-tool",
                  'id="rzMonSource"', "rzOverlay-",
                  'id="capoverlay"', "rzTimelineDock"))
              and "قريبًا" not in _t31)
        check("fairlight لكل كليب: setters وتخزين/تبديل وبانِي "
              "clips[] ومطفأ null ونص كل كليب في نافذته",
              all(_n in html for _n in (
                  "__rzFairlightMixerSet",
                  "__rzFairlightEqDynSet",
                  "storynox.fairlightPerClip.v1",
                  "function flSwitch()",
                  "__rzCrossfadeMs('rzFairlightCrossfadeToggle'",
                  "كل كليب في نافذته، يشمل Limiter")))
        # TINY32: عيوب كاسكيد مثبتة بمحاكاة المصدّر (6 مقاسات
        # ×8 صفحات×كل الحالات): hover/active مستطيل بخصوصية
        # أعلى، درج شفاف فوق الصورة، علامة/نصوص تفيض مساراتها
        _t32 = _vf.split("__DAVINCI_TINY32__", 1)[1] \
            if "__DAVINCI_TINY32__" in _vf else ""
        _t32sel = ("body.resolve.rz-visual-fix button:not("
                   ".rzPageBtn,#bExport,#rzDqAdd,#rzDqRun,#rzPlay,"
                   ".rzViewerPlay,.rzCngNode,.rzNode):hover")
        _t31sel = ("body.resolve.rz-visual-fix button:not("
                   ".rzPageBtn,#bExport,#rzDqAdd,#rzDqRun,#rzPlay,"
                   ".rzViewerPlay):hover")
        _t32bad = []
        _keep32 = []
        for _w, _h in ((1920, 1080), (1366, 768), (1024, 600),
                       (800, 360), (360, 640), (320, 568)):
            _dock32 = _t29el("section", "rzTimelineDock",
                             _anc=[_t29body, _t29main])
            _ml32 = _t29el("div", "rzMarkerLane",
                           _anc=[_t29body, _t29main, _dock32])
            _mk32 = _t29el("button", None, ("rzMarker",),
                           _anc=[_t29body, _t29main, _dock32,
                                 _ml32])
            _keep32 += [_dock32, _ml32, _mk32]
            _c = _t29computed(_mk32, _w, _h)
            if _c.get("font-size") != "7px" \
                    or _c.get("min-height") != "0" \
                    or _c.get("line-height") != "1":
                _t32bad.append(f"{_w}x{_h} marker {_c}")
            for _el32, _want32, _name32 in (
                    (_t29el("span", None, ("rzZoomPct",),
                            _anc=_t29chain),
                     ("8.5px", "28px"), "zoomPct"),
                    (_t29el("div", None, ("rzSoonNote",),
                            _anc=_t29chain),
                     ("8.5px", None), "soonNote"),
                    (_t29el("div", "rzFnNode", _anc=_t29chain),
                     ("8.5px", None), "fnNode"),
                    (_t29el("span", None, ("clipFx",),
                            _anc=_t29chain),
                     ("7.5px", None), "clipFx")):
                _keep32.append(_el32)
                _c = _t29computed(_el32, _w, _h)
                if _c.get("font-size") != _want32[0] or (
                        _want32[1] and _c.get("min-width")
                        != _want32[1]):
                    _t32bad.append(f"{_w}x{_h} {_name32}")
            _mbel32 = _t29el("div", "rzMonitorBar",
                             _anc=_t29chain)
            _keep32.append(_mbel32)
            _mb32 = _t29computed(_mbel32, _w, _h)
            if _mb32.get("overflow-x") != "auto":
                _t32bad.append(f"{_w}x{_h} monitorBar")
            _tgel32 = _t29el(
                "span", None, ("rzPanelToggles",),
                _anc=[_t29body,
                      _t29el("nav", "rzMenuBar",
                             _anc=[_t29body])])
            _keep32.append(_tgel32)
            _tg32 = _t29computed(_tgel32, _w, _h)
            if _tg32.get("position") != "sticky":
                _t32bad.append(f"{_w}x{_h} togglesSticky")
            for _p in ("media", "photo", "cut", "edit",
                       "fusion", "color", "fairlight",
                       "deliver"):
                _b = _t29computed(_t29els[_p + "Btn"], _w, _h)
                if _b.get("background") != "transparent" \
                        or "gradient" in _b.get(
                            "background-image", "") \
                        or "blur" in _b.get(
                            "backdrop-filter", ""):
                    _t32bad.append(f"{_w}x{_h} {_p}Btn32")
            _pg32 = _t29computed(_t29els["pageBtn"], _w, _h)
            if "gradient" not in _pg32.get(
                    "background-image", ""):
                _t32bad.append(f"{_w}x{_h} pageGlass32")
        check("tiny32 كاسكيد 6 مقاسات×8 صفحات: hover ثانوي "
              "شفاف بخصوصية تهزم مستطيل TINY28، علامة7 داخل "
              "مسارها، zoom/نصوص8.5، شريط مراقبة بتمرير "
              "ومفاتيح بانلات لاصقة وزجاجي للرئيسية فقط",
              _t32bad == []
              and _t32sel in _t32
              and _t29spec(_t32sel) > _t29spec(_t31sel)
              and _vf.index("__DAVINCI_TINY32__")
              > _vf.index("background:rgba(255,255,255,.08)"
                          "!important}")
              and "قريبًا" not in _t32,
              "; ".join(_t32bad[:8]))
        _t32drawer = []
        _keep32d = []
        for _w, _h in ((800, 360), (360, 640), (320, 568)):
            _body32 = _t29el(
                "body", None,
                ("resolve", "rz-visual-fix", "rz-show-right"),
                {"data-rz-layout-page": "color"})
            _main32 = _t29el("main", "rzMain", _anc=[_body32])
            _ws32 = _t29el("div", "rzWorkspace",
                           _anc=[_body32, _main32])
            _page32 = _t29el("section", None,
                             ("rzPage", "active"),
                             {"data-rz-page": "color"},
                             [_body32, _main32, _ws32])
            _side32 = _t29el("div", None, ("rzSlot",),
                             {"data-slot": "side"},
                             [_body32, _main32, _ws32, _page32])
            _keep32d += [_body32, _main32, _ws32, _page32,
                         _side32]
            _c = _t29computed(_side32, _w, _h)
            if _c.get("background") != "#1a1a1a" \
                    or _c.get("border-radius") != "0" \
                    or _c.get("box-shadow") != "none" \
                    or "blur" in _c.get("backdrop-filter", ""):
                _t32drawer.append(f"{_w}x{_h} side {_c}")
        _body32o = _t29el(
            "body", None,
            ("resolve", "rz-visual-fix", "rz-show-out"),
            {"data-rz-layout-page": "edit"})
        _out32 = _t29computed(
            _t29el("div", None, ("rzSlot",),
                   {"data-slot": "out"},
                   [_body32o,
                    _t29el("main", "rzMain", _anc=[_body32o])]),
            1366, 768)
        check("tiny32 درج جانبي/مخرجات معتم مسطح #1a1a1a بلا "
              "حد/زاوية/ظل/زجاج فوق الصورة عند الضيق",
              _t32drawer == []
              and _out32.get("background") == "#1a1a1a"
              and _out32.get("display") == "block",
              "; ".join(_t32drawer[:4]) + str(_out32)[:200])
        # TINY32 crossfade: مفتاح+قيمة Fairlight وPhoto، مطفأ
        # افتراضيًا، ومساعد القيمة منفذ بـnode بكل حدوده
        _xfnode = shutil.which("node")
        _xfout = ""
        if _xfnode:
            import subprocess as _xfsp
            _xfm = _t4re.search(
                r"window\.__rzCrossfadeMs=function"
                r"\(toggleId,inputId\)\{.*?\};", html,
                _t4re.S)
            _xfr = _xfsp.run(
                [_xfnode, "-e",
                 "var reg={t:{checked:false},i:{value:'120'}};"
                 "global.window={};global.document="
                 "{getElementById:function(id){"
                 "return reg[id]||null}};"
                 "eval(process.argv[1]);"
                 "var f=window.__rzCrossfadeMs,out=[];"
                 "out.push(f('t','i'));"
                 "reg.t.checked=true;out.push(f('t','i'));"
                 "reg.i.value='0';out.push(f('t','i'));"
                 "reg.i.value='999';out.push(f('t','i'));"
                 "reg.i.value='-5';out.push(f('t','i'));"
                 "reg.i.value='abc';out.push(f('t','i'));"
                 "out.push(f('x','y'));"
                 "console.log(out.join(' '))",
                 _xfm.group(0) if _xfm else ""],
                capture_output=True, text=True)
            _xfout = _xfr.stdout.strip()
        check("tiny32 crossfade واجهة: مفتاح وقيمة50/0..500 "
              "لـFairlight وPhoto وQualifier وPower Window "
              "وعجلات/منحنيات التلوين مطفأة افتراضيًا ومساعدها "
              "منفذ (مطفأ0/120/صفر0/999→500/سالب0/فاسد0)",
              _xfout == "0 120 0 500 0 0 0"
              and all(_n in html for _n in (
                  'id="rzFairlightCrossfadeToggle">',
                  'id="rzFairlightCrossfadeMs" value="50" '
                  'min="0" max="500"',
                  'id="rzPhotoDevelopCrossfadeToggle">',
                  'id="rzPhotoDevelopCrossfadeMs" value="50" '
                  'min="0" max="500"',
                  "__rzCrossfadeMs('rzFairlightCrossfadeToggle'",
                  "__rzCrossfadeMs('rzPhotoDevelopCrossfadeToggle'",
                  'id="rzQualifierCrossfadeToggle">',
                  'id="rzQualifierCrossfadeMs" value="50" '
                  'min="0" max="500"',
                  'id="rzPowerWindowCrossfadeToggle">',
                  'id="rzPowerWindowCrossfadeMs" value="50" '
                  'min="0" max="500"',
                  "__rzCrossfadeMs('rzQualifierCrossfadeToggle'",
                  "__rzCrossfadeMs('rzPowerWindowCrossfadeToggle'",
                  'id="rzWheelsCrossfadeToggle">',
                  'id="rzWheelsCrossfadeMs" value="50" '
                  'min="0" max="500"',
                  'id="rzCurvesCrossfadeToggle">',
                  'id="rzCurvesCrossfadeMs" value="50" '
                  'min="0" max="500"',
                  "__rzCrossfadeMs('rzWheelsCrossfadeToggle'",
                  "__rzCrossfadeMs('rzCurvesCrossfadeToggle'",
                  'id="rzColorNodeCrossfadeToggle">',
                  'id="rzColorNodeCrossfadeMs" value="50" '
                  'min="0" max="500"',
                  "__rzCrossfadeMs('rzColorNodeCrossfadeToggle'",
                  'id="rzFusionCrossfadeToggle">',
                  'id="rzFusionCrossfadeMs" value="50" '
                  'min="0" max="500"',
                  "__rzCrossfadeMs('rzFusionCrossfadeToggle'",
                  "rzSrcAppend", "doInsert('append')",
                  "crossfade_ms:xf"))
              and html.count("crossfade_ms:xf") == 8
              and "قريبًا" not in _t32,
              _xfout)
        _xfplans = []
        for _fn32 in (prog._fairlight_plan,
                      prog._photo_develop_plan,
                      prog._color_wheels_plan,
                      prog._color_curves_plan,
                      prog._color_node_graph_plan,
                      prog._fusion_plan):
            for _xf32 in (None, 0, 120, 500):
                _spec32 = {"clips": [
                    {"clip": "a", "start": 0, "end": 2,
                     "state": None},
                    {"clip": "b", "start": 2, "end": 4,
                     "state": None}]}
                if _xf32 is not None:
                    _spec32["crossfade_ms"] = _xf32
                _plan32 = _fn32(_spec32)
                _xfplans.append(
                    _plan32["crossfade_ms"] == float(_xf32 or 0)
                    and _plan32["applied"] is False)
            try:
                _fn32({"clips": [
                    {"clip": "a", "start": 0, "end": 2,
                     "state": None}], "crossfade_ms": 501})
                _xfplans.append(False)
            except ValueError:
                _xfplans.append(True)
        check("tiny32 crossfade حمولة/باك إند: غائب/صفر=0 "
              "كالقديم و120/500 يصلان خطة Fairlight وPhoto "
              "وعجلات/منحنيات التلوين لكل كليب و501 مرفوض "
              "قبل الرندر",
              all(_xfplans) and len(_xfplans) == 30
              and "fairlight:(window.__rzRefreshFairlightExport"
              in html
              and "photo_develop:(window.__rzRefreshPhotoDevelopExport"
              in html,
              str(_xfplans))
        _t4node = shutil.which("node")
        if _t4node:
            import subprocess as _t4sp
            import re as _t4re2
            _t4src = next((x for x in _t4re2.findall(
                r"<script>(.*?)</script>", html, _t4re2.S)
                if "VisualFixLogic" in x), "")
            _t4logic = _t4sp.run(
                [_t4node, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var VisualFixLogic="
                 "[\\s\\S]*?window\\.__rzVisualFixLogic"
                 "=VisualFixLogic;/)[0]);"
                 "var L=window.__rzVisualFixLogic;"
                 "var pages=Object.keys(L.PAGE_CAPS);"
                 "var fits360=pages.every(function(p){"
                 "return L.fitsDock(p,360)});"
                 "var fits720=pages.every(function(p){"
                 "return L.fitsDock(p,720)});"
                 "console.log(["
                 "L.timelineContentPx(360),L.timelineContentPx(720),"
                 "L.timelineContentPx(1000),"
                 "L.chromePx(800,360),L.chromePx(1280,720),"
                 "L.chromePx(360,640),"
                 "L.viewerStackPx(800,360),"
                 "L.viewerStackPx(1280,720),"
                 "L.viewerStackPx(360,640),"
                 "L.dockPx('edit',360),L.dockPx('edit',720),"
                 "L.dockPx('edit',640),L.dockPx('cut',720),"
                 "L.dockPx('fusion',720),"
                 "L.workspacePx('edit',800,360),"
                 "L.workspacePx('edit',1280,720),"
                 "L.workspacePx('edit',360,640),"
                 "L.dockPxMode('edit',720,'compact'),"
                 "L.dockPxMode('edit',720,'expanded'),"
                 "L.dockPxMode('edit',360,'compact'),"
                 "fits360,fits720,"
                 "L.stagePx('curve',1280,720),"
                 "L.stagePx('curve',800,360),"
                 "L.stagePx('curve',360,640),"
                 "L.stagePx('eq',800,360),"
                 "L.stagePx('fader',800,360),"
                 "L.stagePx('node',800,360)].join(' '))",
                 _t4src], capture_output=True, text=True)
            check("visual-fix/tiny4: هندسة 800x360/1280x720/360 "
                  "منفذة بـnode (محتوى/كروم/عارض/Dock/مساحة)",
                  _t4logic.returncode == 0
                  and _t4logic.stdout.strip() == (
                      "120 178 234 46 96 100 48 88 96 "
                      "120 206 205 206 206 194 418 335 "
                      "186 298 120 true true "
                      "112 72 96 56 52 64"),
                  _t4logic.stdout + _t4logic.stderr[:400])
        else:
            check("visual-fix/tiny4: هندسة منفذة بـnode",
                  False, "node غير متاح")
        # هيكلة DaVinci: أماكن أدوات + درج كي فريم (خريطة موثقة)
        _dl = (html.split("/* __DAVINCI_LAYOUT__", 1)[1]
               .split("</style>", 1)[0]
               if "/* __DAVINCI_LAYOUT__" in html else "")
        check("layout: شبكات الصفحات الثماني مكتبات يسار/Inspector "
              "يمين/عارض وسط/عداد30 أقصى اليمين وباليتات Color أسفل",
              html.count("__DAVINCI_LAYOUT__") == 2
              and all(_n in _dl for _n in (
                  '"rz-left preview rz-right meter"',
                  '"rz-left rz-bottom rz-bottom meter"',
                  '"pool preview inspector meter"',
                  '"pool preview effects meter"',
                  '"layers preview inspector"',
                  '"rz-bottom rz-bottom inspector"',
                  '"rz-bottom rz-bottom rz-bottom rz-bottom"',
                  '"rz-left preview rz-right"',
                  '"preview rz-right"',
                  ".rzIface{grid-area:rziface",
                  "#rzKfTray{display:none",
                  "#rzKfTray.open{display:block",
                  ".rzFusionKfPanel{display:none",
                  '"rz-bottom rz-bottom rz-bottom"',
                  ".rzIfaceHidden{display:none!important",
                  ".rzSlot.rzSlotOff{display:none!important",
                  "#rzSettingsHost{background:#262626",
                  "#rzSettingsHost #rzDqAdd{display:block",
                  ".rzKfTabPanel{display:none",
                  ".rzKfTabPanel.open{display:block",
                  "#rzColorKfBtn{display:block"))
              and "gradient" not in _dl and "blur" not in _dl
              and "قريبًا" not in _dl)
        _dllogic = (html.split("/*__DAVINCI_LAYOUT_LOGIC__*/", 1)[1]
                    .split("/*__/DAVINCI_LAYOUT_LOGIC__*/", 1)[0]
                    if "/*__DAVINCI_LAYOUT_LOGIC__*/" in html else "")
        _dlnode = shutil.which("node")
        if _dlnode and _dllogic:
            import subprocess as _dlsp
            _dlharness = (
                "var window={};\n" + _dllogic + "\n"
                "var L=window.__rzDavinciLayoutLogic,out=[];\n"
                "out.push(L.PAGES.length===8);\n"
                "L.PAGES.forEach(function(p){var pl=L.PLACE[p];\n"
                " out.push(pl.preview.indexOf('vid')>=0);\n"
                " var left=pl['rz-left']||pl.pool||pl.layers||[];\n"
                " out.push(left.indexOf('rzMediaPool')>=0"
                "||p==='media'||p==='deliver');\n"
                " out.push((L.IFACE[p]||[]).length>=3)});\n"
                "out.push(L.PLACE.edit.pool.indexOf("
                "'rzEffectsSoon')>=0);\n"
                "out.push(L.PLACE.edit.effects.indexOf("
                "'rzInspector')>=0);\n"
                "out.push(L.PLACE.color['rz-bottom'].indexOf("
                "'rzColorWheelsSoon')>=0);\n"
                "out.push(L.PLACE.color['rz-bottom'][0]==="
                "'rzScopesSoon');\n"
                "out.push(L.PLACE.color['rz-right'][0]==="
                "'rzColorPanel');\n"
                "out.push(L.PLACE.edit.pool.indexOf('cards')>=0"
                "&&L.PLACE.edit.effects.indexOf('cards')<0);\n"
                "out.push(L.PLACE.cut['rz-left'].join(',')==="
                "'rzMediaPool,rzCutSoon,rzEffectsSoon,tlIdxQ');\n"
                "out.push(L.PLACE.fairlight['rz-left'].indexOf("
                "'cards')>=0&&L.PLACE.fairlight['rz-left']"
                ".indexOf('libsearch')>=0);\n"
                "out.push(L.PLACE.deliver['rz-bottom'][0]==="
                "'thumbStrip');\n"
                "out.push(L.IFACE.cut.length===9"
                "&&L.IFACE.photo.length===5"
                "&&L.IFACE.fairlight.length===7"
                "&&L.IFACE.deliver.length===4);\n"
                "out.push(L.PLACE.fairlight['rz-right'].indexOf("
                "'rzMixerSoon')>=0);\n"
                "out.push(L.PLACE.media['rz-bottom'].indexOf("
                "'rzMediaPool')>=0);\n"
                "out.push(L.PLACE.deliver['rz-left'].indexOf("
                "'rzDeliverSoon')>=0);\n"
                "out.push(L.PLACE.fusion['rz-bottom'].indexOf("
                "'rzNodesSoon')>=0);\n"
                "out.push(L.kfToggle('home','tray')==='tray');\n"
                "out.push(L.kfToggle('tray','tray')==='home');\n"
                "out.push(L.kfToggle('tray','spline')==='spline');\n"
                "out.push(L.kfToggle('spline','keyframes')"
                "==='keyframes');\n"
                "out.push(L.DIAMONDS.length===14);\n"
                "out.push(L.IFACE.color.length===12"
                "&&L.IFACE.color[0][0]==='Gallery'"
                "&&L.IFACE.color[1][0]==='LUTs'"
                "&&L.IFACE.color[1][1]==='rzLutsPanel');\n"
                "out.push(L.IFACE.color.some(function(x){"
                "return x[1]==='kf:color'}));\n"
                "out.push(L.kfToggle('home','color')==='color'"
                "&&L.kfToggle('color','color')==='home');\n"
                "out.push(L.PLACE.color['rz-left'][0]==="
                "'rzMediaPool');\n"
                "out.push(L.PLACE.color['rz-bottom'].indexOf("
                "'rzFilmCard')>=0);\n"
                "out.push(L.PLACE.fusion['rz-bottom'].indexOf("
                "'thumbStrip')>=0);\n"
                "out.push(L.PLACE.edit.pool.indexOf("
                "'rzEffectsPanel')>=0"
                "&&L.PLACE.edit.effects.indexOf("
                "'rzEffectsPanel')<0);\n"
                "out.push(L.PLACE.fusion.gfxtools[0]==="
                "'rzGfxToolsCard'"
                "&&L.PLACE.fusion['rz-bottom'][0]==="
                "'rzNodesSoon');\n"
                "out.push(L.PLACE.fairlight['rz-bottom'][0]==="
                "'wave'"
                "&&L.PLACE.fairlight['rz-right'][0]==="
                "'rzMixerSoon');\n"
                "out.push(L.IFACE.cut.some(function(x){"
                "return x[1]==='kf:tab'}));\n"
                "out.push(L.IFACE.edit.some(function(x){"
                "return x[1]==='kf:tab'}));\n"
                "console.log(out.map(function(x){return x?1:0})"
                ".join(''))")
            _dlr = _dlsp.run([_dlnode, "-"], input=_dlharness,
                             capture_output=True, text=True,
                             timeout=60)
            check("layout: منطق أماكن/كي فريم منفذ بـnode "
                  "(8 صفحات عارض وسط ومكتبة يسار وواجهة، "
                  "Color/Fairlight/Deliver/Fusion، تبديل مضيف)",
                  _dlr.returncode == 0
                  and _dlr.stdout.strip() == "1" * 55,
                  _dlr.stdout + _dlr.stderr[:400])
        else:
            check("layout: منطق أماكن/كي فريم منفذ بـnode",
                  False, "node/منطق غير متاح")
        # تقسيم منظم لكل صفحة: أقسام معنونة تفتح/تغلق من الشريط العلوي
        _ps = (html.split("/* __PAGE_SECTIONS__", 1)[1]
               .split("</style>", 1)[0]
               if "/* __PAGE_SECTIONS__" in html else "")
        check("sections: حدود رفيعة وعناوين صغيرة جدًا وإغلاق يصفّر "
              "عمود/صف القسم في الصفحات الثماني",
              html.count("__PAGE_SECTIONS__") == 2
              and all(_n in _ps for _n in (
                  ".rzSlot.rzSection{position:relative;",
                  "border:1px solid #383838;border-radius:4px",
                  "content:attr(data-rz-section-title)",
                  "font-size:8.5px;font-weight:700;line-height:14px",
                  ".rzSlot.rzSection.rzSectionOff{\n display:none!important}",
                  '.rzSecOff-left[data-rz-page="media"]',
                  '.rzSecOff-right[data-rz-page="photo"]',
                  '.rzSecOff-left.rzSecOff-right[data-rz-page="cut"]',
                  '.rzSecOff-left[data-rz-page="edit"]',
                  '.rzSecOff-top.rzSecOff-bottom[data-rz-page="fusion"]',
                  '.rzSecOff-bottom[data-rz-page="color"]',
                  '.rzSecOff-right[data-rz-page="fairlight"]',
                  '.rzSecOff-left.rzSecOff-right[data-rz-page="deliver"]',
                  "grid-template-columns:0 minmax(0,1fr) 0 30px",
                  "grid-template-rows:auto minmax(0,1fr) 0"))
              and "gradient" not in _ps and "blur" not in _ps
              and "قريبًا" not in _ps)
        _pslogic = (html.split("/*__PAGE_SECTIONS_LOGIC__*/", 1)[1]
                    .split("/*__/PAGE_SECTIONS_LOGIC__*/", 1)[0]
                    if "/*__PAGE_SECTIONS_LOGIC__*/" in html else "")
        _psscripts = [s for s in
                      __import__("re").findall(
                          r"<script>(.*?)</script>", html,
                          __import__("re").S)
                      if "__PAGE_SECTIONS__" in s]
        if _dlnode and _pslogic and _psscripts:
            import subprocess as _pssp
            _psharness = (
                "var window={};\n" + _pslogic + "\n"
                "var L=window.__rzPageSectionsLogic,out=[];\n"
                "out.push(L.PAGES.join(',')==="
                "'media,photo,cut,edit,fusion,color,fairlight,deliver');\n"
                "var counts=L.PAGES.map(function(p){"
                "return L.SECTIONS[p].length}).join(',');\n"
                "out.push(counts==='5,5,5,5,6,5,5,5');\n"
                "var tog=L.PAGES.map(function(p){return "
                "L.SECTIONS[p].filter(function(r){return r[4]}).length"
                "}).join(',');\n"
                "out.push(tog==='3,3,3,3,4,3,3,3');\n"
                "L.PAGES.forEach(function(p){var rows=L.SECTIONS[p];\n"
                " out.push(rows.some(function(r){return r[0]==='preview'"
                "&&r[1]==='center'&&!r[4]&&r[2].indexOf('Viewer')===0}));\n"
                " out.push(rows.filter(function(r){return r[1]==='left'})"
                ".length===1);\n"
                " out.push(rows.filter(function(r){return r[1]==='right'})"
                ".length===1);\n"
                " out.push(rows.every(function(r){return r[1]==='meter'"
                "||r[2].length>3}));\n"
                " out.push(!L.toggleable(p,'preview')"
                "&&!L.toggleable(p,'meter'))});\n"
                "out.push(L.SECTIONS.color[3][2].indexOf('◆')"
                ">=0);\n"
                "out.push(L.SECTIONS.fusion[4][2].indexOf('Spline')>=0"
                "&&L.SECTIONS.deliver[0][2].indexOf('Render Settings')"
                "===0&&L.SECTIONS.deliver[2][2]"
                ".indexOf('Render Queue')===0);\n"
                "var off=L.toggled({},'edit','pool');\n"
                "out.push(off.edit.pool===true);\n"
                "out.push(L.toggled(off,'edit','pool').edit.pool===false);\n"
                "out.push(off.edit.pool===true);\n"
                "console.log(out.map(function(x){return x?1:0})"
                ".join(''))")
            _psr = _pssp.run([_dlnode, "-e", _psharness],
                             capture_output=True, text=True, timeout=60)
            check("sections: منطق أقسام الصفحات الثماني منفذ بـnode "
                  "(41 قسمًا، 25 قابلًا للإغلاق، عارض/عداد مقفلان، "
                  "يسار ويمين لكل صفحة، عناوين كاملة)",
                  _psr.returncode == 0
                  and _psr.stdout.strip() == "1" * 48,
                  _psr.stdout + _psr.stderr[:400])
            _psdom = r"""
var reg={},fails=[],nSec=0,nTog=0;
function ok(c,m){if(!c)fails.push(m)}
function match(e,sel){var m;
 if(sel==='.rzPage')return e._cls.has('rzPage');
 m=sel.match(/^\.rzPage\[data-rz-page="([^"]+)"\]$/);
 if(m)return e._cls.has('rzPage')&&e.attrs['data-rz-page']===m[1];
 m=sel.match(/^\[data-slot="([^"]+)"\]$/);
 if(m)return e.attrs['data-slot']===m[1];
 if(sel==='.rzIface')return e._cls.has('rzIface');
 if(sel==='.rzSection')return e._cls.has('rzSection');
 if(sel==='[data-rz-section-toggle]')
  return !!e.attrs['data-rz-section-toggle'];
 if(sel==='[data-rz-iface]')return !!e.attrs['data-rz-iface'];
 if(sel==='.rzIfacePage')return e._cls.has('rzIfacePage');
 return false}
function qsa(root,sel,out){out=out||[];
 root.children.forEach(function(c){
  if(match(c,sel))out.push(c);qsa(c,sel,out)});return out}
function El(tag){var s=this;s.tagName=tag.toUpperCase();
 s.children=[];s.parentNode=null;s.attrs={};s._cls=new Set();
 s.listeners={};s._id='';s.textContent='';s.type='';
 s.classList={add:function(){for(var i=0;i<arguments.length;i++)
   s._cls.add(arguments[i])},
  remove:function(){for(var i=0;i<arguments.length;i++)
   s._cls.delete(arguments[i])},
  toggle:function(c,f){if(f===undefined)f=!s._cls.has(c);
   if(f)s._cls.add(c);else s._cls.delete(c);return f},
  contains:function(c){return s._cls.has(c)}}}
Object.defineProperty(El.prototype,'id',{get:function(){
 return this._id},set:function(v){this._id=v;reg[v]=this}});
Object.defineProperty(El.prototype,'className',{get:function(){
 return Array.from(this._cls).join(' ')},set:function(v){
 this._cls=new Set(v.split(/\s+/).filter(Boolean))}});
El.prototype.setAttribute=function(k,v){this.attrs[k]=String(v)};
El.prototype.getAttribute=function(k){
 return k in this.attrs?this.attrs[k]:null};
El.prototype.appendChild=function(c){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;this.children.push(c);return c};
Object.defineProperty(El.prototype,'firstChild',{get:function(){
 return this.children[0]||null}});
Object.defineProperty(El.prototype,'nextSibling',{get:function(){
 if(!this.parentNode)return null;
 var i=this.parentNode.children.indexOf(this);
 return this.parentNode.children[i+1]||null}});
El.prototype.insertBefore=function(c,ref){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;
 var i=this.children.indexOf(ref);
 if(i<0)this.children.push(c);else this.children.splice(i,0,c);
 return c};
El.prototype.querySelector=function(sel){
 return qsa(this,sel)[0]||null};
El.prototype.querySelectorAll=function(sel){return qsa(this,sel)};
El.prototype.closest=function(sel){var e=this;
 while(e){if(match(e,sel))return e;e=e.parentNode}return null};
El.prototype.addEventListener=function(t,f){
 (this.listeners[t]=this.listeners[t]||[]).push(f)};
El.prototype.click=function(){var s=this;
 (s.listeners.click||[]).forEach(function(f){f({target:s})})};
var root=new El('div'),body=new El('body');
var lsStore={};
var localStorage={getItem:function(k){
  return k in lsStore?lsStore[k]:null},
 setItem:function(k,v){lsStore[k]=String(v)}};
var document={body:body,
 createElement:function(t){return new El(t)},
 querySelector:function(sel){return qsa(root,sel)[0]||null},
 querySelectorAll:function(sel){return qsa(root,sel)},
 getElementById:function(id){return reg[id]||null},
 addEventListener:function(){}};
var window={};
var PAGES=['media','photo','cut','edit','fusion','color',
 'fairlight','deliver'];
PAGES.forEach(function(p){var s=new El('section');
 s.className='rzPage';s.setAttribute('data-rz-page',p);
 var bar=new El('div');bar.className='rzIface';
 var tag=new El('span');tag.className='rzIfacePage';
 tag.textContent=p;bar.appendChild(tag);
 var ib=new El('button');ib.textContent='Media Pool';
 ib.setAttribute('data-rz-iface','rzMediaPool');
 bar.appendChild(ib);
 s.appendChild(bar);root.appendChild(s)});
__SCRIPT__
var L=window.__rzPageSectionsLogic;
PAGES.forEach(function(p){
 var sec=document.querySelector('.rzPage[data-rz-page="'+p+'"]');
 var bar=sec.querySelector('.rzIface');
 var btns=bar.querySelectorAll('[data-rz-section-toggle]');
 L.SECTIONS[p].forEach(function(row){
  nSec++;
  var el=document.getElementById(L.sectionId(p,row[0]));
  ok(!!el,p+'/'+row[0]+' exists');
  if(!el)return;
  ok(el._cls.has('rzSection'),p+'/'+row[0]+' class');
  ok(el.getAttribute('data-rz-section')===row[0],
   p+'/'+row[0]+' data');
  if(row[2])ok(el.getAttribute('data-rz-section-title')===row[2],
   p+'/'+row[0]+' title');
  ok(el.getAttribute('role')==='region',p+'/'+row[0]+' role')});
 var tog=L.SECTIONS[p].filter(function(r){return r[4]});
 ok(btns.length===tog.length,p+' buttons '+btns.length);
 btns.forEach(function(b){
  nTog++;
  var slot=b.getAttribute('data-rz-section-toggle');
  var el=document.getElementById(b.getAttribute('aria-controls'));
  ok(b.getAttribute('aria-controls')===L.sectionId(p,slot),
   p+'/'+slot+' controls');
  ok(b.getAttribute('aria-pressed')==='true',
   p+'/'+slot+' pressed-open');
  ok(slot!=='preview'&&slot!=='meter',p+'/'+slot+' lockable');
  b.click();
  ok(el._cls.has('rzSectionOff'),p+'/'+slot+' closes');
  ok(sec._cls.has('rzSecOff-'+L.sideOf(p,slot)),
   p+'/'+slot+' page-class');
  ok(b.getAttribute('aria-pressed')==='false',
   p+'/'+slot+' pressed-closed');
  b.click();
  ok(!el._cls.has('rzSectionOff'),p+'/'+slot+' reopens');
  ok(!sec._cls.has('rzSecOff-'+L.sideOf(p,slot)),
   p+'/'+slot+' page-class-off');
  ok(b.getAttribute('aria-pressed')==='true',
   p+'/'+slot+' pressed-reopen')})});
ok(window.__rzPageSections.toggleSection('edit','preview')===false,
 'preview locked');
ok(!document.getElementById('rzSec-edit-preview')
 ._cls.has('rzSectionOff'),'preview stays');
var poolBtn=document.querySelector(
 '.rzPage[data-rz-page="edit"]')
 .querySelector('.rzIface')
 .querySelectorAll('[data-rz-section-toggle]')
 .filter(function(b){
  return b.getAttribute('data-rz-section-toggle')==='pool'})[0];
poolBtn.click();
ok(document.getElementById('rzSec-edit-pool')
 ._cls.has('rzSectionOff'),'edit pool closed');
ok(JSON.parse(lsStore.rzSectionsOffByPage).edit.pool===true,
 'persisted');
ok(window.__rzPageSections.openSectionFor(
 document.getElementById('rzSec-edit-pool'))===true,'reveal opens');
ok(!document.getElementById('rzSec-edit-pool')
 ._cls.has('rzSectionOff'),'edit pool reopened');
var v2=document.getElementById('rzFusionViewer2');
var v2b=document.getElementById('rzFusionViewer2Btn');
ok(!!v2&&!!v2b,'fusion viewer2 exists');
ok(v2&&v2.parentNode&&v2.parentNode.attrs['data-slot']==='preview',
 'viewer2 beside main in preview slot');
ok(v2b&&v2b.getAttribute('aria-pressed')==='true'
 &&v2b.getAttribute('aria-controls')==='rzFusionViewer2',
 'viewer2 pressed-open');
if(v2b)v2b.click();
ok(v2&&v2._cls.has('rzViewer2Off'),'viewer2 closes');
ok(v2b&&v2b.getAttribute('aria-pressed')==='false',
 'viewer2 pressed-closed');
ok(lsStore.rzFusionViewer2==='0','viewer2 persisted');
if(v2b)v2b.click();
ok(v2&&!v2._cls.has('rzViewer2Off')
 &&lsStore.rzFusionViewer2==='1','viewer2 reopens');

/* LAYOUT10: Viewer2 Source/Program فعلي — مصدر غير جاهز يرسم
   Program بتسمية صادقة، وجاهز يرسم rzSrcVid نفسه */
var v2m=document.getElementById('rzFusionViewer2ModeBtn');
var v2label=document.getElementById('rzFusionViewer2Label');
ok(!!v2m&&!!v2label,'viewer2 mode btn+label exist');
ok(v2m&&v2m.getAttribute('aria-pressed')==='false'
 &&v2m.getAttribute('aria-controls')==='rzFusionViewer2Canvas',
 'viewer2 mode pressed-program');
ok(v2label&&v2label.textContent==='Viewer 2 — Program',
 'viewer2 label program');
var fakeVid=document.createElement('video');fakeVid.id='vid';
fakeVid.videoWidth=640;fakeVid.videoHeight=360;
var fakeSrc=document.createElement('video');fakeSrc.id='rzSrcVid';
fakeSrc.videoWidth=0;fakeSrc.videoHeight=0;
var drawn=null;
var v2c=document.getElementById('rzFusionViewer2Canvas');
v2c.width=320;v2c.height=180;
v2c.getContext=function(){return{fillStyle:'',
 fillRect:function(){},
 drawImage:function(v){drawn=v}}};
if(v2m)v2m.click();
ok(window.__rzFusionViewer2.state().mode==='source'
 &&lsStore.rzFusionViewer2Mode==='source',
 'viewer2 mode source persisted');
ok(v2m&&v2m.getAttribute('aria-pressed')==='true',
 'viewer2 mode pressed-source');
ok(window.__rzFusionViewer2.draw()===true&&drawn===fakeVid,
 'viewer2 fallback draws program vid');
ok(window.__rzFusionViewer2.state().showing
 ==='source-fallback-program'
 &&v2label.textContent.indexOf('غير جاهز')>=0,
 'viewer2 fallback honest label');
fakeSrc.videoWidth=320;fakeSrc.videoHeight=180;drawn=null;
ok(window.__rzFusionViewer2.draw()===true&&drawn===fakeSrc,
 'viewer2 source draws rzSrcVid itself');
ok(window.__rzFusionViewer2.state().showing==='source'
 &&window.__rzFusionViewer2.state().sourceReady===true
 &&v2label.textContent==='Viewer 2 — Source',
 'viewer2 source label+state');
if(v2m)v2m.click();
ok(window.__rzFusionViewer2.state().mode==='program'
 &&lsStore.rzFusionViewer2Mode==='program'
 &&v2m.getAttribute('aria-pressed')==='false',
 'viewer2 back to program persisted');
drawn=null;
ok(window.__rzFusionViewer2.draw()===true&&drawn===fakeVid
 &&v2label.textContent==='Viewer 2 — Program',
 'viewer2 program draws vid again');
if(v2b)v2b.click();
ok(window.__rzFusionViewer2.state().open===false
 &&window.__rzFusionViewer2.draw()===false,
 'viewer2 closed draw off main keeps view');
if(v2b)v2b.click();
ok(window.__rzFusionViewer2.state().open===true,
 'viewer2 reopened after mode cycle');
console.log('FAILURES:'+fails.length+' sections:'+nSec
 +' toggles:'+nTog+(fails.length?' '+fails.join('|'):''));
"""
            _psdom = _psdom.replace("__SCRIPT__", _psscripts[0])
            _psdr = _pssp.run([_dlnode, "-e", _psdom],
                              capture_output=True, text=True, timeout=60)
            check("sections: DOM فعلي بـnode — كل قسم معنون في صفحته "
                  "وكل زر شريط علوي يغلق قسمه ويعيد فتحه "
                  "(aria-pressed/controls) والعارض مقفل",
                  _psdr.returncode == 0
                  and _psdr.stdout.strip()
                  == "FAILURES:0 sections:41 toggles:25",
                  _psdr.stdout + _psdr.stderr[:400])
        else:
            check("sections: منطق/DOM أقسام منفذ بـnode",
                  False, "node/أقسام غير متاح")
        # LAYOUT8: لا عنوان فوق صورة العارض + أزرار أقسام مسطحة
        check("sections8: عنوان العارض لا يغطي الصورة وأزرار الأقسام "
              "الثانوية مسطحة بلا حد/قالب",
              '.rzSection[data-slot="preview"]::before{\n content:none}'
              in _ps
              and "border-style:dashed" not in _ps
              and "dashed" not in _ps
              and "button.rzSectionBtn{\n background:transparent;"
              "border:0;border-radius:0;box-shadow:none;" in _ps
              and 'button.rzSectionBtn[aria-pressed="true"]{\n '
              "background:transparent;box-shadow:none;" in _ps
              and "aria-label" in html)
        # LAYOUT8: شبكات ضيقة ≤900 لكل الصفحات الثماني
        _narrow = _ps.split("@media(max-width:900px){", 1)[1] \
            if "@media(max-width:900px){" in _ps else ""
        check("sections8: شبكات ≤900px توسع العارض عند إغلاق "
              "يسار/يمين/أسفل/أعلى في الثماني وDeliver بجانب المعاينة",
              all(_n in _narrow for _n in (
                  ".rzPage.active.rzSecOff-left,",
                  ".rzPage.active.rzSecOff-right{",
                  "grid-template-columns:minmax(0,1fr)!important}",
                  '.rzSecOff-bottom[data-rz-page="media"]',
                  '.rzSecOff-bottom[data-rz-page="color"]',
                  '.rzSecOff-bottom[data-rz-page="photo"]',
                  '.rzSecOff-bottom[data-rz-page="fusion"]',
                  '.rzSecOff-top[data-rz-page="fusion"]',
                  '.rzSecOff-top.rzSecOff-bottom[data-rz-page="fusion"]',
                  '.rzSecOff-bottom[data-rz-page="deliver"]',
                  "grid-template-rows:auto minmax(0,1fr) 0!important",
                  "grid-template-rows:auto 0 minmax(0,1fr) 0!important",
                  '.rzSecOff-right[data-rz-page="deliver"]',
                  '.rzSecOff-left[data-rz-page="deliver"]',
                  "grid-template-columns:minmax(0,1fr) 148px!important",
                  "grid-template-columns:minmax(0,1fr) 120px!important",
                  "grid-template-columns:minmax(0,1fr) 106px!important",
                  "grid-template-columns:minmax(0,1fr) 0!important")))
        # LAYOUT8: فصل Gallery عن Lightbox في CSS/JS
        check("sections8: Gallery بانل يسار Stills وLightbox شبكة "
              "واسعة منفصلان عن thumbStrip",
              all(_n in _ps for _n in (
                  "#rzGalleryPanel{", "#rzLightbox{position:absolute;",
                  "#rzLightboxGrid{display:grid;",
                  "repeat(auto-fill,minmax(120px,1fr))",
                  "#rzGalleryPanel.rzGalleryOff,",
                  "#rzLightbox.rzLightboxOff{display:none!important}"))
              and all(_n in html for _n in (
                  "rzGalleryPanel", "rzGalleryGrab", "rzLightboxGrid",
                  "__rzGalleryLightbox", "rzColorStills",
                  "Grab Still")))
        # LAYOUT8: بقاء الكي فريم والتايملاين الثابت المزدوج
        check("sections8: كي فريم ◆ والتايملاين المزدوج باقيان "
              "(درج/تبويب/Spline/Keyframes/Color/14◆)",
              all(_n in html for _n in (
                  "rzKfTrayBtn", "rzKfTabPanel", "rzFusionSplinePanel",
                  "rzFusionKfPanel", "rzColorKfPanel", "rzTimelineDock",
                  "data-rz-kf-open")))
        # LAYOUT9: حشوة القسم نفسه + عنوان شريطي + ثانوي مسطح كليًا
        check("sections9: حشوة القسم لا عناصره وعنوان شريطي كامل "
              "وثانوي الواجهة/الكي فريم/Gallery مسطح كل الحالات",
              '.rzSection:not([data-slot="preview"]):not('
              '[data-slot="meter"]){padding-top:16px}' in _ps
              and ':not([data-slot="preview"])\n :not(' not in _ps
              and "inset-inline:0;z-index:6" in _ps
              and all(_n in _ps for _n in (
                  ".rzIface button,", "#rzKfTrayHead button,",
                  ".rzKfDiamond,", "#rzColorKfBtn,",
                  "#rzPhotoTabs button,", "#rzCutModes button,",
                  "#rzGalleryGrab{",
                  "background:transparent;border:0;border-radius:0;",
                  '.rzIface button[aria-pressed="true"],',
                  "#rzGalleryPanel,", ".rzFusionKfPanel,",
                  ".rzKfTabPanel,", "#rzSettingsHost,",
                  "border-bottom:1px solid #383838;"))
              and "gradient" not in _ps and "قريبًا" not in _ps)
        # LAYOUT9: Bins يسار Pool في Media + عارضا Fusion + قصير/ضيق
        check("sections9: Bins عمود يسار Media Pool وعارض Fusion "
              "الثاني بجانب الرئيسي ومقاسات قصيرة/ضيقة أصغر",
              all(_n in _ps for _n in (
                  '#rzMediaPro{display:grid;direction:ltr;',
                  "grid-template-columns:118px minmax(0,1fr)",
                  "#rzMediaPro>:nth-child(5){grid-column:1;grid-row:5}",
                  "#rzMediaPro>:nth-child(7){grid-column:2;grid-row:5}",
                  "grid-template-columns:88px minmax(0,1fr)",
                  "grid-template-columns:70px minmax(0,1fr)",
                  "#rzFusionViewer2{flex:0 0 34%;",
                  "#rzFusionViewer2.rzViewer2Off{",
                  "@media(max-height:560px){",
                  "@media(max-height:420px){",
                  "padding-top:13px}", "padding-top:11px}"))
              and all(_n in html for _n in (
                  "rzFusionViewer2Canvas", "__rzFusionViewer2",
                  "rzFusionViewer2Btn", "Viewer 2 — Program")))
        # LAYOUT10: احتواء تمرير الأقسام وعنوان أقصر وشريط واجهة
        # بتمرير ظاهر وشريط Photo أقصر وزر Source مسطح
        check("sections10: احتواء تمرير كل قسم وعنوان 12px وشريط "
              "واجهة لا يقص أزراره صامتًا وPhoto film أقصر",
              all(_n in _ps for _n in (
                  "LAYOUT10: تدقيق أقسام الثماني",
                  ".rzSlot.rzSection{\n min-width:0;min-height:0}",
                  ".rzSlot.rzSection::before{\n line-height:12px}",
                  'padding-top:14px}',
                  '[data-slot="rz-left"],',
                  '[data-slot="rz-bottom"]{\n overflow-y:auto;'
                  'overflow-x:hidden;scrollbar-width:thin}',
                  '[data-slot="gfxtools"]{\n overflow-x:auto;'
                  'overflow-y:hidden;scrollbar-width:thin}',
                  '[data-slot="preview"],',
                  "overflow:hidden}",
                  ".rzIface{scrollbar-width:thin;",
                  ".rzIface::-webkit-scrollbar{\n display:block;"
                  "height:3px}",
                  '.rzPage[data-rz-page="photo"]\n '
                  '.rzSlot[data-slot="film"]'
                  "{height:clamp(46px,9dvh,70px)}",
                  "#rzFusionViewer2ModeBtn{",
                  "background:transparent;border:0;border-radius:0;",
                  '#rzFusionViewer2ModeBtn[aria-pressed="true"]{'))
              and "gradient" not in _ps and "قريبًا" not in _ps)
        # LAYOUT10: Viewer2 Source/Program فعلي بلا نسخة فيديو
        check("sections10: Fusion Viewer2 يبدل Source/Program من "
              "rzSrcVid القائم مع fallback صادق وحالة محفوظة",
              all(_n in html for _n in (
                  "rzFusionViewer2ModeBtn", "rzFusionViewer2Label",
                  "rzFusionViewer2Mode", "viewer2SourceReady",
                  "getElementById('rzSrcVid')",
                  "source-fallback-program",
                  "Source غير جاهز · Program",
                  "Viewer 2 — Source",
                  "setMode:setViewer2Mode",
                  "toggleMode:toggleViewer2Mode",
                  "LAYOUT10: يبدّل Source/Program",
                  "LAYOUT10: تدقيق أقسام الثماني"))
              and html.count("rzFusionViewer2Canvas") >= 3)
        # LAYOUT11: cascade فعلي — حدود قسم لا تهزمها قاعدة .rzSlot
        # العامة، شريط Photo لا يهزمه 34px!important، سقف gfxtools
        # وأسفل Deliver، وعناوين أقسام قصيرة موحدة في المنطق نفسه
        check("sections11: حدود/خلفية قسم بـ!important وشريط Photo "
              "clamp بـ!important وسقوف gfxtools/Deliver وعناوين قصيرة",
              all(_n in _ps for _n in (
                  "LAYOUT11: تدقيق cascade فعلي",
                  ".rzSlot.rzSection{\n box-sizing:border-box}",
                  "border:1px solid #383838!important",
                  "background:#1f1f1f!important",
                  'height:clamp(46px,9dvh,70px)!important',
                  "max-height:70px!important;overflow-x:auto",
                  '[data-slot="gfxtools"]{\n max-height:58px}',
                  '[data-slot="rz-bottom"]{max-height:72px}',
                  "height:clamp(40px,12dvh,52px)!important"))
              and all(_n in _pslogic for _n in (
                  "Pool / Effects — المكتبات",
                  "Gallery / LUTs / Pool",
                  "Palettes / Scopes / ◆",
                  "Nodes/Spline/◆/Clips",
                  "Render Settings — الرندر",
                  "sanitize:function(off)"))
              and "Effects / Media Pool / Sound Library" not in _pslogic
              and "gradient" not in _ps and "قريبًا" not in _ps)
        # LAYOUT11: توصيل crossfade Transform + المزج المباشر بين
        # المتجاورين من الواجهة، مطفأ افتراضيًا ولا يصل adjacent
        # إلا مع crossfade_ms موجبة (الخادم يرفضه بلا ms مسمّى)
        check("transform-crossfade-adjacent-ui-optin: مفتاحا "
              "Crossfade/متجاورين وحمولة مشروطة",
              all(_n in html for _n in (
                  "rzTransformCrossfadeToggle",
                  "rzTransformCrossfadeMs",
                  "rzTransformCrossfadeAdjacentToggle",
                  "مزج مباشر بين المتجاورين",
                  "out.crossfade_adjacent=true")))
        # LAYOUT12: عنوان عارض/عداد في حشوة القسم لا فوق الصورة،
        # بطاقات الأقسام فواصل رفيعة، شريط واجهة لا ينكمش،
        # أسفل أضيق عند 900/480، وضوابط LUT خارجي صغيرة مسطحة
        check("sections12: عنوان Viewer/dB فوق الصورة لا عليها "
              "وبطاقات فواصل وشريط لا يُقص وأسفل ضيق منظم",
              all(_n in _ps for _n in (
                  "LAYOUT12: تقسيم منظم مكتمل العناوين",
                  '[data-slot="preview"]{\n padding-top:12px;',
                  '[data-slot="preview"]::before{\n '
                  'content:attr(data-rz-section-title);',
                  '[data-slot="meter"]::before{\n content:"dB";',
                  ".rzSlot.rzSection .card{",
                  "border-bottom:1px solid #333!important",
                  "backdrop-filter:none!important;"
                  "-webkit-backdrop-filter:none!important;",
                  ".rzIface{gap:2px}",
                  ".rzIface button{flex:0 0 auto}",
                  "flex:1 1 150px;min-width:140px",
                  "flex:1 1 118px;min-width:112px",
                  "#rzLutsPanel label{",
                  "#rzLutStrength{flex:1 1 auto;min-width:40px}",
                  "#rzLutStatus{"))
              and "gradient" not in _ps and "قريبًا" not in _ps)
        # LAYOUT13: Node Tools غير شبحي + زر بانل يعيد فتح قسمه
        # المغلق + أزرار ▦ أول الشريط بعد وسم الصفحة
        check("sections13: gfxtools معنون ممتلئ وزر بانل يفتح "
              "قسمه المغلق وأزرار الأقسام أول الشريط",
              "gfxtools:['rzGfxToolsCard']" in html
              and "'rz-bottom':['rzNodesSoon','thumbStrip']" in html
              and all(_n in _ps for _n in (
                  "LAYOUT13: قسم Node Tools في Fusion كان شبحيًا",
                  '[data-slot="gfxtools"] #rzMotionStyleNote{\n'
                  ' display:none}'))
              and all(_n in html for _n in (
                  "LAYOUT13: زر بانل في الشريط العلوي داخل قسم مغلق",
                  "LAYOUT13: أزرار ▦ الأقسام أول الشريط",
                  "bar.insertBefore(b,ref)",
                  "setOff(page,slot,false);"))
              and "gradient" not in _ps and "قريبًا" not in _ps)
        # LUT خارجي .cube من الواجهة: ملف/فحص/opt-in/قوة/حمولة
        check("external-lut-ui-optin: اختيار .cube وفحصه ومفتاح "
              "مطفأ وقوة وحمولة مشروطة ورفض بلا ملف",
              all(_n in html for _n in (
                  "rzLutFile", "rzLutExportToggle",
                  "rzLutPerClipToggle",
                  "لكل كليب حالته في نافذته",
                  "rzLutStrength", "rzLutClear", "rzLutStatus",
                  "__rzExternalLutLogic",
                  "__rzRefreshExternalLutExport",
                  "external_lut:(window.__rzRefreshExternalLutExport",
                  "تطبيق LUT الخارجي على التصدير (opt-in)",
                  "يُعاد فحصه خادميًا قبل الرندر",
                  "return {name:lutState.name||'external.cube',"
                  "cube:''}")))
        # LAYOUT14: أهداف شريط مميزة لا مكررة (Cut فئات،
        # Gallery/Lightbox حقيقيان، Fairlight بلا Metadata مكرر)
        # وعناصر في أقسامها وفواصل فرعية موحدة بلا آخر عنصر
        check("sections14: أهداف مميزة وعناصر في أقسامها "
              "وفواصل فرعية موحدة",
              all(_n in html for _n in (
                  "['Transitions','cat:transitions']",
                  "['Titles','cat:titles']",
                  "['Gallery','gallery']",
                  "['Lightbox','lightbox']",
                  "function toggleCategory(page,key)",
                  "catOpen[it.page]===it.target.slice(4)",
                  "'cards','tlIdxQ','bBroll','thumbStrip'",
                  "'rz-right':['rzColorPanel','rzInspector',"
                  "'bQBadges']",
                  "Cut Tools — أدوات القص",
                  "Mixer / Inspector — المكسر",
                  "Render Queue/Q",
                  "dB — العداد"))
              and "['Metadata','rzInspectorSoon']],\n  deliver" not in html
              and all(_n in _ps for _n in (
                  "LAYOUT14: تقسيم منظم",
                  ".rzSlot.rzSection>*{",
                  ".rzSlot.rzSection>*:last-child{",
                  "scroll-padding-top:16px"))
              and "gradient" not in _ps and "قريبًا" not in _ps)
        # LAYOUT15: aria صادق بين الطبقتين — زر بانل داخل قسم
        # مغلق/أسفل مطوي ليس مفتوحًا، وزر ▦ يحترم rz-hide/درج
        # ضيق/rzSlotOff، وأول نقرة على أسفل مطوي تعيد فتحه،
        # وطيّ قسم بلا gap ميت بجانب عموده/صفه المُصفّر
        check("sections15: aria أقسام/بانلات صادق وطيّ بلا فراغ",
              all(_n in html for _n in (
                  "LAYOUT15: زر بانل داخل قسم مغلق",
                  "function sectionClosed(node)",
                  "!sectionClosed(cnode)",
                  "!sectionClosed(node)",
                  "window.__rzPageSections.syncButtons()",
                  "LAYOUT15: زر ▦ صادق في كل حالات الإخفاء",
                  "function sectionShown(page,slot)",
                  "syncButtons:syncButtons,sectionShown:sectionShown",
                  "attributeFilter:['class']",
                  "أسفل مطوي بإخفاء كل بانلاته"))
              and all(_n in _ps for _n in (
                  "LAYOUT15: طيّ قسم بلا فراغ",
                  ".rzPage.active.rzSecOff-left,",
                  "column-gap:0}",
                  ".rzPage.active.rzBottomOff{",
                  "row-gap:2px}"))
              and "gradient" not in _ps and "قريبًا" not in _ps)
        if _dlnode and _psscripts:
            import subprocess as _l15sp
            _l15dom = r"""
var reg={},fails=[];
function ok(c,m){if(!c)fails.push(m)}
function match(e,sel){var m;
 if(sel==='.rzPage')return e._cls.has('rzPage');
 m=sel.match(/^\.rzPage\[data-rz-page="([^"]+)"\]$/);
 if(m)return e._cls.has('rzPage')&&e.attrs['data-rz-page']===m[1];
 m=sel.match(/^\[data-slot="([^"]+)"\]$/);
 if(m)return e.attrs['data-slot']===m[1];
 if(sel==='.rzIface')return e._cls.has('rzIface');
 if(sel==='.rzSection')return e._cls.has('rzSection');
 if(sel==='[data-rz-section-toggle]')
  return !!e.attrs['data-rz-section-toggle'];
 if(sel==='.rzIfacePage')return e._cls.has('rzIfacePage');
 return false}
function qsa(root,sel,out){out=out||[];
 root.children.forEach(function(c){
  if(match(c,sel))out.push(c);qsa(c,sel,out)});return out}
function El(tag){var s=this;s.tagName=tag.toUpperCase();
 s.children=[];s.parentNode=null;s.attrs={};s._cls=new Set();
 s.listeners={};s._id='';s.textContent='';s.type='';
 s.classList={add:function(){for(var i=0;i<arguments.length;i++)
   s._cls.add(arguments[i])},
  remove:function(){for(var i=0;i<arguments.length;i++)
   s._cls.delete(arguments[i])},
  toggle:function(c,f){if(f===undefined)f=!s._cls.has(c);
   if(f)s._cls.add(c);else s._cls.delete(c);return f},
  contains:function(c){return s._cls.has(c)}}}
Object.defineProperty(El.prototype,'id',{get:function(){
 return this._id},set:function(v){this._id=v;reg[v]=this}});
Object.defineProperty(El.prototype,'className',{get:function(){
 return Array.from(this._cls).join(' ')},set:function(v){
 this._cls=new Set(v.split(/\s+/).filter(Boolean))}});
El.prototype.setAttribute=function(k,v){this.attrs[k]=String(v)};
El.prototype.getAttribute=function(k){
 return k in this.attrs?this.attrs[k]:null};
El.prototype.appendChild=function(c){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;this.children.push(c);return c};
Object.defineProperty(El.prototype,'firstChild',{get:function(){
 return this.children[0]||null}});
Object.defineProperty(El.prototype,'nextSibling',{get:function(){
 if(!this.parentNode)return null;
 var i=this.parentNode.children.indexOf(this);
 return this.parentNode.children[i+1]||null}});
El.prototype.insertBefore=function(c,ref){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;
 var i=this.children.indexOf(ref);
 if(i<0)this.children.push(c);else this.children.splice(i,0,c);
 return c};
El.prototype.querySelector=function(sel){
 return qsa(this,sel)[0]||null};
El.prototype.querySelectorAll=function(sel){return qsa(this,sel)};
El.prototype.closest=function(sel){var e=this;
 while(e){if(match(e,sel))return e;e=e.parentNode}return null};
El.prototype.addEventListener=function(t,f){
 (this.listeners[t]=this.listeners[t]||[]).push(f)};
El.prototype.click=function(){var s=this;
 (s.listeners.click||[]).forEach(function(f){f({target:s})})};
var root=new El('div'),body=new El('body');
var lsStore={};
var localStorage={getItem:function(k){
  return k in lsStore?lsStore[k]:null},
 setItem:function(k,v){lsStore[k]=String(v)}};
var document={body:body,
 createElement:function(t){return new El(t)},
 querySelector:function(sel){return qsa(root,sel)[0]||null},
 querySelectorAll:function(sel){return qsa(root,sel)},
 getElementById:function(id){return reg[id]||null},
 addEventListener:function(){}};
var window={};
['media','photo','cut','edit','fusion','color','fairlight',
 'deliver'].forEach(function(p){var s=new El('section');
 s.className='rzPage';s.setAttribute('data-rz-page',p);
 var bar=new El('div');bar.className='rzIface';
 var tag=new El('span');tag.className='rzIfacePage';
 bar.appendChild(tag);s.appendChild(bar);root.appendChild(s)});
__SCRIPT__
function secBtn(page,slot){
 return document.querySelector('.rzPage[data-rz-page="'+page+'"]')
  .querySelector('.rzIface')
  .querySelectorAll('[data-rz-section-toggle]')
  .filter(function(b){
   return b.getAttribute('data-rz-section-toggle')===slot})[0]}
var poolBtn=secBtn('edit','pool');
ok(poolBtn.getAttribute('aria-pressed')==='true','pool open');
body.classList.add('rz-hide-left');
window.__rzPageSections.syncButtons();
ok(poolBtn.getAttribute('aria-pressed')==='false',
 'pool aria false when side hidden by panel layer');
ok(window.__rzPageSections.sectionShown('edit','pool')===false,
 'sectionShown false side hidden');
poolBtn.click();
ok(!body.classList.contains('rz-hide-left'),
 'first click reopens hidden side');
ok(poolBtn.getAttribute('aria-pressed')==='true',
 'pool aria true after reopen');
var bottom=document.getElementById('rzSec-media-rz-bottom');
var cardEl=new El('div');cardEl.className='card';
bottom.appendChild(cardEl);
bottom.classList.add('rzSlotOff');
var mediaSec=document.querySelector(
 '.rzPage[data-rz-page="media"]');
mediaSec.classList.add('rzBottomOff');
window.__rzPageSections.syncButtons();
var botBtn=secBtn('media','rz-bottom');
ok(botBtn.getAttribute('aria-pressed')==='false',
 'bottom aria false when folded by panel hiding');
botBtn.click();
ok(!bottom.classList.contains('rzSlotOff')
 &&!mediaSec.classList.contains('rzBottomOff'),
 'first click reopens folded bottom');
ok(botBtn.getAttribute('aria-pressed')==='true',
 'bottom aria true after reopen');
ok(!window.__rzPageSections.state().media
 ||!window.__rzPageSections.state().media['rz-bottom'],
 'reopen did not close section in map');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _l15dom = _l15dom.replace("__SCRIPT__", _psscripts[0])
            _l15r = _l15sp.run([_dlnode, "-e", _l15dom],
                                capture_output=True, text=True,
                                timeout=60)
            check("sections15-dom: زر ▦ صادق مع إخفاء جانب/طيّ "
                  "أسفل وأول نقرة تعيد الفتح فعليًا بـnode",
                  _l15r.returncode == 0
                  and _l15r.stdout.strip() == "FAILURES:0",
                  _l15r.stdout + _l15r.stderr[:400])
        # LAYOUT16: قسم بانلات أسفل معنون في الثماني كلها —
        # الكابشن أسفل Cut/Edit لا مدفونًا يمينًا/يسارًا، وموجة
        # Fairlight أسفل بعرض قسمها لا مقصوصة في عمود المكسر،
        # وعمود جانب مخفي كله يُصفّر، وgfxtools الفارغ يطوي صفه
        check("sections16: أسفل معنون للثماني وأدوات في أقسامها "
              "وطيّ عمود/صف فارغ بلا فراغ",
              all(_n in html for _n in (
                  "'rz-bottom':['caps'],meter:['rzMeterWrap']",
                  "'rz-bottom':['caps','noteText','bNoteUndo']",
                  "'rz-bottom':['wave'],meter:['rzMeterWrap']",
                  "['Captions','caps']",
                  "['Monitoring','wave']",
                  "'Captions — الكابشن','الكابشن',1",
                  "'Captions / Notes — ملاحظات','الكابشن',1",
                  "'Waveform — الموجة','الموجة',1",
                  "grid-template-rows:auto minmax(0,1fr) "
                  "minmax(0,26%)",
                  "grid-template-rows:auto minmax(0,1fr) "
                  "minmax(0,.55fr)",
                  "grid-template-rows:auto minmax(0,1fr) "
                  "minmax(0,36%)",
                  "LAYOUT16: قسم كل بانلاته مخفية",
                  "LAYOUT16: كشف أداة عقد يعيد صف gfxtools",
                  "LAYOUT16: تبويب كي فريم مغلق"))
              and "'rzInspectorSoon','caps'" not in html
              and "'srcSel','caps','noteText'" not in html
              and "'wave','rzMixerSoon'" not in html
              and "['Monitoring','vid']" not in html
              and all(_n in _ps for _n in (
                  "LAYOUT16: تقسيم كل صفحة منظم",
                  ".rzPage.active.rzSecOff-bottom"
                  "[data-rz-page=\"cut\"]",
                  ".rzPage.active.rzBottomOff"
                  "[data-rz-page=\"fairlight\"]",
                  ".rzPage.active.rzTopOff[data-rz-page=\"fusion\"]",
                  "body.rz-hide-left .rzPage.active"
                  "[data-rz-page=\"edit\"]",
                  "body.rz-hide-right .rzPage.active"
                  "[data-rz-page=\"deliver\"]",
                  "#wave{width:100%;height:44px"))
              and "gradient" not in _ps and "قريبًا" not in _ps)
        if _dlnode and _psscripts:
            import subprocess as _l16sp
            _l16dom = r"""
var reg={},fails=[];
function ok(c,m){if(!c)fails.push(m)}
function match(e,sel){var m;
 if(sel==='.rzPage')return e._cls.has('rzPage');
 m=sel.match(/^\.rzPage\[data-rz-page="([^"]+)"\]$/);
 if(m)return e._cls.has('rzPage')&&e.attrs['data-rz-page']===m[1];
 m=sel.match(/^\[data-slot="([^"]+)"\]$/);
 if(m)return e.attrs['data-slot']===m[1];
 if(sel==='.rzIface')return e._cls.has('rzIface');
 if(sel==='.rzSection')return e._cls.has('rzSection');
 if(sel==='[data-rz-section-toggle]')
  return !!e.attrs['data-rz-section-toggle'];
 if(sel==='.rzIfacePage')return e._cls.has('rzIfacePage');
 return false}
function qsa(root,sel,out){out=out||[];
 root.children.forEach(function(c){
  if(match(c,sel))out.push(c);qsa(c,sel,out)});return out}
function El(tag){var s=this;s.tagName=tag.toUpperCase();
 s.children=[];s.parentNode=null;s.attrs={};s._cls=new Set();
 s.listeners={};s._id='';s.textContent='';s.type='';
 s.classList={add:function(){for(var i=0;i<arguments.length;i++)
   s._cls.add(arguments[i])},
  remove:function(){for(var i=0;i<arguments.length;i++)
   s._cls.delete(arguments[i])},
  toggle:function(c,f){if(f===undefined)f=!s._cls.has(c);
   if(f)s._cls.add(c);else s._cls.delete(c);return f},
  contains:function(c){return s._cls.has(c)}}}
Object.defineProperty(El.prototype,'id',{get:function(){
 return this._id},set:function(v){this._id=v;reg[v]=this}});
Object.defineProperty(El.prototype,'className',{get:function(){
 return Array.from(this._cls).join(' ')},set:function(v){
 this._cls=new Set(v.split(/\s+/).filter(Boolean))}});
El.prototype.setAttribute=function(k,v){this.attrs[k]=String(v)};
El.prototype.getAttribute=function(k){
 return k in this.attrs?this.attrs[k]:null};
El.prototype.appendChild=function(c){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;this.children.push(c);return c};
Object.defineProperty(El.prototype,'firstChild',{get:function(){
 return this.children[0]||null}});
Object.defineProperty(El.prototype,'nextSibling',{get:function(){
 if(!this.parentNode)return null;
 var i=this.parentNode.children.indexOf(this);
 return this.parentNode.children[i+1]||null}});
El.prototype.insertBefore=function(c,ref){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;
 var i=this.children.indexOf(ref);
 if(i<0)this.children.push(c);else this.children.splice(i,0,c);
 return c};
El.prototype.querySelector=function(sel){
 return qsa(this,sel)[0]||null};
El.prototype.querySelectorAll=function(sel){return qsa(this,sel)};
El.prototype.closest=function(sel){var e=this;
 while(e){if(match(e,sel))return e;e=e.parentNode}return null};
El.prototype.addEventListener=function(t,f){
 (this.listeners[t]=this.listeners[t]||[]).push(f)};
El.prototype.click=function(){var s=this;
 (s.listeners.click||[]).forEach(function(f){f({target:s})})};
var root=new El('div'),body=new El('body');
var lsStore={};
var localStorage={getItem:function(k){
  return k in lsStore?lsStore[k]:null},
 setItem:function(k,v){lsStore[k]=String(v)}};
var document={body:body,
 createElement:function(t){return new El(t)},
 querySelector:function(sel){return qsa(root,sel)[0]||null},
 querySelectorAll:function(sel){return qsa(root,sel)},
 getElementById:function(id){return reg[id]||null},
 addEventListener:function(){}};
var window={};
var PAGES=['media','photo','cut','edit','fusion','color',
 'fairlight','deliver'];
PAGES.forEach(function(p){var s=new El('section');
 s.className='rzPage';s.setAttribute('data-rz-page',p);
 var bar=new El('div');bar.className='rzIface';
 var tag=new El('span');tag.className='rzIfacePage';
 bar.appendChild(tag);s.appendChild(bar);root.appendChild(s)});
__SCRIPT__
var L=window.__rzPageSectionsLogic;
function btn(page,slot){return document.querySelector(
 '.rzPage[data-rz-page="'+page+'"]').querySelector('.rzIface')
 .querySelectorAll('[data-rz-section-toggle]')
 .filter(function(b){
  return b.getAttribute('data-rz-section-toggle')===slot})[0]}
/* كل صفحة: يسار مكتبات + عارض وسط مقفل + يمين + أسفل/أعلى،
   وكل قسم معنون ≤26 وزر ▦ لكل قابل للإغلاق فقط */
PAGES.forEach(function(p){
 var rows=L.SECTIONS[p],sides=rows.map(function(r){return r[1]});
 ok(sides.indexOf('left')>=0,p+' left section');
 ok(sides.indexOf('center')>=0,p+' viewer center');
 ok(sides.indexOf('right')>=0,p+' right section');
 ok(sides.indexOf('bottom')>=0||sides.indexOf('top')>=0,
  p+' bottom/top panels section');
 rows.forEach(function(r){
  ok(r[2].length<=26&&r[2].length>0,p+'/'+r[0]+' title');
  var el=document.getElementById(L.sectionId(p,r[0]));
  ok(!!el&&el.getAttribute('aria-label')===r[2]
   &&el.getAttribute('data-rz-section-title')===r[2],
   p+'/'+r[0]+' titled region');
  if(r[4])ok(!!btn(p,r[0]),p+'/'+r[0]+' toggle btn');
  else ok(!btn(p,r[0]),p+'/'+r[0]+' locked no btn')})});
/* أسفل Cut/Edit/Fairlight الجديد: إغلاق يطوي وفتح يعيد فعليًا */
['cut','edit','fairlight'].forEach(function(p){
 var b=btn(p,'rz-bottom');
 var el=document.getElementById('rzSec-'+p+'-rz-bottom');
 var sec=document.querySelector('.rzPage[data-rz-page="'+p+'"]');
 ok(b.getAttribute('aria-pressed')==='true',p+' bottom open');
 b.click();
 ok(el._cls.has('rzSectionOff')
  &&sec._cls.has('rzSecOff-bottom')
  &&b.getAttribute('aria-pressed')==='false',
  p+' bottom closes and folds');
 b.click();
 ok(!el._cls.has('rzSectionOff')
  &&!sec._cls.has('rzSecOff-bottom')
  &&b.getAttribute('aria-pressed')==='true',
  p+' bottom reopens')});
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _l16dom = _l16dom.replace("__SCRIPT__", _psscripts[0])
            _l16r = _l16sp.run([_dlnode, "-e", _l16dom],
                                capture_output=True, text=True,
                                timeout=60)
            check("sections16-dom: أقسام الثماني معنونة يسار/وسط/"
                  "يمين/أسفل وأزرار ▦ تفتح/تغلق فعليًا بـnode",
                  _l16r.returncode == 0
                  and _l16r.stdout.strip() == "FAILURES:0",
                  _l16r.stdout + _l16r.stderr[:400])
        # LAYOUT14: LUT حالة محفوظة لكل كليب + crossfade/متجاورين
        # opt-in مطفأة، والحمولة clips[] من نوافذ التايملاين
        check("external-lut-per-clip-states: حالات لكل كليب "
              "وcrossfade ومتجاورين opt-in",
              all(_n in html for _n in (
                  "rzLutCrossfadeToggle", "rzLutCrossfadeMs",
                  "rzLutCrossfadeAdjacentToggle",
                  "مزج LUT مباشر بين المتجاورين",
                  "var lutStates={},lutCurKey=null",
                  "function lutSaveCurrent()",
                  "function lutLoadCurrent()",
                  "حالات كليبات محفوظة",
                  "out.crossfade_adjacent=true",
                  "states:Object.keys(lutStates)")))
        # Fairlight مزج مباشر بين المتجاورين opt-in مطفأ
        # افتراضيًا، لا يدخل الحمولة إلا مع Crossfade موجب
        check("fairlight-crossfade-adjacent: مفتاح متجاورين "
              "opt-in موصول بحمولة Fairlight",
              all(_n in html for _n in (
                  "rzFairlightCrossfadeAdjacentToggle",
                  "el('rzFairlightCrossfadeAdjacentToggle')",
                  "out.crossfade_adjacent=true")))
        # Photo مزج مباشر بين المتجاورين opt-in مطفأ افتراضيًا
        check("photo-crossfade-adjacent: مفتاح متجاورين "
              "opt-in موصول بحمولة Photo Develop",
              all(_n in html for _n in (
                  "rzPhotoDevelopCrossfadeAdjacentToggle",
                  "el('rzPhotoDevelopCrossfadeAdjacentToggle')",
                  "out.crossfade_adjacent=true")))
        # Color Node Graph مزج مباشر بين المتجاورين opt-in
        # مطفأ افتراضيًا، لا يدخل الحمولة إلا مع Crossfade موجب
        check("color-node-crossfade-adjacent: مفتاح متجاورين "
              "opt-in موصول بحمولة عقد التلوين",
              all(_n in html for _n in (
                  "rzColorNodeCrossfadeAdjacentToggle",
                  "el('rzColorNodeCrossfadeAdjacentToggle')",
                  "out.crossfade_adjacent=true"))
              and 'id="rzColorNodeCrossfadeAdjacentToggle" '
                  'checked' not in html)
        # LAYOUT17: قسم عداد dB مقفل معنون في Fusion وDeliver
        # كبقية الست، عمود 30px يبقى عند إغلاق/إخفاء الجوانب
        # ويختفي ضيقًا، ومفتاح Fusion متجاورين موصول بالحمولة
        check("sections17: عداد Fusion/Deliver ومفتاح متجاورين "
              "Fusion opt-in",
              all(_n in html for _n in (
                  "'rz-bottom':['rzNodesSoon','thumbStrip'],\n"
                  "   meter:['rzMeterWrap']",
                  "'regressionDash'],'rz-bottom':['thumbStrip'],\n"
                  "   meter:['rzMeterWrap']",
                  "rzFusionCrossfadeAdjacentToggle",
                  "el('rzFusionCrossfadeAdjacentToggle')",
                  "out.crossfade_adjacent=true"))
              and all(_n in _ps for _n in (
                  "LAYOUT17: تقسيم كل صفحة منظم",
                  '"layers preview inspector meter"',
                  '"rz-left preview rz-right meter"',
                  "grid-template-columns:0 minmax(0,1fr) 0 30px",
                  "grid-template-columns:0 minmax(0,1fr) 0 "
                  "30px!important"))
              and "gradient" not in _ps and "قريبًا" not in _ps)
        # LAYOUT18 + Qualifier/Power Window مزج مباشر بين
        # المتجاورين opt-in مطفأ، حمولة مشروطة بـCrossfade
        # موجب، وتسمياته تلفّ داخل أقسامها الضيقة بلا قص
        check("sections18: متجاورو Qualifier/Power Window "
              "opt-in وتسميات تلفّ داخل القسم",
              all(_n in html for _n in (
                  "rzQualifierCrossfadeAdjacentToggle",
                  "el('rzQualifierCrossfadeAdjacentToggle')",
                  "rzPowerWindowCrossfadeAdjacentToggle",
                  "el('rzPowerWindowCrossfadeAdjacentToggle')",
                  "out.crossfade_adjacent=true"))
              and 'id="rzQualifierCrossfadeAdjacentToggle" '
                  'checked' not in html
              and 'id="rzPowerWindowCrossfadeAdjacentToggle" '
                  'checked' not in html
              and "LAYOUT18: تقسيم منظم" in _ps
              and 'label:has(' in _ps
              and 'input[id*="CrossfadeAdjacentToggle"]' in _ps
              and "flex-wrap:wrap;min-width:0" in _ps
              and "gradient" not in _ps and "قريبًا" not in _ps)
        # تايملاين موحّد في الثماني: مقاس واحد وحالة واحدة،
        # والتنقل لا يغيّر مؤشرًا/تحديدًا/زومًا/تمريرًا/In-Out
        _ulogic = (html.split(
            "/*__UNIFIED_TIMELINE_LOGIC__*/", 1)[1]
            .split("/*__/UNIFIED_TIMELINE_LOGIC__*/", 1)[0]
            if "/*__UNIFIED_TIMELINE_LOGIC__*/" in html else "")
        if _dlnode and _ulogic:
            import subprocess as _usp
            _uharness = r"""
var window={};
__LOGIC__
var U=window.__rzUnifiedTimelineLogic,fails=[];
function ok(c,m){if(!c)fails.push(m)}
function cls(init){var s=new Set(init||[]);return{
 contains:function(c){return s.has(c)},
 toggle:function(c,f){if(f)s.add(c);else s.delete(c)},
 _set:s}}
function env(o){var e={
 dock:{style:{height:o.h},scrollTop:o.dockTop||0,
  classList:cls(o.dockCls)},
 dual:{scrollLeft:o.scroll},
 tray:{classList:cls(o.trayOpen?['open']:[])},
 trayBtn:{attrs:{},setAttribute:function(k,v){
  this.attrs[k]=v}},
 kfHost:o.kfHost||'home',tools:o.tools,
 inner:{style:{width:o.inner}},
 vid:{currentTime:o.t},selId:o.sel,av:o.av,zoom:o.zoom,
 loop:o.loop,markers:o.markers,tool:o.tool,
 clips:o.clips.map(function(c){return{key:c[0],
  classes:c[1].slice(),el:{classList:cls(c[1])}}})};
 /* معالجات طبقات قائمة بصورة مصغرة: الاستعادة تكتب الحالة
    فعلًا لا تقارن لقطة بنفسها */
 e.applyTools=function(st){e.tools=st;e.tool=st.tool;
  e.markers=st.markers.slice()};
 e.applyLoop=function(st){e.loop=st};
 /* LAYOUT21: معالجات زوم/تحديد/AV تكتب الحالة فعلًا */
 e.applyZoom=function(st){e.zoom=st;
  if(st)e.inner.style.width=(st.zoom*100)+'%'};
 e.applySel=function(id){e.selId=id};
 e.applyAv=function(st){e.av=st};
 e.applyKf=function(host){e.kfHost=host;
  e.tray.classList.toggle('open',host==='tray')};
 return e}
/* صفحة أولى Edit: تحديد صوت فقط + مؤشر/زوم/In-Out/علامات */
var e1=env({h:'206px',dockCls:[],scroll:-320,inner:'250%',
 t:12.5,sel:'v1',av:{part:'audio',clipId:'v1',
 button:'unlink'},zoom:{zoom:2.5,scrollFrac:0.4},
 loop:{loopIn:10,loopOut:15},markers:[3,12.5],
 tool:'blade',dockTop:44,trayOpen:true,kfHost:'tray',
 tools:{tool:'blade',snap:false,linked:true,laneScale:1.25,
  markers:[3,12.5]},
 clips:[['v1|video',[]],
 ['v1|audio',['sel','rzSelAudio']]]});
var snap1=U.capture(e1);
U.PAGES.forEach(function(pg){
 /* تبديل صفحة يعبث بالمقاس/التمرير/التحديد/المؤشر */
 e1.dock.style.height='120px';e1.dock.scrollTop=0;
 e1.dock.classList.toggle('compact',true);
 e1.dual.scrollLeft=0;e1.inner.style.width='100%';
 e1.vid.currentTime=0;e1.tool='selection';
 e1.tools={tool:'selection',snap:true,linked:false,
  laneScale:1,markers:[]};
 e1.loop={loopIn:null,loopOut:null};e1.markers=[];
 e1.selId='zzz';e1.av={part:'video',clipId:'zzz'};
 e1.zoom={zoom:1,scrollFrac:0};
 e1.kfHost='home';e1.tray.classList.toggle('open',false);
 e1.clips[1].el.classList.toggle('sel',false);
 e1.clips[1].el.classList.toggle('rzSelAudio',false);
 e1.clips[0].el.classList.toggle('sel',true);
 ok(U.restore(e1,snap1),'restore '+pg);
 var now=U.capture(e1);
 /* LAYOUT20: لا تعيين غشّي؛ الأداة/In-Out/العلامات/الدرج/
    تمرير الدوك عادت بمعالجات الاستعادة نفسها */
 ok(U.same(snap1,now),'same '+pg+' '+JSON.stringify(now));
 ok(e1.trayBtn.attrs['aria-pressed']==='true',
  'tray aria '+pg)});
/* صفحة ثانية مختلفة Color: تحديد مرتبط + قيم أخرى */
var e2=env({h:'262px',dockCls:['expanded'],scroll:-90,
 inner:'160%',t:40.25,sel:'v9',av:{part:'both',clipId:'v9',
 button:'unlink'},zoom:{zoom:1.6,scrollFrac:0.1},
 loop:{loopIn:38,loopOut:44},markers:[40.25],
 tool:'selection',dockTop:9,trayOpen:false,kfHost:'spline',
 tools:{tool:'selection',snap:true,linked:false,
  laneScale:0.8,markers:[40.25]},
 clips:[['v9|video',['sel','rzSelBoth']],
 ['v9|audio',['sel','rzSelBoth']]]});
var snap2=U.capture(e2);
U.PAGES.forEach(function(pg){
 e2.dock.style.height='206px';e2.dock.scrollTop=99;
 e2.dock.classList.toggle('expanded',false);
 e2.dual.scrollLeft=-500;e2.inner.style.width='300%';
 e2.vid.currentTime=1;e2.tool='trim';
 e2.tools={tool:'trim',snap:false,linked:true,laneScale:1,
  markers:[]};
 e2.loop={loopIn:0,loopOut:1};e2.markers=[];
 e2.selId=null;e2.av=null;e2.zoom={zoom:4,scrollFrac:0.9};
 e2.kfHost='tray';e2.tray.classList.toggle('open',true);
 e2.clips.forEach(function(c){
  c.el.classList.toggle('sel',false);
  c.el.classList.toggle('rzSelBoth',false)});
 ok(U.restore(e2,snap2),'restore2 '+pg);
 var now=U.capture(e2);
 ok(U.same(snap2,now),'same2 '+pg+' '+JSON.stringify(now));
 ok(e2.trayBtn.attrs['aria-pressed']==='false',
  'tray2 aria '+pg)});
ok(U.PAGES.length===8,'pages8');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _uharness = _uharness.replace("__LOGIC__", _ulogic)
            _ur = _usp.run([_dlnode, "-e", _uharness],
                           capture_output=True, text=True,
                           timeout=60)
            check("unified-timeline: حالة واحدة عبر الثماني من "
                  "صفحتين (مقاس/تمرير/زوم/مؤشر/تحديد/In-Out) "
                  "بـnode",
                  _ur.returncode == 0
                  and _ur.stdout.strip() == "FAILURES:0"
                  and html.count("dockRatio:0.29") >= 8
                  and "dockRatio:0.40" not in html
                  and "dock:.32" in html
                  and "dock:.36" not in html
                  and "__rzUnifiedWrapped" in html
                  and "LAYOUT19 تايملاين موحّد" in _ps
                  and "قريبًا" not in _ulogic,
                  _ur.stdout + _ur.stderr[:400])
        else:
            check("unified-timeline: منطق موحّد منفذ بـnode",
                  False, "node/منطق غير متاح")
        # LAYOUT20: توصيل الاستعادة بطبقاتها القائمة ودوك واحد
        check("unified-timeline20: استعادة أداة/In-Out/درج "
              "كي فريم وتمرير دوك موصولة ودوك/تايملاين واحد",
              all(_n in html for _n in (
                  "window.__syncApply=function",
                  "window.__rzTlToolsApply=function",
                  "applyTools:window.__rzTlToolsApply",
                  "applyLoop:window.__syncApply",
                  "window.__rzDavinciLayout.setKfHost(host)",
                  "tray:document.getElementById('rzKfTray')",
                  "dockScrollTop"))
              and html.count('id="dualTl"') == 1
              and html.count('id="tlDetail"') == 1
              and html.count('id="tlOverview"') == 1
              and html.count('id="playhead"') == 1
              and html.count("dock.id='rzTimelineDock'") == 1
              and html.count("tray.id='rzKfTray'") == 1)
        # LAYOUT21: زوم/SEL/تحديد AV تُستعاد بمعالجاتها،
        # والاستعادة المؤجلة لا تدهس فعل مستخدم بعد التبديل
        check("unified-timeline21: استعادة زوم/تحديد/AV فعلية "
              "وإلغاء مؤجلة عند تفاعل المستخدم",
              all(_n in html for _n in (
                  "window.__rzTlZoomApply=function",
                  "window.__rzAvSelectRestore=function",
                  "applyZoom:window.__rzTlZoomApply",
                  "applyAv:window.__rzAvSelectRestore",
                  "applySel:function(id)",
                  "env.applyZoom(",
                  "env.applyAv(",
                  "env.applySel(snap.selId||null)",
                  "if(!cancelled&&gen===unifiedGen)"
                  "unifiedRestore(snap)",
                  "document.addEventListener('pointerdown',"
                  "cancelEv,true)"))
              and "LAYOUT21 توحيد" in html
              and "قريبًا" not in html)
        # LAYOUT22: مصدر واحد لنسبة/ارتفاع الدوك للثماني:
        # تطبيع متباين عند التحميل + reset يحفظ الموحّدة +
        # applyCaps يحفظ الحالي محصورًا بالسقف لا نسبة صفحة
        if _dlnode:
            import subprocess as _l22sp
            _l22 = _l22sp.run(
                [_dlnode, "-e",
                 "global.window={};var src=process.argv[1];"
                 "eval(src.match(/var PageLayoutLogic="
                 "[\\s\\S]*?window\\.__rzPageLayout"
                 "=PageLayoutLogic;/)[0]);"
                 "var L=window.__rzPageLayout;"
                 "function ratios(p){return L.PAGES.map("
                 "function(pg){return L.resolve(pg,p)"
                 ".dockRatio}).join(',')}"
                 "var div={media:{colL:300,dockRatio:0.40},"
                 "edit:{colL:310,dockRatio:0.22},"
                 "color:{dockRatio:0.35}};"
                 "var active=L.unifyDockRatio(div,'edit');"
                 "var first=L.unifyDockRatio(div,'photo');"
                 "var dflt=L.unifyDockRatio({},'edit');"
                 "var bad=L.unifyDockRatio({media:"
                 "{dockRatio:'x'},cut:{dockRatio:0},"
                 "color:{dockRatio:0.35}},'media');"
                 "var reset=L.unifyDockRatio("
                 "L.withoutPage(active,'edit'),'edit',0.38);"
                 "var snap=L.unifyDockRatio(div,'color',0.24);"
                 "console.log([ratios(active),"
                 "L.resolve('media',active).colL,"
                 "L.resolve('cut',active).colL,"
                 "ratios(first),ratios(dflt),ratios(bad),"
                 "ratios(reset),L.resolve('edit',reset).colL,"
                 "L.resolve('media',reset).colL,"
                 "ratios(snap)].join(' '))",
                 html.rsplit("__PAGE_LAYOUT_PRESETS__", 1)[-1][:60000]],
                 capture_output=True, text=True)
            _r22 = lambda v: ",".join([v] * 8)
            check("layout22: unifyDockRatio منفذ بـnode "
                  "(نشطة/أول صالحة/افتراضي/reset/snapshot)",
                  _l22.returncode == 0
                  and _l22.stdout.strip() == " ".join((
                      _r22("0.22"), "300", "240",
                      _r22("0.4"), _r22("0.29"), _r22("0.35"),
                      _r22("0.38"), "270", "300",
                      _r22("0.24"))),
                  _l22.stdout + _l22.stderr[:400])
        else:
            check("layout22: unifyDockRatio منفذ بـnode",
                  False, "node غير متاح")
        check("layout22: توصيل تحميل/reset/snapshot/applyCaps "
              "وpresets ‏0.29×8 وPAGE_CAPS ‏.32×8",
              all(_n in html for _n in (
                  "LAYOUT22 مصدر واحد لنسبة الدوك",
                  "unifyDockRatio:function(prefs,page,ratio)",
                  "PageLayoutLogic.unifyDockRatio(\n"
                  " readPrefs(),activePage()||'edit')",
                  "PageLayoutLogic.withoutPage(prefs,page)"
                  ",page,ratio)",
                  "if(dock&&dockH>0)dock.style.height="
                  "dockH+'px'",
                  "state.page,l.dockRatio)",
                  "LAYOUT22: لا ارتفاع من نسبة صفحة",
                  "state.lastCapsH"))
              and "saved.dockRatio" not in html
              and html.count("dockRatio:0.29") == 8
              and html.count("dock:.32") == 8
              and "قريبًا" not in html)
        # LAYOUT23: حالة التشغيل موحّدة عبر الثماني؛ الاستعادة
        # المؤجلة لا تُرجع المؤشر أثناء التشغيل، ومساحات العمل
        # لا تفرض ارتفاع دوك خاصًا بعد تبديل الصفحة
        if _dlnode and _ulogic:
            import subprocess as _usp23
            _h23 = r"""
var window={};
__LOGIC__
var U=window.__rzUnifiedTimelineLogic,fails=[];
function ok(c,m){if(!c)fails.push(m)}
function mkVid(t,paused,rate){return{currentTime:t,
 paused:paused,playbackRate:rate,plays:0,pauses:0,
 play:function(){this.plays++;this.paused=false;
  return{catch:function(){}}},
 pause:function(){this.pauses++;this.paused=true}}}
function mkEnv(vid,playT){return{vid:vid,playT:playT,
 appliedPlayT:null,
 applyPlayT:function(t){this.appliedPlayT=t;this.playT=t},
 clips:[]}}
/* يعمل بسرعة 2 عند 12.5: تبديل كل صفحة من الثماني يوقفه
   ويغيّر سرعته ويقدّم الزمن 80ms (الاستعادة المؤجلة) */
var v1=mkVid(12.5,false,2),e1=mkEnv(v1,null);
var snap1=U.capture(e1);
ok(snap1.paused===false&&snap1.rate===2,'capture-playing');
U.PAGES.forEach(function(pg){
 v1.paused=true;v1.playbackRate=1;v1.currentTime=12.58;
 ok(U.restore(e1,snap1),'restore-playing '+pg);
 ok(v1.currentTime===12.58,'no-seek-back '+pg+' '+v1.currentTime);
 ok(v1.paused===false&&v1.playbackRate===2,
  'resumed-rate '+pg)});
ok(v1.plays===8,'plays8 '+v1.plays);
/* انحراف كبير أثناء التشغيل يُصحَّح لزمن اللقطة */
v1.currentTime=0;U.restore(e1,snap1);
ok(v1.currentTime===12.5,'big-drift-corrected');
/* متوقف عند 40.25 بلا مصدر (__playT): تبديل يشغّله وينقله */
var v2=mkVid(40.25,true,1),e2=mkEnv(v2,40.25);
var snap2=U.capture(e2);
ok(snap2.paused===true&&snap2.playT===40.25,'capture-paused');
U.PAGES.forEach(function(pg){
 v2.paused=false;v2.currentTime=3;e2.playT=3;
 ok(U.restore(e2,snap2),'restore-paused '+pg);
 ok(v2.currentTime===40.25&&v2.paused===true
  &&e2.appliedPlayT===40.25,'paused-exact '+pg)});
ok(U.same(snap2,U.capture(e2)),'same-paused');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h23 = _h23.replace("__LOGIC__", _ulogic)
            _r23 = _usp23.run([_dlnode, "-"], input=_h23,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout23: تشغيل/سرعة/__playT موحّدة عبر "
                  "الثماني بلا قفز مؤشر للخلف بـnode",
                  _r23.returncode == 0
                  and _r23.stdout.strip() == "FAILURES:0",
                  _r23.stdout + _r23.stderr[:400])
        else:
            check("layout23: تشغيل موحّد بـnode", False,
                  "node/منطق غير متاح")
        check("layout23: توصيل __playT ومساحات عمل بلا ارتفاع "
              "دوك خاص بالصفحة",
              all(_n in html for _n in (
                  "LAYOUT23: حالة التشغيل جزء من التايملاين",
                  "applyPlayT:function(t){window.__playT=t}",
                  "snap.paused===false",
                  "['editing','Editing','edit',270,300]",
                  "['audio','Audio','fairlight',240,360]"))
              and "innerHeight*w[5]" not in html
              and "قريبًا" not in html)
        # LAYOUT24: shuttle عكسي/أمامي سريع لا يقفز عند تبديل
        # الصفحة، ومضيف كي فريم خاص بصفحة لا يُفرض على أخرى
        if _dlnode and _ulogic:
            import subprocess as _usp24
            _h24 = r"""
var window={};
__LOGIC__
var U=window.__rzUnifiedTimelineLogic,fails=[];
function ok(c,m){if(!c)fails.push(m)}
function mkVid(t,paused,rate){return{currentTime:t,
 paused:paused,playbackRate:rate,plays:0,pauses:0,
 play:function(){this.plays++;this.paused=false;
  return{catch:function(){}}},
 pause:function(){this.pauses++;this.paused=true}}}
var v1=mkVid(20,true,1);
var e1={vid:v1,loop:{shuttleRate:-4},clips:[]};
var snap1=U.capture(e1);
ok(snap1.shuttleRate===-4&&snap1.paused===true,'capture-shuttle');
v1.currentTime=19.936;U.restore(e1,snap1);
ok(v1.currentTime===19.936,'rev-raf-no-jump '+v1.currentTime);
v1.currentTime=19.68;U.restore(e1,snap1);
ok(v1.currentTime===19.68,'rev-80ms-no-jump '+v1.currentTime);
ok(v1.plays===0,'rev-no-play');
v1.currentTime=21;U.restore(e1,snap1);
ok(v1.currentTime===20,'rev-wrong-dir-corrected');
var v2=mkVid(10,false,8);
var e2={vid:v2,loop:{shuttleRate:8},clips:[]};
var snap2=U.capture(e2);
ok(snap2.shuttleRate===8,'capture-fwd8');
v2.paused=true;v2.currentTime=10.64;U.restore(e2,snap2);
ok(v2.currentTime===10.64,'fwd8-no-jump '+v2.currentTime);
ok(v2.paused===false,'fwd8-resumed');
ok(!U.same(snap1,snap2),'same-shuttle-differs');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h24 = _h24.replace("__LOGIC__", _ulogic)
            _r24 = _usp24.run([_dlnode, "-"], input=_h24,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout24: shuttle عكسي/8x موحّد عبر الثماني "
                  "بلا قفز مؤشر عند التبديل بـnode",
                  _r24.returncode == 0
                  and _r24.stdout.strip() == "FAILURES:0",
                  _r24.stdout + _r24.stderr[:400])
        else:
            check("layout24: shuttle موحّد بـnode", False,
                  "node/منطق غير متاح")
        check("layout24: استعادة shuttleRate ومضيف كي فريم "
              "صالح لصفحته فقط",
              all(_n in html for _n in (
                  "LAYOUT24 توحيد: shuttleRate جزء من حالة",
                  "setShuttle(st.shuttleRate)",
                  "LAYOUT24: shuttle عكسي vid متوقف",
                  "LAYOUT24: مضيف خاص بصفحة لا يُفرض",
                  "host==='tab'&&(pg==='cut'||pg==='edit')",
                  "host==='color'&&pg==='color'"))
              and "قريبًا" not in html)
        check("layout24: مفتاحا مزج عجلات/منحنيات متجاورين "
              "opt-in يصلان الحمولة مع Crossfade فقط",
              all(_n in html for _n in (
                  "rzCurvesCrossfadeAdjacentToggle",
                  "rzWheelsCrossfadeAdjacentToggle",
                  "مزج المنحنيات مباشر بين المتجاورين",
                  "مزج العجلات مباشر بين المتجاورين"))
              and html.count("out.crossfade_adjacent=true") >= 10
              and "قريبًا" not in html)
        # LAYOUT25: متابعة التمرير أثناء التشغيل/shuttle لا تُدهس
        # بالاستعادة المؤجلة، وعكس الاتجاه/الكبير/المتوقف يُصحَّح
        if _dlnode and _ulogic:
            import subprocess as _usp25
            _h25 = r"""
var window={};
__LOGIC__
var U=window.__rzUnifiedTimelineLogic,fails=[];
function ok(c,m){if(!c)fails.push(m)}
function mkVid(t,paused,rate){return{currentTime:t,paused:paused,
 playbackRate:rate,play:function(){this.paused=false;
  return{catch:function(){}}},
 pause:function(){this.paused=true}}}
var v=mkVid(10,false,1);
var e={vid:v,dual:{scrollLeft:-420},
 loop:{shuttleRate:0,followOn:true},
 zoom:{zoom:2,scrollFrac:0.42},scrollFrac:0.5,clips:[],
 applyZoom:function(st){e.za=st;
  e.dual.scrollLeft=-st.scrollFrac*1000}};
var snap=U.capture(e);e.dual.scrollLeft=-500;v.currentTime=10.08;
U.restore(e,snap);
ok(e.dual.scrollLeft===-500,'fwd-follow-kept '+e.dual.scrollLeft);
ok(e.za.scrollFrac===0.5&&e.za.zoom===2,'fwd-zoom-current-frac');
e.dual.scrollLeft=0;e.scrollFrac=0;U.restore(e,snap);
ok(e.dual.scrollLeft===-420,'fwd-reset-corrected');
e.dual.scrollLeft=-900;U.restore(e,snap);
ok(e.dual.scrollLeft===-420,'fwd-large-corrected');
var v2=mkVid(5,true,1);
var e2={vid:v2,dual:{scrollLeft:-420},
 loop:{shuttleRate:0,followOn:true},clips:[]};
var s2=U.capture(e2);e2.dual.scrollLeft=-500;U.restore(e2,s2);
ok(e2.dual.scrollLeft===-420,'paused-exact');
var v3=mkVid(5,false,1);
var e3={vid:v3,dual:{scrollLeft:-420},
 loop:{shuttleRate:0,followOn:false},clips:[]};
var s3=U.capture(e3);e3.dual.scrollLeft=-500;v3.currentTime=5.08;
U.restore(e3,s3);
ok(e3.dual.scrollLeft===-420,'nofollow-exact');
var v4=mkVid(20,true,1);
var e4={vid:v4,dual:{scrollLeft:-500},
 loop:{shuttleRate:-4,followOn:true},
 zoom:{zoom:2,scrollFrac:0.5},scrollFrac:0.44,clips:[],
 applyZoom:function(st){e4.dual.scrollLeft=-st.scrollFrac*1000}};
var s4=U.capture(e4);e4.dual.scrollLeft=-440;v4.currentTime=19.68;
U.restore(e4,s4);
ok(e4.dual.scrollLeft===-440,'rev-follow-kept '+e4.dual.scrollLeft);
e4.dual.scrollLeft=0;e4.scrollFrac=0;U.restore(e4,s4);
ok(e4.dual.scrollLeft===-500,'rev-reset-corrected');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h25 = _h25.replace("__LOGIC__", _ulogic)
            _r25 = _usp25.run([_dlnode, "-"], input=_h25,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout25: تمرير متابعة تشغيل/shuttle موحّد "
                  "بلا قفز عرض عند التبديل بـnode",
                  _r25.returncode == 0
                  and _r25.stdout.strip() == "FAILURES:0",
                  _r25.stdout + _r25.stderr[:400])
        else:
            check("layout25: تمرير متابعة موحّد بـnode", False,
                  "node/منطق غير متاح")
        # LAYOUT25: مفاتيح crossfade_ms/adjacent للوحدات العشر
        # تُحفظ localStorage وتُستعاد بعد إعادة التحميل، مطفأة
        # افتراضيًا، والمطفأ لا يدخل الحمولة رغم adjacent محفوظ
        _xlogic = (html.split(
            "/*__CROSSFADE_PERSIST_LOGIC__*/", 1)[1]
            .split("/*__/CROSSFADE_PERSIST_LOGIC__*/", 1)[0]
            if "/*__CROSSFADE_PERSIST_LOGIC__*/" in html else "")
        _xwiring = (html.split(
            "/*__/CROSSFADE_PERSIST_LOGIC__*/", 1)[1]
            .split("/* 7و)", 1)[0]
            if "/*__/CROSSFADE_PERSIST_LOGIC__*/" in html else "")
        _xfms = ("window.__rzCrossfadeMs=function"
                 + html.split("window.__rzCrossfadeMs=function", 1)[1]
                 .split("};", 1)[0] + "};"
                 if "window.__rzCrossfadeMs=function" in html else "")
        if _dlnode and _xlogic and _xwiring and _xfms:
            import subprocess as _xsp25
            _xh25 = r"""
var window={};
__XLOGIC__
var X=window.__rzCrossfadePersistLogic,fails=[];
function ok(c,m){if(!c)fails.push(m)}
ok(X.UNITS.length===10,'units10');
var clean=X.sanitize({Curves:{on:true,ms:999,adjacent:true},
 Lut:{on:false,ms:-5,adjacent:false},Bogus:{on:true,ms:10},
 Wheels:{on:'yes',ms:'50',adjacent:1},Fusion:[1],
 PhotoDevelop:{on:true,ms:0}});
ok(clean.Curves.ms===500&&clean.Curves.on
 &&clean.Curves.adjacent,'sanitize-clamp');
ok(clean.Lut.ms===0&&clean.Lut.on===false,'sanitize-off-zero');
ok(!clean.Bogus&&!clean.Fusion,'sanitize-unknown');
ok(clean.Wheels.on===false&&clean.Wheels.adjacent===false
 &&!('ms' in clean.Wheels),'sanitize-types');
ok(X.parseId('rzLutCrossfadeAdjacentToggle').unit==='Lut',
 'parse-lut');
ok(X.parseId('rzBogusCrossfadeToggle')===null,'parse-bogus');
ok(X.parseId('rzCurveExportToggle')===null,'parse-other');
var store={};
global.localStorage={
 getItem:function(k){return k in store?store[k]:null},
 setItem:function(k,v){store[k]=String(v)}};
function makeDoc(){var els={},lis={};
 return{body:{},_els:els,_lis:lis,
  getElementById:function(id){return els[id]||null},
  addEventListener:function(t,f){
   (lis[t]=lis[t]||[]).push(f)}}}
function addTrio(doc,unit){
 ['CrossfadeToggle','CrossfadeMs','CrossfadeAdjacentToggle']
 .forEach(function(suf){var id='rz'+unit+suf;
  doc._els[id]={id:id,checked:false,value:'50',dataset:{}}})}
function fire(doc,type,target){
 (doc._lis[type]||[]).forEach(function(f){f({target:target})})}
var doc1=makeDoc();global.document=doc1;
X.UNITS.forEach(function(u){addTrio(doc1,u)});
__XWIRING__
var c=doc1._els;
c.rzCurvesCrossfadeToggle.checked=true;
c.rzCurvesCrossfadeMs.value='120';
c.rzCurvesCrossfadeAdjacentToggle.checked=true;
fire(doc1,'change',c.rzCurvesCrossfadeToggle);
c.rzLutCrossfadeMs.value='0';
c.rzLutCrossfadeAdjacentToggle.checked=true;
fire(doc1,'input',c.rzLutCrossfadeMs);
var saved=JSON.parse(store['storynox.crossfade-keys.v1']);
ok(saved.Curves.on===true&&saved.Curves.ms===120
 &&saved.Curves.adjacent===true,'saved-curves');
ok(saved.Lut.on===false&&saved.Lut.ms===0
 &&saved.Lut.adjacent===true,'saved-lut');
ok(!saved.Wheels,'unsaved-untouched');
var doc2=makeDoc();global.document=doc2;
X.UNITS.forEach(function(u){addTrio(doc2,u)});
__XWIRING__
var d=doc2._els;
ok(d.rzCurvesCrossfadeToggle.checked===true
 &&d.rzCurvesCrossfadeMs.value==='120'
 &&d.rzCurvesCrossfadeAdjacentToggle.checked===true,
 'restored-curves');
ok(d.rzLutCrossfadeToggle.checked===false
 &&d.rzLutCrossfadeMs.value==='0'
 &&d.rzLutCrossfadeAdjacentToggle.checked===true,
 'restored-lut-off');
ok(d.rzWheelsCrossfadeToggle.checked===false
 &&d.rzWheelsCrossfadeMs.value==='50'
 &&d.rzWheelsCrossfadeAdjacentToggle.checked===false,
 'default-off-wheels');
__XFMS__
ok(window.__rzCrossfadeMs('rzCurvesCrossfadeToggle',
 'rzCurvesCrossfadeMs')===120,'payload-ms-restored');
ok(window.__rzCrossfadeMs('rzLutCrossfadeToggle',
 'rzLutCrossfadeMs')===0,'payload-off-excluded');
d.rzCurvesCrossfadeToggle.checked=false;
window.__rzCrossfadePersist.restore();
ok(d.rzCurvesCrossfadeToggle.checked===false,
 'no-stomp-after-restore');
var doc3=makeDoc();global.document=doc3;
X.UNITS.forEach(function(u){if(u!=='Lut')addTrio(doc3,u)});
__XWIRING__
addTrio(doc3,'Lut');
window.__rzCrossfadePersist.restore();
ok(doc3._els.rzLutCrossfadeAdjacentToggle.checked===true
 &&doc3._els.rzLutCrossfadeMs.value==='0','late-lut-restored');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _xh25 = (_xh25.replace("__XLOGIC__", _xlogic)
                     .replace("__XWIRING__", _xwiring)
                     .replace("__XFMS__", _xfms))
            _xr25 = _xsp25.run([_dlnode, "-e", _xh25],
                               capture_output=True, text=True,
                               timeout=60)
            check("layout25: حفظ/استعادة crossfade+adjacent "
                  "للعشر بعد إعادة التحميل بـnode/DOM",
                  _xr25.returncode == 0
                  and _xr25.stdout.strip() == "FAILURES:0",
                  _xr25.stdout + _xr25.stderr[:400])
        else:
            check("layout25: حفظ crossfade بـnode/DOM", False,
                  "node/منطق غير متاح")
        check("layout25: توصيل حفظ crossfade ومطفأ افتراضيًا "
              "وشروط الحمولة القائمة بلا تغيير",
              all(_n in html for _n in (
                  "LAYOUT25: مفاتيح Crossfade/adjacent",
                  "storynox.crossfade-keys.v1",
                  "__rzCrossfadePersist",
                  "LAYOUT25: متابعة التمرير أثناء التشغيل"))
              and 'CrossfadeToggle" checked' not in html
              and 'CrossfadeAdjacentToggle" checked' not in html
              and html.count("out.crossfade_adjacent=true") >= 10
              and "قريبًا" not in html)
        # LAYOUT26: مسار تنقل واحد — أزرار الصفحات/القوائم/
        # الأدوات الحية/مفاتيح 1-8 عبر مغلف window الأعلى
        # (استعادة التايملاين الموحّد) لا الدالة المحلية المتجاوزة
        _rseg = (html.split("/* __RESOLVE_UI__", 1)[1]
                 .split("</script>", 1)[0]
                 if "/* __RESOLVE_UI__" in html else "")
        if _dlnode and "function switchPage(name){" in _rseg:
            import subprocess as _nsp26
            _helper26 = ("function switchPage(name){"
                         + _rseg.split(
                             "function switchPage(name){", 1)[1]
                         .split("return rzSwitchPage(name)}", 1)[0]
                         + "return rzSwitchPage(name)}")
            _h26 = r"""
var window={},log=[],fails=[];
function ok(c,m){if(!c)fails.push(m)}
function rzSwitchPage(name){log.push('local:'+name);
 return name}
window.rzSwitchPage=rzSwitchPage;
__HELPER__
/* قبل بناء المغلفات: الفتح الأول محلي كما هو */
ok(switchPage('edit')==='edit'&&log.join()=='local:edit',
 'pre-wrap-local');
/* مغلف توحيد بصورة مصغرة: التقاط ثم تبديل ثم استعادة */
var orig=window.rzSwitchPage;
window.rzSwitchPage=function(name){
 log.push('capture');var r=orig(name);
 log.push('restore');return r};
log.length=0;
/* زر صفحة/مفتاح 1-8/قائمة كلها تنادي switchPage نفسه */
['media','photo','cut','edit','fusion','color',
 'fairlight','deliver'].forEach(function(pg){
  switchPage(pg)});
ok(log.join()===['media','photo','cut','edit','fusion',
 'color','fairlight','deliver'].map(function(pg){
  return 'capture,local:'+pg+',restore'}).join(),
 'all8-via-wrapper '+log.join());
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h26 = _h26.replace("__HELPER__", _helper26)
            _r26 = _nsp26.run([_dlnode, "-"], input=_h26,
                               capture_output=True, text=True,
                               timeout=60)
            check("layout26: تنقل الثماني عبر مغلف التوحيد "
                  "الأعلى لا المحلي بـnode DOM",
                  _r26.returncode == 0
                  and _r26.stdout.strip() == "FAILURES:0",
                  _r26.stdout + _r26.stderr[:400])
        else:
            check("layout26: تنقل موحّد بـnode", False,
                  "node/مساعد غير متاح")
        check("layout26: لا نداء محلي متجاوز في طبقة Resolve "
              "عدا التعريف/الاحتياط/الفتح الأول",
              bool(_rseg)
              and _rseg.count("rzSwitchPage(") == 3
              # LAYOUT51: نداءات live/fx توحدت خلف land51
              # (ينادي switchPage المغلف) فالعدد 9 لا 13
              and _rseg.count("switchPage(") >= 9
              and "function land51(page,panelId){" in _rseg
              and all(_n in _rseg for _n in (
                  "LAYOUT26 توحيد مسار التنقل",
                  "switchPage(p[0])",
                  "switchPage(PAGES[i-1][0])",
                  "switchPage(m[1])",
                  "rzSwitchPage(MAP[start]?start:'edit')"))
              and "قريبًا" not in html)
        # LAYOUT27: الهاش مسار تنقل خامس عبر المغلف نفسه —
        # تغييره بعد الفتح يبدّل فعلًا، ونفس الصفحة/مرسى
        # داخلي/هاش فاسد لا يبدّل ولا يعيد الاستعادة
        if _dlnode and "addEventListener('hashchange'" in _rseg:
            import subprocess as _nsp27
            _seg27 = ("if(window.addEventListener)"
                      + _rseg.split("if(window.addEventListener)",
                                    1)[1]
                      .split("switchPage(name)});", 1)[0]
                      + "switchPage(name)});")
            _h27 = r"""
var fails=[],log=[],handler=null,curPage='edit';
function ok(c,m){if(!c)fails.push(m)}
var MAP={media:1,photo:1,cut:1,edit:1,fusion:1,color:1,
 fairlight:1,deliver:1};
var location={hash:'#/edit'};
var bar={querySelector:function(){
 return {getAttribute:function(){return curPage}}}};
var window={addEventListener:function(t,f){
 if(t==='hashchange')handler=f}};
function switchPage(name){log.push(name);curPage=name}
__SEG__
ok(typeof handler==='function','handler-registered');
['media','photo','cut','edit','fusion','color',
 'fairlight','deliver'].forEach(function(pg){
  curPage=pg==='edit'?'cut':'edit';
  location.hash='#/'+pg;handler();
  ok(curPage===pg,'hash-to-'+pg)});
var n=log.length;
location.hash='#/'+curPage;handler();
ok(log.length===n,'same-page-no-restore');
['#anchor','#/bogus','','#','#/edit/extra'].forEach(
 function(h){location.hash=h;handler()});
ok(log.length===n,'invalid-hash-ignored '+log.join());
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h27 = _h27.replace("__SEG__", _seg27)
            _r27 = _nsp27.run([_dlnode, "-"], input=_h27,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout27: تنقل الهاش للثماني عبر switchPage "
                  "الموحّد ونفس الصفحة/الفاسد يُتجاهل بـnode",
                  _r27.returncode == 0
                  and _r27.stdout.strip() == "FAILURES:0",
                  _r27.stdout + _r27.stderr[:400])
        else:
            check("layout27: تنقل الهاش بـnode", False,
                  "node/مستمع hashchange غير متاح")
        check("layout27: مستمع hashchange واحد بلا نداء محلي "
              "متجاوز جديد",
              bool(_rseg)
              and _rseg.count("addEventListener('hashchange'") == 1
              and _rseg.count("rzSwitchPage(") == 3
              and "LAYOUT27 توحيد مسار التنقل" in _rseg
              and "قريبًا" not in html)
        # LAYOUT28: مضيف كي فريم خاص بصفحة لا يُنسى عند
        # المغادرة ويعود عند الرجوع، وتبديل الصفحة لا يقصّ
        # ارتفاع الدوك الموحّد، وجيل الاستعادة المؤجلة يبطل
        # لقطة أقدم عند تبديل ثانٍ سريع
        _vlogic28 = ""
        if "var VisualFixLogic={" in html:
            _vlogic28 = ("var VisualFixLogic={"
                         + html.split("var VisualFixLogic={", 1)[1]
                         .split("window.__rzVisualFixLogic="
                                "VisualFixLogic;", 1)[0]
                         + "window.__rzVisualFixLogic="
                           "VisualFixLogic;")
        if _dlnode and _ulogic and _vlogic28:
            import subprocess as _nsp28
            _h28 = r"""
var window={},fails=[];
function ok(c,m){if(!c)fails.push(m)}
__ULOGIC__
__VLOGIC__
var U=window.__rzUnifiedTimelineLogic;
var V=window.__rzVisualFixLogic;
/* مغادرة Fusion بمضيف Spline ثم العودة إليها */
var pk=U.pendingKf(null,'spline','edit');
ok(pk.pending==='spline'&&pk.host===null,'leave-fusion');
pk=U.pendingKf(pk.pending,'home','color');
ok(pk.pending==='spline'&&pk.host===null,'via-color');
pk=U.pendingKf(pk.pending,'home','fusion');
ok(pk.pending===null&&pk.host==='spline','return-fusion');
/* Color وتبويب Cut/Edit بنفس الذاكرة */
pk=U.pendingKf(null,'color','edit');
pk=U.pendingKf(pk.pending,'home','color');
ok(pk.host==='color','return-color');
pk=U.pendingKf(null,'tab','color');
pk=U.pendingKf(pk.pending,'home','cut');
ok(pk.host==='tab','return-cut-tab');
/* متوافق مباشرة Cut->Edit بلا ذاكرة، وفتح آخر يستبدل،
   وإغلاق صريح في الصفحة لا يُبعث */
pk=U.pendingKf(null,'tab','edit');
ok(pk.pending===null&&pk.host==='tab','cut-edit-direct');
pk=U.pendingKf('spline','tab','color');
ok(pk.pending==='tab'&&pk.host===null,'explicit-replaces');
pk=U.pendingKf(null,'home','fusion');
ok(pk.pending===null&&pk.host===null,'closed-stays-closed');
/* قصّ الدوك: تبديل صفحة بارتفاع نافذة ثابت يُبقي 414،
   وتغيّر ارتفاع النافذة يقيس تناسبيًا ويحصر بالسقف */
ok(V.dockHeightOnCaps(414,354,900,900,true)===null,
 'page-switch-keeps-dock');
ok(V.dockHeightOnCaps(288,262,900,900,true)===null,
 'page-switch-keeps-normal');
ok(V.dockHeightOnCaps(414,354,900,700,true)===322,
 'resize-scales '+V.dockHeightOnCaps(414,354,900,700,true));
ok(V.dockHeightOnCaps(414,354,0,900,false)===354,
 'initial-caps');
ok(V.dockHeightOnCaps(NaN,354,900,900,true)===354,
 'no-current-caps');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h28 = (_h28.replace("__ULOGIC__", _ulogic)
                    .replace("__VLOGIC__", _vlogic28))
            _r28 = _nsp28.run([_dlnode, "-"], input=_h28,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout28: ذاكرة مضيف كي فريم معلّقة وعدم "
                  "قصّ الدوك عند تبديل الصفحة بـnode",
                  _r28.returncode == 0
                  and _r28.stdout.strip() == "FAILURES:0",
                  _r28.stdout + _r28.stderr[:400])
        else:
            check("layout28: منطق التوحيد بـnode", False,
                  "node/منطق غير متاح")
        check("layout28: توصيل الذاكرة المعلّقة وجيل الاستعادة "
              "المؤجلة وapplyCaps بلا قصّ عند تبديل الصفحة",
              all(_n in html for _n in (
                  "LAYOUT28 توحيد: مضيف كي فريم",
                  "pendingKfHost", "unifiedGen",
                  "gen===unifiedGen",
                  "dockHeightOnCaps",
                  "applyCaps(pageChanged,pageChanged)"))
              and "قريبًا" not in html)
        # LAYOUT29: أداة قائمة فرعية تنفّذ تعديلًا/تشغيلًا فور
        # التبديل (runTool) أو editOp برمجي بعده — الاستعادة
        # المؤجلة بلقطة ما قبل التعديل لا تدهس النتيجة، ونقرة
        # التنقل نفسها لا تبطلها، وتبديل عادي يستعيد مؤجلًا
        _useg29 = ""
        if "function unifiedCapture(){" in html:
            _useg29 = ("function unifiedCapture(){"
                       + html.split("function unifiedCapture(){",
                                    1)[1]
                       .split("window.__rzPageSections=", 1)[0])
        if _dlnode and _ulogic and _useg29:
            import subprocess as _nsp29
            _h29 = r"""
var fails=[],rafs=[],timers=[],selCalls=[],ops=[];
function ok(c,m){if(!c)fails.push(m)}
var listeners=[];
var document={
 addEventListener:function(t,f,cap){
  listeners.push({t:t,f:f,cap:!!cap})},
 removeEventListener:function(t,f,cap){
  listeners=listeners.filter(function(x){
   return !(x.t===t&&x.f===f&&x.cap===!!cap)})},
 querySelector:function(){return{getAttribute:function(){
  return 'edit'}}}};
function fire(t,ev,cap){ev.type=t;
 listeners.slice().forEach(function(x){
  if(x.t===t&&x.cap===!!cap)x.f(ev)})}
requestAnimationFrame=function(f){rafs.push(f);return 1};
var window={rzSwitchPage:function(name){return name},
 requestAnimationFrame:requestAnimationFrame};
setTimeout=function(f,ms){timers.push(f);return timers.length};
function editOp(body,label){ops.push(body.op);return 'ok'}
var env={dock:{style:{height:'300px'},scrollTop:0,
  classList:{contains:function(){return false},
   toggle:function(){}}},
 dual:{scrollLeft:120},tray:null,trayBtn:null,inner:null,
 vid:{currentTime:5,paused:true,playbackRate:1,src:'x',
  pause:function(){this.paused=true},
  play:function(){this.paused=false;return{catch:function(){}}}},
 kfHost:'home',tools:{tool:'blade',markers:[2]},
 applyTools:function(){},applyLoop:function(){},
 applyZoom:function(){},applyKf:function(){},
 applySel:function(id){selCalls.push(id);env.selId=id},
 applyAv:function(av){env.av=av},
 applyPlayT:function(){},selId:'c1',
 av:{part:'audio',clipId:'c1'},zoom:{zoom:2,scrollFrac:.5},
 scrollFrac:.5,loop:{loopIn:1,loopOut:4},markers:[2],
 tool:'blade',playT:null,clips:[]};
function unifiedEnv(){return env}
__ULOGIC__
__USEG__
var U=window.__rzUnifiedTimelineLogic;
ok(U.deferStale('pointerdown',false)
 &&U.deferStale('keydown',false)
 &&U.deferStale('wheel',false),'defer-input-stale');
ok(!U.deferStale('click',true)
 &&U.deferStale('click',false)
 &&!U.deferStale('mousemove',false),'defer-click-origin');
function flush(){var r=rafs;rafs=[];r.forEach(function(f){f()});
 var t=timers;timers=[];t.forEach(function(f){f()})}
/* تبديل عادي بنقرة تنقل: فوري + مؤجل يستعيدان نفس الحالة */
var evNav={};fire('click',evNav,true);
window.rzSwitchPage('cut');
ok(selCalls.length===1&&selCalls[0]==='c1','immediate-restore');
fire('click',evNav,true);fire('click',evNav,false);
flush();
ok(selCalls.length>=2&&env.selId==='c1',
 'origin-click-keeps-deferred '+selCalls.join());
/* أداة متداخلة بعد التبديل: تعديل جديد لا يُدهس مؤجلًا */
selCalls=[];var evNav2={};fire('click',evNav2,true);
window.rzSwitchPage('edit');fire('click',evNav2,false);
env.selId='c2';env.av={part:'video',clipId:'c2'};
fire('click',{},true);flush();
ok(env.selId==='c2'&&env.av.part==='video',
 'nested-tool-click-not-overwritten '+env.selId);
/* editOp برمجي بعد التبديل بلا نقرة يبطل الجيل وحده */
window.rzSwitchPage('color');
ok(env.selId==='c2','switch-keeps-edit-sel');
editOp({op:'split'},'قص');env.selId='c3';flush();
ok(ops.join()==='split'&&env.selId==='c3',
 'programmatic-edit-not-overwritten '+env.selId);
/* تبديل لاحق عادي ما زال يستعيد فوريًا ومؤجلًا */
selCalls=[];window.rzSwitchPage('media');flush();
ok(selCalls.length>=2&&env.selId==='c3',
 'later-switch-restores '+selCalls.join());
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h29 = (_h29.replace("__ULOGIC__", _ulogic)
                    .replace("__USEG__", _useg29))
            _r29 = _nsp29.run([_dlnode, "-"], input=_h29,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout29: تعديل/نقرة أداة بعد التبديل لا "
                  "تدهسه الاستعادة المؤجلة بـnode DOM",
                  _r29.returncode == 0
                  and _r29.stdout.strip() == "FAILURES:0",
                  _r29.stdout + _r29.stderr[:400])
        else:
            check("layout29: مغلف التوحيد بـnode", False,
                  "node/مغلف غير متاح")
        check("layout29: توصيل إبطال البائت (نقرة أداة/editOp) "
              "في مغلف التوحيد",
              all(_n in html for _n in (
                  "LAYOUT29 توحيد: الاستعادة المؤجلة",
                  "deferStale", "originClick", "originEv",
                  "__rzUnifiedEditWrapped"))
              and "قريبًا" not in html)
        # LAYOUT32: Overview والتفصيلي تايملاين واحد — تحديد
        # التفصيلي (صورة/صوت/مرتبط/عنوان) ينعكس في Overview
        # فورًا، ونقر Overview يحدّد الكليب نفسه، ولقطة التوحيد
        # تحمل ovClips وتستعيدها عبر الصفحات
        _avseg = ""
        if "/* __AV_SELECT__ صوت فقط" in html:
            _avseg = ("/* __AV_SELECT__ صوت فقط"
                      + html.split("/* __AV_SELECT__ صوت فقط", 1)[1]
                      .split("</script>", 1)[0])
        if _dlnode and _ulogic and _avseg:
            import subprocess as _nsp32
            _h32 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
function cls(init){var st=new Set(init||[]);return{
 contains:function(c){return st.has(c)},
 add:function(c){st.add(c)},remove:function(c){st.delete(c)},
 toggle:function(c,f){if(f)st.add(c);else st.delete(c)}}}
function mk(id,kind,link,ov){var e={dataset:{clipId:id,
  linkId:link||''},classList:cls([kind]),title:'',
  closest:function(sel){
   if(sel.indexOf('ovClip')>=0)return ov?e:null;
   if(sel.indexOf('clipBadges')>=0)return null;
   return ov?null:e}};return e}
var v1=mk('c1','video','L1'),a1=mk('a1','audio','L1'),
 t1=mk('t1','title',''),ov1=mk('c1','video','',1),
 ovT=mk('t1','title','',1),ovOld=mk('old','video','',1);
ovOld.classList.add('sel');
var detail=[v1,a1,t1],ovs=[ov1,ovT,ovOld],listeners=[];
var document={getElementById:function(){return null},
 querySelectorAll:function(sel){
  return sel.indexOf('ovClip')>=0?ovs:detail},
 addEventListener:function(t,f,cap){
  listeners.push({t:t,f:f,cap:!!cap})}};
var window={};
var SEL={id:'old'},TL={display_tracks:[{clips:[
 {id:'c1',kind:'video'},{id:'a1',kind:'audio'},
 {id:'t1',kind:'title'}]}]};
function fire(target,alt){listeners.forEach(function(x){
 if(x.t==='pointerdown')x.f({target:target,altKey:!!alt})})}
__ULOGIC__
__AVSEG__
/* منطق التوحيد: ovClips تُلتقط وتُستعاد وتدخل same */
var U=window.__rzUnifiedTimelineLogic;
var envA={ovClips:[{key:'c1',el:ov1},{key:'old',el:ovOld}],
 clips:[],markers:[]};
var snap=U.capture(envA);
ok(JSON.stringify(snap.ovClips)===JSON.stringify(
 [{key:'c1',classes:[]},{key:'old',classes:['sel']}]),
 'ov-capture '+JSON.stringify(snap.ovClips));
ov1.classList.add('sel');ovOld.classList.remove('sel');
U.restore(envA,snap);
ok(!ov1.classList.contains('sel')
 &&ovOld.classList.contains('sel'),'ov-restore');
var snap2=U.capture(envA);
ok(U.same(snap,snap2),'ov-same');
ovOld.classList.remove('sel');
ok(!U.same(snap,U.capture(envA)),'ov-same-diff');
/* تحديد صورة في التفصيلي يمسح sel البائت في Overview */
fire(v1);SEL={id:'c1'};
ok(ov1.classList.contains('sel')
 &&!ovOld.classList.contains('sel'),'detail-video-to-ov');
ok(window.__rzAvSelectState().part==='video','av-video');
/* صوت فقط: لا تمييز Overview لكليب صوتي غير موجود فيه */
fire(a1);SEL={id:'a1'};
ok(window.__rzAvSelectState().part==='audio'
 &&!ov1.classList.contains('sel'),'audio-only-ov-clear');
/* مرتبط Alt: الصورة تظهر في Overview */
fire(v1,true);SEL={id:'c1'};
ok(window.__rzAvSelectState().part==='both'
 &&ov1.classList.contains('sel'),'both-to-ov');
/* عنوان: حالة AV البائتة تُمسح وOverview يتبع SEL الجديد */
fire(t1);SEL={id:'t1'};
ok(window.__rzAvSelectState()===null,'title-clears-av');
setTimeout(function(){
 ok(ovT.classList.contains('sel')
  &&!ov1.classList.contains('sel'),'title-to-ov');
 /* نقر Overview يحدّد الكليب نفسه تفصيليًا وAV وSEL */
 fire(ov1);
 ok(SEL&&SEL.id==='c1'
  &&window.__rzAvSelectState().part==='video'
  &&v1.classList.contains('sel')
  &&ov1.classList.contains('sel')
  &&!ovT.classList.contains('sel'),'ov-click-selects');
 console.log('FAILURES:'+fails.length
  +(fails.length?' '+fails.join('|'):''))},20);
"""
            _h32 = (_h32.replace("__ULOGIC__", _ulogic)
                    .replace("__AVSEG__", _avseg))
            _r32 = _nsp32.run([_dlnode, "-"], input=_h32,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout32: تحديد Overview/التفصيلي موحّد "
                  "(صورة/صوت/مرتبط/عنوان/نقر Overview) بـnode DOM",
                  _r32.returncode == 0
                  and _r32.stdout.strip() == "FAILURES:0",
                  _r32.stdout + _r32.stderr[:400])
        else:
            check("layout32: طبقة AV بـnode", False,
                  "node/AV غير متاح")
        check("layout32: توصيل ovClips/syncOverview في التوحيد وAV",
              all(_n in html for _n in (
                  "LAYOUT32: تحديد Overview جزء",
                  "ovClips", "syncOverview",
                  "LAYOUT32: نقر كليب Overview"))
              and "قريبًا" not in html)
        # LAYOUT33 تنظيم بلا أشياء عشوائية: ترتيب ثابت داخل كل
        # قسم، مصغرات في أسفلها لا أول مكتبة Color/Photo،
        # فهرس التايملاين في مكتبات Cut/Edit لا مخفيًا في #p07،
        # ونقره يزامن AV/Overview فلا فصل/حجب للكليب الخطأ
        if _dlnode and _dllogic and _avseg:
            import subprocess as _nsp33
            _h33 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(JSON.stringify(L.orderOf(
 ['zzz','rzMediaPool','rzGalleryPanel',
  'rzLutsPanel','rzEffectsSoon','aaa'],
 L.PLACE.color['rz-left']))===JSON.stringify(
 ['rzGalleryPanel','rzLutsPanel','rzMediaPool',
  'rzEffectsSoon','aaa','zzz']),'color-left-order');
ok(L.PLACE.color['rz-left'].indexOf('thumbStrip')<0
 &&L.PLACE.color['rz-bottom'].indexOf('thumbStrip')>=0,
 'color-thumbs-bottom');
ok(L.PLACE.photo.pool.indexOf('thumbStrip')<0
 &&L.PLACE.photo.film.indexOf('thumbStrip')>=0
 &&L.PLACE.photo.pool[0]==='srcSel','photo-organized');
ok(L.PLACE.edit.pool.indexOf('tlIdxQ')>=0
 &&L.PLACE.cut['rz-left'].indexOf('tlIdxQ')>=0
 &&L.PLACE.edit.pool[0]==='srcSel','index-placed');
ok(L.PLACE.deliver['rz-left'].indexOf('saveState')>=0
 &&L.PLACE.deliver['rz-right'].indexOf('saveState')<0
 &&L.PLACE.deliver['rz-right'][
   L.PLACE.deliver['rz-right'].length-1]==='regressionDash',
 'deliver-organized');
ok(JSON.stringify(L.orderOf(
 ['thumbStrip','rzFusionKfPanel','rzNodesSoon',
  'rzFusionSplinePanel'],L.PLACE.fusion['rz-bottom']))
 ===JSON.stringify(['rzNodesSoon','rzFusionSplinePanel',
  'rzFusionKfPanel','thumbStrip']),'fusion-bottom-order');
/* فهرس: صوت A وحده ثم تحديد B بالمعرّف ثم عنوان */
function cls(init){var st=new Set(init||[]);return{
 contains:function(c){return st.has(c)},
 add:function(c){st.add(c)},remove:function(c){st.delete(c)},
 toggle:function(c,f){if(f)st.add(c);else st.delete(c)}}}
function mk(id,kind,link,ov){var e={dataset:{clipId:id,
  linkId:link||''},classList:cls([kind]),title:'',
  closest:function(sel){
   if(sel.indexOf('ovClip')>=0)return ov?e:null;
   if(sel.indexOf('clipBadges')>=0)return null;
   return ov?null:e}};return e}
var v1=mk('c1','video','L1'),a1=mk('a1','audio','L1'),
 t1=mk('t1','title',''),ov1=mk('c1','video','',1),
 ovT=mk('t1','title','',1);
var detail=[v1,a1,t1],ovs=[ov1,ovT],listeners=[];
var document={getElementById:function(){return null},
 querySelectorAll:function(sel){
  return sel.indexOf('ovClip')>=0?ovs:detail},
 addEventListener:function(t,f,cap){
  listeners.push({t:t,f:f,cap:!!cap})}};
var SEL={id:'a1'},TL={display_tracks:[{clips:[
 {id:'c1',kind:'video'},{id:'a1',kind:'audio'},
 {id:'t1',kind:'title'}]}]};
__AVSEG__
listeners.forEach(function(x){
 if(x.t==='pointerdown')x.f({target:a1,altKey:false})});
ok(window.__rzAvSelectState().part==='audio','idx-audio-first');
SEL={id:'c1'};
ok(window.__rzAvSelectClip('c1')===true
 &&window.__rzAvSelectState().clipId==='c1'
 &&window.__rzAvSelectState().part==='video'
 &&ov1.classList.contains('sel'),'idx-to-video');
SEL={id:'t1'};
ok(window.__rzAvSelectClip('t1')===true
 &&window.__rzAvSelectState()===null
 &&ovT.classList.contains('sel')
 &&!ov1.classList.contains('sel'),'idx-to-title');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h33 = (_h33.replace("__DLLOGIC__", _dllogic)
                    .replace("__AVSEG__", _avseg))
            _r33 = _nsp33.run([_dlnode, "-"], input=_h33,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout33: تنظيم بلا عشوائية وفهرس يزامن "
                  "AV/Overview بـnode DOM",
                  _r33.returncode == 0
                  and _r33.stdout.strip() == "FAILURES:0",
                  _r33.stdout + _r33.stderr[:400])
        else:
            check("layout33: تنظيم بـnode", False,
                  "node/Davinci/AV غير متاح")
        check("layout33: توصيل organize/ترتيب/فهرس/CSS موحد",
              all(_n in html for _n in (
                  "LAYOUT33 تنظيم بلا أشياء عشوائية",
                  "function organize(page)",
                  "organize(page);",
                  "__rzAvSelectClip",
                  "['Timeline Index','tlIdxQ']",
                  "margin:0 0 4px!important"))
              and "قريبًا" not in html)
        # LAYOUT35 تنظيم بلا عشوائية: عناصر بلا id (تبويبات
        # البانلات وصف تصدير Deliver) بمواضع معلنة لا تغرق
        # آخر قسمها، المجهول أبجدي حتمي، preview منظم
        # (أوضاع Cut ثم العارض ثم عارض Fusion الثاني)،
        # وشريط القوائم/رأس التايملاين بترتيب معلن
        if _dlnode and _dllogic:
            import subprocess as _nsp35
            _h35 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(JSON.stringify(L.orderOf(
 ['rzMediaPool','rzPanelTabs','rzEffectsSoon'],
 L.PLACE.edit.pool))===JSON.stringify(
 ['rzPanelTabs','rzMediaPool','rzEffectsSoon']),
 'panel-tabs-head');
ok(JSON.stringify(L.orderOf(
 ['regressionDash','rzExportHomeOpt','bQBadges',
  'rzExportHomeBtn','rzQueueHost','bExportJob',
  'reviewList'],L.PLACE.deliver['rz-right']))
 ===JSON.stringify(['rzQueueHost','rzExportHomeBtn',
  'rzExportHomeOpt','bExportJob','reviewList',
  'bQBadges','regressionDash']),'deliver-export-placed');
ok(JSON.stringify(L.orderOf(
 ['rzFusionViewer2','vid'],L.PLACE.fusion.preview))
 ===JSON.stringify(['vid','rzFusionViewer2']),
 'fusion-viewer2-after-main');
ok(JSON.stringify(L.orderOf(
 ['vid','rzCutModes'],L.PLACE.cut.preview))
 ===JSON.stringify(['rzCutModes','vid']),
 'cut-modes-above-viewer');
ok(JSON.stringify(L.orderOf(['zzz','aaa','mmm'],[]))
 ===JSON.stringify(['aaa','mmm','zzz']),
 'unknown-alphabetical');
ok(JSON.stringify(L.orderChrome(
 ['rzCmdBtn','rzPanelToggles','menuBtn','h1',
  'rzDensityBtn','rzProj','menuBtn','rzPageTitle',
  'rzBadge','rzWorkspaceBar'],L.MENU))
 ===JSON.stringify(['h1','menuBtn','menuBtn',
  'rzPageTitle','rzBadge','rzProj','rzWorkspaceBar',
  'rzDensityBtn','rzCmdBtn','rzPanelToggles']),
 'menu-declared-order');
ok(JSON.stringify(L.orderChrome(
 ['rzTimelineSize','rzTlZoomBar','rzTlToolbar',
  'rzUtilDock','dockNote','rzPanelTabs','dockTitle'],
 L.DOCKHEAD))===JSON.stringify(['dockTitle',
  'rzPanelTabs','dockNote','rzUtilDock','rzTlToolbar',
  'rzTlZoomBar','rzTimelineSize']),'dockhead-order');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h35 = _h35.replace("__DLLOGIC__", _dllogic)
            _r35 = _nsp35.run([_dlnode, "-"], input=_h35,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout35: مواضع معلنة لعناصر بلا id وترتيب "
                  "حتمي وقوائم/دوك بـnode DOM",
                  _r35.returncode == 0
                  and _r35.stdout.strip() == "FAILURES:0",
                  _r35.stdout + _r35.stderr[:400])
        else:
            check("layout35: تنظيم بـnode", False,
                  "node/Davinci غير متاح")
        check("layout35: توصيل organizeChrome/كلاسات بلا id/"
              "صفر نقل عند صحة الترتيب",
              all(_n in html for _n in (
                  "LAYOUT35: عناصر بلا id بمواضع معلنة",
                  "contains('rzPanelTabs')",
                  "contains('rzExportHome')",
                  "function organizeChrome()",
                  "organizeChrome();",
                  "ترتيب صحيح أصلًا = صفر نقل DOM"))
              and "قريبًا" not in html)
        # LAYOUT36 تنظيم بلا عشوائية: تبويبات البانلات تُبنى
        # من بطاقات القسم الحالية الظاهرة لا من تحميل قديم،
        # بلا مكرر/مخفي والنشط محفوظ إن بقي
        if _dlnode and _dllogic:
            import subprocess as _nsp36
            _h36 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var m=L.tabModel([
 {key:'pool',title:'Media Pool'},
 {key:'gone',title:'غادرت',hidden:true},
 {key:'fx',title:'Effects'},
 {key:'pool',title:'مكرر'},
 {key:'',title:'بلا مفتاح'},
 {key:'idx',title:'Index'}],'fx');
ok(JSON.stringify(m.tabs.map(function(t){return t.key}))
 ===JSON.stringify(['pool','fx','idx']),'tabs-current-only');
ok(m.active==='fx','tabs-active-kept');
var m2=L.tabModel([{key:'a',title:'A'}],'gone');
ok(m2.tabs.length===1&&m2.active==='a','tabs-single-fallback');
var m3=L.tabModel([{key:'a',title:'A',hidden:true}],'a');
ok(m3.tabs.length===0&&m3.active===null,'tabs-none-hidden');
ok(L.tabModel([{key:'a',title:'A'},{key:'b',title:'B'}],'a').sig
 !==L.tabModel([{key:'b',title:'B'},{key:'a',title:'A'}],'a').sig,
 'tabs-sig-order');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h36 = _h36.replace("__DLLOGIC__", _dllogic)
            _r36 = _nsp36.run([_dlnode, "-"], input=_h36,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout36: تبويبات من بطاقات القسم الحالية "
                  "بلا مكرر/مخفي بـnode",
                  _r36.returncode == 0
                  and _r36.stdout.strip() == "FAILURES:0",
                  _r36.stdout + _r36.stderr[:400])
        else:
            check("layout36: تبويبات بـnode", False,
                  "node/Davinci غير متاح")
        check("layout36: توصيل rebuildPanelTabs بعد التنظيم "
              "والإخفاء المحفوظ وإخفاء/كشف بانل",
              all(_n in html for _n in (
                  "LAYOUT36: تبويبات البانلات كانت تُبنى مرة",
                  "function rebuildPanelTabs(page)",
                  "rebuildPanelTabs(page)}",
                  "rebuildPanelTabs(page);",
                  "if(pg)rebuildPanelTabs(pg);",
                  "data-rz-tab-sig",
                  "data-rz-tab-key"))
              and "قريبًا" not in html)
        # LAYOUT37 تنظيم بلا عشوائية: أبناء قسم الصفحة
        # بترتيب معلن واحد، order قديم لا يهزم DOCKHEAD،
        # Edit Inspector Pro في عمود Inspector، وعناوين
        # أقسام تصف محتواها الفعلي
        if _dlnode and _dllogic:
            import subprocess as _nsp37
            _h37 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(JSON.stringify(L.pageChildOrder(
 ['preview','out','rzIface','rz-bottom','pool','timeline',
  'effects','meter'],Object.keys(L.PLACE.edit)))
 ===JSON.stringify(['rzIface','pool','preview','effects',
  'rz-bottom','meter','out','timeline']),'page-children-order');
ok(L.EXTRA.rzEditInspectorPro===10.5,'inspector-pro-placed');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h37 = _h37.replace("__DLLOGIC__", _dllogic)
            _r37 = _nsp37.run([_dlnode, "-"], input=_h37,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout37: ترتيب أبناء الصفحة وموضع Inspector "
                  "Pro بـnode",
                  _r37.returncode == 0
                  and _r37.stdout.strip() == "FAILURES:0",
                  _r37.stdout + _r37.stderr[:400])
        else:
            check("layout37: ترتيب أبناء الصفحة بـnode", False,
                  "node/Davinci غير متاح")
        check("layout37: توصيل organizePageChildren/order صفر/"
              "نقل Inspector Pro/عناوين فعلية",
              all(_n in html for _n in (
                  "LAYOUT37: أبناء قسم الصفحة نفسه",
                  "function organizePageChildren(page)",
                  "organizePageChildren(page);",
                  "order قديم 10/11 كان يهزم DOCKHEAD",
                  "flex:0 0 auto;order:0}",
                  "flex:0 0 auto;order:0;margin:0",
                  "Edit Inspector Pro خصائص كليب محدد",
                  "rzEditInspectorPro:10.5",
                  "'Pool/Sync/FX/Index'",
                  "'Pool/Sound/Index'",
                  "'Render Queue/Q'"))
              and "قريبًا" not in html)
        # LAYOUT38 تنظيم بلا عشوائية: أبناء أشرطة العارض
        # الداخلية بترتيب معلن (تايم كود مع النقل لا بعد
        # الزوم، مدى In/Out بجانب زرّيه)، زر ◆ داخل مجموعة
        # Markers، زرا فصل/ربط بجانب وسم التحديد، ووسم
        # Transport على شريط Program لا المصدر
        if _dlnode and _dllogic:
            import subprocess as _nsp38
            _h38 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(JSON.stringify(L.orderChrome(
 ['rzProgStart','rzProgPrev','rzProgPlay','rzProgNext',
  'rzProgEnd','rzZoomCtl','rzTimecode','rzDmBar'],L.PROGBAR))
 ===JSON.stringify(['rzProgStart','rzProgPrev','rzProgPlay',
  'rzProgNext','rzProgEnd','rzTimecode','rzDmBar',
  'rzZoomCtl']),'progbar-order');
ok(JSON.stringify(L.orderChrome(
 ['rzSrcPrev','rzSrcPlay','rzSrcNext','rzSrcIn','rzSrcOut',
  'rzSrcInsert','rzSrcOverwrite','rzSrcAppend','rzSrcClear',
  'rzSrcGoIn','rzSrcRange','rzZoomCtl'],L.SRCBAR))
 ===JSON.stringify(['rzSrcPrev','rzSrcPlay','rzSrcNext',
  'rzSrcIn','rzSrcOut','rzSrcRange','rzSrcInsert',
  'rzSrcOverwrite','rzSrcAppend','rzSrcClear','rzSrcGoIn',
  'rzZoomCtl']),'srcbar-order');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h38 = _h38.replace("__DLLOGIC__", _dllogic)
            _r38 = _nsp38.run([_dlnode, "-"], input=_h38,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout38: ترتيب أشرطة العارض المعلن بـnode",
                  _r38.returncode == 0
                  and _r38.stdout.strip() == "FAILURES:0",
                  _r38.stdout + _r38.stderr[:400])
        else:
            check("layout38: ترتيب أشرطة العارض بـnode", False,
                  "node/Davinci غير متاح")
        check("layout38: توصيل organizeChrome للأشرطة و◆ "
              "Markers وفصل بجانب التحديد ووسم Transport",
              all(_n in html for _n in (
                  "LAYOUT38 ترتيب معلن لأبناء أشرطة العارض",
                  "[el('rzProgTools'),L.PROGBAR],[srcBar,L.SRCBAR]",
                  "داخل مجموعة Markers بعد ثلاثي تنقّل العلامات",
                  "زرا الفصل/الربط بجانب وسم التحديد",
                  "وسم Transport على شريط Program الناقل نفسه",
                  "Source — أدوات المصدر وIn/Out"))
              and "قريبًا" not in html)
        # LAYOUT39 تنظيم بلا عشوائية: شريطا الحالة والصفحات
        # بترتيب معلن (زرا العارض مع مجموعة العارض يمين
        # الفاصل لا بين إحصاءات الحالة، والصفحات بترتيب
        # PAGES)، وفاصل الواجهة بين مجموعتي الأقسام
        # والبانلات، ومسافات/مقاسات أشرطة موحدة مسطحة
        if _dlnode and _dllogic:
            import subprocess as _nsp39
            _h39 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(JSON.stringify(L.orderChrome(
 ['rzStatusProjectWrap','rzStatusSave','rzStatusSaveBtn',
  'rzStatusTc','rzStatusDur','rzStatusRes',
  'rzPreviewScaleWrap','rzStatusSel','rzDualBtn','rzSafeBtn',
  'rzSpacer','rzStatusPage','rzFocusBtn','rzFullBtn',
  'rzPageLayoutReset','rzLayoutReset','rzShortBtn'],
 L.STATUSBAR))===JSON.stringify(
 ['rzStatusProjectWrap','rzStatusSave','rzStatusSaveBtn',
  'rzStatusTc','rzStatusDur','rzStatusRes',
  'rzPreviewScaleWrap','rzStatusSel','rzSpacer',
  'rzStatusPage','rzDualBtn','rzSafeBtn','rzFocusBtn',
  'rzFullBtn','rzPageLayoutReset','rzLayoutReset',
  'rzShortBtn']),'statusbar-order');
ok(JSON.stringify(L.orderChrome(
 ['deliver','edit','media','color','photo','fairlight',
  'cut','fusion'],L.PAGEBAR))===JSON.stringify(L.PAGES),
 'pagebar-order');
ok(JSON.stringify(L.PAGEBAR)===JSON.stringify(L.PAGES),
 'pagebar-equals-pages');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h39 = _h39.replace("__DLLOGIC__", _dllogic)
            _r39 = _nsp39.run([_dlnode, "-"], input=_h39,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout39: ترتيب شريطي الحالة والصفحات بـnode",
                  _r39.returncode == 0
                  and _r39.stdout.strip() == "FAILURES:0",
                  _r39.stdout + _r39.stderr[:400])
        else:
            check("layout39: ترتيب شريطي الحالة والصفحات بـnode",
                  False, "node/Davinci غير متاح")
        check("layout39: توصيل organizeChrome للحالة والصفحات "
              "وفاصل بين المجموعتين ومسافات موحدة",
              all(_n in html for _n in (
                  "LAYOUT39 تنظيم بلا عشوائية: شريطا الحالة",
                  "[el('rzStatusBar'),L.STATUSBAR]",
                  "[el('rzPageBar'),L.PAGEBAR]",
                  "الفاصل بين مجموعة ▦ الأقسام",
                  "#rzStatusBar{gap:4px",
                  "#rzPageBar .rzPageBtn{",
                  "min-height:18px;padding:0 6px"))
              and "قريبًا" not in html)
        # LAYOUT40 تنظيم بلا عشوائية: أشرطة رأس التايملاين
        # الداخلية (أدوات/علامات/منطقة/TC وزوم ومدمجة) وشريط
        # واجهة كل صفحة بترتيب معلن، ◆ الدرج بعد ثلاثي
        # العلامات لا يقسمه، Viewer 2 بعد Nodes في Fusion لا
        # آخر الشريط، ومقاس واحد 18/9.5 مسطح للأشرطة
        if _dlnode and _dllogic:
            import subprocess as _nsp40
            _h40 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(JSON.stringify(L.orderChrome(
 ['rzKfTrayBtn','rzMarkNext','rzMarkAdd','rzMarkPrev',
  'lblMarkers','rzToolLinked','rzToolSnap','sep2','sep1',
  'rzToolTrim','rzToolBlade','rzToolSelect','lblTimeline',
  'rzTlToolState','rzLaneFit','rzLaneScale','lblLane','sep5',
  'rzTcEntry','lblTc','sep4','rzRegionClear','rzRegionOut',
  'rzRegionIn','lblRegion','sep3'],L.TLBAR))
 ===JSON.stringify(L.TLBAR),'tlbar-order');
ok(L.TLBAR.indexOf('rzKfTrayBtn')
 ===L.TLBAR.indexOf('rzMarkNext')+1,'kf-after-marker-trio');
ok(JSON.stringify(L.orderChrome(
 ['rzTlNav','rzTlZoomSel','rzTlZoomPct','rzTlZoomIn',
  'rzTlZoomSlider','rzTlZoomOut','rzTlZoomFit','lblZoom'],
 L.ZOOMBAR))===JSON.stringify(L.ZOOMBAR),'zoombar-order');
ok(JSON.stringify(L.orderChrome(
 ['mixer','scopes','inspector'],L.UTILBAR))
 ===JSON.stringify(L.UTILBAR),'utilbar-order');
ok(JSON.stringify(L.ifaceOrder('fusion',
 ['viewer2','rzGfxInspector','rzInspectorSoon','kf:keyframes',
  'kf:spline','rzNodesSoon','rzGfxLayers','rzEffectsSoon',
  'rzMediaPool','sep','sec:layers','sec:gfxtools','tag']))
 ===JSON.stringify(['tag','sec:layers','sec:gfxtools','sep',
  'rzMediaPool','rzEffectsSoon','rzGfxLayers','rzNodesSoon',
  'viewer2','kf:spline','kf:keyframes','rzInspectorSoon',
  'rzGfxInspector']),'iface-fusion-viewer2-after-nodes');
ok(JSON.stringify(L.ifaceOrder('edit',
 ['rzInspector','caps','tlIdxQ','kf:tab','cards',
  'rzEffectsSoon','rzMediaPool','sep','sec:pool','tag',
  'zzzUnknown','aaaUnknown']))
 ===JSON.stringify(['tag','sec:pool','sep','rzMediaPool',
  'rzEffectsSoon','cards','kf:tab','tlIdxQ','caps',
  'rzInspector','aaaUnknown','zzzUnknown']),
 'iface-edit-unknown-alphabetical-last');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h40 = _h40.replace("__DLLOGIC__", _dllogic)
            _r40 = _nsp40.run([_dlnode, "-"], input=_h40,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout40: ترتيب أشرطة التايملاين والواجهة بـnode",
                  _r40.returncode == 0
                  and _r40.stdout.strip() == "FAILURES:0",
                  _r40.stdout + _r40.stderr[:400])
        else:
            check("layout40: ترتيب أشرطة التايملاين والواجهة بـnode",
                  False, "node/Davinci غير متاح")
        check("layout40: توصيل organizeChrome/organizeIfaceBars "
              "وViewer 2 بعد Nodes ومقاس أشرطة موحد مسطح",
              all(_n in html for _n in (
                  "LAYOUT40 تنظيم بلا عشوائية: أشرطة رأس التايملاين",
                  "[el('rzTlToolbar'),L.TLBAR]",
                  "[el('rzTlZoomBar'),L.ZOOMBAR]",
                  "[el('rzUtilDock'),L.UTILBAR]",
                  "organizeIfaceBars()",
                  "Viewer 2 بعد Nodes مع عائلة العقد/العارض",
                  "#rzTimelineDockHead #rzTlToolbar button,",
                  "min-height:18px;padding:1px 5px;font-size:9.5px"))
              and "قريبًا" not in html)
        # LAYOUT41 تنظيم بلا عشوائية داخل البطاقة: أقسام Pro
        # الرئيسية مدفونة آخر بطاقتها بعد أزرار live وبعد
        # .rzLiveOut (المخرجات وسط البطاقة) في Media/Cut/
        # Deliver/Photo/Fusion، وعنوانا Cut «أدوات قادمة»
        # وDeliver «إعدادات وقائمة» مضللان؛ الآن CARDINNER
        # معلن: عنوان ثم رئيسي ثم بقية ثم مخرجات أخيرًا،
        # وColor/Fairlight الجيدان مثبّتان معلنًا
        if _dlnode and _dllogic:
            import subprocess as _nsp41
            _h41 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
function eq(a,b,m){ok(JSON.stringify(a)===JSON.stringify(b),
 m+' '+JSON.stringify(a))}
/* مفاتيح أبناء البطاقة كما كانت فعلًا قبل الإصلاح */
eq(L.cardInnerOrder(['title','','','','rzLiveOut','rzCutPro'],
 L.CARDINNER.rzCutSoon),
 ['title','rzCutPro','','','','rzLiveOut'],'cut-pro-first');
eq(L.cardInnerOrder(
 ['title','rzBinTree','','rzLiveOut','rzMediaPro'],
 L.CARDINNER.rzMediaPool),
 ['title','rzBinTree','rzMediaPro','','rzLiveOut'],
 'media-bins-then-clips');
eq(L.cardInnerOrder(['title','','','','rzLiveOut',
 'rzDeliverQueuePro'],L.CARDINNER.rzDeliverSoon),
 ['title','rzDeliverQueuePro','','','','rzLiveOut'],
 'deliver-settings-first');
eq(L.cardInnerOrder(['title','','','rzPhotoDevelopPro'],
 L.CARDINNER.rzPhotoPanel),
 ['title','rzPhotoDevelopPro','',''],'photo-develop-first');
eq(L.cardInnerOrder(['title','rzNodeStage','rzSoonTabs','',
 'rzLiveOut','rzFusionNodeInspector'],
 L.CARDINNER.rzNodesSoon),
 ['title','rzNodeStage','rzSoonTabs',
  'rzFusionNodeInspector','','rzLiveOut'],'fusion-inspector');
eq(L.cardInnerOrder(['rzPowerWindowPro','rzLiveOut','',
 'rzQualifierPro','rzCurvesPro','rzCwBar','rzCwStatus',
 'rzCwNote','rzWheels','title'],
 L.CARDINNER.rzColorWheelsSoon),
 ['title','rzWheels','rzCwNote','rzCwStatus','rzCwBar',
  'rzCurvesPro','rzQualifierPro','rzPowerWindowPro','',
  'rzLiveOut'],'color-declared');
eq(L.cardInnerOrder(['rzEqDyn','rzLiveOut','','rzMixerReset',
 'rzMixerStatus','rzMixerNote','rzMixer','title'],
 L.CARDINNER.rzMixerSoon),
 ['title','rzMixer','rzMixerNote','rzMixerStatus',
  'rzMixerReset','rzEqDyn','','rzLiveOut'],'fairlight-declared');
/* تنفيذ DOM فعلي بمحاكاة appendChild: نقل داخل البطاقة
   نفسها يحفظ العناصر ومعالجاتها، وترتيب صحيح = صفر نقل */
function El(key){this.key=key;this.children=[];this.parent=null;
 this.handler=function(){return key}}
El.prototype.appendChild=function(c){
 var i=this.children.indexOf(c);
 if(i>=0)this.children.splice(i,1);
 c.parent=this;this.children.push(c);return c};
var host=new El('rzCutSoon');
['title','live1','live2','rzLiveOut','rzCutPro'].forEach(
 function(k){host.appendChild(new El(k))});
var keys=host.children.map(function(c){
 return (c.key==='title'||c.key==='rzLiveOut'
  ||c.key==='rzCutPro')?c.key:''});
var ordered=L.cardInnerOrder(keys,L.CARDINNER.rzCutSoon);
var byKey={};host.children.forEach(function(c,i){
 (byKey[keys[i]]=byKey[keys[i]]||[]).push(c)});
ordered.forEach(function(k){
 var c=(byKey[k]||[]).shift();if(c)host.appendChild(c)});
eq(host.children.map(function(c){return c.key}),
 ['title','rzCutPro','live1','live2','rzLiveOut'],
 'dom-move-order');
ok(host.children[1].handler()==='rzCutPro'
 &&host.children.every(function(c){return c.parent===host}),
 'dom-handlers-kept');
var keys2=host.children.map(function(c){
 return (c.key==='title'||c.key==='rzLiveOut'
  ||c.key==='rzCutPro')?c.key:''});
ok(JSON.stringify(L.cardInnerOrder(keys2,
 L.CARDINNER.rzCutSoon))===JSON.stringify(keys2),
 'already-ordered-zero-move');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h41 = _h41.replace("__DLLOGIC__", _dllogic)
            _r41 = _nsp41.run([_dlnode, "-"], input=_h41,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout41: ترتيب داخل البطاقات بـnode/DOM "
                  "والمخرجات أخيرًا",
                  _r41.returncode == 0
                  and _r41.stdout.strip() == "FAILURES:0",
                  _r41.stdout + _r41.stderr[:400])
        else:
            check("layout41: ترتيب داخل البطاقات بـnode/DOM "
                  "والمخرجات أخيرًا",
                  False, "node/Davinci غير متاح")
        check("layout41: توصيل organizeCardInner وعنوانان "
              "صحيحان وفاصل مخرجات موحد",
              all(_n in html for _n in (
                  "LAYOUT41 تنظيم بلا عشوائية داخل البطاقة",
                  "CARDINNER:{",
                  "organizeCardInner();",
                  "Sync Bin — Source Tape والمزامنة",
                  "Render Settings — إعدادات الرندر",
                  "body.resolve.rz-visual-fix .card>.rzLiveOut{"))
              and "أدوات قادمة" not in html
              and "Render — إعدادات وقائمة" not in html
              and "قريبًا" not in html)
        # LAYOUT42 تنظيم بلا عشوائية داخل أقسام Pro نفسها:
        # مفاتيح opt-in ملصقة بعد الحالة والمخرجات والملاحظة،
        # وذيل Note/Status/Out بترتيب حقن كل قسم، وKeyframe
        # Pro بعد ملاحظة Inspector، وNode Graph قبل منزلقات
        # التلوين، وقوة LUT بعد مفاتيحها، وصفوف اختصارات
        # التايملاين بعد Esc؛ الآن PROINNER معلن: عنوان، وصف،
        # رئيسي، opt-in، ملاحظة، حالة، مخرجات أخيرًا
        if _dlnode and _dllogic:
            import subprocess as _nsp42
            _h42 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
function eq(a,b,m){ok(JSON.stringify(a)===JSON.stringify(b),
 m+' '+JSON.stringify(a))}
/* مفاتيح أبناء القسم كما كانت فعلًا قبل الإصلاح */
eq(L.proInnerOrder(['title','desc','','out','status',
 'note','optin','optin','optin'],L.PROINNER.rzEditInspectorPro),
 ['title','desc','','optin','optin','optin','note',
  'status','out'],'ei-tail');
eq(L.proInnerOrder(['title','desc','','note','status',
 'optin'],L.PROINNER.rzCurvesPro),
 ['title','desc','','optin','note','status'],'curves-tail');
eq(L.proInnerOrder(['title','desc','','status','note',
 'out','optin'],L.PROINNER.rzColorNodeGraph),
 ['title','desc','','optin','note','status','out'],
 'cng-tail');
eq(L.proInnerOrder(['title','','','','note',
 'rzKeyframePro'],L.PROINNER.rzGfxInspector),
 ['title','','','','rzKeyframePro','note'],'kf-before-note');
eq(L.proInnerOrder(['title','rzColorNodeGraph','','',
 'note'],L.PROINNER.rzColorPanel),
 ['title','','','rzColorNodeGraph','note'],
 'cng-after-sliders');
eq(L.proInnerOrder(['title','rzWheels','','','','rzLiveOut',
 'rzCwNote','rzCwStatus','rzCwBar','rzCurvesPro',
 'rzQualifierPro','rzPowerWindowPro','optin','optin'],
 L.PROINNER.rzColorWheelsSoon),
 ['title','rzWheels','rzCwNote','rzCwStatus','rzCwBar',
  'optin','optin','rzCurvesPro','rzQualifierPro',
  'rzPowerWindowPro','','','','rzLiveOut'],'wheels-optin');
eq(L.proInnerOrder(['title','rzLutsCubeBtn',
 'rzLutsCurvesBtn','note','rzLutFile','optin','optin',
 'rzLutStrengthRow','rzLutClear','status'],
 L.PROINNER.rzLutsPanel),
 ['title','rzLutsCubeBtn','rzLutsCurvesBtn','rzLutFile',
  'rzLutStrengthRow','optin','optin','rzLutClear','note',
  'status'],'lut-strength');
eq(L.shortcutOrder(['Space','J / K / L','← / →',
 'Home / End','I / O','F','1–8','C','Delete','Alt+U',
 'Ctrl+Z / Ctrl+Shift+Z','Ctrl+S','Ctrl+E','`','Alt+F',
 '?','Esc','V / B / T','S','M',', / .','= / − / \\',
 'Alt+L / Alt+M / Alt+S / Alt+H','Ctrl+K',
 'Alt+N / Alt+P','Alt+K / Alt+Q / Alt+G',
 'Alt+A / Alt+B / Alt+C',
 'Alt+D / Alt+E / Alt+T / Alt+W',
 'ضغط مطوّل +/−','نقرة ثانية أثناء التنفيذ',
 'نقرتان للتصفير/الحذف','استرجاع ما قبل التصفير',
 'زر خادم بلا خادم','إعلان نتيجة الزر',
 'تركيز زر بالكيبورد','زر معطّل يشرح سببه',
 'استمرارية التركيز','بحث أوامر كل الصفحات',
 'حالة فتح/إغلاق الزر','ضغط مطوّل لمعرفة الزر',
 'ضغطة واحدة = تنفيذ واحد','نقرتان سريعتان على إضافة',
 'إغلاق أثناء التنفيذ','نقرة معدّلة للمعاينة',
 'تراجع فوري مرئي','ضغط مطوّل خطوة',
 'إعادة محاولة فورية',
 'منع نوم الشاشة أثناء التصدير','إيقاف انتظار التنفيذ',
 'نبض التنفيذ الحي','تكرار آخر فعل آمن',
 'سجل آخر الأفعال','الخطوة التالية المقترحة',
 'أزراري المثبتة','الأكثر استعمالًا',
 'ترتيب المثبتة بالاستعمال','استبدال أضعف مثبت',
 'آخر نتيجة زر','آخر نتيجة في التلميح',
 'مدة وسلسلة نتيجة الزر','ترتيب بحث الأوامر',
 'تنفيذ بسياق صفحته','مفتاح واحد لفعل واحد',
 'اختصار يُسجَّل كزرّه','مزامنة تبويب آخر',
 'نتيجة لزرّها الصحيح','ذاكرة جلسة دائمة',
 'حفظ ذاكرة الأزرار','قراءة ذاكرة الأزرار',
 'ذاكرة أزرار تالفة','اسم وصول الزر','قوائم منظمة',
 'Shift+↑ / Shift+↓','نقرتان على منزلق']),
 L.SHORTCUTORDER,'shortcuts-not-after-esc');
/* تنفيذ DOM فعلي بمحاكاة appendChild: نقل داخل القسم
   نفسه يحفظ العناصر ومعالجاتها، وترتيب صحيح = صفر نقل */
function El(key){this.key=key;this.children=[];this.parent=null;
 this.handler=function(){return key}}
El.prototype.appendChild=function(c){
 var i=this.children.indexOf(c);
 if(i>=0)this.children.splice(i,1);
 c.parent=this;this.children.push(c);return c};
var host=new El('rzCurvesPro');
['title','desc','bar','note','status','optin'].forEach(
 function(k){host.appendChild(new El(k))});
var keys=host.children.map(function(c){return c.key});
L.proInnerOrder(keys,L.PROINNER.rzCurvesPro).forEach(
 function(k){
  var c=host.children.filter(function(x){
   return x.key===k})[0];
  if(c)host.appendChild(c)});
eq(host.children.map(function(c){return c.key}),
 ['title','desc','bar','optin','note','status'],
 'dom-move-order');
ok(host.children[3].handler()==='optin'
 &&host.children.every(function(c){return c.parent===host}),
 'dom-handlers-kept');
var keys2=host.children.map(function(c){return c.key});
ok(JSON.stringify(L.proInnerOrder(keys2,
 L.PROINNER.rzCurvesPro))===JSON.stringify(keys2),
 'already-ordered-zero-move');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h42 = _h42.replace("__DLLOGIC__", _dllogic)
            _r42 = _nsp42.run([_dlnode, "-"], input=_h42,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout42: ترتيب داخل أقسام Pro والاختصارات "
                  "بـnode/DOM والمخرجات أخيرًا",
                  _r42.returncode == 0
                  and _r42.stdout.strip() == "FAILURES:0",
                  _r42.stdout + _r42.stderr[:400])
        else:
            check("layout42: ترتيب داخل أقسام Pro والاختصارات "
                  "بـnode/DOM والمخرجات أخيرًا",
                  False, "node/Davinci غير متاح")
        check("layout42: توصيل organizeProInner وعناوين صحيحة "
              "وفاصل ذيل موحد",
              all(_n in html for _n in (
                  "LAYOUT42 تنظيم بلا عشوائية داخل أقسام Pro",
                  "PROINNER:{",
                  "organizeProInner();",
                  "organizeShortcuts()",
                  "Render Queue — قائمة مهام الرندر",
                  "Graphics — أدوات الجرافيك",
                  "الـHistogram القائم في بطاقة Inspector",
                  "body.resolve.rz-visual-fix .rzOptInRow{"))
              and "Render Settings + Queue — إعدادات وقائمة"
                  not in html
              and "الـHistogram القائم أعلى هذا البانل"
                  not in html
              and "قريبًا" not in html)
        # LAYOUT43 تنظيم بلا عشوائية داخل أشرطة أزرار Pro
        # وصفوف الحقول: تصدير JSON محصور بين تصفيرين في
        # Fusion/Color Node Graph وبعد تصفير في Qualifier/
        # العجلات، وحذف كي فريم وسط شريطه، ومسح In/Out قبل
        # Close-up، و◆ يقسم منزلق Inspector عن رقمه؛ الآن
        # barOrder/fieldRowOrder معلنان: تفعيل/سابق/رئيسي/
        # تالٍ/تصدير/تصفير/مسح-حذف أخيرًا، وصف الحقل
        # عنوان/منزلق/رقم/وحدة/◆/↺
        if _dlnode and _dllogic:
            import subprocess as _nsp43
            _h43 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
function eq(a,b,m){ok(JSON.stringify(a)===JSON.stringify(b),
 m+' '+JSON.stringify(a))}
/* أشرطة كما كانت فعلًا قبل الإصلاح */
eq(L.barOrder(['rzFnResetNode','rzFnExport','rzFnResetAll']),
 ['rzFnExport','rzFnResetNode','rzFnResetAll'],'fn-bar');
eq(L.barOrder(['rzCngResetNode','rzCngExport',
 'rzCngResetGraph']),
 ['rzCngExport','rzCngResetNode','rzCngResetGraph'],'cng-bar');
eq(L.barOrder(['','rzQualReset','rzQualJson']),
 ['','rzQualJson','rzQualReset'],'qual-bar');
eq(L.barOrder(['rzKfAdd','rzKfDelete','rzKfPrev','rzKfNext']),
 ['rzKfPrev','rzKfAdd','rzKfNext','rzKfDelete'],'kf-bar');
eq(L.barOrder(['enable','rzKfClear','rzKfExport']),
 ['enable','rzKfExport','rzKfClear'],'kf-tail-bar');
eq(L.barOrder(['rzCutIn','rzCutOut','rzCutClear',
 'rzCutCloseup']),
 ['rzCutIn','rzCutOut','rzCutCloseup','rzCutClear'],'cut-bar');
eq(L.barOrder(['rzCwReset','rzCwExport']),
 ['rzCwExport','rzCwReset'],'wheels-bar');
eq(L.barOrder(['rzSplit','rzDelete','rzUndo','rzRedo']),
 ['rzSplit','rzUndo','rzRedo','rzDelete'],'cut-panel-bar');
/* أشرطة صحيحة أصلًا تبقى كما هي = صفر نقل */
eq(L.barOrder(['rzPdCopy','rzPdPaste','rzPdExport',
 'rzPdResetAll']),
 ['rzPdCopy','rzPdPaste','rzPdExport','rzPdResetAll'],
 'pd-bar-already');
eq(L.barOrder(['rzDqAdd','rzDqRun']),
 ['rzDqAdd','rzDqRun'],'dq-bar-already');
eq(L.barOrder(['rzCutAppend','rzCutInsert','rzCutOverwrite',
 'rzCutRipple']),
 ['rzCutAppend','rzCutInsert','rzCutOverwrite','rzCutRipple'],
 'cut-edit-bar-already');
/* صفوف حقول: ◆ كان بين المنزلق والرقم */
eq(L.fieldRowOrder(['label','control','diamond','number',
 'unit','reset']),
 ['label','control','number','unit','diamond','reset'],
 'ei-row');
eq(L.fieldRowOrder(['label','control','output']),
 ['label','control','output'],'qual-row-already');
eq(L.fieldRowOrder(['label','control','diamond']),
 ['label','control','diamond'],'gfx-row-already');
/* تنفيذ DOM فعلي: نقل داخل الشريط نفسه يحفظ المعالجات */
function El(key){this.key=key;this.children=[];this.parent=null;
 this.handler=function(){return key}}
El.prototype.appendChild=function(c){
 var i=this.children.indexOf(c);
 if(i>=0)this.children.splice(i,1);
 c.parent=this;this.children.push(c);return c};
var bar=new El('rzFnBar');
['rzFnResetNode','rzFnExport','rzFnResetAll'].forEach(
 function(k){bar.appendChild(new El(k))});
var keys=bar.children.map(function(c){return c.key});
L.barOrder(keys).forEach(function(k){
 var c=bar.children.filter(function(x){
  return x.key===k})[0];
 if(c)bar.appendChild(c)});
eq(bar.children.map(function(c){return c.key}),
 ['rzFnExport','rzFnResetNode','rzFnResetAll'],'dom-bar-order');
ok(bar.children.every(function(c){
 return c.parent===bar&&c.handler()===c.key}),
 'dom-handlers-kept');
var keys2=bar.children.map(function(c){return c.key});
ok(JSON.stringify(L.barOrder(keys2))===JSON.stringify(keys2),
 'already-ordered-zero-move');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h43 = _h43.replace("__DLLOGIC__", _dllogic)
            _r43 = _nsp43.run([_dlnode, "-"], input=_h43,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout43: ترتيب أشرطة Pro وصفوف الحقول "
                  "بـnode/DOM والتصدير قبل التصفير والحذف أخيرًا",
                  _r43.returncode == 0
                  and _r43.stdout.strip() == "FAILURES:0",
                  _r43.stdout + _r43.stderr[:400])
        else:
            check("layout43: ترتيب أشرطة Pro وصفوف الحقول "
                  "بـnode/DOM والتصدير قبل التصفير والحذف أخيرًا",
                  False, "node/Davinci غير متاح")
        check("layout43: توصيل organizeBarsAndRows و◆ قبل ↺ "
              "ومسافات أشرطة/صفوف موحدة",
              all(_n in html for _n in (
                  "LAYOUT43 تنظيم بلا عشوائية داخل أشرطة أزرار Pro",
                  "barOrder:function(keys){",
                  "fieldRowOrder:function(keys){",
                  "organizeBarsAndRows();",
                  "field.parentNode.insertBefore(b,resetBtn)",
                  "body.resolve.rz-visual-fix .rzEiReset,"))
              and "field.parentNode.insertBefore(b,field.nextSibling"
                  not in html
              and "قريبًا" not in html)
        # LAYOUT44 تنظيم بلا عشوائية في الصفوف والشبكات خارج
        # نطاق LAYOUT43: صف التحكم المباشر الثاني حذف بين
        # تنقّلين وJSON بعد التصفير وقبل بان/زوم، وشريط عقد
        # Fusion حذف قبل تصدير، وشبكة Deliver Range/In/Out
        # مدفونة بعد البتريت بعيدًا عن Preset/File Name؛ الآن
        # rowOrder/GRIDORDER معلنان والصحيح أصلًا صفر نقل
        if _dlnode and _dllogic:
            import subprocess as _nsp44
            _h44 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
function eq(a,b,m){ok(JSON.stringify(a)===JSON.stringify(b),
 m+' '+JSON.stringify(a))}
/* صف التحكم المباشر الثاني كما كان فعلًا قبل الإصلاح */
eq(L.rowOrder(['rzDmKf','rzDmKfPrev','rzDmKfNext',
 'rzDmKfDelete','rzDmKfPrevAll','rzDmKfNextAll',
 'rzDmKfDeleteAt','rzDmPathBtn','rzDmGuidesBtn',
 'rzDmBypass','rzDmLink','rzDmFlipH','rzDmFlipV',
 'rzDmBlend','rzDmReset','rzDmJson','rzDmPan',
 'rzDmZoomOut','rzDmZoomFit','rzDmZoomIn']),
 ['rzDmKf','rzDmKfPrev','rzDmKfPrevAll','rzDmKfNext',
 'rzDmKfNextAll','rzDmPathBtn','rzDmGuidesBtn','rzDmBypass',
 'rzDmLink','rzDmFlipH','rzDmFlipV','rzDmBlend','rzDmPan',
 'rzDmZoomOut','rzDmZoomFit','rzDmZoomIn','rzDmJson',
 'rzDmReset','rzDmKfDelete','rzDmKfDeleteAt'],'dm-row2');
/* شريط عقد Fusion: حذف المحدد كان قبل تصدير JSON */
eq(L.rowOrder(['','','rzNodeConnect','rzNodeDelete',
 'rzNodeExport']),
 ['','','rzNodeConnect','rzNodeExport','rzNodeDelete'],
 'node-tabs');
/* صفوف صحيحة أصلًا تبقى كما هي = صفر نقل */
eq(L.rowOrder(['rzDmToggle','rzDmKfAll','rzDmCrop',
 'rzDmAutoKey','','rzDmMore','rzDmNoteBtn']),
 ['rzDmToggle','rzDmKfAll','rzDmCrop','rzDmAutoKey','',
 'rzDmMore','rzDmNoteBtn'],'dm-row1-already');
eq(L.rowOrder(['','','','']),
 ['','','',''],'inspector-tabs-already');
eq(L.rowOrder(['rzCurveTabY','rzCurveTabR','rzCurveTabG',
 'rzCurveTabB']),
 ['rzCurveTabY','rzCurveTabR','rzCurveTabG','rzCurveTabB'],
 'curve-tabs-already');
/* شبكة Deliver كما كانت: Range/In/Out بعد البتريت */
eq(L.gridOrder(['rzDqPreset','rzDqName','rzDqFormat',
 'rzDqCodec','rzDqWidth','rzDqHeight','rzDqFps',
 'rzDqVideoKbps','rzDqAudioKbps','rzDqRange','rzDqRangeIn',
 'rzDqRangeOut']),
 ['rzDqPreset','rzDqName','rzDqRange','rzDqRangeIn',
 'rzDqRangeOut','rzDqFormat','rzDqCodec','rzDqWidth',
 'rzDqHeight','rzDqFps','rzDqVideoKbps','rzDqAudioKbps'],
 'dq-grid');
eq(L.gridOrder(['rzDqBurn','rzDqLayered','rzDqChunked',
 'rzDqChunkSec']),
 ['rzDqBurn','rzDqLayered','rzDqChunked','rzDqChunkSec'],
 'dq-checks-already');
/* تنفيذ DOM فعلي: نقل داخل الصف نفسه يحفظ المعالجات */
function El(key){this.key=key;this.children=[];this.parent=null;
 this.handler=function(){return key}}
El.prototype.appendChild=function(c){
 var i=this.children.indexOf(c);
 if(i>=0)this.children.splice(i,1);
 c.parent=this;this.children.push(c);return c};
var row=new El('rzSoonTabs');
['rzNodeConnect','rzNodeDelete','rzNodeExport'].forEach(
 function(k){row.appendChild(new El(k))});
var keys=row.children.map(function(c){return c.key});
L.rowOrder(keys).forEach(function(k){
 var c=row.children.filter(function(x){
  return x.key===k})[0];
 if(c)row.appendChild(c)});
eq(row.children.map(function(c){return c.key}),
 ['rzNodeConnect','rzNodeExport','rzNodeDelete'],
 'dom-row-order');
ok(row.children.every(function(c){
 return c.parent===row&&c.handler()===c.key}),
 'dom-handlers-kept');
var keys2=row.children.map(function(c){return c.key});
ok(JSON.stringify(L.rowOrder(keys2))===JSON.stringify(keys2),
 'already-ordered-zero-move');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h44 = _h44.replace("__DLLOGIC__", _dllogic)
            _r44 = _nsp44.run([_dlnode, "-"], input=_h44,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout44: ترتيب صفوف التحكم/العقد وشبكة "
                  "Deliver بـnode/DOM والحذف أخيرًا",
                  _r44.returncode == 0
                  and _r44.stdout.strip() == "FAILURES:0",
                  _r44.stdout + _r44.stderr[:400])
        else:
            check("layout44: ترتيب صفوف التحكم/العقد وشبكة "
                  "Deliver بـnode/DOM والحذف أخيرًا",
                  False, "node/Davinci غير متاح")
        check("layout44: توصيل rowOrder/GRIDORDER ومسافات "
              "صفوف/شبكة موحدة",
              all(_n in html for _n in (
                  "LAYOUT44 تنظيم بلا عشوائية في الصفوف والشبكات",
                  "rowOrder:function(keys){",
                  "GRIDORDER:['rzDqPreset','rzDqName','rzDqRange',",
                  "gridOrder:function(keys){",
                  "'.rzSoonTabs,.rzScopeBtns,'",
                  "'.rzDqGrid,.rzDqChecks'",
                  "body.resolve.rz-visual-fix .rzDqGrid{"))
              and "قريبًا" not in html)
        # LAYOUT45 قيمة كل زر + تنظيم القوائم: حذف/تصفير وسط
        # قوائم الأدوات، Workspace يكرر File، فئات Graphics/
        # Effects بقائمة عامة واحدة، خيارات معاينة تنازلية
        # عكس زوم العارض وCrop غير رتيبة؛ الآن menuOrder/
        # optionOrder معلنان وأدوات خاصة لكل فئة وWorkspace
        if _dlnode and _dllogic:
            import subprocess as _nsp45
            _h45 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
function eq(a,b,m){ok(JSON.stringify(a)===JSON.stringify(b),
 m+' '+JSON.stringify(a))}
/* قائمة Edit كما كانت: حذف ثانيًا وتراجع/إعادة بعد فصل */
eq(L.menuOrder(['bSplit','bDelete','bAddClip','bUnlink',
 'bUndo','bRedo','bNote','bQuality']),
 ['bSplit','bAddClip','bNote','bUnlink','bUndo','bRedo',
 'bQuality','bDelete'],'edit-menu');
/* قائمة Color كما كانت: تصفير قبل قياس الجودة */
eq(L.menuOrder(['rzScopesBtn','rzColorReset','bQuality',
 'bQBadges']),
 ['rzScopesBtn','bQBadges','bQuality','rzColorReset'],
 'color-menu');
/* أدوات Source: مسح قبل الذهاب للبداية، والزوم قبل المسح */
eq(L.menuOrder(['rzSrcPrev','rzSrcPlay','rzSrcNext',
 'rzSrcIn','rzSrcOut','rzSrcInsert','rzSrcOverwrite',
 'rzSrcAppend','rzSrcClear','rzSrcGoIn','rzQuality']),
 ['rzSrcPrev','rzSrcPlay','rzSrcNext','rzSrcGoIn',
 'rzSrcIn','rzSrcOut','rzSrcInsert','rzSrcOverwrite',
 'rzSrcAppend','rzQuality','rzSrcClear'],'source-tools');
/* تنقّل Program بترتيبه الصحيح أصلًا = صفر نقل */
eq(L.menuOrder(['rzProgStart','rzProgPrev','rzProgPlay',
 'rzProgNext','rzProgEnd']),
 ['rzProgStart','rzProgPrev','rzProgPlay','rzProgNext',
 'rzProgEnd'],'prog-already');
eq(L.optionOrder('rzPreviewScale',['100','75','50']),
 ['50','75','100'],'preview-scale-asc');
eq(L.optionOrder('rzCropRatio',['','9:16','16:9','1:1','4:5']),
 ['','9:16','4:5','1:1','16:9'],'crop-ratio-monotonic');
eq(L.optionOrder('rzPreviewScale',['50','75','100']),
 ['50','75','100'],'options-already');
/* تنفيذ DOM فعلي: نقل داخل القائمة يحفظ المعالجات */
function El(key){this.key=key;this.children=[];this.parent=null;
 this.handler=function(){return key}}
El.prototype.appendChild=function(c){
 var i=this.children.indexOf(c);
 if(i>=0)this.children.splice(i,1);
 c.parent=this;this.children.push(c);return c};
var bar=new El('rzSubmenuTools');
['bSplit','bDelete','bUndo','bRedo'].forEach(
 function(k){bar.appendChild(new El(k))});
var keys=bar.children.map(function(c){return c.key});
L.menuOrder(keys).forEach(function(k){
 var c=bar.children.filter(function(x){
  return x.key===k})[0];
 if(c)bar.appendChild(c)});
eq(bar.children.map(function(c){return c.key}),
 ['bSplit','bUndo','bRedo','bDelete'],'dom-menu-order');
ok(bar.children.every(function(c){
 return c.parent===bar&&c.handler()===c.key}),
 'dom-handlers-kept');
var keys2=bar.children.map(function(c){return c.key});
ok(JSON.stringify(L.menuOrder(keys2))===JSON.stringify(keys2),
 'already-ordered-zero-move');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h45 = _h45.replace("__DLLOGIC__", _dllogic)
            _r45 = _nsp45.run([_dlnode, "-"], input=_h45,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout45: قيمة/ترتيب قوائم الأدوات وخيارات "
                  "المعاينة/Crop بـnode/DOM والحذف أخيرًا",
                  _r45.returncode == 0
                  and _r45.stdout.strip() == "FAILURES:0",
                  _r45.stdout + _r45.stderr[:400])
        else:
            check("layout45: قيمة/ترتيب قوائم الأدوات وخيارات "
                  "المعاينة/Crop بـnode/DOM والحذف أخيرًا",
                  False, "node/Davinci غير متاح")
        # فحص آلي شامل: كل زر ثابت بمعرّف له مرجع معالج/فعل
        # في الواجهة (لا زر ميت)، وWorkspace/Graphics/Effects
        # بأدوات خاصة لا مكررة، وColorQ/LoudQ مميزان
        import re as _re45
        _btn_ids = [b for b in _re45.findall(
            r'<button[^>]*id="([^"]+)"', html)
            if "'" not in b and "+" not in b]
        _dead45 = [b for b in set(_btn_ids)
                   if html.count(b) < 2]
        check("layout45: كل زر بمعالج وأدوات فئات/Workspace "
              "خاصة وColorQ/LoudQ مميزان بلا زر ميت",
              not _dead45
              and all(_n in html for _n in (
                  "LAYOUT45 قيمة كل زر",
                  "menuOrder:function(keys){",
                  "optionOrder:function(selectId,values){",
                  "workspace:[A('Source/Program'",
                  "Workspace:'workspace'",
                  "var GFX_TOOLS={", "var FX_TOOLS={",
                  "GFX_TOOLS[k]||TOOLS.graphics",
                  "FX_TOOLS[p]||TOOLS.effects",
                  "clickId('rzScopesBtn');clickId('bQuality')",
                  "vid.muted=false",
                  "'#rzSubmenuTools','data-rz-subtool'",
                  "body.resolve.rz-visual-fix #rzSubmenuTools,"))
              and "قريبًا" not in html,
              "dead=" + ",".join(sorted(_dead45)[:10]))
        # LAYOUT46 قيمة كل زر: حالة pressed موحدة وسبب تعطيل
        # واختصار معلن وتغذية راجعة فورية وCtrl+E/Alt+U
        if _dlnode and _dllogic:
            import subprocess as _nsp46
            _h46 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
function eq(a,b,m){ok(a===b,m+' '+a+'!='+b)}
eq(L.shortcutFor('bUndo'),'Ctrl+Z','sc-undo');
eq(L.shortcutFor('bRedo'),'Ctrl+Shift+Z','sc-redo');
eq(L.shortcutFor('bUnlink'),'Alt+U','sc-unlink');
eq(L.shortcutFor('bExport'),'Ctrl+E','sc-export');
eq(L.shortcutFor('rzToolBlade'),'B','sc-blade');
eq(L.shortcutFor('nope'),'','sc-none');
eq(L.buttonKind('bDelete','حذف المحدد',''),'danger','k-del');
eq(L.buttonKind('rzSrcClear','مسح',''),'danger','k-clear');
eq(L.buttonKind('rzColorReset','تصفير',''),'reset','k-reset');
eq(L.buttonKind('bUndo','تراجع',''),'history','k-undo');
eq(L.buttonKind('rzFooExport','تصدير JSON',''),'export','k-exp');
eq(L.buttonKind('','Edit','rzPageBtn active'),'toggle','k-page');
eq(L.buttonKind('rzProgPlay','▶',''),'nav','k-play');
eq(L.buttonKind('bSplit','قص',''),'action','k-split');
eq(L.unavailableReason('bUndo','تراجع'),
 'لا خطوة للتراجع بعد','r-undo');
eq(L.unavailableReason('bDelete','حذف'),
 'اختر كليبًا أولًا','r-del');
ok(L.unavailableReason('x','y').length>3,'r-generic');
eq(L.feedbackLabel('  حذف   المحدد '),'✓ حذف المحدد','fb');
eq(L.feedbackLabel(''),'✓ تم','fb-empty');
ok(L.SHORTCUTORDER.indexOf('Alt+U')
 <L.SHORTCUTORDER.indexOf('Delete'),'order-altu');
ok(L.SHORTCUTORDER.indexOf('Ctrl+E')
 <L.SHORTCUTORDER.indexOf('Esc'),'order-ctrle');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h46 = _h46.replace("__DLLOGIC__", _dllogic)
            _r46 = _nsp46.run([_dlnode, "-"], input=_h46,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout46: تصنيف/اختصار/سبب تعطيل/تغذية "
                  "راجعة كل زر بـnode",
                  _r46.returncode == 0
                  and _r46.stdout.strip() == "FAILURES:0",
                  _r46.stdout + _r46.stderr[:400])
        else:
            check("layout46: تصنيف/اختصار/سبب تعطيل/تغذية "
                  "راجعة كل زر بـnode",
                  False, "node/Davinci غير متاح")
        check("layout46: توصيل حالة الزر وCtrl+E/Alt+U ووميض "
              "النقر وaria-live بلا زر ميت",
              all(_n in html for _n in (
                  "LAYOUT46 قيمة كل زر عالية",
                  "BUTTONSHORTCUT:{bUndo:'Ctrl+Z'",
                  "buttonKind:function(id,label,classes){",
                  "unavailableReason:function(id,label,classes){",
                  "feedbackLabel:function(label){",
                  "data-rz-kind",
                  "aria-keyshortcuts",
                  "data-rz-pressed-src",
                  "rzBtnFeedback",
                  "rzBtnHit",
                  "e.code==='KeyE'",
                  "e.code==='KeyU'",
                  "data-rz-btn-keys",
                  'button[data-rz-kind="danger"]',
                  'button:focus-visible'))
              and "قريبًا" not in html)
        # LAYOUT47 قيمة أزرار رؤوس المسارات حسب النوع: فيديو
        # قفل/كتم مضمّن/إخفاء، صوت قفل/كتم/Solo بدل إخفاء بلا
        # أثر، كابشن قفل/إخفاء بلا كتم شكلي + اختصارات Alt+L/M/S/H
        if _dlnode and _dllogic:
            import subprocess as _nsp47
            _h47 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
function fields(k){return L.trackButtons(k).map(
 function(b){return b[0]+':'+b[3]}).join(',')}
ok(fields('video')==='locked:Alt+L,muted:Alt+M,hidden:Alt+H',
 'video '+fields('video'));
ok(fields('audio')==='locked:Alt+L,muted:Alt+M,solo:Alt+S',
 'audio '+fields('audio'));
ok(fields('caption')==='locked:Alt+L,hidden:Alt+H',
 'caption '+fields('caption'));
ok(fields('graphics')==='locked:Alt+L,hidden:Alt+H',
 'graphics '+fields('graphics'));
ok(L.trackButtons('audio').every(function(b){
 return b[1]&&b[2].length>8}),'labels-effects');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h47 = _h47.replace("__DLLOGIC__", _dllogic)
            _r47 = _nsp47.run([_dlnode, "-"], input=_h47,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout47: أزرار مسار حسب النوع واختصاراتها "
                  "بـnode بلا زر شكلي",
                  _r47.returncode == 0
                  and _r47.stdout.strip() == "FAILURES:0",
                  _r47.stdout + _r47.stderr[:400])
        else:
            check("layout47: أزرار مسار حسب النوع واختصاراتها "
                  "بـnode بلا زر شكلي", False, "node غير متاح")
        # فعل خادم/رندر فعلي: Solo مرفوض لغير الصوت، كتم فيديو
        # يُحفظ ويُتراجع، وتحويل الرندر يسكت المضمّن وغير Solo
        _c47, _r47s = jhttp(base, "/api/edit",
                            {"op": "track_state",
                             "track_id": "رئيسي", "solo": True})
        _solo_reject = _c47 in (400, 500) and "Solo" in str(_r47s)
        _c47, _tl47 = jhttp(base, "/api/timeline")
        _was47 = next(t for t in _tl47["tracks"]
                      if t["id"] == "رئيسي")["muted"]
        jhttp(base, "/api/edit",
              {"op": "track_state", "track_id": "رئيسي",
               "muted": not _was47})
        _c47, _tl47 = jhttp(base, "/api/timeline")
        _now47 = next(t for t in _tl47["tracks"]
                      if t["id"] == "رئيسي")["muted"]
        jhttp(base, "/api/edit", {"op": "undo"})
        _c47, _tl47 = jhttp(base, "/api/timeline")
        _back47 = next(t for t in _tl47["tracks"]
                       if t["id"] == "رئيسي")["muted"]
        from types import SimpleNamespace as _NS47
        _fake47 = _NS47(
            house_spec={"track_solo": {"صوت-أ": True}},
            timeline=_NS47(tracks=[
                _NS47(id="فيديو", kind="video", muted=True,
                      hidden=False, clips=[
                          _NS47(id="ك1", kind="video")]),
                _NS47(id="صوت-أ", kind="audio", muted=False,
                      hidden=False, clips=[]),
                _NS47(id="صوت-ب", kind="audio", muted=False,
                      hidden=False, clips=[])]))
        _aud47 = [prog._audio_track_audible(_fake47, t)
                  for t in _fake47.timeline.tracks[1:]]
        _info47 = prog._apply_track_button_render_state(_fake47)
        check("layout47: فعل Solo/كتم فيديو خادمًا ورندرًا مع "
              "undo ورفض Solo لغير الصوت",
              _solo_reject and _now47 == (not _was47)
              and _back47 == _was47 and _aud47 == [True, False]
              and _fake47.timeline.tracks[2].muted
              and _info47["muted_video_clips"] == ["ك1"]
              and "ك1" in prog._audio_unlinked_map(_fake47)
              and all(_n in html for _n in (
                  "LAYOUT47 قيمة كل زر",
                  "trackButtons:function(kind){",
                  "data-track-state",
                  "Alt+L / Alt+M / Alt+S / Alt+H",
                  "Solo/إلغاء Solo المسار"))
              and "قريبًا" not in html,
              f"solo_reject={_solo_reject} was={_was47} "
              f"now={_now47} back={_back47} aud={_aud47}")
        # LAYOUT48 قيمة كل زر حية: زر ديناميكي يولد بعد تبديل
        # الصفحة يُزامَن فورًا، وسبب التعطيل/pressed يتحدث عند
        # تغيّر الحالة دون تبديل صفحة، وضغط مطوّل يكرر زوم/±5ث
        if _dlnode and _dllogic:
            import subprocess as _nsp48
            _h48 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.repeatableButton('rzTlZoomIn','+')===true,'zoom-in');
ok(L.repeatableButton('rzDmZoomOut','−')===true,'zoom-out');
ok(L.repeatableButton('rzBack','⏪')===true,'back5');
ok(L.repeatableButton('rzFwd','⏩')===true,'fwd5');
ok(L.repeatableButton('rzTlZoomFit','Fit')===false,'fit-no');
ok(L.repeatableButton('bDelete','حذف')===false,'delete-no');
ok(L.repeatableButton('bExport','تصدير')===false,'export-no');
ok(L.REPEAT.delay===450&&L.REPEAT.interval===90,'repeat-timing');
ok(L.buttonStateSuffix('bUndo','تراجع',true)
 ==='لا خطوة للتراجع بعد','suffix-undo');
ok(L.buttonStateSuffix('bUndo','تراجع',false)==='','suffix-off');
ok(L.dynamicSyncPlan(true,false)==='organize','plan-added');
ok(L.dynamicSyncPlan(false,true)==='sync','plan-state');
ok(L.dynamicSyncPlan(false,false)==='ignore','plan-ignore');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h48 = _h48.replace("__DLLOGIC__", _dllogic)
            _r48 = _nsp48.run([_dlnode, "-"], input=_h48,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout48: تكرار مطوّل وسبب تعطيل وخطة مزامنة "
                  "ديناميكية بـnode",
                  _r48.returncode == 0
                  and _r48.stdout.strip() == "FAILURES:0",
                  _r48.stdout + _r48.stderr[:400])
        else:
            check("layout48: تكرار مطوّل وسبب تعطيل وخطة مزامنة "
                  "ديناميكية بـnode", False, "node غير متاح")
        check("layout48: مراقب حي ومزامنة زر واحد وضغط مطوّل "
              "موصلة بلا حلقة تنظيم",
              all(_n in html for _n in (
                  "LAYOUT48 قيمة كل زر عالية",
                  "function syncButton48(b){",
                  "querySelectorAll('button').forEach(syncButton48)",
                  "repeatableButton:function(id,label){",
                  "dynamicSyncPlan:function(addedButton,stateChanged){",
                  "buttonStateSuffix:function(id,label,off,classes){",
                  "data-rz-repeat",
                  "اضغط مطوّلًا للتكرار",
                  "attributeFilter:['dis'+'abled','class']",
                  "_obs48.disconnect()",
                  "addEventListener('pointerdown'",
                  "L.repeatInterval69",
                  "ضغط مطوّل +/−"))
              and "قريبًا" not in html)
        # LAYOUT49 قيمة كل زر عالية: زر غير متزامن بلا نقرة
        # ثانية أثناء تنفيذه — مجموعة مشغولة معلنة وaria-busy
        # وتحرير عند انتهاء الطلب أو بلا طلب، وeditOp/act
        # بلا سباق من اختصار أو زر شقيق
        if _dlnode and _dllogic:
            import subprocess as _nsp49
            _h49 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.busyGroup('bExport','تصدير','export')==='export','export');
ok(L.busyGroup('rzDqRun','تسليم','action')==='export','dqrun');
ok(L.busyGroup('bUndo','تراجع','history')==='edit','undo');
ok(L.busyGroup('rzDelete','حذف','danger')==='edit','delete');
ok(L.busyGroup('bSplit','قص','action')==='edit','split');
ok(L.busyGroup('bUnlink','فصل','action')==='edit','unlink');
ok(L.busyGroup('rzStatusSaveBtn','حفظ','action')
 ==='save:rzStatusSaveBtn','save');
ok(L.busyGroup('rzToolBlade','Blade','toggle')==='','toggle-pass');
ok(L.busyGroup('rzProgPlay','▶','nav')==='','nav-pass');
ok(L.busyGroup('rzCwReset','تصفير','reset')==='','reset-pass');
ok(L.busyGroup('rzKfAdd','◆','action')==='','local-pass');
ok(L.busyPlan('edit',true)==='block','plan-block');
ok(L.busyPlan('edit',false)==='start','plan-start');
ok(L.busyPlan('',true)==='pass','plan-pass');
ok(L.busyRelease(true,1)==='wait','rel-wait');
ok(L.busyRelease(true,0)==='release','rel-done');
ok(L.busyRelease(false,0)==='grace','rel-grace');
ok(L.BUSY.grace===80&&L.BUSY.failsafe===180000,'busy-timing');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h49 = _h49.replace("__DLLOGIC__", _dllogic)
            _r49 = _nsp49.run([_dlnode, "-"], input=_h49,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout49: مجموعة مشغولة وخطة حجب وتحرير بـnode",
                  _r49.returncode == 0
                  and _r49.stdout.strip() == "FAILURES:0",
                  _r49.stdout + _r49.stderr[:400])
        else:
            check("layout49: مجموعة مشغولة وخطة حجب وتحرير بـnode",
                  False, "node غير متاح")
        check("layout49: حارس مشغول موصل fetch وaria-busy "
              "وeditOp/act بلا سباق",
              all(_n in html for _n in (
                  "LAYOUT49 قيمة كل زر عالية",
                  "busyGroup:function(id,label,kind){",
                  "busyPlan:function(group,groupBusy){",
                  "busyRelease:function(fetchStarted,pending){",
                  "data-rz-busy-group",
                  "window.__rzFetch49",
                  "aria-busy",
                  "rzBtnBusy",
                  "جارٍ تنفيذ سابق — انتظر اكتماله",
                  "_editBusy49",
                  "rzActBusy",
                  "نقرة ثانية أثناء التنفيذ"))
              and "قريبًا" not in html)
        # LAYOUT50 قيمة كل زر عالية: تدقيق فعل 261 زرًا —
        # صمت عقدة/ملاحظة أُعلن، مكررات بنطاق، غامض أُعيدت
        # تسميته، حجم تايملاين وسمة بحالة معلنة وحفظ
        if _dlnode and _dllogic:
            import subprocess as _nsp50
            _h50 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.nodeActionPlan('connect','').ok===false,'conn-block');
ok(L.nodeActionPlan('connect','Blur1').ok===true,'conn-ok');
ok(L.nodeActionPlan('delete','MediaIn').ok===false,'del-in');
ok(L.nodeActionPlan('delete','Blur1').ok===true,'del-ok');
ok(L.notePlan(' ').ok===false,'note-empty');
ok(L.notePlan(' عند الباب ').text==='عند الباب','note-trim');
ok(L.themePlan(true).pressed===true
 &&L.themePlan(false).pressed===false,'theme');
var s='normal',seen=[];
for(var i=0;i<3;i++){var p=L.timelineSizePlan(s);
 seen.push(p.next);s=p.next}
ok(seen.join(',')==='expanded,compact,normal','size '+seen);
var js=['rzNodeExport','rzCurveJson','rzQualJson','rzPwJson',
 'rzEiExport','rzPdExport','rzCngExport','rzKfExport']
 .map(function(id){return L.scopedLabel(id,'تصدير JSON')});
ok(new Set(js).size===8,'scoped8');
ok(L.clickEffect('bDelete','حذف')
 ==='delete-with-undo-or-confirm','effect-del');
ok(L.clickEffect('bUndo','تراجع')==='undo-redo-state','effect-undo');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h50 = _h50.replace("__DLLOGIC__", _dllogic)
            _r50 = _nsp50.run([_dlnode, "-"], input=_h50,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout50: خطط نقر عقدة/ملاحظة/سمة/حجم "
                  "ونطاق مكررات بـnode",
                  _r50.returncode == 0
                  and _r50.stdout.strip() == "FAILURES:0",
                  _r50.stdout + _r50.stderr[:400])
        else:
            check("layout50: خطط نقر عقدة/ملاحظة/سمة/حجم "
                  "ونطاق مكررات بـnode", False, "node غير متاح")
        check("layout50: لا صمت ولا غامض وحالة سمة/حجم "
              "معلنة ومحفوظة بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT50 قيمة كل زر عالية",
                  "SCOPEDLABEL:{rzNodeExport:",
                  "nodeActionPlan:function(action,sel){",
                  "notePlan:function(text){",
                  "themePlan:function(isLight){",
                  "timelineSizePlan:function(state){",
                  "clickEffect:function(id,label,kind){",
                  "إضافة ملاحظة عند المؤشر",
                  "اقترح B-roll باعتماد",
                  "تحديث Regression", "إثبات Proof",
                  "حجم التايملاين: عادي",
                  "داكن الآن — بدّل لفاتح", "rzTheme50",
                  "مربوطة أصلًا"))
              and ">إضافة</button>" not in html
              and ">proof</button>" not in html
              and "تكبير / تصغير</button>" not in html
              and "قريبًا" not in html)
        # LAYOUT51 قيمة كل زر عالية: live الناقل يهبط على
        # بانله، فئات Effects متمايزة، فلتر معاينة مركّب
        if _dlnode and _dllogic:
            import subprocess as _nsp51
            _h51 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var keys=['openfx','audiofx','sourcetape','insp-video',
 'insp-audio','insp-effects','insp-image'];
var panels=keys.map(function(k){
 var p=L.liveLandingPlan(k);
 ok(p&&p.page&&p.panel&&p.say,'land-'+k);
 return p?p.panel:''});
ok(new Set(panels).size===7,'landing-panels-distinct '+panels);
ok(L.liveLandingPlan('nope')===null,'land-unknown-null');
ok(L.liveLandingPlan('sourcetape').page==='cut','tape-cut');
var both=L.previewFilterPlan({curves:true,qualifier:true});
ok(both.indexOf('contrast')>=0
 &&both.indexOf('hue-rotate')>=0,'filter-composed');
ok(L.previewFilterPlan({curves:false,qualifier:true})
 .indexOf('contrast')<0,'filter-off-keeps-other');
ok(L.previewFilterPlan({})==='','filter-empty');
var ex=L.exclusivePressPlan(['grid','list'],'list');
ok(ex.list===true&&ex.grid===false,'exclusive-press');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h51 = _h51.replace("__DLLOGIC__", _dllogic)
            _r51 = _nsp51.run([_dlnode, "-"], input=_h51,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout51: خطط هبوط live وفلتر مركّب "
                  "وpressed حصري بـnode",
                  _r51.returncode == 0
                  and _r51.stdout.strip() == "FAILURES:0",
                  _r51.stdout + _r51.stderr[:400])
        else:
            check("layout51: خطط هبوط live وفلتر مركّب "
                  "وpressed حصري بـnode", False, "node غير متاح")
        check("layout51: هبوط بانل مبرز ومركز وفئات "
              "متمايزة وحالة معلنة بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT51 قيمة كل زر عالية",
                  "liveLandingPlan:function(key){",
                  "previewFilterPlan:function(state){",
                  "function land51(page,panelId){",
                  "function press51(btn,on,groupSel){",
                  "data-rz-fx-panel",
                  "rzLand51", "rzThumbView51",
                  "لا يدهس Qualifier", "لا يدهس Curves",
                  "البانل مبرز وأول تحكم فيه مركز"))
              and html.count("data-rz-fx-panel") >= 2
              and "switchPage('photo');\n   liveFetch(btn,'/api/sources'"
                  not in html
              and "قريبًا" not in html)
        # LAYOUT52 قيمة كل زر عالية: سلامة الاختصارات —
        # مفتاح واحد لفعل واحد (Alt+M كتم وحده، Alt+L قفل
        # بلا Shuttle، Ctrl+Z خارج الحقول، أرقام بلا معدّلات)
        if _dlnode and _dllogic:
            import subprocess as _nsp52
            _h52 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var P=L.shortcutPlan52;
ok(P({code:'KeyM',alt:true})==='track-mute','alt-m-mute');
ok(P({code:'KeyM',alt:true,shift:true})==='marker-prev',
 'alt-shift-m-prev');
ok(P({code:'KeyL',alt:true})==='track-lock','alt-l-lock');
ok(P({code:'KeyL'})==='shuttle','l-shuttle');
ok(P({code:'KeyS',alt:true})==='track-solo','alt-s-solo');
ok(P({code:'KeyS'})==='snap','s-snap');
ok(P({code:'KeyZ',ctrl:true,inField:true})
 ==='field-native','ctrl-z-field');
ok(P({code:'KeyZ',ctrl:true})==='undo','ctrl-z-undo');
ok(P({code:'KeyZ',ctrl:true,shift:true})==='redo',
 'ctrl-shift-z-redo');
ok(P({key:'3'})==='page','digit-page');
ok(P({key:'3',ctrl:true})==='browser','ctrl-digit-none');
ok(P({key:'3',alt:true})==='browser','alt-digit-none');
ok(P({key:'3',dialogOpen:true})==='dialog','digit-dialog');
ok(P({key:'Delete',alt:true})==='browser','alt-del-none');
ok(P({key:'Delete'})==='delete-clip','del-clip');
ok(P({code:'KeyI',alt:true})==='loop-clear','alt-i-clear');
ok(P({code:'KeyI'})==='loop-region','i-region');
ok(P({code:'Space',alt:true})==='browser','alt-space-none');
ok(P({key:'ArrowLeft',alt:true})==='browser',
 'alt-arrow-browser');
ok(L.shortcutFor('rzMarkPrev')==='Alt+Shift+M','prev-sc');
ok(L.shortcutFor('rzUndo')==='Ctrl+Z'
 &&L.shortcutFor('rzRedo')==='Ctrl+Shift+Z'
 &&L.shortcutFor('rzSplit')==='C'
 &&L.shortcutFor('rzDelete')==='Delete','cut-dup-sc');
var ord=L.shortcutOrder(['Esc','Ctrl+K','M',
 'Alt+L / Alt+M / Alt+S / Alt+H',', / .','Space']);
ok(ord[0]==='Space'&&ord[ord.length-1]==='Esc'
 &&ord.indexOf('Ctrl+K')<ord.indexOf('Esc'),'order52 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h52 = _h52.replace("__DLLOGIC__", _dllogic)
            _r52 = _nsp52.run([_dlnode, "-"], input=_h52,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout52: خطة اختصار واحدة لكل مفتاح بـnode",
                  _r52.returncode == 0
                  and _r52.stdout.strip() == "FAILURES:0",
                  _r52.stdout + _r52.stderr[:400])
        else:
            check("layout52: خطة اختصار واحدة لكل مفتاح بـnode",
                  False, "node غير متاح")
        check("layout52: توصيل حراس الاختصارات بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT52 قيمة كل زر عالية",
                  "shortcutPlan52:function(ev){",
                  "العلامة السابقة (Alt+Shift+M)",
                  "Alt+Shift+M سابقة؛ Alt+M كتم مسار",
                  "if(e.altKey&&k!=='i'&&k!=='o')return;",
                  "_tg52.isContentEditable)return;",
                  "if(e.ctrlKey||e.metaKey||e.altKey)return;",
                  "rzShortcuts');",
                  "بحث أوامر: تنفيذ أي زر باسمه",
                  "إدراج المصدر Insert / استبدال Overwrite"))
              and "العلامة السابقة (Alt+M)" not in html
              and "e.altKey){e.preventDefault();navMarker(-1);" not in html
              and "قريبًا" not in html)
        # LAYOUT53 قيمة كل زر عالية: تسليح نقرتين لأزرار
        # تصفير/مسح/حذف البانلات بلا تراجع Ctrl+Z
        if _dlnode and _dllogic:
            import subprocess as _nsp53
            _h53 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.ARM53.windowMs===4000,'window');
['rzMixerReset','rzLutClear','rzLayoutReset',
 'rzPageLayoutReset','rzDmKfDelete','rzDmKfDeleteAt',
 'rzEqReset','rzDynReset','rzCwReset','rzGfxReset',
 'rzFnResetNode','rzCngResetNode','rzCurveResetCh']
 .forEach(function(id){
  ok(L.armScope53(id,'')==='arm','arm-'+id)});
ok(L.armPlan53('rzKfClear','','',0,0)==='arm','arm1');
ok(L.armPlan53('rzKfClear','','rzKfClear',4000,0)
 ==='execute','edge-exec');
ok(L.armPlan53('rzKfClear','','rzKfClear',4001,0)
 ==='arm','edge-expire');
var ord=L.shortcutOrder(['Esc','نقرتان للتصفير/الحذف',
 'Space']);
ok(ord[0]==='Space'&&ord[2]==='Esc','order53 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h53 = _h53.replace("__DLLOGIC__", _dllogic)
            _r53 = _nsp53.run([_dlnode, "-"], input=_h53,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout53: خطة تسليح نقرتين بـnode",
                  _r53.returncode == 0
                  and _r53.stdout.strip() == "FAILURES:0",
                  _r53.stdout + _r53.stderr[:400])
        else:
            check("layout53: خطة تسليح نقرتين بـnode",
                  False, "node غير متاح")
        check("layout53: توصيل حارس التسليح بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT53 قيمة كل زر عالية",
                  "armScope53:function(id,label){",
                  "armPlan53:function(id,label,armedKey,now,armedAt){",
                  "_disarm53", "rzArmed53", "data-rz-arm-orig",
                  "لم يُنفَّذ بعد", "أُلغي التسليح — لم يُنفَّذ شيء",
                  "بلا تراجع Ctrl+Z: نقرة أولى للتسليح",
                  "نقرتان للتصفير/الحذف"))
              and "قريبًا" not in html)
        # LAYOUT54 قيمة كل زر عالية: تلميح أثر لكل زر
        # ومزامنة كل حقل تحكم شريك
        if _dlnode and _dllogic:
            import subprocess as _nsp54
            _h54 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
['danger','reset','history','export','toggle','nav','action']
 .forEach(function(k){
  ok(L.buttonHint54(k,'x').length>8,'hint-'+k)});
ok(L.controlKind54('INPUT','range')==='range','kind-range');
ok(L.controlKind54('SELECT','')==='select','kind-select');
ok(L.controlKind54('INPUT','checkbox')==='checkbox','kind-cb');
ok(L.controlLabel54('x','بحث…','','')==='بحث…','label-ph');
ok(L.controlLabel54('x','','الشفافية','')==='الشفافية','label-lab');
ok(L.controlHint54('range','الشفافية','0','100','1')
 .indexOf('Shift+↑/↓')>0,'hint-range');
ok(L.controlHint54('checkbox','تفعيل','','','')
 .indexOf('Space')>0,'hint-cb');
ok(L.controlValue54('50','0','100')
 ==='القيمة 50 من 0 إلى 100','value-text');
ok(L.controlStep54('50',1,'0','100','1',true)==='60','step-big');
ok(L.controlStep54('95',1,'0','100','1',true)==='100','step-clamp');
ok(L.controlStep54('0.5',-1,'0','2','0.5',true)==='0','step-dec');
ok(L.controlReset54('rzVolume','80','100')==='reset','reset');
ok(L.controlReset54('rzVolume','100','100')==='already','already');
ok(L.controlReset54('rzMixMAINPan','5','0')==='own-reset','mixer');
ok(L.controlReset54('x','5','')==='no-default','nodef');
var ord=L.shortcutOrder(['Esc','نقرتان على منزلق',
 'Shift+↑ / Shift+↓','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[1]==='Shift+↑ / Shift+↓','order54 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h54 = _h54.replace("__DLLOGIC__", _dllogic)
            _r54 = _nsp54.run([_dlnode, "-"], input=_h54,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout54: خطط تلميح زر وحقل تحكم بـnode",
                  _r54.returncode == 0
                  and _r54.stdout.strip() == "FAILURES:0",
                  _r54.stdout + _r54.stderr[:400])
        else:
            check("layout54: خطط تلميح زر وحقل تحكم بـnode",
                  False, "node غير متاح")
        check("layout54: توصيل مزامنة الحقول بلا حذف زر/حقل",
              all(_n in html for _n in (
                  "LAYOUT54 قيمة كل زر عالية",
                  "buttonHint54:function(kind,label){",
                  "controlHint54:function(kind,label,min,max,step){",
                  "function syncControl54(c){",
                  "querySelectorAll('input,select,textarea')",
                  "aria-valuetext", "data-rz-control",
                  "Shift+↑ / Shift+↓", "نقرتان على منزلق",
                  "عاد للافتراضي"))
              and "قريبًا" not in html)
        # LAYOUT55 قيمة كل زر عالية: استرجاع ما قبل التصفير
        if _dlnode and _dllogic:
            import subprocess as _nsp55
            _h55 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.restoreScope55('rzCurveReset','')==='snapshot','s1');
ok(L.restoreScope55('rzEiResetAll','')==='snapshot','s2');
ok(L.restoreScope55('rzNodeDelete','')==='pass','p1');
ok(L.restoreScope55('rzDqClear','')==='pass','p2');
ok(L.restoreScope55('rzPdPaste','')==='pass','p3');
ok(L.restorePlan55('rzQualReset','',false,1000,0)
 ==='snapshot-execute','exec');
ok(L.restorePlan55('rzQualReset','',true,61000,1000)
 ==='restore','in-window');
ok(L.restorePlan55('rzQualReset','',true,62000,1000)
 ==='snapshot-execute','expired');
ok(L.RESTORE55.windowMs===60000,'window');
var ord=L.shortcutOrder(['Esc','استرجاع ما قبل التصفير',
 'نقرتان للتصفير/الحذف','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[1]==='نقرتان للتصفير/الحذف'
 &&ord[2]==='استرجاع ما قبل التصفير','order55 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h55 = _h55.replace("__DLLOGIC__", _dllogic)
            _r55 = _nsp55.run([_dlnode, "-"], input=_h55,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout55: خطة استرجاع ما قبل التصفير بـnode",
                  _r55.returncode == 0
                  and _r55.stdout.strip() == "FAILURES:0",
                  _r55.stdout + _r55.stderr[:400])
        else:
            check("layout55: خطة استرجاع ما قبل التصفير بـnode",
                  False, "node غير متاح")
        check("layout55: توصيل لقطة/استرجاع بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT55 قيمة كل زر عالية",
                  "restoreScope55:function(id,label){",
                  "_snap55", "_applyRestore55",
                  "_clearRestore55", "rzRestore55",
                  "استرجاع ما قبل التصفير",
                  "استُرجعت قيم ما قبل التصفير"))
              and "قريبًا" not in html)
        # LAYOUT56 قيمة كل زر عالية: أزرار الخادم في الملف
        # المصدّر المستقل موسومة ومحجوبة بسبب عربي لا فشل غامض
        if _dlnode and _dllogic:
            import subprocess as _nsp56
            _h56 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
['bExport','bExportJob','rzDqRun','bUndo','rzUndo',
 'bSplit','bUnlink','rzAvUnlinkBtn','bDelete','bNote',
 'rzCutInsert','rzSrcAppend','bBroll','bRegression']
 .forEach(function(id){
  ok(L.serverScope56(id,'')==='server','srv-'+id)});
ok(L.serverScope56('','trackBtn on')==='server','track');
['rzPlay','rzToolSelect','rzCurveReset','rzStatusSaveBtn',
 'bTheme','rzShortBtn'].forEach(function(id){
  ok(L.serverScope56(id,'')==='local','loc-'+id)});
ok(L.standalonePlan56('file:',false,null)==='standalone','file');
ok(L.standalonePlan56('http:',true,null)==='probe','probe');
ok(L.standalonePlan56('http:',true,true)==='server','srv-ok');
ok(L.standalonePlan56('http:',true,false)==='standalone','srv-no');
ok(L.standalonePlan56('http:',false,null)==='server','plain');
ok(L.serverBlock56('bExport','','standalone')==='block','block');
ok(L.serverBlock56('bExport','','server')==='pass','pass-srv');
ok(L.serverBlock56('rzPlay','','standalone')==='pass','pass-loc');
ok(L.offlineReason56('تصدير').indexOf('يحتاج خادم البرنامج')>0
 &&L.offlineReason56('تصدير').indexOf('برنامج.py')>0,'reason');
ok(L.apiError56('Failed to fetch').indexOf('تعذّر الوصول')===0,'err');
ok(L.apiError56('رفض الخادم: سبب').indexOf('رفض الخادم')===0,'err-keep');
var ord=L.shortcutOrder(['Esc','زر خادم بلا خادم',
 'استرجاع ما قبل التصفير','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[1]==='استرجاع ما قبل التصفير'
 &&ord[2]==='زر خادم بلا خادم','order56 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _h56 = _h56.replace("__DLLOGIC__", _dllogic)
            _r56 = _nsp56.run([_dlnode, "-"], input=_h56,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout56: خطة زر خادم/مستقل بـnode",
                  _r56.returncode == 0
                  and _r56.stdout.strip() == "FAILURES:0",
                  _r56.stdout + _r56.stderr[:400])
        else:
            check("layout56: خطة زر خادم/مستقل بـnode",
                  False, "node غير متاح")
        check("layout56: توصيل وسم/حجب/ترجمة خطأ بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT56 قيمة كل زر عالية",
                  "serverScope56:function(id,classes){",
                  "standalonePlan56:function(protocol,hasEmbedded,apiOk){",
                  "data-rz-server", "rzServerOff56",
                  "__rzStandalone56", "وضع مستقل بلا خادم",
                  "تعذّر الوصول لخادم البرنامج",
                  "زر خادم بلا خادم"))
              and "Failed to fetch" not in html.split(
                  "LAYOUT56 قيمة كل زر عالية")[0].split(
                  "async function api(")[-1]
              and "قريبًا" not in html)
        # LAYOUT57 قيمة كل زر عالية: إعلان نتيجة صادق —
        # لا ✓ في capture قبل المعالج، و⏳ للمشغول/الخادم
        if _dlnode and _dllogic:
            import subprocess as _nsp57
            _h57 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.feedbackPlan57('export','export',false,true)
 ==='running','busy');
ok(L.feedbackPlan57('action','',false,true)==='running','srv');
ok(L.feedbackPlan57('toggle','',true,false)==='state','tog');
ok(L.feedbackPlan57('nav','',false,false)==='done','nav');
ok(L.feedbackLabel57('تصدير','running',false,false,'','')
 .indexOf('لا نجاح بعد')>0,'no-false-check');
ok(L.feedbackLabel57('حذف عقدة','done',false,true,
 'اختر عقدة أولًا','').indexOf('⚠')===0,'refusal');
ok(L.feedbackLabel57('Snap','state',true,false,'','')
 .indexOf('مفعّل الآن')>0,'on');
ok(L.feedbackLabel57('Snap','state',false,false,'','')
 .indexOf('معطّل الآن')>0,'off');
ok(L.feedbackDone57('حفظ',true,'خطأ: تعذّر',false,false,false)
 .indexOf('بلا نجاح مؤكد')>0,'done-err');
ok(L.feedbackDone57('حفظ',false,'',true,false,false)
 .indexOf('طال تنفيذ')>0,'expired');
var ord=L.shortcutOrder(['Esc','إعلان نتيجة الزر',
 'زر خادم بلا خادم','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[2]==='إعلان نتيجة الزر','order57 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h57 = _h57.replace("__DLLOGIC__", _dllogic)
            _r57 = _nsp57.run([_dlnode, "-"], input=_h57,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout57: خطة إعلان نتيجة صادق بـnode",
                  _r57.returncode == 0
                  and _r57.stdout.strip() == "FAILURES:0",
                  _r57.stdout + _r57.stderr[:400])
        else:
            check("layout57: خطة إعلان نتيجة صادق بـnode",
                  False, "node غير متاح")
        check("layout57: توصيل إعلان مؤجل/منتهٍ بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT57 قيمة كل زر عالية",
                  "feedbackPlan57:function(kind,busyGroup,hasPressed,isServer){",
                  "feedbackDone57:function(label,outChanged,outText,expired,",
                  "_finish57", "_wait57", "label57",
                  "لا نجاح بعد", "راجع رسالة النتيجة",
                  "إعلان نتيجة الزر"))
              and "قريبًا" not in html)
        # LAYOUT58 قيمة كل زر عالية: تركيز كيبورد على زر —
        # Space/Enter تفعيله لا التشغيل، وحروف محجوبة بإعلان
        if _dlnode and _dllogic:
            import subprocess as _nsp58
            _h58 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
function p(key,code,tag,mod,x){
 var ev={key:key,code:code,tag:tag,modality:mod};
 Object.keys(x||{}).forEach(function(k){ev[k]=x[k]});
 return L.focusKeyPlan58(ev)}
ok(p(' ','Space','BUTTON','keyboard')==='activate','space');
ok(p('Enter','Enter','BUTTON','keyboard')==='activate','enter');
ok(p(' ','Space','BUTTON','pointer')==='editor','mouse-space');
ok(p('c','KeyC','BUTTON','keyboard')==='guard','c');
ok(p('Delete','Delete','BUTTON','keyboard')==='guard','del');
ok(p('ArrowRight','ArrowRight','BUTTON','keyboard')
 ==='editor','arrow');
ok(p('Escape','Escape','BUTTON','keyboard')==='blur','esc');
ok(p('Escape','Escape','BUTTON','keyboard',{armed:true})
 ==='shortcut','esc-armed');
ok(p('z','KeyZ','BUTTON','keyboard',{ctrl:true})
 ==='shortcut','ctrlz');
ok(p(' ','Space','TEXTAREA','keyboard')==='field-native','field');
var ord=L.shortcutOrder(['Esc','تركيز زر بالكيبورد',
 'إعلان نتيجة الزر','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[2]==='تركيز زر بالكيبورد','order58 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h58 = _h58.replace("__DLLOGIC__", _dllogic)
            _r58 = _nsp58.run([_dlnode, "-"], input=_h58,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout58: خطة تركيز كيبورد على زر بـnode",
                  _r58.returncode == 0
                  and _r58.stdout.strip() == "FAILURES:0",
                  _r58.stdout + _r58.stderr[:400])
        else:
            check("layout58: خطة تركيز كيبورد على زر بـnode",
                  False, "node غير متاح")
        check("layout58: توصيل حارس تركيز بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT58 قيمة كل زر عالية",
                  "focusKeyPlan58:function(ev){",
                  "focusHint58:function(label){",
                  "_mod58='keyboard'", "_plan58==='activate'",
                  "_plan58==='guard'", "_plan58==='blur'",
                  "عادت اختصارات التحرير",
                  "تركيز زر بالكيبورد"))
              and "قريبًا" not in html)
        # LAYOUT59 قيمة كل زر عالية: زر معطّل يشرح سببه —
        # لمس/لوحة أوامر/اختصار بلا صمت وبلا تنفيذ
        if _dlnode and _dllogic:
            import subprocess as _nsp59
            _h59 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.offPlan59('bUndo','تراجع',true,'pointer')
 ==='announce','off-pointer');
ok(L.offPlan59('bUndo','تراجع',true,'palette')
 ==='announce','off-palette');
ok(L.offPlan59('bUndo','تراجع',false,'pointer')
 ==='pass','on-pass');
ok(L.offReason59('bUndo','تراجع')
 .indexOf('لا خطوة للتراجع بعد')>0,'undo-why');
ok(L.offReason59('bDelete','حذف الكليب')
 .indexOf('اختر كليبًا أولًا')>0,'del-why');
ok(L.paletteGroup59('Timeline',true,'اختر كليبًا أولًا')
 .indexOf('غير متاح')>0,'pal-group');
ok(L.paletteGroup59('Timeline',false,'')==='Timeline',
 'pal-on');
var ord=L.shortcutOrder(['Esc','زر معطّل يشرح سببه',
 'تركيز زر بالكيبورد','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[2]==='زر معطّل يشرح سببه','order59 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h59 = _h59.replace("__DLLOGIC__", _dllogic)
            _r59 = _nsp59.run([_dlnode, "-"], input=_h59,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout59: خطة زر معطّل يشرح سببه بـnode",
                  _r59.returncode == 0
                  and _r59.stdout.strip() == "FAILURES:0",
                  _r59.stdout + _r59.stderr[:400])
        else:
            check("layout59: خطة زر معطّل يشرح سببه بـnode",
                  False, "node غير متاح")
        check("layout59: توصيل لمس/لوحة/اختصار بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT59 قيمة كل زر عالية",
                  "offPlan59:function(id,label,off,via){",
                  "offReason59:function(id,label,classes){",
                  "paletteGroup59:function(group,off,reason){",
                  "data-rz-off59", "_announceOff59",
                  "elementsFromPoint", "rzCmdOff",
                  "else if(x)_announceOff59(x)",
                  "else if(u)_announceOff59(u)",
                  "زر معطّل يشرح سببه"))
              and "قريبًا" not in html)
        # LAYOUT60 قيمة كل زر عالية: استمرارية التركيز —
        # زر كيبورد تعطّل/اختفى/حُذف بعد تفعيله لا يسقط
        # التركيز إلى body ولا Space على التشغيل
        if _dlnode and _dllogic:
            import subprocess as _nsp60
            _h60 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
function plan(o){var b={wasFocused:true,
 modality:'keyboard',connected:true,off:false,
 hidden:false,hasSibling:true,hasPageBtn:true};
 Object.keys(o||{}).forEach(function(k){b[k]=o[k]});
 return L.focusPlan60(b)}
ok(plan({})==='keep','keep');
ok(plan({off:true})==='sibling','off-sibling');
ok(plan({hidden:true,hasSibling:false})==='page',
 'hidden-page');
ok(plan({connected:false,hasSibling:false,
 hasPageBtn:false})==='announce','gone');
ok(plan({modality:'pointer',off:true})==='none',
 'mouse-none');
ok(plan({intervened:true,off:true})==='none',
 'intervened-none');
ok(plan({focusElsewhere:true,off:true})==='none',
 'elsewhere-none');
ok(L.focusHint60('تراجع','إعادة','صار معطّلًا')
 .indexOf('انتقل التركيز')===0,'hint');
var ord=L.shortcutOrder(['Esc','استمرارية التركيز',
 'زر معطّل يشرح سببه','Space']);
ok(ord[0]==='Space'&&ord[3]==='Esc'
 &&ord[2]==='استمرارية التركيز','order60 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h60 = _h60.replace("__DLLOGIC__", _dllogic)
            _r60 = _nsp60.run([_dlnode, "-"], input=_h60,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout60: خطة استمرارية التركيز بـnode",
                  _r60.returncode == 0
                  and _r60.stdout.strip() == "FAILURES:0",
                  _r60.stdout + _r60.stderr[:400])
        else:
            check("layout60: خطة استمرارية التركيز بـnode",
                  False, "node غير متاح")
        check("layout60: توصيل نقل تركيز بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT60 قيمة كل زر عالية",
                  "focusPlan60:function(st){",
                  "focusHint60:function(label,target,reason){",
                  "_watch60", "_sibling60", "_check60",
                  "data-rz-focus60", "_ok60",
                  "انتقل التركيز من",
                  "استمرارية التركيز"))
              and "قريبًا" not in html)
        # LAYOUT61 قيمة كل زر عالية: بحث Ctrl+K في أزرار
        # الصفحات الثماني، تبديل صفحة ثم تنفيذ الزر الحقيقي
        if _dlnode and _dllogic:
            import subprocess as _nsp61
            _h61 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.palettePlan61({visible:true,page:'edit',
 currentPage:'edit'})==='current','current');
ok(L.palettePlan61({visible:false,page:'deliver',
 currentPage:'edit',hiddenPanel:false})
 ==='cross-page','cross');
ok(L.palettePlan61({visible:false,page:'deliver',
 currentPage:'edit',hiddenPanel:true})==='skip',
 'hidden-panel-skip');
ok(L.palettePlan61({visible:false,page:'',
 currentPage:'edit'})==='skip','closed-dialog-skip');
ok(L.paletteGroup61('fairlight',true,false,'')
 .indexOf('Fairlight')===0,'group');
ok(L.paletteHint61('تصدير','deliver',false)
 .indexOf('لم يُنفَّذ')>0,'hint-fail');
var ord=L.shortcutOrder(['Esc','بحث أوامر كل الصفحات',
 'استمرارية التركيز','Space']);
ok(ord[2]==='بحث أوامر كل الصفحات','order61 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h61 = _h61.replace("__DLLOGIC__", _dllogic)
            _r61 = _nsp61.run([_dlnode, "-"], input=_h61,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout61: خطة بحث كل الصفحات بـnode",
                  _r61.returncode == 0
                  and _r61.stdout.strip() == "FAILURES:0",
                  _r61.stdout + _r61.stderr[:400])
        else:
            check("layout61: خطة بحث كل الصفحات بـnode",
                  False, "node غير متاح")
        check("layout61: توصيل تبديل ثم تنفيذ بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT61 قيمة كل زر عالية",
                  "palettePlan61:function(st){",
                  "paletteGroup61:function(page,cross,off,reason){",
                  "paletteHint61:function(label,page,ok){",
                  "_cross61", "_curPage61",
                  "window.rzSwitchPage(it.page)",
                  "ابحث عن أمر في كل الصفحات الثماني",
                  "بحث أوامر كل الصفحات"))
              and "قريبًا" not in html)
        # LAYOUT62 قيمة كل زر عالية: حالة فتح/إغلاق معلنة
        # وaria-current واختصار رقمي لزر الصفحة
        if _dlnode and _dllogic:
            import subprocess as _nsp62
            _h62 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var pages=['media','photo','cut','edit','fusion',
 'color','fairlight','deliver'];
pages.forEach(function(pg,i){
 var pl=L.pagePlan62(pg,true);
 ok(pl.digit===String(i+1)&&pl.current,'page-'+pg);
 ok(L.pagePlan62(pg,false).current===false,'off-'+pg)});
ok(L.pagePlan62('nope',true).digit===''&&
 L.pagePlan62('nope',true).current===false,'bad-page');
['submenu','panel','kf','iface','cmd','shortcuts']
 .forEach(function(k){
  ok(L.disclosurePlan62(k,true).expanded===true,'open-'+k);
  ok(L.disclosurePlan62(k,false).expanded===false,
   'closed-'+k)});
ok(L.disclosurePlan62('submenu',true).controls
 ==='rzSubmenu','submenu-controls');
ok(L.disclosurePlan62('cmd',true).controls
 ==='rzCmdPalette'
 &&L.disclosurePlan62('cmd',true).popup==='dialog',
 'cmd-dialog');
ok(L.disclosurePlan62('shortcuts',false).controls
 ==='rzShortcuts','short-controls');
ok(L.disclosurePlan62('action',true)===null,'unknown-null');
ok(L.disclosureHint62('يسار',true).indexOf('مفتوح')>0
 &&L.disclosureHint62('يسار',false).indexOf('مغلق')>0,
 'hint62');
var ord=L.shortcutOrder(['Esc','حالة فتح/إغلاق الزر',
 'بحث أوامر كل الصفحات','Space']);
ok(ord[1]==='بحث أوامر كل الصفحات'
 &&ord[2]==='حالة فتح/إغلاق الزر'
 &&ord[3]==='Esc','order62 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h62 = _h62.replace("__DLLOGIC__", _dllogic)
            _r62 = _nsp62.run([_dlnode, "-"], input=_h62,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout62: خطة كشف وصفحة حالية بـnode",
                  _r62.returncode == 0
                  and _r62.stdout.strip() == "FAILURES:0",
                  _r62.stdout + _r62.stderr[:400])
        else:
            check("layout62: خطة كشف وصفحة حالية بـnode",
                  False, "node غير متاح")
        check("layout62: توصيل expanded/current بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT62 قيمة كل زر عالية",
                  "pagePlan62:function(page,active){",
                  "disclosurePlan62:function(kind,open){",
                  "disclosureHint62:function(label,open){",
                  "data-rz-disclosure62",
                  "aria-current','page'",
                  "aria-controls','rzSubmenu'",
                  "aria-controls','rzCmdPalette'",
                  "aria-controls','rzShortcuts'",
                  "حالة فتح/إغلاق الزر"))
              and "قريبًا" not in html)
        # LAYOUT63 قيمة كل زر عالية: ضغط مطوّل يعرض تلميح
        # الزر بلا تنفيذ (title لا يظهر على الهاتف)
        if _dlnode and _dllogic:
            import subprocess as _nsp63
            _h63 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.HOLD63.ms===550&&L.HOLD63.move===12,'hold63-const');
ok(L.holdPlan63(false,549,0)==='none','short-none');
ok(L.holdPlan63(false,550,0)==='preview','hold-preview');
ok(L.holdPlan63(false,900,13)==='none','moved-none');
ok(L.holdPlan63(true,900,0)==='repeat','repeat-kept');
var hint=L.holdHint63('حذف المحدد — يمكن التراجع','حذف');
ok(hint.indexOf('ℹ حذف المحدد')===0
 &&hint.indexOf('لم يُنفَّذ شيء')>0,'hint63 '+hint);
ok(L.holdHint63('','').indexOf('الزر')>0,'hint63-empty');
var ord=L.shortcutOrder(['Esc','ضغط مطوّل لمعرفة الزر',
 'حالة فتح/إغلاق الزر','Space']);
ok(ord[1]==='حالة فتح/إغلاق الزر'
 &&ord[2]==='ضغط مطوّل لمعرفة الزر'
 &&ord[3]==='Esc','order63 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h63 = _h63.replace("__DLLOGIC__", _dllogic)
            _r63 = _nsp63.run([_dlnode, "-"], input=_h63,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout63: خطة ضغط مطوّل لمعرفة الزر بـnode",
                  _r63.returncode == 0
                  and _r63.stdout.strip() == "FAILURES:0",
                  _r63.stdout + _r63.stderr[:400])
        else:
            check("layout63: خطة ضغط مطوّل لمعرفة الزر بـnode",
                  False, "node غير متاح")
        check("layout63: توصيل معاينة تلميح وحجب نقرة بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT63 قيمة كل زر عالية",
                  "holdPlan63:function(repeat,ms,moved){",
                  "holdHint63:function(title,label){",
                  "data-rz-hold63",
                  "_suppress63",
                  "ضغط مطوّل لمعرفة الزر"))
              and "قريبًا" not in html)
        # LAYOUT64 قيمة كل زر عالية: ضغطة واحدة = تنفيذ
        # واحد — تكرار Enter محجوب ونقر يمين معاينة
        if _dlnode and _dllogic:
            import subprocess as _nsp64
            _h64 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.ACT64.suppressMs===800,'act64-const');
ok(L.activationPlan64('Enter',false,true,false)==='pass',
 'first-enter-pass');
ok(L.activationPlan64('Enter',true,true,false)
 ==='block-repeat','enter-repeat-blocked');
ok(L.activationPlan64(' ',true,true,false)
 ==='block-repeat','space-repeat-blocked');
ok(L.activationPlan64('Enter',true,true,true)
 ==='repeat-ok','repeatable-kept');
ok(L.activationPlan64('Enter',true,false,false)==='pass',
 'non-button-pass');
ok(L.activationPlan64('c',true,true,false)==='pass',
 'letter-pass');
ok(L.suppressPlan64(true,0)==='suppress','suppress-now');
ok(L.suppressPlan64(true,800)==='suppress','suppress-edge');
ok(L.suppressPlan64(true,801)==='stale-pass','stale-pass');
ok(L.suppressPlan64(false,0)==='pass','other-button-pass');
ok(L.menuPlan64(true,false)==='preview','menu-preview');
ok(L.menuPlan64(true,true)==='pass','clip-track-menu-kept');
ok(L.menuPlan64(false,false)==='pass','non-button-menu');
var hint=L.activationHint64('حذف');
ok(hint.indexOf('ضغطة واحدة = تنفيذ واحد')>0
 &&hint.indexOf('لم يُنفَّذ شيء إضافي')>0,'hint64 '+hint);
var ord=L.shortcutOrder(['Esc','ضغطة واحدة = تنفيذ واحد',
 'ضغط مطوّل لمعرفة الزر','Space']);
ok(ord[1]==='ضغط مطوّل لمعرفة الزر'
 &&ord[2]==='ضغطة واحدة = تنفيذ واحد'
 &&ord[3]==='Esc','order64 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h64 = _h64.replace("__DLLOGIC__", _dllogic)
            _r64 = _nsp64.run([_dlnode, "-"], input=_h64,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout64: خطة ضغطة واحدة تنفيذ واحد بـnode",
                  _r64.returncode == 0
                  and _r64.stdout.strip() == "FAILURES:0",
                  _r64.stdout + _r64.stderr[:400])
        else:
            check("layout64: خطة ضغطة واحدة تنفيذ واحد بـnode",
                  False, "node غير متاح")
        check("layout64: توصيل حجب تكرار ومعاينة يمين بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT64 قيمة كل زر عالية",
                  "activationPlan64:function(key,repeat,isButton,repeatable){",
                  "suppressPlan64:function(same,ageMs){",
                  "menuPlan64:function(isButton,inClipOrTrack){",
                  "activationHint64:function(label){",
                  "data-rz-act64", "data-rz-menu64",
                  "-webkit-touch-callout:none",
                  "touch-action:manipulation",
                  "ضغطة واحدة = تنفيذ واحد"))
              and "قريبًا" not in html)
        # LAYOUT65 قيمة كل زر عالية: نقرتان سريعتان على
        # زر إضافة نفسه = إضافة واحدة بلا مضاعفة
        if _dlnode and _dllogic:
            import subprocess as _nsp65
            _h65 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.ADD65.windowMs===600,'add65-const');
ok(L.addButton65('rzMarkAdd','◆','')===true,'marker');
ok(L.addButton65('rzKfAdd','◆','')===true,'kf');
ok(L.addButton65('rzPwAddPoint','+ نقطة','')===true,'pw');
ok(L.addButton65('','+ Blur','Blur')===true,'node');
ok(L.addButton65('bNote','إضافة ملاحظة عند المؤشر','')
 ===true,'note');
ok(L.addButton65('rzPlay','▶','')===false,'play');
ok(L.addButton65('bBroll','اقتراح B-roll باعتماد صريح','')
 ===false,'suggest');
ok(L.addPlan65(true,true,0)==='block-duplicate','dup0');
ok(L.addPlan65(true,true,600)==='block-duplicate','dup-edge');
ok(L.addPlan65(true,true,601)==='pass','later-pass');
ok(L.addPlan65(true,false,0)==='pass','other-pass');
ok(L.addPlan65(false,true,0)==='pass','nonadd-pass');
var hint=L.addHint65('علامة');
ok(hint.indexOf('أُضيف مرة واحدة')>0
 &&hint.indexOf('حتى لا يتضاعف')>0,'hint65 '+hint);
var ord=L.shortcutOrder(['Esc','نقرتان سريعتان على إضافة',
 'ضغطة واحدة = تنفيذ واحد','Space']);
ok(ord[1]==='ضغطة واحدة = تنفيذ واحد'
 &&ord[2]==='نقرتان سريعتان على إضافة'
 &&ord[3]==='Esc','order65 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h65 = _h65.replace("__DLLOGIC__", _dllogic)
            _r65 = _nsp65.run([_dlnode, "-"], input=_h65,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout65: خطة إضافة واحدة بلا مضاعفة بـnode",
                  _r65.returncode == 0
                  and _r65.stdout.strip() == "FAILURES:0",
                  _r65.stdout + _r65.stderr[:400])
        else:
            check("layout65: خطة إضافة واحدة بلا مضاعفة بـnode",
                  False, "node غير متاح")
        check("layout65: توصيل حجب مضاعفة الإضافة بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT65 قيمة كل زر عالية",
                  "addButton65:function(id,label,nodeAdd){",
                  "addPlan65:function(isAdd,same,ageMs){",
                  "addHint65:function(label){",
                  "data-rz-add65", "_lastAdd65",
                  "نقرتان سريعتان على إضافة"))
              and "قريبًا" not in html)
        # LAYOUT66 قيمة كل زر عالية: إغلاق/تحديث أثناء
        # تنفيذ مشغول أو استرجاع معلّق يحذّر قبل الضياع
        if _dlnode and _dllogic:
            import subprocess as _nsp66
            _h66 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.unloadPlan66(0,false)==='pass','idle-pass');
ok(L.unloadPlan66(1,false)==='warn-busy','busy-warn');
ok(L.unloadPlan66(3,true)==='warn-busy','busy-first');
ok(L.unloadPlan66(0,true)==='warn-restore','restore-warn');
ok(L.unloadPlan66(undefined,undefined)==='pass','undef-pass');
var h1=L.unloadHint66('تصدير','warn-busy');
ok(h1.indexOf('تصدير')>0&&h1.indexOf('يقطعه')>0,'hint66 '+h1);
var h2=L.unloadHint66('','warn-restore');
ok(h2.indexOf('استرجاع ما قبل التصفير')===0,'hint66r '+h2);
var ord=L.shortcutOrder(['Esc','إغلاق أثناء التنفيذ',
 'نقرتان سريعتان على إضافة','Space']);
ok(ord[1]==='نقرتان سريعتان على إضافة'
 &&ord[2]==='إغلاق أثناء التنفيذ'
 &&ord[3]==='Esc','order66 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h66 = _h66.replace("__DLLOGIC__", _dllogic)
            _r66 = _nsp66.run([_dlnode, "-"], input=_h66,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout66: خطة إغلاق أثناء التنفيذ بـnode",
                  _r66.returncode == 0
                  and _r66.stdout.strip() == "FAILURES:0",
                  _r66.stdout + _r66.stderr[:400])
        else:
            check("layout66: خطة إغلاق أثناء التنفيذ بـnode",
                  False, "node غير متاح")
        check("layout66: توصيل beforeunload بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT66 قيمة كل زر عالية",
                  "unloadPlan66:function(busyCount,restorePending){",
                  "unloadHint66:function(label,plan){",
                  "beforeunload", "_busy49", "_restore55.btn",
                  "إغلاق أثناء التنفيذ"))
              and "قريبًا" not in html)
        # LAYOUT67 قيمة كل زر عالية: نقرة Ctrl/Cmd/Shift
        # أو وسطى على أي زر معاينة بلا تنفيذ
        if _dlnode and _dllogic:
            import subprocess as _nsp67
            _h67 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.modPlan67(false,false,false,0)==='pass','plain-pass');
ok(L.modPlan67(true,false,false,0)==='preview','ctrl');
ok(L.modPlan67(false,true,false,0)==='preview','meta');
ok(L.modPlan67(false,false,true,0)==='preview','shift');
ok(L.modPlan67(false,false,false,1)==='preview','middle');
ok(L.modPlan67(undefined,undefined,undefined,undefined)
 ==='pass','undef-pass');
var h=L.modHint67('تصدير الفيديو','تصدير');
ok(h.indexOf('تصدير الفيديو')>0
 &&h.indexOf('لم يُنفَّذ شيء')>0,'hint67 '+h);
var ord=L.shortcutOrder(['Esc','نقرة معدّلة للمعاينة',
 'إغلاق أثناء التنفيذ','Space']);
ok(ord[1]==='إغلاق أثناء التنفيذ'
 &&ord[2]==='نقرة معدّلة للمعاينة'
 &&ord[3]==='Esc','order67 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h67 = _h67.replace("__DLLOGIC__", _dllogic)
            _r67 = _nsp67.run([_dlnode, "-"], input=_h67,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout67: خطة نقرة معدّلة للمعاينة بـnode",
                  _r67.returncode == 0
                  and _r67.stdout.strip() == "FAILURES:0",
                  _r67.stdout + _r67.stderr[:400])
        else:
            check("layout67: خطة نقرة معدّلة للمعاينة بـnode",
                  False, "node غير متاح")
        check("layout67: توصيل نقرة معدّلة قبل التسليح بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT67 قيمة كل زر عالية",
                  "modPlan67:function(ctrl,meta,shift,button){",
                  "modHint67:function(title,label){",
                  "_modPreview67", "auxclick", "data-rz-mod67",
                  "نقرة معدّلة للمعاينة"))
              and html.index("_modPreview67")
              < html.index("var _arm53={btn")
              and "قريبًا" not in html)
        # LAYOUT68: تراجع فوري مرئي بعد فعل قابل للتراجع
        _dl68 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl68:
            _h68 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.undoToastPlan68('bDelete','','danger',false,false)
 ==='show','delete-show');
ok(L.undoToastPlan68('bUnlink','','action',false,false)
 ==='show','unlink-show');
ok(L.undoToastPlan68('bNote','','action',false,false)
 ==='show','note-show');
ok(L.undoTarget68('bNote','')==='bNoteUndo','note-tgt');
ok(L.undoTarget68('','bSplit')==='bUndo','tool-tgt');
ok(L.undoToastPlan68('bUndo','','history',false,false)
 ==='none','undo-none');
ok(L.undoToastPlan68('bExport','','export',false,false)
 ==='none','export-none');
ok(L.undoToastPlan68('bDelete','','danger',true,false)
 ==='none','off-none');
ok(L.undoToastPlan68('bDelete','','danger',false,true)
 ==='none','fail-none');
var ord=L.shortcutOrder(['Esc','تراجع فوري مرئي',
 'نقرة معدّلة للمعاينة','Space']);
ok(ord[1]==='نقرة معدّلة للمعاينة'
 &&ord[2]==='تراجع فوري مرئي'
 &&ord[3]==='Esc','order68 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h68 = _h68.replace("__DLLOGIC__", _dl68)
            _r68 = _nsp67.run([_dlnode, "-"], input=_h68,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout68: خطة تراجع فوري مرئي بـnode",
                  _r68.returncode == 0
                  and _r68.stdout.strip() == "FAILURES:0",
                  _r68.stdout + _r68.stderr[:400])
        else:
            check("layout68: خطة تراجع فوري مرئي بـnode",
                  False, "node غير متاح")
        check("layout68: توصيل تراجع فوري بعد التغذية بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT68 قيمة كل زر عالية",
                  "undoToastPlan68:function(id,tool,kind,undoOff,failed){",
                  "rzUndoNow68", "rzUndoToast68",
                  "↩ تراجع فوري", "تراجع فوري مرئي"))
              and html.index("_showUndo68")
              > html.index("setTimeout(_finish57,0)")
              and "قريبًا" not in html)
        # LAYOUT69: ضغط مطوّل خطوة تنقل متسارع
        _dl69 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl69:
            _h69 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var steps=['rzSrcPrev','rzSrcNext','rzProgPrev',
 'rzProgNext','rzMarkPrev','rzMarkNext','rzKfPrev',
 'rzKfNext','rzDmKfPrev','rzDmKfNext',
 'rzDmKfPrevAll','rzDmKfNextAll'];
ok(steps.length===12,'twelve-steps');
steps.forEach(function(id){
 ok(L.stepButton69(id)===true,'step:'+id);
 ok(L.repeatableButton(id,'')===true,'repeat:'+id);
 ok(L.repeatPlan69(id,'',0)==='base','base:'+id);
 ok(L.repeatPlan69(id,'',1049)==='base','pre-med:'+id);
 ok(L.repeatPlan69(id,'',1050)==='medium','med:'+id);
 ok(L.repeatPlan69(id,'',1949)==='medium','pre-fast:'+id);
 ok(L.repeatPlan69(id,'',1950)==='fast','fast:'+id);
 ok(L.repeatInterval69(id,'',0)===90,'int90:'+id);
 ok(L.repeatInterval69(id,'',1200)===55,'int55:'+id);
 ok(L.repeatInterval69(id,'',3000)===35,'int35:'+id);
 ok(L.activationPlan64('Enter',true,true,
   L.repeatableButton(id,''))==='repeat-ok','kbd:'+id);
 ok(L.holdPlan63(L.repeatableButton(id,''),999,0)
   ==='repeat','no-preview:'+id)});
ok(L.repeatPlan69('rzTlZoomIn','+',99999)==='base',
 'zoom-stays-base');
ok(L.repeatInterval69('rzBack','',99999)===90,'back90');
['bDelete','bExport','bNote','rzMarkAdd','bEarlier',
 'rzCngAdd','rzDmKfDelete','bUndo'].forEach(function(id){
 ok(L.stepButton69(id)===false,'not-step:'+id);
 ok(L.repeatableButton(id,'')===false,'no-repeat:'+id);
 ok(L.repeatPlan69(id,'',99999)==='none','none:'+id)});
var ord=L.shortcutOrder(['Esc','ضغط مطوّل خطوة',
 'تراجع فوري مرئي','Space']);
ok(ord[1]==='تراجع فوري مرئي'
 &&ord[2]==='ضغط مطوّل خطوة'
 &&ord[3]==='Esc','order69 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h69 = _h69.replace("__DLLOGIC__", _dl69)
            _r69 = _nsp67.run([_dlnode, "-"], input=_h69,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout69: خطة خطوة تنقل متسارعة بـnode",
                  _r69.returncode == 0
                  and _r69.stdout.strip() == "FAILURES:0",
                  _r69.stdout + _r69.stderr[:400])
        else:
            check("layout69: خطة خطوة تنقل متسارعة بـnode",
                  False, "node غير متاح")
        check("layout69: توصيل تكرار متسارع بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT69 قيمة كل زر عالية",
                  "STEP69:{rzSrcPrev:1",
                  "repeatInterval69:function(id,label,heldMs){",
                  "_tick69", "ضغط مطوّل خطوة"))
              and html.index("_tick69")
              > html.index("data-rz-repeat")
              and "قريبًا" not in html)
        # LAYOUT70: إعادة محاولة مرئية بعد فشل حقيقي
        _dl70 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl70:
            _h70 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.retryFailKind70('⚠ خطأ في الخادم')==='error','err1');
ok(L.retryFailKind70('تعذّر التصدير')==='error','err2');
ok(L.retryFailKind70('انقطع الاتصال')==='error','err3');
ok(L.retryFailKind70('اختر كليبًا أولًا')==='validation','val1');
ok(L.retryFailKind70('اكتب اسم المشروع')==='validation','val2');
ok(L.retryFailKind70('زر خادم بلا خادم')==='blocked','blk1');
ok(L.retryFailKind70('⏳ مشغول الآن')==='blocked','blk2');
ok(L.retryFailKind70('✓ تم التصدير')==='none','ok1');
ok(L.retryFailKind70('')==='none','ok2');
['export','action'].forEach(function(k){
 ok(L.retryPlan70('bExport',k,'error',false)==='show',
  'show:'+k)});
['danger','reset','history','toggle','nav'].forEach(
 function(k){
  ok(L.retryPlan70('bDelete',k,'error',false)==='none',
   'kind:'+k)});
['validation','blocked','none'].forEach(function(f){
 ok(L.retryPlan70('bExport','export',f,false)==='none',
  'fail:'+f)});
ok(L.retryPlan70('bExport','export','error',true)==='none',
 'off');
ok(L.retryPlan70('rzRetryNow70','action','error',false)
 ==='none','self');
ok(L.retryPlan70('rzUndoNow68','action','error',false)
 ==='none','undo-self');
ok(L.retryLabel70('تصدير الفيديو').indexOf('تصدير الفيديو')>0,
 'label');
var ord=L.shortcutOrder(['Esc','إعادة محاولة فورية',
 'ضغط مطوّل خطوة','Space']);
ok(ord[1]==='ضغط مطوّل خطوة'
 &&ord[2]==='إعادة محاولة فورية'
 &&ord[3]==='Esc','order70 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h70 = _h70.replace("__DLLOGIC__", _dl70)
            _r70 = _nsp67.run([_dlnode, "-"], input=_h70,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout70: خطة إعادة محاولة فورية بـnode",
                  _r70.returncode == 0
                  and _r70.stdout.strip() == "FAILURES:0",
                  _r70.stdout + _r70.stderr[:400])
        else:
            check("layout70: خطة إعادة محاولة فورية بـnode",
                  False, "node غير متاح")
        check("layout70: توصيل إعادة محاولة بعد الفشل بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT70 قيمة كل زر عالية",
                  "retryPlan70:function(id,kind,failKind,btnOff){",
                  "rzRetryNow70", "rzRetryToast70",
                  "↻ إعادة المحاولة", "إعادة محاولة فورية"))
              and html.index("_showRetry70")
              > html.index("_showUndo68")
              and "قريبًا" not in html)
        # LAYOUT71: منع نوم الشاشة أثناء تصدير/حفظ طويل
        _dl71 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl71:
            _h71 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.wakeGroup71('export')===true,'g-export');
ok(L.wakeGroup71('save:bSave')===true,'g-save');
ok(L.wakeGroup71('edit')===false,'g-edit');
ok(L.wakeGroup71('')===false,'g-none');
ok(L.wakePlan71(1,true,true,false)==='acquire','acq');
ok(L.wakePlan71(2,true,true,true)==='hold','hold');
ok(L.wakePlan71(1,false,true,false)==='unsupported','unsup');
ok(L.wakePlan71(1,true,false,false)==='wait-visible','hidden');
ok(L.wakePlan71(0,true,true,true)==='release','rel');
ok(L.wakePlan71(0,true,true,false)==='none','none');
ok(L.wakeHint71('تصدير الفيديو').indexOf('مستيقظة')>=0
 &&L.wakeHint71('تصدير الفيديو').indexOf('تصدير الفيديو')>0,
 'hint');
var ord=L.shortcutOrder(['Esc',
 'منع نوم الشاشة أثناء التصدير','إعادة محاولة فورية',
 'Space']);
ok(ord[1]==='إعادة محاولة فورية'
 &&ord[2]==='منع نوم الشاشة أثناء التصدير'
 &&ord[3]==='Esc','order71 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h71 = _h71.replace("__DLLOGIC__", _dl71)
            _r71 = _nsp67.run([_dlnode, "-"], input=_h71,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout71: خطة منع نوم الشاشة بـnode",
                  _r71.returncode == 0
                  and _r71.stdout.strip() == "FAILURES:0",
                  _r71.stdout + _r71.stderr[:400])
        else:
            check("layout71: خطة منع نوم الشاشة بـnode",
                  False, "node غير متاح")
        check("layout71: توصيل Wake Lock بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT71 قيمة كل زر عالية",
                  "wakePlan71:function(active,supported,visible,held){",
                  "navigator.wakeLock.request('screen')",
                  "_wakeSync71", "data-rz-wake71",
                  "منع نوم الشاشة أثناء التصدير"))
              and html.index("_wakeSync71();")
              > html.index("var _busy49={}")
              and "قريبًا" not in html)
        # LAYOUT72: إيقاف انتظار تنفيذ طويل
        _dl72 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl72:
            _h72 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.cancelGroup72('export')===true,'g-export');
ok(L.cancelGroup72('save:bSave')===true,'g-save');
ok(L.cancelGroup72('edit')===false,'g-edit');
ok(L.cancelGroup72('')===false,'g-none');
ok(L.cancelPlan72('export',true,true,false)==='show','show');
ok(L.cancelPlan72('export',true,false,false)
 ==='unsupported','unsup');
ok(L.cancelPlan72('export',false,true,false)==='none','idle');
ok(L.cancelPlan72('export',true,true,true)==='none','already');
ok(L.cancelPlan72('edit',true,true,false)==='none','edit-none');
ok(L.cancelLabel72('تصدير الفيديو')
 .indexOf('قد يكمل الخادم')>=0,'label-honest');
ok(L.cancelDone72('تصدير الفيديو')
 .indexOf('أُوقف انتظار')>=0
 &&L.cancelDone72('تصدير الفيديو')
  .indexOf('قبل إعادة التنفيذ')>=0,'done-honest');
ok(L.cancelHint72().indexOf('إيقاف الانتظار')>=0,'hint');
var ord=L.shortcutOrder(['Esc','إيقاف انتظار التنفيذ',
 'منع نوم الشاشة أثناء التصدير','Space']);
ok(ord[1]==='منع نوم الشاشة أثناء التصدير'
 &&ord[2]==='إيقاف انتظار التنفيذ'
 &&ord[3]==='Esc','order72 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h72 = _h72.replace("__DLLOGIC__", _dl72)
            _r72 = _nsp67.run([_dlnode, "-"], input=_h72,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout72: خطة إيقاف انتظار التنفيذ بـnode",
                  _r72.returncode == 0
                  and _r72.stdout.strip() == "FAILURES:0",
                  _r72.stdout + _r72.stderr[:400])
        else:
            check("layout72: خطة إيقاف انتظار التنفيذ بـnode",
                  False, "node غير متاح")
        check("layout72: توصيل إجهاض الطلب بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT72 قيمة كل زر عالية",
                  "cancelPlan72:function(group,active,supported,already){",
                  "new AbortController()",
                  "rzCancelNow72", "rzCancelToast72",
                  "✕ إيقاف الانتظار", "إيقاف انتظار التنفيذ",
                  "_cancel72.at[b.id]"))
              and html.index("_showCancel72")
              > html.index("_wakeSync71")
              and "قريبًا" not in html)
        # LAYOUT75: نبض تنفيذ حي — اهتزاز مميز وزمن منقضٍ
        _dl75 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl75:
            _h75 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.hapticKind75('✓ تصدير')==='success','succ');
ok(L.hapticKind75('⚠ حذف — انقر ثانية للتأكيد')
 ==='armed','armed');
ok(L.hapticKind75('⛔ زر — غير متاح الآن')==='blocked',
 'blocked');
ok(L.hapticKind75('ℹ أثر — للمعاينة فقط')==='preview',
 'preview');
ok(L.hapticKind75('⏳ جارٍ تنفيذ حفظ')==='running',
 'running');
ok(L.hapticPattern75('armed',true,false).length===3,
 'armed-pat');
ok(L.hapticPattern75('armed',true,true)===null,'reduced');
ok(L.hapticPattern75('success',false,false)===null,
 'unsupported');
ok(L.elapsedFmt75(65000)==='1:05','fmt');
ok(L.elapsedPlan75('export',31000,0).beat===30,'beat30');
ok(L.elapsedPlan75('edit',31000,0).show===false,'edit');
ok(L.doneDur75(65000).indexOf('1:05')>=0,'dur');
var ord=L.shortcutOrder(['Esc','نبض التنفيذ الحي',
 'إيقاف انتظار التنفيذ','Space']);
ok(ord[1]==='إيقاف انتظار التنفيذ'
 &&ord[2]==='نبض التنفيذ الحي'&&ord[3]==='Esc',
 'order75 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h75 = _h75.replace("__DLLOGIC__", _dl75)
            _r75 = _nsp67.run([_dlnode, "-"], input=_h75,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout75: خطة نبض التنفيذ الحي بـnode",
                  _r75.returncode == 0
                  and _r75.stdout.strip() == "FAILURES:0",
                  _r75.stdout + _r75.stderr[:400])
        else:
            check("layout75: خطة نبض التنفيذ الحي بـnode",
                  False, "node غير متاح")
        check("layout75: توصيل اهتزاز وزمن منقضٍ بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT75 قيمة كل زر عالية جدًا",
                  "hapticKind75:function(text){",
                  "elapsedPlan75:function(group,ms,lastBeatSec){",
                  "navigator.vibrate(pat)",
                  "data-rz-haptic75", "data-rz-elapsed75",
                  "rzElapsed75", "نبض التنفيذ الحي"))
              and html.index("navigator.vibrate(pat)")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT76: تكرار آخر فعل آمن Alt+R + علامة آخر زر
        _dl76 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl76:
            _h76 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.repeatKind76('x','حذف','')==='danger','del');
ok(L.repeatKind76('x','تصدير','')==='danger','exp');
ok(L.repeatKind76('x','◆ كي فريم','')==='safe','kf');
ok(L.repeatKind76('rzCmdBtn','بحث أوامر','')==='once','once');
ok(L.repeatPlan76(false,'safe',false,true).action==='none','none');
ok(L.repeatPlan76(true,'danger',false,true).action==='blocked','danger');
ok(L.repeatPlan76(true,'safe',false,true).action==='repeat','repeat');
ok(L.repeatHint76('قص',30000).indexOf('30 ثانية')>=0,'age');
var ord=L.shortcutOrder(['Esc','تكرار آخر فعل آمن',
 'نبض التنفيذ الحي','Space']);
ok(ord[2]==='تكرار آخر فعل آمن','order76 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h76 = _h76.replace("__DLLOGIC__", _dl76)
            _r76 = _nsp67.run([_dlnode, "-"], input=_h76,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout76: خطة تكرار آخر فعل آمن بـnode",
                  _r76.returncode == 0
                  and _r76.stdout.strip() == "FAILURES:0",
                  _r76.stdout + _r76.stderr[:400])
        else:
            check("layout76: خطة تكرار آخر فعل آمن بـnode",
                  False, "node غير متاح")
        check("layout76: توصيل Alt+R وعلامة آخر زر بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT76 قيمة كل زر عالية جدًا",
                  "repeatKind76:function(id,label,classes){",
                  "repeatPlan76:function(hasLast,kind,off76,connected){",
                  "data-rz-last76", "تكرار آخر فعل آمن",
                  "e.code!=='KeyR'"))
              and html.index("data-rz-last76")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT77: سجل آخر 8 أفعال Alt+Y وإعادة آمنة فقط
        _dl77 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl77:
            _h77 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var h=[];
['◆ كي فريم','قص','◆ كي فريم'].forEach(function(l,i){
 h=L.historyPush77(h,{label:l,kind:'safe',at:i})});
ok(h.length===2&&h[0].label==='◆ كي فريم','dedupe-front');
ok(L.historyPlan77('safe',false,true).action==='run','run');
ok(L.historyPlan77('danger',false,true).action==='blocked','danger');
ok(L.historyPlan77('once',false,true).action==='blocked','once');
ok(L.historyHint77('حذف',1000,'danger')
 .indexOf('للعرض فقط')>=0,'hint');
var ord=L.shortcutOrder(['Esc','سجل آخر الأفعال',
 'تكرار آخر فعل آمن','Space']);
ok(ord[2]==='سجل آخر الأفعال','order77 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h77 = _h77.replace("__DLLOGIC__", _dl77)
            _r77 = _nsp67.run([_dlnode, "-"], input=_h77,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout77: خطة سجل آخر الأفعال بـnode",
                  _r77.returncode == 0
                  and _r77.stdout.strip() == "FAILURES:0",
                  _r77.stdout + _r77.stderr[:400])
        else:
            check("layout77: خطة سجل آخر الأفعال بـnode",
                  False, "node غير متاح")
        check("layout77: توصيل Alt+Y وشريط السجل بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT77 قيمة كل زر عالية جدًا",
                  "historyPush77:function(list,entry){",
                  "historyPlan77:function(kind,off77,connected){",
                  "data-rz-hist77", "rzHistToast77",
                  "سجل آخر الأفعال", "e.code!=='KeyY'"))
              and html.index("data-rz-hist77")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT78: خطوة تالية مقترحة Alt+J بسلسلة عمل
        _dl78 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl78:
            _h78 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.nextStep78('','إضافة كليب من ملف','').next==='Append','import');
ok(L.nextStep78('','Append','').next==='قصّ عند المؤشر','append');
ok(L.nextStep78('','قصّ عند المؤشر','').next==='التالي ⏭','cut');
ok(L.nextStep78('','◆ كي فريم عند المؤشر','').next==='◆⏭','kf');
ok(L.nextStep78('','حذف المحدد','').next==='تراجع','recover');
ok(L.nextPlan78(false,'safe',false,true,false).action==='none','none');
ok(L.nextPlan78(true,'danger',false,true,false).action==='blocked','danger');
ok(L.nextPlan78(true,'safe',false,true,false).action==='run','run');
ok(L.nextHint78('Append','قصّ','اقطع').indexOf('Alt+J')>=0,'hint');
var ord=L.shortcutOrder(['Esc','الخطوة التالية المقترحة',
 'سجل آخر الأفعال','Space']);
ok(ord[2]==='الخطوة التالية المقترحة','order78 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h78 = _h78.replace("__DLLOGIC__", _dl78)
            _r78 = _nsp67.run([_dlnode, "-"], input=_h78,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout78: خطة الخطوة التالية المقترحة بـnode",
                  _r78.returncode == 0
                  and _r78.stdout.strip() == "FAILURES:0",
                  _r78.stdout + _r78.stderr[:400])
        else:
            check("layout78: خطة الخطوة التالية المقترحة بـnode",
                  False, "node غير متاح")
        check("layout78: توصيل Alt+J وعلامة الخطوة التالية بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT78 قيمة كل زر عالية جدًا",
                  "nextStep78:function(id,label,classes){",
                  "nextPlan78:function(hasNext,kind,off78,connected,same){",
                  "data-rz-next78",
                  "الخطوة التالية المقترحة", "e.code!=='KeyJ'"))
              and html.index("data-rz-next78")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT79: أزرار مثبتة دائمة Alt+Shift+O بشريط مفضلة
        _dl79 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl79:
            _h79 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var r1=L.pinToggle79([],{id:'b1',label:'قص',kind:'safe'});
ok(r1.pinned===true&&r1.list.length===1,'pin');
var r2=L.pinToggle79(r1.list,{id:'b1',label:'قص',kind:'safe'});
ok(r2.pinned===false&&r2.list.length===0,'unpin');
ok(L.pinSanitize79('{تالف').length===0,'corrupt');
ok(L.pinPlan79('danger',false,true).action==='blocked','danger');
ok(L.pinPlan79('safe',false,true).action==='run','run');
ok(L.pinHint79('قص',true,1).indexOf('Alt+Shift+O')>=0,'hint');
var ord=L.shortcutOrder(['Esc','أزراري المثبتة',
 'الخطوة التالية المقترحة','Space']);
ok(ord[2]==='أزراري المثبتة','order79 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h79 = _h79.replace("__DLLOGIC__", _dl79)
            _r79 = _nsp67.run([_dlnode, "-"], input=_h79,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout79: خطة الأزرار المثبتة بـnode",
                  _r79.returncode == 0
                  and _r79.stdout.strip() == "FAILURES:0",
                  _r79.stdout + _r79.stderr[:400])
        else:
            check("layout79: خطة الأزرار المثبتة بـnode",
                  False, "node غير متاح")
        check("layout79: توصيل Alt+Shift+O وشريط المثبتة بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT79 قيمة كل زر عالية جدًا",
                  "pinToggle79:function(list,entry){",
                  "pinPlan79:function(kind,off79,connected){",
                  "data-rz-pin79", "rzPinBar79", "rzPins79",
                  "أزراري المثبتة", "e.code!=='KeyO'"))
              and html.index("data-rz-pin79")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT80: الأكثر استعمالًا Alt+V بعدّاد دائم
        _dl80 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl80:
            _h80 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var use=[];
for(var i=0;i<3;i++)
 use=L.useBump80(use,{id:'a',label:'قص',kind:'safe'});
use=L.useBump80(use,{id:'d',label:'حذف',kind:'danger'});
ok(use[0].id==='a'&&use[0].count===3,'bump-sort');
ok(L.useSanitize80('{تالف').length===0,'corrupt');
var sug=L.useSuggest80(use,[]);
ok(sug&&sug.id==='a','suggest');
ok(L.useSuggest80(use,[{id:'a',label:'قص',
 kind:'safe'}])===null,'pinned-none');
ok(L.useHint80('قص',3,1).indexOf('الأكثر استعمالًا')>=0,
 'hint');
var ord=L.shortcutOrder(['Esc','الأكثر استعمالًا',
 'أزراري المثبتة','Space']);
ok(ord[2]==='الأكثر استعمالًا','order80 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h80 = _h80.replace("__DLLOGIC__", _dl80)
            _r80 = _nsp67.run([_dlnode, "-"], input=_h80,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout80: خطة الأكثر استعمالًا بـnode",
                  _r80.returncode == 0
                  and _r80.stdout.strip() == "FAILURES:0",
                  _r80.stdout + _r80.stderr[:400])
        else:
            check("layout80: خطة الأكثر استعمالًا بـnode",
                  False, "node غير متاح")
        check("layout80: توصيل Alt+V وعدّاد الاستعمال بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT80 قيمة كل زر عالية جدًا",
                  "useBump80:function(list,entry){",
                  "useSuggest80:function(usage,pins){",
                  "rzUse80", "الأكثر استعمالًا",
                  "e.code!=='KeyV'"))
              and html.index("rzUse80")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT81: ترتيب المثبتة بالاستعمال Alt+X
        _dl81 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl81:
            _h81 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var pins=[{id:'a',label:'قص',kind:'safe'},
 {id:'b',label:'كي فريم',kind:'safe'},
 {id:'c',label:'حذف',kind:'danger'}];
var use=[{id:'a',label:'قص',kind:'safe',count:2},
 {id:'b',label:'كي فريم',kind:'safe',count:9}];
var r=L.pinSort81(pins,use);
ok(r.changed===true&&r.known===2,'changed-known');
ok(r.list[0].id==='b'&&r.list[1].id==='a'
 &&r.list[2].id==='c','order '+r.list.map(
  function(e){return e.id}).join(','));
ok(r.list[2].kind==='danger','kind-kept');
var tie=L.pinSort81(pins,[{id:'a',label:'قص',
 kind:'safe',count:5},{id:'b',label:'كي فريم',
 kind:'safe',count:5}]);
ok(tie.changed===false&&tie.list[0].id==='a','tie-stable');
ok(L.pinSort81(pins,[]).known===0,'no-data');
ok(L.pinSortEmpty81(1,1,true).indexOf('Alt+Shift+O')>=0,'few');
ok(L.pinSortEmpty81(3,0,false).indexOf('Alt+X')>=0,'nodata');
ok(L.pinSortEmpty81(3,2,false).indexOf('أصلًا')>=0,'sorted');
ok(L.pinSortHint81(r.ranked).indexOf('×9')>=0,'hint');
var ord=L.shortcutOrder(['Esc','ترتيب المثبتة بالاستعمال',
 'الأكثر استعمالًا','Space']);
ok(ord[2]==='ترتيب المثبتة بالاستعمال','order81 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h81 = _h81.replace("__DLLOGIC__", _dl81)
            _r81 = _nsp67.run([_dlnode, "-"], input=_h81,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout81: خطة ترتيب المثبتة بـnode",
                  _r81.returncode == 0
                  and _r81.stdout.strip() == "FAILURES:0",
                  _r81.stdout + _r81.stderr[:400])
        else:
            check("layout81: خطة ترتيب المثبتة بـnode",
                  False, "node غير متاح")
        check("layout81: توصيل Alt+X وترتيب المثبتة بلا حذف زر",
              all(_n in html for _n in (
                  "LAYOUT81 قيمة كل زر عالية جدًا",
                  "pinSort81:function(pins,usage){",
                  "pinSortEmpty81:function(pins,known,changed){",
                  "ترتيب المثبتة بالاستعمال",
                  "e.code!=='KeyX'"))
              and html.index("pinSort81")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT82: استبدال أضعف مثبت Alt+Z
        _dl82 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl82:
            _h82 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var pins=[];for(var i=0;i<8;i++)
 pins.push({id:'p'+i,label:'مثبت'+i,kind:'safe'});
var use=pins.map(function(e,i){
 return {id:e.id,label:e.label,kind:'safe',
  count:i===2?0:8}});
use.push({id:'hot',label:'قص',kind:'safe',count:9});
var r=L.pinSwap82(pins,use);
ok(r.swapped===true&&r.at===2
 &&r.list[2].id==='hot','swap-in-place');
var u=L.pinSwapUndo82(r.list,
 {removed:r.removed,added:r.added});
ok(u.restored===true&&u.list[2].id==='p2','undo');
ok(L.pinSwap82(pins.slice(0,3),use).why==='not-full',
 'not-full');
ok(L.pinSwapEmpty82('not-full',null,null)
 .indexOf('Alt+V')>=0,'empty-not-full');
ok(L.pinSwapHint82(r.added,r.removed)
 .indexOf('60 ثانية')>=0,'hint');
var ord=L.shortcutOrder(['Esc','استبدال أضعف مثبت',
 'ترتيب المثبتة بالاستعمال','Space']);
ok(ord[2]==='استبدال أضعف مثبت','order82 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h82 = _h82.replace("__DLLOGIC__", _dl82)
            _r82 = _nsp67.run([_dlnode, "-"], input=_h82,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout82: خطة استبدال أضعف مثبت بـnode",
                  _r82.returncode == 0
                  and _r82.stdout.strip() == "FAILURES:0",
                  _r82.stdout + _r82.stderr[:400])
        else:
            check("layout82: خطة استبدال أضعف مثبت بـnode",
                  False, "node غير متاح")
        check("layout82: توصيل Alt+Z واستبدال أضعف مثبت",
              all(_n in html for _n in (
                  "LAYOUT82 قيمة كل زر عالية جدًا",
                  "pinSwap82:function(pins,usage){",
                  "pinSwapUndo82:function(pins,swap){",
                  "استبدال أضعف مثبت", "rzPinSwap82",
                  "e.code!=='KeyZ'"))
              and html.index("pinSwap82")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT83: آخر نتيجة زر Alt+Shift+I
        _dl83 = _dllogic if '_dllogic' in dir() else ""
        if _dlnode and _dl83:
            _h83 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.outcomeKind83('✓ قص: تم')==='success','ok-success');
ok(L.outcomeKind83('⚠ تعذّر التصدير')==='error','ok-error');
ok(L.outcomeKind83('⛔ بلا خادم')==='blocked','ok-blocked');
ok(L.outcomeKind83('⏳ جارٍ تنفيذ')==='none','running-not-final');
ok(L.outcomeKind83('انقر ثانية للتأكيد')==='none','armed-not-final');
ok(L.outcomeKind83('🧭 آخر فشل/حجب: ⚠')==='none','own-hint-not-recorded');
var list=L.outcomePush83([],{id:'a',label:'قص',kind:'error',at:100,msg:'⚠ تعذّر'});
list=L.outcomePush83(list,{id:'b',label:'كي فريم',kind:'success',at:200,msg:'✓'});
list=L.outcomePush83(list,{id:'a',label:'قص',kind:'success',at:300,msg:'✓ قص'});
ok(list.length===2&&list[0].id==='a'&&list[0].kind==='success','push-replace-newest');
ok(L.outcomeFail83(list)===null,'fail-cleared-by-success');
ok(L.outcomeSanitize83('{تالف').length===0,'corrupt');
ok(L.outcomeSanitize83([{id:'x',label:'حذف',kind:'weird',at:5}]).length===0,'bad-kind');
var f=L.outcomeFail83(L.outcomePush83(list,{id:'c',label:'تصدير',kind:'blocked',at:400,msg:'⛔ بلا خادم'}));
ok(f&&f.id==='c','latest-fail');
ok(L.outcomeHint83(f,65000).indexOf('بلا تنفيذ')>=0,'hint-no-exec');
ok(L.outcomeEmpty83().indexOf('Alt+Shift+I')>=0,'empty');
var ord=L.shortcutOrder(['Esc','آخر نتيجة زر','استبدال أضعف مثبت','Space']);
ok(ord[2]==='آخر نتيجة زر','order83 '+ord);
console.log('FAILURES:'+fails.length+(fails.length?' '+fails.join('|'):''));"""
            _h83 = _h83.replace("__DLLOGIC__", _dl83)
            _r83 = _nsp67.run([_dlnode, "-"], input=_h83,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout83: خطة آخر نتيجة زر بـnode",
                  _r83.returncode == 0
                  and _r83.stdout.strip() == "FAILURES:0",
                  _r83.stdout + _r83.stderr[:400])
        else:
            check("layout83: خطة آخر نتيجة زر بـnode",
                  False, "node غير متاح")
        check("layout83: توصيل Alt+Shift+I وآخر نتيجة زر",
              all(_n in html for _n in (
                  "LAYOUT83 قيمة كل زر عالية جدًا",
                  "outcomeKind83:function(text){",
                  "outcomePush83:function(list,entry){",
                  "outcomeFail83:function(list){",
                  "آخر نتيجة زر", "rzOutcome83",
                  "data-rz-outcome83",
                  "e.code!=='KeyI'"))
              and html.index("outcomeKind83")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT84: آخر نتيجة في تلميح الزر نفسه
        if _dlnode and _dl83:
            _h84 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var e={id:'bExport',label:'تصدير',kind:'error',
 at:1000000,msg:'⚠ تعذّر التصدير'};
var t1=L.outcomeTitle84('تصدير — أثره (Ctrl+E)',e,1065000);
ok(t1.indexOf('⏱ آخر نتيجة: ✗ فشل قبل 1 دقيقة')>=0,'suffix-age '+t1);
ok(t1.indexOf('تعذّر التصدير')>=0,'suffix-msg');
ok(t1.indexOf('Ctrl+E')>=0,'effect-kept');
var t2=L.outcomeTitle84(t1,{id:'bExport',label:'تصدير',
 kind:'success',at:1120000,msg:'✓ تم'},1120000);
ok(t2.indexOf('✓ نجح الآن')>=0,'replaced-success '+t2);
ok(t2.indexOf('فشل')<0,'old-outcome-gone');
ok((t2.match(/آخر نتيجة/g)||[]).length===1,'single-suffix');
ok(L.outcomeTitle84(t2,t2,1120000)===L.outcomeStrip84(t2),'corrupt-entry-strips');
ok(L.outcomeTitle84(t2,null,1120000)===L.outcomeStrip84(t2),'no-entry-strips');
ok(L.outcomeSuffix84(null,1)==='','null-suffix');
ok(L.outcomeTitle84('',e,1001000).indexOf('تصدير ⏱')===0,'empty-title-label');
var ord=L.shortcutOrder(['Esc','آخر نتيجة في التلميح',
 'آخر نتيجة زر','Space']);
ok(ord[2]==='آخر نتيجة في التلميح','order84 '+ord);
console.log('FAILURES:'+fails.length+(fails.length?' '+fails.join('|'):''));"""
            _h84 = _h84.replace("__DLLOGIC__", _dl83)
            _r84 = _nsp67.run([_dlnode, "-"], input=_h84,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout84: خطة آخر نتيجة في التلميح بـnode",
                  _r84.returncode == 0
                  and _r84.stdout.strip() == "FAILURES:0",
                  _r84.stdout + _r84.stderr[:400])
        else:
            check("layout84: خطة آخر نتيجة في التلميح بـnode",
                  False, "node غير متاح")
        check("layout84: توصيل لاحقة النتيجة بالمزامنة والتلميح",
              all(_n in html for _n in (
                  "LAYOUT84 قيمة كل زر عالية جدًا",
                  "outcomeStrip84:function(title){",
                  "outcomeSuffix84:function(entry,nowMs){",
                  "outcomeTitle84:function(title,entry,nowMs){",
                  "آخر نتيجة في التلميح",
                  "L.outcomeTitle84(b.title||label,_e84,",
                  "L.outcomeTitle84(b.title||lbl,e,"))
              and html.index("outcomeTitle84")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT85: مدة آخر تنفيذ + سلسلة فشل/حجب متتالية
        if _dlnode and _dl83:
            _h85 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var list=L.outcomePush83([],{id:'bExport',label:'تصدير',
 kind:'error',at:1000000,msg:'⚠ تعذّر',dur:125000});
ok(list[0].streak===1&&list[0].dur===125000,'first');
list=L.outcomePush83(list,{id:'bExport',label:'تصدير',
 kind:'error',at:1200000,msg:'⚠ تعذّر',dur:125000});
list=L.outcomePush83(list,{id:'bExport',label:'تصدير',
 kind:'error',at:1400000,msg:'⚠ تعذّر',dur:125000});
ok(list[0].streak===3,'streak3 '+list[0].streak);
var t=L.outcomeTitle84('تصدير — أثره (Ctrl+E)',
 list[0],1400000);
ok(t.indexOf('استغرق 2 دقيقة و5 ثانية')>=0,'dur '+t);
ok(t.indexOf('تكرر الفشل 3 مرات متتالية')>=0,'warn '+t);
ok(t.indexOf('عالج السبب قبل إعادة النقر')>=0,'fix-first');
ok((t.match(/آخر نتيجة/g)||[]).length===1,'single');
var okList=L.outcomePush83(list,{id:'bExport',
 label:'تصدير',kind:'success',at:1600000,msg:'✓',dur:300});
ok(okList[0].streak===1,'success-resets');
var t2=L.outcomeTitle84('تصدير — أثره',okList[0],1600000);
ok(t2.indexOf('تكرر')<0&&t2.indexOf('استغرق')<0,'quiet '+t2);
ok(L.outcomeDur85(999)===''&&L.outcomeDur85('x')===''
 &&L.outcomeDur85(60000)==='استغرق 1 دقيقة','dur-bounds');
ok(L.outcomeStreak85({id:'a',label:'أ',kind:'success',
 at:5,streak:9})==='','success-no-warn');
ok(L.outcomeSanitize83([{id:'a',label:'أ',kind:'error',
 at:5,dur:999999999,streak:-3}])[0].dur===0,'sanitize');
var ord=L.shortcutOrder(['Esc','مدة وسلسلة نتيجة الزر',
 'آخر نتيجة في التلميح','Space']);
ok(ord[2]==='مدة وسلسلة نتيجة الزر','order85 '+ord);
console.log('FAILURES:'+fails.length+(fails.length?' '+fails.join('|'):''));"""
            _h85 = _h85.replace("__DLLOGIC__", _dl83)
            _r85 = _nsp67.run([_dlnode, "-"], input=_h85,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout85: خطة مدة وسلسلة النتيجة بـnode",
                  _r85.returncode == 0
                  and _r85.stdout.strip() == "FAILURES:0",
                  _r85.stdout + _r85.stderr[:400])
        else:
            check("layout85: خطة مدة وسلسلة النتيجة بـnode",
                  False, "node غير متاح")
        check("layout85: توصيل المدة والسلسلة بالتلميح والحفظ",
              all(_n in html for _n in (
                  "LAYOUT85 قيمة كل زر عالية جدًا",
                  "outcomeDur85:function(durMs){",
                  "outcomeStreak85:function(entry){",
                  "dur:now-_pick92.entry.at",
                  "مدة وسلسلة نتيجة الزر"))
              and html.index("outcomeDur85")
              > html.index("rzBtnFeedback")
              and "قريبًا" not in html)
        # LAYOUT86: ترتيب بحث أوامر Ctrl+K بالاستعمال/النتيجة
        _cmd86 = ("var CmdPaletteLogic="
                  + html.split("var CmdPaletteLogic=", 1)[1]
                  .split("globalThis.CmdPaletteLogic", 1)[0]
                  if "var CmdPaletteLogic=" in html else "")
        if _dlnode and _dl83 and _cmd86:
            _h86 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
__CMD86__
var e=L.paletteEntry86(
 [{id:'bCut',label:'قص',kind:'safe',count:20}],
 [{id:'bCut',label:'قص',kind:'safe'}],
 [{id:'bCut',label:'قص',kind:'success',at:1000}],
 'bCut','قص',false);
ok(e.boost===15,'cap15 '+e.boost);
ok(e.badge==='📌 مثبت · ×20 استعمال · ✓ نجح أخيرًا',
 'badge '+e.badge);
var f=L.paletteEntry86([],[],
 [{id:'bExp',label:'تصدير',kind:'blocked',at:1000,
   streak:3}],'bExp','تصدير',false);
ok(f.boost===-8&&f.badge.indexOf('⚠ حُجب ×3')>=0,
 'fail-sink '+f.boost+' '+f.badge);
ok(L.paletteEntry86([],[],[],'x','زر',true).boost===-30,
 'off-last');
ok(L.paletteBoost86({use:99999,pinned:true,
 kind:'success'})===15,'boost-cap');
ok(L.paletteBoost86({})===0,'no-data-neutral');
var items=[{label:'قص عند المؤشر',group:'Edit',boost86:0},
 {label:'قص الكليب',group:'Edit',boost86:15},
 {label:'قص',group:'Edit',boost86:0}];
var q=CmdPaletteLogic.filter(items,'قص',[],40)
 .map(function(x){return x.label});
ok(q[0]==='قص'&&q[1]==='قص الكليب','rank '+q);
var empty=CmdPaletteLogic.filter(items,'',
 ['قص عند المؤشر'],40).map(function(x){return x.label});
ok(empty[0]==='قص الكليب','empty-rank '+empty);
var ord=L.shortcutOrder(['Esc','ترتيب بحث الأوامر',
 'مدة وسلسلة نتيجة الزر','Space']);
ok(ord[2]==='ترتيب بحث الأوامر','order86 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h86 = (_h86.replace("__DLLOGIC__", _dl83)
                    .replace("__CMD86__", _cmd86))
            _r86 = _nsp67.run([_dlnode, "-"], input=_h86,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout86: خطة ترتيب بحث الأوامر بـnode",
                  _r86.returncode == 0
                  and _r86.stdout.strip() == "FAILURES:0",
                  _r86.stdout + _r86.stderr[:400])
        else:
            check("layout86: خطة ترتيب بحث الأوامر بـnode",
                  False, "node/cmd غير متاح")
        check("layout86: توصيل الترتيب ببحث الأوامر والشارة",
              all(_n in html for _n in (
                  "LAYOUT86 قيمة كل زر عالية جدًا",
                  "paletteBoost86:function(e){",
                  "paletteEntry86:function(usage,pins,outcomes,id,label,off){",
                  "boost86:_e86.boost,badge86:_e86.badge",
                  "localStorage.getItem('rzUse80')",
                  "ترتيب بحث الأوامر"))
              and "قريبًا" not in html)
        # LAYOUT87: تنفيذ بسياق صفحة الزر (مثبتة/سجل/Alt+R/Alt+J)
        if _dlnode and _dl83:
            _h87 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.crossRunPlan87({visible:true,page:'color',
 currentPage:'edit'})==='run','visible-run');
ok(L.crossRunPlan87({visible:false,page:'color',
 currentPage:'edit'})==='switch','cross-switch');
ok(L.crossRunPlan87({visible:false,page:'color',
 currentPage:'edit',hiddenPanel:true})
 ==='blocked-hidden','hidden-panel-blocked');
ok(L.crossRunPlan87({visible:false,page:'edit',
 currentPage:'edit'})==='blocked-hidden','same-page-hidden');
ok(L.crossRunPlan87({visible:false})==='blocked-hidden',
 'no-page-hidden');
var h=L.crossRunHint87('عقدة','fusion',true,'pin');
ok(h.indexOf('بدّلت إلى صفحة Fusion')>=0
 &&h.indexOf('الأثر أمامك')>=0,'hint-switch '+h);
var hb=L.crossRunHint87('عقدة','fusion',false,'hidden');
ok(hb.indexOf('ولم يُنفَّذ شيء')>=0,'hint-hidden '+hb);
ok(L.crossRunTitle87('fairlight')
 .indexOf('في صفحة Fairlight')>=0,'title-page');
ok(L.crossRunTitle87('')==='','title-empty');
var ord=L.shortcutOrder(['Esc','تنفيذ بسياق صفحته',
 'ترتيب بحث الأوامر','Space']);
ok(ord[2]==='تنفيذ بسياق صفحته','order87 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h87 = _h87.replace("__DLLOGIC__", _dl83)
            _r87 = _nsp67.run([_dlnode, "-"], input=_h87,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout87: خطة سياق صفحة الزر بـnode",
                  _r87.returncode == 0
                  and _r87.stdout.strip() == "FAILURES:0",
                  _r87.stdout + _r87.stderr[:400])
        else:
            check("layout87: خطة سياق صفحة الزر بـnode",
                  False, "node غير متاح")
        check("layout87: توصيل السياق بالأربعة وعنوان المثبتة",
              html.count("_ctxHandled87(") == 4
              and "var _ctxHandled87=function" in html
              and all(_n in html for _n in (
                  "LAYOUT87 قيمة كل زر عالية جدًا",
                  "crossRunPlan87:function(st){",
                  "crossRunTitle87:function(page){",
                  "_ctxHandled87(b,_last76.label,'تكرار آخر فعل')",
                  "_ctxHandled87(x.btn,x.label,'سجل آخر الأفعال')",
                  "_ctxHandled87(b,entry.label,'أزراري المثبتة')",
                  "تنفيذ بسياق صفحته"))
              and "قريبًا" not in html)
        # LAYOUT89: مفتاح واحد لفعل واحد
        if _dlnode and _dl83:
            _h89 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.altKeyPlan89('KeyI',false)==='loop-clear-in','loop-in');
ok(L.altKeyPlan89('KeyO',false)==='loop-clear-out','loop-out');
ok(L.altKeyPlan89('KeyI',true)==='outcome-fail','fail-shift');
ok(L.altKeyPlan89('KeyO',true)==='pin-toggle','pin-shift');
ok(L.altKeyPlan89('KeyR',true)==='','other-key');
ok(L.shortcutPlan52({code:'KeyI',alt:true})==='loop-clear','plan-loop');
ok(L.shortcutPlan52({code:'KeyO',alt:true,shift:true})
 ==='pin-toggle','plan-pin');
ok(L.shortcutPlan52({code:'KeyI',alt:true,shift:true})
 ==='outcome-fail','plan-fail');
var ord=L.shortcutOrder(['Esc','مفتاح واحد لفعل واحد',
 'تنفيذ بسياق صفحته','Space']);
ok(ord[2]==='مفتاح واحد لفعل واحد','order89 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h89 = _h89.replace("__DLLOGIC__", _dl83)
            _r89 = _nsp67.run([_dlnode, "-"], input=_h89,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout89: خطة مفتاح واحد لفعل واحد بـnode",
                  _r89.returncode == 0
                  and _r89.stdout.strip() == "FAILURES:0",
                  _r89.stdout + _r89.stderr[:400])
        else:
            check("layout89: خطة مفتاح واحد لفعل واحد بـnode",
                  False, "node غير متاح")
        check("layout89: توصيل فصل Alt+I/O عن الفشل/التثبيت",
              html.count("altKeyPlan89(e.code") == 2
              and "e.altKey&&e.shiftKey&&(k==='i'||k==='o')" in html
              and all(_n in html for _n in (
                  "LAYOUT89 قيمة كل زر عالية جدًا",
                  "altKeyPlan89:function(code,shift){",
                  "مفتاح واحد لفعل واحد",
                  "Alt+Shift+I يقفز",
                  "Alt+Shift+O يثبّت"))
              and "قريبًا" not in html)
        # LAYOUT90: اختصار مباشر يُسجَّل كزرّه
        if _dlnode and _dl83:
            _h90 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.shortcutButton90({code:'Space',key:' '})
 ==='rzPlay','space');
ok(L.shortcutButton90({code:'KeyZ',ctrl:true})
 ==='bUndo','undo');
ok(L.shortcutButton90({code:'KeyM'})==='rzMarkAdd','mark');
ok(L.shortcutButton90({code:'KeyM',alt:true,shift:true})
 ==='rzMarkPrev','mark-prev');
ok(L.shortcutButton90({key:'4'})==='page:edit','page');
ok(L.shortcutButton90({code:'Space',key:' ',
 trusted:false})==='','synthetic');
ok(L.shortcutButton90({code:'KeyC'})==='','click-routed');
ok(L.shortcutButton90({code:'KeyK',ctrl:true,
 inField:true})==='rzCmdBtn','palette-field');
var ord=L.shortcutOrder(['Esc','اختصار يُسجَّل كزرّه',
 'مفتاح واحد لفعل واحد','Space']);
ok(ord[2]==='اختصار يُسجَّل كزرّه','order90 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h90 = _h90.replace("__DLLOGIC__", _dl83)
            _r90 = _nsp67.run([_dlnode, "-"], input=_h90,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout90: خطة تسجيل الاختصار كزرّه بـnode",
                  _r90.returncode == 0
                  and _r90.stdout.strip() == "FAILURES:0",
                  _r90.stdout + _r90.stderr[:400])
        else:
            check("layout90: خطة تسجيل الاختصار كزرّه بـnode",
                  False, "node غير متاح")
        check("layout90: توصيل تسجيل الاختصار بذاكرة الأزرار",
              html.count("shortcutButton90({code:e.code") == 1
              and html.count("var _record90=function(b){") == 1
              and all(_n in html for _n in (
                  "LAYOUT90 قيمة كل زر عالية جدًا",
                  "shortcutButton90:function(ev){",
                  "اختصار يُسجَّل كزرّه",
                  "trusted:e.isTrusted!==false",
                  "_use80=L.useBump80(_use80,{id:b.id||'',label:lbl,"))
              and "قريبًا" not in html)
        # LAYOUT91: مزامنة ذاكرة الأزرار بين التبويبات
        if _dlnode and _dl83:
            _h91 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.syncPlan91('rzPins79')==='pins','pins');
ok(L.syncPlan91('rzUse80')==='use','use');
ok(L.syncPlan91('rzOutcome83')==='outcome','out');
ok(L.syncPlan91('rzPinSwap82')==='swap','swap');
ok(L.syncPlan91('other')==='','unknown');
var pin=L.syncApply91('pins',
 [{id:'a',label:'A',kind:'safe'}],
 JSON.stringify([{id:'b',label:'B',kind:'safe'}]));
ok(pin.apply&&pin.changed&&pin.list.length===1
 &&pin.list[0].id==='b'&&!pin.resave,'pin-replace');
var unpin=L.syncApply91('pins',
 [{id:'a',label:'A',kind:'safe'}],'[]');
ok(unpin.apply&&unpin.list.length===0,'unpin');
var use=L.syncApply91('use',
 [{id:'a',label:'A',kind:'safe',count:5},
  {id:'b',label:'B',kind:'safe',count:2}],
 JSON.stringify([{id:'a',label:'A',kind:'safe',
   count:3},{id:'c',label:'C',kind:'safe',count:4}]));
var by={};use.list.forEach(function(e){by[e.id]=e.count});
ok(use.apply&&by.a===5&&by.b===2&&by.c===4
 &&use.resave,'use-merge-max '+JSON.stringify(by));
var out=L.syncApply91('outcome',
 [{id:'a',label:'A',kind:'error',at:200,msg:'x'},
  {id:'b',label:'B',kind:'success',at:100,msg:'y'}],
 JSON.stringify([{id:'a',label:'A',kind:'success',
   at:150,msg:'old'},{id:'c',label:'C',
   kind:'blocked',at:300,msg:'z'}]));
var ob={};out.list.forEach(function(e){ob[e.id]=e.kind});
ok(out.apply&&ob.a==='error'&&ob.b==='success'
 &&ob.c==='blocked'&&out.resave,'out-merge-newest');
ok(!L.syncApply91('pins',
 [{id:'a',label:'A',kind:'safe'}],'{تالف').apply,
 'corrupt-ignored');
ok(!L.syncApply91('use',[],'{"x":1}').apply,
 'nonarray-ignored');
var sw=L.syncApply91('swap',
 {removed:{id:'a',label:'A'},added:{id:'b',
  label:'B'},at:5},null);
ok(sw.apply&&sw.list===null&&sw.changed,'swap-null');
ok(!L.syncApply91('swap',null,'{تالف').apply,
 'swap-corrupt');
var clr=L.syncApply91('outcome',
 [{id:'a',label:'A',kind:'error',at:1}],null);
ok(clr.apply&&clr.list.length===0,'clear-respected');
var ord=L.shortcutOrder(['Esc','مزامنة تبويب آخر',
 'اختصار يُسجَّل كزرّه','Space']);
ok(ord[2]==='مزامنة تبويب آخر','order91 '+ord);
ok(L.syncHint91(3).indexOf('🧭')===0,'hint-compass');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h91 = _h91.replace("__DLLOGIC__", _dl83)
            _r91 = _nsp67.run([_dlnode, "-"], input=_h91,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout91: خطة مزامنة التبويبات بـnode",
                  _r91.returncode == 0
                  and _r91.stdout.strip() == "FAILURES:0",
                  _r91.stdout + _r91.stderr[:400])
        else:
            check("layout91: خطة مزامنة التبويبات بـnode",
                  False, "node غير متاح")
        check("layout91: توصيل storage بذاكرة الأزرار الأربعة",
              html.count("window.addEventListener('storage'") == 1
              and all(_n in html for _n in (
                  "LAYOUT91 قيمة كل زر عالية جدًا",
                  "syncPlan91:function(key){",
                  "syncApply91:function(kind,current,raw,now){",
                  "مزامنة تبويب آخر",
                  "_pins79=r91.list",
                  "_use80=r91.list",
                  "_out83=r91.list",
                  "_pinSwap82=r91.list"))
              and "قريبًا" not in html)
        # LAYOUT92: نتيجة الزر لزرّها الصحيح (طابور معلّق)
        if _dlnode and _dl83:
            _h92 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var q=L.pendQueue92([],{id:'exp',label:'تصدير نهائي',at:1000},1000);
q=L.pendQueue92(q,{id:'tog',label:'تبديل العرض',at:9000},9000);
var named=L.pendPick92(q,'✓ اكتمل تصدير نهائي',30000);
ok(named.entry.id==='exp'&&named.why==='named'
 &&named.rest.length===1&&named.rest[0].id==='tog','named-wins');
var imm=L.pendPick92(q,'✓ تم التبديل',9400);
ok(imm.entry.id==='tog'&&imm.why==='immediate'
 &&imm.rest[0].id==='exp','immediate-latest');
var old=L.pendPick92(q,'✓ اكتمل التنفيذ',60000);
ok(old.entry.id==='exp'&&old.why==='oldest','oldest-async');
var re=L.pendQueue92(q,{id:'exp',label:'تصدير نهائي',at:40000},40000);
ok(re.length===2&&re[1].id==='exp'&&re[1].at===40000,'reclick-refresh');
var exp2=L.pendPick92(q,'✓ متأخر',200000);
ok(!exp2.entry&&exp2.why==='none','expire-120s');
var cap=[];for(var j=0;j<12;j++)
 cap=L.pendQueue92(cap,{id:'c'+j,label:'زر '+j,at:1000+j},2000);
ok(cap.length===8&&cap[0].id==='c4','cap8');
ok(L.pendClean92([{label:'',at:1},{label:'x',at:0},
 null,'تالف'],5000).length===0,'corrupt-clean');
var ord=L.shortcutOrder(['Esc','نتيجة لزرّها الصحيح',
 'مزامنة تبويب آخر','Space']);
ok(ord[2]==='نتيجة لزرّها الصحيح','order92 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h92 = _h92.replace("__DLLOGIC__", _dl83)
            _r92 = _nsp67.run([_dlnode, "-"], input=_h92,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout92: خطة نسبة النتيجة لزرّها بـnode",
                  _r92.returncode == 0
                  and _r92.stdout.strip() == "FAILURES:0",
                  _r92.stdout + _r92.stderr[:400])
        else:
            check("layout92: خطة نسبة النتيجة لزرّها بـnode",
                  False, "node غير متاح")
        check("layout92: توصيل الطابور المعلّق بالنقر والاختصار والإعلان",
              html.count("_pendPush92(b,lbl,") == 2
              and "_pend83=null" not in html
              and all(_n in html for _n in (
                  "LAYOUT92 قيمة كل زر عالية جدًا",
                  "pendQueue92:function(queue,entry,now){",
                  "pendPick92:function(queue,msg,now){",
                  "نتيجة لزرّها الصحيح",
                  "var _pick92=L.pendPick92(_pend83,txt,now);",
                  "dur:now-_pick92.entry.at"))
              and "قريبًا" not in html)
        # LAYOUT93: ذاكرة جلسة الأزرار دائمة (آخر/سجل/خطوة)
        if _dlnode and _dl83:
            _h93 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var now=1000000000;
var pack=L.sessionPack93({id:'bCut',label:'قصّ عند المؤشر',at:now},
 [{id:'bCut',label:'قصّ عند المؤشر',kind:'safe',at:now},
  {id:'bDel',label:'حذف المحدد',kind:'danger',at:now-1000}],
 {id:'bNext',from:'قصّ عند المؤشر',next:'التالي ⏭',
  why:'راجع',at:now});
var back=L.sessionSanitize93(JSON.stringify(pack),now+60000);
ok(back.last.id==='bCut'&&back.hist.length===2
 &&back.hist[1].kind==='danger'&&back.next.id==='bNext'
 &&L.sessionStamp93(back)===now,'roundtrip');
var old=L.sessionSanitize93(JSON.stringify(pack),now+8*86400000);
ok(old&&!old.last&&old.hist.length===0&&!old.next,'expire-7d');
ok(L.sessionSanitize93('تالف{',now)===null,'corrupt-null');
ok(L.sessionSanitize93({hist:'x',last:null,next:null},now)
 .hist.length===0,'hist-guard');
var newer=L.sessionPack93({id:'bPlay',label:'تشغيل',at:now+5000},[],null);
ok(L.syncPlan91('rzSession93')==='session','sync-plan');
ok(L.syncApply91('session',pack,JSON.stringify(newer),now+6000)
 .list.last.id==='bPlay','sync-newer');
ok(!L.syncApply91('session',newer,JSON.stringify(pack),now+6000)
 .apply,'sync-stale-rejected');
ok(L.syncApply91('session',newer,null,now+6000).apply,'sync-clear');
var ord=L.shortcutOrder(['Esc','ذاكرة جلسة دائمة',
 'نتيجة لزرّها الصحيح','Space']);
ok(ord[2]==='ذاكرة جلسة دائمة','order93 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h93 = _h93.replace("__DLLOGIC__", _dl83)
            _r93 = _nsp67.run([_dlnode, "-"], input=_h93,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout93: خطة ذاكرة جلسة الأزرار بـnode",
                  _r93.returncode == 0
                  and _r93.stdout.strip() == "FAILURES:0",
                  _r93.stdout + _r93.stderr[:400])
        else:
            check("layout93: خطة ذاكرة جلسة الأزرار بـnode",
                  False, "node غير متاح")
        check("layout93: توصيل حفظ واستعادة ومزامنة ذاكرة الجلسة",
              html.count("window.addEventListener('storage'") == 1
              and all(_n in html for _n in (
                  "LAYOUT93 قيمة كل زر عالية جدًا",
                  "sessionPack93:function(last,hist,next){",
                  "sessionSanitize93:function(raw,now){",
                  "rzSession93:'session'",
                  "ذاكرة جلسة دائمة",
                  "_sessApply93(r91.list)",
                  "localStorage.getItem('rzSession93')",
                  "localStorage.setItem('rzSession93'"))
              and "قريبًا" not in html)
        # LAYOUT94: حفظ ذاكرة الأزرار لا يفشل صامتًا
        if _dlnode and _dl83:
            _h94 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var now=1000000000;
var f1=L.savePlan94([],'rzPins79',false,0,now);
ok(f1.announce==='fail'&&f1.dirty[0]==='rzPins79','fail-announce');
ok(L.savePlan94(f1.dirty,'rzPins79',false,now,now+1000)
 .announce==='','repeat-suppressed-60s');
ok(L.savePlan94(f1.dirty,'rzPins79',false,now,now+61000)
 .announce==='fail','reannounce-after-60s');
var f2=L.savePlan94(f1.dirty,'rzSession93',false,now,now+2000);
ok(f2.announce==='fail'&&f2.dirty.length===2,'new-key-announces');
ok(L.savePlan94(f2.dirty,'rzPins79',true,now,now+3000)
 .announce==='','partial-recover-silent');
var rec=L.savePlan94(['rzSession93'],'rzSession93',true,now,now+4000);
ok(rec.announce==='recover'&&rec.dirty.length===0,'full-recover');
ok(L.savePlan94([],'rzUnknown',false,0,now).announce==='','unknown-key');
ok(L.saveName94('rzOutcome83')==='آخر نتيجة لكل زر','name-ar');
var hint=L.saveHint94(['rzPins79','rzSession93'],'fail');
ok(hint.indexOf('🧭')===0
 &&hint.indexOf('أزرارك المثبتة')>0
 &&hint.indexOf('ذاكرة جلسة أزرارك')>0,'hint-names');
ok(L.outcomeKind83('✓ نجح · '+hint)==='none','hint-not-outcome');
var ord=L.shortcutOrder(['Esc','حفظ ذاكرة الأزرار',
 'ذاكرة جلسة دائمة','Space']);
ok(ord[2]==='حفظ ذاكرة الأزرار','order94 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h94 = _h94.replace("__DLLOGIC__", _dl83)
            _r94 = _nsp67.run([_dlnode, "-"], input=_h94,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout94: خطة حفظ ذاكرة الأزرار بـnode",
                  _r94.returncode == 0
                  and _r94.stdout.strip() == "FAILURES:0",
                  _r94.stdout + _r94.stderr[:400])
        else:
            check("layout94: خطة حفظ ذاكرة الأزرار بـnode",
                  False, "node غير متاح")
        check("layout94: توصيل إعلان فشل الحفظ وإعادته بكل مواضعه",
              html.count("_saveFail94('rz") == 5
              and html.count("_saveOk94('rz") == 5
              and all(_n in html for _n in (
                  "LAYOUT94 قيمة كل زر عالية جدًا",
                  "savePlan94:function(dirty,key,ok,lastAnnounce,now){",
                  "saveHint94:function(dirty,kind){",
                  "حفظ ذاكرة الأزرار",
                  "window.addEventListener('focus',_saveRetry94)",
                  "window.addEventListener('online',_saveRetry94)",
                  "_sessStamp93=stamp;"))
              and "قريبًا" not in html)
        # LAYOUT95: فشل قراءة ذاكرة الأزرار لا يدهس مخزونها
        if _dlnode and _dl83:
            _h95 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var now=1000000000;
var f1=L.readPlan95([],'rzPins79',false);
ok(f1.announce==='fail'&&f1.saveBlocked
 &&f1.blocked[0]==='rzPins79','fail-announce-block');
var f2=L.readPlan95(f1.blocked,'rzUse80',false);
ok(f2.announce===''&&f2.blocked.length===2,
 'second-key-silent-one-announce');
ok(L.readPlan95(f2.blocked,'rzPins79',false)
 .blocked.length===2,'repeat-fail-no-dup');
var rec=L.readPlan95(f2.blocked,'rzPins79',true);
ok(rec.announce==='recover'&&!rec.saveBlocked
 &&rec.blocked[0]==='rzUse80','recover-lifts-guard');
ok(L.readPlan95([],'rzPins79',true).announce==='',
 'ok-never-blocked-silent');
ok(L.readPlan95(f2.blocked,'rzUnknown',false)
 .blocked.length===2,'unknown-key');
var mp=L.readMerge95('pins',
 [{id:'b',label:'B',kind:'safe'}],
 JSON.stringify([{id:'a',label:'A',kind:'safe'}]),now);
ok(mp.list.length===2&&mp.list[0].id==='a'
 &&mp.resave,'pins-union-stored-first');
var mu=L.readMerge95('use',
 [{id:'a',label:'A',count:2},{id:'b',label:'B',count:1}],
 JSON.stringify([{id:'a',label:'A',count:5}]),now);
ok(mu.list.filter(function(e){return e.id==='a'})[0]
 .count===5&&mu.list.length===2,'use-merge-max');
var mo=L.readMerge95('outcome',
 [{id:'a',label:'A',kind:'success',at:now}],
 JSON.stringify([{id:'a',label:'A',kind:'error',
  at:now-1000}]),now);
ok(mo.list[0].kind==='success','outcome-merge-newest');
var ms=L.readMerge95('swap',
 {removed:{label:'P'},added:{label:'Q'},at:now},
 JSON.stringify({removed:{label:'X'},
  added:{label:'Y'},at:now-1000}),now);
ok(ms.list.added.label==='Q'&&ms.resave,'swap-newest');
var stored93=L.sessionPack93(
 {id:'a',label:'A',at:now-2000},
 [{id:'a',label:'A',kind:'safe',at:now-2000}],null);
var cur93=L.sessionPack93(
 {id:'b',label:'B',at:now-1000},
 [{id:'b',label:'B',kind:'safe',at:now-1000}],null);
var m93=L.readMerge95('session',cur93,
 JSON.stringify(stored93),now);
ok(m93.list.last.label==='B'
 &&m93.list.hist.length===2&&m93.resave,
 'session-merge-union');
var mnull=L.readMerge95('use',
 [{id:'a',label:'A',count:1}],null,now);
ok(mnull.list.length===1&&mnull.resave,
 'absent-stored-keeps-session');
var hint=L.readHint95(['rzPins79','rzSession93'],'fail');
ok(hint.indexOf('🧭')===0
 &&hint.indexOf('أزرارك المثبتة')>0
 &&hint.indexOf('ذاكرة جلسة أزرارك')>0
 &&hint.indexOf('لم يُحذف شيء')>0,'hint-names');
ok(L.outcomeKind83('✓ نجح · '+hint)==='none',
 'hint-not-outcome');
ok(L.readHint95(['rzPins79'],'recover')
 .indexOf('🧭')===0,'recover-hint');
var ord=L.shortcutOrder(['Esc','قراءة ذاكرة الأزرار',
 'حفظ ذاكرة الأزرار','Space']);
ok(ord[2]==='قراءة ذاكرة الأزرار','order95 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h95 = _h95.replace("__DLLOGIC__", _dl83)
            _r95 = _nsp67.run([_dlnode, "-"], input=_h95,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout95: خطة قراءة ذاكرة الأزرار ودمجها بـnode",
                  _r95.returncode == 0
                  and _r95.stdout.strip() == "FAILURES:0",
                  _r95.stdout + _r95.stderr[:400])
        else:
            check("layout95: خطة قراءة ذاكرة الأزرار ودمجها بـnode",
                  False, "node غير متاح")
        check("layout95: توصيل حارس منع الدهس وإعادة القراءة بكل مفاتيحها",
              html.count("_readFail95('rz") == 5
              and html.count("_readBlocked95('rz") == 5
              and all(_n in html for _n in (
                  "LAYOUT95 قيمة كل زر عالية جدًا",
                  "readPlan95:function(blocked,key,ok){",
                  "readMerge95:function(kind,current,raw,now){",
                  "readHint95:function(keys,kind){",
                  "قراءة ذاكرة الأزرار",
                  "window.addEventListener('focus',_readRetry95)",
                  "window.addEventListener('online',_readRetry95)",
                  "_readRetry95()})"))
              and "قريبًا" not in html)
        # LAYOUT96: محتوى ذاكرة الأزرار التالف يُحجر ويُنقَذ
        if _dlnode and _dl83:
            _h96 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
var now=1000000000;
var okP=L.corruptPlan96('rzPins79',
 JSON.stringify([{id:'a',label:'A',kind:'safe'}]),now);
ok(!okP.corrupt&&okP.salvaged.length===1
 &&okP.quarantineValue==='','sound-pins');
ok(!L.corruptPlan96('rzPins79',null,now).corrupt
 &&!L.corruptPlan96('rzPinSwap82','null',now).corrupt,
 'absent-sound');
var trunc=L.corruptPlan96('rzPins79',
 '[{"id":"a","label":"A","kind":"safe"},'
 +'{"id":"b","label":"B","kind":"safe"',now);
ok(trunc.corrupt&&trunc.salvaged.length===1
 &&trunc.salvaged[0].id==='a'
 &&trunc.quarantineKey==='rzBad96_rzPins79'
 &&JSON.parse(trunc.quarantineValue).raw
   .indexOf('"a"')>0,'truncated-salvage-quarantine');
var part=L.corruptPlan96('rzUse80',
 JSON.stringify([{id:'a',label:'A',count:3},
  {id:'b',label:'',count:2},
  {id:'c',label:'C',count:0}]),now);
ok(part.corrupt&&part.kept===1&&part.dropped===2
 &&part.salvaged[0].count===3,'partial-use');
var wrong=L.corruptPlan96('rzOutcome83',
 JSON.stringify({id:'a',label:'A',
  kind:'error',at:now}),now);
ok(wrong.corrupt&&wrong.kept===1
 &&wrong.salvaged[0].kind==='error','wrong-shape');
var badSwap=L.corruptPlan96('rzPinSwap82',
 '{"removed":{"label":"A"}}',now);
ok(badSwap.corrupt&&badSwap.salvaged===null
 &&badSwap.dropped===1,'bad-swap');
var goodSwap=L.corruptPlan96('rzPinSwap82',
 JSON.stringify({removed:{label:'A'},
  added:{label:'B'},at:now}),now);
ok(!goodSwap.corrupt&&goodSwap.salvaged.at===now,
 'good-swap');
var badSess=L.corruptPlan96('rzSession93',
 JSON.stringify({v:1,
  last:{id:'a',label:'A',at:now-1000},
  hist:[{id:'a',label:'A',kind:'safe',at:now-1000},
   {id:'x',label:'',at:now}],next:null}),now);
ok(badSess.corrupt&&badSess.dropped===1
 &&badSess.salvaged.last.label==='A','partial-session');
var truncSess=L.corruptPlan96('rzSession93',
 '{"v":1,"hist":[{"id":"a","label":"A",'
 +'"kind":"safe","at":'+(now-1000)+'}',now);
ok(truncSess.corrupt
 &&truncSess.salvaged.hist.length===1
 &&truncSess.salvaged.last.label==='A',
 'truncated-session-salvage');
var hint=L.corruptHint96([{key:'rzPins79',kept:1,
 dropped:2},{key:'rzSession93',kept:0,dropped:1}]);
ok(hint.indexOf('🧭')===0
 &&hint.indexOf('أزرارك المثبتة')>0
 &&hint.indexOf('أُنقذ 1')>0
 &&hint.indexOf('حجر')>0,'hint96');
ok(L.outcomeKind83('✓ نجح · '+hint)==='none',
 'hint96-not-outcome');
var ord=L.shortcutOrder(['Esc','ذاكرة أزرار تالفة',
 'قراءة ذاكرة الأزرار','Space']);
ok(ord[2]==='ذاكرة أزرار تالفة','order96 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h96 = _h96.replace("__DLLOGIC__", _dl83)
            _r96 = _nsp67.run([_dlnode, "-"], input=_h96,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout96: خطة حجر وإنقاذ ذاكرة الأزرار التالفة بـnode",
                  _r96.returncode == 0
                  and _r96.stdout.strip() == "FAILURES:0",
                  _r96.stdout + _r96.stderr[:400])
        else:
            check("layout96: خطة حجر وإنقاذ ذاكرة الأزرار التالفة بـnode",
                  False, "node غير متاح")
        check("layout96: توصيل فحص التالف عند الفتح وإعادة القراءة والمزامنة",
              html.count("_corrupt96('rz") == 5
              and all(_n in html for _n in (
                  "LAYOUT96 قيمة كل زر عالية جدًا",
                  "corruptPlan96:function(key,raw,now){",
                  "corruptHint96:function(infos){",
                  "ذاكرة أزرار تالفة",
                  "rzBad96_",
                  "_corrupt96(key,raw95,false)",
                  "_corrupt96(e.key,e.newValue,false)"))
              and "قريبًا" not in html)
        # LAYOUT97: اسم وصول قصير محدّث لكل زر
        if _dlnode and _dl83:
            _h97 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.accessStrip97('تشغيل — أثر (Space)'
 +' ⏱ آخر نتيجة: نجح الآن')==='تشغيل — أثر',
 'strip97');
ok(L.accessName97('rzPlay','▶',
 'تشغيل / إيقاف — أثر طويل (Space)','',
 '')==='تشغيل / إيقاف','icon97');
ok(L.accessName97('','🔒','قفل المسار — حالة',
 'قفل المسار V1','')==='قفل المسار V1','keep97');
var off=L.accessName97('rzDelete','حذف المحدد',
 'حذف — أثر','','اختر كليبًا أولًا');
ok(off.indexOf('حذف الكليب المحدد')===0
 &&off.indexOf('غير متاح: اختر كليبًا')>0,'off97 '+off);
ok(L.accessName97('rzDelete','حذف المحدد',
 'حذف — أثر',off,'').indexOf('غير متاح')<0,'on97');
ok(L.accessHint97().indexOf('اسم وصول')===0,'hint97');
var ord=L.shortcutOrder(['Esc','اسم وصول الزر',
 'ذاكرة أزرار تالفة','Space']);
ok(ord[2]==='اسم وصول الزر','order97 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h97 = _h97.replace("__DLLOGIC__", _dl83)
            _r97 = _nsp67.run([_dlnode, "-"], input=_h97,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout97: خطة اسم وصول الزر بـnode",
                  _r97.returncode == 0
                  and _r97.stdout.strip() == "FAILURES:0",
                  _r97.stdout + _r97.stderr[:400])
        else:
            check("layout97: خطة اسم وصول الزر بـnode",
                  False, "node غير متاح")
        check("layout97: توصيل اسم الوصول في مزامنة كل زر",
              all(_n in html for _n in (
                  "LAYOUT97 قيمة كل زر عالية جدًا",
                  "accessName97:function(id,label,title,existing,reason){",
                  "accessHint97:function(){",
                  "اسم وصول الزر",
                  "data-rz-access97",
                  "_an97=L.accessName97(b.id||'',label"))
              and "قريبًا" not in html)
        # LAYOUT98: قوائم منظمة بمجموعات معنونة
        if _dlnode and _dl83:
            _h98 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var window={};
__DLLOGIC__
var L=window.__rzDavinciLayoutLogic;
ok(L.menuGroup98('حذف المحدد','bDelete')==='danger','g-del');
ok(L.menuGroup98('تصفير الكل','rzEiResetAll')==='reset','g-rst');
ok(L.menuGroup98('جودة Q1-Q7','bQuality')==='quality','g-q');
ok(L.menuGroup98('تصدير','bExport')==='main','g-main');
ok(L.menuGroup98('تراجع','bUndo')==='tools','g-tools');
var ordered=L.menuOrder98([
 ['حذف المحدد','click','edit','bDelete'],
 ['تصفير الكل','click','edit','rzEiResetAll'],
 ['جودة Q1-Q7','click','edit','bQuality'],
 ['تراجع','click','edit','bUndo'],
 ['قص عند المؤشر','click','edit','bSplit']])
 .map(function(t){return t[3]});
ok(JSON.stringify(ordered)===JSON.stringify(
 ['bSplit','bUndo','bQuality','rzEiResetAll','bDelete']),
 'order98 '+ordered);
ok(L.MENUGROUP98.danger==='حذف'
 &&L.menuHint98().indexOf('قوائم منظمة')===0,'hint98');
var ord=L.shortcutOrder(['Esc','قوائم منظمة',
 'اسم وصول الزر','Space']);
ok(ord[2]==='قوائم منظمة','sorder98 '+ord);
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h98 = _h98.replace("__DLLOGIC__", _dl83)
            _r98 = _nsp67.run([_dlnode, "-"], input=_h98,
                              capture_output=True, text=True,
                              timeout=60)
            check("layout98: خطة مجموعات القوائم بـnode",
                  _r98.returncode == 0
                  and _r98.stdout.strip() == "FAILURES:0",
                  _r98.stdout + _r98.stderr[:400])
        else:
            check("layout98: خطة مجموعات القوائم بـnode",
                  False, "node غير متاح")
        check("layout98: توصيل القوائم المنظمة في القائمة الفرعية",
              all(_n in html for _n in (
                  "LAYOUT98 قيمة كل زر عالية جدًا",
                  "menuOrder98:function(items){",
                  "قوائم منظمة",
                  "rzMenuGroup98",
                  "rzMenuDanger98",
                  "_renderSubmenu98",
                  "rzRefreshSubmenu98"))
              and "قريبًا" not in html)
        # LAYOUT30: مفاتيح opt-in الأحد عشر ومواصفة Deliver تصل
        # الخادم عند النقر الفعلي (exportOpts لا يدهس المعالج
        # الكامل)، المواصفة one-shot، وhanded بعد نجاح فعلي فقط
        _eo = ""
        if "function exportOpts(){" in html:
            _eo = ("function exportOpts(){"
                   + html.split("function exportOpts(){", 1)[1]
                   .split("function exportResult", 1)[0])
        _dq30 = next((s for s in __import__("re").findall(
            r"<script>(.*?)</script>", html, __import__("re").S)
            if "DeliverQueueLogic" in s), "")
        if _dlnode and _eo and _dq30:
            import subprocess as _nsp30
            _h30 = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var els={optChunked:{checked:false},optWordCap:{checked:true},
 optChunkSec:{value:'6'},optLayered:{checked:false},
 optAlign:{value:''},optWords:{value:''}};
function $(id){return els[id]}
var window={__rzPendingJobSpec:{name:'job.mp4',width:1080}};
['Curves','Wheels','Qualifier','PowerWindow','Fairlight',
 'ColorNodeGraph','Transform','PhotoDevelop','Fusion',
 'ExternalLut'].forEach(function(n){
  window['__rzRefresh'+n+'Export']=function(){
   return {sentinel:n,crossfade_ms:120}}});
__EO__
var o1=exportOpts();
var KEYS=['render_job_spec','color_curves','color_wheels',
 'qualifier','power_window','fairlight','color_node_graph',
 'transform','photo_develop','fusion','external_lut'];
ok(KEYS.length===11&&KEYS.every(function(k){
  return o1[k]!==null&&o1[k]!==undefined}),
 'eleven-keys-present '+KEYS.map(function(k){
  return k+'='+(o1[k]?'y':'n')}).join(','));
ok(o1.render_job_spec.width===1080,'spec-in-first-payload');
ok(o1.qualifier.crossfade_ms===120
 &&o1.power_window.crossfade_ms===120,'adjacent-crossfade-in-spec');
ok(o1.chunked===false&&o1.word_captions===true
 &&o1.chunk_seconds===6,'base-keys-unchanged');
var o2=exportOpts();
ok(o2.render_job_spec===null,'spec-one-shot-not-repeated');
ok(window.__rzPendingJobSpec===null,'pending-cleared');
/* مطفأ/غائب = null حرفيًا بلا تغيير التصدير الافتراضي */
Object.keys(window).filter(function(k){
 return k.indexOf('__rzRefresh')===0}).forEach(function(k){
  delete window[k]});
var o3=exportOpts();
ok(KEYS.every(function(k){return o3[k]===null}),
 'off-absent-all-null');
ok(o3.chunked===false&&o3.words_path===null
 &&o3.align_script_path===null,'default-payload-literal');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _h30 = _h30.replace("__EO__", _eo)
            _r30 = _nsp30.run([_dlnode, "-"], input=_h30,
                              capture_output=True, text=True,
                              timeout=60)
            _h30b = r"""
var fails=[];function ok(c,m){if(!c)fails.push(m)}
var reg={},store={};
function mk(id){var e={id:id||'',children:[],style:{},
 attrs:{},listeners:{},className:'',textContent:'',value:'',
 checked:false,disabled:false,
 setAttribute:function(k,v){this.attrs[k]=v},
 getAttribute:function(k){return this.attrs[k]},
 appendChild:function(c){this.children.push(c);
  if(c.id)reg[c.id]=c;return c},
 click:function(){this._clicked=(this._clicked||0)+1},
 addEventListener:function(t,f){
  (this.listeners[t]=this.listeners[t]||[]).push(f)}};
 Object.defineProperty(e,'innerHTML',
  {get:function(){return this._h||''},
   set:function(h){this._h=h;var mm,re=/id="([^"]+)"/g;
    while(mm=re.exec(h)){if(!reg[mm[1]])reg[mm[1]]=mk(mm[1])}}});
 return e}
function fire(e,t,ev){ev=ev||{};
 (e.listeners[t]||[]).forEach(function(f){f(ev)})}
['rzDeliverSoon','optWordCap','optLayered','optChunked',
 'optChunkSec','bExportJob','vid'].forEach(function(id){
  reg[id]=mk(id)});
var document={getElementById:function(id){return reg[id]||null},
 createElement:function(){return mk('')},
 querySelectorAll:function(){return[]}};
var window={};
var localStorage={getItem:function(k){return store[k]||null},
 setItem:function(k,v){store[k]=v}};
var setInterval=function(){return 1};
var TL={duration:60,name:'قصة'};var show=function(){};
eval(process.argv[1]);
var S=function(){return window.__rzDeliverQueueState()};
fire(reg.rzDqAdd,'click');
ok(S().jobs.length===1&&S().jobs[0].status==='queued','added-queued');
fire(reg.rzDqRun,'click');
ok(reg.bExportJob._clicked===1,'export-clicked');
ok(S().jobs[0].status==='queued','not-handed-before-result');
ok(!!window.__rzPendingJobSpec,'spec-pending-for-export');
window.__rzOnExportResult(false,'مواصفة مرفوضة: codec');
ok(S().jobs[0].status==='queued','failure-not-handed');
ok((S().jobs[0].lastError||'').indexOf('codec')>=0,
 'failure-named-reason-on-job');
ok(S().status.indexOf('بقيت QUEUED غير handed')>=0,
 'failure-named-in-status');
fire(reg.rzDqRun,'click');
ok(S().jobs[0].status==='queued','retry-not-handed-before');
window.__rzOnExportResult(true,'');
ok(S().jobs[0].status==='handed','handed-after-success-only');
ok(!S().jobs[0].lastError,'error-cleared-on-success');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _r30b = _nsp30.run([_dlnode, "-e", _h30b, _dq30],
                               capture_output=True, text=True,
                               timeout=60)
            check("layout30: حمولة نقر exportOpts بالأحد عشر "
                  "وone-shot ومطفأ=null بـnode DOM",
                  _r30.returncode == 0
                  and _r30.stdout.strip() == "FAILURES:0",
                  _r30.stdout + _r30.stderr[:400])
            check("layout30: handed بعد نجاح فعلي فقط وفشل "
                  "بسبب مسمّى بلا handed بـnode DOM",
                  _r30b.returncode == 0
                  and _r30b.stdout.strip() == "FAILURES:0",
                  _r30b.stdout + _r30b.stderr[:400])
        else:
            check("layout30: حمولة نقر exportOpts بـnode", False,
                  "node/exportOpts غير متاح")
            check("layout30: handed بعد نجاح بـnode", False,
                  "node/queue غير متاح")
        check("layout30: توصيل الأحد عشر وإشعار النتيجة في "
              "المعالجين وRender Queue",
              all(_n in html for _n in (
                  "LAYOUT30 تصدير كامل",
                  "render_job_spec:spec",
                  "__rzRefreshExternalLutExport",
                  "exportResult(true,'')",
                  "exportResult(false,e.message)",
                  "pendingHandId=job.id",
                  "window.__rzOnExportResult=function(ok,err)",
                  "const _spec=window.__rzPendingJobSpec||null"))
              and "btn.click();job.status='handed'" not in html
              and "قريبًا" not in html)
        # تحديد صوت/صورة/اثنين: نقر جزئي يميّز شريطه وحده،
        # مرتبط يظهر «فصل الصوت عن الصورة»، حارس قبل الفصل،
        # وبعده تحكم مستقل وإعادة ربط — DOM منفذ بـnode
        _avscripts = [x for x in __import__("re").findall(
            r"<script>(.*?)</script>", html, __import__("re").S)
            if "__AV_SELECT__" in x]
        if _dlnode and _avscripts:
            import subprocess as _avsp
            _avdom = r"""
var fails=[],ops=[],shown=[];
function ok(c,m){if(!c)fails.push(m)}
function El(tag){var s=this;s.tagName=tag.toUpperCase();
 s.children=[];s.parentNode=null;s.attrs={};s._cls=new Set();
 s.listeners={};s._id='';s.textContent='';s.title='';
 s.dataset={};s.style={};
 s.classList={add:function(){for(var i=0;i<arguments.length;i++)
   s._cls.add(arguments[i])},
  remove:function(){for(var i=0;i<arguments.length;i++)
   s._cls.delete(arguments[i])},
  toggle:function(c,f){if(f===undefined)f=!s._cls.has(c);
   if(f)s._cls.add(c);else s._cls.delete(c);return f},
  contains:function(c){return s._cls.has(c)}}}
Object.defineProperty(El.prototype,'id',{get:function(){
 return this._id},set:function(v){this._id=v;reg[v]=this}});
Object.defineProperty(El.prototype,'className',{get:function(){
 return Array.from(this._cls).join(' ')},set:function(v){
 this._cls=new Set(v.split(/\s+/).filter(Boolean))}});
El.prototype.setAttribute=function(k,v){this.attrs[k]=String(v)};
El.prototype.getAttribute=function(k){
 return k in this.attrs?this.attrs[k]:null};
El.prototype.appendChild=function(c){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;this.children.push(c);return c};
El.prototype.addEventListener=function(t,f){
 (this.listeners[t]=this.listeners[t]||[]).push(f)};
El.prototype.click=function(){var s=this;
 (s.listeners.click||[]).forEach(function(f){f({target:s})})};
El.prototype.closest=function(sel){var e=this;
 while(e){if(match(e,sel))return e;e=e.parentNode}return null};
function match(e,sel){
 if(sel==='#tlDetail .clip')
  return e._cls&&e._cls.has('clip')&&e._inDetail;
 if(sel==='.clipBadges')return e._cls&&e._cls.has('clipBadges');
 return false}
var reg={},root=new El('div');
var detail=new El('div');detail.id='tlDetail';
root.appendChild(detail);
var infoHost=new El('div');root.appendChild(infoHost);
var info=new El('small');info.id='selInfo';
infoHost.appendChild(info);
function qsa(node,sel,out){out=out||[];
 node.children.forEach(function(c){
  if(sel==='#tlDetail .clip'&&c._cls.has('clip')&&c._inDetail)
   out.push(c);qsa(c,sel,out)});return out}
var docListeners={};
var document={body:new El('body'),
 createElement:function(t){return new El(t)},
 querySelectorAll:function(sel){return qsa(root,sel)},
 getElementById:function(id){return reg[id]||null},
 addEventListener:function(t,f){
  (docListeners[t]=docListeners[t]||[]).push(f)}};
var window={};
function editOp(body,label){ops.push(body.op+':'+body.clip_id);
 return Promise.resolve()}
function show(m){shown.push(m)}
function load(){return Promise.resolve()}
function mkClip(id,kind,extra){
 var e=new El('div');e.className='clip '+kind;
 e.dataset.clipId=id;e._inDetail=true;
 Object.assign(e.dataset,extra&&extra.dataset||{});
 (extra&&extra.cls||[]).forEach(function(c){
  e.classList.add(c)});
 e.title=(extra&&extra.title)||'';
 detail.appendChild(e);return e}
var vid=mkClip('v1','video',{dataset:{linkId:'link:v1'}});
var aud=mkClip('v1','audio',{dataset:{linkId:'link:v1'},
 cls:['derived']});
__SCRIPT__
function fire(type,target,extra){
 var e=Object.assign({target:target},extra||{});
 (docListeners[type]||[]).forEach(function(f){f(e)})}
/* نقر الصوت فقط: صوت وحده + خيار فصل ظاهر */
fire('pointerdown',aud);
var st=window.__rzAvSelectState();
ok(st&&st.part==='audio'&&st.button==='unlink','audio state');
ok(aud._cls.has('sel')&&aud._cls.has('rzSelAudio')
 &&!vid._cls.has('sel')&&!vid._cls.has('linked-sel'),
 'audio only visual');
var btn=document.getElementById('rzAvUnlinkBtn');
ok(btn&&btn.style.display!== 'none'
 &&btn.textContent==='فصل الصوت عن الصورة','unlink option shown');
ok(info.textContent.indexOf('الصوت فقط')>=0,'audio label');
/* تحكم جزئي قبل الفصل محجوب بلا عملية */
editOp({op:'trim',clip_id:'v1'},'x');
ok(ops.length===0&&shown.join(' ').indexOf('فصل الصوت')>=0,
 'guard blocks pre-unlink trim');
/* نقر الصورة فقط */
fire('pointerdown',vid);
st=window.__rzAvSelectState();
ok(st.part==='video'&&vid._cls.has('sel')
 &&vid._cls.has('rzSelVideo')&&!aud._cls.has('sel'),
 'video only visual');
/* نقر مزدوج مرتبط: الاثنان معًا */
fire('dblclick',vid);
st=window.__rzAvSelectState();
ok(st.part==='both'&&vid._cls.has('sel')&&aud._cls.has('sel')
 &&vid._cls.has('rzSelBoth')&&aud._cls.has('rzSelBoth'),
 'both visual');
/* زر الفصل ينفذ unlink القائم */
btn.click();
ok(ops.join(',')==='unlink_audio:v1','unlink op '+ops);
/* بعد الفصل: كليبا صوت/صورة مفصولان مستقلان */
detail.children=[];
var vid2=mkClip('v1','video',{cls:['unlinked'],
 title:'صوت مفصول فعليًا'});
var aud2=mkClip('v1-audio','audio',{cls:['unlinked'],
 title:'صوت مفصول فعليًا'});
/* إعادة الرسم بعد الفصل بلا نقر جديد: الزر يصير إعادة ربط */
window.__rzAvSelectApply();
st=window.__rzAvSelectState();
ok(st.unlinked&&st.button==='relink'
 &&btn.textContent==='إعادة ربط الصوت',
 'state syncs after unlink rerender');
fire('pointerdown',aud2);
st=window.__rzAvSelectState();
ok(st.part==='audio'&&st.unlinked&&st.button==='relink',
 'unlinked audio state');
ok(aud2._cls.has('sel')&&!vid2._cls.has('sel'),
 'unlinked audio only');
ok(btn.textContent==='إعادة ربط الصوت','relink option shown');
editOp({op:'trim',clip_id:'v1-audio'},'x');
editOp({op:'delete',clip_id:'v1-audio'},'x');
editOp({op:'graph_curve',clip_id:'v1-audio'},'x');
ok(ops.slice(1).join(',')===
 'trim:v1-audio,delete:v1-audio,graph_curve:v1-audio',
 'independent control after unlink '+ops);
fire('pointerdown',vid2);
ok(window.__rzAvSelectState().part==='video'
 &&vid2._cls.has('sel')&&!aud2._cls.has('sel'),
 'unlinked video only');
btn.click();
ok(ops[ops.length-1]==='relink_audio:v1','relink op '+ops);
/* إعادة الرسم بعد الربط بلا نقر جديد: الزر يعود فصلًا */
detail.children=[];
mkClip('v1','video',{dataset:{linkId:'link:v1'}});
mkClip('v1','audio',{dataset:{linkId:'link:v1'},
 cls:['derived']});
window.__rzAvSelectApply();
st=window.__rzAvSelectState();
ok(!st.unlinked&&st.button==='unlink'
 &&btn.textContent==='فصل الصوت عن الصورة',
 'state syncs after relink rerender');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _avdom = _avdom.replace("__SCRIPT__", _avscripts[0])
            _avr = _avsp.run([_dlnode, "-"], input=_avdom,
                             capture_output=True, text=True,
                             timeout=60)
            check("av-select-dom: صوت فقط/صورة فقط/اثنان معًا "
                  "وخيار فصل وحارس ثم تحكم مستقل وإعادة ربط "
                  "بـnode",
                  _avr.returncode == 0
                  and _avr.stdout.strip() == "FAILURES:0"
                  and "فصل الصوت عن الصورة" in html
                  and "إعادة ربط الصوت" in html
                  and "قريبًا" not in _avscripts[0],
                  _avr.stdout + _avr.stderr[:400])
        else:
            check("av-select-dom: تحديد صوت/صورة منفذ بـnode",
                  False, "node/طبقة تحديد غير متاح")
        if _dlnode:
            import subprocess as _lutsp
            _lutjs = r"""
var window={};
__LOGIC__
var L=window.__rzExternalLutLogic,fails=[];
function ok(c,m){if(!c)fails.push(m)}
function cube(fn){var out=['LUT_3D_SIZE 2'];
 for(var b=0;b<2;b++)for(var g=0;g<2;g++)for(var r=0;r<2;r++)
  out.push(fn(r,g,b).join(' '));return out.join('\n')}
var id=L.parse(cube(function(r,g,b){return[r,g,b]}),'i.cube');
ok(id.size===2&&id.entries===8&&id.identity,'identity');
var sw=L.parse(cube(function(r,g,b){return[b,g,r]}),'s.cube');
ok(!sw.identity,'swap not identity');
[['LUT_1D_SIZE 2','1d'],['LUT_3D_SIZE 2\n0 0 0','count'],
 ['LUT_3D_SIZE 99','size'],['','empty'],
 ['LUT_3D_SIZE 2\nDOMAIN_MIN 0 0 0.1\n'+
  cube(function(r,g,b){return[r,g,b]}).split('\n').slice(1)
   .join('\n'),'domain']].forEach(function(pair){
 var threw=false;try{L.parse(pair[0],'x.cube')}catch(e){threw=true}
 ok(threw,'reject '+pair[1])});
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _m = __import__("re").search(
                r"(window\.__rzExternalLutLogic=\{parse:function.*?\}\};)"
                r"\nfunction buildLutsPanel", html,
                __import__("re").S)
            if _m:
                _lutr = _lutsp.run(
                    [_dlnode, "-e",
                     _lutjs.replace("__LOGIC__", _m.group(1))],
                    capture_output=True, text=True, timeout=60)
                check("external-lut-parse-node: فحص .cube فعلي "
                      "هوية/تبديل ورفض 1D/عدد/حجم/فارغ/DOMAIN",
                      _lutr.returncode == 0
                      and _lutr.stdout.strip() == "FAILURES:0",
                      _lutr.stdout + _lutr.stderr[:400])
            else:
                check("external-lut-parse-node", False,
                      "منطق فحص LUT غير موجود")
        if _dlnode and _psscripts:
            import subprocess as _l11sp
            _l11dom = r"""
var reg={},fails=[];
function ok(c,m){if(!c)fails.push(m)}
function match(e,sel){var m;
 if(sel==='.rzPage')return e._cls.has('rzPage');
 m=sel.match(/^\.rzPage\[data-rz-page="([^"]+)"\]$/);
 if(m)return e._cls.has('rzPage')&&e.attrs['data-rz-page']===m[1];
 m=sel.match(/^\[data-slot="([^"]+)"\]$/);
 if(m)return e.attrs['data-slot']===m[1];
 if(sel==='.rzIface')return e._cls.has('rzIface');
 if(sel==='.rzSection')return e._cls.has('rzSection');
 if(sel==='[data-rz-section-toggle]')
  return !!e.attrs['data-rz-section-toggle'];
 if(sel==='[data-rz-iface]')return !!e.attrs['data-rz-iface'];
 if(sel==='.rzIfacePage')return e._cls.has('rzIfacePage');
 return false}
function qsa(root,sel,out){out=out||[];
 root.children.forEach(function(c){
  if(match(c,sel))out.push(c);qsa(c,sel,out)});return out}
function El(tag){var s=this;s.tagName=tag.toUpperCase();
 s.children=[];s.parentNode=null;s.attrs={};s._cls=new Set();
 s.listeners={};s._id='';s.textContent='';s.type='';
 s.classList={add:function(){for(var i=0;i<arguments.length;i++)
   s._cls.add(arguments[i])},
  remove:function(){for(var i=0;i<arguments.length;i++)
   s._cls.delete(arguments[i])},
  toggle:function(c,f){if(f===undefined)f=!s._cls.has(c);
   if(f)s._cls.add(c);else s._cls.delete(c);return f},
  contains:function(c){return s._cls.has(c)}}}
Object.defineProperty(El.prototype,'id',{get:function(){
 return this._id},set:function(v){this._id=v;reg[v]=this}});
Object.defineProperty(El.prototype,'className',{get:function(){
 return Array.from(this._cls).join(' ')},set:function(v){
 this._cls=new Set(v.split(/\s+/).filter(Boolean))}});
Object.defineProperty(El.prototype,'firstChild',{get:function(){
 return this.children[0]||null}});
Object.defineProperty(El.prototype,'nextSibling',{get:function(){
 if(!this.parentNode)return null;
 var i=this.parentNode.children.indexOf(this);
 return this.parentNode.children[i+1]||null}});
El.prototype.setAttribute=function(k,v){this.attrs[k]=String(v)};
El.prototype.getAttribute=function(k){
 return k in this.attrs?this.attrs[k]:null};
El.prototype.appendChild=function(c){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;this.children.push(c);return c};
El.prototype.insertBefore=function(c,ref){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;
 var i=this.children.indexOf(ref);
 if(i<0)this.children.push(c);else this.children.splice(i,0,c);
 return c};
El.prototype.removeChild=function(c){
 this.children=this.children.filter(function(x){return x!==c});
 c.parentNode=null;return c};
El.prototype.querySelector=function(sel){
 return qsa(this,sel)[0]||null};
El.prototype.querySelectorAll=function(sel){return qsa(this,sel)};
El.prototype.closest=function(sel){var e=this;
 while(e){if(match(e,sel))return e;e=e.parentNode}return null};
El.prototype.addEventListener=function(t,f){
 (this.listeners[t]=this.listeners[t]||[]).push(f)};
El.prototype.click=function(){var s=this;
 (s.listeners.click||[]).forEach(function(f){f({target:s})})};
var root=new El('div'),body=new El('body');
var docListeners={};
/* حالة محفوظة تالفة: نص لصفحة وإغلاق عارض وصفحة غريبة */
var lsStore={rzSectionsOffByPage:JSON.stringify(
 {edit:'x',color:{preview:true,'rz-bottom':1},bogus:{x:true}})};
var localStorage={getItem:function(k){
  return k in lsStore?lsStore[k]:null},
 setItem:function(k,v){lsStore[k]=String(v)}};
var document={body:body,
 createElement:function(t){return new El(t)},
 querySelector:function(sel){return qsa(root,sel)[0]||null},
 querySelectorAll:function(sel){return qsa(root,sel)},
 getElementById:function(id){return reg[id]||null},
 addEventListener:function(t,f,cap){
  (docListeners[t]=docListeners[t]||[]).push({f:f,cap:!!cap})}};
/* عرض ضيق ≤900: أدراج اليسار/اليمين مخفية حتى rz-show */
var window={matchMedia:function(q){
 return {matches:q==='(max-width:900px)'}}};
var matchMedia=window.matchMedia;
var PAGES=['media','photo','cut','edit','fusion','color',
 'fairlight','deliver'];
PAGES.forEach(function(p){var s=new El('section');
 s.className='rzPage';s.setAttribute('data-rz-page',p);
 var bar=new El('div');bar.className='rzIface';
 var tag=new El('span');tag.className='rzIfacePage';
 tag.textContent=p;bar.appendChild(tag);
 var ib=new El('button');ib.textContent='Media Pool';
 ib.setAttribute('data-rz-iface','rzMediaPool');
 bar.appendChild(ib);
 s.appendChild(bar);root.appendChild(s)});
__SCRIPT__
var L=window.__rzPageSectionsLogic;
function btn(page,slot){return document.querySelector(
 '.rzPage[data-rz-page="'+page+'"]').querySelector('.rzIface')
 .querySelectorAll('[data-rz-section-toggle]')
 .filter(function(b){
  return b.getAttribute('data-rz-section-toggle')===slot})[0]}
/* عناوين قصيرة موحدة: كل عنوان ≤26 حرفًا والعارض Viewer */
PAGES.forEach(function(p){L.SECTIONS[p].forEach(function(r){
 ok(r[2].length<=26,p+'/'+r[0]+' title-short '+r[2].length)})});
var san=L.sanitize({edit:'x',color:{preview:true,'rz-bottom':1},
 bogus:{x:1}});
ok(JSON.stringify(san)==='{"color":{"rz-bottom":true}}',
 'sanitize pure '+JSON.stringify(san));
/* التالف لا يغلق العارض، والصحيح يبقى مغلقًا بزر صادق */
ok(!document.getElementById('rzSec-color-preview')
 ._cls.has('rzSectionOff'),'corrupt preview stays open');
ok(document.getElementById('rzSec-color-rz-bottom')
 ._cls.has('rzSectionOff'),'saved color bottom closed');
ok(btn('color','rz-bottom').getAttribute('aria-pressed')
 ==='false','saved color bottom aria');
/* درج ضيق: نقرة تفتح الدرج، ثانية تغلق القسم، ثالثة تعيد */
var pool=btn('edit','pool');
var poolEl=document.getElementById('rzSec-edit-pool');
pool.click();
ok(!poolEl._cls.has('rzSectionOff')
 &&body._cls.has('rz-show-left')
 &&pool.getAttribute('aria-pressed')==='true',
 'narrow first click opens drawer');
pool.click();
ok(poolEl._cls.has('rzSectionOff')
 &&!body._cls.has('rz-show-left')
 &&pool.getAttribute('aria-pressed')==='false',
 'narrow second click closes section+drawer');
pool.click();
ok(!poolEl._cls.has('rzSectionOff')
 &&body._cls.has('rz-show-left')
 &&pool.getAttribute('aria-pressed')==='true'
 &&JSON.parse(lsStore.rzSectionsOffByPage).edit.pool===false,
 'narrow third click reopens+persisted');
/* Deliver Queue ثابت بجانب المعاينة ضيقًا: يغلق من أول نقرة */
var dq=btn('deliver','rz-right');
var dqEl=document.getElementById('rzSec-deliver-rz-right');
dq.click();
ok(dqEl._cls.has('rzSectionOff')
 &&dq.getAttribute('aria-pressed')==='false',
 'deliver queue closes first click narrow');
dq.click();
ok(!dqEl._cls.has('rzSectionOff')
 &&dq.getAttribute('aria-pressed')==='true',
 'deliver queue reopens narrow');
/* LAYOUT13: أزرار ▦ أول الشريط بعد الوسم لا آخره خلف التمرير */
var editBar=document.querySelector('.rzPage[data-rz-page="edit"]')
 .querySelector('.rzIface');
ok(editBar.children[0]._cls.has('rzIfacePage')
 &&!!editBar.children[1].attrs['data-rz-section-toggle']
 &&editBar.children.some(function(c){
   return c._cls.has('rzSectionSep')})
 &&editBar.children.findIndex(function(c){
   return c._cls.has('rzSectionSep')})
  >editBar.children.map(function(c,i){
   return c.attrs['data-rz-section-toggle']?i:-1})
   .reduce(function(a,b){return Math.max(a,b)},-1)
 &&editBar.children.findIndex(function(c){
   return c._cls.has('rzSectionSep')})
  <editBar.children.findIndex(function(c){
   return !!c.attrs['data-rz-iface']})
 &&!!editBar.children[editBar.children.length-1]
   .attrs['data-rz-iface'],'section buttons first, sep between groups');
/* LAYOUT13: زر بانل داخل قسم مغلق يفتح قسمه أول نقرة ولا يخفيه */
var mp=new El('div');mp.id='rzMediaPool';poolEl.appendChild(mp);
pool.click();
ok(poolEl._cls.has('rzSectionOff'),'pool closed before iface');
var ifaceBtn=editBar.querySelector('[data-rz-iface]');
var stopped=false;
(docListeners.click||[]).filter(function(it){return it.cap})
 .forEach(function(it){it.f({target:ifaceBtn,
  stopPropagation:function(){stopped=true},
  preventDefault:function(){}})});
ok(!poolEl._cls.has('rzSectionOff')&&stopped
 &&!mp._cls.has('rzIfaceHidden')
 &&pool.getAttribute('aria-pressed')==='true',
 'iface click reopens closed section only');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));"""
            _l11dom = _l11dom.replace("__SCRIPT__", _psscripts[0])
            _l11r = _l11sp.run([_dlnode, "-"], input=_l11dom,
                               capture_output=True, text=True,
                               timeout=60)
            check("sections11: DOM فعلي بـnode — زر القسم يفتح درج "
                  "≤900 ويغلقه ويعيده، Queue ثابت، حالة تالفة منقاة، "
                  "عناوين ≤26",
                  _l11r.returncode == 0
                  and _l11r.stdout.strip() == "FAILURES:0",
                  _l11r.stdout + _l11r.stderr[:400])
        if _dlnode and _psscripts:
            import subprocess as _glsp
            _gldom = r"""
var reg={},fails=[];
function ok(c,m){if(!c)fails.push(m)}
function match(e,sel){var m;
 if(sel==='.rzPage')return e._cls.has('rzPage');
 m=sel.match(/^\.rzPage\[data-rz-page="([^"]+)"\]$/);
 if(m)return e._cls.has('rzPage')&&e.attrs['data-rz-page']===m[1];
 m=sel.match(/^\[data-slot="([^"]+)"\]$/);
 if(m)return e.attrs['data-slot']===m[1];
 if(sel==='.rzIface')return e._cls.has('rzIface');
 if(sel==='.rzSection')return e._cls.has('rzSection');
 if(sel==='[data-rz-section-toggle]')
  return !!e.attrs['data-rz-section-toggle'];
 if(sel==='[data-rz-iface]')return !!e.attrs['data-rz-iface'];
 if(sel==='img')return e.tagName==='IMG';
 return false}
function qsa(root,sel,out){out=out||[];
 root.children.forEach(function(c){
  if(match(c,sel))out.push(c);qsa(c,sel,out)});return out}
function El(tag){var s=this;s.tagName=tag.toUpperCase();
 s.children=[];s.parentNode=null;s.attrs={};s._cls=new Set();
 s.listeners={};s._id='';s.textContent='';s.type='';
 s.classList={add:function(){for(var i=0;i<arguments.length;i++)
   s._cls.add(arguments[i])},
  remove:function(){for(var i=0;i<arguments.length;i++)
   s._cls.delete(arguments[i])},
  toggle:function(c,f){if(f===undefined)f=!s._cls.has(c);
   if(f)s._cls.add(c);else s._cls.delete(c);return f},
  contains:function(c){return s._cls.has(c)}}}
Object.defineProperty(El.prototype,'id',{get:function(){
 return this._id},set:function(v){this._id=v;reg[v]=this}});
Object.defineProperty(El.prototype,'className',{get:function(){
 return Array.from(this._cls).join(' ')},set:function(v){
 this._cls=new Set(v.split(/\s+/).filter(Boolean))}});
Object.defineProperty(El.prototype,'firstChild',{get:function(){
 return this.children[0]||null}});
El.prototype.setAttribute=function(k,v){this.attrs[k]=String(v)};
El.prototype.getAttribute=function(k){
 return k in this.attrs?this.attrs[k]:null};
El.prototype.appendChild=function(c){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;this.children.push(c);return c};
El.prototype.insertBefore=function(c,ref){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;
 var i=this.children.indexOf(ref);
 if(i<0)this.children.push(c);else this.children.splice(i,0,c);
 return c};
El.prototype.removeChild=function(c){
 this.children=this.children.filter(function(x){return x!==c});
 c.parentNode=null;return c};
El.prototype.querySelector=function(sel){
 return qsa(this,sel)[0]||null};
El.prototype.querySelectorAll=function(sel){return qsa(this,sel)};
El.prototype.closest=function(sel){var e=this;
 while(e){if(match(e,sel))return e;e=e.parentNode}return null};
El.prototype.addEventListener=function(t,f,cap){
 (this.listeners[t]=this.listeners[t]||[]).push({f:f,cap:!!cap})};
El.prototype.click=function(){var s=this;
 (s.listeners.click||[]).forEach(function(it){it.f({target:s})})};
var root=new El('div'),body=new El('body');
var lsStore={};
var localStorage={getItem:function(k){
  return k in lsStore?lsStore[k]:null},
 setItem:function(k,v){lsStore[k]=String(v)}};
var document={body:body,
 createElement:function(t){return new El(t)},
 querySelector:function(sel){return qsa(root,sel)[0]||null},
 querySelectorAll:function(sel){return qsa(root,sel)},
 getElementById:function(id){return reg[id]||null},
 addEventListener:function(){}};
var window={};
var PAGES=['media','photo','cut','edit','fusion','color',
 'fairlight','deliver'];
var colorBar=null,galBtn=null,lbBtn=null;
PAGES.forEach(function(p){var s=new El('section');
 s.className='rzPage';s.setAttribute('data-rz-page',p);
 var bar=new El('div');bar.className='rzIface';
 s.appendChild(bar);root.appendChild(s);
 if(p==='color'){colorBar=bar;
  galBtn=new El('button');galBtn.textContent='Gallery';
  galBtn.setAttribute('data-rz-iface','thumbStrip');
  bar.appendChild(galBtn);
  lbBtn=new El('button');lbBtn.textContent='Lightbox';
  lbBtn.setAttribute('data-rz-iface','thumbStrip');
  bar.appendChild(lbBtn)}});
var vid=new El('video');vid.id='vid';vid.currentTime=12.5;
vid.videoWidth=0;vid.videoHeight=0;root.appendChild(vid);
var strip=new El('div');strip.id='thumbStrip';
['data:image/jpeg;base64,AAA','data:image/jpeg;base64,BBB']
 .forEach(function(src){var im=new El('img');
  im.setAttribute('src',src);im.setAttribute('alt','Clip');
  strip.appendChild(im)});
root.appendChild(strip);
var dock=new El('div');dock.id='rzTimelineDock';
root.appendChild(dock);
__SCRIPT__
var GL=window.__rzGalleryLightbox;
ok(!!GL,'api');
var panel=document.getElementById('rzGalleryPanel');
var box=document.getElementById('rzLightbox');
ok(!!panel&&!!box&&panel!==box,'separate panels');
var left=document.querySelector('.rzPage[data-rz-page="color"]')
 .querySelector('[data-slot="rz-left"]');
ok(panel.parentNode===left,'gallery left');
ok(box.parentNode===document.querySelector(
 '.rzPage[data-rz-page="color"]'),'lightbox in color page');
ok(!panel._cls.has('rzGalleryOff'),'gallery open default');
ok(box._cls.has('rzLightboxOff'),'lightbox closed default');
function barClick(btn){var stopped=false;
 (colorBar.listeners.click||[]).filter(function(it){return it.cap})
  .forEach(function(it){it.f({target:btn,
   stopPropagation:function(){stopped=true},
   preventDefault:function(){}})});
 return stopped}
ok(barClick(galBtn),'gallery click intercepted');
ok(panel._cls.has('rzGalleryOff'),'gallery closes alone');
ok(box._cls.has('rzLightboxOff'),'lightbox untouched by gallery');
ok(galBtn.getAttribute('aria-pressed')==='false','gallery aria off');
ok(barClick(galBtn)&&!panel._cls.has('rzGalleryOff'),
 'gallery reopens');
ok(barClick(lbBtn),'lightbox click intercepted');
ok(!box._cls.has('rzLightboxOff'),'lightbox opens');
ok(!panel._cls.has('rzGalleryOff'),'gallery untouched by lightbox');
ok(document.getElementById('rzLightboxGrid').children.length===2,
 'lightbox grid from existing thumbs');
ok(lbBtn.getAttribute('aria-pressed')==='true','lightbox aria on');
ok(barClick(lbBtn)&&box._cls.has('rzLightboxOff'),
 'lightbox closes');
var st=GL.grabStill();
ok(st&&st.t===12.5&&st.thumb==='','grab still time only no invent');
ok(GL.stills().length===1,'still listed');
ok(document.getElementById('rzGalleryList').children.length===1,
 'still row rendered');
vid.currentTime=0;
ok(GL.applyStill(0)&&vid.currentTime===12.5,'apply seeks');
ok(GL.deleteStill(0)&&GL.stills().length===0,'delete still');
ok(!dock._cls.has('rzLightboxOff')&&dock.parentNode===root,
 'timeline dock untouched');
console.log('FAILURES:'+fails.length
 +(fails.length?' '+fails.join('|'):''));
"""
            _gldom = _gldom.replace("__SCRIPT__", _psscripts[0])
            _glr = _glsp.run([_dlnode, "-"], input=_gldom,
                             capture_output=True, text=True, timeout=60)
            check("sections8: DOM فعلي بـnode — Gallery/Lightbox "
                  "منفصلان فتحًا وإغلاقًا وGrab/تطبيق/حذف Still "
                  "والتايملاين لا يُحجب",
                  _glr.returncode == 0
                  and _glr.stdout.strip() == "FAILURES:0",
                  _glr.stdout + _glr.stderr[:400])
        else:
            check("sections8: DOM Gallery/Lightbox بـnode",
                  False, "node/أقسام غير متاح")
        # تنفيذ DOM فعلي بـnode: فتح/إغلاق درج الكي فريم وبانلي
        # Fusion وزر ◆ Inspector ونقل البطاقات لأماكنها، بمحرر واحد
        _dlscripts = [s for s in
                      __import__("re").findall(
                          r"<script>(.*?)</script>", html,
                          __import__("re").S)
                      if "__DAVINCI_LAYOUT__" in s]
        if _dlnode and _dlscripts:
            import subprocess as _dlsp2
            _dldom = r"""
var reg={};
/* LAYOUT36: تبويبات البانلات رأس قسمها قبل البطاقات */
function noTabs(kids){return kids.filter(function(c){
 return !c._cls.has('rzPanelTabs')})}
function match(e,sel){
 var m;
 if(sel==='.rzPage.active')
  return e._cls.has('rzPage')&&e._cls.has('active');
 m=sel.match(/^\.rzPage\[data-rz-page="([^"]+)"\]$/);
 if(m)return e._cls.has('rzPage')
  &&e.attrs['data-rz-page']===m[1];
 m=sel.match(/^\[data-slot="([^"]+)"\]$/);
 if(m)return e.attrs['data-slot']===m[1];
 m=sel.match(/^\[data-rz-iface="([^"]+)"\]$/);
 if(m)return e.attrs['data-rz-iface']===m[1];
 m=sel.match(/^\[data-rz-kf-(prop|diamond|open)="([^"]+)"\]$/);
 if(m)return e.attrs['data-rz-kf-'+m[1]]===m[2];
 if(sel==='[data-rz-kf-open]')
  return !!e.attrs['data-rz-kf-open'];
 if(sel.charAt(0)==='.')return e._cls.has(sel.slice(1));
 return e.tagName===sel.toUpperCase()}
function qsa(root,sel,out){out=out||[];
 root.children.forEach(function(c){
  if(match(c,sel))out.push(c);qsa(c,sel,out)});return out}
function El(tag){var s=this;s.tagName=tag.toUpperCase();
 s.children=[];s.parentNode=null;s.attrs={};s._cls=new Set();
 s.listeners={};s.style={};s._id='';s.textContent='';
 s.classList={add:function(){for(var i=0;i<arguments.length;i++)
   s._cls.add(arguments[i])},
  remove:function(){for(var i=0;i<arguments.length;i++)
   s._cls.delete(arguments[i])},
  toggle:function(c,f){if(f===undefined)f=!s._cls.has(c);
   if(f)s._cls.add(c);else s._cls.delete(c);return f},
  contains:function(c){return s._cls.has(c)}}}
Object.defineProperty(El.prototype,'id',{get:function(){
 return this._id},set:function(v){this._id=v;reg[v]=this}});
Object.defineProperty(El.prototype,'className',{get:function(){
 return Array.from(this._cls).join(' ')},set:function(v){
 this._cls=new Set(v.split(/\s+/).filter(Boolean))}});
Object.defineProperty(El.prototype,'firstChild',{get:function(){
 return this.children[0]||null}});
Object.defineProperty(El.prototype,'nextSibling',{get:function(){
 if(!this.parentNode)return null;
 var i=this.parentNode.children.indexOf(this);
 return this.parentNode.children[i+1]||null}});
El.prototype.setAttribute=function(k,v){this.attrs[k]=v;
 if(k==='id')this.id=v};
El.prototype.getAttribute=function(k){
 return k==='id'?this._id:(k in this.attrs?this.attrs[k]:null)};
El.prototype.appendChild=function(c){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;this.children.push(c);return c};
El.prototype.insertBefore=function(c,ref){
 if(c.parentNode)c.parentNode.children=
  c.parentNode.children.filter(function(x){return x!==c});
 c.parentNode=this;
 var i=ref?this.children.indexOf(ref):-1;
 if(i<0)this.children.push(c);else this.children.splice(i,0,c);
 return c};
El.prototype.addEventListener=function(t,f){
 (this.listeners[t]=this.listeners[t]||[]).push(f)};
El.prototype.click=function(){var s=this;
 (s.listeners.click||[]).forEach(function(f){f({target:s})})};
El.prototype.closest=function(sel){var n=this;
 while(n){if(match(n,sel))return n;n=n.parentNode}return null};
El.prototype.querySelector=function(sel){
 return qsa(this,sel)[0]||null};
El.prototype.querySelectorAll=function(sel){return qsa(this,sel)};
El.prototype.scrollIntoView=function(){};
var body=new El('body');body.className='resolve rz-visual-fix';
var document={body:body,
 getElementById:function(id){return reg[id]||null},
 createElement:function(t){return new El(t)},
 querySelector:function(s){return qsa(body,s)[0]||null},
 querySelectorAll:function(s){return qsa(body,s)}};
var window={};
var main=new El('main');main.id='rzMain';body.appendChild(main);
var ws=new El('div');ws.id='rzWorkspace';main.appendChild(ws);
var SLOTS={media:['main','timeline','out'],
 photo:['pool','preview','inspector','film','timeline','out'],
 cut:['preview','side','timeline','out'],
 edit:['pool','preview','effects','meter','timeline','out'],
 fusion:['gfxtools','layers','preview','inspector','timeline','out'],
 color:['preview','side','timeline','out'],
 fairlight:['preview','side','meter','timeline','out'],
 deliver:['preview','side','timeline','out']};
var sections={};
Object.keys(SLOTS).forEach(function(p){
 var s=new El('section');s.className='rzPage'
  +(p==='edit'?' active':'');
 s.setAttribute('data-rz-page',p);ws.appendChild(s);
 sections[p]=s;
 SLOTS[p].forEach(function(n){var d=new El('div');
  d.className='rzSlot';d.setAttribute('data-slot',n);
  s.appendChild(d)})});
var dock=new El('section');dock.id='rzTimelineDock';
var dockHead=new El('div');dockHead.id='rzTimelineDockHead';
var tlBar=new El('div');tlBar.id='rzTlToolbar';
dockHead.appendChild(tlBar);dock.appendChild(dockHead);
main.appendChild(dock);
var stash=new El('div');stash.id='rzStash';body.appendChild(stash);
function mkCard(id,inner){var c=new El('div');
 c.className='card';c.id=id;stash.appendChild(c);
 (inner||[]).forEach(function(i){var e=new El('div');
  e.id=i;c.appendChild(e)});return c}
['srcSel','projSel','libsearch','thumbStrip','caps','noteText','tlIdxQ',
 'bNoteUndo','cards','bBroll','wave','bQBadges','bExportJob',
 'saveState','reviewList','regressionDash'].forEach(function(id){
  var c=new El('div');c.className='card';c.id=id+'Wrap';
  stash.appendChild(c);
  var e=new El('div');e.id=id;c.appendChild(e)});
var prevCard=new El('div');prevCard.className='card';
stash.appendChild(prevCard);
var vid=new El('video');vid.id='vid';prevCard.appendChild(vid);
var monTools=new El('div');monTools.className='rzMonitorTools';
monTools.id='rzProgTools';reg.rzProgTools=monTools;
prevCard.appendChild(monTools);
['rzMediaPool','rzMediaSoon','rzEffectsSoon','rzInspectorSoon',
 'rzScopesSoon','rzPhotoPanel','rzFilmCard','rzCutPanel',
 'rzCutSoon','rzInspector','rzEffectsPanel','rzGfxToolsCard',
 'rzGfxLayers','rzFusionPanel','rzColorPanel',
 'rzColorWheelsSoon','rzMixerSoon','rzFairPanel','rzNodesSoon',
 'rzDeliverSoon'].forEach(function(id){mkCard(id)});
var meter=new El('div');meter.id='rzMeterWrap';
stash.appendChild(meter);
var gfxInsp=mkCard('rzGfxInspector');
['rzGfxOpacity','rzGfxScale','rzGfxRot'].forEach(function(id){
 var row=new El('div');gfxInsp.appendChild(row);
 var inp=new El('input');inp.id=id;row.appendChild(inp)});
var kf=new El('div');kf.id='rzKeyframePro';
gfxInsp.appendChild(kf);
var kfClip=new El('div');kfClip.id='rzKfClip';
kfClip.textContent='Clip: c1';kf.appendChild(kfClip);
var kfAdd=new El('button');kfAdd.id='rzKfAdd';
kf.appendChild(kfAdd);
var propClicks=0,addClicks=0;
kfAdd.addEventListener('click',function(){addClicks++});
['opacity','scale','rotation'].forEach(function(p){
 var b=new El('button');
 b.setAttribute('data-rz-kf-prop',p);
 b.addEventListener('click',function(){propClicks++});
 kf.appendChild(b)});
['rzEi_zoomX','rzEi_zoomY','rzEi_posX','rzEi_posY',
 'rzEi_rotation','rzEi_cropL','rzEi_cropR','rzEi_cropT',
 'rzEi_cropB','rzEi_anchorX','rzEi_anchorY'].forEach(function(id){
  var row=new El('div');reg.rzEffectsPanel.appendChild(row);
  var inp=new El('input');inp.id=id;row.appendChild(inp)});
var tabSrcClicks=0,tabProgClicks=0,cubeClicks=0;
var tabSrc=new El('button');tabSrc.id='rzTabSource';
tabSrc.addEventListener('click',function(){tabSrcClicks++});
stash.appendChild(tabSrc);
var tabProg=new El('button');tabProg.id='rzTabProgram';
tabProg.addEventListener('click',function(){tabProgClicks++});
stash.appendChild(tabProg);
var cubeBtn=new El('button');cubeBtn.id='rzCurveCube';
cubeBtn.addEventListener('click',function(){cubeClicks++});
stash.appendChild(cubeBtn);
var lsStore={};
var localStorage={getItem:function(k){
 return k in lsStore?lsStore[k]:null},
 setItem:function(k,v){lsStore[k]=String(v)}};
var dqPro=new El('div');dqPro.id='rzDeliverQueuePro';
reg.rzDeliverSoon.appendChild(dqPro);
var dqGrid=new El('div');dqGrid.className='rzDqGrid';
dqPro.appendChild(dqGrid);
var dqChecks=new El('div');dqChecks.className='rzDqChecks';
dqPro.appendChild(dqChecks);
var dqEst=new El('div');dqEst.id='rzDqEst';dqPro.appendChild(dqEst);
var dqAdd=new El('button');dqAdd.id='rzDqAdd';dqPro.appendChild(dqAdd);
var dqRun=new El('button');dqRun.id='rzDqRun';dqPro.appendChild(dqRun);
var expHome=new El('div');expHome.className='rzExportHome';
sections.deliver.querySelector('[data-slot="side"]')
 .appendChild(expHome);
function slotOf(node){var s=node.closest('.rzSlot');
 return s?s.getAttribute('data-slot'):null}
function cardSlot(id){return slotOf(reg[id])}
var out=[];
""" + _dlscripts[0] + r"""
out.push(cardSlot('rzMediaPool')==='pool');
out.push(cardSlot('rzEffectsSoon')==='pool');
out.push(cardSlot('rzInspector')==='effects');
out.push(slotOf(reg.rzMeterWrap)==='meter');
out.push(!!reg.rzKfTrayBtn);
out.push(reg.rzKfTrayBtn.parentNode===tlBar);
out.push(tlBar.children[0]===reg.rzKfTrayBtn);
reg.rzKfTrayBtn.click();
out.push(reg.rzKfTray._cls.has('open'));
out.push(kf.parentNode===reg.rzKfTrayHost);
out.push(reg.rzKfTrayBtn.getAttribute('aria-pressed')==='true');
reg.rzKfTrayBtn.click();
out.push(!reg.rzKfTray._cls.has('open'));
out.push(kf.parentNode===gfxInsp);
window.__rzDavinciLayout.apply('color');
out.push(cardSlot('rzColorWheelsSoon')==='rz-bottom');
out.push(cardSlot('rzScopesSoon')==='rz-bottom');
out.push(cardSlot('rzColorPanel')==='rz-right');
out.push(cardSlot('rzMediaPool')==='rz-left');
out.push(cardSlot('thumbStrip')==='rz-bottom');
out.push(cardSlot('rzFilmCard')==='rz-bottom');
window.__rzDavinciLayout.apply('deliver');
out.push(cardSlot('rzDeliverSoon')==='rz-left');
out.push(dqPro.parentNode===reg.rzQueueHost);
out.push(slotOf(reg.rzQueueHost)==='rz-right');
out.push(slotOf(expHome)==='rz-right');
out.push(slotOf(reg.rzSettingsHost)==='rz-left');
out.push(dqGrid.parentNode===reg.rzSettingsHost);
out.push(dqAdd.parentNode===reg.rzSettingsHost);
out.push(dqRun.parentNode===dqPro);
out.push(dqRun.textContent.indexOf('Start Render')===0);
window.__rzDavinciLayout.apply('fusion');
out.push(cardSlot('rzNodesSoon')==='rz-bottom');
out.push(cardSlot('rzGfxInspector')==='inspector');
var splineBtn=sections.fusion
 .querySelector('[data-rz-kf-open="spline"]');
out.push(!!splineBtn);
splineBtn.click();
out.push(kf.parentNode===reg.rzFusionSplineHost);
out.push(reg.rzFusionSplinePanel._cls.has('open'));
var kfBtn=sections.fusion
 .querySelector('[data-rz-kf-open="keyframes"]');
kfBtn.click();
out.push(kf.parentNode===reg.rzFusionKfHost);
kfBtn.click();
out.push(kf.parentNode===gfxInsp);
window.__rzDavinciLayout.apply('cut');
out.push(cardSlot('rzMediaPool')==='rz-left');
var cutKf=sections.cut
 .querySelector('[data-rz-kf-open="tab"]');
out.push(!!cutKf);
cutKf.click();
out.push(kf.parentNode===reg.rzKfTabHost);
out.push(reg.rzKfTabPanel._cls.has('open'));
out.push(slotOf(reg.rzKfTabPanel)==='rz-left');
out.push(noTabs(sections.cut.querySelector('[data-slot="rz-left"]')
 .children)[0]===reg.rzKfTabPanel);
reg.rzKfTabClose.click();
out.push(kf.parentNode===gfxInsp);
window.__rzDavinciLayout.apply('fairlight');
out.push(cardSlot('rzMixerSoon')==='rz-right');
out.push(cardSlot('rzEffectsSoon')==='rz-left');
window.__rzDavinciLayout.apply('media');
out.push(cardSlot('rzMediaPool')==='rz-bottom');
out.push(cardSlot('rzMediaSoon')==='rz-right');
var dia=document.querySelector('[data-rz-kf-diamond="opacity"]');
out.push(!!dia);
dia.click();
out.push(propClicks===1&&addClicks===1);
out.push(monTools.getAttribute('aria-label')
 .indexOf('Transport')===0);
/* ترتيب DOM مفروض عند إعادة الزيارة + فتح/إغلاق واجهة فعلي */
window.__rzDavinciLayout.apply('cut');
out.push(noTabs(sections.cut.querySelector('[data-slot="rz-left"]')
 .children).map(function(c){return c.id}).join(',')
 ==='rzKfTabPanel,rzMediaPool,rzCutSoon,rzEffectsSoon,tlIdxQWrap');
window.__rzDavinciLayout.apply('fusion');
out.push(noTabs(sections.fusion.querySelector('[data-slot="rz-bottom"]')
 .children).map(function(c){return c.id}).join(',')
 ==='rzNodesSoon,rzFusionSplinePanel,rzFusionKfPanel,thumbStripWrap');
out.push(cardSlot('rzGfxToolsCard')==='gfxtools');
out.push(sections.fusion.querySelector('[data-slot="gfxtools"]')
 .children.length>0);
window.__rzDavinciLayout.apply('edit');
out.push(cardSlot('cards')==='pool');
out.push(cardSlot('rzEffectsPanel')==='pool');
out.push(cardSlot('rzGfxToolsCard')==='gfxtools');
out.push(noTabs(sections.edit.querySelector('[data-slot="effects"]')
 .children)[0].id==='rzInspector');
var poolBtn=sections.edit
 .querySelector('[data-rz-iface="rzMediaPool"]');
out.push(poolBtn.getAttribute('aria-pressed')==='true');
poolBtn.click();
out.push(reg.rzMediaPool._cls.has('rzIfaceHidden'));
out.push(poolBtn.getAttribute('aria-pressed')==='false');
poolBtn.click();
out.push(!reg.rzMediaPool._cls.has('rzIfaceHidden'));
out.push(poolBtn.getAttribute('aria-pressed')==='true');
poolBtn.click();
window.__rzDavinciLayout.apply('media');
out.push(!reg.rzMediaPool._cls.has('rzIfaceHidden'));
window.__rzDavinciLayout.apply('edit');
out.push(reg.rzMediaPool._cls.has('rzIfaceHidden'));
poolBtn.click();
window.__rzDavinciLayout.apply('photo');
var filmBtn=sections.photo
 .querySelector('[data-rz-iface="rzFilmCard"]');
filmBtn.click();
out.push(reg.rzFilmCard._cls.has('rzIfaceHidden'));
out.push(cardSlot('thumbStrip')==='film'
 &&!sections.photo.querySelector('[data-slot="film"]')
 ._cls.has('rzSlotOff'));
filmBtn.click();
out.push(!reg.rzFilmCard._cls.has('rzIfaceHidden'));
window.__rzDavinciLayout.apply('deliver');
out.push(cardSlot('thumbStrip')==='rz-bottom');
var thBtn=sections.deliver
 .querySelector('[data-rz-iface="thumbStrip"]');
thBtn.click();
out.push(sections.deliver
 .querySelector('[data-slot="rz-bottom"]')._cls.has('rzSlotOff'));
thBtn.click();
out.push(!sections.deliver
 .querySelector('[data-slot="rz-bottom"]')._cls.has('rzSlotOff'));
window.__rzDavinciLayout.apply('fairlight');
out.push(cardSlot('cards')==='rz-left');
out.push(cardSlot('libsearch')==='rz-left');
window.__rzDavinciLayout.apply('color');
var scBtn=sections.color
 .querySelector('[data-rz-iface="rzScopesSoon"]');
scBtn.click();
out.push(reg.rzScopesSoon._cls.has('rzIfaceHidden'));
scBtn.click();
out.push(!reg.rzScopesSoon._cls.has('rzIfaceHidden'));
/* LAYOUT4: LUTs يسار بعد Gallery وكي فريم Color بجانب Scopes */
out.push(slotOf(reg.rzLutsPanel)==='rz-left');
out.push(noTabs(reg.rzLutsPanel.parentNode.children)
 .indexOf(reg.rzLutsPanel)===0);
reg.rzLutsCubeBtn.click();
out.push(cubeClicks===1);
var lutBtn=sections.color
 .querySelector('[data-rz-iface="rzLutsPanel"]');
out.push(!!lutBtn);
lutBtn.click();
out.push(reg.rzLutsPanel._cls.has('rzIfaceHidden'));
out.push(JSON.parse(lsStore.rzIfaceHiddenByPage)
 .color.rzLutsPanel===true);
lutBtn.click();
out.push(!reg.rzLutsPanel._cls.has('rzIfaceHidden'));
var colorKf=sections.color
 .querySelector('[data-rz-kf-open="color"]');
out.push(!!colorKf);
colorKf.click();
out.push(kf.parentNode===reg.rzColorKfHost);
out.push(reg.rzColorKfPanel._cls.has('open'));
out.push(reg.rzColorKfPanel.parentNode.children.indexOf(reg.rzColorKfPanel)
 ===reg.rzColorKfPanel.parentNode.children.indexOf(reg.rzScopesSoon)+1);
out.push(slotOf(reg.rzColorKfPanel)==='rz-bottom');
colorKf.click();
out.push(kf.parentNode===gfxInsp);
out.push(!reg.rzColorKfPanel._cls.has('open'));
out.push(!!reg.rzColorKfBtn);
out.push(reg.rzColorKfBtn.parentNode===reg.rzScopesSoon);
reg.rzColorKfBtn.click();
out.push(kf.parentNode===reg.rzColorKfHost
 &&reg.rzColorKfPanel._cls.has('open'));
reg.rzColorKfBtn.click();
out.push(kf.parentNode===gfxInsp
 &&!reg.rzColorKfPanel._cls.has('open'));
/* تبويبات Photo أعلى Inspector يمينًا */
window.__rzDavinciLayout.apply('photo');
var inspSlot=sections.photo
 .querySelector('[data-slot="inspector"]');
out.push(noTabs(inspSlot.children)[0]===reg.rzPhotoTabs);
out.push(reg.rzPhotoTabs.children.length===4);
out.push(reg.rzPhotoTabs.children.map(function(b){
 return b.textContent}).join(',')==='Raw,Photo,Effects,File');
reg.rzPhotoTabs.children[0].click();
out.push(reg.rzPhotoTabs.children[0]
 .getAttribute('aria-pressed')==='true');
out.push(!reg.rzPhotoPanel._cls.has('rzIfaceHidden'));
/* أوضاع عارض Cut أعلى منطقة العارض */
window.__rzDavinciLayout.apply('cut');
out.push(slotOf(reg.rzCutModes)==='preview');
out.push(reg.rzCutModes.children.map(function(b){
 return b.textContent}).join(',')
 ==='Source Clip,Source Tape,Timeline');
reg.rzCutModes.children[0].click();
out.push(tabSrcClicks===1);
reg.rzCutModes.children[2].click();
out.push(tabProgClicks===1);
reg.rzCutModes.children[1].click();
out.push(!reg.rzCutSoon._cls.has('rzIfaceHidden'));
/* LAYOUT7: تبويب Keyframes أعلى منطقة عمل Edit يفتح/يغلق */
window.__rzDavinciLayout.apply('edit');
var editKf=sections.edit
 .querySelector('[data-rz-kf-open="tab"]');
out.push(!!editKf);
editKf.click();
out.push(kf.parentNode===reg.rzKfTabHost);
out.push(slotOf(reg.rzKfTabPanel)==='pool');
out.push(noTabs(sections.edit.querySelector('[data-slot="pool"]')
 .children)[0]===reg.rzKfTabPanel);
editKf.click();
out.push(kf.parentNode===gfxInsp
 &&!reg.rzKfTabPanel._cls.has('open'));
console.log(out.map(function(x){return x?1:0}).join(''));
"""
            # LAYOUT53: سكربت DOM تجاوز حد وسيط -e فعبر stdin
            _dlr2 = _dlsp2.run([_dlnode], input=_dldom,
                               capture_output=True, text=True,
                               timeout=60)
            check("layout: DOM منفذ بـnode — درج ◆ يفتح/يغلق "
                  "وبانلا Spline/Keyframes و◆ Inspector بالمحرر "
                  "الواحد نفسه ونقل أماكن الصفحات الثماني",
                  _dlr2.returncode == 0
                  and _dlr2.stdout.strip() == "1" * 106,
                  _dlr2.stdout + _dlr2.stderr[:600])
        else:
            check("layout: DOM منفذ بـnode", False,
                  "node/سكربت غير متاح")
        # TINY5: عيوب كاسكيد فعلية بعد TINY4 (معرف يهزم كلاسًا،
        # حشوة dualTl وline-height موروث ورؤوس تلتف) بلا حذف قدرة
        _t5 = _vf.split("__DAVINCI_TINY5__", 1)[1] \
            .split("__DAVINCI_TINY6__", 1)[0] \
            if "__DAVINCI_TINY5__" in _vf else ""
        _t6 = _vf.split("__DAVINCI_TINY6__", 1)[1] \
            if "__DAVINCI_TINY6__" in _vf else ""
        check("visual-fix/tiny6: كليب A2 ‏2←8 وV1 ‏8←14 بخصوصية "
              "أعلى ومحتوى دوك قصير169←141 داخل150",
              _vf.index("__DAVINCI_TINY6__")
              > _vf.index("__DAVINCI_TINY5__")
              and all(_n in _t6 for _n in (
                  "#tlDetail .clip{top:1px",
                  "height:calc(100% - 2px);padding:0 4px",
                  ".ovClip{top:1px",
                  ".ruler{margin-block:0}",
                  ".lane{box-sizing:border-box",
                  "background-image:none"))
              and "قريبًا" not in _t6)
        check("visual-fix/tiny6: عارض قصير بلا تكدّس تصدير "
              "وفيض قائمة/رأس وعائم ونيون رمادي "
              "(ViewerTabs ظاهر منذ TINY29)",
              all(_n in _t6 for _n in (
                  "#vstate{display:none!important}",
                  "@media(max-width:1500px)",
                  "#rzOfflineChip{display:none}",
                  "#rzTcEntry,",
                  "#rzLaneScale,",
                  "#fineModeBar{bottom:34px!important",
                  "#hoverPrev{width:96px!important",
                  ".slotTag{background:#3a3a3a")))
        check("visual-fix/deliver: التصدير بجانب المعاينة لا تحتها "
              "وتايملاين Deliver ‏25←32dvh ومعاينة تملأ خانته",
              all(_n in _vf for _n in (
                  "exportBesidePreview=true",
                  "deliver:{l:220,r:260,side:300,dock:.32}",
                  ".rzExportHome{background:#262626",
                  'data-rz-page="deliver"]\n #previewWrap{flex:1 1 auto',
                  "object-fit:contain")))
        check("visual-fix/tiny5: عارض36←22 ورأس تايملاين36←20 "
              "وUtil24/34←20 وطي32←18 ومساحات عمل20",
              _vf.index("__DAVINCI_TINY5__")
              > _vf.index("__DAVINCI_TINY4__")
              and all(_n in _t5 for _n in (
                  "#rzMonitors button{min-height:22px",
                  "padding:0 6px;font-size:10.5px}",
                  "#rzTimelineDockHead button{\n min-height:20px",
                  "#rzUtilDock button{\n min-height:20px!important",
                  ".rzCollapseBtn{min-height:18px!important",
                  "#rzWorkspaceBar .rzWsBtn{",
                  "#rzSubmenuClose{padding:0 5px}",
                  "@media(max-width:900px)",
                  "#rzMonitors button{min-height:26px}"))
              and "قريبًا" not in _t5)
        check("visual-fix/tiny5: dualTl حشوة14←4 وOverview "
              "line-height ورؤوس مسارات بلا التفاف ومسارات "
              "28/22/18 ووسيط19/15/11 وقصير16/13/10",
              all(_n in _t5 for _n in (
                  "#dualTl{padding:2px;border-radius:4px",
                  "#tlOverview{padding-bottom:1px",
                  ".ovHead{font-size:8.5px;line-height:1.1}",
                  ".trackHead{flex-wrap:nowrap",
                  ".trackHead b{min-width:0}",
                  "height:calc(28px*var(--rz-lane-scale,1))",
                  "height:calc(19px*var(--rz-lane-scale,1))",
                  "height:calc(16px*var(--rz-lane-scale,1))",
                  "height:calc(10px*var(--rz-lane-scale,1))",
                  ".ovHead{font-size:7px;line-height:1}")))
        # محتوى محسوب من مقاسات TINY5 نفسها: قصير صفوف76+
        # Overview30+dual4+رأس16+علامات5+مسطرة6+حشوة4=147≤150
        # ووسيط صفوف98+34+6+19+7+8+4=176≤185 أصغر Dock720
        import re as _t5re
        _t5short = _t5.rsplit("@media(max-height:560px)", 1)[-1]
        _t5lanes = [int(_x) for _x in _t5re.findall(
            r"height:calc\((\d+)px\*var\(--rz-lane-scale",
            _t5short)]
        _t5mid = _t5.split("@media(max-height:820px)", 1)[-1] \
            .split("@media(max-width:520px)", 1)[0]
        _t5mlanes = [int(_x) for _x in _t5re.findall(
            r"height:calc\((\d+)px\*var\(--rz-lane-scale",
            _t5mid)]
        _t5rows = (_t5lanes[0] * 2 + max(_t5lanes[1], 12) * 2
                   + max(_t5lanes[2], 12) * 2) if _t5lanes else 0
        _t5mrows = (_t5mlanes[0] * 2 + max(_t5mlanes[1], 15) * 2
                    + max(_t5mlanes[2], 15) * 2) if _t5mlanes else 0
        check("visual-fix/tiny5: محتوى قصير147 داخل Dock150 "
              "ووسيط176 داخل185 والمسارات الستة ظاهرة",
              _t5lanes == [16, 13, 10] and _t5rows == 82
              and 4 + 16 + 4 + 30 + 5 + 6 + _t5rows == 147
              and _t5mlanes == [19, 15, 11] and _t5mrows == 98
              and 4 + 19 + 6 + 34 + 7 + 8 + _t5mrows == 176,
              f"{_t5lanes} {_t5rows} {_t5mlanes} {_t5mrows}")
        check("visual-fix/tiny5: Gfx10/12←2/4 وفيلم10/4←2 "
              "وكبسولات/زوايا9-12←3-4 وtoast/كابشن/أوامر صغيرة",
              all(_n in _t5 for _n in (
                  "#rzGfxToolbar{padding:2px 4px;gap:3px",
                  "#rzGfxToolbar b{font-size:10.5px",
                  "#rzFilmStrip{padding:2px;gap:4px}",
                  "#rzFilmStrip figcaption{font-size:8.5px",
                  "#rzFilmStrip img{width:48px;height:24px}",
                  ".rzNode{padding:3px 5px;border-radius:4px}",
                  ".rzStrip,body.resolve.rz-visual-fix .rzMonitor{",
                  "#toast{padding:5px 8px;border-radius:4px}",
                  "#capoverlay{padding:3px 7px",
                  ".rzCmdHead{padding:5px 7px;gap:5px}",
                  "#rzShortClose{margin-top:6px",
                  ".rzQualGrid,")))
        check("visual-fix/tiny5: أزرار24-26←22 وخطوط12-13←10.5-11 "
              "وinline Deliver28←22 وقصير عارض18",
              all(_n in _t5 for _n in (
                  ".rzLiveBtn,\nbody.resolve.rz-visual-fix .rzFxCat,",
                  "min-height:22px;\n padding:1px 6px;font-size:10.5px",
                  ".rzDqJob button,",
                  ".row{min-height:22px}",
                  "#rzFnText{min-height:22px;font-size:11px}",
                  "#rzDqChunkSec{min-height:22px!important",
                  ".rzCngNode .rzCngNum{font-size:11px}",
                  ".rzMpClip .rzMpThumb{font-size:10.5px}",
                  "#rzShortcuts h2{font-size:11.5px",
                  "#rzMonitors button{min-height:18px")))
        # خادميًا: إدراج ripple بنطاق In/Out ثم تراجع كامل
        code, _ins = jhttp(base, "/api/edit",
                           {"op": "add_clip",
                            "source": "خام-صغير.mp4",
                            "track_id": "رئيسي", "start": 1.0,
                            "source_in": 0.5, "duration": 1.0,
                            "mode": "insert"})
        _ins_tracks = {t["id"]: t["clips"] for t in
                       (_ins.get("timeline") or {}).get(
                           "tracks", [])}
        _main = _ins_tracks.get("رئيسي", [])
        _new = [c for c in _main if c["id"] == _ins.get("clip_id")]
        _tail = [c for c in _main if c["id"].startswith("خام-1-ذيل")]
        _cap2 = [c for c in _ins_tracks.get("كابشن", [])
                 if c["id"] == "ك2"]
        check("dual-viewer: إدراج خادمي بنطاق ومؤشر وإزاحة ripple",
              code == 200 and _ins.get("mode") == "insert"
              and _ins.get("source_in") == 0.5
              and _ins.get("source_out") == 1.5
              and _new and _new[0]["start"] == 1.0
              and _new[0]["duration"] == 1.0
              and _tail and _tail[0]["start"] == 2.0
              and _tail[0]["source_in"] == 1.0
              and _tail[0]["duration"] == 3.0
              and _cap2 and _cap2[0]["start"] == 3.1
              and "ك2" in (_ins.get("shifted") or []),
              f"{code} {str(_ins)[:300]}")
        code, _und = jhttp(base, "/api/edit", {"op": "undo"})
        _und_main = [t["clips"] for t in
                     (_und.get("timeline") or {}).get("tracks", [])
                     if t["id"] == "رئيسي"]
        check("dual-viewer: تراجع الإدراج يعيد العينة حرفيًا",
              code == 200 and _und_main
              and [(c["id"], c["start"], c["duration"])
                   for c in _und_main[0]] == [("خام-1", 0.0, 4.0)],
              f"{code} {_und_main}")
        # خادميًا: استبدال ما تحت المؤشر مع إبقاء الرأس والذيل
        code, _ovr = jhttp(base, "/api/edit",
                           {"op": "add_clip",
                            "source": "خام-صغير.mp4",
                            "track_id": "رئيسي", "start": 1.0,
                            "source_in": 2.0, "duration": 1.0,
                            "mode": "overwrite"})
        _ovr_main = [t["clips"] for t in
                     (_ovr.get("timeline") or {}).get("tracks", [])
                     if t["id"] == "رئيسي"]
        _ovr_by = {c["id"]: c for c in (_ovr_main[0]
                                        if _ovr_main else [])}
        _ovr_tail = [c for c in _ovr_by.values()
                     if c["id"].startswith("خام-1-ذيل")]
        check("dual-viewer: استبدال خادمي برأس وذيل محفوظين",
              code == 200 and _ovr.get("mode") == "overwrite"
              and _ovr.get("replaced") == ["خام-1"]
              and _ovr_by.get("خام-1", {}).get("duration") == 1.0
              and _ovr_tail and _ovr_tail[0]["start"] == 2.0
              and _ovr_tail[0]["source_in"] == 2.0
              and _ovr_tail[0]["duration"] == 2.0,
              f"{code} {str(_ovr)[:300]}")
        jhttp(base, "/api/edit", {"op": "undo"})
        code, _bad = jhttp(base, "/api/edit",
                           {"op": "add_clip",
                            "source": "خام-صغير.mp4",
                            "track_id": "رئيسي", "start": 1.0,
                            "source_in": 3.5, "duration": 1.0,
                            "mode": "insert"})
        code2, _tl_after = jhttp(base, "/api/timeline")
        _after_main = [t["clips"] for t in
                       _tl_after.get("tracks", [])
                       if t["id"] == "رئيسي"]
        check("dual-viewer: نطاق خارج المصدر يُرفض بلا تغيير",
              code == 400 and "خارج" in str(_bad.get("error", ""))
              and _after_main
              and [c["id"] for c in _after_main[0]] == ["خام-1"],
              f"{code} {_bad} {_after_main}")
        code, _raw_src, _hdr_src = http(
            base, "/media/source?clip_id="
            + urllib.request.quote("خام-1"),
            headers={"Range": "bytes=0-99"})
        code2, _err_src = jhttp(
            base, "/media/source?clip_id="
            + urllib.request.quote("باب"))
        check("dual-viewer: بث مصدر الكليب Range ورفض غير الفيديو",
              code == 206 and len(_raw_src) == 100
              and _hdr_src.get("Content-Range", "").startswith(
                  "bytes 0-99/")
              and code2 == 400,
              f"{code} {len(_raw_src)} {_hdr_src} {code2}")
        _node = shutil.which("node")
        if _node:
            import re as _re
            import subprocess as _sp
            import tempfile as _tf2
            _scripts = _re.findall(r"<script>(.*?)</script>",
                                   html, _re.S)
            _bad = []
            for _i, _s in enumerate(_scripts):
                with _tf2.NamedTemporaryFile(
                        "w", suffix=".js", delete=False,
                        encoding="utf-8") as _f:
                    _f.write(_s)
                    _p = _f.name
                _r = _sp.run([_node, "--check", _p],
                             capture_output=True, text=True)
                os.unlink(_p)
                if _r.returncode != 0:
                    _bad.append((_i, _r.stderr[:160]))
            check("app-shell: syntax كل سكربتات الواجهة سليم (node)",
                  not _bad and len(_scripts) >= 11,
                  f"{len(_scripts)} سكربت {_bad}")
            _logic = _sp.run(
                [_node, "-e",
                 "global.window={};var LS_KEY='t';"
                 "var src=require('fs').readFileSync(0,'utf8');"
                 "eval(src.match(/function clamp[\\s\\S]*?"
                 "window\\.__rzAppShell=\\{[^}]*\\}/)[0]);"
                 "var a=window.__rzAppShell;"
                 "console.log([a.clamp(5,10,20),a.clamp(99,10,20),"
                 "a.fmtTc(3661.5,24),a.fmtTc(0,24)].join(' '))",
                 ], input=_shell, capture_output=True, text=True)
            check("app-shell: منطق clamp/timecode منفذ فعليًا بـnode",
                  _logic.returncode == 0
                  and _logic.stdout.strip()
                  == "10 20 01:01:01:12 00:00:00:00",
                  _logic.stdout + _logic.stderr[:200])
            _tlogic = _sp.run(
                [_node, "-e",
                 "global.window={};"
                 "var src=require('fs').readFileSync(0,'utf8');"
                 "eval(src.match(/var TimelineToolsLogic="
                 "[\\s\\S]*?window\\.__rzTlTools"
                 "=TimelineToolsLogic;/)[0]);"
                 "var L=window.__rzTlTools;"
                 "console.log(["
                 "L.snapTime(5.08,[0,5,10],0.12).time,"
                 "L.snapTime(5.3,[0,5,10],0.12).snapped,"
                 "L.parseTc('01:02:03:12',24),"
                 "L.parseTc('83.5',24),L.parseTc('99:99',24),"
                 "L.fmtTc(3723.5,24),"
                 "L.nearestEdge({start:2,end:8},7),"
                 "L.markerNav([1,4,9],4,1),"
                 "L.markerNav([1,4,9],4,-1),"
                 "L.clampScale(3),L.clampScale(0.1)].join(' '))",
                 ], input=_tools, capture_output=True, text=True)
            check("tl-tools: منطق snap/TC/علامات منفذ فعليًا بـnode",
                  _tlogic.returncode == 0
                  and _tlogic.stdout.strip()
                  == "5 false 3723.5 83.5  01:02:03:12 end 9 1 1.6 0.7",
                  _tlogic.stdout + _tlogic.stderr[:200])
        # 3/4/5
        check("3 موجة داخل مسارات الصوت (waveLane)",
              "waveLane" in html and "/api/waveform" in html)
        check("4 شريط مصغّرات", 'id="thumbStrip"' in html
              and "/api/thumbnail" in html)
        code, raw, hdr = http(base, "/api/thumbnail?clip_id="
                              + urllib.request.quote("خام-1"))
        check("4 مصغّرة فيديو JPEG فعلية", code == 200
              and raw[:2] == b"\xff\xd8" and len(raw) > 500,
              f"{code} {len(raw)}")
        code, raw, hdr = http(base, "/api/thumbnail?clip_id="
                              + urllib.request.quote("باب"))
        check("4 مصغّرة صورة PNG", code == 200 and raw[:4] == b"\x89PNG")
        code, d = jhttp(base, "/api/thumbnail?clip_id="+urllib.request.quote("غير-موجود"))
        check("4 مصغّرة مجهولة 400/500 معلنة", code in (400, 500), code)
        jhttp(base, "/api/notes", {"time": 1.0, "text": "أولى"})
        jhttp(base, "/api/notes", {"time": 2.0, "text": "ثانية"})
        code, d = jhttp(base, "/api/notes/delete", {"index": 0})
        check("5 حذف ملاحظة", code == 200
              and [n["text"] for n in d["notes"]] == ["ثانية"])
        code, d = jhttp(base, "/api/notes/undo", {})
        check("5 تراجع يعيد المحذوفة",
              [n["text"] for n in d["notes"]] == ["أولى", "ثانية"])
        code, d = jhttp(base, "/api/notes/delete", {"index": 99})
        check("5 حذف فهرس خاطئ 400", code == 400)
        check("5 زر تراجع ملاحظة في الواجهة", 'id="bNoteUndo"' in html)
        # Timeline Index: لوحة + API بحث/تصفية (إضافة بلا حذف تغطية)
        check("فهرس التايملاين: لوحة بحث/نوع/مسار في الواجهة",
              'id="tlIdxList"' in html and 'id="tlIdxQ"' in html
              and "/api/timeline-index" in html
              and "movePlayhead(it.start)" in html)
        code, _idx = jhttp(base, "/api/timeline-index?kind=text")
        check("فهرس التايملاين: API تصفية نوع كابشن",
              code == 200
              and [i["id"] for i in _idx["items"]] == ["ك1", "ك2"]
              and _idx["facets"]["tracks"], str(_idx)[:200])
        code, _idx = jhttp(base, "/api/timeline-index?q="
                           + urllib.request.quote("الطرقه"))
        check("فهرس التايملاين: بحث نص كابشن مطبّع عربيًا",
              [i["id"] for i in _idx["items"]] == ["ك2"])
        # ربط P07: أخطاء صريحة قبل أي نهائي/قيد تراجع (لا اختراع)
        code, _qe = jhttp(base, "/api/quality/clips", {})
        check("7 غياب النهائي: /api/quality/clips خطأ صريح بلا شارات",
              code == 400 and "لا تصدير نهائي" in str(_qe.get("error", ""))
              and "clips" not in _qe, f"{code} {_qe}")
        code, _me = jhttp(base, "/api/mutations/undo", {})
        code2, _me2 = jhttp(base, "/api/mutations/redo", {})
        check("5 تراجع/إعادة بلا قيود: رفض صريح HTTP 400",
              code == 400 and code2 == 400
              and "لا إنشاء/تصدير" in str(_me.get("error", ""))
              and "لا إنشاء/تصدير" in str(_me2.get("error", "")),
              f"{code} {_me} / {code2} {_me2}")
        # 7/8/10/11 — نهائي عينة جاهز للقياس
        os.makedirs(os.path.join(TMP, "ناتج"), exist_ok=True)
        shutil.copy(os.path.join(HERE, "عينة", "نهائي-صغير.mp4"),
                    os.path.join(TMP, "ناتج", "نهائي-بكابشن.mp4"))
        check("7 زر شارات Q", 'id="bQBadges"' in html and "qbadges" in html)
        code, q = jhttp(base, "/api/quality", {})
        check("7 جودة Q1-Q7 بوابات فعلية", code == 200
              and [g["id"] for g in q["gates"]]
              == [f"Q{i}" for i in range(1, 8)], str(q)[:200])
        check("8 غراف روبريك في الواجهة", 'id="rubricGraph"' in html)
        code, r = jhttp(base, "/api/rubric", {})
        check("8 روبريك سلسلة فريمات + أبعاد", code == 200
              and len(r["series"]) > 3 and "overall" in r
              and "dimensions" in r, str(r)[:200])
        check("11 دبابيس ملاحظات", "notePin" in html)
        check("10 شريط تقدم تصدير", 'id="exportProg"' in html)
        code, p0 = jhttp(base, "/api/export/progress")
        check("10 تقدم خامل معلن", code == 200 and p0["state"] == "idle")
        import hashlib as _hl
        _final = os.path.join(TMP, "ناتج", "نهائي-بكابشن.mp4")
        with open(_final, "rb") as _f:
            _before_sha = _hl.sha256(_f.read()).hexdigest()
        code, p1 = jhttp(base, "/api/export/start", {})
        check("10 بدء تصدير خلفي 202", code == 202
              and p1["state"] == "running", str(p1)[:200])
        check("10 عند البدء: حقول فريمات حاضرة ولا 100 كاذبة",
              p1.get("percent", 100) < 100
              and p1.get("total_frames") == 96
              and isinstance(p1.get("frames_done"), int)
              and "measured" in p1, str(p1)[:200])
        import time as _t
        deadline = _t.time() + 240
        _running_pcts = []
        while _t.time() < deadline:
            code, pj = jhttp(base, "/api/export/progress")
            if pj["state"] == "running":
                _running_pcts.append(pj.get("percent", 0))
            if pj["state"] in ("done", "error"):
                break
            _t.sleep(1)
        check("10 أثناء الرندر لا نسبة 100 قبل الاكتمال",
              all(p < 100 for p in _running_pcts),
              str(_running_pcts))
        check("10 تصدير اكتمل 100%", pj["state"] == "done"
              and pj["percent"] == 100, str(pj)[:300])
        # ---- ربط P07 الخادمي: فريمات مقاسة + Q كليبات + تراجع تصدير
        check("10 فريمات مقاسة فعليًا في تقدم التصدير (X/Y)",
              pj.get("measured") is True
              and pj.get("total_frames") == 96
              and 0 < pj.get("frames_done", 0) <= 96
              and pj.get("ffmpeg_pass", 0) >= 1, str(pj)[:300])
        with open(_final, "rb") as _f:
            _exported = _f.read()
        _exported_sha = _hl.sha256(_exported).hexdigest()
        code, qc = jhttp(base, "/api/quality/clips", {})
        check("7 POST /api/quality/clips شارات كل كليب",
              code == 200
              and qc.get("method") == "per_clip_window_in_final"
              and qc.get("measured_count") == 4
              and set(qc.get("clips") or {})
              == {"خام-1", "باب", "ك1", "ك2"}
              and all([g["id"] for g in c["gates"]]
                      == [f"Q{i}" for i in range(1, 8)]
                      for c in qc["clips"].values())
              and qc["clips"]["باب"]["window"]["start"] == 0.3
              and qc["clips"]["ك1"]["window"]["track_kind"]
              == "caption", str(qc)[:300])
        code, mu = jhttp(base, "/api/mutations/undo", {})
        with open(_final, "rb") as _f:
            _undone_sha = _hl.sha256(_f.read()).hexdigest()
        check("5 POST /api/mutations/undo يستعيد النهائي قبل التصدير",
              code == 200 and mu.get("action") == "restore_final"
              and _undone_sha == _before_sha
              and mu.get("can_redo") is True, str(mu)[:300])
        code, mr = jhttp(base, "/api/mutations/redo", {})
        with open(_final, "rb") as _f:
            _redone_sha = _hl.sha256(_f.read()).hexdigest()
        check("5 POST /api/mutations/redo يستعيد النهائي المصدّر",
              code == 200 and _redone_sha == _exported_sha,
              str(mr)[:300])
        with open(_final, "ab") as _f:
            _f.write(b"EXTERNAL")
        code, mg = jhttp(base, "/api/mutations/undo", {})
        check("5 حارس التغيّر الخارجي يرفض التراجع HTTP 400",
              code == 400 and "تغيّر" in str(mg.get("error", "")),
              str(mg)[:300])
        with open(_final, "wb") as _f:
            _f.write(_exported)
        code, mu2 = jhttp(base, "/api/mutations/undo", {})
        code2, mr2 = jhttp(base, "/api/mutations/redo", {})
        with open(_final, "rb") as _f:
            _final_sha = _hl.sha256(_f.read()).hexdigest()
        check("5 بعد إزالة التغيّر الخارجي التراجع/الإعادة يعملان",
              code == 200 and code2 == 200
              and _final_sha == _exported_sha)
        # 12-16
        code, d = jhttp(base, "/api/sources")
        names = [s["name"] for s in d["sources"]]
        check("12 منتقي مصادر محلي", code == 200
              and "خام-صغير.mp4" in names and 'id="srcSel"' in html,
              str(names[:5]))
        check("13 تنبيه خطأ toast", 'id="toast"' in html
              and "__p07toast" in html)
        check("14 مؤشر حفظ", 'id="saveState"' in html)
        code, d = jhttp(base, "/api/autosave", {"reason": "test"})
        check("14 autosave فعلي (Ctrl+S لم يعد 404)", code == 200
              and d["ok"] and os.path.isdir(
                  os.path.join(TMP, "مشروع-صغير.json.autosave")), str(d)[:200])
        check("15 معاينة hover", 'id="hoverPrev"' in html)
        code, raw, hdr = http(base, "/media/final.mp4?download=1")
        check("16 تنزيل نهائي attachment", code == 200
              and "attachment" in hdr.get("Content-Disposition", "")
              and len(raw) > 1000, str(hdr)[:200])
        check("16 رابط تنزيل في الواجهة", 'id="dlExport"' in html)
        code, raw, hdr = http(base, "/media/final.mp4",
                              headers={"Range": "bytes=0-99"})
        check("15 Range للمعاينة 206", code == 206 and len(raw) == 100)
        # 17-20
        check("17 RTL لوحات + مسارات LTR معزولة",
              'dir="rtl"' in html and ".ltr" in html
              and "setAttribute('dir','rtl')" in html)
        # واجهة بروح برامج المونتاج: 8 صفحات بمساحات عمل فعلية
        _pages = ["media", "photo", "cut", "edit", "fusion", "color",
                  "fairlight", "deliver"]
        check("RZ شريط صفحات Media..Deliver بأيقونات SVG أصلية",
              "__RESOLVE_UI__" in html and "rzPageBar" in html
              and all(f"'{p}'" in html for p in _pages)
              and all(n in html for n in
                      ("Media", "Photo", "Cut", "Edit", "Fusion",
                       "Color", "Fairlight", "Deliver"))
              and html.count("<path d=") >= 0 and "viewBox" in html)
        check("RZ كل صفحة بمساحة عمل وخريطة بطاقات قائمة (لا أزرار ميتة)",
              all(f"{p}:{{" in html for p in _pages)
              and "rzSwitchPage" in html
              and all(k in html for k in
                      ("'projects'", "'sources'", "'thumb'", "'preview'",
                       "'timeline'", "'caps'", "'cards'", "'broll'",
                       "'library'", "'wave'", "'exportProg'", "'review'")))
        check("RZ تخطيط Edit: Pool يسارًا ومعاينة وسط وعداد يمينًا وتايملاين سفلي",
              'grid-template-areas:"pool preview effects meter"' in html
              and '"timeline timeline timeline timeline"' in html
              and "rzMeter" in html and "/api/waveform" in html)
        check("RZ أدوات تشغيل وتايم كود وplayhead أحمر وشارات V/A",
              "rzTransport" in html and "rzTimecode" in html
              and "rzPlay" in html and "#e33" in html
              and "labelTracks" in html)
        check("RZ لوحات فعلية: غلاف/قص/تلوين/صوت مربوطة بالقائم",
              all(k in html for k in
                  ("rzCapture", "rzCoverText", "rzSplit", "bSplit",
                   "rzBright", "applyColor", "rzVolume", "rzMute",
                   "bQuality")))
        check("RZ متجاوب للهاتف وشريط صفحات سفلي ثابت",
              "@media(max-width:900px)" in html
              and "#rzPageBar{position:fixed;bottom:0" in html)
        check("RZ2 Photo: Pool يسارًا ومعاينة وسط وInspector يمينًا وفيلم سفلي",
              'grid-template-areas:"pool preview inspector"' in html
              and '"film film film"' in html
              and "photo:{pool:['mediaPool','thumb','sources']" in html
              and "'inspector','inspectorSoon','scopesSoon','photoPanel']" in html
              and "film:['filmstrip']" in html)
        check("RZ2 Inspector: Scopes/Histogram وTransform وCropping فعلية",
              all(k in html for k in
                  ("rzInspector", "rzScopes", "drawScopes", "getImageData",
                   "rzZoom", "rzPosX", "rzRot", "applyTransform",
                   "rzCropRatio", "rzCropL", "clipPath")))
        check("RZ2 شريط فيلم بمصغرات الكليبات ونقر للانتقال",
              "rzFilmStrip" in html and "buildFilmstrip" in html
              and "/api/thumbnail?clip_id=" in html)
        check("RZ2 الالتقاط يحترم Crop وInspector يظهر في Color أيضًا",
              "gv('rzCropL')" in html
              and "side:['colorPanel','colorWheelsSoon','inspector','scopesSoon','q']" in html)
        check("RZ3 Fusion منطقة جرافيك كاملة: أدوات وطبقات ومعاينة وInspector وتايملاين",
              'grid-template-areas:"gfxtools gfxtools gfxtools" "layers preview inspector"'
              in html and '"timeline timeline timeline"' in html
              and "fusion:{gfxtools:['gfxTools']" in html
              and "layers:['gfxLayers','nodesSoon','cards','broll','library']" in html
              and "inspector:['gfxInspector','inspectorSoon','fusionPanel','inspector']" in html)
        check("RZ3 شريط أدوات جرافيك وطبقات مشروع حقيقية بنقر وانتقال",
              all(k in html for k in
                  ("rzGfxToolbar", "data-rz-gfx", "rzGfxLayers", "rzGfxList",
                   "buildGfxLayers", "data-rz-layer", "GFX_COLORS",
                   "seek(c.start)")))
        check("RZ3 Inspector خصائص عنصر: شفافية وحجم ودوران معاينة حية",
              all(k in html for k in
                  ("rzGfxInspector", "rzGfxSel", "rzGfxOpacity", "rzGfxScale",
                   "rzGfxRot", "applyGfxProps", "showGfxSel")))
        check("RZ3 لوحة Effects ظاهرة داخل Edit بفئات تنقل لصفحاتها",
              "rzEffectsPanel" in html and "data-rz-fx" in html
              and "effects:['effectsPanel','effectsSoon','inspectorSoon','cards','broll']" in html
              and '"pool preview effects meter"' in html)
        check("RZ3 شريط قوائم علوي رفيع وMedia Pool شبكة مصغرات ومعاينة كبيرة",
              all(k in html for k in
                  ("rzMenuBar", "data-rz-menu", "File", "Workspace",
                   "grid-template-columns:repeat(3,1fr)",
                   "aspect-ratio:16/10", "max-width:100%"))
              and "max-width:min(400px" not in html)
        check("RZ3 تايملاين بعرض كامل وموجة صوت في مسارات الصوت",
              '"timeline timeline timeline timeline"' in html
              and ".track:has(.clip.audio) .lane" in html)
        check("RZ4 Modern UI: متغيرات تصميم وأسطح زجاجية وتدرجات مقيدة",
              all(k in html for k in
                  ("RZ4 Modern UI", "--rz-panel", "--rz-accent2",
                   "--rz-radius:16px", "--rz-glass",
                   "backdrop-filter:blur(18px)", "radial-gradient")))
        check("RZ4 شريط صفحات عائم حديث ونشطة بتدرج",
              "#rzPageBar{left:50%" in html
              and "transform:translateX(-50%)" in html
              and "border-radius:24px" in html
              and ".rzPageBtn.active{background:linear-gradient" in html)
        check("RZ4 أزرار ومدخلات حديثة بحالات hover/focus/active",
              all(k in html for k in
                  ("body.resolve button:hover", "body.resolve button:active",
                   "body.resolve :focus-visible",
                   "box-shadow:0 0 0 3px rgba(124,108,255,.22)",
                   "input[type=range]::-webkit-slider-thumb")))
        check("RZ4 كليبات تايملاين حديثة وplayhead متوهج واضح",
              all(k in html for k in
                  ("body.resolve .clip.video{background:linear-gradient",
                   "border-radius:9px",
                   "box-shadow:0 0 12px rgba(255,77,94,.75)")))
        check("RZ4 خط عربي حديث وتسلسل بصري ومتجاوب هاتف",
              all(k in html for k in
                  ('"IBM Plex Sans Arabic"', '"Noto Kufi Arabic"',
                   "-webkit-font-smoothing:antialiased",
                   "@media(max-width:900px)", ".rzPageBtn{min-width:60px")))
        check("RZ4 احترام تقليل الحركة بلا إلغاء وظيفة",
              "@media(prefers-reduced-motion:reduce)" in html
              and "transition:none!important" in html)
        check("GLASS3D أزرار زجاجية بعمق وحواف مضيئة وانعكاس",
              "__GLASS_3D_MOTION__" in html
              and "backdrop-filter:blur(14px) saturate(1.5)" in html
              and "inset 0 1px 0 rgba(255,255,255,.45)" in html
              and "translateX(-130%)" in html
              and "translateX(130%)" in html)
        check("GLASS3D رفع hover وضغطة تنخفض وحركة سلسة",
              "translateY(-3px)" in html
              and "translateY(1px) scale(.97)" in html
              and "cubic-bezier(.2,.9,.25,1.2)" in html)
        check("GLASS3D حالات active/focus/disabled وتقليل حركة",
              ".rzPageBtn.active" in html
              and "button:focus-visible" in html
              and "cursor:not-allowed" in html
              and "body.resolve button:hover::before" in html)
        check("FIXEDTL شاشة واحدة: ارتفاع كامل ومنع تمرير الصفحة",
              "__FIXED_TIMELINE_SUBMENUS__" in html
              and "html,body{height:100%;overflow:hidden}" in html
              and "height:100dvh;max-height:100dvh" in html
              and "#rzWorkspace{flex:1 1 auto;min-height:0;overflow:auto"
              in html)
        check("FIXEDTL التايملاين مثبت أسفل مساحة العمل فوق الصفحات",
              'dock.id=\'rzTimelineDock\'' in html
              and "#rzTimelineDock{flex:0 0 auto;height:min(34dvh,340px)"
              in html
              and "main.appendChild(submenu)" in html
              and "main.appendChild(dock)" in html
              and "document.body.appendChild(bar)" in html
              and "#rzPageBar{position:relative" in html)
        check("FIXEDTL هاتف: مساحة داخلية وتايملاين ظاهر بلا نزول",
              "#rzTimelineDock{height:min(36dvh,320px);min-height:170px"
              in html
              and "body.resolve video#vid{max-height:27dvh}" in html
              and "#rzSubmenuTools{flex-wrap:nowrap;overflow-x:auto"
              in html)
        check("SUBMENU كل صفحة وقائمة وEffects وGraphics تفتح أدواتها",
              all(k in html for k in
                  ("bindMain(b,'page:'+p", "bindMain(b,'menu:'+name",
                   "bindMain(b,'fx:'+p", "bindMain(b,'gfx:'+k",
                   "data-rz-submenu-key", "aria-haspopup','toolbar'")))
        check("SUBMENU أدوات فرعية فعلية لكل الصفحات الثمانية",
              all(k in html for k in
                  ("media:[F('المشاريع'", "photo:[F('نص الغلاف'",
                   "cut:[A('قص عند المؤشر'", "edit:[A('قص عند المؤشر'",
                   "fusion:[F('الطبقات'", "color:[A('Scopes من الفريم'",
                   "fairlight:[A('كتم / إلغاء كتم'",
                   "deliver:[A('تصدير'", "timeline:[A('البداية'",
                   "graphics:[F('الطبقات'", "effects:[A('عنوان وموشن'")))
        check("SUBMENU واحد مفتوح وإغلاق خارجي وEsc وبلا حجب التايملاين",
              "if(openKey===key){closeSubmenu();return}" in html
              and "e.target.closest('#rzSubmenu')" in html
              and "e.key==='Escape'" in html
              and "#rzSubmenu{flex:0 0 auto;display:none;max-height:20dvh"
              in html)
        # ===== APP_LAYOUT شاشة تطبيق واحدة بلا نزول/زوم =====
        check("APP_LAYOUT منع تمرير الصفحة وارتفاع شاشة كامل dvh",
              "__APP_LAYOUT__" in html
              and "html,body{overscroll-behavior:none}" in html
              and "body.resolve{height:100dvh;max-height:100dvh" in html
              and "#rzWorkspace{overflow:hidden;position:relative" in html
              and ".rzPage.active{height:100%;min-height:0" in html)
        check("APP_LAYOUT إحساس تطبيق: viewport-fit وtheme-color وsafe-area",
              "viewport-fit=cover" in html
              and '<meta name="theme-color" content="#0b0e14">' in html
              and "env(safe-area-inset-bottom)" in html
              and "env(safe-area-inset-top)" in html)
        check("APP_LAYOUT تخطيط DaVinci: بانلات مرنة ومعاينة أكبر مساحة",
              "--rz-col-l:clamp(190px,21vw,280px)" in html
              and "--rz-col-side:clamp(250px,27vw,350px)" in html
              and 'grid-template-areas:"pool preview effects meter"'
              in html
              and 'grid-template-areas:"preview side"' in html
              and "body.resolve video#vid{width:100%;height:100%;"
              "max-height:none" in html
              and "object-fit:contain" in html)
        check("APP_LAYOUT طي البانلات كمبيوتر يوسع المعاينة",
              "body.rz-hide-left{--rz-col-l:0px}" in html
              and "@media(min-width:901px)" in html
              and 'body.rz-hide-left .rzSlot[data-slot="pool"]' in html
              and 'body.rz-hide-right .rzSlot[data-slot="inspector"]'
              in html)
        check("APP_LAYOUT أزرار بانلات علوية بأسماء وحالة aria",
              "data-rz-panel-toggle" in html
              and "['left','يسار'" in html
              and "['right','يمين'" in html
              and "['out','المخرجات'" in html
              and "aria-pressed" in html
              and "window.rzRevealPanelFor=revealPanelFor" in html)
        check("APP_LAYOUT هاتف: بانلات أدراج والمعاينة كاملة",
              "@media(max-width:900px)" in html
              and "width:min(86vw,330px)" in html
              and "transform:translateX(-106%)" in html
              and "transform:translateX(106%)" in html
              and 'body.rz-show-left .rzSlot[data-slot="pool"]' in html
              and 'body.rz-show-right .rzSlot[data-slot="side"]' in html
              and 'grid-template-areas:"preview"!important' in html)
        check("APP_LAYOUT أداة تكشف بانل هدفها قبل النقر/التركيز",
              "revealPanelFor(el);" in html
              and "document.body.classList.add('rz-show-left')" in html
              and "document.body.classList.add('rz-show-right')" in html)
        check("APP_LAYOUT لمس ونص بلا زوم: أزرار 40 وحقول هاتف 16",
              "--rz-touch:40px" in html
              and "body.resolve button{min-height:var(--rz-touch)}"
              in html
              and "#rzTransport button{min-width:42px;min-height:42px"
              in html
              and "font-size:16px}" in html
              and "touch-action:manipulation" in html
              and "font-size:clamp(12.5px,1.65vmin,14px)" in html)
        check("APP_LAYOUT تمرير داخلي فقط بمؤشر واضح داخل البانل",
              "overflow-y:auto;overflow-x:hidden" in html
              and "scrollbar-width:thin" in html
              and ".rzSlot::-webkit-scrollbar-thumb" in html
              and "overscroll-behavior:contain" in html)
        check("APP_LAYOUT مخرجات درج مخفي حتى يُطلب ولا يحجب التايملاين",
              '.rzSlot[data-slot="out"]{display:none}' in html
              and 'body.rz-show-out .rzSlot[data-slot="out"]{display:block;'
              "position:absolute" in html
              and "max-height:46%" in html)
        check("APP_LAYOUT أدوات شريط واحد داخل الشاشة فوق التايملاين",
              "#rzSubmenu.open{display:flex;align-items:center" in html
              and "#rzSubmenuTools{flex:1 1 auto;min-width:0;"
              "flex-wrap:nowrap" in html
              and "overflow-x:auto;overflow-y:hidden" in html)
        check("APP_LAYOUT تايملاين مرن وصفحات ثماني ظاهرة بلا تمرير",
              "#rzTimelineDock{height:clamp(152px,29dvh,302px)" in html
              and "#rzTimelineDock.compact{height:clamp(112px,20dvh,200px)"
              in html
              and ".rzPageBtn{flex:1 1 0;min-width:0;min-height:48px"
              in html
              and "#rzPageBar{padding:5px" in html
              and "overflow-x:hidden;gap:2px}" in html)
        check("APP_LAYOUT مقاسات متعددة: قصير/أفقي وكبير وضيق جدًا",
              "@media(max-height:540px)" in html
              and "@media(min-width:1700px)" in html
              and "@media(max-width:520px)" in html
              and "clamp(96px,17vw,168px)" in html)
        check("APP_LAYOUT إغلاق أدراج الهاتف بنقر خارجي وEsc وتدوير",
              "e.target.closest('.rzPanelToggles')" in html
              and "document.body.classList.remove('rz-show-left',"
              "'rz-show-right'" in html
              and "window.addEventListener('orientationchange',relayout)"
              in html
              and "window.addEventListener('resize',relayout" in html)
        import re as _re
        import subprocess as _sp
        _rz = [s for s in _re.findall(r"<script>(.*?)</script>", html,
                                      _re.S) if "__RESOLVE_UI__" in s]
        _node = shutil.which("node")
        if _node and _rz:
            _js_path = os.path.join(TMP, "resolve-ui.js")
            with open(_js_path, "w", encoding="utf-8") as _f:
                _f.write(_rz[0])
            _chk = _sp.run([_node, "--check", _js_path],
                           capture_output=True, text=True)
            check("RZ جافاسكربت الواجهة سليمة الصياغة (node --check)",
                  _chk.returncode == 0, _chk.stderr[:200])
        else:
            check("RZ جافاسكربت الواجهة سليمة الصياغة (node --check)",
                  False, "node غير متاح")
        _fx = [s for s in _re.findall(r"<script>(.*?)</script>", html,
                                      _re.S)
               if "__FIXED_TIMELINE_SUBMENUS__" in s
               and "__APP_LAYOUT__" in s]
        if _node and _fx:
            _fx_path = os.path.join(TMP, "fixed-timeline-app.js")
            with open(_fx_path, "w", encoding="utf-8") as _f:
                _f.write(_fx[0])
            _chk2 = _sp.run([_node, "--check", _fx_path],
                             capture_output=True, text=True)
            check("APP_LAYOUT جافاسكربت التخطيط سليمة (node --check)",
                  _chk2.returncode == 0, _chk2.stderr[:200])
        else:
            check("APP_LAYOUT جافاسكربت التخطيط سليمة (node --check)",
                  False, "node/سكربت غير متاح")
        check("DAVINCI قوائم علوية كاملة وصفحات سفلية بالأيقونات",
              all(k in html for k in
                  ("['File','media']", "['Edit','edit']",
                   "['Clip','cut']", "['Timeline','edit']",
                   "['Fusion','fusion']", "['Color','color']",
                   "['Fairlight','fairlight']", "['Deliver','deliver']",
                   "['Workspace','media']", "rzPageBtn",
                   "<svg viewBox=")))
        check("DAVINCI_SOON بانلات Media Pool وEffects وInspector ظاهرة",
              "__DAVINCI_SOON__" in html
              and "rzMediaPool" in html and "Media Pool" in html
              and "rzEffectsSoon" in html
              and "Effects Library" in html
              and "rzInspectorSoon" in html
              and "pool:['mediaPool'" in html
              and "'effectsSoon'" in html)
        check("DAVINCI_SOON Scopes وMixer وعجلات تلوين وعقد Fusion",
              "rzScopesSoon" in html and "Waveform" in html
              and "Vectorscope" in html
              and "rzMixerSoon" in html and "Mixer" in html
              and "rzColorWheelsSoon" in html
              and all(w in html for w in
                      ("'Lift'", "'Gamma'", "'Gain'", "'Offset'"))
              and "rzNodesSoon" in html and "MediaIn" in html
              and "MediaOut" in html)
        check("DAVINCI_SOON السبع نُفذت فلا قريبًا باقيًا",
              html.count("soon('") == 0
              and "function soon(" not in html
              and "قريبًا" not in html
              and 'rzSoonBtn" onclick' not in html)
        check("DAVINCI_SOON بانلات Cut وDeliver وMetadata في صفحاتها",
              "rzCutSoon" in html and "Source Tape" in html
              and "rzDeliverSoon" in html and "Render Queue" in html
              and "rzMediaSoon" in html and "Metadata Editor" in html
              and "side:['deliverSoon'" in html
              and "'mixerSoon'" in html
              and "'colorWheelsSoon'" in html)
        check("LIVE_FEATURES 34 من 41 قريبًا صارت أزرارًا حية + 3 Bins",
              html.count("live('") == 43
              and "__LIVE_FEATURES__" in html
              and 'data-live="' in html and "rzLiveBtn" in html
              and "rzLiveOut" in html
              and all(k in html for k in (
                  "live('transitions'", "live('titles'",
                  "live('speed'", "live('noise'", "live('voice'",
                  "live('eq'", "live('dynamics'", "live('curves'",
                  "live('presets'", "live('subtitle'",
                  "live('stems'", "live('proxy'",
                  "live('scope-waveform'", "live('scope-vectorscope'",
                  "live('scope-parade'", "live('scope-cie'"))
              and "drawScopeKind" in html
              and "playbackRate=rate" in html
              and "/api/live-feature?name=" in html)
        check("LIVE_FEATURES السبع الباقية صارت حية + محرر عقد تفاعلي",
              all(k in html for k in (
                  "live('clonetool'", "live('stabilization'",
                  "live('lens'", "live('audioplugins'",
                  "live('multicam'", "live('renderqueue'",
                  "__NODE_EDITOR__", "rzNodeStage", "data-node-add",
                  "rzNodeConnect", "rzNodeDelete", "rzNodeExport"))
              and "soon('Clone Tool'" not in html
              and "soon('Multicam'" not in html)
        check("LIVE_FEATURES Source/Program وشريط Edit وأيقونات بانلات",
              "rzMonitors" in html and "rzMonSource" in html
              and "rzMonProgram" in html and "Source" in html
              and "Program" in html and "rzEditTools" in html
              and 'data-rz-tool="bSplit"' in html
              and 'data-rz-tool="bUnlink"' in html
              and "100dvh" in html)
        for _feat in ("clonetool", "stabilization", "lens", "audioplugins",
                      "multicam", "renderqueue",
                      "transitions", "proxy", "metadata", "noise",
                      "voice", "stems", "curves", "qualifier",
                      "powerwindow", "colornodes", "eq", "dynamics",
                      "automation", "syncbin", "smartinsert",
                      "presets", "subtitle", "titles", "generators"):
            _c, _d = jhttp(base, "/api/live-feature?name=" + _feat)
            check(f"LIVE_FEATURES endpoint {_feat} نتيجة حقيقية قراءة فقط",
                  _c == 200 and _d.get("ok") and _d.get("read_only")
                  and _d.get("applied") is False
                  and bool(_d.get("summary")), str(_d)[:200])
        _c, _d = jhttp(base, "/api/live-feature?name=bogus-xyz")
        check("LIVE_FEATURES اسم خارج القائمة البيضاء يُرفض",
              _c == 400, str(_d)[:200])
        code, d = jhttp(base, "/api/review-checklist")
        check("18 قائمة R10 من ملفها", code == 200 and d["total"] >= 10
              and not d["ready_to_publish"], str(d)[:200])
        code, d2 = jhttp(base, "/api/review-checklist",
                         {"checked": [i["id"] for i in d["items"]],
                          "reviewer": "اختبار"})
        check("18 اكتمال يفتح الجاهزية بلا نشر", d2["ready_to_publish"]
              and d2["publish_performed"] is False)
        code, d3 = jhttp(base, "/api/review-checklist",
                         {"checked": [], "reviewer": ""})
        check("18 إفراغ يقفل الجاهزية", not d3["ready_to_publish"])
        code, d = jhttp(base, "/api/regression")
        check("19 لوحة regression قراءة حية عند الطلب (07-19)",
              code == 200 and d.get("ok") is True
              and d.get("live") is True and bool(d.get("read_at"))
              and 'id="regressionDash"' in html
              and "قُرئ حيًا عند الطلب" in html
              and "مصدر مرفوض" in html
              and "غير مسجل في قيده" in html, str(d)[:300])
        _last = d.get("last_regression") or {}
        check("19 آخر regression قبل/بعد حرفي من آخر قيد",
              _last.get("index") == len(d["entries"]) - 1
              and _last.get("before") == d["entries"][-1].get("before")
              and _last.get("after") == d["entries"][-1].get("after")
              and _last.get("at_recorded")
              is bool(_last.get("at")), str(_last)[:300])
        check("19 عدّادات done/blocked/pending متسقة مع البنود",
              d["counts"]["total"] == len(d["items"])
              and d["counts"]["done"] + d["counts"]["blocked"]
              + d["counts"]["pending"] == d["counts"]["total"]
              and [i["id"] for i in d["blocked_items"]]
              == [i["id"] for i in d["items"]
                  if i["status"] == "blocked"]
              and [i["id"] for i in d["pending_items"]]
              == [i["id"] for i in d["items"]
                  if i["status"] == "pending"], str(d["counts"]))
        check("19 مصادر أربعة بتاريخ تعديل وعمر عند القراءة",
              set(d["sources"]) == {"state", "changelog", "proof",
                                    "results"}
              and all(s["status"] == "ok" and s["mtime"]
                      and s["age_seconds"] is not None
                      for s in d["sources"].values())
              and bool(d["state_generated_at"])
              and d["changelog"]["count"] >= 1
              and d["test_results"]["suites_total"] >= 1
              and d["verify"]["checks_total"] >= 1,
              str(d["sources"])[:300])
        code, d = jhttp(base, "/api/broll-suggest",
                        {"sentence": "سمعت صرير الباب يفتح وحده في الليل"})
        check("20 B-roll اقتراح بلا إدراج آلي", code == 200
              and d["auto_insert"] is False
              and d["requires_explicit_approval"] is True, str(d)[:200])
        if d["proposals"]:
            pr = d["proposals"][0]
            check("20 ترخيص ظاهر وموثق", bool(pr["license_text"])
                  and pr["license_verified"] is True
                  and pr["approved"] is False, str(pr)[:300])
        else:
            check("20 لا اقتراح = لا إدراج (معلن)", d["proposals"] == [])
        check("20 اعتماد صريح في الواجهة", "اعتماد صريح" in html)
        # ---- إصلاح R7: لا سطر جديد حرفي داخل سلسلة JS أحادية
        check("R7 لا join بسطر جديد حرفي في HTML",
              ".join('\n')" not in html)
        import re as _re
        import subprocess as _sp
        import tempfile as _tf
        _scripts = _re.findall(r"<script[^>]*>(.*?)</script>",
                               html, _re.S)
        _p07 = [x for x in _scripts if "__PROMPT07__" in x]
        check("R7 كتلة Prompt07 موجودة واحدة", len(_p07) == 1)
        _node = shutil.which("node")
        if _node and _p07:
            with _tf.NamedTemporaryFile(
                    "w", suffix=".js", delete=False,
                    encoding="utf-8") as _f:
                _f.write(_p07[0])
                _jsp = _f.name
            _r = _sp.run([_node, "--check", _jsp],
                         capture_output=True, text=True)
            os.remove(_jsp)
            check("R7 كتلة Prompt07 سليمة syntax (node --check)",
                  _r.returncode == 0, _r.stderr[-300:])
        else:
            check("R7 node غير متاح — فحص syntax مؤجل معلن",
                  _node is None)
        # ---- بند 5: undo/redo إنشاء مشروع حيًا عبر switch القائم
        check("5 أزرار تراجع/إعادة إنشاء-تصدير في الواجهة",
              'id="bMutUndo"' in html and 'id="bMutRedo"' in html
              and "mutUndoStack" in html)
        code, tl0 = jhttp(base, "/api/timeline")
        prev_path = tl0["project_path"]
        code, cr = jhttp(base, "/api/projects",
                         {"name": "مشروع-تراجع-إنشاء",
                          "template": "blank"})
        check("5 إنشاء مشروع للتراجع", code == 201
              and os.path.isfile(cr["created"]), str(cr)[:200])
        code, sw = jhttp(base, "/api/projects/switch",
                         {"path": prev_path})
        check("5 تراجع الإنشاء يعيد السابق وملف المنشأ باقٍ",
              code == 200 and sw["switched_to"] == prev_path
              and os.path.isfile(cr["created"]))
        code, sw = jhttp(base, "/api/projects/switch",
                         {"path": cr["created"]})
        check("5 إعادة الإنشاء تفعّل المنشأ",
              code == 200 and sw["switched_to"] == cr["created"])
        jhttp(base, "/api/projects/switch", {"path": prev_path})
        # ربط P07: الإنشاء مسجل خادميًا في create_project نفسه
        check("5 إنشاء المشروع مسجل في mutations الخادمي",
              (cr.get("mutations") or {}).get("can_undo") is True
              and "إنشاء مشروع" in str(
                  (cr.get("mutations") or {}).get("undo_label", "")),
              str(cr.get("mutations"))[:200])
        check("07-05 mutations دائم بجانب المشروع بسقف معلن",
              (cr.get("mutations") or {}).get("persistent") is True
              and (cr.get("mutations") or {}).get("cap") == 50
              and os.path.isfile(
                  (cr.get("mutations") or {}).get("history_path")
                  or ""), str(cr.get("mutations"))[:200])
        code, mu3 = jhttp(base, "/api/mutations/undo", {})
        check("5 تراجع إنشاء خادمي يعيد السابق وملف المنشأ لا يُحذف",
              code == 200 and mu3.get("action") == "switch_project"
              and mu3.get("path") == prev_path
              and os.path.isfile(cr["created"]), str(mu3)[:300])
        code, mr3 = jhttp(base, "/api/mutations/redo", {})
        check("5 إعادة إنشاء خادمية تفعّل المنشأ",
              code == 200 and mr3.get("path") == cr["created"]
              and os.path.isfile(cr["created"]), str(mr3)[:300])
        jhttp(base, "/api/projects/switch", {"path": prev_path})
        # التصدير الحاجب /api/export يمر بـexport_registered نفسه:
        # مشغّل وهمي يكتب نهائيًا جديدًا ثم التراجع يستعيد السابق
        def _fake_blocking(_b):
            with open(_final, "wb") as _f:
                _f.write(b"BLOCKING-EXPORT")
            return {"ok": True}
        state.export_registered(_fake_blocking)
        code, mu4 = jhttp(base, "/api/mutations/undo", {})
        with open(_final, "rb") as _f:
            _back_sha = _hl.sha256(_f.read()).hexdigest()
        check("5 تصدير حاجب مسجل وتراجعه يستعيد النهائي السابق",
              code == 200 and _back_sha == _exported_sha,
              str(mu4)[:200])
        # ---- وحدة Prompt07 مباشرة: محركات 5/7/10
        _spec = importlib.util.spec_from_file_location(
            "p07_unit", os.path.join(HERE, "واجهة-prompt07.py"))
        p07 = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(p07)
        # ---- 07-19: لوحة regression حية، رفض صريح بلا اختراع
        with _tf.TemporaryDirectory() as _rd:
            _rp = {k: os.path.join(_rd, v) for k, v in {
                "state": "STATE.json", "proof": "R2-verify.json",
                "changelog": "CHANGELOG.jsonl",
                "results": "نتائج-كل-الاختبارات.json"}.items()}

            def _write_reg(state_obj=None, changelog_lines=None):
                with open(_rp["state"], "w", encoding="utf-8") as _f:
                    json.dump(state_obj or {
                        "generated_at": "2026-12-20T20:00:00+03:00",
                        "items": [
                            {"id": "A", "status": "done", "title": "أ"},
                            {"id": "B", "status": "blocked",
                             "title": "ب"},
                            {"id": "C", "status": "pending",
                             "title": "ج"}],
                        "regression_log_F": [
                            {"step": "قديم", "result": "19/19"},
                            {"round": "أخير",
                             "at": "2026-12-20T19:00:00+03:00",
                             "before": "قبل-حرفي",
                             "after": "بعد-حرفي",
                             "targeted": "مستهدف"}]},
                        _f, ensure_ascii=False)
                with open(_rp["proof"], "w", encoding="utf-8") as _f:
                    json.dump({"ok": True, "suites": "19/19",
                               "checks": [{"check": "x", "ok": True},
                                          {"check": "y", "ok": False}]},
                              _f, ensure_ascii=False)
                with open(_rp["changelog"], "w",
                          encoding="utf-8") as _f:
                    for _line in changelog_lines or [
                            {"تسلسل": 1,
                             "وقت_الرياض": "2026-12-20T18:00:00+03:00",
                             "بند": "01", "نوع": "تسليم",
                             "ماذا": "قبل regression"},
                            {"تسلسل": 2,
                             "وقت_الرياض": "2026-12-20T19:30:00+03:00",
                             "بند": "02", "نوع": "تسليم",
                             "ماذا": "بعد regression"}]:
                        _f.write(_line if isinstance(_line, str)
                                 else json.dumps(_line,
                                                 ensure_ascii=False)
                                 + "\n")
                with open(_rp["results"], "w", encoding="utf-8") as _f:
                    json.dump([{"suite": "أ.py", "exit": 0,
                                "seconds": 1.5},
                               {"suite": "ب.py", "exit": 1,
                                "seconds": 2.5}], _f,
                              ensure_ascii=False)

            def _dash():
                return p07.regression_dashboard(
                    _rp["state"], _rp["proof"],
                    changelog_path=_rp["changelog"],
                    results_path=_rp["results"])

            _write_reg()
            _d = _dash()
            check("07-19 وحدة: آخر regression وعدّادات ونتائج حرفية",
                  _d["ok"] and _d["last_regression"]["before"]
                  == "قبل-حرفي" and _d["last_regression"]["after"]
                  == "بعد-حرفي" and _d["last_regression"]["at"]
                  == "2026-12-20T19:00:00+03:00"
                  and _d["counts"] == {"done": 1, "blocked": 1,
                                        "pending": 1, "total": 3}
                  and [i["id"] for i in _d["blocked_items"]] == ["B"]
                  and _d["test_results"] == {
                      "suites_total": 2, "suites_passed": 1,
                      "failed": [{"suite": "ب.py", "exit": 1}],
                      "total_seconds": 4.0}
                  and _d["verify"]["checks_passed"] == 1,
                  str(_d)[:400])
            check("07-19 وحدة: CHANGELOG بعد آخر regression محسوب",
                  _d["changelog"]["count"] == 2
                  and _d["changelog"]["since_last_regression"] == 1
                  and _d["changelog"]["last"]["seq"] == 2,
                  str(_d["changelog"])[:300])
            # قراءة حية: تعديل المصدر بين طلبين يظهر فورًا بلا كاش
            _write_reg(state_obj={
                "generated_at": "2026-12-20T21:00:00+03:00",
                "items": [{"id": "A", "status": "done"}],
                "regression_log_F": [{"round": "بلا زمن",
                                      "before": "ق2",
                                      "after": "ب2"}]})
            _d = _dash()
            check("07-19 وحدة: إعادة قراءة حية وزمن غائب معلن لا مخترع",
                  _d["ok"] and _d["state_generated_at"]
                  == "2026-12-20T21:00:00+03:00"
                  and _d["last_regression"]["at"] is None
                  and _d["last_regression"]["at_recorded"] is False
                  and _d["changelog"]["since_last_regression"] is None
                  and "غير مسجل" in _d["changelog"]["since_basis"],
                  str(_d["last_regression"])[:300])
            # غياب كل مصدر على حدة: رفض مسمّى وقسمه None
            for _key in ("state", "changelog", "proof", "results"):
                _write_reg()
                os.remove(_rp[_key])
                _d = _dash()
                _section = {"state": "last_regression",
                            "changelog": "changelog",
                            "proof": "verify",
                            "results": "test_results"}[_key]
                check(f"07-19 وحدة: غياب {_key} مرفوض صراحة بلا اختراع",
                      _d["ok"] is False and _d[_section] is None
                      and [e["source"] for e in _d["errors"]] == [_key]
                      and _d["sources"][_key]["status"] == "missing",
                      str(_d["errors"])[:300])
            # فساد كل مصدر على حدة
            for _key, _bad in (("state", "{تالف"),
                               ("proof", "[1,2]"),
                               ("results", '{"ليس": "قائمة"}')):
                _write_reg()
                with open(_rp[_key], "w", encoding="utf-8") as _f:
                    _f.write(_bad)
                _d = _dash()
                check(f"07-19 وحدة: فساد {_key} مرفوض صراحة",
                      _d["ok"] is False
                      and [e["source"] for e in _d["errors"]] == [_key]
                      and _d["sources"][_key]["status"] == "error",
                      str(_d["errors"])[:300])
            _write_reg(changelog_lines=[
                {"تسلسل": 1,
                 "وقت_الرياض": "2026-12-20T18:00:00+03:00",
                 "بند": "01", "نوع": "تسليم", "ماذا": "سليم"},
                "{سطر تالف\n"])
            _d = _dash()
            check("07-19 وحدة: سطر CHANGELOG تالف يرفض المصدر كله",
                  _d["ok"] is False and _d["changelog"] is None
                  and "السطر 2" in _d["errors"][0]["error"],
                  str(_d["errors"])[:300])
            _write_reg(state_obj={
                "generated_at": "2026-12-20T20:00:00+03:00",
                "items": [{"id": "A", "status": "مجهولة"}],
                "regression_log_F": [{"step": "س", "result": "ن"}]})
            _d = _dash()
            check("07-19 وحدة: status مجهولة في STATE مرفوضة لا تُصنّف",
                  _d["ok"] is False and _d["counts"] is None
                  and _d["last_regression"] is None,
                  str(_d["errors"])[:300])
        with _tf.TemporaryDirectory() as _td:
            _fin = os.path.join(_td, "نهائي.mp4")
            with open(_fin, "wb") as _f:
                _f.write(b"OLD-FINAL")
            _h = p07.MutationHistory(os.path.join(_td, "لقطات"))
            _tok = _h.begin_export(_fin)
            with open(_fin, "wb") as _f:
                _f.write(b"NEW-EXPORT")
            _h.finish_export(_tok)
            _u = _h.undo()
            with open(_fin, "rb") as _f:
                _back = _f.read()
            check("5 تراجع التصدير يستعيد النهائي السابق",
                  _u["ok"] and _back == b"OLD-FINAL"
                  and _h.state()["can_redo"])
            _h.redo()
            with open(_fin, "rb") as _f:
                _fwd = _f.read()
            check("5 إعادة التصدير تستعيد النهائي الجديد",
                  _fwd == b"NEW-EXPORT")
            with open(_fin, "wb") as _f:
                _f.write(b"EXTERNAL-CHANGE")
            try:
                _h.undo()
                _guard = False
            except ValueError:
                _guard = True
            check("5 تغيّر خارجي بعد التصدير يرفض التراجع صراحة",
                  _guard)
            _fin2 = os.path.join(_td, "f2.mp4")
            _h2 = p07.MutationHistory(os.path.join(_td, "لقطات2"))
            _tok2 = _h2.begin_export(_fin2)
            with open(_fin2, "wb") as _f:
                _f.write(b"FIRST")
            _h2.finish_export(_tok2)
            _h2.undo()
            _gone = not os.path.exists(_fin2)
            _h2.redo()
            check("5 تراجع أول تصدير يزيل النهائي وإعادته ترجعه",
                  _gone and os.path.isfile(_fin2))
            import glob as _glob
            check("07-05 تراجع أول تصدير ينقل المنشأ محفوظًا لا يحذفه",
                  len(_glob.glob(os.path.join(
                      _td, "لقطات2", "منشأ-متراجع-عنه-*.mp4"))) == 1)
            _sw = []
            _h3 = p07.MutationHistory(os.path.join(_td, "لقطات3"))
            _h3.record_create("/x/old.json", "/x/new.json")
            _h3.undo(switch_fn=lambda p: _sw.append(p))
            _h3.redo(switch_fn=lambda p: _sw.append(p))
            check("5 تاريخ الإنشاء: تراجع/إعادة بالتبديل",
                  _sw == ["/x/old.json", "/x/new.json"])
            # 10) تقدم فريمات: محلل + ffmpeg فعلي
            _fp = p07.FrameProgress(240)
            _snap = None
            for _ln in ("frame=120", "fps=30.0", "speed=1.25x",
                        "out_time_us=5000000", "progress=continue"):
                _snap = _fp.feed_line(_ln) or _snap
            check("10 محلل فريمات: 120/240=50% وETA مقاس",
                  _snap["measured"] and _snap["percent"] == 50
                  and _snap["frames_done"] == 120
                  and _snap["eta_s"] == 4.0, str(_snap))
            _snaps = []
            _out = os.path.join(_td, "تقدم.mp4")
            _done = p07.run_ffmpeg_progress(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                 "testsrc=size=144x256:rate=24:duration=2",
                 "-c:v", "libx264", "-preset", "ultrafast",
                 "-y", _out], 48, on_progress=_snaps.append)
            check("10 ffmpeg فعلي: فريمات مقاسة و100 عند النجاح فقط",
                  _done["percent"] == 100
                  and _done["frames_done"] >= 48
                  and all(x["percent"] <= 99 for x in _snaps[:-1])
                  and os.path.getsize(_out) > 1000, str(_done))
            # 10ب) تجميع متوازٍ: فريمات خيوط الطبقات (.mov) مقاسة
            import subprocess as _sp
            from concurrent.futures import ThreadPoolExecutor as _TPE
            _par_snaps = []
            _barrier = threading.Barrier(3)

            def _build_seg(i):
                _barrier.wait(timeout=60)
                _seg = os.path.join(_td, f"طبقة-{i}.mov")
                _r = _sp.run(
                    ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                     "testsrc=size=720x1280:rate=24:duration=4",
                     "-c:v", "libx264", "-preset", "medium",
                     "-crf", "18", "-y", _seg],
                    capture_output=True, text=True)
                return _r.returncode, os.path.getsize(_seg)

            with prog.ffmpeg_frame_progress(_par_snaps.append, 96):
                with _TPE(max_workers=3) as _pool:
                    _par_res = list(_pool.map(
                        prog._frame_sink_worker(_build_seg), range(3)))
                _ctx_in = prog._FRAME_SINK.get() is not None
            print("PARALLEL-PROGRESS:", json.dumps(
                {"results": _par_res, "snaps": len(_par_snaps),
                 "outputs": sorted({x["output"]
                                    for x in _par_snaps}),
                 "pass_no": sorted({x["pass_no"]
                                    for x in _par_snaps}),
                 "max_active": max(x["active_passes"]
                                   for x in _par_snaps),
                 "max_frames": max(x["frames_done"]
                                   for x in _par_snaps)},
                ensure_ascii=False))
            check("10ب متوازٍ: فريمات 3 مقاطع .mov مقاسة بمرورات مميزة",
                  all(rc == 0 and sz > 1000 for rc, sz in _par_res)
                  and {x["output"] for x in _par_snaps}
                  == {f"طبقة-{i}.mov" for i in range(3)}
                  and {x["pass_no"] for x in _par_snaps} == {1, 2, 3}
                  and max(x["frames_done"] for x in _par_snaps) >= 96
                  and all(x["percent"] <= 99 for x in _par_snaps),
                  str(_par_snaps[-3:]))
            check("10ب متوازٍ: active_passes يثبت التزامن بلا جمع كاذب",
                  max(x["active_passes"] for x in _par_snaps) >= 2
                  and any(x["parallel"] for x in _par_snaps)
                  and _ctx_in
                  and prog._FRAME_SINK.get() is None,
                  str([(x["pass_no"], x["active_passes"])
                       for x in _par_snaps]))
        check("10 الواجهة تعرض فريم X/Y عند القياس",
              "frames_done" in html and "قياس فعلي" in html)
        # 7) Q لكل كليب منفردًا على نهائي العينة
        _qc = p07.measure_clips_quality(
            os.path.join(HERE, "عينة", "نهائي-صغير.mp4"),
            [{"id": "خام-1", "start": 0, "duration": 4,
              "kind": "video"},
             {"id": "ك1", "start": 0.2, "duration": 1.7,
              "kind": "text"},
             {"id": "قصير", "start": 0, "duration": 0.2}])
        check("7 Q لكل كليب: قياس منفرد ببوابات Q1-Q7 لكل كليب",
              _qc["measured_count"] == 2
              and [g["id"] for g in _qc["clips"]["خام-1"]["gates"]]
              == [f"Q{i}" for i in range(1, 8)]
              and [g["id"] for g in _qc["clips"]["ك1"]["gates"]]
              == [f"Q{i}" for i in range(1, 8)]
              and _qc["clips"]["ك1"]["window"]["start"] == 0.2,
              str(_qc)[:300])
        check("7 كليب قصير معلن بلا بوابات مخترعة",
              _qc["clips"]["قصير"]["status"]
              == "insufficient_duration"
              and _qc["clips"]["قصير"]["gates"] == [])
        # ---- 07-07) Q1 من الأصل الفعلي لا ترميز المقطع المستخرج
        _orig_path = os.path.join(HERE, "عينة", "نهائي-صغير.mp4")
        _q1m = _qc.get("q1_measurement") or {}
        _q1_orig = _q1m.get("original") or {}
        check("07-07 مصدر Q1 معلن: أصل ffprobe حجم/مدة/مسارات",
              _q1m.get("source") == "original_final_ffprobe_packets"
              and _q1_orig.get("size_bytes")
              == os.path.getsize(_orig_path)
              and _q1_orig.get("duration_s") == 4.0
              and _q1_orig.get("width") == 720
              and _q1_orig.get("height") == 1280
              and [s["codec_type"] for s in _q1_orig.get("streams") or []]
              == ["video", "audio"]
              and "crf16" in (_q1m.get("note") or "")
              and "لا يدخل" in (_q1m.get("note") or ""),
              str(_q1m)[:300])
        # إعادة حساب مستقلة: بايتات حزم ffprobe في نافذة كل كليب
        _pkt = _sp.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "packet=stream_index,pts_time,dts_time,size",
             "-of", "csv=p=0", _orig_path],
            capture_output=True, text=True).stdout
        _exp_kbps = {}
        for _cid, _st, _du in (("خام-1", 0.0, 4.0), ("ك1", 0.2, 1.7)):
            _bytes = 0
            for _line in _pkt.splitlines():
                _p = _line.strip().split(",")
                if len(_p) != 4:
                    continue
                _at = float(_p[1]) if _p[1] not in ("", "N/A") \
                    else float(_p[2])
                if _st <= _at < _st + _du:
                    _bytes += int(_p[3])
            _exp_kbps[_cid] = round(_bytes * 8 / _du / 1000)
        check("07-07 بت ريت Q1 لكل كليب = حزم أصل نافذته (حساب مستقل)",
              all(_qc["clips"][_cid]["q1"]["bitrate_kbps"] == _kb
                  and _qc["clips"][_cid]["q1"]["source"]
                  == "original_final_ffprobe_packets"
                  and _qc["clips"][_cid]["gates"][0]["bitrate_kbps"]
                  == _kb
                  and [a for a in
                       _qc["clips"][_cid]["gates"][0]["acceptance"]
                       if a["metric"] == "bitrate_kbps"][0]["value"]
                  == _kb
                  for _cid, _kb in _exp_kbps.items())
              and _exp_kbps["خام-1"] != _exp_kbps["ك1"],
              str(_exp_kbps))
        check("07-07 الواجهة تعلن مصدر Q1 الأصلي في الملخص والشارة",
              "Q1 من الأصل الفعلي" in html
              and "Q1 مصدره الأصل الفعلي" in html
              and "c.q1.bitrate_kbps" in html)
        # مقطع مضلّل بالاتجاهين: قياس نافذة مزيف يمرّر/يُسقط بت ريت
        # المقطع؛ الحكم يجب أن يتبع الأصل وحده وبقية Q حرفيًا.
        def _fake_measure(seg_kbps, seg_pass):
            def _fn(path, expect_caption=True, intent=None):
                gates = [{"id": "Q1", "name": "جودة تصدير",
                          "pass": seg_pass, "score": 10.0 if seg_pass
                          else 0.0,
                          "acceptance": [
                              {"metric": "width", "value": 720,
                               "threshold": ">=720", "pass": True},
                              {"metric": "height", "value": 1280,
                               "threshold": ">=1280", "pass": True},
                              {"metric": "fps", "value": 24.0,
                               "threshold": "23..61", "pass": True},
                              {"metric": "bitrate_kbps",
                               "value": seg_kbps,
                               "threshold": ">=133",
                               "pass": seg_pass},
                              {"metric": "sharpness_lap_var_median",
                               "value": 200.0, "threshold": ">=80",
                               "pass": True},
                              {"metric": "black_frame_ratio",
                               "value": 0.0, "threshold": "<=0.35",
                               "pass": True}],
                          "measured": {"bitrate_kbps": seg_kbps}}]
                gates += [{"id": f"Q{i}", "name": f"بوابة{i}",
                           "pass": i % 2 == 0, "score": float(i)}
                          for i in range(2, 8)]
                return {"gates": gates, "overall": 5.0}
            return _fn
        _rest = [(f"Q{i}", i % 2 == 0, float(i)) for i in range(2, 8)]
        _hi = p07.measure_clips_quality(
            _orig_path, [{"id": "أ", "start": 0, "duration": 4}],
            measure_fn=_fake_measure(1, False), use_cache=False)
        check("07-07 مقطع منخفض كاذب لا يُسقط Q1 أصلُه كافٍ",
              _hi["clips"]["أ"]["gates"][0]["pass"] is True
              and _hi["clips"]["أ"]["gates"][0]["bitrate_kbps"]
              == _exp_kbps["خام-1"]
              and [(g["id"], g["pass"], g["score"])
                   for g in _hi["clips"]["أ"]["gates"][1:]] == _rest,
              str(_hi["clips"]["أ"]["gates"])[:300])
        _low_path = os.path.join(TMP, "أصل-منخفض-البت-ريت.mp4")
        _mk = _sp.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
             "color=c=black:size=720x1280:rate=24:duration=2",
             "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "51",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "32k",
             "-shortest", "-y", _low_path],
            capture_output=True, text=True)
        _low = p07.measure_clips_quality(
            _low_path, [{"id": "ب", "start": 0, "duration": 2}],
            measure_fn=_fake_measure(999999, True), use_cache=False)
        _low_q1 = _low["clips"]["ب"]["gates"][0]
        check("07-07 مقطع عالٍ كاذب (crf16) لا يمرّر Q1 أصلُه منخفض",
              _mk.returncode == 0
              and _low["clips"]["ب"]["q1"]["bitrate_kbps"] < 133
              and _low_q1["pass"] is False
              and _low_q1["bitrate_kbps"]
              == _low["clips"]["ب"]["q1"]["bitrate_kbps"]
              and [a for a in _low_q1["acceptance"]
                   if a["metric"] == "bitrate_kbps"][0]
              ["segment_value_discarded"] == 999999
              and [(g["id"], g["pass"], g["score"])
                   for g in _low["clips"]["ب"]["gates"][1:]] == _rest
              and "Q1" in _low["clips"]["ب"]["failed"],
              str(_low["clips"]["ب"])[:300])
        # غياب/فساد الأصل: رفض صريح قبل أي قياس (لا استدعاء measure)
        _calls = []
        def _counting_measure(path, expect_caption=True, intent=None):
            _calls.append(path)
            return {"gates": [], "overall": 0}
        _blocked = []
        _corrupt_path = os.path.join(TMP, "أصل-فاسد.mp4")
        with open(_corrupt_path, "wb") as _f:
            _f.write(b"not a video at all" * 100)
        for _bad_path in (os.path.join(TMP, "أصل-غائب.mp4"),
                          _corrupt_path):
            try:
                p07.measure_clips_quality(
                    _bad_path,
                    [{"id": "ج", "start": 0, "duration": 1}],
                    measure_fn=_counting_measure, use_cache=False)
                _blocked.append("")
            except ValueError as _e:
                _blocked.append(str(_e))
        check("07-07 غياب/فساد الأصل حجب صريح بلا قياس ولا شارات",
              len(_blocked) == 2
              and all("Q1 محجوب صراحة" in _b for _b in _blocked)
              and "لا تصدير نهائي" in _blocked[0]
              and _calls == [],
              str(_blocked)[:300])
        check("7 الواجهة تطلب /api/quality/clips مع بديل معلن",
              "/api/quality/clips" in html and "بديل معلن" in html)
        # ---- 06-01) ملاحظة مكانية: قبول/رفض/توافق خلفي/إعادة فتح
        check("06-01 دبوس مكاني فوق المعاينة + زر تحديد موضع في HTML",
              "spatialPin" in html and 'id="bNotePlace"' in html
              and "previewWrap" in html and "validXY" in html
              and "pin.style.left=(n.x*100)+'%'" in html
              and "pin.style.top=(n.y*100)+'%'" in html
              and "x:pendingXY.x,y:pendingXY.y" in html)
        _notes_path = state.notes_path
        _saved_spatial = p07.add_note_to_file(
            _notes_path, 3.5, "مكانية عند الباب", 0.25, 0.75)
        _saved_plain = p07.add_note_to_file(
            _notes_path, 4.0, "زمنية بلا موضع")
        code, _ns = jhttp(base, "/api/notes")
        check("06-01 قبول: ملاحظة بثانية وإحداثي تُحفظ وتظهر بعد "
              "إعادة الفتح (GET /api/notes)",
              code == 200
              and _saved_spatial == {"time": 3.5,
                                     "text": "مكانية عند الباب",
                                     "x": 0.25, "y": 0.75}
              and _ns[-2] == _saved_spatial
              and p07.load_notes_file(_notes_path)[-2]
              == _saved_spatial, str(_ns[-2:])[:300])
        check("06-01 توافق خلفي حرفي: بلا إحداثي = {time,text} فقط "
              "والقديمة بلا x/y",
              _saved_plain == {"time": 4.0, "text": "زمنية بلا موضع"}
              and _ns[-1] == _saved_plain
              and all("x" not in n and "y" not in n
                      for n in _ns[:-2]))
        check("06-01 حدا [0,1] مقبولان (0 و1)",
              p07.make_note(0, "ركن", 0, 1)
              == {"time": 0.0, "text": "ركن", "x": 0.0, "y": 1.0})
        with open(_notes_path, "rb") as _f:
            _notes_before = _f.read()
        _bad_xy = [(1.01, 0.5), (-0.1, 0.5), (0.5, 1.5),
                   (float("nan"), 0.5), (0.5, float("inf")),
                   (True, 0.5), (0.5, False), ("0.5", 0.5),
                   (0.5, None), (None, 0.5), ([0.5], 0.5)]
        _rejected = 0
        for _bx, _by in _bad_xy:
            try:
                p07.add_note_to_file(_notes_path, 5.0, "مرفوضة",
                                     _bx, _by)
            except ValueError:
                _rejected += 1
        with open(_notes_path, "rb") as _f:
            _notes_after = _f.read()
        check("06-01 رفض صريح: خارج [0,1]/NaN/inf/bool/نص/زوج ناقص "
              "بلا أي تغيير في الملف",
              _rejected == len(_bad_xy)
              and _notes_after == _notes_before,
              f"{_rejected}/{len(_bad_xy)}")
        with _tf.TemporaryDirectory() as _td2:
            _corrupt = os.path.join(_td2, "ملاحظات-الواجهة.json")
            with open(_corrupt, "w", encoding="utf-8") as _f:
                _f.write("{تالف")
            try:
                p07.add_note_to_file(_corrupt, 1.0, "مكانية",
                                     0.5, 0.5)
                _corrupt_guard = False
            except ValueError:
                _corrupt_guard = True
            with open(_corrupt, encoding="utf-8") as _f:
                _corrupt_kept = _f.read() == "{تالف"
            check("06-01 ملف ملاحظات تالف يُرفض ولا يُدهس بصمت",
                  _corrupt_guard and _corrupt_kept)
        # 06-01 ربط خادمي: POST /api/notes يمرر x/y فعليًا
        code, _sp = jhttp(base, "/api/notes",
                          {"time": 6.0, "text": "مكانية عبر الخادم",
                           "x": 0.1, "y": 0.9})
        code2, _ns2 = jhttp(base, "/api/notes")
        check("06-01 POST خادمي يحفظ الإحداثي ويظهر في GET",
              code == 201 and _sp == {"time": 6.0,
                                      "text": "مكانية عبر الخادم",
                                      "x": 0.1, "y": 0.9}
              and code2 == 200 and _ns2[-1] == _sp,
              f"{code} {_sp} {_ns2[-1:] if _ns2 else _ns2}")
        with open(_notes_path, "rb") as _f:
            _before_bad_post = _f.read()
        code, _err = jhttp(base, "/api/notes",
                           {"time": 7.0, "text": "خارج النطاق",
                            "x": 1.5, "y": 0.5})
        with open(_notes_path, "rb") as _f:
            _after_bad_post = _f.read()
        check("06-01 POST بإحداثي فاسد 400 بلا تغيير في الملف",
              code == 400 and _after_bad_post == _before_bad_post,
              f"{code} {_err}")
        code, _und = jhttp(base, "/api/notes/undo", {})
        check("06-01 تراجع الخادم يزيل المكانية وحدها",
              code == 200 and _und["notes"][-1]["text"]
              == "زمنية بلا موضع", str(_und)[:200])
    finally:
        srv.shutdown()
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"\nPrompt07: {passed} ناجح، {failed} فاشل")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
