#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
طبقة أماكن ربط الموصلات — تقرأ الحالة من موصلات.json دون أي أسرار،
وتوجّه كل دور (تفريغ، صورة مصغرة، نشر...) إلى الموصل إن كان متصلًا
ومسموحًا، وإلا إلى البديل المحلي المجاني، فلا ينكسر الأساس المحلي أبدًا.

بوابة الدفع: أي استدعاء مدفوع ممنوع افتراضيًا. لا يمر إلا بإذن صريح
يمرَّر وقت الاستدعاء نفسه (explicit_permission=True)؛ الإذن لا يُحفظ
في ملف ولا يُورَّث لاستدعاء آخر. هذه الوحدة لا تجري أي اتصال شبكي
ولا تستهلك أي رصيد: هي بوابة قرار فقط، والتنفيذ الفعلي عند الموصل
يتم بأدوات Muse بعد اجتياز البوابة.

استعمال:
  python3 موصلات.py --status
  python3 موصلات.py --role transcription
  python3 موصلات.py --check-paid runway            # يُحظر (رمز خروج 2)
  python3 موصلات.py --check-paid runway --explicit-permission
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, "موصلات.json")

SECRET_KEY = re.compile(r"(api[_-]?key|token|secret|password|passwd|credential|bearer|session|cookie|private[_-]?key)", re.I)
CONNECTED = {"connected", "connected_reserve"}


class PaidCallBlocked(PermissionError):
    """استدعاء مدفوع بلا إذن صريح لكل استدعاء."""


class ConnectorNotConnected(RuntimeError):
    """الموصل بانتظار ربط المستخدم؛ استخدم البديل المحلي."""


def _reject_secrets(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if SECRET_KEY.search(str(k)):
                raise ValueError(f"مفتاح سرّي ممنوع في موصلات.json: {path}{k} — الأسرار لا تُحفظ هنا")
            _reject_secrets(v, path + str(k) + ".")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _reject_secrets(v, f"{path}[{i}].")


def load_config(path=None):
    with open(path or DEFAULT_CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)
    _reject_secrets(cfg)
    policy = cfg.setdefault("policy", {})
    # البوابة لا تُفتح من الملف: الافتراضي دائمًا الحظر وطلب إذن لكل استدعاء.
    policy["paid_calls_default"] = "blocked"
    policy["require_explicit_permission_per_call"] = True
    policy.setdefault("local_first", True)
    return cfg


def connectors(cfg=None):
    return (cfg or load_config())["connectors"]


def get(connector_id, cfg=None):
    for c in connectors(cfg):
        if c["id"] == connector_id:
            return c
    raise KeyError(f"موصل غير معروف: {connector_id}")


def status(cfg=None):
    """حالة كل موصل دون أسرار، وهل يُستخدم الآن أم احتياطي أم بانتظار الربط."""
    out = []
    for c in connectors(cfg):
        connected = c["status"] in CONNECTED
        out.append({
            "id": c["id"], "name": c["name"], "status": c["status"],
            "status_ar": c.get("status_ar", ""), "paid": bool(c.get("paid")),
            "roles": c.get("roles", []),
            "usable_now_without_permission": connected and not c.get("paid"),
            "reserve_needs_explicit_permission": connected and bool(c.get("paid")),
            "awaiting_user_connection": not connected,
            "local_fallback": c.get("local_fallback", ""),
        })
    return out


def guard(connector_id, explicit_permission=False, cfg=None):
    """بوابة قبل أي استدعاء خارجي. ترجع الموصل إن مرّ، وإلا ترفع استثناء واضحًا."""
    c = get(connector_id, cfg)
    if c["status"] not in CONNECTED:
        raise ConnectorNotConnected(
            f"{c['name']} بانتظار ربط المستخدم؛ البديل المحلي: {c.get('local_fallback','')}")
    if c.get("paid") and not explicit_permission:
        raise PaidCallBlocked(
            f"{c['name']} مدفوع والبوابة تمنع الاستدعاء افتراضيًا؛ "
            f"يلزم إذن صريح لهذا الاستدعاء، وإلا البديل المحلي: {c.get('local_fallback','')}")
    return c


def route(role, explicit_permission=False, cfg=None):
    """
    يقرر من ينفّذ دورًا ما. لا يفشل أبدًا: إن لم يمرّ أي موصل من البوابة
    رجع البديل المحلي المجاني، فيعمل الأساس المحلي دائمًا.
    """
    cfg = cfg or load_config()
    for c in cfg["connectors"]:
        if role not in c.get("roles", []):
            continue
        try:
            guard(c["id"], explicit_permission=explicit_permission, cfg=cfg)
        except (PaidCallBlocked, ConnectorNotConnected) as e:
            return {"role": role, "via": "local_fallback",
                    "connector": c["id"], "reason": str(e),
                    "fallback": cfg.get("local_fallbacks", {}).get(role, c.get("local_fallback", ""))}
        return {"role": role, "via": "connector", "connector": c["id"],
                "paid": bool(c.get("paid")),
                "reason": "متصل" + (" وبإذن صريح لهذا الاستدعاء" if c.get("paid") else "")}
    return {"role": role, "via": "local_fallback", "connector": None,
            "reason": "لا موصل لهذا الدور",
            "fallback": cfg.get("local_fallbacks", {}).get(role, "تنفيذ محلي داخل الاستوديو")}


def main(argv=None):
    ap = argparse.ArgumentParser(description="حالة الموصلات وبوابة الدفع (بلا شبكة وبلا أسرار)")
    ap.add_argument("--status", action="store_true", help="عرض حالة كل الموصلات")
    ap.add_argument("--role", help="توجيه دور إلى موصل أو بديل محلي")
    ap.add_argument("--check-paid", metavar="ID", help="فحص بوابة استدعاء موصل")
    ap.add_argument("--explicit-permission", action="store_true",
                    help="إذن صريح لهذا الاستدعاء الواحد فقط")
    ap.add_argument("--config", help="مسار موصلات.json بديل")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    if a.check_paid:
        try:
            c = guard(a.check_paid, explicit_permission=a.explicit_permission, cfg=cfg)
        except (PaidCallBlocked, ConnectorNotConnected) as e:
            print(json.dumps({"allowed": False, "connector": a.check_paid, "reason": str(e)},
                             ensure_ascii=False))
            return 2
        print(json.dumps({"allowed": True, "connector": c["id"], "paid": bool(c.get("paid"))},
                         ensure_ascii=False))
        return 0
    if a.role:
        print(json.dumps(route(a.role, explicit_permission=a.explicit_permission, cfg=cfg),
                         ensure_ascii=False, indent=1))
        return 0
    print(json.dumps({"policy": cfg["policy"], "connectors": status(cfg)},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
