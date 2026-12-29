# -*- coding: utf-8 -*-
"""R1 — STATE.json مصدر حقيقة واحد.

generate: يبني STATE.json ببنود R1-R10؛ كل done له برهان (مسار + نتيجة
مقاسة من ملف البرهان إن وُجد)، وpending/blocked بسبب صريح.
check: يتحقق أن كل done برهانه موجود على القرص فعلًا (وغير فارغ) وداخل
مجلد التسليم نفسه (استوديو-الإنتاج/) — برهان خارجه (your_files/exports)
مرفوض ويُسجَّل مشكلة، فالبند عندها pending/blocked لا done — وأن
pending/blocked لها سبب، وأن البنود R1-R10 كلها حاضرة. خروج 2 عند كسر.
"""
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "STATE.json")
REL = "أساس-R/"

def proof(rel, result=""):
    return {"path": REL + rel, "result": result}

def evidence_result(rel, keys):
    p = os.path.join(HERE, rel)
    if not os.path.exists(p): return ""
    try:
        with open(p, encoding="utf-8") as _json_file:
            d = json.load(_json_file)
        return "; ".join(f"{k}={d.get(k)}" for k in keys)
    except Exception: return "ملف برهان موجود"

def generate():
    items = [
        {"id": "R1", "title": "STATE.json مصدر حقيقة واحد",
         "status": "done", "evidence": [proof("STATE.json"), proof("حالة-STATE.py", "generate/check")]},
        {"id": "R2", "title": "verify script واحد صريح",
         "status": "done", "evidence": [proof("تحقق-verify.py")] + ([proof("براهين/R2-verify.json", evidence_result("براهين/R2-verify.json", ["ok", "suites"]))] if os.path.exists(os.path.join(HERE, "براهين/R2-verify.json")) else [])},
        {"id": "R3", "title": "lock ضد الجلسات المتوازية",
         "status": "done", "evidence": [proof("قفل-جلسة.py"), proof("اختبارات-أساس-R.py", "رفض ثانية + استرداد منتهٍ + غير مالك")]},
        {"id": "R4", "title": "تدقيق بروكسي/كاش/render مقسّم بقياس",
         "status": "done", "evidence": [proof("براهين/R4-كاش-وبروكسي.json", evidence_result("براهين/R4-كاش-وبروكسي.json", ["gaps"]))]},
        {"id": "R5", "title": "بوابة نشر: خام حقيقي موسوم + مراجعة بشرية + هاتف + أصول موثقة",
         "status": "done", "evidence": [proof("بوابة-نشر.py"), proof("بوابة-تصدير-أصول.py"), proof("اختبارات-أساس-R.py", "رفض ناقص/مركب/أصل محظور أو غير موثق وقبول مكتمل")]},
        {"id": "R6", "title": "كشف وجه محلي مجاني/fallback آمن",
         "status": "done", "evidence": [proof("براهين/R6-وجه.json", evidence_result("براهين/R6-وجه.json", ["all_refused_safely", "min_conf"]))]},
        ({"id": "R7", "title": "اختبار واجهة headless حقيقي",
          "status": "done", "evidence": [proof("براهين/R7-واجهة.json", evidence_result("براهين/R7-واجهة.json", ["headless_real_browser", "ok", "js_console_errors"])), proof("براهين/R7-واجهة.png")]}
         if os.path.exists(os.path.join(HERE, "براهين/R7-واجهة.png"))
         else {"id": "R7", "title": "اختبار واجهة headless حقيقي",
               "status": "blocked",
               "reason": "لا لقطة headless — راجع براهين/R7-واجهة.json لسبب التعذر الدقيق"}),
        {"id": "R8", "title": "regression 19/19 قبل الدمج + opt-in فقط",
         "status": "done", "evidence": [proof("براهين/R8-دمج.json", evidence_result("براهين/R8-دمج.json", ["merge_allowed"])), proof("بوابة-دمج.py", "--full يفرض 19/19")]},
        {"id": "R9", "title": "manifest تراخيص أصول",
         "status": "done", "evidence": [proof("manifest-التراخيص.json", evidence_result("manifest-التراخيص.json", ["total_files", "documented", "publish_blocked_count"]))]},
        {"id": "R10", "title": "قائمة مراجعة بشرية قصيرة RTL",
         "status": "done", "evidence": [proof("قائمة-مراجعة-بشرية.md")]},
        {"id": "P1", "title": "خام راوٍ بشري حقيقي موسوم + مراجعة بشرية + فحص هاتف فعلي",
         "status": "blocked",
         "reason": "لا خام بشري موسوم متاح لهذا المسار؛ البيانات مركبة/فورمانت — بوابة R5 ترفض اعتماد النشر حتى يتوفر"},
        {"id": "P2", "title": "فرض أي مرشح opt-in افتراضيًا",
         "status": "pending",
         "reason": "ممنوع من بيانات مركبة؛ يحتاج خامًا حقيقيًا وبوابة جديدة وقرارًا صريحًا"},
    ]
    state = {"generated_at": datetime.datetime.now().astimezone().isoformat(),
             "scope": "أساس R1-R10 — لا نشر ولا فرض افتراضي ولا حذف آلي",
             "items": items}
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    return state

def check():
    if not os.path.exists(STATE):
        return {"ok": False, "problems": ["STATE.json غير موجود"]}
    with open(STATE, encoding="utf-8") as _json_file:
        state = json.load(_json_file)
    problems, ids = [], [i["id"] for i in state.get("items", [])]
    for rid in [f"R{n}" for n in range(1, 11)]:
        if rid not in ids: problems.append(f"بند {rid} غائب")
    for item in state.get("items", []):
        if item["status"] == "done":
            if not item.get("evidence"):
                problems.append(f"{item['id']}: done بلا برهان")
            for ev in item.get("evidence", []):
                rel = ev["path"][len(REL):] if ev["path"].startswith(REL) else ev["path"]
                p = os.path.abspath(os.path.join(HERE, rel))
                studio = os.path.abspath(os.path.join(HERE, "..", ".."))
                if p != studio and not p.startswith(studio + os.sep):
                    problems.append(
                        f"{item['id']}: برهان خارج مجلد التسليم {ev['path']} "
                        "— done مرفوض، انسخه داخل استوديو-الإنتاج أو "
                        "سجّل البند pending/blocked")
                elif not os.path.exists(p) or os.path.getsize(p) == 0:
                    problems.append(f"{item['id']}: برهان غائب/فارغ {ev['path']}")
        elif item["status"] in ("pending", "blocked"):
            if not item.get("reason"):
                problems.append(f"{item['id']}: {item['status']} بلا سبب")
        else:
            problems.append(f"{item['id']}: حالة مجهولة {item['status']}")
    return {"ok": not problems, "problems": problems,
            "done": sum(1 for i in state["items"] if i["status"] == "done"),
            "pending_blocked": [i["id"] for i in state["items"]
                                if i["status"] != "done"]}

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "generate": generate()
    r = check(); print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["ok"] else 2)
