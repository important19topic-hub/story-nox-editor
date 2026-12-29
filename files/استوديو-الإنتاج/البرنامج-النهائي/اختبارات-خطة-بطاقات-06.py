#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات 06-05 خطة بطاقات من مرجع/رابط: وحدة + CLI عربي/إنجليزي
+ HTTP فعلي على القانوني برنامج.py. مرجع معلوم ينتج بطاقات دقيقة
التوقيت/النص، فاسد يُرفض صراحة، رابط يُسجل ولا يُجلب (شبكة محجوبة
أثناء التوليد)، حالة pending_human_approval دائمًا، قياس زمن موجود،
وخادم حي بعد الرفض. بلا regression كامل."""
import importlib.util
import json
import math
import os
import shutil
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "مؤقت-اختبار-خطة-بطاقات-06")


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


plan = _load("plan06_cards_unit", "خطة-بطاقات-مرجع-06.py")
prog = _load("final_program_plan06", "برنامج.py")

PASS = FAIL = 0


def check(name, cond, extra=""):
    global PASS, FAIL
    PASS, FAIL = PASS + bool(cond), FAIL + (not cond)
    print(("PASS " if cond else "FAIL ") + name
          + (f" | {extra}" if extra and not cond else ""))


def rejects(name, payload, needle=""):
    try:
        plan.generate_plan(payload)
    except plan.PlanError as e:
        check(name, needle in str(e), str(e))
    except Exception as e:  # أي استثناء آخر = فشل لا رفض منظم
        check(name, False, f"{type(e).__name__}: {e}")
    else:
        check(name, False, "قُبل ولم يُرفض")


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


REF = {"segments": [
    {"start_s": 0, "end_s": 2.5,
     "text": "سمعت صوت أمي يناديني من آخر الممر المظلم الطويل"},
    {"start_s": 2.5, "end_s": 5.0, "text": "لكن أمي كانت نائمة بجانبي؟"},
    {"start_s": 6.0, "end_s": 6.5, "text": "توقف الصوت"}],
    "reference_url": "https://example.invalid/story-ref",
    "reference_title": "مرجع معلوم عند المشغّل"}


def main():
    # ---------------- وحدة: مرجع معلوم ← بطاقات دقيقة
    r = plan.generate_plan(json.loads(json.dumps(REF)))
    cards = r["cards"]
    check("قبول مرجع معلوم 3 بطاقات بمعرفات/ترتيب متسلسل",
          r["ok"] and r["card_count"] == 3
          and [c["id"] for c in cards]
          == ["card-001", "card-002", "card-003"]
          and [c["order"] for c in cards] == [1, 2, 3], r)
    check("توقيت/نص حرفي كما زُوّد بلا تغيير",
          [(c["start_s"], c["end_s"], c["text"]) for c in cards]
          == [(0.0, 2.5, REF["segments"][0]["text"]),
              (2.5, 5.0, REF["segments"][1]["text"]),
              (6.0, 6.5, REF["segments"][2]["text"])]
          and r["total_span_s"] == {"start_s": 0.0, "end_s": 6.5}, cards)
    check("كل بطاقة pending_human_approval ولا تطبيق/B-roll",
          all(c["status"] == "pending_human_approval" for c in cards)
          and r["safeguards"]["auto_apply"] is False
          and r["safeguards"]["broll_inserted"] is False
          and r["safeguards"]["events_invented_outside_text"] is False, r)
    check("كابشن مشتق ≤7 كلمات من النص نفسه",
          cards[0]["caption_suggestion"]
          == "سمعت صوت أمي يناديني من آخر الممر…"
          and cards[2]["caption_suggestion"] == "توقف الصوت", cards)
    check("هدف بصري مشتق: لقطة أصلية بتوقيتها ومقتطف النص",
          "0.000–2.500" in cards[0]["visual_goal"]
          and "سمعت صوت أمي" in cards[0]["visual_goal"]
          and "B-roll مُدرج" in cards[0]["visual_goal"]
          and cards[0]["suggestion_sources"]["visual_goal"]
          == "derived_from_text", cards[0])
    check("صوت مشتق: وقفة بعد الاستفهام وقصيرة بلا مؤثر",
          "علامة الاستفهام" in cards[1]["audio_suggestion"]
          and "لا مؤثر مقترح" in cards[2]["audio_suggestion"], cards)
    r2 = plan.generate_plan({"segments": [{
        "start_s": 10, "end_s": 14, "text": "فتح الباب ببطء",
        "visual_goal": "زوم بطيء على مقبض الباب",
        "caption": "الباب يُفتح", "audio": "صرير باب حقيقي خفيف"}]})
    c = r2["cards"][0]
    check("اقتراحات المشغّل تُحفظ حرفيًا ومصدرها operator",
          c["visual_goal"] == "زوم بطيء على مقبض الباب"
          and c["caption_suggestion"] == "الباب يُفتح"
          and c["audio_suggestion"] == "صرير باب حقيقي خفيف"
          and set(c["suggestion_sources"].values()) == {"operator"}, c)

    # ---------------- تفريغ موقوت
    rt = plan.generate_plan({"transcript":
                             "[00:01.500-00:04.000] أول جملة هنا\n"
                             "4.0-6.25 ثاني جملة؟\n"
                             "[01:00:00-01:00:02] جملة أخيرة"})
    check("تفريغ موقوت MM:SS وثوانٍ وHH:MM:SS دقيق",
          [(x["start_s"], x["end_s"]) for x in rt["cards"]]
          == [(1.5, 4.0), (4.0, 6.25), (3600.0, 3602.0)]
          and rt["cards"][1]["text"] == "ثاني جملة؟", rt["cards"])

    # ---------------- قياس الزمن والمقارنة اليدوية
    check("generation_ms مقاس موجود وبلا يدوي لا مقارنة/ادعاء",
          isinstance(r["timing"]["generation_ms"], float)
          and r["timing"]["generation_ms"] >= 0
          and r["timing"]["manual_baseline_ms"] is None
          and r["timing"]["comparison"] is None
          and "لا ادعاء تفوق" in r["timing"]["note"], r["timing"])
    rm = plan.generate_plan({**REF, "manual_baseline_ms": 1800000})
    comp = rm["timing"]["comparison"]
    check("قياس يدوي من المشغّل: مقارنة أرقام كما هي بلا حكم جودة",
          comp["manual_baseline_ms"] == 1800000.0
          and comp["generation_ms"] == rm["timing"]["generation_ms"]
          and comp["manual_to_generation_ratio"] > 1
          and "غير مُتحقق منه" in comp["basis"], comp)
    check("بصمة حتمية: نفس المدخل نفسها ونص مختلف يغيّرها",
          plan.generate_plan(json.loads(json.dumps(REF)))
          ["plan_fingerprint"] == r["plan_fingerprint"]
          and plan.generate_plan({"segments": [{
              "start_s": 0, "end_s": 1, "text": "نص آخر"}]})
          ["plan_fingerprint"] != r["plan_fingerprint"])

    # ---------------- الرابط يُسجل ولا يُجلب
    check("رابط مسجل وurl_fetched=False",
          r["reference"]["url"] == REF["reference_url"]
          and r["reference"]["url_fetched"] is False, r["reference"])
    src = open(os.path.join(HERE, "خطة-بطاقات-مرجع-06.py"),
               encoding="utf-8").read()
    check("الوحدة بلا أي استيراد شبكي",
          not any(k in src for k in ("import urllib", "import requests",
                                     "import socket", "http.client",
                                     "urlopen")), "")
    real_connect, real_create = socket.socket.connect, \
        socket.create_connection

    def _blocked(*a, **k):
        raise AssertionError("محاولة شبكة أثناء توليد البطاقات")

    socket.socket.connect = _blocked
    socket.create_connection = _blocked
    try:
        rn = plan.generate_plan(json.loads(json.dumps(REF)))
        check("توليد برابط وشبكة محجوبة ينجح (لا جلب أبدًا)",
              rn["ok"] and rn["reference"]["url_fetched"] is False, rn)
    except AssertionError as e:
        check("توليد برابط وشبكة محجوبة ينجح (لا جلب أبدًا)", False, e)
    finally:
        socket.socket.connect, socket.create_connection = \
            real_connect, real_create

    # ---------------- رفض الفاسد صراحة
    seg = lambda s, e, t="نص": {"start_s": s, "end_s": e, "text": t}
    rejects("رفض تداخل توقيتات", {"segments": [seg(0, 3), seg(2, 4)]},
            "يتداخل")
    rejects("رفض توقيت متناقص", {"segments": [seg(5, 6), seg(1, 2)]},
            "يتداخل")
    rejects("رفض نهاية قبل البداية", {"segments": [seg(3, 3)]}, "بعد")
    rejects("رفض نص فارغ", {"segments": [seg(0, 1, "  ")]}, "غير فارغ")
    rejects("رفض مقطع بلا نص", {"segments": [{"start_s": 0,
                                               "end_s": 1}]}, "إلزامي")
    rejects("رفض توقيت bool", {"segments": [seg(True, 2)]}, "رقمًا")
    rejects("رفض توقيت NaN",
            {"segments": [seg(0, math.nan)]}, "منتهيًا")
    rejects("رفض بداية سالبة", {"segments": [seg(-1, 2)]}, "خارج")
    rejects("رفض مدة فوق الحد المعلن", {"segments": [seg(0, 3601)]},
            "الحد المعلن")
    rejects("رفض نص فوق الحد المعلن",
            {"segments": [seg(0, 1, "x" * 2001)]}, "الحد المعلن")
    rejects("رفض مقاطع فوق الحد المعلن",
            {"segments": [seg(i, i + 0.5) for i in range(501)]},
            "الحد المعلن")
    rejects("رفض segments فارغة", {"segments": []}, "غير فارغة")
    rejects("رفض segments+transcript معًا",
            {"segments": [seg(0, 1)], "transcript": "0-1 نص"}, "واحدًا")
    rejects("رفض بلا segments ولا transcript", {}, "واحدًا")
    rejects("رفض مفتاح غير معروف", {"segments": [seg(0, 1)],
                                     "style": "داكن"}, "غير معروفة")
    for key in ("publish", "delete", "paid", "approve", "auto_apply",
                "fetch", "download", "status"):
        rejects(f"رفض مفتاح محظور {key}",
                {"segments": [seg(0, 1)], key: True}, "محظورة")
    rejects("رفض اعتماد داخل مقطع",
            {"segments": [{**seg(0, 1), "approve": True}]}, "محظورة")
    rejects("رفض رابط file://",
            {"segments": [seg(0, 1)],
             "reference_url": "file:///etc/passwd"}, "http")
    rejects("رفض قياس يدوي غير موجب",
            {"segments": [seg(0, 1)], "manual_baseline_ms": 0}, "موجب")
    rejects("رفض سطر تفريغ فاسد برقمه",
            {"transcript": "[0-1] سليم\nسطر بلا توقيت"}, "سطر التفريغ 2")
    rejects("رفض ثوانٍ ≥60 في التفريغ",
            {"transcript": "[00:75-01:20] نص"}, "≥60")
    rejects("رفض حمولة غير كائن", [seg(0, 1)], "كائن")

    # ---------------- CLI عربي/إنجليزي/@ملف
    code, r = cli("خطة-بطاقات-06", REF)
    check("CLI عربي قبول خروج 0 وبطاقات pending وقياس زمن",
          code == 0 and r["card_count"] == 3
          and all(x["status"] == "pending_human_approval"
                  for x in r["cards"])
          and r["timing"]["generation_ms"] >= 0, r)
    code, r = cli("plan-cards-06", {"transcript": "[0-2] جملة واحدة"})
    check("CLI إنجليزي تفريغ خروج 0", code == 0
          and r["cards"][0]["text"] == "جملة واحدة", r)
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    ref_path = os.path.join(TMP, "مرجع.json")
    with open(ref_path, "w", encoding="utf-8") as f:
        json.dump(REF, f, ensure_ascii=False)
    code, r = cli("خطة-بطاقات-06", raw="@" + ref_path)
    check("CLI @ملف مرجع خروج 0", code == 0 and r["card_count"] == 3, r)
    code, r = cli("خطة-بطاقات-06",
                  {"segments": [seg(0, 3), seg(2, 4)]})
    check("CLI تداخل رفض خروج 2", code == 2 and "يتداخل" in r["error"], r)
    code, r = cli("خطة-بطاقات-06",
                  {"segments": [seg(0, 1)], "publish": True})
    check("CLI نشر محظور خروج 2", code == 2 and "محظورة" in r["error"], r)
    code, r = cli("خطة-بطاقات-06", raw="{ليس JSON")
    check("CLI JSON فاسد خروج 2", code == 2 and "غير صالح" in r["error"], r)

    # ---------------- HTTP فعلي على القانوني
    with open(os.path.join(HERE, "عينة", "مشروع-صغير.json"),
              encoding="utf-8") as f:
        sample = json.load(f)
    proj = os.path.join(TMP, "مشروع.json")
    with open(proj, "w", encoding="utf-8") as f:
        json.dump(sample, f, ensure_ascii=False)
    server = prog.make_server(
        prog.UiState(proj, os.path.join(TMP, "ناتج")), 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def http(body=None, raw=None):
        data = raw if raw is not None else json.dumps(
            body, ensure_ascii=False).encode()
        req = urllib.request.Request(
            base + "/api/plan06/cards", data=data,
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    try:
        code, r = http(REF)
        check("HTTP قبول 200 بطاقات دقيقة pending وقياس زمن ورابط بلا جلب",
              code == 200 and r["card_count"] == 3
              and r["cards"][1]["text"] == REF["segments"][1]["text"]
              and all(x["status"] == "pending_human_approval"
                      for x in r["cards"])
              and r["timing"]["generation_ms"] >= 0
              and r["reference"]["url_fetched"] is False, r)
        code, r = http({"segments": [seg(0, 3), seg(2, 4)]})
        check("HTTP تداخل 400 منظم",
              code == 400 and r["ok"] is False and "يتداخل" in r["error"], r)
        code, r = http({"segments": [seg(0, 1)], "approve": True})
        check("HTTP اعتماد ذاتي محظور 400",
              code == 400 and "محظورة" in r["error"], r)
        code, r = http(raw=b"[1,2]")
        check("HTTP حمولة غير كائن 400",
              code == 400 and r["ok"] is False, r)
        code, r = http({"transcript": "[0-2] بعد الرفض",
                        "manual_baseline_ms": 600000})
        check("HTTP خادم حي بعد الرفض ومقارنة يدوية حاضرة",
              code == 200 and r["cards"][0]["text"] == "بعد الرفض"
              and r["timing"]["comparison"]["manual_baseline_ms"]
              == 600000.0, r)
    finally:
        server.shutdown()
        shutil.rmtree(TMP, ignore_errors=True)

    print(f"\n{PASS} ناجح / {FAIL} فاشل")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
