# -*- coding: utf-8 -*-
"""منتقي Prompt 16 — اختيار من قائمتي العشرين فقط (06 و07 المحدثتين).

قواعد صلبة:
- يقبل فقط بندًا مسمّى (الاسم حرفيًا) أو مرقّمًا (رقمه الأصلي أو معرفه
  06-NN / 07-NN) من خارطة-06-محدثة.json أو قائمة-07-محدثة.json.
- أي اختيار خارج القائمتين يُرفض صراحة بسببه؛ لا استبدال صامت ولا
  مطابقة تقريبية ولا تخمين أقرب بند.
- سبب «لماذا الآن» إلزامي لكل مختار (نص غير فارغ)؛ بلا سبب يُرفض.
- أي بند مرفوض يرفض الدفعة كلها (لا قبول جزئي صامت)، والمخرج يسمّي
  كل رفض وسببه.
- لا تنفيذ ولا نشر ولا حذف ولا B-roll هنا: المخرج دفعة عمل منظمة فقط.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
FILES = {"06": HERE / "خارطة-06-محدثة.json", "07": HERE / "قائمة-07-محدثة.json"}
NAME_KEY = {"06": "ميزة", "07": "بند"}


def load_lists(paths=None):
    """يقرأ القائمتين ويتحقق: 20 بندًا لكل قائمة، أرقام 1..20 بلا تكرار."""
    paths = paths or FILES
    lists = {}
    for key, path in paths.items():
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        items = data["بنود"]
        nums = [it["رقم"] for it in items]
        if len(items) != 20 or sorted(nums) != list(range(1, 21)):
            raise ValueError(
                f"قائمة {key} غير سليمة: {len(items)} بندًا، أرقام {sorted(nums)}")
        lists[key] = items
    return lists


def _resolve(lists, sel):
    """يرجع (قائمة, بند) أو (None, سبب_رفض). بلا أي مطابقة تقريبية."""
    if not isinstance(sel, dict):
        return None, f"اختيار غير منظم (ليس كائنًا): {sel!r}"
    lst = str(sel.get("list", sel.get("قائمة", ""))).strip()
    ref = sel.get("item", sel.get("بند", sel.get("رقم", sel.get("اسم"))))
    if isinstance(ref, str) and ref.strip()[:3] in ("06-", "07-"):
        prefix, _, num = ref.strip().partition("-")
        if lst and lst != prefix:
            return None, f"تعارض: قائمة {lst} مع معرف {ref.strip()}"
        lst, ref = prefix, num
    if lst not in ("06", "07"):
        return None, f"قائمة خارج القائمتين: {lst!r} (المسموح 06 أو 07 فقط)"
    items = lists[lst]
    if isinstance(ref, bool) or ref is None or (isinstance(ref, str) and not ref.strip()):
        return None, f"اختيار بلا بند مسمّى أو مرقّم في قائمة {lst}"
    if isinstance(ref, int) or (isinstance(ref, str) and ref.strip().isdigit()):
        num = int(ref)
        for it in items:
            if it["رقم"] == num:
                return (lst, it), None
        return None, f"رقم خارج قائمة {lst}: {num} (المسموح 1..20)"
    name = str(ref).strip()
    for it in items:
        if it[NAME_KEY[lst]].strip() == name:
            return (lst, it), None
    return None, f"اسم خارج قائمة {lst}: {name!r} — مرفوض بلا استبدال"


def select_batch(selections, lists=None):
    """يبني دفعة عمل منظمة أو يرفضها كلها بأسباب صريحة.

    selections: قائمة كائنات {list: "06"|"07", item: رقم|اسم|معرف,
    why_now: "سبب لماذا الآن"} (تقبل مفاتيح عربية قائمة/بند/لماذا_الآن).
    """
    lists = lists if lists is not None else load_lists()
    rejected = []
    if not isinstance(selections, list) or not selections:
        return {"ok": False, "count": 0, "batch": [],
                "rejected": [{"selection": selections,
                              "reason": "دفعة فارغة: لا بند مختارًا"}]}
    batch, seen = [], set()
    for sel in selections:
        found, err = _resolve(lists, sel)
        if err:
            rejected.append({"selection": sel, "reason": err})
            continue
        lst, it = found
        why = sel.get("why_now", sel.get("لماذا_الآن", ""))
        if not isinstance(why, str) or not why.strip():
            rejected.append({"selection": sel, "reason":
                             f"بلا سبب لماذا-الآن إلزامي: {it['معرف']} {it[NAME_KEY[lst]]}"})
            continue
        if it["معرف"] in seen:
            rejected.append({"selection": sel, "reason":
                             f"تكرار في الدفعة: {it['معرف']}"})
            continue
        seen.add(it["معرف"])
        entry = {"list": lst, "id": it["معرف"], "number": it["رقم"],
                 "priority": it["أولوية"], "name": it[NAME_KEY[lst]],
                 "status": it["حالة"], "why_now": why.strip()}
        if lst == "06":
            entry.update({"effort_hours": it["جهد_متبقٍ_ساعات"],
                          "impact": it["أثر_من_5"],
                          "acceptance": it["اختبار_قبول"]})
        else:
            entry.update({"ui_element": it["عنصر_الواجهة"],
                          "heuristic": it["هيورستك"],
                          "measurable": it["تحسين_قابل_للقياس"]})
        batch.append(entry)
    if rejected:
        return {"ok": False, "count": 0, "batch": [], "rejected": rejected,
                "note": "الدفعة مرفوضة كلها؛ لا قبول جزئي ولا استبدال صامت"}
    return {"ok": True, "count": len(batch), "batch": batch, "rejected": [],
            "note": "دفعة منظمة فقط؛ التنفيذ والنشر والحذف وB-roll باعتماد منفصل"}


def main(argv):
    """CLI: منتقي-قائمتين-16.py '<JSON قائمة اختيارات>' — خروج 0 قبول، 2 رفض."""
    if len(argv) != 2:
        print("الاستعمال: منتقي-قائمتين-16.py '[{\"list\":\"06\",\"item\":1,"
              "\"why_now\":\"...\"}]'", file=sys.stderr)
        return 2
    try:
        selections = json.loads(argv[1])
    except json.JSONDecodeError as e:
        print(json.dumps({"ok": False, "rejected": [
            {"reason": f"JSON غير صالح: {e}"}]}, ensure_ascii=False))
        return 2
    result = select_batch(selections)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
