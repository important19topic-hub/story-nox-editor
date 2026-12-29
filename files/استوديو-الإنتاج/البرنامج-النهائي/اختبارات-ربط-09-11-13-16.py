#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ربط 09/11/13/16 في القانوني برنامج.py: CLI عربي/إنجليزي
+ HTTP فعلي، قبول ورفض خاطئ لكل وحدة، وخادم حي بعد الخطأ.
لا نشر/حذف/مدفوع/اعتماد ذاتي من أي مسار. بلا regression كامل."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "مؤقت-اختبار-ربط-09-11-13-16")
spec = importlib.util.spec_from_file_location(
    "final_program_wire", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_wire"] = prog
spec.loader.exec_module(prog)

PASS = FAIL = 0


def check(name, cond, extra=""):
    global PASS, FAIL
    PASS, FAIL = PASS + bool(cond), FAIL + (not cond)
    print(("PASS " if cond else "FAIL ") + name
          + (f" | {extra}" if extra and not cond else ""))


def cli(cmd, payload=None, raw=None):
    args = [sys.executable, os.path.join(HERE, "برنامج.py"), cmd]
    if raw is not None:
        args.append(raw)
    elif payload is not None:
        args.append(json.dumps(payload, ensure_ascii=False))
    r = subprocess.run(args, capture_output=True, text=True, timeout=120)
    try:
        body = json.loads(r.stdout)
    except json.JSONDecodeError:
        body = {"_stdout": r.stdout, "_stderr": r.stderr}
    return r.returncode, body


GOOD_SHOT = {
    "name": "جيدة",
    "moves": [{"kind": "push_in", "motive": "تصعيد",
               "easing": "ease_inout_sine", "amplitude": 0.12,
               "duration_s": 3.0}],
    "scenes": [
        {"name": "أ", "screen_dir": "يمين", "light_dir": "يسار",
         "palette": [20, 20, 30], "subject_x": 0.5, "style": "داكن",
         "shock_words": 1, "exit_velocity": 0.3, "entry_velocity": 0.3},
        {"name": "ب", "screen_dir": "يمين", "light_dir": "يسار",
         "palette": [25, 22, 34], "subject_x": 0.55, "style": "داكن",
         "shock_words": 0, "exit_velocity": 0.3, "entry_velocity": 0.32}],
    "human_scores": {"تكوين": 8, "نص_وقراءة": 8,
                     "صوت_ومزامنة": 8, "وحدة_ستايل": 8}}
BAD_SHOT = {"name": "سيئة", "moves": [], "scenes": [],
            "human_scores": {k: 2 for k in GOOD_SHOT["human_scores"]}}
TEAM_OK = {"task": {"title": "خطة+فحص", "input": {"clips": 2}},
           "assignments": ["03", "09"],
           "deliveries": {
               "03": {"output": {"plan": ["a", "b"]},
                      "evidence": "خطة من المدخل"},
               "09": {"output": {"passed": 3}, "evidence": "فحص مقاس",
                      "verdict": "pass"}}}


def main():
    # ---------------- CLI: 16 منتقي
    code, r = cli("منتقي-16", [{"list": "06", "item": 1,
                                "why_now": "أعلى أثر الآن"}])
    check("CLI16 قبول عربي خروج 0 ومعرف 06-01",
          code == 0 and r["ok"] and r["batch"][0]["id"] == "06-01", r)
    code, r = cli("prompt16-select", {"selections": [
        {"list": "07", "item": 5, "why_now": "سبب"}]})
    check("CLI16 قبول إنجليزي {selections}", code == 0 and r["count"] == 1, r)
    code, r = cli("منتقي-16", [{"list": "06", "item": 99, "why_now": "x"}])
    check("CLI16 خارج القائمة رفض خروج 2 بلا استبدال",
          code == 2 and not r["ok"] and r["batch"] == []
          and "خارج قائمة" in r["rejected"][0]["reason"], r)
    code, r = cli("منتقي-16", [{"list": "06", "item": 1}])
    check("CLI16 بلا لماذا-الآن رفض خروج 2",
          code == 2 and "لماذا-الآن" in r["rejected"][0]["reason"], r)
    code, r = cli("منتقي-16", raw="{ليس json")
    check("CLI16 JSON فاسد خروج 2 منظم",
          code == 2 and r["ok"] is False and "JSON" in r["error"], r)
    code, r = cli("منتقي-16", {"selections": [
        {"list": "06", "item": 1, "why_now": "x"}], "publish": True})
    check("CLI16 مفتاح publish محظور خروج 2",
          code == 2 and "محظورة" in r["error"], r)

    # ---------------- CLI: 09 روبريك
    code, r = cli("روبريك-موشن-09")
    check("CLI09 وثيقة: 8 مراجع و6 معايير وحد شحن 6",
          code == 0 and r["references_total"] == 8
          and len(r["criteria"]) == 6 and r["ship_min"] == 6.0, r)
    code, r = cli("motion-rubric-09", {"shots": [GOOD_SHOT]})
    check("CLI09 بوابة جيدة خروج 0 شحن مسموح",
          code == 0 and r["ship_allowed"] is True
          and r["cards"][0]["score_1_10"] >= 8, r)
    code, r = cli("روبريك-موشن-09", {"shots": [GOOD_SHOT, BAD_SHOT]})
    check("CLI09 تحت 6 حجب إعادة خروج 1",
          code == 1 and r["ship_allowed"] is False and r["redo"] == ["سيئة"], r)
    prov = {k: v for k, v in GOOD_SHOT.items() if k != "human_scores"}
    code, r = cli("روبريك-موشن-09", {"shot": prov})
    check("CLI09 غياب بشري مؤقت محجوب خروج 1",
          code == 1 and r["provisional"] and len(r["missing_human"]) == 4, r)
    code, r = cli("روبريك-موشن-09",
                  {"shot": {"name": "x", "human_scores": {"تكوين": 11}}})
    check("CLI09 درجة بشرية 11 رفض خروج 2",
          code == 2 and r["ok"] is False and "خارج 1-10" in r["error"], r)

    # ---------------- CLI: 11 فريق
    code, r = cli("مشغل-فريق-11")
    check("CLI11 عينة محرر→QA جاهز لاعتماد بشري فقط",
          code == 0 and r["sign_off"]["status"] == "ready_for_human_approval"
          and r["final_approval"] is None
          and r["publish"] == "blocked_no_explicit_permission"
          and [h["role"] for h in r["handoffs"]] == ["03", "09"], r)
    check("CLI11 بصمة تسليم المحرر = مدخل QA",
          r["handoffs"][0]["delivery"]["output_fingerprint"]
          == r["handoffs"][1]["handoff_in"]["input_fingerprint"])
    code, r = cli("team-run-11", TEAM_OK)
    check("CLI11 إعلاني إنجليزي جاهز لاعتماد بشري",
          code == 0 and r["ok"]
          and r["sign_off"]["status"] == "ready_for_human_approval", r)
    missing = json.loads(json.dumps(TEAM_OK))
    del missing["deliveries"]["09"]
    code, r = cli("مشغل-فريق-11", missing)
    check("CLI11 نقص تسليم QA حجب آلي خروج 1",
          code == 1 and r["sign_off"]["status"] == "blocked"
          and any("09" in x for x in r["sign_off"]["reasons"]), r)
    pub = json.loads(json.dumps(TEAM_OK))
    pub["assignments"] = ["03", "10"]
    pub["deliveries"]["10"] = pub["deliveries"].pop("09")
    code, r = cli("مشغل-فريق-11", pub)
    check("CLI11 ناشر 10 خارج التشغيل الآلي خروج 2",
          code == 2 and "الناشر" in r["error"], r)
    mgr = json.loads(json.dumps(TEAM_OK))
    mgr["assignments"] = ["00", "09"]
    mgr["deliveries"]["00"] = mgr["deliveries"].pop("03")
    code, r = cli("مشغل-فريق-11", mgr)
    check("CLI11 مدير 00 خارج التسلسل الإعلاني خروج 2 (الكامل داخلي فقط)",
          code == 2 and "المدير" in r["error"], r)
    code, r = cli("مشغل-فريق-11", {**TEAM_OK, "approve": True})
    check("CLI11 مفتاح approve محظور خروج 2",
          code == 2 and "محظورة" in r["error"], r)

    # ---------------- CLI: 13 استمرار محدود
    code, r = cli("استمرار-محدود-13",
                  {"label": "رفع", "max_rounds": 5, "start": 3,
                   "step": 1, "target": 6})
    check("CLI13 معايير في الجولة 3/5 خروج 0 وبصمات برهان",
          code == 0 and r["stopped_by"] == "criteria" and r["success"]
          and r["rounds_run"] == 3
          and all(len(x["output_fingerprint"]) == 16 for x in r["rounds"]), r)
    code, r = cli("bounded-continue-13",
                  {"max_rounds": 2, "start": 0, "step": 1, "target": 9})
    check("CLI13 وقف حد معلن ليس نجاحًا خروج 1",
          code == 1 and r["stopped_by"] == "round-limit"
          and r["success"] is False
          and "وقفها حد الجولات" in r["announcement"], r)
    code, r = cli("استمرار-محدود-13", {"max_rounds": 21, "target": 6})
    check("CLI13 حد 21 رفض خروج 2",
          code == 2 and "max_rounds" in r["error"], r)
    code, r = cli("استمرار-محدود-13",
                  {"max_rounds": 3, "target": 6, "command": "rm -rf /"})
    check("CLI13 أمر خارجي محظور خروج 2",
          code == 2 and "محظورة" in r["error"], r)

    # ---------------- HTTP فعلي
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    with open(os.path.join(HERE, "عينة", "مشروع-صغير.json"),
              encoding="utf-8") as f:
        sample = json.load(f)
    proj = os.path.join(TMP, "مشروع.json")
    with open(proj, "w", encoding="utf-8") as f:
        json.dump(sample, f, ensure_ascii=False)
    server = prog.make_server(prog.UiState(proj, os.path.join(TMP, "ناتج")), 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def http(path, body=None, raw=None):
        data = raw if raw is not None else (
            json.dumps(body, ensure_ascii=False).encode()
            if body is not None else None)
        req = urllib.request.Request(
            base + path, data=data,
            headers={"Content-Type": "application/json"},
            method="POST" if data is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    try:
        code, r = http("/api/prompt09/rubric")
        check("HTTP09 GET وثيقة الروبريك 200",
              code == 200 and r["references_total"] == 8, r)
        code, r = http("/api/prompt16/select", {"selections": [
            {"item": "06-16", "why_now": "مزامنة الآن"}]})
        check("HTTP16 قبول 200 بمعرف 06-16",
              code == 200 and r["batch"][0]["id"] == "06-16", r)
        code, r = http("/api/prompt16/select", {"selections": [
            {"list": "06", "item": "نشر تلقائي", "why_now": "x"}]})
        check("HTTP16 خارج القائمتين 400 منظم",
              code == 400 and r["ok"] is False and r["rejected"], r)
        code, r = http("/api/prompt16/select",
                       {"selections": [{"list": "06", "item": 1}]})
        check("HTTP16 بلا لماذا-الآن 400",
              code == 400 and "لماذا-الآن" in r["rejected"][0]["reason"], r)
        code, r = http("/api/prompt09/gate", {"shots": [GOOD_SHOT]})
        check("HTTP09 بوابة جيدة 200", code == 200 and r["ship_allowed"], r)
        code, r = http("/api/prompt09/gate", {"shots": [BAD_SHOT]})
        check("HTTP09 تحت 6 حجب 400 إعادة",
              code == 400 and r["redo"] == ["سيئة"]
              and r["cards"][0]["verdict"] == "إعادة", r)
        code, r = http("/api/prompt09/gate", {"shots": "ليست قائمة"})
        check("HTTP09 مدخل فاسد 400 منظم",
              code == 400 and r["ok"] is False and r["error"], r)
        code, r = http("/api/prompt11/run", {})
        check("HTTP11 عينة 200 جاهز لاعتماد بشري فقط بلا نشر",
              code == 200
              and r["sign_off"]["status"] == "ready_for_human_approval"
              and r["final_approval"] is None, r)
        code, r = http("/api/prompt11/run", TEAM_OK)
        check("HTTP11 إعلاني 200 وبصمة تسليم متسلسلة",
              code == 200 and r["handoffs"][0]["delivery"]
              ["output_fingerprint"]
              == r["handoffs"][1]["handoff_in"]["input_fingerprint"], r)
        code, r = http("/api/prompt11/run", missing)
        check("HTTP11 نقص QA حجب 400",
              code == 400 and r["sign_off"]["status"] == "blocked", r)
        code, r = http("/api/prompt11/run", {**TEAM_OK, "delete": True})
        check("HTTP11 مفتاح delete محظور 400",
              code == 400 and "محظورة" in r["error"], r)
        code, r = http("/api/prompt13/run",
                       {"max_rounds": 5, "start": 3, "step": 1, "target": 6})
        check("HTTP13 معايير 200 في 3 جولات",
              code == 200 and r["success"] and r["rounds_run"] == 3, r)
        code, r = http("/api/prompt13/run",
                       {"max_rounds": 2, "start": 0, "step": 1, "target": 9})
        check("HTTP13 وقف حد 400 ليس نجاحًا",
              code == 400 and r["stopped_by"] == "round-limit"
              and r["success"] is False, r)
        code, r = http("/api/prompt13/run", {"max_rounds": 0, "target": 6})
        check("HTTP13 حد صفر 400 منظم",
              code == 400 and "max_rounds" in r["error"], r)
        code, r = http("/api/prompt13/run", raw=b"{bad json")
        check("HTTP JSON فاسد 400 منظم",
              code == 400 and r["ok"] is False and "JSON" in r["error"], r)
        code, r = http("/api/prompt16/select", raw=b"[1,2]")
        check("HTTP حمولة غير كائن 400 منظم",
              code == 400 and r["ok"] is False and r["error"], r)
        code, r = http("/api/health")
        check("الخادم حي بعد كل الأخطاء: health 200",
              code == 200 and r["ok"] is True, r)
        code, r = http("/api/prompt16/select", {"selections": [
            {"list": "07", "item": 5, "why_now": "بعد الأخطاء"}]})
        check("مسار ربط يعمل بعد الأخطاء أيضًا",
              code == 200 and r["count"] == 1, r)
    finally:
        server.shutdown()
        shutil.rmtree(TMP, ignore_errors=True)

    print(f"\n{PASS}/{PASS + FAIL} ناجح")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
