# -*- coding: utf-8 -*-
"""R3 — قفل ملف ضد الجلسات المتوازية.

acquire: إنشاء حصري (O_EXCL) لملف JSON فيه المالك وpid ووقت البدء وانتهاء.
جلسة ثانية أثناء قفل حي تُرفض (LockHeld) مع بيانات المالك — لا انتظار صامت.
قفل منتهي العمر (expires_at < الآن) يُسترد بأمان: يُنقل جانبًا بذرة فريدة ثم
يُنشأ قفل جديد حصريًا؛ إن سبقنا غيرنا للاسترداد نُرفض.
release: المالك فقط (token مطابق)؛ غير المالك يُرفض ولا يحذف.
CLI: acquire|release|status [--lock مسار] [--owner اسم] [--ttl ثوانٍ] [--token T]
"""
import json, os, secrets, sys, time

class LockHeld(Exception):
    def __init__(self, info): super().__init__("القفل محجوز"); self.info = info
class NotOwner(Exception): pass

def _read(path):
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception: return None

def status(path):
    info = _read(path)
    if info is None:
        return {"locked": os.path.exists(path), "info": None,
                "expired": False, "corrupt": os.path.exists(path)}
    return {"locked": True, "info": info,
            "age_s": round(time.time() - info.get("started_at", 0), 1),
            "expired": time.time() >= info.get("expires_at", 0),
            "corrupt": False}

def acquire(path, owner, ttl_s=3600):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    token = secrets.token_hex(16); now = time.time()
    payload = {"owner": owner, "pid": os.getpid(), "token": token,
               "started_at": now, "expires_at": now + ttl_s, "ttl_s": ttl_s}
    for _ in range(3):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False)
            return payload
        except FileExistsError:
            st = status(path)
            if st["corrupt"]:
                raise LockHeld({"corrupt_lock": True, "path": path,
                                "warning": "قفل تالف لا يُسترد آليًا — فحص بشري"})
            if not st["expired"]:
                raise LockHeld(st["info"])
            # استرداد آمن: نقل ذري لاسم فريد؛ من ينجح بالنقل وحده يكمل
            aside = f"{path}.expired-{secrets.token_hex(6)}"
            try: os.rename(path, aside)
            except FileNotFoundError: continue
            os.unlink(aside)
    raise LockHeld(_read(path) or {})

def release(path, token):
    info = _read(path)
    if info is None: return {"released": False, "reason": "لا قفل"}
    if info.get("token") != token:
        raise NotOwner("غير المالك لا يحرر القفل")
    os.unlink(path); return {"released": True, "owner": info.get("owner")}

if __name__ == "__main__":
    args = sys.argv[1:]; cmd = args[0] if args else "status"
    def opt(n, d=None): return args[args.index(n) + 1] if n in args else d
    lock = opt("--lock", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".session.lock"))
    try:
        if cmd == "acquire":
            print(json.dumps(acquire(lock, opt("--owner", "session"),
                                     float(opt("--ttl", 3600))), ensure_ascii=False))
        elif cmd == "release":
            print(json.dumps(release(lock, opt("--token", "")), ensure_ascii=False))
        else:
            print(json.dumps(status(lock), ensure_ascii=False))
    except (LockHeld, NotOwner) as e:
        print(json.dumps({"refused": True, "error": str(e),
                          "info": getattr(e, "info", None)}, ensure_ascii=False))
        sys.exit(2)
