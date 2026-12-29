# -*- coding: utf-8 -*-
"""R7 — اختبار واجهة headless بعيدًا تمامًا عن متصفح المستخدم.

القاعدة الصارمة: /opt/meta-chromium/chrome هو متصفح Muse/المستخدم نفسه؛
لا يُشغَّل ولا يُلمس هنا إطلاقًا (مستبعد صراحة من المرشحين).

إن وُجد متصفح محلي مستقل (chromium/google-chrome/...) يُشغَّل headless
بملف تعريف مؤقت معزول في /tmp ضد خادم برنامج.py المحلي بمنفذ حر،
ويُلتقط DOM + لقطة PNG في براهين/. ملحوظة حدّ: هذا السكربت لا ينفذ
سحب/قص/split عبر CDP بعد؛ وجود متصفح مستقبلًا يحتاج طبقة تفاعل
(Playwright/CDP) لإكمال معيار R7 كاملًا.

إن لم يوجد (الحال المفحوصة): لا تثبيت كبير/مدفوع. يوثّق التعذر بأوامر
الفحص ومخرجاتها الحرفية، وينفّذ البديل الأدنى: خادم محلي + فحص
HTML/script-tags + node --check لكل سكربت مضمّن + تنفيذ السكربتات في
محاكاة DOM دنيا داخل Node (shim) + فحص وجود ربطيات السحب/القص/split
ساكنًا. هذا ليس متصفحًا حقيقيًا ولا يثبت تفاعل سحب/قص/split بصريًا؛
لكنه يلتقط صنف عيب «سكربت مكسور صامتًا» (SyntaxError في كتلة كاملة).
يكتب براهين/R7-واجهة.json. لا يعدّل برنامج.py ولا STATE.json.
"""
import datetime, hashlib, json, os, re, shutil, socket, subprocess, sys
import tempfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
# مرشحون مستقلون فقط — متصفح المستخدم مستبعد عمدًا ولا يُشغَّل أبدًا
CANDIDATES = ["chromium", "chromium-browser", "google-chrome",
              "google-chrome-stable", "chrome", "firefox"]
EXCLUDED_USER_BROWSER = "/opt/meta-chromium/chrome"

SHIM = r"""
const fs=require('fs');
const dir=process.argv[2], n=+process.argv[3];
const html=fs.readFileSync(dir+'/ui.html','utf8');
const ids=[...html.matchAll(/ id="([^"]+)"/g)].map(m=>m[1]);
function makeEl(id){const el={id:id||'',children:[],style:{},dataset:{},
 className:'',value:'',textContent:'',innerHTML:'',checked:false,
 disabled:false,classList:{add(){},remove(){},toggle(){},
 contains(){return false}},addEventListener(){},removeEventListener(){},
 appendChild(c){this.children.push(c);return c},append(){},prepend(){},
 remove(){},setAttribute(){},getAttribute(){return null},
 querySelector(){return makeEl()},querySelectorAll(){return[]},
 getBoundingClientRect(){return{left:0,top:0,width:800,height:100,
 right:800,bottom:100}},focus(){},click(){},
 play(){return Promise.resolve()},pause(){},load(){},
 getContext(){return new Proxy({},{get:(t,p)=>p==='canvas'?el:(()=>{}),
 set:()=>true})},closest(){return null},matches(){return false}};
 return el}
const byId={};ids.forEach(id=>byId[id]=makeEl(id));
global.document={readyState:'complete',
 getElementById:id=>byId[id]||null,querySelector:()=>makeEl(),
 querySelectorAll:()=>[],createElement:()=>makeEl(),
 createElementNS:()=>makeEl(),addEventListener(){},
 body:makeEl('body'),documentElement:makeEl('html'),
 head:makeEl('head'),title:''};
global.window=global;global.addEventListener=()=>{};
global.removeEventListener=()=>{};
global.location={href:'http://127.0.0.1/',search:'',reload(){}};
global.localStorage={getItem:()=>null,setItem(){},removeItem(){}};
global.navigator={userAgent:'node-dom-shim',language:'ar'};
global.fetch=()=>Promise.resolve({ok:true,status:200,
 json:async()=>({}),text:async()=>'{}'});
global.requestAnimationFrame=cb=>setTimeout(()=>cb(Date.now()),0);
global.ResizeObserver=class{observe(){}disconnect(){}};
global.IntersectionObserver=class{observe(){}disconnect(){}};
if(!global.URL.createObjectURL)global.URL.createObjectURL=()=>'blob:shim';
global.alert=()=>{};global.confirm=()=>true;global.prompt=()=>'';
process.on('unhandledRejection',e=>console.log(JSON.stringify(
 {async_error:String(e&&e.message||e)})));
for(let i=0;i<n;i++){
 const js=fs.readFileSync(dir+'/inline-'+i+'.js','utf8');
 try{eval(js);console.log(JSON.stringify({script:i,eval_ok:true}))}
 catch(e){console.log(JSON.stringify({script:i,eval_ok:false,
  error:e.constructor.name+': '+e.message}))}}
setTimeout(()=>process.exit(0),400);
"""


