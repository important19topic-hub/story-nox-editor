# -*- coding: utf-8 -*-
"""اختبار تحقق سجل أدوار مكتب إيجنتس Story Nox.
يفشل (exit 1) عند: معرّف مكرر/مفقود، بطاقة أو playbook مفقود على القرص،
دور بلا حدود نشر/مدفوع. يشمل حالات سلبية مُدخلة عمدًا لإثبات الفشل."""
import copy, json, pathlib, re, sys
BASE = pathlib.Path(__file__).resolve().parent
ID_RE = re.compile(r"^[a-z]+-\d{2}$")

def validate(reg, base=BASE):
    errors = []
    roles = reg.get("roles") if isinstance(reg, dict) else None
    if not isinstance(roles, list):
        return ["registry: roles missing/not a list"]
    if len(roles) != 11:
        errors.append(f"registry: expected 11 roles, got {len(roles)}")
    nums = [r.get("role_number") for r in roles]
    if sorted(x for x in nums if x) != [f"{i:02d}" for i in range(11)]:
        errors.append(f"registry: role_numbers must be 00..10 exactly once, got {nums}")
    ids = [r.get("id") for r in roles]
    for r in roles:
        tag = r.get("role_number", "?")
        rid = r.get("id")
        if not rid:
            errors.append(f"role {tag}: id missing")
        elif not ID_RE.match(rid):
            errors.append(f"role {tag}: id {rid!r} violates format <slug>-<NN>")
        for key in ("card", "playbook"):
            rel = r.get(key)
            if not rel:
                errors.append(f"role {tag}: {key} path missing in registry")
            elif not (base / rel).is_file() or (base / rel).stat().st_size == 0:
                errors.append(f"role {tag}: {key} missing/empty on disk: {rel}")
        lim = r.get("limits") or {}
        for flag in ("no_publish", "no_paid", "no_auto_delete", "human_approval_required"):
            if lim.get(flag) is not True:
                errors.append(f"role {tag}: limit {flag} not true (publish/paid/auto-delete/human-approval boundary missing)")
        # البطاقة نفسها يجب أن تحمل المعرّف وحدّي النشر والمدفوع نصيًا
        card = base / r["card"] if r.get("card") else None
        if card and card.is_file():
            txt = card.read_text(encoding="utf-8")
            if rid and rid not in txt:
                errors.append(f"role {tag}: card does not contain its id {rid}")
            if "لا نشر" not in txt:
                errors.append(f"role {tag}: card lacks no-publish boundary text")
            if "مدفوع" not in txt:
                errors.append(f"role {tag}: card lacks no-paid boundary text")
    dup = sorted({i for i in ids if i and ids.count(i) > 1})
    if dup:
        errors.append(f"registry: duplicate ids {dup}")
    editor = [r for r in roles if r.get("role_number") == "03"]
    if editor and editor[0].get("id") != "editor-01":
        errors.append("role 03: editor id must stay editor-01")
    return errors

def main():
    reg = json.loads((BASE / "سجل-الأدوار.json").read_text(encoding="utf-8"))
    failures = 0
    errs = validate(reg)
    if errs:
        failures += 1
        print("FAIL real registry:")
        for e in errs: print(" -", e)
    else:
        print(f"PASS real registry: 11 roles, ids unique, cards+playbooks on disk, limits present")
        for r in reg["roles"]:
            print(f"  {r['role_number']} {r['id']} card={r['card']} playbook={r['playbook']}")
    # حالات سلبية: كل واحدة يجب أن تُرفض
    cases = []
    m = copy.deepcopy(reg); m["roles"][1]["id"] = m["roles"][0]["id"]; cases.append(("duplicate id", m))
    m = copy.deepcopy(reg); del m["roles"][2]["id"]; cases.append(("missing id", m))
    m = copy.deepcopy(reg); m["roles"][4]["card"] = "بطاقات-التعيين/غير-موجودة.txt"; cases.append(("missing card on disk", m))
    m = copy.deepcopy(reg); m["roles"][5]["playbook"] = "playbooks/غير-موجود.txt"; cases.append(("missing playbook on disk", m))
    m = copy.deepcopy(reg); m["roles"][6]["limits"]["no_publish"] = False; cases.append(("no-publish boundary removed", m))
    m = copy.deepcopy(reg); del m["roles"][7]["limits"]["no_paid"]; cases.append(("no-paid boundary removed", m))
    for name, mutated in cases:
        errs = validate(mutated)
        if errs:
            print(f"PASS negative case rejected [{name}]: {errs[0]}")
        else:
            failures += 1
            print(f"FAIL negative case NOT rejected [{name}]")
    print("RESULT:", "FAIL" if failures else "PASS", f"({failures} failures)")
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
