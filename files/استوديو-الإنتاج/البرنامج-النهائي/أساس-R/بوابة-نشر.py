# -*- coding: utf-8 -*-
"""R5 — بوابة نشر آلية: لا اعتماد نشر بلا ثلاث علامات صريحة.

ملف علامات JSON لكل فيديو:
{"video": "...", "real_raw_labeled": {"path": "...", "labeled_by": "...", "at": "..."},
 "human_review": {"by": "...", "at": "...", "checklist": "قائمة-مراجعة-بشرية.md"},
 "phone_check": {"by": "...", "at": "...", "device": "..."}}
الرفض صريح بقائمة الناقص؛ البيانات المركبة/الاختبارية لا تُقبل خامًا حقيقيًا
(يُرفض إن احتوى المسار/الوصف synthetic/مركب/فورمانت/test-fixture).
حقل "assets" إلزامي: قائمة أصول المكتبة المستخدمة (فارغة =
تصريح لا أصول)؛ كل أصل يُفحص ضد manifest-التراخيص.json عبر
بوابة-تصدير-أصول.py — المحظور publish_blocked وغير الموثق
يُرفضان آليًا.
لا نشر فعلي هنا — البوابة تحكم فقط، والنشر يبقى بإذن صريح منفصل.
CLI: python3 بوابة-نشر.py <علامات.json>  (خروج 0 قبول، 2 رفض)
"""
import importlib.util, json, os, sys

_HERE = os.path.dirname(os.path.abspath(__file__))


def _assets_gate():
    spec = importlib.util.spec_from_file_location(
        "r_assets_gate", os.path.join(_HERE, "بوابة-تصدير-أصول.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["r_assets_gate"] = mod
    spec.loader.exec_module(mod)
    return mod

REQUIRED = {
    "real_raw_labeled": ("path", "labeled_by", "at"),
    "human_review": ("by", "at"),
    "phone_check": ("by", "at"),
}
SYNTHETIC_MARKERS = ("synthetic", "مركب", "مركّب", "فورمانت", "formant",
                     "test-fixture", "fixture", "عينة-اختبار")

def check(marks):
    missing, problems = [], []
    if not isinstance(marks, dict):
        return {"publish_approved": False, "missing": list(REQUIRED),
                "problems": ["ملف العلامات ليس JSON object"]}
    for key, fields in REQUIRED.items():
        v = marks.get(key)
        if not isinstance(v, dict) or any(not str(v.get(f, "")).strip() for f in fields):
            missing.append(key)
    raw = marks.get("real_raw_labeled") or {}
    blob = json.dumps(raw, ensure_ascii=False).lower()
    if any(m in blob for m in SYNTHETIC_MARKERS):
        problems.append("الخام موسوم مركب/اختباري — لا يُقبل خامًا حقيقيًا")
    if raw.get("path") and not os.path.exists(str(raw["path"])):
        problems.append(f"مسار الخام الحقيقي غير موجود على القرص: {raw['path']}")
    if "assets" not in marks:
        missing.append("assets")
        assets_result = None
    else:
        assets_result = _assets_gate().check_assets(marks.get("assets"))
        problems += assets_result["problems"]
    ok = not missing and not problems
    return {"publish_approved": ok, "missing": missing, "problems": problems,
            "assets": assets_result,
            "note": "قبول البوابة لا يعني نشرًا — النشر بإذن صريح منفصل"}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps(check({}), ensure_ascii=False)); sys.exit(2)
    with open(sys.argv[1], encoding="utf-8") as f: marks = json.load(f)
    r = check(marks); print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["publish_approved"] else 2)