def run(cmd, timeout=60):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout)
        return {"command": " ".join(cmd), "exit": r.returncode,
                "stdout": r.stdout.strip()[-2000:],
                "stderr": r.stderr.strip()[-2000:]}
    except Exception as e:  # noqa: BLE001 - توثيق حرفي للتعذر
        return {"command": " ".join(cmd), "exit": None,
                "stdout": "", "stderr": f"{type(e).__name__}: {e}"}


def env_checks():
    checks = []
    for c in CANDIDATES + ["node", "npm", "npx", "python3"]:
        checks.append(run(["sh", "-c",
                           f"command -v {c} || echo '(not found)'"]))
    checks.append(run(["node", "--version"]))
    checks.append(run([sys.executable, "-c",
                       "import importlib.util as u;"
                       "print('playwright',u.find_spec('playwright'));"
                       "print('selenium',u.find_spec('selenium'))"]))
    checks.append(run(["node", "-e",
                       "for(const m of ['puppeteer','puppeteer-core',"
                       "'playwright','playwright-core','jsdom'])"
                       "{try{console.log(m,require.resolve(m))}"
                       "catch(e){console.log(m,'NOT_FOUND')}}"]))
    home = os.path.expanduser("~")
    checks.append(run(["ls", "-d",
                       f"{home}/.cache/ms-playwright",
                       f"{home}/.cache/puppeteer",
                       f"{home}/.cache/selenium",
                       "/opt/google"]))
    return checks


def find_browser():
    for c in CANDIDATES:
        p = shutil.which(c)
        if p and os.path.realpath(p) != EXCLUDED_USER_BROWSER:
            return p
    return None


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]; s.close(); return port


