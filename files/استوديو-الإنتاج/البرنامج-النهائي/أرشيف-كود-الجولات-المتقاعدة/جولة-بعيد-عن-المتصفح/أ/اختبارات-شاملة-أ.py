#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات جولة أ: خام صعب → تصدير عبر البرنامج النهائي + واجهته الواحدة.
كل المخرجات داخل هذا المجلد. لا متصفح (HTTP محلي بـurllib)، لا نشر."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import copy, json, os, subprocess, sys, time, urllib.request, urllib.error
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
PROG = os.path.join(STUDIO, "البرنامج-النهائي", "برنامج.py")
OUT = os.path.join(HERE, "ناتج"); NEG = os.path.join(HERE, "حالات-سلبية")
os.makedirs(NEG, exist_ok=True)
R = []
def check(name, ok, detail=""):
    R.append({"اختبار": name, "ناجح": bool(ok), "تفصيل": str(detail)[:400]})
    print(("✓ " if ok else "✗ ") + name + (f" — {detail}" if detail else ""))

def run(cmd, timeout=300):
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr, round(time.time()-t0, 1)

def rms_db(path, a, b):
    p = subprocess.run(["ffmpeg","-v","error","-ss",str(a),"-t",str(b-a),
        "-i",path,"-ac","1","-ar","44100","-f","f32le","-"],
        capture_output=True, timeout=60)
    x = np.frombuffer(p.stdout, dtype=np.float32)
    if len(x) == 0: return -99.0
    return round(float(20*np.log10(np.sqrt(np.mean(x**2))+1e-9)), 1)

final = os.path.join(HERE, "نهائي-أ.mp4"); raw = os.path.join(HERE, "خام-مركب-صعب-جديد.mp4")
proj_path = os.path.join(HERE, "مشروع-المحرر.json")
proj = read_json(proj_path)

# 1) قياس صوت: موازنة الكسب وقص الذيل/الصمت
raw_s1, raw_s2 = rms_db(raw,3.3,5.9), rms_db(raw,9.55,12.15)
fin_s1, fin_s2 = rms_db(final,0.2,2.8), rms_db(final,3.45,6.05)
fin_s3, fin_s4 = rms_db(final,6.75,9.15), rms_db(final,9.85,12.9)
check("كسب الجملة الهادئة رُفع ~+10dB", fin_s1-raw_s1 > 7, f"خام {raw_s1} → نهائي {fin_s1} dBFS")
check("كسب الجملة الصاخبة خُفض ~-6dB", fin_s2-raw_s2 < -3, f"خام {raw_s2} → نهائي {fin_s2} dBFS")
spread = max(fin_s1,fin_s2,fin_s3,fin_s4)-min(fin_s1,fin_s2,fin_s3,fin_s4)
check("توازن الجمل الأربع ضمن 8dB", spread <= 8,
      f"S1 {fin_s1} S2 {fin_s2} S3 {fin_s3} S4 {fin_s4} انتشار {spread:.1f}")
dur = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
    "-of","csv=p=0",final],capture_output=True,text=True).stdout)
check("ذيل الخام وضربة الباب مقصوصان (المدة)", abs(dur-13.15) < 0.1 and rms_db(raw,23.9,24.6) > -20,
      f"نهائي {dur:.2f}ث من خام 26ث؛ ضربة الخام {rms_db(raw,23.9,24.6)} dBFS خارج القص")
check("نَفَس مقصوص قصير لا صمت طويل", rms_db(final,3.0,3.25) < fin_s1-10,
      f"فجوة {rms_db(final,3.0,3.25)} dBFS")

# 2) استئناف بالبصمة: إعادة تصدير لنفس المجلد
rc, so, se, dt = run(["python3", PROG, "تصدير", proj_path, "--out", OUT])
rep = json.loads(so) if so.strip().startswith("{") else {}
skipped = [s["name"] for s in rep.get("stages",[]) if s.get("skipped_resume")]
check("استئناف: إعادة التصدير تنجح وتتخطى مراحل بالبصمة",
      rc == 0 and len(skipped) >= 2, f"exit={rc} {dt}ث متخطاة={skipped}")

