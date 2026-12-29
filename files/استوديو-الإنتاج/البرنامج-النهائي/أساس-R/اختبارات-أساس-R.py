# -*- coding: utf-8 -*-
"""اختبارات أساس-R: R3 قفل، R5 بوابة نشر، R9 manifest، R10 قائمة، R1 حالة.
R4/R6/R7/R8 براهينها سكربتاتها في براهين/ (قياس/متصفح/أوامر فعلية)."""
import importlib.util, json, os, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
fails = []
def check(name, cond):
    print(f"{'✓' if cond else '✗'} {name}")
    if not cond: fails.append(name)

def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod); return mod

lock = load("r_lock", "قفل-جلسة.py")
gate = load("r_gate", "بوابة-نشر.py")
man = load("r_manifest", "manifest-تراخيص.py")
state = load("r_state", "حالة-STATE.py")

tmp = tempfile.mkdtemp(prefix="r-test-")
# R3
p = os.path.join(tmp, "s.lock")
a = lock.acquire(p, "session-A", ttl_s=60)
try:
    lock.acquire(p, "session-B", ttl_s=60); refused = False
except lock.LockHeld as e:
    refused = e.info.get("owner") == "session-A"
check("R3 جلسة ثانية تُرفض مع مالك القفل", refused)
try:
    lock.release(p, "wrong-token"); not_owner = False
except lock.NotOwner: not_owner = True
check("R3 غير المالك لا يحرر", not_owner and os.path.exists(p))
check("R3 المالك يحرر", lock.release(p, a["token"])["released"])
lock.acquire(p, "session-old", ttl_s=-1)  # منتهٍ فورًا
time.sleep(0.05)
b = lock.acquire(p, "session-B", ttl_s=60)
check("R3 قفل منتهٍ يُسترد بأمان", b["owner"] == "session-B")
check("R3 status مالك/عمر", lock.status(p)["info"]["owner"] == "session-B")
lock.release(p, b["token"])

# R5
raw = os.path.join(tmp, "raw-real.mp4")
with open(raw, "wb") as _f2_file:
    _f2_file.write(b"x")
full = {"real_raw_labeled": {"path": raw, "labeled_by": "بشري", "at": "2026-12-20"},
        "human_review": {"by": "بشري", "at": "2026-12-20"},
        "phone_check": {"by": "بشري", "at": "2026-12-20", "device": "هاتف"},
        "assets": ["04-النصوص-والفونتات/قوالب-النصوص/قالب-وصف-يوتيوب.txt"]}
check("R5 علامات مكتملة تُقبل", gate.check(full)["publish_approved"])
for key in ("real_raw_labeled", "human_review", "phone_check", "assets"):
    part = {k: v for k, v in full.items() if k != key}
    r = gate.check(part)
    check(f"R5 غياب {key} يُرفض", not r["publish_approved"] and key in r["missing"])
synth = json.loads(json.dumps(full)); synth["real_raw_labeled"]["path"] = raw + "-synthetic"
check("R5 خام مركب يُرفض", not gate.check(synth)["publish_approved"])
check("R5 فارغ يُرفض", not gate.check({})["publish_approved"])
unk = json.loads(json.dumps(full)); unk["assets"] = ["أصل-غير-موثق.wav"]
check("R5 أصل غير موثق في manifest يُرفض", not gate.check(unk)["publish_approved"])
empty_assets = json.loads(json.dumps(full)); empty_assets["assets"] = []
check("R5 تصريح لا أصول (قائمة فارغة) يُقبل", gate.check(empty_assets)["publish_approved"])
ag = load("r_assets", "بوابة-تصدير-أصول.py")
fake_man = os.path.join(tmp, "manifest.json")
with open(fake_man, "w", encoding="utf-8") as _f2_file:
    json.dump({"publish_blocked_count": 1, "publish_blocked": ["x/محظور.txt"],
               "entries": [{"file": "x/محظور.txt", "publish_blocked": True},
                           {"file": "x/موثق.txt", "publish_blocked": False}]},
              _f2_file)
check("بوابة أصول: محظور يُمنع", not ag.check_assets(["x/محظور.txt"], fake_man)["assets_approved"])
check("بوابة أصول: موثق يمر", ag.check_assets(["x/موثق.txt"], fake_man)["assets_approved"])
check("بوابة أصول: مسح نص مشروع يجد المحظور",
      ag.scan_text_for_blocked("استخدم محظور.txt هنا", fake_man)["blocked_refs"] == ["x/محظور.txt"])

# R9
m = man.build()
check("R9 manifest يغطي كل ملفات المكتبة", m["total_files"] >= 189
      and m["documented"] + m["publish_blocked_count"] == m["total_files"])
check("R9 كل موثق له ترخيص", all(e["license"] for e in m["entries"]
                                  if not e["publish_blocked"]))
check("R9 محظور النشر معلّم صراحة", all(
    e["publish_blocked"] for e in m["entries"] if not e["license"]))
tpl = [e for e in m["entries"] if "قوالب-النصوص" in e["file"]]
check("R9 قوالب النصوص الخمسة موثقة محليًا بلا حظر",
      len(tpl) == 5 and all(e["license"] and e["basis"]
                            and not e["publish_blocked"] for e in tpl))

# R10 + R1
with open(os.path.join(HERE, "قائمة-مراجعة-بشرية.md"), encoding="utf-8") as _f2_file:
    txt = _f2_file.read()
check("R10 قائمة RTL فيها سماع/مشاهدة/هاتف/كابشن/حقوق",
      'dir="rtl"' in txt and all(w in txt for w in
      ("سماع", "مشاهدة", "هاتف", "كابشن", "حقوق")))
if os.path.exists(os.path.join(HERE, "STATE.json")):
    r = state.check()
    check("R1 STATE: done ببرهان موجود وpending بسبب", r["ok"])
else:
    print("… R1 STATE.json لم يُولَّد بعد (يُولَّد بعد البراهين)")

print(f"\nأساس-R: {('فشل ' + str(fails)) if fails else 'كل الاختبارات ناجحة'}")
sys.exit(1 if fails else 0)