def main():
    browser = find_browser()
    prog = os.path.join(BASE, "برنامج.py")
    with open(prog, "rb") as f:
        prog_sha = hashlib.sha256(f.read()).hexdigest()
    report = {
        "checked_at_utc": datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        "program_py_sha256_at_test": prog_sha,
        "program_py_bytes": os.path.getsize(prog),
        "browser_binary": browser,
        "excluded_user_browser_not_touched": EXCLUDED_USER_BROWSER,
        "user_browser_touched": False,
        "headless_real_browser": False,
        "interactions_executed_in_real_browser": False,
        "screenshot": None, "screenshot_bytes": 0,
        "env_checks": env_checks(),
    }
    tmp = tempfile.mkdtemp(prefix="r7-"); port = free_port()
    report["server"] = f"http://127.0.0.1:{port}/ (منفذ حر، لا 8770)"
    server = subprocess.Popen(
        [sys.executable, prog, "واجهة", "--port", str(port),
         "--out", os.path.join(tmp, "out"), "--projects-dir", tmp],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        url = f"http://127.0.0.1:{port}/"; html = None
        for _ in range(60):
            try:
                html = urllib.request.urlopen(url, timeout=2).read().decode(
                    "utf-8", "replace"); break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        report["http_loaded"] = html is not None
        report["html_rtl"] = bool(html and 'dir="rtl"' in html)
        report["html_bytes"] = len(html.encode()) if html else 0
        if browser and html:
            profile = os.path.join(tmp, "profile")
            shot = os.path.join(HERE, "براهين", "R7-واجهة.png")
            os.makedirs(os.path.dirname(shot), exist_ok=True)
            common = [browser, "--headless=new", "--disable-gpu",
                      "--no-sandbox", "--disable-dev-shm-usage",
                      f"--user-data-dir={profile}",
                      "--virtual-time-budget=8000",
                      "--enable-logging=stderr", "--v=0"]
            ver = run([browser, "--version"])
            report["browser_version"] = (ver["stdout"] + ver["stderr"]).strip()
            dom = subprocess.run(common + ["--dump-dom", url],
                                 capture_output=True, text=True, timeout=120)
            d = dom.stdout
            report["headless_real_browser"] = bool(d and dom.returncode == 0)
            report["dom_bytes"] = len(d.encode())
            report["dom_rtl"] = 'dir="rtl"' in d
            report["dom_has_timeline_markers"] = any(
                m in d for m in ("تايملاين", "timeline", "كليب", "كابشن"))
            report["js_console_errors"] = [
                ln for ln in dom.stderr.splitlines()
                if "CONSOLE" in ln and any(
                    w in ln.lower() for w in ("error", "uncaught", "failed"))
            ][:10]
            subprocess.run(common + [f"--screenshot={shot}",
                                     "--window-size=1280,800", url],
                           capture_output=True, text=True, timeout=120)
            if os.path.exists(shot):
                report["screenshot"] = shot
                report["screenshot_bytes"] = os.path.getsize(shot)
            report["chrome_exit"] = dom.returncode
            report["chrome_stderr_tail"] = dom.stderr.strip().splitlines()[-5:]
            report["interactions_limit"] = (
                "رندر حقيقي + لقطة فقط؛ سحب/قص/split عبر CDP/Playwright "
                "غير منفذ في هذا السكربت بعد")
        if html:
            # ---- البديل الأدنى (يُشغَّل دائمًا كفحص سكربتات) ----
            scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S)
            js_all = "\n".join(scripts)
            ids = re.findall(r' id="([^"]+)"', html)
            dynamic_ids = set(re.findall(r"id=['\"]([A-Za-z0-9_-]+)['\"]",
                                         js_all))
            refs = set(re.findall(
                r"(?:getElementById|\$|\$07|el)\(['\"]([^'\"]+)['\"]\)",
                js_all))
            report["fallback_html"] = {
                "script_open_tags": html.count("<script"),
                "script_close_tags": html.count("</script>"),
                "script_blocks_parsed": len(scripts),
                "ids_in_html": len(ids),
                "id_refs_in_js": len(refs),
                "id_refs_missing_and_not_dynamic": sorted(
                    r for r in refs
                    if r not in ids and r not in dynamic_ids),
                "timeline_markers": any(
                    m in html for m in ("تايملاين", "كليب", "كابشن")),
            }
            report["fallback_interaction_bindings_static_only"] = {
                "attachDrag": "function attachDrag" in js_all,
                "attachDragX": "function attachDragX" in js_all,
                "pointerdown_listeners": js_all.count("pointerdown"),
                "split_button_bSplit": "bSplit" in html and "bSplit" in js_all,
                "trim_mentions": js_all.count("trim"),
                "note": "وجود ربطيات ساكنًا فقط — لا يثبت تفاعلًا مرندرًا",
            }
            with open(os.path.join(tmp, "ui.html"), "w",
                      encoding="utf-8") as f:
                f.write(html)
            node = shutil.which("node"); results = []
            for i, js in enumerate(scripts):
                p = os.path.join(tmp, f"inline-{i}.js")
                with open(p, "w", encoding="utf-8") as f:
                    f.write(js)
                entry = {"script": i, "bytes": len(js.encode())}
                if node:
                    r = run([node, "--check", p])
                    entry["node_check_exit"] = r["exit"]
                    entry["node_check_error_tail"] = (
                        r["stderr"].splitlines()[-6:] if r["stderr"] else [])
                results.append(entry)
            report["fallback_js_syntax"] = results
            if node and scripts:
                shim = os.path.join(tmp, "shim.js")
                with open(shim, "w", encoding="utf-8") as f:
                    f.write(SHIM)
                r = run([node, shim, tmp, str(len(scripts))], timeout=30)
                evals = []
                for ln in r["stdout"].splitlines():
                    try:
                        evals.append(json.loads(ln))
                    except Exception:  # noqa: BLE001
                        evals.append({"raw": ln})
                report["fallback_dom_shim_eval"] = {
                    "exit": r["exit"], "results": evals,
                    "stderr_tail": r["stderr"].splitlines()[-5:],
                    "note": "محاكاة DOM دنيا في Node (fetch/عناصر وهمية) — "
                            "ليست متصفحًا؛ تثبت فقط غياب/وجود أخطاء "
                            "syntax/runtime عند الإقلاع في الشيم",
                }
            syntax_ok = bool(results) and all(
                x.get("node_check_exit") == 0 for x in results)
            eval_ok = bool(report.get("fallback_dom_shim_eval")) and all(
                x.get("eval_ok") for x in
                report["fallback_dom_shim_eval"]["results"]
                if "script" in x)
            report["fallback_ok"] = bool(
                report["http_loaded"] and report["html_rtl"]
                and syntax_ok and eval_ok
                and report["fallback_html"]["script_open_tags"]
                == report["fallback_html"]["script_close_tags"]
                == len(scripts))
            broken = [x["script"] for x in results
                      if x.get("node_check_exit") not in (0, None)]
            if broken:
                report["broken_script_blocks"] = broken
                report["broken_note"] = (
                    "كتلة سكربت بها SyntaxError ستكون ميتة كاملة في أي "
                    "متصفح حقيقي (صنف عيب R7) — الإصلاح خارج مسار R7 "
                    "(لا تعديل برنامج.py/وحداته هنا)، يُرفع للمنسق")
        if not browser:
            report["unavailable"] = (
                "لا متصفح headless مستقل محليًا: chromium/chromium-browser/"
                "google-chrome/google-chrome-stable/chrome/firefox غير "
                "موجودة في PATH، وplaywright/selenium (Python) و"
                "puppeteer/playwright/jsdom (Node) غير مثبتة، ولا كاش "
                "ms-playwright/puppeteer/selenium. الموجود فقط Node. "
                f"{EXCLUDED_USER_BROWSER} هو متصفح المستخدم/Muse نفسه "
                "فمستبعد ولا يُلمس. لم يُثبَّت شيء كبير/مدفوع. البديل "
                "الأدنى منفذ أعلاه بحدوده المصرحة.")
        report["limits"] = [
            "لا متصفح حقيقي مرندر، لا لقطة، لا سحب/قص/split فعلي",
            "محاكاة DOM دنيا: عناصر/fetch وهمية، لا layout/paint/أحداث مؤشر حقيقية",
            "فحص الربطيات ساكن: وجود attachDrag/bSplit لا يثبت عملها بصريًا",
            "إكمال R7 يحتاج متصفحًا مستقلًا (تثبيت Chromium/Playwright "
            "قرار منسق/مستخدم لحجمه) أو فحصًا يدويًا بشريًا بديلًا",
        ]
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except Exception:  # noqa: BLE001
            server.kill()
    report["real_browser_ok"] = bool(
        report.get("headless_real_browser")
        and report.get("dom_rtl")
        and report.get("dom_has_timeline_markers")
        and not report.get("js_console_errors")
        and report.get("screenshot_bytes", 0) > 0
        and report.get("interactions_executed_in_real_browser"))
    # ok = البديل الأدنى سليم؛ لا يعني أبدًا اختبار متصفح حقيقي
    report["ok"] = bool(report.get("fallback_ok") or report["real_browser_ok"])
    os.makedirs(os.path.join(HERE, "براهين"), exist_ok=True)
    with open(os.path.join(HERE, "براهين", "R7-واجهة.json"), "w",
              encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
