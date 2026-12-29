# -*- coding: utf-8 -*-
"""بوابة أصول آلية للنشر والتصدير (R5/R9).

أي أصل مكتبة مُعلن في مشروع/علامات نشر يُفحص ضد
manifest-التراخيص.json: المحظور publish_blocked يُرفض،
وغير الموجود في manifest يُرفض أيضًا (أصل غير موثق
الترخيص لا يمر صامتًا). القائمة الفارغة تصريح صريح
«لا أصول مكتبة» وتُقبل. لا نشر ولا تصدير هنا — حكم فقط.
CLI: python3 بوابة-تصدير-أصول.py <أصل> [أصل...]
     (خروج 0 قبول، 2 رفض؛ بلا وسائط = قائمة فارغة مقبولة)
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "manifest-التراخيص.json")


def _load_manifest(path=None):
    with open(path or MANIFEST, encoding="utf-8") as f:
        return json.load(f)


def check_assets(assets, manifest_path=None):
    """assets: قائمة مسارات نسبية داخل المكتبة أو أسماء ملفات."""
    if not isinstance(assets, list) or any(
            not isinstance(a, str) or not a.strip() for a in assets):
        return {"assets_approved": False, "blocked": [],
                "unknown": [], "checked": 0,
                "problems": ["assets يجب أن تكون قائمة نصوص "
                             "(فارغة = تصريح لا أصول مكتبة)"]}
    try:
        m = _load_manifest(manifest_path)
    except Exception as e:
        return {"assets_approved": False, "blocked": [],
                "unknown": list(assets), "checked": 0,
                "problems": [f"manifest التراخيص غير قابل "
                             f"للقراءة: {e} — رفض احترازي"]}
    by_rel = {e["file"]: e for e in m.get("entries", [])}
    by_base = {}
    for e in m.get("entries", []):
        by_base.setdefault(os.path.basename(e["file"]), []).append(e)
    blocked, unknown = [], []
    for a in assets:
        rel = a.strip().replace("\\", "/")
        entry = by_rel.get(rel)
        if entry is None and "/" not in rel:
            hits = by_base.get(rel, [])
            entry = hits[0] if len(hits) == 1 else None
            if len(hits) > 1:
                unknown.append(a + " (اسم مكرر — حدّد المسار النسبي)")
                continue
        if entry is None:
            unknown.append(a)
        elif entry.get("publish_blocked"):
            blocked.append(entry["file"])
    problems = ([f"أصل محظور نشر حتى توثيق ترخيصه: {b}"
                 for b in blocked]
                + [f"أصل غير موثق في manifest التراخيص: {u}"
                   for u in unknown])
    return {"assets_approved": not problems, "blocked": blocked,
            "unknown": unknown, "checked": len(assets),
            "problems": problems,
            "manifest_publish_blocked_count":
                m.get("publish_blocked_count")}


def scan_text_for_blocked(text, manifest_path=None):
    """أسماء/مسارات أصول محظورة مذكورة في نص مشروع (لمنع التصدير)."""
    try:
        m = _load_manifest(manifest_path)
    except Exception:
        return {"blocked_refs": [], "manifest_readable": False}
    refs = []
    for rel in m.get("publish_blocked", []):
        if rel in text or os.path.basename(rel) in text:
            refs.append(rel)
    return {"blocked_refs": refs, "manifest_readable": True}


if __name__ == "__main__":
    r = check_assets(sys.argv[1:])
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["assets_approved"] else 2)