# 3) الواجهة الواحدة عبر HTTP محلي (لا متصفح)
port = 8871
srv = subprocess.Popen(["python3", PROG, "واجهة", "--project", proj_path,
                        "--out", OUT, "--port", str(port)],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
def http(method, path, body=None, headers=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type":"application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
try:
    for _ in range(50):
        try:
            st, _b = http("GET", "/api/health"); break
        except Exception: time.sleep(0.2)
    check("واجهة: /api/health", st == 200, st)
    st, b = http("GET", "/api/timeline"); tl = json.loads(b)
    check("واجهة: تايملاين 4 مسارات ومدة 13.15",
          st == 200 and len(tl.get("tracks",[])) == 4 and abs(tl.get("duration",0)-13.15) < 0.01,
          f"{st} tracks={len(tl.get('tracks',[]))} dur={tl.get('duration')}")
    st, b = http("GET", "/api/waveform"); wf = json.loads(b)
    peaks = wf.get("peaks") or wf.get("موجة") or []
    check("واجهة: موجة صوت غير فارغة", st == 200 and len(peaks) > 20, f"{st} peaks={len(peaks)}")
    st, b = http("POST", "/api/notes", {"time": 1.5, "text": "ملاحظة اختبار جولة أ"})
    check("واجهة: حفظ ملاحظة", st in (200,201), st)
    st, b = http("GET", "/api/notes")
    check("واجهة: قراءة الملاحظة المحفوظة", b"".join([]) == b"" and "ملاحظة اختبار" in b.decode("utf-8","ignore"), st)
    st, b = http("GET", "/media/final.mp4", headers={"Range":"bytes=0-1023"})
    check("واجهة: معاينة نهائي بـRange", st in (200,206) and len(b) > 100, f"{st} {len(b)}B")
    st, b = http("POST", "/api/proof", {})
    check("واجهة: زر proof ينفّذ فعليًا", st == 200, f"{st} {b[:160]}")
    st, b = http("POST", "/api/quality", {})
    check("واجهة: زر جودة Q1-Q7 ينفّذ فعليًا", st == 200, f"{st} {b[:160]}")
    t0 = time.time(); st, b = http("POST", "/api/export", {})
    check("واجهة: زر تصدير ينفّذ فعليًا (استئناف)", st == 200,
          f"{st} {round(time.time()-t0,1)}ث {b[:160]}")
    st, b = http("GET", "/")
    check("واجهة: صفحة HTML تايملاين", st == 200 and len(b) > 2000, f"{st} {len(b)}B")
finally:
    srv.terminate()
    try: srv.wait(timeout=10)
    except Exception: srv.kill()

# 4) حالات سلبية
def neg(name, mutate, expect_in=""):
    p = copy.deepcopy(proj); mutate(p)
    path = os.path.join(NEG, name + ".json")
    json.dump(p, open(path,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
    rc, so, se, dt = run(["python3", PROG, "فحص", path], timeout=60)
    check(f"سلبي: {name} يُرفض", rc != 0 and expect_in in (so+se),
          f"exit={rc} {(so+se)[-200:]}")
neg("هدف-نشر-بلا-إذن", lambda p: p["export"].update(targets=["youtube"]), "publish_permission")
def overlap(p):
    caps = [t for t in p["timeline"]["tracks"] if t["kind"]=="caption"][0]["clips"]
    caps[1]["timeline_start"] = caps[0]["timeline_start"] + 0.1
neg("كابشن-متداخل", overlap, "متداخل")
neg("حقل-مجهول", lambda p: p.update(حقل_غريب=1), "غير معروفة")
bad = os.path.join(NEG, "json-تالف.json"); open(bad,"w").write("{ليس json")
rc, so, se, dt = run(["python3", PROG, "فحص", bad], timeout=60)
check("سلبي: JSON تالف يُرفض بلا انهيار صامت", rc != 0, f"exit={rc} {(so+se)[-160:]}")
p = copy.deepcopy(proj)
p["timeline"]["tracks"][0]["clips"][0]["source"] = "غير-موجود.mp4"
path = os.path.join(NEG, "مصدر-مفقود.json")
json.dump(p, open(path,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
rc, so, se, dt = run(["python3", PROG, "تصدير", path, "--out",
                       os.path.join(NEG,"ناتج-مفقود")], timeout=180)
check("سلبي: مصدر مفقود يفشل التصدير صراحة", rc != 0, f"exit={rc} {(so+se)[-200:]}")

# 5) فخ SFX: مسار صوت بلا سرد → سقوط صامت، والفحص القبلي يصلحه (رندر فعلي قصير)
trap = copy.deepcopy(proj)
for t in trap["timeline"]["tracks"]:
    if t["kind"] == "audio":
        t["clips"] = [c for c in t["clips"] if c["id"] == "هبة"]
    if t["kind"] in ("video","caption"):
        t["clips"] = [c for c in t["clips"] if c["timeline_start"] < 3.0]
trap_path = os.path.join(NEG, "فخ-sfx-فقط.json")
json.dump(trap, open(trap_path,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
rc, so, se, dt = run(["python3", os.path.join(HERE,"فحص-قبلي-صوت.py"), "فحص", trap_path], 60)
check("فخ SFX: الفحص القبلي يرصد خطر سقوط السرد", rc == 1 and "narration_drop_risk\": true" in so, so[-200:])
fixed_path = os.path.join(NEG, "فخ-sfx-مصلح.json")
rc, so, se, dt = run(["python3", os.path.join(HERE,"فحص-قبلي-صوت.py"),
                       "إصلاح", trap_path, fixed_path], 60)
check("فخ SFX: الإصلاح يعكس السرد صوتًا صريحًا", rc == 0 and '"added_audio_clips": 1' in so, so[-200:])
for label, pp in [("مكسور", trap_path), ("مصلح", fixed_path)]:
    od = os.path.join(NEG, "ناتج-فخ-" + label)
    rc, so, se, dt = run(["python3", PROG, "تصدير", pp, "--out", od, "--base", HERE], timeout=300)
    fin = os.path.join(od, "نهائي-بكابشن.mp4")
    r = rms_db(fin, 0.2, 2.8) if os.path.isfile(fin) else -99
    check(f"فخ SFX رندر {label}: exit={rc} سرد RMS={r} dBFS",
          (rc == 1 and r < -35) if label=="مكسور" else (rc == 0 and r > -30),
          "المكسور: سرد صامت وبوابة proof أمسكته بعد الرندر (صمت 80%)" if label=="مكسور"
          else "المصلح أعاد السرد ونجح الخط")

# فخ يغطي: SFX مسموع بدل السرد — proof أمسكه أيضًا (عدم تزامن/ذروة)
cov = read_json(os.path.join(NEG,"ناتج-فخ-يغطي","نهائي-بكابشن-proof.json"))
check("فخ SFX يغطي: proof يرفض رغم صوت مسموع", cov.get("verdict")=="fail",
      f"{cov.get('درجة_من_10')}/10 {cov.get('أسباب_الفشل')}")

# 6) انحدار: مجموعات قائمة قراءة فقط (لا تكتب في مجلداتها)
for rel in ["اختبارات-النواة.py","اختبارات-الأساس.py","اختبارات-طبقة-نظام-البرومبتات.py"]:
    rc, so, se, dt = run(["python3", os.path.join(STUDIO, rel)], timeout=180)
    check(f"انحدار: {rel}", rc == 0, f"exit={rc} {dt}ث {(so+se).strip().splitlines()[-1] if (so+se).strip() else ''}")

ok = sum(r["ناجح"] for r in R)
summary = {"ناجح": ok, "فاشل": len(R)-ok, "الكل": len(R), "نتائج": R}
json.dump(summary, open(os.path.join(HERE,"نتائج-اختبارات-أ.json"),"w",encoding="utf-8"),
          ensure_ascii=False, indent=1)
with open(os.path.join(HERE,"نتائج-اختبارات-أ.txt"),"w",encoding="utf-8") as f:
    f.write(f"جولة بعيد عن المتصفح/أ: {ok}/{len(R)} ناجح\n")
    for r in R:
        f.write(f"[{'ناجح' if r['ناجح'] else 'فاشل'}] {r['اختبار']} — {r['تفصيل']}\n")
print(f"\n{ok}/{len(R)} ناجح")
sys.exit(0 if ok == len(R) else 1)
